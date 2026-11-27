"""Eigenschaftstests: Beziehungen, die für jede Instanz gelten müssen.

  Umnummerieren der Knoten ändert keine Anzahl.
  Jede stabile Menge erfüllt jede Zeile jeder Stufe und ist auf jeder Stufe eine Ecke; die ganzzahligen Ecken jeder Stufe sind genau
  die stabilen Mengen. Jede Ecke einer höheren Stufe liegt im Polytop der vorigen Stufe.
  Jede gebrochene Ecke des Kanten-LP verletzt eine ungerade Kreisungleichung (Dreieck eingeschlossen).
  Jede gebrochene Ecke jeder Stufe verletzt eine Facette. Mit den Koeffizienten dieser Facette als Werten liegt das LP über dem Optimum.
"""

import random

import pytest

import gze_dd as D
import gze_evaluation as E
import gze_familien as FA
import gze_konflikt as K
import gze_matroid as M
import gze_polytop as P
import gze_stufen as ST

STUFEN = ("kanten", "dreiecke", "cliquen", "kreise", "antiloecher")


def instanz(seed):
    n = 4 + seed % 5
    return (K.gnp(n, 300 + 100 * (seed % 6), seed) if seed % 2 else K.build(n, 15, 100, seed)).adj


def umnummeriert(adj, perm):
    return K.adj_aus_kanten(len(adj), [(perm[i], perm[j]) for i, j in K.kanten(adj)])


def zaehlungen(adj):
    a = E.analysiere(adj)
    ecken = {s: ST.ecken_der_stufe(adj, s) for s in STUFEN}
    return (a.stabil, len(a.facetten), a.klassen, a.hoechste, a.fehlend,
            tuple((len(e), len(ST.gebrochen(e))) for e in ecken.values()),
            E.falle(adj, (1,) * len(adj), a.kanten_ecken).klasse)


@pytest.mark.parametrize("seed", range(25))
def test_umnummerieren_aendert_keine_anzahl(seed):
    adj = instanz(seed)
    perm = list(range(len(adj)))
    random.Random(seed).shuffle(perm)
    assert zaehlungen(adj) == zaehlungen(umnummeriert(adj, perm))


@pytest.mark.parametrize("seed", range(30))
def test_stabile_mengen_auf_jeder_stufe(seed):
    adj = instanz(seed)
    n = len(adj)
    punkte = {P.als_brueche(n, 0, m) for m in P.stabile_mengen(adj)}
    vorher = None
    for stufe in STUFEN:
        zeilen = FA.stufenzeilen(adj, stufe)
        for x in punkte:
            assert not ST.verletzt(zeilen, x)
        ecken = ST.ecken_der_stufe(adj, stufe)
        assert {x for x in ecken if P.ist_ganz(x)} == punkte
        if vorher is not None and stufe != "cliquen":
            for x in ecken:
                assert not ST.verletzt(vorher, x) and min(x) >= 0
        vorher = zeilen
    for x in ST.ecken_der_stufe(adj, "cliquen"):                        # Cliquen liegen auch im Kanten- und Dreieckspolytop
        assert not ST.verletzt(FA.stufenzeilen(adj, "kanten"), x) and not ST.verletzt(FA.stufenzeilen(adj, "dreiecke"), x)


@pytest.mark.parametrize("seed", range(40))
def test_jede_gebrochene_ecke_des_kanten_lp_verletzt_eine_kreisungleichung(seed):
    adj = instanz(seed)
    zeilen = FA.familie(adj, "dreiecke") + FA.familie(adj, "kreise")
    for x in ST.gebrochen(ST.ecken_der_stufe(adj, "kanten")):
        assert ST.verletzt(zeilen, x)


@pytest.mark.parametrize("seed", range(30))
def test_jede_gebrochene_ecke_verletzt_eine_facette_und_deren_koeffizienten_trennen(seed):
    adj = instanz(seed)
    fac = P.facettenbeschreibung(adj).facetten
    mengen = P.stabile_mengen(adj)
    ecken = ST.ecken_der_stufe(adj, "kanten")
    for stufe in STUFEN:
        for x in ST.gebrochen(ST.ecken_der_stufe(adj, stufe)):
            verletzt = ST.verletzt(fac, x)
            assert verletzt
            a, b = fac[verletzt[0]]
            assert min(a) >= 0                                           # also als Werte brauchbar
            f = E.falle(adj, a, ecken)
            assert f.lp > M.beste_menge(mengen, a)[0] == b


@pytest.mark.parametrize("seed", range(30))
def test_facetten_sind_unabhaengig_von_der_punktreihenfolge_und_nachpruefbar(seed):
    adj = instanz(seed)
    punkte = [P.punkt(m, len(adj)) for m in P.stabile_mengen(adj)]
    random.Random(seed).shuffle(punkte)
    assert D.huelle(punkte) == P.facettenbeschreibung(adj)
    assert P.pruefe_facetten(adj) == []


@pytest.mark.parametrize("seed", range(30))
def test_stufenbericht_ist_stimmig(seed):
    adj = instanz(seed)
    fac = P.facettenbeschreibung(adj).facetten
    for stufe in FA.STUFEN:
        b = ST.stufenbericht(adj, stufe, fac)
        assert len(b.schneider) == len(b.gebrochen) and None not in b.schneider
        assert set(b.neu) <= set(b.gebrochen)
        assert b.vorher - b.weg + len(b.neu) == len(b.gebrochen) or stufe == "kanten"


@pytest.mark.parametrize("seed", range(30))
def test_falle_klassen_sind_stimmig(seed):
    adj = instanz(seed)
    rng = random.Random(seed)
    w = tuple(rng.randint(1, 5) for _ in adj)
    ecken = ST.ecken_der_stufe(adj, "kanten")
    f = E.falle(adj, w, ecken)
    assert f.lp >= f.optimum
    assert (f.klasse == "A") == all(P.ist_ganz(x) for x in ecken)
    assert (f.klasse in "DE") == (f.lp > f.optimum)
    assert (f.klasse == "D") <= (f.lp.denominator == 1)
    f2 = E.falle(adj, tuple(7 * v for v in w), ecken)                       # Werte mal 7: LP und Optimum mal 7
    assert (f2.lp, f2.optimum) == (7 * f.lp, 7 * f.optimum)
    assert f2.klasse == f.klasse or {f.klasse, f2.klasse} <= {"D", "E"}
