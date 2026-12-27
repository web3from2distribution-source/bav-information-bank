"""Rulings 65C-77A proof tests. NOT_DEPLOYED."""
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from bavib.identity_proof import (
    BiometricVerifierAdapter,
    classify_id_evidence,
    verify_id_and_live_face,
    verify_trust_anchored_id_and_live_face,
)
from bavib.inputs import BY_ID, FAMILY_COUNTS, SLOTS, validate_distinct_hardware_keys
from bavib.invariants import assert_invariants, check_invariants
from bavib.pricing import quote_usd


def test_65c_roster21_composition():
    assert len(SLOTS) == 21
    assert FAMILY_COUNTS == {"body_biometric": 8, "device_hardware_possession": 8, "knowledge_secret": 1, "context_behavior_attestation": 4}
    assert BY_ID["hardware_key_second"].family == "device_hardware_possession"
    assert [s.slot_id for s in SLOTS if s.family == "knowledge_secret"] == ["pin_knowledge"]


def test_65c_same_hardware_key_cannot_count_twice():
    assert validate_distinct_hardware_keys("cred-a", "cred-b") is True
    with pytest.raises(ValueError):
        validate_distinct_hardware_keys("cred-a", "cred-a")
    with pytest.raises(ValueError):
        validate_distinct_hardware_keys("", "cred-b")


def test_66a_plastic_scan_context_only():
    assert classify_id_evidence("plastic_card_scan", issuer_signed=True, verified_on_device=True) == "context_only_weak_enrollment"
    assert classify_id_evidence("issuer_signed_mobile_id", issuer_signed=True, verified_on_device=True) == "override_grade"
    assert classify_id_evidence("epassport_chip", issuer_signed=True, verified_on_device=True) == "override_grade"
    assert classify_id_evidence("epassport_chip", issuer_signed=True, verified_on_device=False) == "insufficient"
    assert classify_id_evidence("issuer_signed_mobile_id", issuer_signed=False, verified_on_device=True) == "insufficient"


def _adapter(ok=True):
    return BiometricVerifierAdapter(lambda challenge: ok)


def test_67a_68a_live_challenge_binding_expiry_replay_raw():
    adapter = _adapter()
    challenge = adapter.issue_challenge("vault-1", "session-1", 3, ttl_seconds=60, now=1000)
    result = verify_id_and_live_face(id_kind="epassport_chip", issuer_signed=True, verified_on_device=True, adapter=adapter, challenge=challenge, vault_id="vault-1", session_id="session-1", epoch=3, now=1001)
    assert result.ok and result.grade == "override_grade" and len(result.attestation_hash) == 64
    replay = adapter.verify(challenge, vault_id="vault-1", session_id="session-1", epoch=3, now=1002)
    assert not replay.ok and replay.reason == "challenge_replayed"
    expired = _adapter().verify(challenge, vault_id="vault-1", session_id="session-1", epoch=3, now=2000)
    assert expired.reason == "challenge_expired"
    mismatch = _adapter().verify(challenge, vault_id="vault-2", session_id="session-1", epoch=3, now=1001)
    assert mismatch.reason == "challenge_binding_mismatch"
    epoch_mismatch = _adapter().verify(challenge, vault_id="vault-1", session_id="session-1", epoch=4, now=1001)
    assert epoch_mismatch.reason == "challenge_binding_mismatch"
    raw = _adapter().verify(challenge, vault_id="vault-1", session_id="session-1", epoch=3, payload={"face_image": "x"}, now=1001)
    assert raw.reason == "raw_biometric_forbidden"
    plastic = verify_id_and_live_face(id_kind="plastic_card_scan", issuer_signed=True, verified_on_device=True, adapter=_adapter(), challenge=challenge, vault_id="vault-1", session_id="session-1", epoch=3, now=1001)
    assert not plastic.ok and plastic.grade == "context_only_weak_enrollment"


def test_67a_trust_anchor_orchestration_requires_injected_verifier():
    class MobileVerifier:
        def __init__(self, result):
            self.result = result
            self.calls = []

        def verify_on_device(self, evidence, challenge):
            self.calls.append((evidence, challenge))
            return self.result

    challenge = _adapter().issue_challenge(
        "vault-1", "session-1", 3, ttl_seconds=60, now=1000
    )
    absent = verify_trust_anchored_id_and_live_face(
        id_kind="issuer_signed_mobile_id",
        evidence={"credential": "local-reference"},
        adapter=_adapter(),
        challenge=challenge,
        vault_id="vault-1",
        session_id="session-1",
        epoch=3,
        now=1001,
    )
    assert not absent.ok and absent.reason == "mobile_id_trust_anchor_unconfigured"

    verifier = MobileVerifier(True)
    result = verify_trust_anchored_id_and_live_face(
        id_kind="issuer_signed_mobile_id",
        evidence={"credential": "local-reference"},
        mobile_id_verifier=verifier,
        adapter=_adapter(),
        challenge=challenge,
        vault_id="vault-1",
        session_id="session-1",
        epoch=3,
        now=1001,
    )
    assert result.ok and result.grade == "override_grade"
    assert verifier.calls == [({"credential": "local-reference"}, challenge)]

    failed = verify_trust_anchored_id_and_live_face(
        id_kind="epassport_chip",
        evidence={"chip_proof": "local-reference"},
        epassport_verifier=MobileVerifier(False),
        adapter=_adapter(),
        challenge=challenge,
        vault_id="vault-1",
        session_id="session-1",
        epoch=3,
        now=1001,
    )
    assert not failed.ok and failed.reason == "issuer_verification_failed"


def test_70a_invariants_true_handler():
    assert check_invariants() == []
    assert assert_invariants() is True


def test_25a_76_annual_storage_quote_and_mechanics():
    full_gb = quote_usd("1")
    assert full_gb["annual_usd"] == Decimal("0.45")
    assert full_gb["minimum_applied"] is False
    tiny = quote_usd("1.0001")
    assert tiny["total_mb_rounded_up"] == Decimal("1001")
    assert tiny["billable_mb"] == Decimal("1001")
    assert tiny["annual_usd"] == Decimal("0.45045")
    minimum = quote_usd("0.0001")
    assert minimum["total_mb_rounded_up"] == Decimal("1")
    assert minimum["annual_usd"] == Decimal("0.01")
    assert minimum["minimum_applied"] is True
    assert tiny["tax_included"] is True and tiny["refundable"] is False
    assert tiny["renewal_prospective_only"] is True
    assert quote_usd("10")["annual_usd"] == Decimal("4.5")
    assert quote_usd("100")["annual_usd"] == Decimal("45")
    assert quote_usd("1000")["annual_usd"] == Decimal("450")
