"""Deterministic boundary/property checks for ruling 25A/76 pricing."""
from __future__ import annotations

import random
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bavib.debit import quote_annual_micro
from bavib.pricing import quote_usd
from bavib.rulings import quote_micro_usd


def main() -> None:
    rng = random.Random(25076)
    sizes = [0, 1, 999_999, 1_000_000, 1_000_001, 1_000_000_000]
    sizes.extend(rng.randrange(0, 1_000_000_000_000_000_001) for _ in range(10_000))
    sizes.sort()

    previous_quote = 0
    for size_bytes in sizes:
        gb = Decimal(size_bytes) / Decimal(1_000_000_000)
        quote = quote_usd(gb)
        rounded_mb = (size_bytes + 999_999) // 1_000_000
        debit_quote = quote_annual_micro(rounded_mb)
        ruling_quote = quote_micro_usd(size_bytes) if size_bytes else 0
        assert quote["total_mb_rounded_up"] == rounded_mb
        assert quote["annual_micro_usd"] == debit_quote == ruling_quote
        assert quote["annual_micro_usd"] >= previous_quote
        previous_quote = quote["annual_micro_usd"]

    print(f"pricing fuzz ok: {len(sizes)} sizes; seed=25076")


if __name__ == "__main__":
    main()
