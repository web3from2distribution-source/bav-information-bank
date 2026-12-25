# 21 inputs — phone-first, blockchain-recordable

Roster unproven, extensible/configurable. Voice/speech do not count.
On-chain = commitment/attestation hash only, never raw biometric/template/signal.
7-of-21 recovery (overwrites 6+6 / 7-of-12): >=7 distinct of 21 AND weighted
threshold 60 AND cross-minimums hardware + liveness + >=3 categories,
delay+notice, cancellable, revocation. Plain any-7 rejected: weakest-7
(weight 51) fails weight/cross-minimums — weakest-7 risk labeled, not hidden.

| # | Input | Category | Phone-first | Proof tier | Weight | On-chain | Note |
|---|---|---|---|---|---|---|---|
| 1 | Passkey / WebAuthn (device-bound) | hardware | yes | proven | 30 | attestation hash | Biometric unlock stays on device; phishing-resistant. |
| 2 | Face unlock attestation | liveness_biometric | yes | proven | 20 | attestation hash | Local unlock only; trait is not a secret. |
| 3 | Fingerprint unlock attestation | liveness_biometric | yes | proven | 20 | attestation hash | Local unlock only; worn-print failure path required. |
| 4 | NFC secure-element tag (challenge-response) | possession | yes | proven | 25 | commitment hash | UID alone copyable; requires secure element. |
| 5 | UWB secure ranging proximity | possession | yes | proven | 15 | attestation hash | Proximity, not identity. |
| 6 | External hardware security key | hardware | accessory/no | proven | 30 | attestation hash | Strong possession; loss path required. |
| 7 | Phone hardware attestation (TEE/SE) | device | yes | proven | 20 | attestation hash | Proves genuine device class, not person. |
| 8 | PPG via camera/flash | liveness_biometric | yes | partial | 10 | commitment hash | Lab-distinctive; longitudinal collapse measured. |
| 9 | Gait / motion pattern | behavioral | yes | partial | 8 | commitment hash | Context-dependent; injury changes it. |
| 10 | Touch / typing dynamics (no content) | behavioral | yes | partial | 8 | commitment hash | No typed content recorded, ever. |
| 11 | ECG via watch/accessory | liveness_biometric | accessory/no | partial | 10 | commitment hash | Replay spoof proven; liveness required. |
| 12 | Iris where hardware exists | liveness_biometric | yes | partial | 15 | attestation hash | Device-dependent availability. |
| 13 | Palm-vein via accessory | liveness_biometric | accessory/no | partial | 15 | commitment hash | Accessory-dependent; template stays local. |
| 14 | Bioimpedance / capacitive signature | device | yes | speculative | 5 | commitment hash | Small-N research; must not carry recovery. |
| 15 | Human-body-communication touch channel | possession | accessory/no | partial | 10 | attestation hash | Transport only; leakage measured, encrypt. |
| 16 | Physical seal/signet tag (NFC/QR read) | possession | yes | proven | 15 | commitment hash | Ancient-seal precedent; copyable if QR-only. |
| 17 | Guardian approval (delayed, cancellable) | guardian | yes | proven | 25 | attestation hash | Social recovery; collusion/coercion risk. |
| 18 | Offline recovery code (hash only) | knowledge | yes | proven | 20 | commitment hash | Paper/offline; loss/theft path required. |
| 19 | PIN / passphrase knowledge factor | knowledge | yes | proven | 10 | commitment hash | Rate-limited; never sole factor. |
| 20 | Coarse location/context signal | behavioral | yes | partial | 5 | commitment hash | Weak, privacy-sensitive; coarse only, opt-in. |
| 21 | EEG via accessory | liveness_biometric | accessory/no | speculative | 5 | commitment hash | Lab only; permanence weak. |
