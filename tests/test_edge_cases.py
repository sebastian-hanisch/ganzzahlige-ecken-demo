"""Randfälle: ein Knoten, zwei Knoten mit und ohne Kante, leerer und vollständiger Graph, unzusammenhängend, isolierte Knoten."""

from fractions import Fraction as F

import pytest

import gze_dd as D
import gze_evaluation as E
import gze_familien as FA
import gze_konflikt as K
import gze_matroid as M
import gze_polytop as P
import gze_stufen as ST


def klassen(adj):
    return {k: v for k, v in E.analysiere(adj).klassen.items() if v}


def test_kein_knoten():
    assert P.facettenbeschreibung(()).facetten == () and P.pruefe_facetten(()) == []
    assert P.stabile_mengen(()) == [0] and FA.alpha(()) == 0


def test_ein_knoten():
    adj = (0,)
    a = E.analysiere(adj)
    assert (a.stabil, len(a.facetten), a.pruefung, a.gebrochen) == (2, 2, (), ())
    assert klassen(adj) == {"nichtnegativ": 1, "knoten": 1}
    assert E.falle(adj, (3,), a.kanten_ecken).klasse == "A"


@pytest.mark.parametrize("kanten,stabil,erwartet", [([], 4, {"nichtnegativ": 2, "knoten": 2}), ([(0, 1)], 3, {"nichtnegativ": 2, "kante": 1})])
def test_zwei_knoten(kanten, stabil, erwartet):
    adj = K.adj_aus_kanten(2, kanten)
    a = E.analysiere(adj)
    assert a.stabil == stabil and klassen(adj) == erwartet and not a.gebrochen and a.pruefung == ()
    for k in ST.kandidaten(adj, a.facetten):
        assert ST.streiche(adj, a.facetten, k).unbeschraenkt


@pytest.mark.parametrize("n", [4, 8, 12])
def test_leerer_graph_ist_der_wuerfel_mit_2n_facetten(n):
    adj = K.adj_aus_kanten(n, [])
    a = E.analysiere(adj)
    assert a.stabil == 2 ** n == len(a.kanten_ecken) and len(a.facetten) == 2 * n and a.pruefung == ()
    assert a.hoechste == 0 and not a.gebrochen and M.matroid_zeuge(adj, P.stabile_mengen(adj)) is None


@pytest.mark.parametrize("n", [3, 6, 9, 12])
def test_vollstaendiger_graph_hat_nur_die_clique(n):
    adj = K.adj_aus_kanten(n, [(i, j) for i in range(n) for j in range(i + 1, n)])
    a = E.analysiere(adj)
    assert a.stabil == n + 1 and klassen(adj) == {"nichtnegativ": n, "clique": 1}
    assert a.gebrochen and M.matroid_zeuge(adj, P.stabile_mengen(adj)) is None
    assert not ST.gebrochen(ST.ecken_der_stufe(adj, "cliquen"))


def test_dreiecksstufe_im_grossen_vollstaendigen_graphen_meldet_zu_gross():
    adj = K.adj_aus_kanten(12, [(i, j) for i in range(12) for j in range(i + 1, 12)])
    with pytest.raises(D.ZuGross):
        ST.ecken_der_stufe(adj, "dreiecke")


def test_unzusammenhaengend_und_isoliert():
    adj = K.adj_aus_kanten(5, [(0, 1), (1, 2), (0, 2)])
    a = E.analysiere(adj)
    assert klassen(adj) == {"nichtnegativ": 5, "knoten": 2, "clique": 1}
    assert (a.stabil, len(a.kanten_ecken)) == (16, 20) and len(a.gebrochen) == 4
    assert all(x[:3] == (F(1, 2),) * 3 for x in a.gebrochen)


def test_leere_gewichte_und_null():
    adj = K.adj_aus_kanten(3, [(0, 1), (1, 2)])
    ecken = ST.ecken_der_stufe(adj, "kanten")
    f = E.falle(adj, (0, 0, 0), ecken)
    assert (f.lp, f.optimum, f.klasse, len(f.optimale_ecken)) == (0, 0, "A", len(ecken))
    assert M.greedy(adj, (0, 0, 0)) == 0b101


@pytest.mark.parametrize("n", [4, 12])
@pytest.mark.parametrize("quelle", ["konflikt_leer", "konflikt_voll", "gnp_leer", "gnp_voll"])
def test_regler_enden(n, quelle):
    inst = {"konflikt_leer": lambda: K.build(n, 1, 0, 3), "konflikt_voll": lambda: K.build(n, 40, 500, 3),
            "gnp_leer": lambda: K.gnp(n, 0, 3), "gnp_voll": lambda: K.gnp(n, 1000, 3)}[quelle]()
    a = E.analysiere(inst.adj)
    assert a.pruefung == ()
    for k in ST.kandidaten(inst.adj, a.facetten)[:3] + ST.kandidaten(inst.adj, a.facetten)[-1:]:
        try:
            ST.streiche(inst.adj, a.facetten, k)
        except D.ZuGross:
            pass
    for stufe in FA.STUFEN:
        try:
            ST.stufenbericht(inst.adj, stufe, a.facetten)
        except D.ZuGross:
            assert quelle.endswith("voll") and stufe == "dreiecke" and n == 12, (quelle, stufe, n)
