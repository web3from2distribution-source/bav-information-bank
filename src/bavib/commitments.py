"""Commitments only. Never raw biometric/template/signal data."""
from __future__ import annotations
import hashlib, re

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
FORBIDDEN_KEYS = {"raw", "raw_biometric", "biometric", "template", "raw_signal",
                  "signal", "voice", "speech", "audio", "image", "photo",
                  "fingerprint_image", "face_image", "private_key", "seed",
                  "mnemonic", "password", "gmail", "google_account"}

class ForbiddenDataError(ValueError):
    pass

def assert_no_raw(payload: dict) -> None:
    if not isinstance(payload, dict):
        raise ForbiddenDataError("payload must be a dict of commitments")
    for k in payload:
        if str(k).lower() in FORBIDDEN_KEYS:
            raise ForbiddenDataError(f"forbidden field never recorded: {k}")

def commitment(domain: str, slot_id: str, secret_salt_hex: str, attestation_hash: str) -> str:
    """Hash commitment binding domain+slot+salt+attestation. Inputs are hashes/salts held by client; raw traits never enter."""
    if not _HEX64.match(attestation_hash or ""):
        raise ValueError("attestation_hash must be 64 lowercase hex (a hash, not raw data)")
    if not _HEX64.match(secret_salt_hex or ""):
        raise ValueError("secret_salt_hex must be 64 lowercase hex, client-held")
    h = hashlib.sha256()
    for part in ("BAVIBv1", domain, slot_id, secret_salt_hex, attestation_hash):
        h.update(part.encode()); h.update(b"\x00")
    return h.hexdigest()

def is_commitment(v: str) -> bool:
    return bool(_HEX64.match(v or ""))

def chain_record(event: str, account_id_hash: str, commitment_hash: str, ts: int) -> dict:
    """Blockchain-recordable record: hashes + event + time only."""
    if not is_commitment(account_id_hash) or not is_commitment(commitment_hash):
        raise ValueError("chain record fields must be 64-hex hashes")
    rec = {"v": 1, "event": event, "account": account_id_hash,
           "commitment": commitment_hash, "ts": int(ts)}
    rec["record_hash"] = hashlib.sha256(
        f"BAVIB-RECORD\x00{event}\x00{account_id_hash}\x00{commitment_hash}\x00{ts}".encode()
    ).hexdigest()
    return rec
