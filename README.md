> **Rulings 1-80 / NOT_DEPLOYED (2026-12-27):** 78A plain source public scrutiny only, ESTP9 separate. 79 dbprecept first. 80 grants/fintech HELD - no submit/outreach. Tim EVM replaces Luna (historical Luna mentions are history only); no Tim release. Hezuendama held as a later separate app. See `docs/RULINGS-78A-80.md`. This banner does not claim deployment readiness.

> RULINGS 65C-77A SUPERSEDE contrary below (see docs/RULINGS-65C-77A.md; NOT_DEPLOYED): roster21 Body8 Device8 Knowledge1(PIN) Context4, second distinct hardware key, override-grade ID issuer-signed mobile ID/ePassport chip on-device (plastic scan weak Context only), storage round-up MB/$0.01 minimum/no refund/tax included/renewal prospective. Earlier rulings 15-34/50/60 also supersede contrary below: any 7 incl 2 Body immediate, 72h override only, $0.45/GB/year exact src/bavib/rulings.py, enrollment before vault/funding/storage, MetaMask quick-open only, raw ID/video never on-chain. Open enrollment minimum/replacement delay/roster/verifier.
# BAV Information Bank

Proprietary. All rights reserved. See [LICENSE](LICENSE). Public for
scrutiny/evaluation only; no use, copy, distribution, or deployment without
written permission.

## What this is

