"""Simulation: 21 options / 4 families, 7-of-21 weakest-set / loss tolerance under weighted threshold.
Design logic only; proves nothing about real sensors."""
import sys, itertools
sys.path.insert(0, "src")
from bavib.inputs import SLOTS, FAMILY_COUNTS
print("families:", FAMILY_COUNTS, "sum", sum(FAMILY_COUNTS.values()))

def ok(combo, threshold=60):
    fams = {s.family for s in combo}
    return (sum(s.default_weight for s in combo) >= threshold
            and any(s.is_hardware for s in combo) and any(s.is_liveness for s in combo)
            and len(fams) >= 3)  # >=3 of 4 families

for k in (7,):  # 7-of-21 ruling; k<7 no longer a recovery shape
    combos = list(itertools.combinations(SLOTS, k))
    good = [c for c in combos if ok(c)]
    print(f"k={k}: {len(good)}/{len(combos)} sets pass weighted+cross-minimums "
          f"(any-{k} unweighted would pass {len(combos)}/{len(combos)})")
weakest7 = sorted(SLOTS, key=lambda s: s.default_weight)[:7]
print("weakest 7 weight:", sum(s.default_weight for s in weakest7),
      "passes:", ok(weakest7), [s.slot_id for s in weakest7])
print("weakest-7 risk: plain any-7 would accept the weakest set; weighted+cross-minimums reject it (above).")
print("note: correlation/independence not modeled; roster unproven.")
