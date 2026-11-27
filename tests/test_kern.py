"""Kern-Einheiten an den Handgraphen: stabile Mengen, Ecken-Regel, Familien, Einordnung, Leiter, Streichen, Matroid, Falle."""

from fractions import Fraction as F

import pytest

import gze_constants as C
import gze_dd as D
import gze_evaluation as E
import gze_familien as FA
import gze_konflikt as K
import gze_matroid as M
import gze_polytop as P
import gze_scenario as SC
import gze_stufen as ST
from conftest import K78_KANTEN, K78_ZUSATZ, graph

HALB = F(1, 2)


def z(n, knoten, b=1, extra=None):
    a = [int(i in knoten) for i in range(n)]
    for i, c in (extra or {}).items():
        a[i] = c
    return tuple(a), b


def nichtneg(n):
    return {(tuple(-int(i == j) for i in range(n)), 0) for j in range(n)}


# ---------------------------------------------------------------- stabile Mengen und Ecken-Regel

@pytest.mark.parametrize("name,anzahl", [("pfad", 5), ("c5", 11), ("k4", 5), ("rad", 12), ("zwei", 15)])
def test_zahl_der_stabilen_mengen(name, anzahl):
    mengen = P.stabile_mengen(graph(name))
    assert len(mengen) == anzahl == len(set(mengen))
    assert mengen[0] == 0


def test_punkt_und_komponenten():
    assert P.punkt(0b101, 4) == (1, 0, 1, 0)
    adj = K.adj_aus_kanten(5, [(0, 1), (3, 4)])
    assert sorted(P.komponenten(adj, 0b11111)) == [0b00011, 0b00100, 0b11000]
    assert list(P.komponenten(adj, 0b00101)) == [0b00001, 0b00100]


def test_ungerader_kreis_und_halbanteil():
    c5 = graph("c5")
    assert P.hat_ungeraden_kreis(c5, 0b11111) and not P.hat_ungeraden_kreis(c5, 0b01111)
    assert P.ist_halbanteil(c5, 0b11111) and not P.ist_halbanteil(c5, 0b00011) and P.ist_halbanteil(c5, 0)


@pytest.mark.parametrize("name,gebrochen,gesamt", [("pfad", 0, 5), ("c5", 1, 12), ("k4", 5, 10), ("rad", 22, 34), ("zwei", 13, 28)])
def test_gebrochene_ecken_des_kanten_lp(name, gebrochen, gesamt):
    adj = graph(name)
    ecken = ST.ecken_der_stufe(adj, "kanten")
    assert len(ecken) == gesamt and len(ST.gebrochen(ecken)) == gebrochen
    assert all(v in (0, HALB, 1) for x in ecken for v in x)


@pytest.mark.parametrize("name", ["pfad", "c5", "k4", "rad", "zwei"])
def test_ecken_regel_gegen_doppelte_beschreibung(name):
    adj = graph(name)
    assert ST.ecken_der_stufe(adj, "kanten") == D.ecken(len(adj), FA.kantenzeilen(adj))


def test_ecken_obergrenze_meldet_zu_viele(monkeypatch):
    with pytest.raises(P.ZuVieleEcken):
        P.halbganze_ecken(graph("rad"), max_ecken=5)
    assert issubclass(P.ZuVieleEcken, D.ZuGross)


def test_als_brueche_und_nenner():
    x = P.als_brueche(4, 0b0011, 0b0100)
    assert x == (HALB, HALB, F(1), F(0)) and P.nenner(x) == 2 and not P.ist_ganz(x) and P.ist_ganz(P.als_brueche(2, 0, 1))


# ---------------------------------------------------------------- Familien und Einordnung

def test_familien_im_rad():
    rad = graph("rad")
    assert len(FA.max_cliquen(rad)) == 5 and all(m.bit_count() == 3 for m in FA.max_cliquen(rad))
    assert len(FA.dreiecke(rad)) == 5
    assert FA.ungerade_kreise(rad, 5) == [0b011111]
    assert FA.antiloecher(rad, 7) == []


