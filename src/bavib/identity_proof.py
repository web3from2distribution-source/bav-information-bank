"""Rulings 66A/67A/68A: on-device ID and biometric proof interfaces.

No vendor is selected or required. Raw ID/biometric material is never
retained by this module and never placed on-chain; only a binding hash
of a verified, fresh challenge may leave the device boundary.
NOT_DEPLOYED: interfaces and a local adapter only; no deploy/gas/signing.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol

OVERRIDE_GRADE_ID_KINDS = frozenset({"issuer_signed_mobile_id", "epassport_chip"})
CONTEXT_ONLY_ID_KINDS = frozenset({"plastic_card_scan", "plastic_scan", "state_id_context"})
RAW_FORBIDDEN_KEYS = frozenset({"raw_biometric", "face_image", "fingerprint_image", "id_image", "document_image", "template"})


def classify_id_evidence(kind: str, *, issuer_signed: bool = False, verified_on_device: bool = False) -> str:
    """66A: plastic scan is weak Context only, never override-grade."""
    normalized = str(kind or "").strip().lower()
    if normalized in CONTEXT_ONLY_ID_KINDS:
        return "context_only_weak_enrollment"
    if normalized in OVERRIDE_GRADE_ID_KINDS and issuer_signed and verified_on_device:
        return "override_grade"
    return "insufficient"


def is_override_grade_id(kind: str, *, issuer_signed: bool = False, verified_on_device: bool = False) -> bool:
    return classify_id_evidence(kind, issuer_signed=issuer_signed, verified_on_device=verified_on_device) == "override_grade"


class IssuerSignedMobileIdVerifier(Protocol):
    """On-device verifier for issuer-signed mobile ID credentials (no vendor)."""
    def verify_on_device(self, presentation: dict, challenge: "ProofChallenge") -> bool: ...


class EPassportChipVerifier(Protocol):
    """On-device verifier for ePassport chip data/security objects (no vendor)."""
    def verify_on_device(self, chip_proof: dict, challenge: "ProofChallenge") -> bool: ...


class LiveFaceVerifier(Protocol):
    """Live face check against a fresh challenge; raw frames stay on-device."""
    def verify_live_face(self, challenge: "ProofChallenge") -> bool: ...


@dataclass(frozen=True)
class ProofChallenge:
    vault_id: str
    session_id: str
    epoch: int
    expires_at: float
    nonce: str = field(default_factory=lambda: secrets.token_hex(16))
    purpose: str = "biometric"

    def binding(self) -> str:
        return "|".join([self.vault_id, self.session_id, str(self.epoch), str(self.expires_at), self.nonce, self.purpose])

    def is_expired(self, now: float | None = None) -> bool:
        return (time.time() if now is None else now) >= self.expires_at


@dataclass(frozen=True)
class ProofResult:
    ok: bool
    reason: str
    attestation_hash: str = ""
    grade: str = ""


def _reject_raw(payload: dict | None) -> bool:
    return bool(payload) and any(str(k).lower() in RAW_FORBIDDEN_KEYS for k in payload)


class BiometricVerifierAdapter:
    """68A adapter: live challenge-response bound to vault/session/epoch/expiry.

    The injected verifier runs on-device (platform biometric / live-face).
    This adapter stores only hashes of consumed nonces for replay defence;
    it stores no raw biometric and emits no on-chain material.
    """

    def __init__(self, verifier: Callable[[ProofChallenge], bool]):
        self._verifier = verifier
        self._consumed_nonce_hashes: set[str] = set()

    def issue_challenge(self, vault_id: str, session_id: str, epoch: int, ttl_seconds: float = 120, *, now: float | None = None, purpose: str = "biometric") -> ProofChallenge:
        if not vault_id or not session_id or epoch < 0 or ttl_seconds <= 0:
            raise ValueError("vault/session/epoch/positive ttl required")
        start = time.time() if now is None else now
        return ProofChallenge(vault_id, session_id, int(epoch), start + float(ttl_seconds), purpose=purpose)

    def verify(self, challenge: ProofChallenge, *, vault_id: str, session_id: str, epoch: int, payload: dict | None = None, now: float | None = None) -> ProofResult:
        if _reject_raw(payload):
            return ProofResult(False, "raw_biometric_forbidden")
        if challenge.is_expired(now):
            return ProofResult(False, "challenge_expired")
        if not (hmac.compare_digest(challenge.vault_id, vault_id) and hmac.compare_digest(challenge.session_id, session_id) and challenge.epoch == int(epoch)):
            return ProofResult(False, "challenge_binding_mismatch")
        nonce_hash = hashlib.sha256(challenge.nonce.encode()).hexdigest()
        if nonce_hash in self._consumed_nonce_hashes:
            return ProofResult(False, "challenge_replayed")
        self._consumed_nonce_hashes.add(nonce_hash)
        if not self._verifier(challenge):
            return ProofResult(False, "verifier_rejected")
        digest = hashlib.sha256(("bav-proof-v1|" + challenge.binding()).encode()).hexdigest()
        return ProofResult(True, "verified_on_device", attestation_hash=digest, grade="live_challenge_response")


def verify_id_and_live_face(*, id_kind: str, issuer_signed: bool, verified_on_device: bool, adapter: BiometricVerifierAdapter, challenge: ProofChallenge, vault_id: str, session_id: str, epoch: int, payload: dict | None = None, now: float | None = None) -> ProofResult:
    """Scenario helper: caller-supplied booleans are not credential verification."""
    grade = classify_id_evidence(id_kind, issuer_signed=issuer_signed, verified_on_device=verified_on_device)
    if grade != "override_grade":
        return ProofResult(False, "id_not_override_grade", grade=grade)
    result = adapter.verify(challenge, vault_id=vault_id, session_id=session_id, epoch=epoch, payload=payload, now=now)
    return ProofResult(result.ok, result.reason, attestation_hash=result.attestation_hash, grade=grade if result.ok else result.grade)


def verify_trust_anchored_id_and_live_face(
    *,
    id_kind: str,
    evidence: dict,
    mobile_id_verifier: IssuerSignedMobileIdVerifier | None = None,
    epassport_verifier: EPassportChipVerifier | None = None,
    adapter: BiometricVerifierAdapter,
    challenge: ProofChallenge,
    vault_id: str,
    session_id: str,
    epoch: int,
    payload: dict | None = None,
    now: float | None = None,
) -> ProofResult:
    """Compose injected issuer verification with the replay-bound face check.

    The caller must supply a platform implementation with configured,
    maintained issuer trust anchors; no trust store is provided here.
    """
    grade = classify_id_evidence(id_kind, issuer_signed=True, verified_on_device=True)
    if grade != "override_grade":
        return ProofResult(False, "id_not_override_grade", grade=grade)
    if _reject_raw(payload):
        return ProofResult(False, "raw_biometric_forbidden")
    if challenge.is_expired(now):
        return ProofResult(False, "challenge_expired")
    if not (
        hmac.compare_digest(challenge.vault_id, vault_id)
        and hmac.compare_digest(challenge.session_id, session_id)
        and challenge.epoch == int(epoch)
    ):
        return ProofResult(False, "challenge_binding_mismatch")

    if id_kind == "issuer_signed_mobile_id":
        if mobile_id_verifier is None:
            return ProofResult(False, "mobile_id_trust_anchor_unconfigured", grade="insufficient")
        verified = mobile_id_verifier.verify_on_device(evidence, challenge)
    else:
        if epassport_verifier is None:
            return ProofResult(False, "epassport_trust_anchor_unconfigured", grade="insufficient")
        verified = epassport_verifier.verify_on_device(evidence, challenge)
    if verified is not True:
        return ProofResult(False, "issuer_verification_failed", grade="insufficient")

    result = adapter.verify(
        challenge,
        vault_id=vault_id,
        session_id=session_id,
        epoch=epoch,
        payload=payload,
        now=now,
    )
    return ProofResult(
        result.ok,
        result.reason,
        attestation_hash=result.attestation_hash,
        grade=grade if result.ok else result.grade,
    )
