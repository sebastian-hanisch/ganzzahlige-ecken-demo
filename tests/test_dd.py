"""Doppelte Beschreibung, Einheit für Einheit: lineare Algebra, Nachbarschaftstest, Schritt, Hülle, Ecken, Nachprüfung, Obergrenzen."""

import itertools
import random
from fractions import Fraction as F
from pathlib import Path

import pytest

import gze_dd as D


def test_modul_ist_eine_eigenstaendige_kopierquelle():
    text = Path(D.__file__).read_text(encoding="utf-8")
    importe = {z.split()[1] for z in text.splitlines() if z.startswith(("import ", "from "))}
    assert importe == {"dataclasses", "fractions", "math"}


def test_teilerfremd_und_rang():
    assert D.teilerfremd((4, -6, 8)) == (2, -3, 4) and D.teilerfremd((0, 0)) == (0, 0) and D.teilerfremd((3, 5)) == (3, 5)
    assert D.rang([(1, 0, 0), (0, 1, 0), (1, 1, 0)]) == 2
    assert D.rang([]) == 0
    assert D.unabhaengige_zeilen([(0, 0), (2, 0), (4, 0), (1, 1)], 2) == [1, 3]
    assert D.affiner_rang([(5, 5)]) == 0 and D.affiner_rang([(0, 0), (1, 1), (2, 2)]) == 1 and D.affiner_rang([(0, 0), (1, 0), (0, 1)]) == 2


def test_startstrahlen():
    matrix = [(1, 0, 0), (1, 2, 0), (0, 1, 1)]
    strahlen = D.startstrahlen(matrix)
    for k, r in enumerate(strahlen):
        werte = [sum(a * b for a, b in zip(z, r)) for z in matrix]
        assert werte[k] > 0 and all(v == 0 for j, v in enumerate(werte) if j != k)


def test_nachbarschaftstest_beide_fassungen_stimmen_ueberein():
    """Zeilenweise und spaltenweise: auf Zufallsmasken dieselbe Antwort (beide enthalten die zwei geprüften Strahlen)."""
    rng = random.Random(3)
    ja = nein = 0
    for _ in range(3000):
        zeilen = rng.randint(1, 7)
        masken = [rng.getrandbits(zeilen) for _ in range(rng.randint(2, 9))]
        i, j = rng.sample(range(len(masken)), 2)
        dim = rng.randint(1, 5)
        gemeinsam = masken[i] & masken[j]
        a = D.benachbart(gemeinsam, masken, dim)
        spalten = D.spaltenmasken(masken, zeilen)
        b = D.benachbart_spaltenweise(gemeinsam, spalten, (1 << i) | (1 << j), (1 << len(masken)) - 1, dim)
        assert a == b, (masken, i, j, dim)
        ja += a
        nein += not a
    assert ja > 100 and nein > 100


def test_beide_nachbarschaftstests_werden_in_echten_laeufen_benutzt(monkeypatch):
    zaehler = {"zeilen": 0, "spalten": 0}
    zeile, spalte = D.benachbart, D.benachbart_spaltenweise

    def z(*a):
        zaehler["zeilen"] += 1
        return zeile(*a)

    def s(*a):
        zaehler["spalten"] += 1
        return spalte(*a)

    monkeypatch.setattr(D, "benachbart", z)
    monkeypatch.setattr(D, "benachbart_spaltenweise", s)
    D.huelle(list(itertools.product((0, 1), repeat=5)))                      # viele Zeilen (Punkte)
    D.ecken(8, [(tuple(int(i in t) for i in range(8)), 1) for t in itertools.combinations(range(8), 3)])   # viele Strahlen
    assert zaehler["zeilen"] > 0 and zaehler["spalten"] > 0


def test_quadrat_mit_abgeschnittener_ecke():
    """x, y in [0, 2], dazu x + y <= 3: die Ecke (2, 2) fällt weg, dafür kommen (2, 1) und (1, 2)."""
    ecken = D.ecken(2, [((1, 0), 2), ((0, 1), 2), ((1, 1), 3)])
    assert set(ecken) == {(F(0), F(0)), (F(2), F(0)), (F(0), F(2)), (F(2), F(1)), (F(1), F(2))}
    assert len(ecken) == 5


def test_gebrochene_ecke_als_bruch():
    assert (F(1, 2), F(1, 2), F(1, 2)) in D.ecken(3, [((1, 1, 0), 1), ((0, 1, 1), 1), ((1, 0, 1), 1)])


def test_leeres_und_unbeschraenktes_polytop():
    assert D.ecken(1, [((1,), -1)]) == []                       # x <= -1 und x >= 0
    with pytest.raises(D.Unbeschraenkt):
        D.ecken(2, [((1, 0), 1)])
    with pytest.raises(ValueError):
        D.extremstrahlen([(1, 0, 0), (0, 1, 0)])                # kein voller Spaltenrang
    with pytest.raises(ValueError):
        D.extremstrahlen([])


