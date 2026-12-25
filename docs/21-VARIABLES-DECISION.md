# 21 variables — decision for the recovery wallet

Status: **decision in progress, roster not final.** Research prototype,
unaudited, not deployed. This document decides a *recommended* roster so
testing can start; it does not prove recovery works.

Exact claims held throughout:

- **Not proven "impossible to lose."** No absolute claim. Design goal only:
  no single loss — device, tag, trait, provider — is intended to be final,
  with each loss mode tested before any stronger wording.
- **Gmail/Google is never the root** of recovery, enrollment, or reset.
- **Voice/speech do not count** — excluded by code, weight zero, not a slot.
- **Raw biometric never on-chain.** Chain records are commitment /
  attestation hashes only: never raw biometric, template, raw signal,
  typed content, or private numbers. Templates stay on-device.
- Biometric match = presence signal, not a secret and not consent.
  Traits cannot rotate; a compromised template path must be revocable
  without pretending the trait changed.

## Decision summary

**Rulings (Mr. Redd): overwrite to 7 out of 21; 21 options, from 4
families of data types; login separated from recovery** — word for word:
"so 4 things to login, 1 from each data family. But the 21 variables
arent for the login or the security factors. they are for the possibility
of recovery." And: "the 4 things for the login will be chosen from the 21
vars". The prior 6 body + 6 data / 7-of-12 design is superseded. There is
no mandatory 12; all 21 slots are one pool, ranked by recovery value,
each in exactly one of 4 families (8+7+2+4=21, below).

- **LOGIN = 4 things chosen by the user from the 21 vars, exactly 1 per
  family, all 4 required, no substitutes** (a same-family substitute does
  not log in; that path is recovery). Example phone-first login set:
  face unlock attestation (Body) + passkey/WebAuthn (Device) + PIN
  (Knowledge) + touch dynamics (Context). Changing the login 4 requires
  proving the current login 4; executing recovery clears the login set
  and a fresh login 4 is chosen. 8x7x2x4 = 448 possible login sets.
- **Enroll as many of the 21 as hardware allows** (priority order below);
  accessory/research slots substitute where a phone slot is absent.
- **Recovery gate — possibility of recovery only (all must pass):** **≥ 7 distinct enrolled slots of 21**
  AND weighted total **≥ 60** AND cross-minimums (≥1 hardware,
  ≥1 liveness, **≥3 of the 4 families**) AND delay + notice, cancellable,
  revocation re-checked at execution.
- **Weakest-7 risk, plain:** plain any-7-of-21 would let an attacker present
  the seven weakest/easiest slots. That is why count alone never suffices:
  the seven weakest weigh 51 (< 60) and fail cross-minimums, and code/sim
  reject them. Correlation (e.g. face+passkey on one stolen phone) is not
  yet modeled — named risk, not solved.

Weights match `src/bavib/inputs.py` exactly; no slot exceeds 30, so no
single slot — or any pair — can reach 60 alone.

## The 4 families (21 options, counts sum to 21)

Mr. Redd ruling: **21 options, from 4 families of data types**, 7-of-21.
Each option belongs to **exactly one** family:

| Family | Count | Meaning |
|---|---|---|
| **Body / biometric** (`body_biometric`) | **8** | Traits/body signals sensed on-device; presence/liveness signal, not a secret, cannot rotate |
| **Device / hardware possession** (`device_hardware_possession`) | **7** | Something held: secure element, key, tag, attested device |
| **Knowledge / secret** (`knowledge_secret`) | **2** | Something known/kept offline: PIN/passphrase, recovery code (hash only) |
| **Context / behavior / attestation** (`context_behavior_attestation`) | **4** | How/where acting, or another party attesting: gait, touch, coarse context, guardian |
| **Total** | **21** | 8 + 7 + 2 + 4 |

Cross-minimum: the presented 7+ must span **≥3 of the 4 families**, plus
≥1 hardware factor (passkey or external hardware key) and ≥1 liveness
factor (body-family liveness slot). Knowledge family is only 2 by design —
secrets are few, rotatable, and must never be co-stored; the family rule
forces breadth instead of stacking one data type.

## The ranked 21

Phone = usable with the phone alone. Accessory = watch/key/tag/reader
needed. On-chain form is always a hash; "attestation" = signed device/tag
statement hashed, "commitment" = salted hash of a local match result.

