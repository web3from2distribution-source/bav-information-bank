"""BAV Information Bank storage pricing. Proprietary; see LICENSE.

Mr. Redd, word for word: "yes, but any of the 21 can be conclude to mount
to 7 varioables in order to recover the account, which i need to make sure
that we write a price and everything so we know how we are going to make
money chaging triple the price for gb because its pq-safe an can always be
recovered at anytime."

Existing space-governor design: first GB free, then $0.05/GB/month.
Triple price: $0.15/GB/month for billable GB above the free first GB.
Exact claim: designed PQ-safe/recoverable; NOT proven always recoverable
or impossible to lose. Unaudited. Costs/margins are unknown, not invented.
"""
from __future__ import annotations
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

BASE_PRICE_USD_PER_GB_MONTH = Decimal("0.05")
PRICE_MULTIPLIER = Decimal("3")
PRICE_USD_PER_GB_MONTH = BASE_PRICE_USD_PER_GB_MONTH * PRICE_MULTIPLIER  # 0.15
FREE_GB = Decimal("1")

def quote_usd(gigabytes) -> dict:
    """Quote storage. First GB free; each additional GB $0.15/month."""
    if isinstance(gigabytes, bool):
        raise ValueError("gigabytes must be a number")
    try:
        gb = Decimal(str(gigabytes))
    except (InvalidOperation, ValueError):
        raise ValueError("gigabytes must be a number") from None
    if not gb.is_finite() or gb < 0 or gb > Decimal("1000000000"):
        raise ValueError("gigabytes must be finite, >= 0, <= 1e9")
    billable = max(gb - FREE_GB, Decimal("0"))
    exact_monthly = billable * PRICE_USD_PER_GB_MONTH
    monthly = exact_monthly.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "gigabytes": gb,
        "free_gb": FREE_GB,
        "billable_gb": billable,
        "base_price_usd_per_gb_month": BASE_PRICE_USD_PER_GB_MONTH,
        "price_multiplier": PRICE_MULTIPLIER,
        "price_usd_per_gb_month": PRICE_USD_PER_GB_MONTH,
        "monthly_usd": monthly,
        "yearly_usd": (exact_monthly * 12).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "monthly_micro_usd": int((exact_monthly * 1_000_000).to_integral_value(rounding=ROUND_HALF_UP)),
    }