def test_familien_im_k4_und_antiloch():
    k4 = graph("k4")
    assert FA.max_cliquen(k4) == [0b1111] and len(FA.cliquen(k4, 3)) == 5 and len(FA.dreiecke(k4)) == 4
    c7 = K.adj_aus_kanten(7, [(i, (i + 1) % 7) for i in range(7)])
    assert FA.ungerade_kreise(c7, 5) == [0b1111111]
    co = FA.komplement(c7)
    assert FA.antiloecher(co, 7) == [0b1111111] and FA.ungerade_kreise(co, 5) == []


def test_ist_clique_und_ist_kreis():
    rad = graph("rad")
    assert FA.ist_clique(rad, 0b100011) and not FA.ist_clique(rad, 0b000111)
    assert FA.ist_kreis(rad, 0b011111) and not FA.ist_kreis(rad, 0b111111) and not FA.ist_kreis(rad, 0b11)
    zwei_dreiecke = K.adj_aus_kanten(6, [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5)])
    assert not FA.ist_kreis(zwei_dreiecke, 0b111111)                       # zwei Kreise sind kein Kreis


@pytest.mark.parametrize("name,alpha", [("pfad", 2), ("c5", 2), ("k4", 1), ("rad", 2), ("zwei", 2)])
def test_alpha(name, alpha):
    assert FA.alpha(graph(name)) == alpha
    assert FA.alpha(graph(name), 0) == 0


def test_dreiecksstufe_laesst_ueberfluessige_kanten_weg():
    k4 = graph("k4")
    zeilen = FA.stufenzeilen(k4, "dreiecke")
    assert len(zeilen) == 4 and all(sum(a) == 3 for a, _ in zeilen)      # alle Kanten liegen in Dreiecken
    voll = FA.kantenzeilen(k4) + FA.familie(k4, "dreiecke")
    assert D.ecken(4, zeilen) == D.ecken(4, voll)
    zwei = graph("zwei")
    zeilen2 = FA.stufenzeilen(zwei, "dreiecke")
    assert z(6, {2, 3}) in zeilen2 and z(6, {0, 1}) not in zeilen2
    assert D.ecken(6, zeilen2) == D.ecken(6, FA.kantenzeilen(zwei) + FA.familie(zwei, "dreiecke"))


def test_stufenzeilen_fehler():
    with pytest.raises(ValueError):
        FA.stufenzeilen(graph("c5"), "huelle")
    with pytest.raises(ValueError):
        FA.familie(graph("c5"), "unsinn")


def test_isolierte_knoten_brauchen_ihre_schranke():
    adj = K.adj_aus_kanten(3, [(0, 1)])
    assert z(3, {2}) in FA.kantenzeilen(adj)
    assert len(ST.ecken_der_stufe(adj, "kanten")) == 6


@pytest.mark.parametrize("name,zeile,klasse", [
    ("rad", (( -1, 0, 0, 0, 0, 0), 0), "nichtnegativ"),
    ("rad", z(6, {0, 5}), "kante"),
    ("rad", z(6, {0, 1, 5}), "clique"),
    ("rad", z(6, {0, 1, 2, 3, 4}, 2), "kreis"),
    ("rad", z(6, {0, 1, 2, 3, 4}, 2, {5: 2}), "koeffizient"),
])
def test_einordnung(name, zeile, klasse):
    assert FA.klasse(graph(name), *zeile) == klasse


def test_einordnung_isoliert_antiloch_und_rang():
    adj = K.adj_aus_kanten(3, [(0, 1)])
    assert FA.klasse(adj, *z(3, {2})) == "knoten"
    co = FA.komplement(K.adj_aus_kanten(7, [(i, (i + 1) % 7) for i in range(7)]))
    assert FA.klasse(co, *z(7, set(range(7)), 2)) == "antiloch"
    rad = graph("rad")
    assert FA.klasse(rad, *z(6, {0, 1, 2}, 2)) == "rang"
    with pytest.raises(ValueError):
        FA.klasse(rad, (1, -1, 0, 0, 0, 0), 1)


# ---------------------------------------------------------------- Facetten

