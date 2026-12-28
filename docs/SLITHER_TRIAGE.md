# Slither triage (deploy-prep)

Gate: `.github/workflows/slither.yml` runs Foundry build/test (`foundry.toml`, `test/foundry/Bavib.t.sol`), then Slither `--fail-medium`.

Fixed in code:

- `reentrancy-balance` (High) in `BavibDebitLedger.deposit`: credit and emit before `transferFrom` (CEI), and no balance-delta read after the external call. The token is constructor-pinned Polygon USDC (chain 137, 6 decimals), not fee-on-transfer/rebasing, so the received-amount delta check is not needed; a failed transfer reverts the credit.
- `uninitialized-local` (Medium x5) in `BavibRecoveryRegistry.propose`: counters/flags initialized explicitly.
- Reentrancy-events/benign ordering in ledger withdraw/revenue and governor deposit: state and events before external token calls.

Documented false positive by design (inline `slither-disable-next-line`):

- `divide-before-multiply` (Medium) in `BavSpaceGovernor.annualCharge`: ceil-to-whole-MB then per-MB price is the exact pricing rule.

Remaining Slither output is Low/Informational only. NOT_DEPLOYED: no deploy, signing, or verification submission.