A databank design that is **not Gmail-based**: Gmail/Google is never the
root of login or recovery. **Three to enter. Seven to recover.**
**Login and recovery are separate** (Mr. Redd, word for word: "3 to
enter, 7 to recover out of 21"; "3 to enter: Body + Device + Context,
Knowledge recovery only"):

- **LOGIN = 3 things — 1 Body/biometric + 1 Device/hardware possession +
  1 Context/behavior/attestation** — **chosen by the user from the 21
  variables** at enrollment, **all 3 required** for normal login, no
  recovery-only, never login.** 8×8×4 = 256 possible login sets.
  Example (phone-first): face unlock attestation (Body) +
  passkey/WebAuthn (Device) + touch dynamics (Context).
- **RECOVERY = the 21-variable pool, 7-of-21 possibility of recovery
  only** (all 4 families in the pool, Knowledge included there).
  Pool: Body 8 + Device 8 + Knowledge 1 (PIN) + Context 4 = 21 (65C; Device includes a second distinct hardware key, same key cannot count twice), each option in
  exactly one family. **Recovery gate is plain any-7: any 7 distinct
  enrolled/live variables of the 21 mount to recover** (Mr. Redd: "any of
  the 21 can be conclude to mount to 7 varioables in order to recover the
  account"). Weighted total / family count / hardware / liveness are
  **advisory scoring shown, never blocking**. Delay+notice/cancellable
  remain. **Weakest-7 risk plain: the easiest 7 can recover** (weakest 7
  advisory-weak; exact weight to recompute under 65C/66A). Executing recovery clears the login set; a
  fresh login 3 is then chosen.

## Pricing — triple per GB

Existing space-governor design: first GB free, then $0.05/GB/month.
**Triple: $0.15/GB/month** above the free first GB, because the design is
PQ-safe/recoverable. 1 GB $0/mo · 10 GB $1.35/mo ($16.20/yr) ·
100 GB $14.85/mo ($178.20/yr) · 1,000 GB $149.85/mo ($1,798.20/yr).
Full table, coverage, and unknowns: [docs/PRICING.md](docs/PRICING.md).
Designed PQ-safe/recoverable — **NOT proven always recoverable /
designed recoverable, unaudited, unaudited. Margins unknown** (no invented costs).

## Payments — USDC on Polygon primary, Stripe slot disabled

Until Stripe credentials exist, the app opening **primarily accepts
USDC on Polygon** (chain 137, native USDC
`0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359`, 6 decimals) as prepaid
under a bounded mandate. **Stripe is a disabled placeholder** (env
names only in `.env.example`, no keys); PayPal/Google Pay later
(GPay via processor). Checkout disabled today:
**unaudited, not deployed, no real money.** Verify token/chain
on-chain before any future deploy. [docs/PAYMENTS.md](docs/PAYMENTS.md)

## Debit payments — minimal ledger

Prepaid balance + bounded debit mandate (per-debit cap, total cap,
expiry, revocable; no mandate, no debit) in
`contracts/BavibDebitLedger.sol`, Python mirror `src/bavib/debit.py`.
Blockchain ledger enforces/records mandates and debits for on-chain
assets; it cannot pull from a bank account or card — ACH/card/RTP/
FedNow/stablecoin research, returns/chargebacks, KYC/PCI boundaries:
[docs/DEBIT-PAYMENTS.md](docs/DEBIT-PAYMENTS.md).
**Unaudited, not deployed, no real money.**

## Exact claims and limits — read first

- **No absolute claim.** This is NOT "designed recoverable, unaudited", NOT designed PQ-safe, unaudited,
  NOT audited, NOT production-ready. Safer claim: designed so no single loss
  — device, tag, trait, provider — is intended to be final, with each loss
  mode to be tested.
- **Roster unproven.** The actual 21-variable roster is not final. Slots here
  are phone-first prospects with proof tiers labeled; a slot labeled partial
  or speculative counts toward any-7 with low advisory weight — risk plain.
- **Voice/speech do not count.** Voice/speech inputs are rejected by code.
- **Commitments only on-chain.** Blockchain-recordable records are hashes,
  commitments, and attestations only — **never raw biometrics, templates,
  raw signals, or private numbers**. Raw values are rejected by code.
- **Biometric = presence/consent signal, not a secret.** Traits are not
  secrets and cannot rotate. Hardware/liveness/family/weight are advisory
  scoring only under plain any-7, never blocking (Mr. Redd ruling).
- **IDs alone never count in the model.** Login/recovery calls must present
  each slot's enrolled commitment; that is a prototype gate only, NOT
  authentication (commitments are public). Production needs per-slot
  challenge-response signatures/attestations — not built, not claimed.
- Recovery is plain any-7-of-21 + delay + notice, cancellable during the
  delay; advisory scoring never blocks. Weakest-7 and correlation risk are
  plain, not solved claims.

## Layout

- `src/bavib/registry.py` — login 3 (Body+Device+Context, Knowledge recovery-only) + 7-of-21 recovery registry (core)
- `src/bavib/inputs.py` — 21-variable pool (4 families), login-set validation, adapters (stubs)
- `src/bavib/commitments.py` — commitment hashing / chain-record format
- `contracts/BavibRecoveryRegistry.sol` — on-chain mirror (reference, unaudited, not deployed)
- `contracts/BavibDebitLedger.sol` — minimal debit ledger (reference, unaudited, not deployed)
- `src/bavib/debit.py` — Python mirror tests execute
- `docs/PAYMENTS.md` — USDC/Polygon primary opening, Stripe disabled slot
- `src/bavib/payments.py` — payment config/guards, env names only
- `docs/DEBIT-PAYMENTS.md` — debit rails research, mandate design, risks
- `docs/PRICING.md` — $0.15/GB/month triple pricing, table, unknowns
- `src/bavib/pricing.py` — quote code (first GB free, triple $0.05)
- `docs/THEORY-LIST.md` — theories ranked by proof tier
- `docs/21-INPUTS.md` — 21 inputs in 4 families (8+7+2+4), phone-first, on-chain form
- `docs/21-VARIABLES-DECISION.md` — ranked 21-variable decision, 7-of-21
  plain any-7 gate overwriting 6+6 / 7-of-12, weakest-7 risk plain;
  decisions D2–D6 flagged for Mr. Redd, roster not final
- `index.html` — static GitHub Pages site (proprietary notice, exact claims)
- `docs/REVIEW-30-60.md` — 36-pass review log, findings/fixes/risks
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
52A CORRECTION: standalone recovery secret removed everywhere, not renamed. Roster now 20 (Body8 Device8 Knowledge1 Context4 (65C; earlier Device7 superseded)); replacement slot undecided, do not invent. 64A+B decided.
