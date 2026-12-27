"""LOGIN vs RECOVERY are separate (Mr. Redd rulings, word for word):
"3 to enter, 7 to recover out of 21" and "3 to enter: Body + Device +
Context, Knowledge recovery only".
LOGIN = 3 things chosen by the user at enrollment FROM THE 21 VARIABLES:
exactly 1 Body + 1 Device + 1 Context, all 3 required for normal login.
Knowledge (PIN, the sole Knowledge variable) is RECOVERY-ONLY, never login.
No substitutes at login; nothing outside the 21 can be a login thing.
RECOVERY = the 21-variable pool (body 8 + device 8 + knowledge 1 +
context 4), ANY 7 of 21 mount to recover, all 4 families in pool.
Weight/family/hardware/liveness are advisory scoring only, never blocking.
Each slot belongs to exactly one family. Extensible/configurable; roster
unproven. Proof tiers: proven / partial / speculative. Voice/speech
excluded by design. Adapters are stubs: attestation HASH only; real
sensing stays on-device and raw data never leaves it."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib

FAMILIES = {
    "body_biometric": "Body / biometric — traits and body signals sensed on-device; presence/liveness signal, not a secret, cannot rotate.",
    "device_hardware_possession": "Device / hardware possession — something held: secure element, key, tag, attested device.",
    "knowledge_secret": "Knowledge / secret — something known or kept offline: PIN only (hash only; sole Knowledge variable, ruling 65C).",
    "context_behavior_attestation": "Context / behavior / attestation — how/where acting, or another party attesting: gait, touch, coarse context, guardian.",
}
FAMILY_COUNTS = {"body_biometric": 8, "device_hardware_possession": 8,
                 "knowledge_secret": 1, "context_behavior_attestation": 4}
# Legacy alias: category now means family (exactly one per slot).
CATEGORIES = set(FAMILIES)

@dataclass(frozen=True)
class InputSlot:
    slot_id: str
    name: str
    family: str            # exactly one of FAMILIES (4 families, counts sum to 21)
    phone_first: bool
    proof_tier: str        # proven|partial|speculative
    default_weight: int
    on_chain: str          # what is recorded: always commitment/attestation hash
    note: str
    is_hardware: bool = False   # hardware advisory flag (subset of device family)
    is_liveness: bool = False   # liveness advisory flag (subset of body family)
    @property
    def category(self) -> str:  # legacy alias = family
        return self.family

SLOTS: tuple[InputSlot, ...] = (
    InputSlot("passkey_webauthn","Passkey / WebAuthn (device-bound)","device_hardware_possession",True,"proven",30,"attestation hash","Biometric unlock stays on device; phishing-resistant.",True,False),
    InputSlot("face_unlock_attest","Face unlock attestation","body_biometric",True,"proven",20,"attestation hash","Local unlock only; trait is not a secret.",False,True),
    InputSlot("finger_unlock_attest","Fingerprint unlock attestation","body_biometric",True,"proven",20,"attestation hash","Local unlock only; worn-print failure path required.",False,True),
    InputSlot("nfc_tag","NFC secure-element tag (challenge-response)","device_hardware_possession",True,"proven",25,"commitment hash","UID alone copyable; requires secure element.",False,False),
    InputSlot("uwb_proximity","UWB secure ranging proximity","device_hardware_possession",True,"proven",15,"attestation hash","Proximity, not identity.",False,False),
    InputSlot("hardware_key","External hardware security key (first)","device_hardware_possession",False,"proven",30,"attestation hash","Strong possession; loss path required.",True,False),     InputSlot("hardware_key_second","Second hardware security key (distinct)","device_hardware_possession",False,"proven",30,"attestation hash","Ruling 65C: distinct credential/device from hardware_key; same key cannot count twice.",True,False),
    InputSlot("device_attestation","Phone hardware attestation (TEE/SE)","device_hardware_possession",True,"proven",20,"attestation hash","Proves genuine device class, not person.",False,False),
    InputSlot("ppg_camera","PPG via camera/flash","body_biometric",True,"partial",10,"commitment hash","Lab-distinctive; longitudinal collapse measured.",False,True),
    InputSlot("gait_motion","Gait / motion pattern","context_behavior_attestation",True,"partial",8,"commitment hash","Context-dependent; injury changes it.",False,False),
    InputSlot("touch_dynamics","Touch / typing dynamics (no content)","context_behavior_attestation",True,"partial",8,"commitment hash","No typed content recorded, ever.",False,False),
    InputSlot("ecg_accessory","ECG via watch/accessory","body_biometric",False,"partial",10,"commitment hash","Replay spoof proven; liveness required.",False,True),
    InputSlot("iris_where_present","Iris where hardware exists","body_biometric",True,"partial",15,"attestation hash","Device-dependent availability.",False,True),
    InputSlot("palm_vein_accessory","Palm-vein via accessory","body_biometric",False,"partial",15,"commitment hash","Accessory-dependent; template stays local.",False,True),
    InputSlot("bioimpedance","Bioimpedance / capacitive signature","body_biometric",True,"speculative",5,"commitment hash","Small-N research; counts toward any-7, advisory weight low.",False,False),
    InputSlot("hbc_touch","Human-body-communication touch channel","device_hardware_possession",False,"partial",10,"attestation hash","Transport only; leakage measured, encrypt.",False,False),
    InputSlot("seal_tag_qr","Physical seal/signet tag (NFC/QR read)","device_hardware_possession",True,"proven",15,"commitment hash","Ancient-seal precedent; copyable if QR-only.",False,False),
    InputSlot("state_id_context","State ID context (plastic scan, weak)","context_behavior_attestation",True,"partial",5,"attestation hash","Ruling 66A: plastic scan is weak enrollment Context only; override-grade ID requires issuer-signed mobile ID/ePassport chip verified on-device.",False,False),
    InputSlot("pin_knowledge","PIN (sole Knowledge variable)","knowledge_secret",True,"proven",10,"commitment hash","Rate-limited; never sole factor.",False,False),
    InputSlot("location_context","Coarse location/context signal","context_behavior_attestation",True,"partial",5,"commitment hash","Weak, privacy-sensitive; coarse only, opt-in.",False,False),
    InputSlot("eeg_accessory","EEG via accessory","body_biometric",False,"speculative",5,"commitment hash","Lab only; permanence weak.",False,True),
)
assert len(SLOTS) == 21
assert sum(FAMILY_COUNTS.values()) == 21
assert {f: sum(1 for s in SLOTS if s.family == f) for f in FAMILIES} == FAMILY_COUNTS
BY_ID = {s.slot_id: s for s in SLOTS}; HARDWARE_KEY_SLOT_IDS = ("hardware_key", "hardware_key_second"); validate_distinct_hardware_keys = lambda first, second: (_ for _ in ()).throw(ValueError("both distinct hardware key credential ids required; same key cannot count twice")) if (not str(first or "").strip() or not str(second or "").strip() or str(first).strip() == str(second).strip()) else True
EXCLUDED = {"voice", "speech", "voiceprint", "speaker_recognition"}

def validate_slot_id(slot_id: str) -> InputSlot:
    if slot_id.lower() in EXCLUDED or "voice" in slot_id.lower() or "speech" in slot_id.lower():
        raise ValueError("voice/speech do not count in BAVIB")
    if slot_id not in BY_ID:
        raise ValueError(f"unknown slot: {slot_id} (roster extensible via config, not ad hoc)")
    return BY_ID[slot_id]

# --- LOGIN: 3 things, 1 Body + 1 Device + 1 Context, chosen at enrollment ---
# Knowledge is recovery-only, never login. 8 x 8 x 4 = 256 possible login sets.
LOGIN_FAMILY_ORDER = ("body_biometric", "device_hardware_possession",
                      "context_behavior_attestation")
RECOVERY_ONLY_FAMILY = "knowledge_secret"
# Example phone-first login set (illustration, not a mandate):
# face (Body) + passkey (Device) + touch dynamics (Context).
EXAMPLE_LOGIN_SET = ("face_unlock_attest", "passkey_webauthn", "touch_dynamics")

def validate_login_set(slot_ids) -> dict:
    """Pure shape check: exactly 3, 1 Body + 1 Device + 1 Context.
    Knowledge is recovery-only and rejected for login. Returns
    {family: slot_id}. Enrollment/revocation checked by the registry."""
    ids = list(slot_ids)
    if len(ids) != 3:
        raise ValueError(f"login is exactly 3 things (Body+Device+Context), got {len(ids)}")
    if len(set(ids)) != 3:
        raise ValueError("login things must be distinct")
    by_family = {}
    for sid in ids:
        slot = validate_slot_id(sid)
        if slot.family == RECOVERY_ONLY_FAMILY:
            raise ValueError("Knowledge is recovery-only, never login "
                             "(PIN cannot be a login thing)")
        if slot.family in by_family:
            raise ValueError(f"login takes exactly 1 Body + 1 Device + 1 Context; "
                             f"{slot.family} given twice")
        by_family[slot.family] = sid
    if set(by_family) != set(LOGIN_FAMILY_ORDER):
        raise ValueError(f"login must be 1 Body + 1 Device + 1 Context, missing "
                         f"{sorted(set(LOGIN_FAMILY_ORDER) - set(by_family))}")
    return {fam: by_family[fam] for fam in LOGIN_FAMILY_ORDER}

class AdapterStub:
    """Phone-first adapter interface. Real adapter: sense on-device, match
    locally, return ONLY an attestation hash bound to a fresh challenge
    and account. Raw data never returns. Stub token is NOT a real match;
    production needs signed device attestation, replay window, revocation."""
    def __init__(self, slot_id: str):
        self.slot = validate_slot_id(slot_id)
    def attest(self, challenge_hex: str, account_id_hash: str, local_match_token: str) -> str:
        import re as _re
        if not _re.match(r"^[0-9a-f]{64}$", challenge_hex or ""):
            raise ValueError("fresh 64-hex challenge required (anti-replay)")
        if not _re.match(r"^[0-9a-f]{64}$", account_id_hash or ""):
            raise ValueError("account_id_hash must be 64-hex")
        if not local_match_token or len(local_match_token) < 16:
            raise ValueError("local match required before attestation")
        return hashlib.sha256(
            ("BAVIB-ATTEST\x00"+self.slot.slot_id+"\x00"+account_id_hash+"\x00"+challenge_hex+"\x00"+local_match_token).encode()
        ).hexdigest()
