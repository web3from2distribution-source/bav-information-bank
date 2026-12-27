"""BAV Information Bank storage pricing. Proprietary; see LICENSE.

Rulings 25A/76: $0.45 per GB per year. Usage rounds up to whole MB;
the annual charge has a $0.01 minimum, includes tax, is non-refundable,
and changes apply prospectively at renewal only. NOT_DEPLOYED.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_CEILING

PRICE_USD_PER_GB_YEAR = Decimal("0.45")
MICRO_USD_PER_GB_YEAR = 450_000
MB_PER_GB = Decimal("1000")
MICRO_USD_PER_MB_YEAR = 450
MICRO_USD_PER_DOLLAR = 1_000_000
MINIMUM_ANNUAL_USD = Decimal("0.01")
MINIMUM_ANNUAL_MICRO_USD = 10_000
TAX_INCLUDED = True
REFUNDABLE = False
RENEWAL_PROSPECTIVE_ONLY = True


def quote_usd(gigabytes) -> dict:
    """Quote annual storage at $0.45/GB/year, rounded up to whole MB."""
    if isinstance(gigabytes, bool):
        raise ValueError("gigabytes must be a number")
    try:
        gb = Decimal(str(gigabytes))
    except (InvalidOperation, ValueError):
        raise ValueError("gigabytes must be a number") from None
    if not gb.is_finite() or gb < 0 or gb > Decimal("1000000000"):
        raise ValueError("gigabytes must be finite, >= 0, <= 1e9")

    total_mb = (gb * MB_PER_GB).to_integral_value(rounding=ROUND_CEILING)
    annual_micro_usd = int(total_mb) * MICRO_USD_PER_MB_YEAR
    minimum_applied = total_mb > 0 and annual_micro_usd < MINIMUM_ANNUAL_MICRO_USD
    if minimum_applied:
        annual_micro_usd = MINIMUM_ANNUAL_MICRO_USD

    return {
        "gigabytes": gb,
        "total_mb_rounded_up": total_mb,
        "billable_mb": total_mb,
        "billable_gb": total_mb / MB_PER_GB,
        "price_usd_per_gb_year": PRICE_USD_PER_GB_YEAR,
        "annual_usd": Decimal(annual_micro_usd) / MICRO_USD_PER_DOLLAR,
        "annual_micro_usd": annual_micro_usd,
        "minimum_annual_usd": MINIMUM_ANNUAL_USD,
        "minimum_applied": minimum_applied,
        "tax_included": TAX_INCLUDED,
        "refundable": REFUNDABLE,
        "renewal_prospective_only": RENEWAL_PROSPECTIVE_ONLY,
    }
