# Rulings 65C-77A record (NOT_DEPLOYED)

Status: NOT_DEPLOYED. No deploy, no gas, no signing, no Luna/Tim EVM release,
no verification submission. Historical compositions are preserved only where
labeled superseded; they are not current claims.

## 65C (supersedes brief 65A roster20)
Current roster is **21 = Body 8 + Device 8 + Knowledge 1 (PIN) + Context 4**.
The added Device variable is a **second hardware security key**, a distinct
credential/device from the first hardware key. The same key cannot count
twice (`hardware_key_second`, `validate_distinct_hardware_keys`).
Superseded: roster20 Body8/Device7/Knowledge1/Context4 and the older
Body8/Device7/Knowledge2/Context4 composition.

## 66A ID grade
Override-grade ID requires an **issuer-signed mobile ID or ePassport chip
verified on-device**. A plastic-card scan is **weak enrollment Context only**
and is never override-grade. No vendor is selected.

## 67A on-device ID/face proof
`src/bavib/identity_proof.py` provides issuer-signed mobile ID and ePassport
verifier interfaces and an injected-verifier composition for issuer proof
plus live-face fresh-challenge binding. The old boolean-only helper is a
simulation API, not evidence of a verified credential.
No raw ID/face retention; nothing raw on-chain; only a binding hash leaves
the device boundary. Partial: platform/issuer trust-anchor wiring is not
built here and must not be claimed as live. No issuer or platform SDK,
root-certificate distribution/update policy, credential status/revocation
check, ePassport trust-chain implementation, hardware-backed key storage,
or production live-face implementation is selected or wired. These need
an approved provider/platform target and independent implementation
validation; booleans or test doubles are not trust anchors.

## 68A biometric verifier adapter
`BiometricVerifierAdapter` binds live challenge-response to
vault/session/epoch/expiry, rejects replay and raw-biometric payloads, and
stores only consumed-nonce hashes. No raw biometric on-chain/retention.

## 69A UI integration
The site now has local queue/content-list interactions, a pricing quote
that follows the whole-MB annual rules, a distinct-key ID comparison, and
explicitly labeled migration/ID scenarios. Completed here: deterministic
local interactions and a shared pricing calculation. Remaining: actual
credential enrollment/attestation, persistent queue/content services,
storage upload/download and deletion, live migration, identity proofs, and
issuer trust anchors. These require backend/platform integrations absent
from this static page and are not claimed complete.

## 25A/76 current price
Current price is **$0.45/GB/year**. Round usage up to MB; charge
`max(rounded_MB × 450 micro-USD, 10,000 micro-USD)` for nonzero storage.
Tax is included, no refund, and changes apply prospectively at renewal.
Older first-GB-free and monthly-price examples are superseded; see
`docs/PRICING.md`.

## 70A mutant testing + invariant handler
`src/bavib/invariants.py` is the true invariant handler (plain failure
strings). `tools/mutant_check.py` reports KILLED / SURVIVING / UNAPPLIED
mutants plainly and fails on surviving/unapplied. The proof gate covers
Python tests, pricing fuzz checks, Solidity compilation, invariants, and
mutants. It is a source check only, not a deployment authorization.

## 71A independent audit (prep only)
Audit scope/package only. **Do not contact, spend, or commission** an auditor
without Mr Redd approval. Package: this record, `DEPLOYED_TRUTH.json`,
contracts/, src/bavib/ (inputs, identity_proof, invariants, pricing),
tests/test_rulings_65c_77a.py, tools/mutant_check.py, proof workflow logs,
and cross-repo ruling records in stork-wallet and
wots-post-quantum-evm-wallet. Scope questions: roster distinctness,
ID-grade enforcement, challenge binding/replay, raw-data non-retention,
storage billing mechanics, and any current-standard claim drift.

## 76 storage mechanics
Round usage **up to whole MB**, **$0.01 minimum** when billable,
**no refund**, **tax included**, **renewal prospective only**
(changes apply at renewal, never retroactively). Implemented in
`src/bavib/pricing.py:quote_usd` and tested.

## 77A terms/legal review prep (no counsel contact/spend)
Prep only; **do not contact or spend on legal counsel without approval**.
Review checklist: DMCA agent/takedown and repeat-infringer termination,
termination/suspension and data-export on termination, governing law and
venue, tax mechanics (tax-included pricing, who remits, records),
no-refund/minimum/round-up/renewal-prospective consumer disclosure,
biometric/ID privacy disclosures and consent, and harmful-language scan.
Flagged for review (not legal advice): any absolute claim such as
"impossible to lose", "always recoverable", "guaranteed", "unhackable",
or "never"/"always" security promises must be removed or qualified;
"no refund" and termination language must be checked for consumer-law
limits; governing-law/venue and DMCA agent details are **open items**,
not decided here.
