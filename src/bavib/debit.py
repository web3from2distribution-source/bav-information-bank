"""Python mirror of contracts/BavibDebitLedger.sol for simulation.

Proprietary; see LICENSE. UNAUDITED, NOT DEPLOYED, NO REAL MONEY.
Solidity compile is unrun where solc is unavailable; this mirror is what
tests execute. Amounts are micro-USD (6-decimal stablecoin units).
Storage: $0.15/GB/month, first GB free. Primary rail: USDC on
Polygon (chain 137, 6 decimals) — see payments.py / docs/PAYMENTS.md.
Stripe slot disabled placeholder until credentials (env names only).
"""
from __future__ import annotations
from dataclasses import dataclass, field

PRICE_MICRO_PER_MILLI_GB = 150
FREE_MILLI_GB = 1_000


class DebitError(ValueError):
    pass


def _int(v, name):
    if isinstance(v, bool) or not isinstance(v, int):
        raise DebitError(f"{name} must be an int")
    return v
def _name(v, name):
    if not isinstance(v, str) or not v.strip():
        raise DebitError(f"{name} must be a non-empty string")
    return v

def quote_monthly_micro(milli_gb: int) -> int:
    if isinstance(milli_gb, bool) or not isinstance(milli_gb, int) or milli_gb < 0:
        raise DebitError("milli_gb must be a non-negative int")
    billable = max(milli_gb - FREE_MILLI_GB, 0) * PRICE_MICRO_PER_MILLI_GB
    return max(billable, 10_000) if billable else 0  # ruling 76 minimum


@dataclass
class Mandate:
    max_per_debit: int
    max_total: int
    expiry: int
    spent: int = 0
    active: bool = True


@dataclass
class DebitLedger:
    owner: str = "owner"
    treasury: str = "treasury"
    paused: bool = False
    accrued_revenue: int = 0
    prepaid: dict = field(default_factory=dict)
    mandates: dict = field(default_factory=dict)
    used_invoices: set = field(default_factory=set)
    used_payments: set = field(default_factory=set)
    events: list = field(default_factory=list)  # audit ledger mirror

    def deposit(self, payer: str, amount: int, payment_id: str = "") -> int:
        _name(payer, "payer"); _int(amount, "amount")
        if payment_id: _name(payment_id, "payment_id")
        if self.paused:
            raise DebitError("paused")
        if amount <= 0:
            raise DebitError("zero amount")
        if payment_id:
            key = (payer, payment_id)  # scoped: other payer same id is distinct
            if key in self.used_payments:  # retry never credits twice
                raise DebitError("duplicate payment")
            self.used_payments.add(key)
        self.prepaid[payer] = self.prepaid.get(payer, 0) + amount
        self.events.append(("Deposited", payer, payment_id, amount,
                            self.prepaid[payer]))
        return self.prepaid[payer]

    def withdraw_prepaid(self, payer: str, amount: int) -> int:
        _name(payer, "payer"); _int(amount, "amount")
        # Allowed while paused: pause must not trap payer funds.
        if amount <= 0:
            raise DebitError("zero amount")
        bal = self.prepaid.get(payer, 0)
        if bal < amount:
            raise DebitError("insufficient prepaid")
        self.prepaid[payer] = bal - amount
        self.events.append(("Withdrawn", payer, amount, self.prepaid[payer]))
        return self.prepaid[payer]

    def set_mandate(self, payer: str, max_per_debit: int, max_total: int,
                    expiry: int, now: int) -> Mandate:
        _name(payer, "payer")
        for v, n in ((max_per_debit,"max_per_debit"),(max_total,"max_total"),(expiry,"expiry"),(now,"now")): _int(v, n)
        if max_per_debit <= 0 or max_total < max_per_debit:
            raise DebitError("bad caps")
        if expiry <= now:
            raise DebitError("mandate expired")
        old = self.mandates.get(payer)
        spent = old.spent if old and old.active else 0  # replace never resets spent
        if spent > max_total: raise DebitError("new total cap below already-spent")
        m = Mandate(max_per_debit, max_total, expiry, spent=spent)
        self.mandates[payer] = m
        self.events.append(("MandateSet", payer, max_per_debit, max_total, expiry))
        return m

    def revoke_mandate(self, payer: str) -> None:
        _name(payer, "payer")
        m = self.mandates.get(payer)
        if not m or not m.active:
            raise DebitError("no mandate")
        m.active = False
        self.events.append(("MandateRevoked", payer, m.spent))

    def debit_storage(self, caller: str, payer: str, milli_gb: int,
                      invoice_id: str, now: int) -> int:
        _name(payer, "payer"); _int(now, "now")
        if caller != self.owner:
            raise DebitError("not owner")
        if self.paused:
            raise DebitError("paused")
        if not invoice_id:
            raise DebitError("zero invoice")
        if (payer, invoice_id) in self.used_invoices:  # scoped per payer
            raise DebitError("duplicate invoice")
        amount = quote_monthly_micro(milli_gb)
        if amount == 0:
            raise DebitError("zero amount: free tier needs no debit")
        m = self.mandates.get(payer)
        if not m or not m.active:
            raise DebitError("no mandate")
        if now >= m.expiry:
            raise DebitError("mandate expired")
        if amount > m.max_per_debit:
            raise DebitError("over per-debit cap")
        if amount > m.max_total - m.spent:
            raise DebitError("over total cap")
        bal = self.prepaid.get(payer, 0)
        if bal < amount:
            raise DebitError("insufficient prepaid")
        self.used_invoices.add((payer, invoice_id))
        m.spent += amount
        self.prepaid[payer] = bal - amount
        self.accrued_revenue += amount
        self.events.append(("Debited", payer, invoice_id, milli_gb, amount,
                            self.prepaid[payer], m.spent))
        return amount

    def withdraw_revenue(self, caller: str) -> int:
        if caller != self.owner:
            raise DebitError("not owner")
        if self.accrued_revenue == 0:
            raise DebitError("nothing accrued")
        amount, self.accrued_revenue = self.accrued_revenue, 0
        self.events.append(("RevenueWithdrawn", self.treasury, amount))
        return amount

    def set_paused(self, caller: str, paused: bool) -> None:
        if caller != self.owner:
            raise DebitError("not owner")
        self.paused = paused
        self.events.append(("Paused", paused))
