# BAV Information Bank

Proprietary. All rights reserved. See [LICENSE](LICENSE). Public for
scrutiny/evaluation only; no use, copy, distribution, or deployment without
written permission.

## What this is

A databank/recovery design that is **not Gmail-based**: Gmail/Google is never
the root of recovery. Account recovery is biometric-assisted under a
21-variables plan, implemented here as **21 options from 4 families of
data types, 7-of-21 recovery** (Mr. Redd rulings: overwrite prior 6+6 /
7-of-12; 21 options from 4 families): Body/biometric 8 +
Device/hardware possession 7 + Knowledge/secret 2 +
Context/behavior/attestation 4 = 21, each option in exactly one family.
Gate: at least 7 distinct of 21 AND weighted threshold ≥60 AND
cross-minimums (≥1 hardware, ≥1 liveness, ≥3 of 4 families) — never
plain any-7, weakest-7 sets are rejected by weight/cross-minimums.

## Exact claims and limits — read first

- **No absolute claim.** This is NOT "impossible to lose", NOT unhackable,
  NOT audited, NOT production-ready. Safer claim: designed so no single loss
  — device, tag, trait, provider — is intended to be final, with each loss
  mode to be tested.
- **Roster unproven.** The actual 21-variable roster is not final. Slots here
  are phone-first prospects with proof tiers labeled; a slot labeled partial
  or speculative must not carry recovery alone.
- **Voice/speech do not count.** Voice/speech inputs are rejected by code.
- **Commitments only on-chain.** Blockchain-recordable records are hashes,
  commitments, and attestations only — **never raw biometrics, templates,
  raw signals, or private numbers**. Raw values are rejected by code.
- **Biometric = presence/consent signal, not a secret.** Traits are not
  secrets and cannot rotate. Cross-minimums require at least one hardware
  factor and one liveness-biometric factor among presented inputs.
- Recovery requires weighted threshold + cross-minimums + delay + notice,
  and can be cancelled during the delay. Weakest-set and correlation risk
  are design inputs, not solved claims.

## Layout

- `src/bavib/registry.py` — weighted-threshold recovery registry (core)
- `src/bavib/inputs.py` — 21 phone-first input slot definitions + adapters (stubs)
- `src/bavib/commitments.py` — commitment hashing / chain-record format
- `contracts/BavibRecoveryRegistry.sol` — on-chain mirror (reference, unaudited, not deployed)
- `docs/THEORY-LIST.md` — theories ranked by proof tier
- `docs/21-INPUTS.md` — 21 inputs in 4 families (8+7+2+4), phone-first, on-chain form
- `docs/21-VARIABLES-DECISION.md` — ranked 21-variable decision, 7-of-21
  gate overwriting 6+6 / 7-of-12, weakest-7 risk plain;
  decisions D2–D6 flagged for Mr. Redd, roster not final
- `index.html` — static GitHub Pages site (proprietary notice, exact claims);
  live only once pushed and Pages is enabled on the repo
- `tests/` — runnable tests; `sim/sim.py` — threshold simulation

## Run

```sh
python3 -m unittest discover -s tests -v
python3 sim/sim.py
```

No dependencies beyond Python 3.11+ standard library.

## Status

Research prototype. Nothing deployed. No chain transaction has been made
by this repository. Next step before any deployment: finalize roster with
evidence per slot, independent security review/audit, longitudinal +
presentation-attack testing, legal/privacy review.