def test_facetten_der_handgraphen():
    erwartet = {
        "pfad": {z(3, {0, 1}), z(3, {1, 2})},
        "c5": {z(5, {i, (i + 1) % 5}) for i in range(5)} | {z(5, set(range(5)), 2)},
        "k4": {z(4, {0, 1, 2, 3})},
        "rad": {z(6, {i, (i + 1) % 5, 5}) for i in range(5)} | {z(6, set(range(5)), 2, {5: 2})},
        "zwei": {z(6, {2, 3}), z(6, {0, 1, 2}), z(6, {3, 4, 5})},
    }
    for name, nichttrivial in erwartet.items():
        adj = graph(name)
        h = P.facettenbeschreibung(adj)
        assert set(h.facetten) == nichttrivial | nichtneg(len(adj)), name
        assert P.pruefe_facetten(adj) == []


def test_beispielgraph_hat_16_facetten_nach_familien():
    adj = K.adj_aus_kanten(8, K78_KANTEN)
    zahl = FA.klassen_zaehlen(adj, P.facettenbeschreibung(adj).facetten)
    assert zahl == {"nichtnegativ": 8, "knoten": 0, "kante": 6, "clique": 1, "kreis": 1, "antiloch": 0, "rang": 0, "koeffizient": 0}
    assert FA.hoechste_stufe(adj, P.facettenbeschreibung(adj).facetten) == 2
    assert FA.ungerade_kreise(adj, 5) == [sum(1 << i for i in (1, 2, 3, 6, 7))]
    assert FA.dreiecke(adj) == [sum(1 << i for i in (2, 4, 6))]


@pytest.mark.parametrize("name,stufe", [("pfad", 0), ("c5", 2), ("k4", 1), ("rad", 4), ("zwei", 1)])
def test_hoechste_noetige_familie(name, stufe):
    adj = graph(name)
    assert FA.hoechste_stufe(adj, P.facettenbeschreibung(adj).facetten) == stufe


# ---------------------------------------------------------------- die Leiter

def bericht(name, stufe):
    adj = graph(name)
    return ST.stufenbericht(adj, stufe, P.facettenbeschreibung(adj).facetten)


def test_k4_dreiecke_schneiden_alle_ab_und_erzeugen_eine_neue():
    b = bericht("k4", "dreiecke")
    assert (b.vorher, b.weg, len(b.gebrochen), len(b.neu)) == (5, 5, 1, 1)
    assert b.neu[0] == (F(1, 3),) * 4 and sum(b.neu[0]) == F(4, 3)
    assert b.schneider[0][0] == "cliquen"
    c = bericht("k4", "cliquen")
    assert (c.vorher, c.weg, len(c.gebrochen)) == (5, 5, 0)
    assert ST.schnittzaehlung(ST.gebrochen(ST.ecken_der_stufe(graph("k4"), "kanten")), FA.familie(graph("k4"), "dreiecke")) == 5


def test_rad_die_ganze_leiter():
    """Nach den Dreiecken bleibt nur 'Kranz 1/2, Nabe 0'; nach dem Kreis ist die neue Ecke 'Kranz 2/5, Nabe 1/5'."""
    b = bericht("rad", "kanten")
    namen = [s for s, _ in b.schneider]
    assert (len(b.gebrochen), namen.count("dreiecke"), namen.count("kreise")) == (22, 21, 1)
    d = bericht("rad", "dreiecke")
    assert (d.weg, d.gebrochen, d.neu) == (21, ((HALB,) * 5 + (F(0),),), ())
    cl = bericht("rad", "cliquen")
    assert cl.gebrochen == d.gebrochen and cl.weg == 21
    kr = bericht("rad", "kreise")
    assert kr.gebrochen == ((F(2, 5),) * 5 + (F(1, 5),),) and kr.neu == kr.gebrochen and kr.weg == 1
    assert kr.schneider[0][0] == "weitere" and kr.schneider[0][1] == [z(6, set(range(5)), 2, {5: 2})]
    assert len(bericht("rad", "antiloecher").gebrochen) == 1
    h = bericht("rad", "huelle")
    assert (h.gebrochen, h.weg) == ((), 1)


