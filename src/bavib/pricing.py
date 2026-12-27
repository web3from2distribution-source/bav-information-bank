"""BAV Information Bank storage pricing. Proprietary; see LICENSE.

Existing space-governor design: first GB free, then $0.05/GB/month.
Triple price: $0.15/GB/month for billable GB above the free first GB.
Exact claim: designed PQ-safe/recoverable; NOT proven always recoverable
or impossible to lose. Unaudited. Costs/margins are unknown, not invented.

Ruling 76 storage mechanics: usage rounds UP to whole MB, $0.01 minimum
charge when billable, no refund, tax included in quoted price, and any
price/term change applies prospectively at renewal only (not retroactive).
NOT_DEPLOYED.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP

BASE_PRICE_USD_PER_GB_MONTH = Decimal("0.05")
PRICE_MULTIPLIER = Decimal("3")
PRICE_USD_PER_GB_MONTH = BASE_PRICE_USD_PER_GB_MONTH * PRICE_MULTIPLIER  # 0.15
FREE_GB = Decimal("1")
MB_PER_GB = Decimal("1000")
MINIMUM_MONTHLY_USD = Decimal("0.01")
TAX_INCLUDED = True
REFUNDABLE = False
RENEWAL_PROSPECTIVE_ONLY = True


def quote_usd(gigabytes) -> dict:
    """Quote storage: first GB free, then $0.15/GB/month (ruling 76)."""
    if isinstance(gigabytes, bool):
        raise ValueError("gigabytes must be a number")
    try:
        gb = Decimal(str(gigabytes))
    except (InvalidOperation, ValueError):
        raise ValueError("gigabytes must be a number") from None
    if not gb.is_finite() or gb < 0 or gb > Decimal("1000000000"):
        raise ValueError("gigabytes must be finite, >= 0, <= 1e9")
    total_mb = (gb * MB_PER_GB).to_integral_value(rounding=ROUND_CEILING)
    billable_mb = max(total_mb - FREE_GB * MB_PER_GB, Decimal("0"))
    billable = billable_mb / MB_PER_GB
    exact_monthly = billable * PRICE_USD_PER_GB_MONTH
    monthly = exact_monthly.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    minimum_applied = billable_mb > 0 and monthly < MINIMUM_MONTHLY_USD
    if minimum_applied:
        monthly = MINIMUM_MONTHLY_USD
    return {
        "gigabytes": gb,
        "total_mb_rounded_up": total_mb,
        "free_gb": FREE_GB,
        "billable_mb": billable_mb,
        "billable_gb": billable,
        "base_price_usd_per_gb_month": BASE_PRICE_USD_PER_GB_MONTH,
        "price_multiplier": PRICE_MULTIPLIER,
        "price_usd_per_gb_month": PRICE_USD_PER_GB_MONTH,
        "monthly_usd": monthly,
        "minimum_monthly_usd": MINIMUM_MONTHLY_USD,
        "minimum_applied": minimum_applied,
        "tax_included": TAX_INCLUDED,
        "refundable": REFUNDABLE,
        "renewal_prospective_only": RENEWAL_PROSPECTIVE_ONLY,
        "yearly_usd": (monthly * 12).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "monthly_micro_usd": int((monthly * 1_000_000).to_integral_value(rounding=ROUND_HALF_UP)),
    }
