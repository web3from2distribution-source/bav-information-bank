# Theory list — ranked by proof tier

Far reaches kept and labeled. Speculation is explored toward evidence;
nothing speculative carries recovery. Voice/speech do not count.

| Rank | Theory / mechanism | Tier | Proven role | Not proven / test that would prove more |
|---|---|---|---|---|
| 1 | Passkey/WebAuthn + biometric unlock | proven | Phishing-resistant auth, biometric on-device | Lossless recovery; test loss modes end-to-end |
| 2 | Hardware key / secure-element tag | proven | Possession challenge-response | Personhood; test clone/relay |
| 3 | NFC / UWB | proven | Transport / proximity (~10cm) | Identity; test relay/distance attacks |
| 4 | Face/finger local unlock | proven | Local activation factor | Sole recovery/secret; NIST requires MFA + alternative |
| 5 | Guardian delayed recovery | proven pattern | Cancellable social recovery | Collusion/coercion resistance in deployment |
| 6 | Ancient seals/signets/scarabs | proven precedent | Portable identity + tamper-evidence | Unforgeable/biometric identity |
| 7 | Antikythera | proven precedent | Offline deterministic computation | Any identity/energy claim |
| 8 | Fuzzy extractors / cancelable biometrics | partial | Theory; template protection schemes | Product-grade leakage/reuse safety |
| 9 | ECG/PPG/EEG distinctiveness | partial | Lab 96–99% reported | Permanence, field stability, spoof (ECG replay proven) |
| 10 | Gait/touch dynamics | partial | Behavioral signal | Stability across injury/context |
| 11 | Human body communication | partial | Body-coupled channel | Inherent confinement — leakage measured |
| 12 | Dielectric/bioimpedance signature | partial | Small-N distinct signatures | Population/longitudinal proof |
| 13 | Body as antenna (~50MHz resonance) | proven physics | Resonance/leakage | Unique RF fingerprint at distance (speculative) |
| 14 | Carbon signal as separate mechanism | speculative | — | Distinct mechanism separate from bioelectric/bioimpedance |
| 15 | Baghdad battery | unverified | Object real, replicas small current | Ancient energy device use |
| 16 | Dendera light / pyramid power | speculative/unverified | Reliefs/structures real | Lamp/power generation intent |

Design rule: proven mechanisms carry weight; partial mechanisms assist with
low weight + liveness; speculative mechanisms get minimal weight and must
never satisfy cross-minimums alone. No absolute impossible-to-lose claim.
