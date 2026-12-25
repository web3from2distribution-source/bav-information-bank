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
from decimal import Decimal, InvalidOperation

BASE_PRICE_USD_PER_GB_MONTH = Decimal("0.05")
PRICE_MULTIPLIER = Decimal("3")
PRICE_USD_PER_GB_MONTH = BASE_PRICE_USD_PER_GB_MONTH * PRICE_MULTIPLIER  # 0.15
FREE_GB = Decimal("1")

def quote_usd(gigabytes) -> dict:
    """Quote storage. First GB free; each additional GB $0.15/month."""
    try:
        gb = Decimal(str(gigabytes))
    except (InvalidOperation, ValueError):
        raise ValueError("gigabytes must be a number") from None
    if not gb.is_finite() or gb < 0:
        raise ValueError("gigabytes must be finite and >= 0")
    billable = max(gb - FREE_GB, Decimal("0"))
    monthly = (billable * PRICE_USD_PER_GB_MONTH).quantize(Decimal("0.01"))
    return {
        "gigabytes": gb,
        "free_gb": FREE_GB,
        "billable_gb": billable,
        "base_price_usd_per_gb_month": BASE_PRICE_USD_PER_GB_MONTH,
        "price_multiplier": PRICE_MULTIPLIER,
        "price_usd_per_gb_month": PRICE_USD_PER_GB_MONTH,
        "monthly_usd": monthly,
        "yearly_usd": monthly * 12,
    }
