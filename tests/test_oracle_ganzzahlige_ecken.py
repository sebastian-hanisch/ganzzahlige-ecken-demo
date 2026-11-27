"""Orakel: jeder Kernbaustein gegen einen unabhängigen Rechenweg.

  Facetten     gegen Qhull (scipy.spatial.ConvexHull, n <= 7) und unabhängig: gültig, affiner Rang n - 1 (eigene Bruchrechnung hier),
               und für zufällige Ziele ist das LP-Maximum über die Facetten gleich dem besten Wert einer stabilen Menge
  Ecken        Ecken-Regel des Kanten-LP und doppelte Beschreibung gegen die Basisaufzählung mit Brüchen (n <= 5)
  Familien     maximale Cliquen und sehnenlose Kreise gegen networkx
  Sätze        Kanten-LP ganzzahlig genau bei bipartit; Cliquen genügen genau bei perfekten Graphen (Perfektheit nach dem starken
               Satz über sehnenlose ungerade Kreise im Graphen und im Komplement, mit networkx); Intervallgraphen (q = 0) sind perfekt
  Matroid      Austauschaxiom über alle Paare gegen die Regel „disjunkte Vereinigung von Cliquen“
  Hülle        doppelte Beschreibung auf Zufallspunkten gegen Qhull
"""

import itertools
import random
from fractions import Fraction

import numpy as np
import pytest
from scipy.optimize import linprog
from scipy.spatial import ConvexHull

import gze_dd as D
import gze_familien as FA
import gze_konflikt as K
import gze_matroid as M
import gze_polytop as P
import gze_stufen as ST
from conftest import graph

nx = pytest.importorskip("networkx")


def zufallsgraphen(anzahl, n_von, n_bis):
    out = []
    for seed in range(anzahl):
        n = n_von + seed % (n_bis - n_von + 1)
        if seed % 2:
            out.append(K.gnp(n, 200 + 100 * (seed % 7), seed).adj)
        else:
            out.append(K.build(n, 10 + seed % 20, 20 * (seed % 9), seed).adj)
    return out


def nx_graph(adj):
    g = nx.Graph()
    g.add_nodes_from(range(len(adj)))
    g.add_edges_from(K.kanten(adj))
    return g


def alle_stabilen(adj):
    n = len(adj)
    return [p for p in itertools.product((0, 1), repeat=n) if not any(p[i] and p[j] for i, j in K.kanten(adj))]


# ---------------------------------------------------------------- Facetten

def qhull_facetten(punkte):
    """Facetten über Qhull, auf teilerfremde ganze Zahlen zurückgeführt (Qhull trianguliert, daher Mengenbildung)."""
    hull = ConvexHull(np.array(punkte, float))
    out = set()
    for gleichung in hull.equations:
        normale, versatz = gleichung[:-1], gleichung[-1]            # normale·x + versatz <= 0
        skala = np.min(np.abs(normale[np.abs(normale) > 1e-9]))
        werte = np.append(normale, -versatz) / skala
        for k in range(1, 13):
            ganz = werte * k
            if np.all(np.abs(ganz - np.round(ganz)) < 1e-6):
                out.add(D.teilerfremd([int(v) for v in np.round(ganz)]))
                break
        else:
            raise AssertionError(f"keine ganzzahlige Form: {werte}")
    return {(f[:-1], f[-1]) for f in out}


def eigener_rang(vektoren):
    m = [[Fraction(c) for c in v] for v in vektoren]
    r = 0
    for s in range(len(m[0]) if m else 0):
        p = next((z for z in range(r, len(m)) if m[z][s]), None)
        if p is None:
            continue
        m[r], m[p] = m[p], m[r]
        for z in range(r + 1, len(m)):
            if m[z][s]:
                f = m[z][s] / m[r][s]
                m[z] = [a - f * b for a, b in zip(m[z], m[r])]
        r += 1
    return r


