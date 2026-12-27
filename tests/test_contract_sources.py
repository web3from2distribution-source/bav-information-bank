"""Offline source-level regressions for the local-only Solidity references."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_contracts_follow_annual_price_and_do_not_retain_monthly_api():
    debit = (ROOT / "contracts/BavibDebitLedger.sol").read_text()
    registry = (ROOT / "contracts/BavibRecoveryRegistry.sol").read_text()
    governor = (ROOT / "contracts/BavSpaceGovernor.sol").read_text()

    assert "quoteAnnualMicro" in debit
    assert "PRICE_MICRO_PER_MILLI_GB_YEAR = 450" in debit
    assert "quoteAnnualMicro" in registry
    assert "PRICE_MICRO_PER_MILLI_GB_YEAR = 450" in registry
    assert "annualCharge" in governor
    assert "PRICE_MICRO_USD_PER_MB_YEAR = 450" in governor
    for source in (debit, registry, governor):
        assert "NOT_DEPLOYED" in source or "not deployed" in source.lower()
        assert "quoteMonthly" not in source
        assert "PRICE_PER_GB_MONTH" not in source


def test_space_governor_charge_period_and_due_state_guard():
    source = (ROOT / "contracts/BavSpaceGovernor.sol").read_text()
    assert "uint256 public constant YEAR_SECONDS = 365 days" in source
    assert "block.timestamp >= stored.lastCharged + YEAR_SECONDS" in source
    assert "block.timestamp >= stored.lastCharged + YEAR_SECONDS" in source
    assert "if (stored.bytesStored == 0) return true" in source
