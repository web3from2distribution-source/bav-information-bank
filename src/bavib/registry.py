"""LOGIN (4) separated from RECOVERY (7-of-21). Mr. Redd, word for word:
"so 4 things to login, 1 from each data family. But the 21 variables
arent for the login or the security factors. they are for the possibility
of recovery."
LOGIN: exactly 4 things, 1 from each family (body/device/knowledge/
context), user-chosen at enrollment FROM THE 21 VARIABLES ("the 4 things
for the login will be chosen from the 21 vars"), ALL 4 required, no
substitutes -- a
different slot from the same family does not log in; that path is recovery.
RECOVERY only: 21-variable pool (8+7+2+4), at least 7 distinct of 21,
weighted >=60, cross-minimums >=1 hardware, >=1 liveness, >=3 families,
delay+notice, cancellable, one-time expiring, revocation re-checked.
The 21 are the possibility of recovery, not login/security factors.
Commitments only; voice excluded; Gmail never root; raw never on-chain."""
from __future__ import annotations
from dataclasses import dataclass, field
import time
from .commitments import assert_no_raw, is_commitment, chain_record
from .inputs import validate_slot_id, validate_login_set, LOGIN_FAMILY_ORDER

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
    login_set: dict[str, str] = field(default_factory=dict)  # family -> slot_id, exactly 4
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

    # --- LOGIN: 4 things, 1 per family, all required, no substitutes ---
    def _require_enrolled_live(self, slot_id: str) -> Enrollment:
        validate_slot_id(slot_id)
        e = self.enrollments.get(slot_id)
        if e is None:
            raise ValueError(f"slot not enrolled: {slot_id}")
        if e.revoked:
            raise ValueError(f"slot revoked: {slot_id}")
        return e

    def choose_login_set(self, slot_ids, payload: dict | None = None,
                         now: int | None = None) -> dict:
        """Choose the login 4 at enrollment (exactly 1 per family, each
        enrolled and live). Re-choosing requires presenting the current
        login 4 first via change_login_set -- no silent overwrite."""
        assert_no_raw(payload or {})
        if self.login_set:
            raise ValueError("login set already chosen (use change_login_set "
                             "with the current login 4; no silent overwrite)")
        chosen = validate_login_set(slot_ids)
        for sid in chosen.values():
            self._require_enrolled_live(sid)
        self.login_set = chosen
        import hashlib
        ts = int(time.time()) if now is None else now
        self._emit("login_set_chosen", hashlib.sha256(
            "\x00".join(chosen[f] for f in LOGIN_FAMILY_ORDER).encode()).hexdigest(), ts)
        return dict(chosen)

    def verify_login(self, presented: list[str]) -> dict:
        """Normal login: exactly the chosen 4, all of them. A substitute
        from the same family, a subset, or recovery variables do NOT log
        in -- those go through recovery. Raises on any mismatch."""
        if not self.login_set:
            raise ValueError("no login set chosen at enrollment")
        presented_set = validate_login_set(presented)  # exactly 4, 1/family
        for fam in LOGIN_FAMILY_ORDER:
            if presented_set[fam] != self.login_set[fam]:
                raise ValueError(f"login mismatch in {fam}: presented thing is "
                                 f"not the chosen login thing (no substitutes; "
                                 f"use recovery)")
            self._require_enrolled_live(presented_set[fam])
        return {"login": True, "families": list(LOGIN_FAMILY_ORDER),
                "presented_count": 4}

    def change_login_set(self, current_presented: list[str], new_slot_ids,
                         now: int | None = None) -> dict:
        """Rotate the login 4 only after proving the current login 4.
        (After a recovery, re-enrollment chooses a fresh login 4.)"""
        self.verify_login(current_presented)
        chosen = validate_login_set(new_slot_ids)
        for sid in chosen.values():
            self._require_enrolled_live(sid)
        self.login_set = chosen
        import hashlib
        ts = int(time.time()) if now is None else now
        self._emit("login_set_changed", hashlib.sha256(
            "\x00".join(chosen[f] for f in LOGIN_FAMILY_ORDER).encode()).hexdigest(), ts)
        return dict(chosen)

    # --- RECOVERY only: the 21 are the possibility of recovery ---
    def evaluate(self, presented: list[str]) -> dict:
        """RECOVERY check only (not login): duplicates, unknown, revoked,
        weight, cross-minimums over the 21-variable pool."""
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
        self.login_set = {}  # recovery resets login: choose a fresh login 4
        import hashlib
        self._emit("recovery_executed", hashlib.sha256(proposal_id.encode()).hexdigest(), ts)
        return p

    def _pending(self, proposal_id: str) -> Proposal:
        p = self.proposals.get(proposal_id)
        if p is None or p.status != "pending":
            raise ValueError(f"no pending proposal: {proposal_id}")
        return p