@pytest.mark.parametrize("adj", [graph(n) for n in ("pfad", "c5", "k4", "rad", "zwei")] + zufallsgraphen(30, 3, 7))
def test_facetten_gegen_qhull_und_gegen_die_definition(adj):
    punkte = alle_stabilen(adj)
    facetten = set(P.facettenbeschreibung(adj).facetten)
    assert facetten == qhull_facetten(punkte)
    n = len(adj)
    for a, b in facetten:
        werte = [sum(x * y for x, y in zip(a, p)) for p in punkte]
        assert max(werte) == b
        straff = [p for p, v in zip(punkte, werte) if v == b]
        assert eigener_rang([[c - d for c, d in zip(p, straff[0])] for p in straff[1:]]) == n - 1
    rng = random.Random(11)
    A = np.array([a for a, _ in facetten], float)
    rechts = np.array([b for _, b in facetten], float)
    pts = np.array(punkte, float)
    for _ in range(8):
        ziel = np.array([rng.randint(-20, 20) for _ in range(n)], float)
        r = linprog(-ziel, A_ub=A, b_ub=rechts, bounds=[(None, None)] * n, method="highs-ds")
        assert r.status == 0 and -r.fun == pytest.approx((pts @ ziel).max(), abs=1e-6)


def test_huelle_gegen_qhull_auf_zufallspunkten():
    rng = random.Random(2)
    gerechnet = 0
    for _ in range(120):
        d = rng.randint(2, 4)
        punkte = list({tuple(rng.randint(0, 3) for _ in range(d)) for _ in range(rng.randint(d + 2, 14))})
        if D.affiner_rang(punkte) != d:
            continue
        h = D.huelle(punkte)
        hull = ConvexHull(np.array(punkte, float))
        qh = {tuple(np.round(e / np.linalg.norm(e[:-1]), 7)) for e in hull.equations}
        eigen = {tuple(np.round(np.append(a, -b) / np.linalg.norm(a), 7)) for a, b in h.facetten}
        assert eigen == qh
        assert D.pruefe_huelle(punkte, h) == []
        gerechnet += 1
    assert gerechnet > 80


# ---------------------------------------------------------------- Ecken

def basis_ecken(n, zeilen):
    """Dritter Weg: je n Zeilen als Gleichungen lösen und zulässige Lösungen sammeln (nur sehr klein)."""
    alle = [(list(a), b) for a, b in zeilen] + [([-int(j == i) for j in range(n)], 0) for i in range(n)]
    out = set()
    for wahl in itertools.combinations(range(len(alle)), n):
        m = [[Fraction(c) for c in alle[k][0]] + [Fraction(alle[k][1])] for k in wahl]
        ok = True
        for s in range(n):
            p = next((z for z in range(s, n) if m[z][s]), None)
            if p is None:
                ok = False
                break
            m[s], m[p] = m[p], m[s]
            m[s] = [c / m[s][s] for c in m[s]]
            for z in range(n):
                if z != s and m[z][s]:
                    f = m[z][s]
                    m[z] = [c - f * e for c, e in zip(m[z], m[s])]
        if not ok:
            continue
        x = tuple(m[i][n] for i in range(n))
        if all(sum(c * v for c, v in zip(a, x)) <= b for a, b in alle):
            out.add(x)
    return sorted(out)


def test_orakel_selbst_am_bekannten_fuenferkreis():
    fuenf = basis_ecken(5, FA.kantenzeilen(graph("c5")))
    assert len(fuenf) == 12 and (Fraction(1, 2),) * 5 in fuenf


@pytest.mark.parametrize("adj", [graph(n) for n in ("pfad", "c5", "k4")] + zufallsgraphen(30, 2, 5))
def test_ecken_aller_stufen_gegen_basisaufzaehlung(adj):
    n = len(adj)
    assert ST.ecken_der_stufe(adj, "kanten") == basis_ecken(n, FA.kantenzeilen(adj))
    for stufe in ("dreiecke", "cliquen", "kreise", "antiloecher"):
        assert ST.ecken_der_stufe(adj, stufe) == basis_ecken(n, FA.stufenzeilen(adj, stufe)), stufe


@pytest.mark.parametrize("adj", zufallsgraphen(40, 6, 9))
def test_ecken_regel_gegen_doppelte_beschreibung(adj):
    assert ST.ecken_der_stufe(adj, "kanten") == D.ecken(len(adj), FA.kantenzeilen(adj))


# ---------------------------------------------------------------- Familien gegen networkx

@pytest.mark.parametrize("adj", zufallsgraphen(40, 5, 9))
def test_cliquen_und_kreise_gegen_networkx(adj):
    g = nx_graph(adj)
    maximal = {sum(1 << v for v in c) for c in nx.find_cliques(g)}
    assert set(FA.max_cliquen(adj)) == maximal
    alle_cliquen = {sum(1 << v for v in c) for c in nx.enumerate_all_cliques(g) if len(c) >= 3}
    assert set(FA.cliquen(adj, 3)) == alle_cliquen
    sehnenlos = {sum(1 << v for v in c) for c in nx.chordless_cycles(g) if len(c) >= 5 and len(c) % 2 == 1}
    assert set(FA.ungerade_kreise(adj, 5)) == sehnenlos
    co = nx.complement(g)
    anti = {sum(1 << v for v in c) for c in nx.chordless_cycles(co) if len(c) >= 7 and len(c) % 2 == 1}
    assert set(FA.antiloecher(adj, 7)) == anti


