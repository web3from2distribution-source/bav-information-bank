# Pricing — triple per GB, PQ-safe recoverable design

Mr. Redd, word for word: "yes, but any of the 21 can be conclude to mount
to 7 varioables in order to recover the account, which i need to make sure
that we write a price and everything so we know how we are going to make
money chaging triple the price for gb because its pq-safe an can always be
recovered at anytime."

## The price

- Existing space-governor design: **first GB free, then $0.05/GB/month**.
- **Triple price: $0.15/GB/month** (3 × $0.05) for each billable GB above
  the free first GB, prepaid. Reason stated by Mr. Redd: PQ-safe design +
  recoverable design (any 7 of 21 mount to recover).
- Formula: `monthly = max(GB - 1, 0) × $0.15`; `yearly = monthly × 12`.
  Code: `src/bavib/pricing.py` (`quote_usd`), Solidity mirror
  `quoteMonthlyCents` in `contracts/BavibRecoveryRegistry.sol`.

| Storage | Billable GB | Monthly | Yearly |
|---|---|---|---|
| 1 GB | 0 (first GB free) | **$0.00** | **$0.00** |
| 10 GB | 9 | **$1.35** | **$16.20** |
| 100 GB | 99 | **$14.85** | **$178.20** |
| 1,000 GB | 999 | **$149.85** | **$1,798.20** |

## What the price covers (design intent)

Sealed-box storage space governed per GB, login-3 access
(Body+Device+Context chosen from the 21, Knowledge recovery-only), and the
7-of-21 recovery possibility (any 7 variables mount to recover, advisory
weight/family scoring shown, delay+notice/cancellable). No server
biometrics/templates; commitments only on-chain.

## Exact claims — plain

- **Designed PQ-safe/recoverable. NOT proven "always recoverable",
  NOT proven "impossible to lose", unaudited, not deployed.** Those words
  must not be sold as results until loss-mode testing + independent audit
  sign the exact claim.
- **Weakest-7 risk plain:** plain any-7 means the easiest 7 can recover
  (weakest 7 recomputed 46, advisory-weak). Delay/notice/cancel and revocation
  are the remaining guards; correlation is not modeled.
- **Margins unknown.** Storage, bandwidth, support, payment, chain/gas and
  audit costs are not established here — no invented costs, no profit claim.
  Price is set; margin must be proven with real provider quotes before sale.
- Taxes, payment fees, refunds, overage/rounding (whole GB vs fractional),
  and price-change notice are **not yet ruled** — flag for Mr. Redd before
  charging anyone.
