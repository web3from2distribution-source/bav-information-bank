# 21 inputs — phone-first, blockchain-recordable

Roster unproven, extensible/configurable. Voice/speech do not count.
On-chain = commitment/attestation hash only, never raw biometric/template/signal.

**Login vs recovery (Mr. Redd, word for word):** "3 to enter, 7 to
recover out of 21"; "3 to enter: Body + Device + Context, Knowledge
recovery only".

- **LOGIN = 3 things chosen by the user from the 21 vars: 1 Body +
  1 Device + 1 Context, all 3 required, no substitutes. Knowledge
  (recovery code/PIN) is recovery-only, never login.** 8×7×4 = 224
  possible login sets. Example: face (Body) + passkey (Device) +
  touch dynamics (Context).
- **RECOVERY = 7-of-21 possibility only, all 4 families in pool**
  (overwrites 6+6 / 7-of-12):
  >=7 distinct of 21 AND weighted threshold 60 AND cross-minimums
  hardware + liveness + >=3 of 4 families, delay+notice, cancellable,
  revocation. Plain any-7 rejected: weakest-7 (weight 51) fails
  weight/cross-minimums — weakest-7 risk labeled, not hidden.

## The 4 families (21 options, counts sum to 21)

Mr. Redd ruling: **21 options, from 4 families of data types**, 7-of-21.
Each option belongs to **exactly one** family:

| Family | Count | Meaning |
|---|---|---|
| **Body / biometric** (`body_biometric`) | **8** | Traits/body signals sensed on-device; presence/liveness signal, not a secret, cannot rotate |
| **Device / hardware possession** (`device_hardware_possession`) | **7** | Something held: secure element, key, tag, attested device |
| **Knowledge / secret** (`knowledge_secret`) | **2** | Something known/kept offline: PIN/passphrase, recovery code (hash only) — **recovery-only, never login** |
| **Context / behavior / attestation** (`context_behavior_attestation`) | **4** | How/where acting, or another party attesting: gait, touch, coarse context, guardian |
| **Total** | **21** | 8 + 7 + 2 + 4 |

Cross-minimum: the presented 7+ must span **≥3 of the 4 families**, plus
≥1 hardware factor (passkey or external hardware key) and ≥1 liveness
factor (body-family liveness slot). Knowledge family is only 2 by design —
secrets are few, rotatable, and must never be co-stored; the family rule
forces breadth instead of stacking one data type.


| # | Input | Family (exactly one) | Phone-first | Proof tier | Weight | On-chain | Note |
|---|---|---|---|---|---|---|---|
| 1 | Passkey / WebAuthn (device-bound) | Device/hardware possession | yes | proven | 30 | attestation hash | Biometric unlock stays on device; phishing-resistant. |
| 2 | Face unlock attestation | Body/biometric | yes | proven | 20 | attestation hash | Local unlock only; trait is not a secret. |
| 3 | Fingerprint unlock attestation | Body/biometric | yes | proven | 20 | attestation hash | Local unlock only; worn-print failure path required. |
| 4 | NFC secure-element tag (challenge-response) | Device/hardware possession | yes | proven | 25 | commitment hash | UID alone copyable; requires secure element. |
| 5 | UWB secure ranging proximity | Device/hardware possession | yes | proven | 15 | attestation hash | Proximity, not identity. |
| 6 | External hardware security key | Device/hardware possession | accessory/no | proven | 30 | attestation hash | Strong possession; loss path required. |
| 7 | Phone hardware attestation (TEE/SE) | Device/hardware possession | yes | proven | 20 | attestation hash | Proves genuine device class, not person. |
| 8 | PPG via camera/flash | Body/biometric | yes | partial | 10 | commitment hash | Lab-distinctive; longitudinal collapse measured. |
| 9 | Gait / motion pattern | Context/behavior/attestation | yes | partial | 8 | commitment hash | Context-dependent; injury changes it. |
| 10 | Touch / typing dynamics (no content) | Context/behavior/attestation | yes | partial | 8 | commitment hash | No typed content recorded, ever. |
| 11 | ECG via watch/accessory | Body/biometric | accessory/no | partial | 10 | commitment hash | Replay spoof proven; liveness required. |
| 12 | Iris where hardware exists | Body/biometric | yes | partial | 15 | attestation hash | Device-dependent availability. |
| 13 | Palm-vein via accessory | Body/biometric | accessory/no | partial | 15 | commitment hash | Accessory-dependent; template stays local. |
| 14 | Bioimpedance / capacitive signature | Body/biometric | yes | speculative | 5 | commitment hash | Small-N research; must not carry recovery. |
| 15 | Human-body-communication touch channel | Device/hardware possession | accessory/no | partial | 10 | attestation hash | Transport only; leakage measured, encrypt. |
| 16 | Physical seal/signet tag (NFC/QR read) | Device/hardware possession | yes | proven | 15 | commitment hash | Ancient-seal precedent; copyable if QR-only. |
| 17 | Guardian approval (delayed, cancellable) | Context/behavior/attestation | yes | proven | 25 | attestation hash | Social recovery; collusion/coercion risk. |
| 18 | Offline recovery code (hash only) | Knowledge/secret | yes | proven | 20 | commitment hash | Paper/offline; loss/theft path required. |
| 19 | PIN / passphrase knowledge factor | Knowledge/secret | yes | proven | 10 | commitment hash | Rate-limited; never sole factor. |
| 20 | Coarse location/context signal | Context/behavior/attestation | yes | partial | 5 | commitment hash | Weak, privacy-sensitive; coarse only, opt-in. |
| 21 | EEG via accessory | Body/biometric | accessory/no | speculative | 5 | commitment hash | Lab only; permanence weak. |
