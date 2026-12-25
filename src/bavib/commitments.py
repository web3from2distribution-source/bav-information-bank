"""Commitments only. Never raw biometric/template/signal data."""
from __future__ import annotations
import hashlib, re

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
FORBIDDEN_KEYS = {"raw", "raw_biometric", "biometric", "template", "raw_signal",
                  "signal", "voice", "speech", "audio", "image", "photo",
                  "fingerprint_image", "face_image", "private_key", "seed",
                  "mnemonic", "password", "gmail", "google_account"}
_FORBIDDEN_SUBSTRINGS = ("raw", "biometric", "template", "voice", "speech",
                         "audio", "fingerprint", "face_image", "private",
                         "mnemonic", "seed", "password", "gmail", "google")
EVENTS = {"enroll", "revoke", "login_set_chosen", "login_set_changed",
          "recovery_proposed_notice", "recovery_cancelled", "recovery_executed"}

class ForbiddenDataError(ValueError):
    pass

def _norm_key(k) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(k))
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")

def assert_no_raw(payload: dict) -> None:
    """Recursive scan: nested/camelCase/variant forbidden keys rejected."""
    if not isinstance(payload, dict):
        raise ForbiddenDataError("payload must be a dict of commitments")
    for k, v in payload.items():
        nk = _norm_key(k)
        if nk in FORBIDDEN_KEYS or any(s in nk for s in _FORBIDDEN_SUBSTRINGS):
            raise ForbiddenDataError(f"forbidden field never recorded: {k}")
        if isinstance(v, dict):
            assert_no_raw(v)
        elif isinstance(v, (list, tuple)):
            for item in v:
                if isinstance(item, dict):
                    assert_no_raw(item)

def commitment(domain: str, slot_id: str, secret_salt_hex: str, attestation_hash: str) -> str:
    """Hash commitment binding domain+slot+salt+attestation. Inputs are hashes/salts held by client; raw traits never enter."""
    if not isinstance(domain, str) or not _NAME.match(domain):
        raise ValueError("domain must be a lowercase identifier")
    if not isinstance(slot_id, str) or not _NAME.match(slot_id):
        raise ValueError("slot_id must be a lowercase identifier")
    if not _HEX64.match(attestation_hash or ""):
        raise ValueError("attestation_hash must be 64 lowercase hex (a hash, not raw data)")
    if not _HEX64.match(secret_salt_hex or ""):
        raise ValueError("secret_salt_hex must be 64 lowercase hex, client-held")
    if secret_salt_hex == attestation_hash:
        raise ValueError("salt and attestation must differ")
    h = hashlib.sha256()
    for part in ("BAVIBv1", domain, slot_id, secret_salt_hex, attestation_hash):
        h.update(part.encode()); h.update(b"\x00")
    return h.hexdigest()

def is_commitment(v) -> bool:
    return isinstance(v, str) and bool(_HEX64.match(v))

def chain_record(event: str, account_id_hash: str, commitment_hash: str, ts: int) -> dict:
    """Blockchain-recordable record: hashes + allowlisted event + time only."""
    if event not in EVENTS:
        raise ValueError(f"event not allowlisted: {event!r}")
    if not is_commitment(account_id_hash) or not is_commitment(commitment_hash):
        raise ValueError("chain record fields must be 64-hex hashes")
    if isinstance(ts, bool) or not isinstance(ts, int) or ts < 0:
        raise ValueError("ts must be a non-negative int")
    rec = {"v": 1, "event": event, "account": account_id_hash,
           "commitment": commitment_hash, "ts": ts}
    rec["record_hash"] = hashlib.sha256(
        f"BAVIB-RECORD\x00{event}\x00{account_id_hash}\x00{commitment_hash}\x00{ts}".encode()
    ).hexdigest()
    return rec
