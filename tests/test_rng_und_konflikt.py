"""Zufallsgenerator (Kopie der Vorlage) und die beiden Graphenfamilien, Einheit für Einheit an kleinen Instanzen."""

from pathlib import Path

import pytest

import gze_konflikt as K
from conftest import K78_INTERVALLE, K78_KANTEN, K78_WERTE, K78_ZUSATZ, ROOT
from gze_rng import SplitMix64

VORLAGE = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"


@pytest.mark.skipif(not VORLAGE.exists(), reason="Vorlage liegt nicht neben dem Repo")
def test_rng_ist_eine_unveraenderte_kopie_der_vorlage():
    assert (ROOT / "gze_rng.py").read_bytes().replace(b"\r\n", b"\n") == VORLAGE.read_bytes().replace(b"\r\n", b"\n")


def _splitmix_von_hand(seed):
    """Eigene, kleine Fassung von SplitMix64 für die Gegenprobe der Zugregel."""
    maske = (1 << 64) - 1
    z0 = seed & maske
    while True:
        z0 = (z0 + 0x9E3779B97F4A7C15) & maske
        z = z0
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & maske
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & maske
        yield z ^ (z >> 31)


def test_erster_wert_des_generators():
    assert SplitMix64(0).next_u64() == 0xE220A8397B1DCDAF == next(_splitmix_von_hand(0))
    rng, ref = SplitMix64(12345), _splitmix_von_hand(12345)
    assert [rng.below(1000) for _ in range(50)] == [next(ref) % 1000 for _ in range(50)]


def test_beispielinstanz_seed_78():
    i = K.build(8, 15, 100, 78)
    assert i.intervalle == K78_INTERVALLE
    assert i.werte == K78_WERTE
    assert K.kanten(i.adj) == K78_KANTEN
    assert i.zusatz == K78_ZUSATZ


@pytest.mark.parametrize("seed", [0, 1, 78, 999999])
def test_zugregel_gegen_eine_eigene_nachrechnung(seed):
    """Dieselbe Regel (Start, Dauer, Wert, dann je Vorgänger ein Zug) mit einem eigenen Generator."""
    ref = _splitmix_von_hand(seed)
    zieh = lambda k: next(ref) % k  # noqa: E731
    n, laenge, q = 9, 7, 150
    iv, werte, kanten, zusatz = [], [], [], []
    for i in range(n):
        s = zieh(100)
        d = 1 + zieh(2 * laenge - 1)
        werte.append(1 + zieh(100))
        iv.append((s, s + d))
        for j in range(i):
            r = zieh(1000)
            zeit = iv[j][0] < s + d and s < iv[j][1]
            if zeit or r < q:
                kanten.append((j, i))
                if not zeit:
                    zusatz.append((j, i))
    inst = K.build(n, laenge, q, seed)
    assert (list(inst.intervalle), list(inst.werte), K.kanten(inst.adj), list(inst.zusatz)) == (iv, werte, sorted(kanten), sorted(zusatz))


def test_gnp_zugregel_gegen_eine_eigene_nachrechnung():
    for seed in range(10):
        ref = _splitmix_von_hand(seed)
        werte, kanten = [], []
        for i in range(8):
            werte.append(1 + next(ref) % 100)
            for j in range(i):
                if next(ref) % 1000 < 400:
                    kanten.append((j, i))
        inst = K.gnp(8, 400, seed)
        assert (list(inst.werte), K.kanten(inst.adj)) == (werte, sorted(kanten))
        assert inst.intervalle == () and inst.zusatz == ()


@pytest.mark.parametrize("seed", range(30))
def test_n_auftraege_sind_teilgraph_von_n_plus_1(seed):
    klein, gross = K.build(7, 15, 100, seed), K.build(8, 15, 100, seed)
    assert K.kanten(klein.adj) == [(i, j) for i, j in K.kanten(gross.adj) if j < 7]
    assert klein.werte == gross.werte[:7] and klein.intervalle == gross.intervalle[:7]
    g7, g8 = K.gnp(7, 400, seed), K.gnp(8, 400, seed)
    assert K.kanten(g7.adj) == [(i, j) for i, j in K.kanten(g8.adj) if j < 7]


@pytest.mark.parametrize("seed", range(30))
def test_mehr_q_fuegt_nur_kanten_hinzu_und_q_null_sind_nur_zeitkonflikte(seed):
    mengen = [set(K.kanten(K.build(10, 15, q, seed).adj)) for q in (0, 50, 200, 600, 1000)]
    for a, b in zip(mengen, mengen[1:]):
        assert a <= b
    null = K.build(10, 15, 0, seed)
    assert null.zusatz == ()
    for i, j in K.kanten(null.adj):
        assert K.ueberschneiden(null.intervalle[i], null.intervalle[j])
    voll = K.build(10, 15, 1000, seed)
    assert len(K.kanten(voll.adj)) == 45


def test_ueberschneidung_ist_halboffen():
    assert not K.ueberschneiden((0, 5), (5, 8)) and K.ueberschneiden((0, 6), (5, 8)) and K.ueberschneiden((5, 8), (0, 6))


def test_hilfsfunktionen():
    assert list(K.bits(0)) == [] and list(K.bits(0b10110)) == [1, 2, 4]
    adj = K.adj_aus_kanten(3, [(0, 2)])
    assert adj == (4, 0, 1) and K.kanten(adj) == [(0, 2)]
    for falsch in ([(0, 0)], [(0, 3)], [(-1, 1)]):
        with pytest.raises(ValueError):
            K.adj_aus_kanten(3, falsch)


def test_ungueltige_parameter():
    for args in ((-1, 15, 100, 1), (5, 0, 100, 1), (5, 15, -1, 1), (5, 15, 1001, 1)):
        with pytest.raises(ValueError):
            K.build(*args)
    for args in ((-1, 400, 1), (5, 1001, 1)):
        with pytest.raises(ValueError):
            K.gnp(*args)
    assert K.build(0, 15, 100, 1).adj == () and K.build(1, 1, 0, 1).adj == (0,)


def test_modul_haengt_nur_am_zufallsgenerator():
    """Kopierquelle: keine Abhängigkeit von anderen eigenen Modulen außer dem Zufallsgenerator, kein Streamlit."""
    text = Path(K.__file__).read_text(encoding="utf-8")
    importe = [z.split()[1] for z in text.splitlines() if z.startswith(("import ", "from "))]
    assert set(importe) == {"dataclasses", "gze_rng"}