| Rank | Variable | Band | Family (exactly one) | Phone | Weight | Proof tier | On-chain form | Independence / correlation | Spoof / permanence |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Passkey / WebAuthn, device-bound | Priority / data | Device/hardware possession | yes | 30 | proven | attestation hash | Independent of traits; correlates with device attestation (same phone) | Phishing-resistant; lost with sole device unless reserve enrolled |
| 2 | External hardware security key | Alternate / data | Device/hardware possession | accessory | 30 | proven | attestation hash | Independent device; strongest break from phone-loss correlation | Theft needs PIN/touch policy; durable, replaceable |
| 3 | NFC secure-element tag, challenge-response | Priority / data | Device/hardware possession | yes (tap) | 25 | proven | commitment hash | Independent object; UID-only would be copyable — secure element required | Relay/clone tested per tag; durable, revocable |
| 4 | Guardian approval, delayed + cancellable | Priority / data | Context/behavior/attestation | yes | 25 | proven pattern | attestation hash | Independent people; collusion is the correlation risk | Social engineering/coercion; guardians replaceable |
| 5 | Face unlock attestation | Priority / body | Body/biometric | yes | 20 | proven (local unlock) | attestation hash | Correlates with passkey unlock event on same phone — count once per unlock | Presentation/injection attacks; aging/injury drift |
| 6 | Fingerprint unlock attestation | Priority / body | Body/biometric | yes | 20 | proven (local unlock) | attestation hash | Distinct trait from face; same-device correlation remains | Worn print/sensor failure; trait permanent, template revocable |
| 7 | Phone hardware attestation (TEE/SE) | Priority / data | Device/hardware possession | yes | 20 | proven | attestation hash | Proves genuine device class, not person; correlates with ranks 1, 5, 6 | Attestation-key compromise is vendor risk; changes on new phone |
| 8 | Offline recovery code | Priority / data | Knowledge/secret | yes (paper) | 20 | proven | commitment hash | Fully independent of phone/body if stored offline | Theft/copy = bearer risk; rotatable, single-use |
| 9 | Iris, where hardware exists | Priority* / body | Body/biometric | yes* | 15 | partial | attestation hash | Distinct trait; availability is device-dependent | Capture quality varies; trait stable |
| 10 | Palm-vein via accessory | Alternate / body | Body/biometric | accessory | 15 | partial | attestation hash | Distinct trait + separate sensor breaks phone correlation | Harder to lift than surface traits; accessory dependence |
| 11 | UWB secure ranging proximity | Alternate / data | Device/hardware possession | yes* | 15 | proven (proximity) | attestation hash | Proximity, not identity; correlates with tag possession | Distance-reduction attacks published; not a person proof |
| 12 | Physical seal/signet tag (NFC read) | Alternate / data | Device/hardware possession | yes (tap) | 15 | proven precedent | commitment hash | Independent object; QR-only form is copyable — NFC form required for weight | Loss/theft like ancient signets; revocable, reissuable |
| 13 | PPG via camera/flash | Priority / body | Body/biometric | yes | 10 | partial | commitment hash | Body signal, but correlates with ECG (same pulse system) | Longitudinal collapse measured; assist only, never carries |
| 14 | ECG via watch/accessory | Alternate / body | Body/biometric | accessory | 10 | partial | commitment hash | Correlates with PPG; separate sensor helps | Replay spoof proven (81% same-device); liveness required |
| 15 | Human-body-communication touch channel | Alternate / data | Device/hardware possession | accessory | 10 | partial | attestation hash | Transport, not identity; correlates with touch event | Leakage measured — "stays in body" is contradicted; encrypt |
| 16 | PIN / passphrase | Priority / data | Knowledge/secret | yes | 10 | proven | commitment hash | Independent knowledge; correlates with recovery code if stored together — forbid co-storage | Guessable — rate-limit; never sole factor; rotatable |
| 17 | Gait / motion pattern | Priority / body | Context/behavior/attestation | yes | 8 | partial | commitment hash | Behavioral; correlates with location/context routine | Injury/context changes it; weak alone by design |
| 18 | Touch / typing dynamics (no content) | Priority / body | Context/behavior/attestation | yes | 8 | partial | commitment hash | Behavioral; no typed content recorded, ever | Mimicry/injection; drifts; assist only |
| 19 | Bioimpedance / capacitive signature | Alternate / body | Body/biometric | yes | 5 | speculative | commitment hash | Small-N distinctness; unknown correlation with PPG/ECG | Population/longitudinal proof missing; research weight only |
| 20 | Coarse location/context, opt-in | Alternate / data | Context/behavior/attestation | yes | 5 | partial | commitment hash | Correlates with gait routine; privacy-sensitive, coarse only | Easily spoofed; weakest slot; opt-in or drop |
| 21 | EEG via accessory | Alternate / body | Body/biometric | accessory | 5 | speculative | commitment hash | Lab-distinctive; permanence weak | Accessory + signal quality; research weight only |

