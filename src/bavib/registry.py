"""7-of-21 weighted-threshold recovery registry.
Rules: 21 options from 4 families of data types (body_biometric 8,
device_hardware_possession 7, knowledge_secret 2,
context_behavior_attestation 4); at least 7 distinct of 21 (7-of-21),
weighted threshold >=60 and cross-minimums >=1 hardware, >=1 liveness,
>=3 of the 4 families represented, delay+notice, cancellable,
one-time expiring proposals, revocation. Commitments only."""
from __future__ import annotations
from dataclasses import dataclass, field
import time
from .commitments import assert_no_raw, is_commitment, chain_record
from .inputs import validate_slot_id

@dataclass
class Enrollment:
    slot_id: str; family: str; weight: int; commitment: str
    proof_tier: str; revoked: bool = False; enrolled_at: int = 0
    is_hardware: bool = False; is_liveness: bool = False

@dataclass
class Proposal:
    proposal_id: str; presented: tuple[str, ...]; total_weight: int
    proposed_at: int; execute_after: int; expires_at: int
    status: str = "pending"  # pending|cancelled|executed|expired

@dataclass
class Registry:
    account_id_hash: str
    threshold_weight: int = 60
    delay_seconds: int = 48 * 3600
    proposal_ttl_seconds: int = 7 * 24 * 3600
    min_families: int = 3  # >=3 of 4 families in the presented 7+
    min_presented: int = 7  # 7-of-21 count floor; weighted/cross-minimums still gate
    total_slots: int = 21
    enrollments: dict[str, Enrollment] = field(default_factory=dict)
    proposals: dict[str, Proposal] = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)  # chain-recordable only

    def __post_init__(self):
        if not is_commitment(self.account_id_hash):
            raise ValueError("account_id_hash must be 64-hex hash, never an email/identifier")
        if self.threshold_weight <= 0 or self.delay_seconds < 0:
            raise ValueError("invalid threshold/delay")

    def _emit(self, event: str, commitment_hash: str, ts: int):
        self.events.append(chain_record(event, self.account_id_hash, commitment_hash, ts))

    def enroll(self, slot_id: str, commitment_hash: str, weight: int | None = None,
               payload: dict | None = None, now: int | None = None) -> Enrollment:
        assert_no_raw(payload or {})
        slot = validate_slot_id(slot_id)
        if not is_commitment(commitment_hash):
            raise ValueError("commitment must be 64-hex hash; raw data rejected")
        if slot_id in self.enrollments and not self.enrollments[slot_id].revoked:
            raise ValueError(f"slot already enrolled: {slot_id} (revoke first; no silent overwrite)")
        w = slot.default_weight if weight is None else int(weight)
        if w <= 0 or w > 40:
            raise ValueError("weight must be 1..40 (no single slot may dominate)")
        ts = int(time.time()) if now is None else now
        e = Enrollment(slot_id, slot.family, w, commitment_hash, slot.proof_tier, False, ts, slot.is_hardware, slot.is_liveness)
        self.enrollments[slot_id] = e
        self._emit("enroll", commitment_hash, ts)
        return e

    def revoke(self, slot_id: str, now: int | None = None) -> None:
        e = self.enrollments.get(slot_id)
        if e is None or e.revoked:
            raise ValueError(f"cannot revoke unknown/revoked slot: {slot_id}")
        e.revoked = True
        self._emit("revoke", e.commitment, int(time.time()) if now is None else now)

    def evaluate(self, presented: list[str]) -> dict:
        """Pure check: duplicates, unknown, revoked, weight, cross-minimums."""
        if len(set(presented)) != len(presented):
            raise ValueError("duplicate presented slot (duplicate/race guard)")
        total, fams = 0, set(); hw = live = False
        for sid in presented:
            validate_slot_id(sid)
            e = self.enrollments.get(sid)
            if e is None:
                raise ValueError(f"presented slot not enrolled: {sid}")
            if e.revoked:
                raise ValueError(f"presented slot revoked: {sid}")
            total += e.weight; fams.add(e.family); hw = hw or e.is_hardware; live = live or e.is_liveness
        return {"presented_count": len(presented), "total_weight": total,
                "families": sorted(fams), "family_count": len(fams),
                "categories": sorted(fams),  # legacy alias
                "meets_count": self.min_presented <= len(presented) <= self.total_slots,
                "has_hardware": hw, "has_liveness": live,
                "meets_threshold": total >= self.threshold_weight,
                "meets_cross_minimums": (hw and live and len(fams) >= self.min_families)}

    def propose_recovery(self, proposal_id: str, presented: list[str],
                         payload: dict | None = None, now: int | None = None) -> Proposal:
        assert_no_raw(payload or {})
        if proposal_id in self.proposals and self.proposals[proposal_id].status == "pending":
            raise ValueError("pending proposal exists (no overwrite; cancel first)")
        ev = self.evaluate(presented)
        if not ev["meets_count"]:
            raise ValueError(f"7-of-21 count not met: {ev['presented_count']} distinct slots presented, need {self.min_presented}..{self.total_slots}")
        if not ev["meets_threshold"]:
            raise ValueError(f"weighted threshold not met: {ev['total_weight']} < {self.threshold_weight}")
        if not ev["meets_cross_minimums"]:
            raise ValueError(f"cross-minimums not met (need hardware + liveness + >={self.min_families} of 4 families): {ev}")
        ts = int(time.time()) if now is None else now
        p = Proposal(proposal_id, tuple(presented), ev["total_weight"], ts,
                     ts + self.delay_seconds, ts + self.proposal_ttl_seconds)
        self.proposals[proposal_id] = p
        # notice event: chain-recordable hash of proposal, no presented-slot detail beyond count in record
        import hashlib
        self._emit("recovery_proposed_notice",
                   hashlib.sha256(f"{proposal_id}\x00{ev['total_weight']}".encode()).hexdigest(), ts)
        return p

    def cancel_recovery(self, proposal_id: str, now: int | None = None) -> None:
        p = self._pending(proposal_id)
        p.status = "cancelled"
        import hashlib
        self._emit("recovery_cancelled", hashlib.sha256(proposal_id.encode()).hexdigest(),
                   int(time.time()) if now is None else now)

    def execute_recovery(self, proposal_id: str, now: int | None = None) -> Proposal:
        ts = int(time.time()) if now is None else now
        p = self._pending(proposal_id)
        if ts < p.execute_after:
            raise ValueError("delay not elapsed (delay+notice protects against coercion/theft)")
        if ts > p.expires_at:
            p.status = "expired"; raise ValueError("proposal expired (one-time, expiring)")
        # re-evaluate at execution: revocation during delay must block
        ev = self.evaluate(list(p.presented))
        if not (ev["meets_count"] and ev["meets_threshold"] and ev["meets_cross_minimums"]):
            raise ValueError("presented set no longer satisfies threshold/cross-minimums")
        p.status = "executed"
        import hashlib
        self._emit("recovery_executed", hashlib.sha256(proposal_id.encode()).hexdigest(), ts)
        return p

    def _pending(self, proposal_id: str) -> Proposal:
        p = self.proposals.get(proposal_id)
        if p is None or p.status != "pending":
            raise ValueError(f"no pending proposal: {proposal_id}")
        return p
