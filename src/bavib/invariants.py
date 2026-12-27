"""Ruling 70A: true invariant handler (not a mock).

Returns plain failure strings; assert_invariants raises on any failure.
NOT_DEPLOYED.
"""
from __future__ import annotations

from collections import Counter

from .identity_proof import classify_id_evidence
from .inputs import BY_ID, FAMILY_COUNTS, HARDWARE_KEY_SLOT_IDS, SLOTS, validate_distinct_hardware_keys

EXPECTED_FAMILY_COUNTS = {
    "body_biometric": 8,
    "device_hardware_possession": 8,
    "knowledge_secret": 1,
    "context_behavior_attestation": 4,
}


def check_invariants() -> list[str]:
    failures: list[str] = []
    if len(SLOTS) != 21:
        failures.append(f"roster_total:{len(SLOTS)}!=21")
    if dict(FAMILY_COUNTS) != EXPECTED_FAMILY_COUNTS:
        failures.append(f"family_counts:{dict(FAMILY_COUNTS)}")
    actual = Counter(s.family for s in SLOTS)
    if dict(actual) != EXPECTED_FAMILY_COUNTS:
        failures.append(f"slot_family_counts:{dict(actual)}")
    ids = [s.slot_id for s in SLOTS]
    if len(set(ids)) != len(ids):
        failures.append("duplicate_slot_ids")
    for slot_id in HARDWARE_KEY_SLOT_IDS:
        if slot_id not in BY_ID:
            failures.append(f"missing_hardware_key_slot:{slot_id}")
    try:
        validate_distinct_hardware_keys("cred-a", "cred-a")
        failures.append("same_hardware_key_counted_twice")
    except ValueError:
        pass
    knowledge = [s.slot_id for s in SLOTS if s.family == "knowledge_secret"]
    if knowledge != ["pin_knowledge"]:
        failures.append(f"knowledge_not_pin_only:{knowledge}")
    if classify_id_evidence("plastic_card_scan", issuer_signed=True, verified_on_device=True) == "override_grade":
        failures.append("plastic_scan_override_grade")
    if classify_id_evidence("epassport_chip", issuer_signed=True, verified_on_device=True) != "override_grade":
        failures.append("epassport_chip_not_override_grade")
    if classify_id_evidence("issuer_signed_mobile_id", issuer_signed=True, verified_on_device=False) == "override_grade":
        failures.append("mobile_id_without_on_device_override_grade")
    return failures


def assert_invariants() -> bool:
    failures = check_invariants()
    if failures:
        raise AssertionError("invariant failures: " + ", ".join(failures))
    return True
