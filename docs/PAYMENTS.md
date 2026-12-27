# Payments — USDC on Polygon primary, Stripe slot disabled

Proprietary. **Unaudited, not deployed, no real money.** Nothing here
charges anyone. No credentials in this repo, ever.

Mr. Redd, word for word: "okay so until i get the stripe credentials
leave an opening in the app that primarily accepts usdc on the polygon
network."

## The opening (what the app shows)

| Method | State | Notes |
|---|---|---|
| **USDC on Polygon** | **Primary opening** | Prepaid into debit ledger, bounded mandate. Contract unaudited/not deployed, so checkout is disabled until audited deployment. |
| Stripe (card / ACH debit / wallets) | Disabled placeholder | Slot + env names only until Mr. Redd provides credentials via secure vault/deployment secrets. No keys sought in chat/repo. |
| PayPal | Later option | Not integrated. |
| Google Pay | Later option | Wallet button via a processor (e.g. Stripe), not a processor itself. |

Config/code: `src/bavib/payments.py` (`PAYMENT_METHODS`,
`validate_usdc_polygon`, `stripe_status` — reports env names present,
never values; `start_checkout` refuses every rail today),
`.env.example` (names only: `STRIPE_SECRET_KEY`,
`STRIPE_PUBLISHABLE_KEY`, `STRIPE_WEBHOOK_SECRET`, all empty).

## Primary rail: USDC on Polygon

- Chain: Polygon PoS, **chain ID 137**. Token: native USDC
  **`0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359`**, **6 decimals**
  (1 USDC = 1,000,000 units = $1.00 quote unit).
- Flow (future, after audit): payer approves bounded USDC amount →
  `deposit(paymentId, amount)` credits prepaid → payer sets bounded
  mandate (per-debit cap, total cap, expiry, revocable) → operator
  `debitStorage` at **$0.45/GB/year** (10 GB = 4.50 USDC before any
  MB-rounding adjustment) → events are the ledger. Unused prepaid withdrawable anytime;
  pause blocks debits, never traps prepaid.
- Guards: constructor fails closed on wrong chain/token/decimals;
  duplicate `paymentId` deposit reverts (retry/race never credits
  twice); duplicate invoice debit reverts; received-amount checked
  (fee-on-transfer rejected); reentrancy guard; bounded approval
  only, never unlimited — UI must say so plainly.
- **Pre-deploy verification (required, not done):** re-verify on-chain
  that the address above is Circle native USDC on Polygon (symbol,
  decimals 6, issuer), confirm chain 137 in wallet UI, simulate
  deposit/debit/revoke on a fork/testnet, independent audit, owner
  multisig ruling, refund/licensing/KYC counsel. Address in code is
  not proof by itself.
- Risks plain: wrong-network/wrong-token user loss, USDC issuer
  freeze/depeg, owner-key trust, gas in POL, irreversible transfers
  (refund = new payment), mandate UX wide-cap trickery.

## Stripe slot (disabled)

When credentials exist: server-side only secret key, publishable key
in client, webhook signature verification, hosted fields (no card
data stored), ACH/card debit authorization + return/chargeback rules
in [DEBIT-PAYMENTS.md](DEBIT-PAYMENTS.md). Fiat settlement may credit
prepaid only after settlement clears return risk per policy ruling.
Until then the button stays disabled and labeled placeholder.

## Exact claims

Designed PQ-safe/recoverable storage at the current $0.45/GB/year price —
**not proven always recoverable, not audited, not deployed, no real money.**
Next step: Mr. Redd Stripe credentials via secure route when ready,
or audit + deploy ruling for USDC rail first.
