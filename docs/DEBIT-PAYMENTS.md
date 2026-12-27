# Debit payments — research + minimal ledger design

Proprietary. Research prototype: **unaudited, not deployed, no real
money.** Nothing here moves funds. Legal/licensing review required
before any real debit.

Mr. Redd, word for word: "okay, and after your done start looking at
debit payments and writing a minimal smart-contract to be inside the
bav information bank. Using he blockchain ledger to manage assets
diligently."

Credit first: bounded authority fits debit exactly — a mandate is a
permit: cap, expiry, revocable, default-deny. Addition: the blockchain
ledger can enforce/record that mandate for on-chain assets; it cannot
pull from a bank account or card. Fiat rails keep their own rules,
returns, and chargebacks off-chain.

## Rails, proof-first

| Rail | Pull or push | Authorization | Revocation / dispute | Finality |
|---|---|---|---|---|
| ACH debit | Pull | Written/similarly-authenticated authorization: type, amount or how determined, timing, receiver, account, date, how to revoke; copy to consumer, retained 2 years after it ends | Revoke with originator stops future debits; unauthorized/not-per-terms consumer debits returnable up to 60 days after settlement with written statement (R07/R10/R11) | Not final on settlement; returns possible |
| Debit card | Merchant collects | Stored-credential consent + network flagging of merchant-initiated charges | Regulation E error resolution: notice within 60 days of statement; bank investigates 10 business days, up to 45/90 with provisional credit | Chargeback/return risk remains |
| RTP / FedNow | **Credit push only — no pull** | Payer instructs own bank; Request for Payment only asks, payer decides each time | Return request possible, receiving bank need not return | Seconds, final once sent |
| Stablecoin (ERC-20) | Pull within allowance | Payer approves spender cap on-chain; bounded approval, never unlimited | Revoke = set allowance 0, effective once confirmed; past transfers not reversed | Atomic, irreversible; refund is a new payment |
| Prepaid balance (this design) | Debit inside contract | Payer deposits + creates mandate (per-debit cap, total cap, expiry) | Revoke mandate stops future debits instantly; unused prepaid withdrawable | Ledger-final inside contract; funding rail risk stays off-chain |

Sources (public, checked 2026-12-24): Nacha authorization/return
summaries https://straddle.com/learn/ach-authorization ;
RTP/FedNow credit-push + Request for Payment
https://straddle.com/learn/rtp-vs-fednow ; card storage/PCI
https://stripe.com/resources/more/how-to-store-customer-card-information-a-quick-guide-to-staying-compliant ;
ERC-20 bounded approval/revoke
https://reclack.com/guide/erc20-approval-bounded-allowance-revoke .
Secondary summaries — primary rulebooks (Nacha, Reg E, network rules)
govern before launch.

## KYC / PCI boundaries

- **Never store card data.** No PAN/CVV/PIN in this repo, site, chain,
  or logs. Card debit, if ever offered, goes through a PCI-compliant
  processor's hosted fields; BAVIB keeps only a processor token.
  Sensitive authentication data is never stored after authorization.
- **ACH account numbers likewise stay with the processor/bank**, not
  on-chain. Chain records mandates/debits by address + invoice id only.
- **KYC/AML/money-transmission:** holding prepaid balances or moving
  customer funds can trigger licensing, KYC, sanctions, tax, and
  consumer-protection duties depending on structure/jurisdiction.
  Unknown, unruled — counsel + licensed partner required. The contract
  does not solve this; code is not a license.
- **No custody overclaim:** contract holds prepaid tokens; owner pause
  + treasury revenue withdrawal are trust points, named plainly.
  Multisig/timelock for owner is a pre-launch decision, not done.

## What the blockchain ledger can / cannot do

Can: enforce cap/expiry/revocation before every debit, reject duplicate
invoice ids, keep an auditable event ledger (deposit, mandate, debit,
revoke, withdraw), make revocation effective same-block, prove what
was authorized when.
Cannot: debit a bank/card, stop an ACH return or card chargeback,
reverse a settled stablecoin transfer, verify identity/KYC, guarantee
the off-chain storage was delivered, or make an unaudited contract safe.

## Minimal contract: contracts/BavibDebitLedger.sol

- Pricing in code: **$0.45/GB/year**, rounded up to MB; 450 micro-USD
  per milli-GB, with a $0.01 minimum for nonzero storage (10 GB = $4.50,
  100 GB = $45.00).
- `deposit` prepaid (bounded ERC-20 approval; received-amount checked,
  fee-on-transfer tokens rejected), `withdrawPrepaid` anytime —
  **pause blocks debits, never traps payer funds**.
- `setMandate(maxPerDebit, maxTotal, expiry)` payer-only;
  `revokeMandate` immediate for future debits.
- `debitStorage(payer, milliGb, invoiceId)` owner-operator only, annual
  amount computed by contract quote (operator cannot invent amount), checks
  mandate active/unexpired/caps/prepaid, duplicate invoice reverts.
- `withdrawRevenue` accrued debits only — owner cannot take prepaid.
- Reentrancy guard, checks-effects-interactions, events for every move.
- Python mirror `src/bavib/debit.py` is what tests execute; **Solidity
  compile unrun where solc unavailable, labeled unrun.**

## Risks / next step

Risks: owner key compromise (pause/revenue/operator debit within
mandates), token issuer freeze/depeg, mandate UX tricking users into
wide caps, off-chain funding returns credited too early, licensing.
Next step: Mr. Redd ruling on funding rail (stablecoin-only vs
processor ACH/card crediting prepaid), owner multisig, refund policy
for debited-but-undelivered storage — then audit before any real money.
