"""Simulation: LOGIN 3 (Body+Device+Context, Knowledge recovery-only)
vs RECOVERY plain any-7-of-21 (advisory scoring only) + pricing.
Design logic only; proves nothing about real sensors/recovery."""
import sys, itertools, math
sys.path.insert(0, "src")
from bavib.inputs import SLOTS, FAMILY_COUNTS, EXAMPLE_LOGIN_SET, LOGIN_FAMILY_ORDER
from bavib.pricing import quote_usd
print("families:", FAMILY_COUNTS, "sum", sum(FAMILY_COUNTS.values()))
login_shapes = math.prod(FAMILY_COUNTS[f] for f in LOGIN_FAMILY_ORDER)
print(f"LOGIN: exactly 3, 1 Body + 1 Device + 1 Context; {login_shapes} sets, example {EXAMPLE_LOGIN_SET}")
print("LOGIN: Knowledge recovery-only, never login.")

def advisory_strong(combo, threshold=60):
    fams = {s.family for s in combo}
    return (sum(s.default_weight for s in combo) >= threshold
            and any(s.is_hardware for s in combo) and any(s.is_liveness for s in combo)
            and len(fams) >= 3)

combos = list(itertools.combinations(SLOTS, 7))
strong = [c for c in combos if advisory_strong(c)]
print(f"RECOVERY plain any-7: {len(combos)}/{len(combos)} seven-sets mount to recover; "
      f"advisory-strong {len(strong)}/{len(combos)} (shown, never blocking)")
weakest7 = sorted(SLOTS, key=lambda s: s.default_weight)[:7]
print("weakest 7 weight:", sum(s.default_weight for s in weakest7),
      "advisory_strong:", advisory_strong(weakest7),
      "mounts to recover: True", [s.slot_id for s in weakest7])
print("weakest-7 RISK PLAIN: attacker picks easiest 7; delay/notice/cancel + "
      "revocation are the remaining guards. Correlation not modeled.")
for gb in (1, 10, 100, 1000):
    q = quote_usd(gb)
    print(f"PRICE {gb} GB: billable {q['billable_gb']} GB x $0.15 = "
          f"${q['monthly_usd']}/month, ${q['yearly_usd']}/year (first GB free, triple $0.05)")
print("note: designed PQ-safe/recoverable, NOT proven always recoverable; margins unknown.")
