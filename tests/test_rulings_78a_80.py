import itertools,pathlib
from bavib.inputs import SLOTS
from bavib.debit import quote_monthly_micro
from bavib.pricing import quote_usd
def test_weakest7_recomputed_46():
    combos=[c for c in itertools.combinations(SLOTS,7) if sum(s.family.lower().startswith("body") for s in c)>=2]
    m=min(combos,key=lambda c:sum(s.default_weight for s in c))
    assert sum(s.default_weight for s in m)==46
    assert sum(s.family.lower().startswith("body") for s in m)>=2
def test_ruling76_minimum_consistent():
    assert quote_usd("1.001")["monthly_micro_usd"]==10_000
    assert quote_monthly_micro(1001)==10_000
    assert quote_monthly_micro(1000)==0
def test_rulings_78a_80_recorded():
    t=pathlib.Path("docs/RULINGS-78A-80.md").read_text()
    for s in ["78A","ESTP9","79","dbprecept","80","HELD","Tim EVM replaces Luna","Hezuendama","NOT_DEPLOYED"]: assert s in t