@pytest.mark.parametrize("adj", zufallsgraphen(30, 4, 8))
def test_alpha_gegen_networkx(adj):
    assert FA.alpha(adj) == max(len(c) for c in nx.find_cliques(nx.complement(nx_graph(adj))))


# ---------------------------------------------------------------- Sätze als Gegenprobe

def ist_perfekt(adj):
    """Starker Satz: perfekt genau dann, wenn weder der Graph noch sein Komplement einen sehnenlosen ungeraden Kreis ab 5 enthält."""
    for g in (nx_graph(adj), nx.complement(nx_graph(adj))):
        if any(len(c) >= 5 and len(c) % 2 == 1 for c in nx.chordless_cycles(g)):
            return False
    return True


def test_kanten_lp_ganzzahlig_genau_bei_bipartit_und_cliquen_genau_bei_perfekt():
    faelle = {"bipartit": 0, "perfekt_nicht_bipartit": 0, "nicht_perfekt": 0}
    for adj in zufallsgraphen(150, 4, 8) + [graph("c5"), graph("rad")]:
        bipartit = nx.is_bipartite(nx_graph(adj))
        assert (not ST.gebrochen(ST.ecken_der_stufe(adj, "kanten"))) == bipartit
        perfekt = ist_perfekt(adj)
        fac = P.facettenbeschreibung(adj).facetten
        nur_cliquen = all(FA.klasse(adj, a, b) in ("nichtnegativ", "knoten", "kante", "clique") for a, b in fac)
        assert nur_cliquen == perfekt
        assert (not ST.gebrochen(ST.ecken_der_stufe(adj, "cliquen"))) == perfekt
        faelle["bipartit" if bipartit else "perfekt_nicht_bipartit" if perfekt else "nicht_perfekt"] += 1
    assert min(faelle.values()) > 5, faelle


def test_ohne_zusatzregel_ist_der_konfliktgraph_chordal_und_die_cliquen_genuegen():
    for seed in range(40):
        adj = K.build(9, 15, 0, seed).adj
        assert nx.is_chordal(nx_graph(adj))
        assert FA.hoechste_stufe(adj, P.facettenbeschreibung(adj).facetten) <= 1


def austausch_ueber_alle_paare(mengen):
    system = set(mengen)
    return all(any(a | 1 << v in system for v in K.bits(b & ~a)) for a in mengen for b in mengen if a.bit_count() < b.bit_count())


def test_matroid_genau_bei_cliquenvereinigung():
    ja = nein = 0
    graphen = zufallsgraphen(120, 2, 7)
    graphen += [K.adj_aus_kanten(5, [(0, 1), (2, 3), (3, 4), (2, 4)]), K.adj_aus_kanten(4, []), graph("k4")]
    for adj in graphen:
        mengen = P.stabile_mengen(adj)
        matroid = austausch_ueber_alle_paare(mengen)
        assert matroid == M.ist_cliquenvereinigung(adj) == (M.austausch_zeuge(mengen) is None) == (M.matroid_zeuge(adj, mengen) is None)
        ja += matroid
        nein += not matroid
    assert ja > 5 and nein > 30


def test_zeuge_ist_gueltig():
    for adj in zufallsgraphen(60, 3, 8):
        mengen = P.stabile_mengen(adj)
        zeuge = M.matroid_zeuge(adj, mengen)
        if zeuge is None:
            continue
        a, b = zeuge
        assert a in mengen and b in mengen and a.bit_count() < b.bit_count()
        assert all(a | 1 << v not in mengen for v in K.bits(b & ~a))
        assert (a.bit_count(), b.bit_count()) == (1, 2)


def test_stabile_mengen_gegen_produkt_und_beste_menge():
    rng = random.Random(4)
    for adj in zufallsgraphen(40, 2, 9):
        roh = alle_stabilen(adj)
        assert sorted(P.punkt(m, len(adj)) for m in P.stabile_mengen(adj)) == sorted(roh)
        w = [rng.randint(1, 100) for _ in adj]
        assert M.beste_menge(P.stabile_mengen(adj), w)[0] == max(sum(a * b for a, b in zip(w, p)) for p in roh)
