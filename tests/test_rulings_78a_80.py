import itertools,pathlib,subprocess,sys
from bavib.inputs import SLOTS
from bavib.debit import quote_annual_micro
from bavib.pricing import quote_usd
def test_weakest7_recomputed_46():
    combos=[c for c in itertools.combinations(SLOTS,7) if sum(s.family.lower().startswith("body") for s in c)>=2]
    m=min(combos,key=lambda c:sum(s.default_weight for s in c))
    assert sum(s.default_weight for s in m)==46
    assert sum(s.family.lower().startswith("body") for s in m)>=2
def test_ruling76_minimum_consistent():
    assert quote_usd("0.001")["annual_micro_usd"]==10_000
    assert quote_usd("1.001")["annual_micro_usd"]==450_450
    assert quote_annual_micro(1001)==450_450
    assert quote_annual_micro(1000)==450_000
    assert quote_annual_micro(0)==0
def test_rulings_78a_80_recorded():
    t=pathlib.Path("docs/RULINGS-78A-80.md").read_text()
    for s in ["78A","ESTP9","79","dbprecept","80","HELD","Tim EVM replaces Luna","Hezuendama","NOT_DEPLOYED"]: assert s in t
def test_wots_factory_size_and_unknown_values_are_not_invented():
    t=pathlib.Path("docs/RULINGS-78A-80.md").read_text()
    for s in ["24,576","pending","no current compiled size evidence","NOT_DEPLOYED"]: assert s in t
def test_source_pack_matches_current_sources():
    root=pathlib.Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable,"tools/source_pack.py","--check"],cwd=root,check=True)
def test_deterministic_pricing_fuzz():
    root=pathlib.Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable,"tools/fuzz_pricing.py"],cwd=root,check=True)