\* Availability depends on phone model; enrollment must capability-check
and substitute a reserve slot of the same family when absent.

Priority enrollment set (formerly core 12, no longer mandatory) =
ranks 1, 3, 4, 5, 6, 7, 8, 9, 13, 16, 17, 18. Alternate 9 =
ranks 2, 10, 11, 12, 14, 15, 19, 20, 21. Any 7 of the 21 may be presented;
the weighted/cross-minimum gate decides, not the band.
Total weight of all 21 = 321; threshold 60 is ~19% of total, reachable
only across families, never by the weakest slots: the seven weakest
(5+5+5+8+8+10+10 = 51) fail weight and cross-minimums.

## Overwrite: 7-of-12 → 7-of-21

Prior public design: 6 body + 6 data, all 12 mandatory, 7-of-12 recovery.
**Overwritten by Mr. Redd's ruling to 7 out of 21.** Consequences, plain:

1. **Loss tolerance rises:** up to 14 of 21 slots can be lost/unavailable
   and recovery is still *shape-possible* (gate must still pass) — vs 5 of
   12 before. Enrollment breadth now matters more than any single slot.
2. **Weakest-7 risk rises with it:** more slots = more easy combinations
   (116,280 seven-sets; sim: 58,541 pass weighted+cross-minimums incl. ≥3 families, the rest
   are rejected). Weighted ≥60 + cross-minimums + delay/notice are the
   safeguards; without them 7-of-21 would be weaker than 7-of-12.
3. **No mandatory operations:** a missing iris sensor or worn fingerprint
   no longer blocks enrollment; alternate slots fill the pool.
4. **Kept from prior design:** no server biometrics/templates, sealed-box
   local matching, quality-scored weight review (changes are noticed
   enrollment events, never silent), speculative slots capped at 5.
   Space-governor/storage terms are a separate contract, unchanged here.

### Decisions flagged for Mr. Redd

- **D1 — Gate shape: RULED.** Login = 4 chosen from the 21 vars, 1 per
  family, all required. Recovery = 7-of-21 possibility only, 4 families
  (8+7+2+4), ≥60 weighted + cross-minimums (hardware + liveness +
  ≥3 families) + delay/notice, implemented in code/tests/sim/contract.
- **D2 — Enrollment minimum:** how many of 21 must be enrolled before an
  account may hold value (recommend ≥12 enrolled, incl. ≥1 hardware and
  ≥1 liveness, so 7 remain presentable after losses)?
- **D3 — Speculative slots:** keep bioimpedance + EEG at weight 5
  research-only, or drop to 0 until proven? Recommended: keep at 5,
  never satisfying cross-minimums alone.
- **D4 — Location slot:** keep coarse opt-in at 5, or remove for privacy?
  Recommended: opt-in only, default off.
- **D5 — Delay:** 48h delay + notice (current code) vs longer for
  high-value accounts. Recommended: 48h floor, owner may raise.
- **D6 — Guardian count:** one guardian at 25 vs split guardians
  (e.g. 2-of-3, weight shared). Recommended: split before production.

Until D2–D6 are ruled, this roster is a testing decision, not a final
claim. Luna's 21-variables briefing, when it lands, is mapped slot-by-slot
against this table; any conflict is flagged, not silently merged.

## What would prove each band

- Proven band (ranks 1–8, 11, 12, 16): loss-mode drills — sole phone lost,
  tag stolen, guardian unavailable, code lost — each recovered or honestly
  excluded, with delay/cancel exercised.
- Partial band (9, 10, 13, 14, 15, 17, 18, 20): longitudinal re-test
  (time-split, not same-session), presentation-attack/injection testing,
  demographic error rates at fixed threshold.
- Speculative band (19, 21): population sample, unseen-impostor test,
  correlation against PPG/ECG measured before any weight increase.

No deployment, audit, or "impossible to lose" wording until those tests
pass and an independent review signs the exact claim.
