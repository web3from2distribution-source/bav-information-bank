# Historical review 30–60 — 36 passes, 2026-12-24

This dated review is not a current implementation inventory. Its prior
pricing, roster, and test claims were superseded by later rulings and
must not be relied on for current pricing or deployment readiness.

Proof-first. Rulings held: login 3 Body+Device+Context chosen from 21,
Knowledge recovery-only, plain any-7-of-21 recovery, current
$0.45/GB/year pricing under rulings 25A/76, USDC Polygon primary /
Stripe placeholder, proprietary. No deployment, gas, signing, release,
or external contact.

Severity: C critical, H high, M medium, L low. FP = false positive.

| # | Pass lens | Finding | Action |
|---|---|---|---|
| 1 | Login shape | 224 sets correct | none |
| 2 | Knowledge login | rejected all paths | none |
| 3 | Login proof | C: IDs alone logged in | FIX proofs required; caveat public commitment ≠ auth |
| 4 | Recovery proof | C: IDs alone recovered | FIX proofs required, same caveat |
| 5 | Any-7 gate | weakest-7 mounts, ruled | labeled plain, advisory only |
| 6 | Advisory scoring | 58,541/116,280 strong, sim ok | none |
| 7 | Config weakening | H: min_presented/total/delay-TTL configurable | FIX fixed 7/21, ranges, TTL>delay |
| 8 | Duplicate presented | guarded | type guard added |
| 9 | Proposal overwrite | pending guarded, id reuse allowed | FIX id never reusable, empty rejected |
| 10 | Recovery replay | H: same 7 re-proposed after execute | FIX presented revoked + other pendings cancelled |
| 11 | Revocation in delay | Python blocks; Solidity did not | FIX Solidity stores presented, re-verifies |
| 12 | Commitment reuse | same hash many slots | FIX rejected |
| 13 | Raw-data scan | H: nested/camel/variant bypass | FIX recursive normalized scan |
| 14 | Chain record | arbitrary event, bool ts | FIX allowlist + int ts |
| 15 | Commitment domain | empty domain accepted | FIX identifier + salt≠attest |
| 16 | Adapter replay | deterministic unsalted, any token | FIX challenge+account bound, token ≥16 |
| 17 | Voice exclusion | slot + payload rejected | none |
| 18 | Gmail root | payload rejected; variant bypass | FIX via pass 13 |
| 19 | Historical pricing table | Superseded by rulings 25A/76 | current $0.45/GB/year; see docs/PRICING.md |
| 20 | Historical pricing rounding | Superseded by rulings 25A/76 | whole-MB annual quote and $0.01 minimum |
| 21 | Debit mandate caps | per/total/expiry/revoke ok | none |
| 22 | Mandate replace | spent reset to 0 | FIX spent carries (Py+Sol) |
| 23 | Invoice duplicate | global collision across payers | FIX scoped per payer (Py+Sol) |
| 24 | Payment duplicate | global collision / front-run grief | FIX scoped per payer (Py+Sol) |
| 25 | Debit types | bool amount = 1 accepted | FIX int/name validation |
| 26 | Pause traps funds | withdraw allowed paused | none, tested |
| 27 | Revenue vs prepaid | owner accrued only | none, tested |
| 28 | USDC preflight | chain/token/decimals exact | bool guards added |
| 29 | Stripe placeholder | whitespace counted as credentials | FIX strip; still disabled |
| 30 | Payment methods | mutable dicts, all disabled | FIX mappingproxy, checkout refuses |
| 31 | Solidity recovery | zero slot/commitment, >21, bad config | FIX zero/count/config guards |
| 32 | Solidity debit | single owner, no transfer | FIX two-step owner; multisig still unruled |
| 33 | Claims scan | stale cross-minimum/theory wording | FIX README + THEORY-LIST any-7 plain |
| 34 | Site | buttons no type; headline/pricing correct | FIX type=button; a11y labels present |
| 35 | License/secrets | proprietary SPDX; no secret values found (mnemonic hit = denylist FP) | none |
| 36 | Mutants/adversarial | 3/5 killed; 2 message-only FP survived; real Knowledge+duplicate mutants killed (1 failure) | tests added |

## Tests
24 → 32 tests, all pass. Sim unchanged counts. Mutants in /tmp copies only.

## Remaining risks / unknowns (not fixed, need ruling or audit)
- CRITICAL design gap: no real per-slot challenge-response authentication;
  commitment-match is a model gate only. Do not deploy as auth.
- Weakest-7 / correlation / coercion: ruled any-7, delay+notice only guard.
- Solidity uncompiled here (no solc/forge); owner single-key in recovery
  registry; debit owner multisig, refund, licensing/KYC, Stripe credentials
  unruled. USDC address must be re-verified on-chain before any deploy.
- Roster/proof tiers unproven; speculative slots count toward any-7.
- Margins/costs unknown; no profit claim.