def test_c5_und_zwei_dreiecke():
    assert bericht("c5", "cliquen").weg == 0 and len(bericht("c5", "cliquen").gebrochen) == 1
    assert bericht("c5", "kreise").weg == 1 and not bericht("c5", "kreise").gebrochen
    assert bericht("zwei", "dreiecke").weg == 13 and not bericht("zwei", "dreiecke").gebrochen


def test_beispielgraph_32_dreieck_4_kreis():
    adj = K.adj_aus_kanten(8, K78_KANTEN)
    fac = P.facettenbeschreibung(adj).facetten
    b = ST.stufenbericht(adj, "kanten", fac)
    namen = [s for s, _ in b.schneider]
    assert (b.ecken, len(b.gebrochen), namen.count("dreiecke"), namen.count("kreise")) == (84, 36, 32, 4)
    assert len(ST.stufenbericht(adj, "cliquen", fac).gebrochen) == 4
    assert not ST.stufenbericht(adj, "kreise", fac).gebrochen


def test_vorgaenger_der_stufen():
    assert FA.VORGAENGER == {"dreiecke": "kanten", "cliquen": "kanten", "kreise": "cliquen", "antiloecher": "kreise", "huelle": "antiloecher"}
    assert set(FA.STUFEN) == set(FA.STUFEN_NAMEN)


def test_verletzt_mit_gemeinsamem_nenner():
    x = (F(1, 3), F(2, 5), F(1))
    assert ST.mit_nenner(x) == ((5, 6, 15), 15)
    zeilen = [((1, 1, 0), 1), ((0, 1, 1), 1), ((1, 0, 1), 1)]
    assert ST.verletzt(zeilen, x) == [1, 2]
    assert ST.mit_nenner(()) == ((), 1)


def test_muster():
    assert ST.muster((HALB, HALB, F(1), F(0))) == (((HALB, 2),), 1)
    assert ST.muster((F(2, 5), F(1, 5))) == (((F(1, 5), 1), (F(2, 5), 1)), 0)
    assert E.mustertext((F(1, 3),) * 4) == "⅓ überall"
    assert E.mustertext((HALB, HALB, F(1), F(0))) == "2 × ½, 1 Eins"
    assert E.mustertext((HALB, F(1), F(1))) == "1 × ½, 2 Einsen"
    assert E.mustertext((HALB, F(0))) == "1 × ½, keine Eins"
    assert E.mustertext((F(1), F(0))) == "ganzzahlig"


def test_gruppiere_nach_muster():
    gruppen = E.gruppiere(ST.gebrochen(ST.ecken_der_stufe(graph("rad"), "kanten")))
    assert [len(g[1]) for g in gruppen] == [10, 6, 5, 1]
    assert gruppen[-1][0] == "½ überall"


# ---------------------------------------------------------------- Nötig oder überflüssig?

def kandidat(adj, zeile):
    fac = P.facettenbeschreibung(adj).facetten
    return next(k for k in ST.kandidaten(adj, fac) if k.zeile == zeile), fac


def test_radkranz_ist_gueltig_aber_keine_facette():
    rad = graph("rad")
    k, fac = kandidat(rad, z(6, set(range(5)), 2))
    assert not k.facette and k.klasse == "kreis"
    r = ST.streiche(rad, fac, k)
    assert (r.unbeschraenkt, r.neu_gebrochen, r.neu_ganz) == (False, (), ())


def test_geliftete_radungleichung_ist_noetig():
    rad = graph("rad")
    k, fac = kandidat(rad, z(6, set(range(5)), 2, {5: 2}))
    assert k.facette
    r = ST.streiche(rad, fac, k)
    assert r.neu_gebrochen == ((HALB,) * 5 + (F(0),),) and r.neu_ganz == ()


def test_dreiecksfacette_im_rad_bringt_eine_01_ecke():
    rad = graph("rad")
    k, fac = kandidat(rad, z(6, {0, 1, 5}))
    r = ST.streiche(rad, fac, k)
    assert r.neu_gebrochen == () and len(r.neu_ganz) == 1
    assert sum(r.neu_ganz[0][i] for i in (0, 1, 5)) == 2                 # keine stabile Menge


