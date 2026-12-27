# Pricing — current ruling 25A/76 (NOT_DEPLOYED)

## Current rate and formula

The sole current storage price is **$0.45 per GB per year**. There is no
free first-GB allowance. Usage rounds up to whole MB. For nonzero storage,
the annual amount in micro-USD is `max(rounded_MB × 450, 10,000)`;
zero storage quotes zero. The $0.01 minimum applies only to nonzero
storage. Tax is included, charges are non-refundable, and price/term
changes apply prospectively at renewal only.

`src/bavib/pricing.py:quote_usd` and
`src/bavib/debit.py:quote_annual_micro` implement the quote. The Solidity
references use `quoteAnnualMicro` with the input in rounded-up MB
(`milliGb`). No deployment is authorized.

| Storage | Rounded MB | Annual price |
|---:|---:|---:|
| 0 GB | 0 | $0.00 |
| 1 GB | 1,000 | $0.45 |
| 10 GB | 10,000 | $4.50 |
| 100 GB | 100,000 | $45.00 |
| 1,000 GB | 1,000,000 | $450.00 |
| 1 MB | 1 | $0.01 (minimum) |

Fractional examples follow the same rule: 1.001 GB rounds up to 1,001 MB
and quotes $0.45045/year; 1 byte rounds up to 1 MB and quotes the $0.01
minimum. The code and tests preserve micro-USD precision.

## Scope and limits

Price is not evidence for PQ safety, recoverability, security, or profit.
The weakest-7 risk remains plain; loss-mode testing and independent review
are incomplete. Costs, margins, provider rates, payment fees, and any
legal/commercial terms beyond the rulings above remain unknown. This is a
local research quote only: no payment or deployment has occurred.

Historical monthly pricing and first-GB-free examples are superseded by
the current rate and mechanics above; they must not be presented as
current.