def test_huelle_eines_wuerfels_und_eines_dreiecks():
    h = D.huelle(list(itertools.product((0, 1), repeat=3)))
    assert h.dimension == 3 and h.gleichungen == () and len(h.facetten) == 6
    assert ((1, 0, 0), 1) in h.facetten and ((-1, 0, 0), 0) in h.facetten
    h2 = D.huelle([(0, 0), (2, 0), (0, 2), (1, 0), (1, 1)])      # innere und Randpunkte stören nicht
    assert set(h2.facetten) == {((-1, 0), 0), ((0, -1), 0), ((1, 1), 2)}


def test_huelle_in_einer_ebene_hat_gleichungen():
    """Die sechs Permutationen von (1, 2, 3) liegen in x + y + z = 6 und bilden ein Sechseck."""
    punkte = list(itertools.permutations((1, 2, 3)))
    h = D.huelle(punkte)
    assert h.dimension == 2 and len(h.gleichungen) == 1 and len(h.facetten) == 6
    a, b = h.gleichungen[0]
    assert {abs(c) for c in a} == {1} and len(set(a)) == 1 and abs(b) == 6
    assert D.pruefe_huelle(punkte, h) == []


def test_huelle_eines_punktes_und_einer_strecke():
    h = D.huelle([(3, 4)])
    assert h.dimension == 0 and h.facetten == () and len(h.gleichungen) == 2
    assert D.pruefe_huelle([(3, 4)], h) == []
    strecke = [(0, 0, 1), (2, 0, 1), (1, 0, 1)]
    h = D.huelle(strecke)
    assert h.dimension == 1 and len(h.facetten) == 2 and len(h.gleichungen) == 2
    assert D.pruefe_huelle(strecke, h) == []


def test_huelle_unabhaengig_von_der_reihenfolge_der_punkte():
    rng = random.Random(5)
    for _ in range(30):
        punkte = [tuple(rng.randint(0, 3) for _ in range(3)) for _ in range(9)]
        a = D.huelle(punkte)
        rng.shuffle(punkte)
        assert D.huelle(punkte) == a


def test_zeilenreihenfolge_aendert_die_strahlen_nicht():
    zeilen = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, -1), (-1, 1, 1), (1, -1, 1)]
    ref = sorted(D.extremstrahlen(zeilen))
    rng = random.Random(1)
    for _ in range(20):
        perm = zeilen[:]
        rng.shuffle(perm)
        assert sorted(D.extremstrahlen(perm)) == ref


def test_ungueltige_punkte():
    with pytest.raises(ValueError):
        D.huelle([])
    with pytest.raises(ValueError):
        D.huelle([(0, 1), (0,)])


def test_nachpruefung_findet_fehlende_ungueltige_und_ueberfluessige_ungleichungen():
    punkte = list(itertools.product((0, 1), repeat=3))
    h = D.huelle(punkte)
    assert D.pruefe_huelle(punkte, h) == []
    fehlt = D.Huelle(3, (), h.facetten[1:])
    assert any("unvollständig" in f for f in D.pruefe_huelle(punkte, fehlt))
    ungueltig = D.Huelle(3, (), h.facetten + (((1, 1, 1), 1),))
    assert any("ungültig" in f for f in D.pruefe_huelle(punkte, ungueltig))
    kante = D.Huelle(3, (), h.facetten + (((1, 1, 0), 2),))          # gültig, aber nur eine Kante straff
    assert any("keine Facette" in f for f in D.pruefe_huelle(punkte, kante))
    null = D.Huelle(3, (), h.facetten + (((0, 0, 0), 0),))           # alle Punkte straff
    assert any("keine Facette" in f for f in D.pruefe_huelle(punkte, null))
    doppelt = D.Huelle(3, (), h.facetten + (h.facetten[0],))
    assert any("doppelt" in f for f in D.pruefe_huelle(punkte, doppelt))
    falsche_dim = D.Huelle(2, (), h.facetten)
    assert D.pruefe_huelle(punkte, falsche_dim)
    falsche_gleichung = D.Huelle(3, (((1, 0, 0), 0),), h.facetten)
    assert any("Gleichung" in f for f in D.pruefe_huelle(punkte, falsche_gleichung))


def test_nachpruefung_unvollstaendig_auch_ohne_vorzeichenbedingung():
    """Fehlt eine Ungleichung x_i >= 0, darf die Gegenrichtung sie nicht stillschweigend ergänzen."""
    punkte = [(0, 0), (1, 0), (0, 1)]
    h = D.huelle(punkte)
    ohne = D.Huelle(2, (), tuple(f for f in h.facetten if f != ((-1, 0), 0)))
    assert any("unvollständig" in f for f in D.pruefe_huelle(punkte, ohne))


def test_obergrenzen_melden_zu_gross():
    punkte = list(itertools.product((0, 1), repeat=6))
    with pytest.raises(D.ZuGross):
        D.huelle(punkte, max_paare=3)
    with pytest.raises(D.ZuGross):
        D.huelle(punkte, max_strahlen=5)
    with pytest.raises(D.ZuGross):
        D.ecken(6, [(tuple(int(i == k) for i in range(6)), 1) for k in range(6)], max_strahlen=10)
    assert D.huelle(punkte).dimension == 6


def test_wert():
    assert D.wert((1, 0, 2), (F(1, 2), F(9), F(1, 4))) == F(1) and D.wert((0, 0), (1, 1)) == 0