def test_kandidaten_ohne_nichtnegativitaet_und_mit_gueltigen_nichtfacetten():
    k4 = graph("k4")
    fac = P.facettenbeschreibung(k4).facetten
    kands = ST.kandidaten(k4, fac)
    assert [k.klasse for k in kands if k.facette] == ["clique"]
    assert sorted(k.klasse for k in kands if not k.facette) == ["clique"] * 4 + ["kante"] * 6
    assert all(k.klasse != "nichtnegativ" for k in kands)


@pytest.mark.parametrize("name", ["pfad", "c5", "k4", "rad", "zwei"])
def test_jede_facette_aendert_und_keine_nichtfacette(name):
    adj = graph(name)
    fac = P.facettenbeschreibung(adj).facetten
    for k in ST.kandidaten(adj, fac):
        r = ST.streiche(adj, fac, k)
        veraendert = r.unbeschraenkt or bool(r.neu_gebrochen) or bool(r.neu_ganz)
        assert veraendert == k.facette, (name, k)


def test_unbeschraenkt_abkuerzung_stimmt_mit_der_doppelten_beschreibung():
    """Die Abkürzung (ein Knoten kommt in keiner Zeile mehr vor) und die doppelte Beschreibung sagen dasselbe."""
    faelle = {True: 0, False: 0}
    for seed in range(60):
        adj = K.gnp(5, 300 + 10 * (seed % 40), seed).adj
        fac = P.facettenbeschreibung(adj).facetten
        for k in ST.kandidaten(adj, fac):
            if not k.facette:
                continue
            zeilen = [f for f in fac if FA.klasse(adj, *f) != "nichtnegativ" and f != k.zeile]
            try:
                D.ecken(len(adj), zeilen)
                dd = False
            except D.Unbeschraenkt:
                dd = True
            assert ST.streiche(adj, fac, k).unbeschraenkt == dd
            faelle[dd] += 1
    assert faelle[True] > 5 and faelle[False] > 5


# ---------------------------------------------------------------- Matroid

def test_pfad_zeuge_b_gegen_a_c():
    mengen = P.stabile_mengen(graph("pfad"))
    assert M.austausch_zeuge(mengen) == (0b010, 0b101)
    assert M.matroid_zeuge(graph("pfad"), mengen) == (0b010, 0b101)


def test_cliquenvereinigung():
    assert M.ist_cliquenvereinigung(graph("k4")) and not M.ist_cliquenvereinigung(graph("pfad"))
    zwei = K.adj_aus_kanten(5, [(0, 1), (1, 2), (0, 2), (3, 4)])
    assert M.ist_cliquenvereinigung(zwei) and M.austausch_zeuge(P.stabile_mengen(zwei)) is None
    assert M.matroid_zeuge(zwei, P.stabile_mengen(zwei)) is None


def test_greedy_und_beste_menge_im_pfad():
    adj = graph("pfad")
    assert M.greedy(adj, (2, 3, 2)) == 0b010 and M.gewicht(0b010, (2, 3, 2)) == 3
    assert M.beste_menge(P.stabile_mengen(adj), (2, 3, 2)) == (4, 0b101)
    assert M.greedy(adj, (1, 1, 1)) == 0b101                             # Gleichstand: kleinere Nummer zuerst


# ---------------------------------------------------------------- die Falle

@pytest.mark.parametrize("name,w,klasse,lp,opt", [
    ("pfad", (1, 1, 1), "A", F(2), 2),
    ("c5", (1, 1, 1, 1, 1), "E", F(5, 2), 2),
    ("c5", (3, 2, 3, 2, 2), "C", F(6), 6),
    ("zwei", (1,) * 6, "D", F(3), 2),
    ("k4", (1,) * 4, "D", F(2), 1),
])
def test_falle_klassen(name, w, klasse, lp, opt):
    adj = graph(name)
    f = E.falle(adj, w, ST.ecken_der_stufe(adj, "kanten"))
    assert (f.klasse, f.lp, f.optimum) == (klasse, lp, opt)
    assert all(sum(a * b for a, b in zip(w, x)) == lp for x in f.optimale_ecken)


