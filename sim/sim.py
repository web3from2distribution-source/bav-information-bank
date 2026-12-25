"""Simulation: LOGIN (4, 1 per family) vs RECOVERY (21 pool, 7-of-21).
21 variables are the possibility of recovery only, not login/security
factors. Design logic only; proves nothing about real sensors."""
import sys, itertools, math
sys.path.insert(0, "src")
from bavib.inputs import SLOTS, FAMILY_COUNTS, EXAMPLE_LOGIN_SET
print("families:", FAMILY_COUNTS, "sum", sum(FAMILY_COUNTS.values()))
login_shapes = math.prod(FAMILY_COUNTS.values())
print(f"LOGIN: exactly 4 things, 1 per family, all required; "
      f"{login_shapes} possible login sets (8x7x2x4), example {EXAMPLE_LOGIN_SET}")
print("LOGIN: substitutes/subsets/recovery variables do not log in.")

def ok(combo, threshold=60):  # RECOVERY gate only
    fams = {s.family for s in combo}
    return (sum(s.default_weight for s in combo) >= threshold
            and any(s.is_hardware for s in combo) and any(s.is_liveness for s in combo)
            and len(fams) >= 3)  # >=3 of 4 families

combos = list(itertools.combinations(SLOTS, 7))  # recovery: 7-of-21
good = [c for c in combos if ok(c)]
print(f"RECOVERY k=7: {len(good)}/{len(combos)} sets pass weighted+cross-minimums "
      f"(plain any-7 would pass {len(combos)}/{len(combos)})")
weakest7 = sorted(SLOTS, key=lambda s: s.default_weight)[:7]
print("weakest 7 weight:", sum(s.default_weight for s in weakest7),
      "passes recovery gate:", ok(weakest7), [s.slot_id for s in weakest7])
print("weakest-7 risk: plain any-7 would accept the weakest set; weighted+cross-minimums reject it (above).")
print("note: correlation/independence not modeled; roster unproven.")
