"""LOGIN (3) separated from RECOVERY (7-of-21). Mr. Redd, word for word:
"3 to enter, 7 to recover out of 21" and "3 to enter: Body + Device +
Context, Knowledge recovery only".
LOGIN: exactly 3 things, 1 Body + 1 Device + 1 Context, user-chosen at
enrollment FROM THE 21 VARIABLES, ALL 3 required, no substitutes -- a
different slot from the same family does not log in; that path is recovery.
Knowledge (offline knowledge variable/PIN) is recovery-only, never login.
RECOVERY only: ANY 7 distinct enrolled/live variables of the 21 mount to
recover (Mr. Redd: "any of the 21 can be conclude to mount to 7 varioables
in order to recover the account"). Weighted total, family count, hardware
and liveness are ADVISORY scoring shown to the user, never blocking.
Weakest-7 risk is real and labeled: the weakest 7 can recover.
Delay+notice, cancellable, one-time expiring, revocation re-checked.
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
    threshold_weight: int = 60  # ADVISORY only; never blocks any-7 recovery
    delay_seconds: int = 48 * 3600
    proposal_ttl_seconds: int = 7 * 24 * 3600
    min_families: int = 3  # ADVISORY family breadth only; never blocks
    min_presented: int = 7  # plain any-7-of-21 recovery gate
    total_slots: int = 21
    enrollments: dict[str, Enrollment] = field(default_factory=dict)
    login_set: dict[str, str] = field(default_factory=dict)  # family -> slot_id, exactly 3 (Body/Device/Context)
    proposals: dict[str, Proposal] = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)  # chain-recordable only

    def __post_init__(self):
        if not is_commitment(self.account_id_hash):
            raise ValueError("account_id_hash must be 64-hex hash, never an email/identifier")
        # Rulings are not configurable away: login 3 / any-7-of-21 fixed.
        if self.min_presented != 7 or self.total_slots != 21:
            raise ValueError("recovery gate is fixed: any 7 of 21")
        for name, val, lo, hi in (("threshold_weight", self.threshold_weight, 1, 321),
                                  ("min_families", self.min_families, 1, 4),
                                  ("delay_seconds", self.delay_seconds, 0, 30*24*3600),
                                  ("proposal_ttl_seconds", self.proposal_ttl_seconds, 1, 30*24*3600)):
            if isinstance(val, bool) or not isinstance(val, int) or not lo <= val <= hi:
                raise ValueError(f"{name} must be int {lo}..{hi}")
        if self.proposal_ttl_seconds <= self.delay_seconds:
            raise ValueError("proposal TTL must exceed delay or recovery can never execute")

    @staticmethod
    def _now(now):
        ts = int(time.time()) if now is None else now
        if isinstance(ts, bool) or not isinstance(ts, int) or ts < 0:
            raise ValueError("now must be a non-negative int")
        return ts

    @staticmethod
    def _presented_list(presented):
        if isinstance(presented, (str, bytes)) or not isinstance(presented, (list, tuple)):
            raise ValueError("presented must be a list of slot ids")
        if not all(isinstance(x, str) for x in presented):
            raise ValueError("presented slot ids must be strings")
        return list(presented)

    def _check_proofs(self, presented, proofs):
        """Model gate: IDs alone never suffice. Each presented slot must
        present its enrolled commitment. NOTE: a commitment is public, so
        this is NOT authentication -- production needs per-slot
        challenge-response signatures/attestations verified server/chain
        side. This only stops ID-only calls in the prototype model."""
        if not isinstance(proofs, dict):
            raise ValueError("proofs required: {slot_id: enrolled commitment}")
        for sid in presented:
            if proofs.get(sid) != self.enrollments[sid].commitment:
                raise ValueError(f"proof mismatch for {sid}: IDs alone do not count")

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
        if any(e.commitment == commitment_hash and not e.revoked
               for e in self.enrollments.values()):
            raise ValueError("commitment already enrolled for another slot (no reuse)")
        w = slot.default_weight if weight is None else weight
        if isinstance(w, bool) or not isinstance(w, int) or w <= 0 or w > 40:
            raise ValueError("weight must be 1..40 (no single slot may dominate)")
        ts = self._now(now)
        e = Enrollment(slot_id, slot.family, w, commitment_hash, slot.proof_tier, False, ts, slot.is_hardware, slot.is_liveness)
        self.enrollments[slot_id] = e
        self._emit("enroll", commitment_hash, ts)
        return e

    def revoke(self, slot_id: str, now: int | None = None) -> None:
        e = self.enrollments.get(slot_id)
        if e is None or e.revoked:
            raise ValueError(f"cannot revoke unknown/revoked slot: {slot_id}")
        e.revoked = True
        self._emit("revoke", e.commitment, self._now(now))

    # --- LOGIN: 3 things, Body+Device+Context, all required, no substitutes ---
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
        """Choose the login 3 at enrollment (1 Body+1 Device+1 Context, each
        enrolled and live; Knowledge recovery-only). Re-choosing requires
        presenting the current login 3 first -- no silent overwrite."""
        assert_no_raw(payload or {})
        if self.login_set:
            raise ValueError("login set already chosen (use change_login_set "
                             "with the current login 3; no silent overwrite)")
        chosen = validate_login_set(slot_ids)
        for sid in chosen.values():
            self._require_enrolled_live(sid)
        self.login_set = chosen
        import hashlib
        ts = self._now(now)
        self._emit("login_set_chosen", hashlib.sha256(
            "\x00".join(chosen[f] for f in LOGIN_FAMILY_ORDER).encode()).hexdigest(), ts)
        return dict(chosen)

    def verify_login(self, presented: list[str], proofs: dict | None = None) -> dict:
        """Normal login: exactly the chosen 3, all of them. A substitute
        from the same family, a subset, or recovery variables do NOT log
        in -- those go through recovery. Raises on any mismatch."""
        if not self.login_set:
            raise ValueError("no login set chosen at enrollment")
        presented = self._presented_list(presented)
        presented_set = validate_login_set(presented)  # exactly 3, Body+Device+Context
        self._check_proofs(presented, proofs)
        for fam in LOGIN_FAMILY_ORDER:
            if presented_set[fam] != self.login_set[fam]:
                raise ValueError(f"login mismatch in {fam}: presented thing is "
                                 f"not the chosen login thing (no substitutes; "
                                 f"use recovery)")
            self._require_enrolled_live(presented_set[fam])
        return {"login": True, "families": list(LOGIN_FAMILY_ORDER),
                "presented_count": 3}

    def change_login_set(self, current_presented: list[str], new_slot_ids,
                         now: int | None = None, proofs: dict | None = None) -> dict:
        """Rotate the login 3 only after proving the current login 3.
        (After a recovery, re-enrollment chooses a fresh login 3.)"""
        self.verify_login(current_presented, proofs)
        chosen = validate_login_set(new_slot_ids)
        for sid in chosen.values():
            self._require_enrolled_live(sid)
        self.login_set = chosen
        import hashlib
        ts = self._now(now)
        self._emit("login_set_changed", hashlib.sha256(
            "\x00".join(chosen[f] for f in LOGIN_FAMILY_ORDER).encode()).hexdigest(), ts)
        return dict(chosen)

    # --- RECOVERY only: the 21 are the possibility of recovery ---
    def evaluate(self, presented: list[str]) -> dict:
        """RECOVERY check only (not login): duplicates, unknown, revoked.
        Gate is plain any-7 distinct enrolled/live of 21. Weight, families,
        hardware and liveness are advisory scoring only, never blocking."""
        presented = self._presented_list(presented)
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
                # Advisory only -- shown, never blocking plain any-7:
                "advisory_weight": total,
                "advisory_meets_weight": total >= self.threshold_weight,
                "advisory_family_count": len(fams),
                "advisory_meets_family_breadth": len(fams) >= self.min_families,
                "advisory_has_hardware": hw,
                "advisory_has_liveness": live,
                "advisory_strong": (total >= self.threshold_weight and hw
                                    and live and len(fams) >= self.min_families),
                # legacy aliases, advisory semantics:
                "meets_threshold": total >= self.threshold_weight,
                "meets_cross_minimums": (hw and live and len(fams) >= self.min_families)}

    def propose_recovery(self, proposal_id: str, presented: list[str],
                         payload: dict | None = None, now: int | None = None,
                         proofs: dict | None = None) -> Proposal:
        assert_no_raw(payload or {})
        if not isinstance(proposal_id, str) or not proposal_id.strip():
            raise ValueError("proposal_id must be a non-empty string")
        if proposal_id in self.proposals:
            raise ValueError("proposal_id already used (no reuse, ever)")
        presented = self._presented_list(presented)
        ev = self.evaluate(presented)
        self._check_proofs(presented, proofs)
        if not ev["meets_count"]:
            raise ValueError(f"7-of-21 count not met: {ev['presented_count']} distinct slots presented, need {self.min_presented}..{self.total_slots}")
        # Plain any-7: advisory weight/family/hardware/liveness never block.
        ts = self._now(now)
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
                   self._now(now))

    def execute_recovery(self, proposal_id: str, now: int | None = None) -> Proposal:
        ts = self._now(now)
        p = self._pending(proposal_id)
        if ts < p.execute_after:
            raise ValueError("delay not elapsed (delay+notice protects against coercion/theft)")
        if ts > p.expires_at:
            p.status = "expired"; raise ValueError("proposal expired (one-time, expiring)")
        # re-evaluate at execution: revocation during delay must block
        ev = self.evaluate(list(p.presented))
        if not ev["meets_count"]:
            raise ValueError("presented set no longer satisfies any-7-of-21 count")
        p.status = "executed"
        for other in self.proposals.values():
            if other.status == "pending":
                other.status = "cancelled"  # no second recovery from stale set
        for sid in p.presented:
            self.enrollments[sid].revoked = True  # anti-replay: re-enroll fresh
        self.login_set = {}  # recovery resets login: choose a fresh login 3
        import hashlib
        self._emit("recovery_executed", hashlib.sha256(proposal_id.encode()).hexdigest(), ts)
        return p

    def _pending(self, proposal_id: str) -> Proposal:
        p = self.proposals.get(proposal_id)
        if p is None or p.status != "pending":
            raise ValueError(f"no pending proposal: {proposal_id}")
        return p
