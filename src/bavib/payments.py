"""Payment opening config for BAV Information Bank.

Proprietary; see LICENSE. UNAUDITED, NOT DEPLOYED, NO REAL MONEY.

Mr. Redd: "until i get the stripe credentials leave an opening in the
app that primarily accepts usdc on the polygon network."

Primary rail: USDC on Polygon PoS (chain 137), prepaid into the debit
ledger under a bounded mandate. Stripe is a disabled placeholder slot
until credentials exist — env var NAMES only, never values in code.
PayPal / Google Pay are later options (GPay rides a processor such as
Stripe; it is not a processor itself). No credentials are sought here.
"""
from __future__ import annotations
from types import MappingProxyType

# Primary rail — verify token/chain on-chain again before any deploy.
POLYGON_CHAIN_ID = 137
USDC_POLYGON = "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359"
USDC_DECIMALS = 6  # 1 USDC = 1_000_000 micro units = $1.00 quote unit

# Stripe slot: disabled until credentials. Names only, no values.
STRIPE_ENV_NAMES = ("STRIPE_SECRET_KEY", "STRIPE_PUBLISHABLE_KEY",
                    "STRIPE_WEBHOOK_SECRET")

PAYMENT_METHODS = tuple(MappingProxyType(m) for m in (
    {"id": "usdc_polygon", "label": "USDC on Polygon", "primary": True,
     "enabled": False,  # opening only: contract unaudited/not deployed
     "status": "primary opening — unaudited, not deployed, no real money"},
    {"id": "stripe", "label": "Stripe (card / ACH debit / wallets)",
     "primary": False, "enabled": False,
     "status": "disabled placeholder until Stripe credentials exist"},
    {"id": "paypal", "label": "PayPal", "primary": False, "enabled": False,
     "status": "later option, not integrated"},
    {"id": "gpay", "label": "Google Pay", "primary": False, "enabled": False,
     "status": "later option via processor (e.g. Stripe), not a processor"},
))


class PaymentError(ValueError):
    pass


def validate_usdc_polygon(chain_id: int, token: str, decimals: int) -> None:
    """Preflight guard: exact chain + token + decimals, or reject.

    Wrong-chain / wrong-token / bridged-lookalike deposits are the
    classic loss here; fail closed before any future deploy/deposit.
    """
    if isinstance(chain_id, bool) or not isinstance(chain_id, int) or chain_id != POLYGON_CHAIN_ID:
        raise PaymentError(f"wrong chain {chain_id}, need Polygon 137")
    if not isinstance(token, str) or token.lower() != USDC_POLYGON.lower():
        raise PaymentError("wrong token, need Polygon native USDC")
    if isinstance(decimals, bool) or decimals != USDC_DECIMALS:
        raise PaymentError(f"wrong decimals {decimals}, need 6")


def stripe_status(env: dict) -> dict:
    """Report Stripe slot state from env NAMES present. Never echoes values."""
    missing = [n for n in STRIPE_ENV_NAMES if not str(env.get(n) or "").strip()]
    return {"enabled": False,  # stays disabled until reviewed integration
            "credentials_present": not missing,
            "missing_env_names": missing,
            "status": ("disabled placeholder until Stripe credentials exist"
                       if missing else
                       "credentials present; integration still disabled "
                       "until reviewed/audited")}


def start_checkout(method_id: str) -> None:
    """Every rail is an opening only today: nothing charges anyone."""
    known = {m["id"] for m in PAYMENT_METHODS}
    if method_id not in known:
        raise PaymentError(f"unknown payment method {method_id!r}")
    raise PaymentError(
        f"{method_id} is not live: unaudited, not deployed, no real money")