def test_falle_klasse_b_und_beispielgraph():
    adj = K.adj_aus_kanten(8, K78_KANTEN)
    ecken = ST.ecken_der_stufe(adj, "kanten")
    f = E.falle(adj, (60, 66, 46, 57, 78, 28, 67, 27), ecken)
    assert (f.klasse, f.lp, f.optimum) == ("B", 221, 221)
    f1 = E.falle(adj, (1,) * 8, ecken)
    assert (f1.klasse, f1.lp, f1.optimum, len(f1.optimale_ecken)) == ("C", 4, 4, 6)
    assert sum(not P.ist_ganz(x) for x in f1.optimale_ecken) == 2


@pytest.mark.parametrize("name", ["pfad", "c5", "k4", "rad", "zwei"])
def test_loeser_liefert_den_exakten_lp_wert(name):
    """Der LP-Wert des Lösers stimmt mit dem Maximum über alle Ecken überein; seine Lösung ist eine optimale Ecke."""
    adj = graph(name)
    ecken = ST.ecken_der_stufe(adj, "kanten")
    for w in ((1,) * len(adj), SC.handgraph(name).werte):
        f = E.falle(adj, w, ecken)
        loesung = E.loese_kanten_lp(adj, w)
        assert loesung.wert == pytest.approx(float(f.lp), abs=1e-6)
        assert loesung.halbganz and loesung.x in f.optimale_ecken


def test_loeser_fehlermeldung_bei_fehlerstatus(monkeypatch):
    import scipy.optimize

    class Antwort:
        status = 1
        x = None

    monkeypatch.setattr(scipy.optimize, "linprog", lambda *a, **k: Antwort())
    with pytest.raises(D.ZuGross):
        E.loese_kanten_lp(graph("c5"), (1,) * 5)


# ---------------------------------------------------------------- Analyse und Szenarien

def test_analyse_rad():
    a = E.analysiere(graph("rad"))
    assert (a.stabil, len(a.kanten_ecken), len(a.gebrochen), len(a.facetten), a.pruefung) == (12, 34, 22, 12, ())
    assert a.fehlend == 6 and a.hoechste == 4 and a.groesster_koeffizient == 2


def test_bipartit():
    assert E.ist_bipartit(graph("pfad")) and not E.ist_bipartit(graph("c5"))
    assert E.ist_bipartit(K.adj_aus_kanten(4, []))


@pytest.mark.parametrize("name", list(C.HANDGRAPHEN))
def test_handgraphen_der_app_sind_die_mini_instanzen(name):
    s = SC.handgraph(name)
    assert s.adj == graph(name)
    assert len(s.werte) == len(s.namen) == len(s.pos) == s.n


def test_pfad_beispielwerte():
    assert SC.handgraph("pfad").werte == (2, 3, 2)


def test_lagen_sind_fest_und_verschieden():
    for s in (SC.konfliktszenario(12, 15, 100, 3), SC.gnp_szenario(5, 400, 3), SC.handgraph("rad")):
        assert s.pos == SC.baue(s.quelle, s.kennung if s.quelle == "hand" else "c5", s.n, 15, 100, 400, 3).pos
        assert len({(round(x, 6), round(y, 6)) for x, y in s.pos}) == s.n
    assert SC.kreislage(4)[0] == pytest.approx((0.0, 1.0))


def test_szenario_titel_und_fehler():
    assert SC.titel(SC.handgraph("c5")) == "Fünferkreis"
    assert SC.titel(SC.konfliktszenario(8, 15, 100, 78)) == "Konfliktgraph K(8; 15; 100), Zufalls-Seed 78"
    assert SC.titel(SC.gnp_szenario(8, 400, 5)) == "Zufallsgraph G(8; 0,40), Zufalls-Seed 5"
    with pytest.raises(ValueError):
        SC.handgraph("unsinn")
    with pytest.raises(ValueError):
        SC.baue("unsinn", "c5", 5, 1, 0, 0, 1)


def test_konflikt_szenario_uebernimmt_die_instanz():
    s = SC.konfliktszenario(8, 15, 100, 78)
    assert s.adj == K.adj_aus_kanten(8, K78_KANTEN) and s.namen == tuple("12345678")
    assert s.zusatz == K78_ZUSATZ and len(s.intervalle) == 8
