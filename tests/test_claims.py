"""Jede Zahl der README wird hier neu gerechnet: die Tabellen über alle Graphen bis 7 Knoten, die Familien, die Klassen A bis E und die
Handgraphen. Die eingefrorene Datei gze_tabellen.json muss mit der Neurechnung übereinstimmen; die README muss die Zahlen enthalten.
Löserabhängige Zählungen (HiGHS) werden nur als Band geprüft."""

import json
import re
from fractions import Fraction as F

import pytest

import gze_evaluation as E
import gze_familien as FA
import gze_make_tables as T
import gze_matroid as M
import gze_polytop as P
import gze_scenario as SC
import gze_stufen as ST
from conftest import ROOT, graph

README = (ROOT / "README.md").read_text(encoding="utf-8")
NORMAL = re.sub(r"\s+", " ", README.replace(" ", " "))


def zahl(n):
    """Tausender mit schmalem Zwischenraum wie in der README (normales Leerzeichen)."""
    return f"{n:,}".replace(",", " ")


def komma(x):
    return (f"{x:g}" if x == int(x) else f"{x:.1f}").replace(".", ",") if x < 1000 else (
        zahl(int(x)) if x == int(x) else zahl(int(x)) + "," + f"{x:.1f}".split(".")[1])


def steht(*teile):
    for teil in teile:
        assert teil in NORMAL, f"fehlt in der README: {teil}"


def zeile(*zellen):
    steht("| " + " | ".join(str(z) for z in zellen) + " |")


@pytest.fixture(scope="module")
def daten():
    return json.loads((ROOT / "gze_tabellen.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def census():
    return T.census()


def test_census_stimmt_mit_der_eingefrorenen_datei_ueberein(census, daten):
    assert json.loads(json.dumps(census)) == daten["census"]


def test_leiter_ueber_alle_graphen(census):
    su = census["summe"]
    assert su["graphen"] == 1251 and sorted(census["je_n"]) == list("234567")
    steht("1 251 Graphen mit 2 bis 7 Knoten (bis auf Isomorphie;")
    assert su["graphen"] - su["ganzzahlig_kanten"] == 1103
    steht("Bei 1 103 der 1 251 Graphen mit 2 bis 7 Knoten hat sie gebrochene Ecken")
    namen = {"kanten": "Kanten-LP", "dreiecke": "+ Dreiecke", "cliquen": "+ maximale Cliquen", "kreise": "+ ungerade Kreise ab 5",
             "antiloecher": "+ ungerade Antilöcher ab 7"}
    for s, name in namen.items():
        neu = "–" if s == "kanten" else zahl(su[f"neu_gegen_kanten_{s}"])
        zeile(name, zahl(su[f"gebrochen_{s}"]), neu, zahl(su[f"ganzzahlig_{s}"]), max((int(k) for k in su[f"nenner_{s}"]), default=1))
    assert (su["gebrochen_kanten"], su["gebrochen_cliquen"], su["gebrochen_kreise"], su["gebrochen_antiloecher"]) == (41046, 375, 238, 237)
    assert (su["ganzzahlig_kanten"], su["ganzzahlig_cliquen"], su["ganzzahlig_kreise"], su["ganzzahlig_antiloecher"]) == (148, 1104, 1172, 1173)


def test_welche_kreisungleichung_schneidet_ab(census):
    su = census["summe"]
    assert su["schnitt_keine"] == 0 and su["schnitt_dreieck"] + su["schnitt_nur_kreis"] == su["gebrochen_kanten"]
    steht(f"{zahl(su['schnitt_dreieck'])} der {zahl(su['gebrochen_kanten'])} gebrochenen Ecken verletzen eine Dreiecksungleichung",
          f"{su['schnitt_nur_kreis']} nur die eines ungeraden Kreises ab 5 Knoten")


def test_neue_ecken_und_kreisstufe(census):
    su = census["summe"]
    assert su["neu_cliquen"] == su["neu_gegen_kanten_cliquen"] == 3 and su["nenner_cliquen"]["3"] == 3
    assert su["gebrochen_cliquen"] - su["neu_cliquen"] == 372 == su["schnitt_nur_kreis"]
    assert su["neu_gegen_kanten_kreise"] == su["gebrochen_kreise"] == 238 and su["neu_kreise"] == 236
    assert su["neu_nach_cliquen_und_kreisen"] == su["graphen"] - su["ganzzahlig_kreise"] == 79 and su["mehr_kreise"] == 32
    steht("372 der 375 gebrochenen Ecken nach den Cliquen sind alte Ecken des Kanten-LP, 3 sind neu (Nenner 3)",
          "Keine der 238 gebrochenen Ecken nach Cliquen und Kreisen ist eine Ecke des Kanten-LP",
          "2 davon gab es schon auf der Cliquenstufe", "79 Graphen haben danach noch gebrochene Ecken",
          "Bei 32 Graphen steigt die Zahl der gebrochenen Ecken durch die Kreisungleichungen")


def test_dreiecksstufe_neue_ecken(census):
    su = census["summe"]
    steht(f"erzeugen die Dreiecke allein {zahl(su['neu_dreiecke'])} neue Ecken")
    assert su["neu_dreiecke"] == su["neu_gegen_kanten_dreiecke"]


def test_t_perfekt_rang_und_matroid(census):
    su = census["summe"]
    assert (su["t_perfekt"], su["rang_genuegt"], su["koeffizient_noetig"], su["matroid"], su["rang_ohne_matroid"]) == (789, 1232, 19, 43, 1189)
    assert census["je_n"]["6"]["koeffizient_noetig"] == 1 and census["je_n"]["7"]["koeffizient_noetig"] == 18
    steht("Rangungleichungen x(S) ≤ α(S) (mit x ≥ 0) beschreiben die Hülle bei **1 232**", "bei **19** Graphen (einer mit 6, 18 mit 7 Knoten)",
          "nur bei **43**", "1 189 Graphen ohne Matroid", "789 Graphen")


def test_facettenklassen(census):
    su = census["summe"]
    assert su["facetten_ohne_schnitt"] == 0
    for name, k in (("Clique ab 3 Knoten", "clique"), ("ungerader Kreis ohne Sehne ab 5", "kreis"), ("ungerades Antiloch ab 7", "antiloch"),
                    ("andere Rangungleichung", "rang"), ("Koeffizient über 1", "koeffizient")):
        zeile(name, zahl(su[f"facetten_{k}"]))


def test_hoechste_noetige_familie(census):
    su = census["summe"]
    zeile("alle Graphen 2 bis 7 Knoten", 1251, *[zahl(su["hoechste"].get(str(k), 0)) for k in range(5)], "–", "–")


@pytest.fixture(scope="module")
def familien():
    return T.familien()


def test_familien_stimmen_mit_der_datei_und_der_readme(familien, daten):
    assert json.loads(json.dumps(familien)) == daten["familien"]
    for f in familien:
        name = (f"K({f['n']}; 15; 100)" if f["art"] == "konflikt" else f"G({f['n']}; 0,4)")
        zeile(name, f["anzahl"], *f["hoechste"], f"{komma(f['facetten_median'])} / {f['facetten_max']}",
              f"{komma(f['gebrochen_median'])} / {zahl(f['gebrochen_max'])}")
    assert [f["anzahl"] for f in familien] == [500, 500, 200, 500, 500, 200]


@pytest.fixture(scope="module")
def falle():
    return T.falle_tabellen()


def test_falle_stimmt_mit_der_datei_und_der_readme(falle, daten):
    zeilen, loeser = falle
    assert zeilen == daten["falle"]
    for z in zeilen:
        zeile(z["name"], zahl(z["anzahl"]), *[zahl(z[k]) for k in "ABCDE"])
    g1 = zeilen[1]
    assert g1["name"] == "G(8; 0,4), Werte 1" and (g1["D"], g1["D"] + g1["E"]) == (497, 725)
    steht(f"Bei G(8; 0,4) mit Werten 1 haben {g1['D']} der {g1['D'] + g1['E']} Instanzen mit Lücke einen ganzzahligen LP-Wert")
    atlas = zeilen[0]
    steht(f"{atlas['D']} der {atlas['D'] + atlas['E']} Graphen mit Lücke")


def test_loeserzahlen_nur_als_band(falle, daten):
    _, loeser = falle
    for neu, alt in zip(loeser, daten["highs"]["zeilen"]):
        assert neu["c"] == alt["c"]
        assert abs(neu["ganzzahlig_in_c"] - alt["ganzzahlig_in_c"]) <= T.HIGHS_BAND * max(alt["c"], 1)
    g = daten["highs"]["zeilen"][1]
    steht(f"{g['ganzzahlig_in_c']} von {g['c']}", f"scipy {daten['highs']['scipy']}")


def test_vergleich_der_tabellen_meldet_abweichungen(daten):
    assert T.vergleiche(daten, daten) == []
    anders = json.loads(json.dumps(daten))
    anders["census"]["summe"]["matroid"] += 1
    assert "census" in T.vergleiche(daten, anders)
    highs = json.loads(json.dumps(daten))
    highs["highs"]["zeilen"][1]["ganzzahlig_in_c"] += 500
    assert T.vergleiche(daten, highs)
    highs["highs"]["zeilen"][1]["ganzzahlig_in_c"] -= 480
    assert T.vergleiche(daten, highs) == []                       # innerhalb des Bandes


def test_atlas_gegen_networkx():
    nx = pytest.importorskip("networkx")
    erwartet = []
    for g in nx.graph_atlas_g():
        if g.number_of_nodes() >= 2:
            erwartet.append(nx.convert_node_labels_to_integers(g))
    geladen = T.lade_atlas()
    assert len(geladen) == len(erwartet) == 1251
    for adj, g in zip(geladen, erwartet):
        assert len(adj) == g.number_of_nodes()
        assert {(i, j) for i in range(len(adj)) for j in range(i + 1, len(adj)) if adj[i] >> j & 1} == {tuple(sorted(e)) for e in g.edges}


# ---------------------------------------------------------------- Handgraphen und Beispielgraph

def _a(name):
    return E.analysiere(graph(name))


def test_handgraphen_in_der_readme():
    erwartet = {"Pfad a–b–c": ("pfad", 5, 5, 0, 5), "Fünferkreis": ("c5", 11, 12, 1, 11), "K4": ("k4", 5, 10, 5, 5),
                "Rad mit fünf Speichen": ("rad", 12, 34, 22, 12), "Zwei Dreiecke mit Brücke": ("zwei", 15, 28, 13, 9)}
    for titel, (name, stabil, ecken, geb, fac) in erwartet.items():
        a = _a(name)
        assert (a.stabil, len(a.kanten_ecken), len(a.gebrochen), len(a.facetten)) == (stabil, ecken, geb, fac)
        zeile(titel, stabil, ecken, geb, fac)


def test_pfad_greedy_und_zeuge():
    adj = graph("pfad")
    w = SC.handgraph("pfad").werte
    assert M.gewicht(M.greedy(adj, w), w) == 3 and M.beste_menge(P.stabile_mengen(adj), w)[0] == 4
    assert M.austausch_zeuge(P.stabile_mengen(adj)) == (0b010, 0b101)
    steht("Greedy nimmt nur b (Wert 3), das Optimum ist a und c (Wert 4)", "(2, 3, 2)")


def test_fuenferkreis_k4_und_zwei_dreiecke():
    c5 = graph("c5")
    f = E.falle(c5, (1,) * 5, ST.ecken_der_stufe(c5, "kanten"))
    assert (f.lp, f.optimum) == (F(5, 2), 2)
    k4 = graph("k4")
    b = ST.stufenbericht(k4, "dreiecke", P.facettenbeschreibung(k4).facetten)
    assert (b.vorher, b.weg, b.neu) == (5, 5, ((F(1, 3),) * 4,))
    zwei = graph("zwei")
    f = E.falle(zwei, (1,) * 6, ST.ecken_der_stufe(zwei, "kanten"))
    assert (f.lp, f.optimum, f.klasse) == (3, 2, "D")
    steht("LP-Wert 5/2, Optimum 2", "alle 5 gebrochenen Ecken ab und erzeugen eine neue: überall ⅓ (Summe 4/3)",
          "LP-Wert 3, Optimum 2")


def test_rad_leiter_und_koeffizient_2():
    rad = graph("rad")
    fac = P.facettenbeschreibung(rad).facetten
    b = ST.stufenbericht(rad, "kanten", fac)
    namen = [s for s, _ in b.schneider]
    assert (namen.count("dreiecke"), namen.count("kreise")) == (21, 1)
    k = ST.stufenbericht(rad, "kreise", fac)
    assert k.gebrochen == ((F(2, 5),) * 5 + (F(1, 5),),)
    assert ((1, 1, 1, 1, 1, 2), 2) in fac and ((1, 1, 1, 1, 1, 0), 2) not in fac
    steht("21 verletzen ein Dreieck, eine nur die Ungleichung des Kranzes", "Kranz ⅖, Nabe ⅕", "x(Kranz) + 2·x_Nabe ≤ 2",
          "12 Facetten")


def test_beispielgraph_seed_78():
    s = SC.konfliktszenario(8, 15, 100, 78)
    a = E.analysiere(s.adj)
    fac = a.facetten
    b = ST.stufenbericht(s.adj, "kanten", fac)
    namen = [x for x, _ in b.schneider]
    assert (a.stabil, len(a.kanten_ecken), len(a.gebrochen), len(fac)) == (48, 84, 36, 16)
    assert (namen.count("dreiecke"), namen.count("kreise")) == (32, 4)
    kreis = next(k for k in ST.kandidaten(s.adj, fac) if k.klasse == "kreis" and k.facette)
    r = ST.streiche(s.adj, fac, kreis)
    assert (len(r.neu_gebrochen), len(r.neu_ganz)) == (4, 0)
    w = M.greedy(s.adj, s.werte)
    assert (M.gewicht(w, s.werte), M.beste_menge(P.stabile_mengen(s.adj), s.werte)[0]) == (172, 221)
    steht("48 stabile Mengen, 84 Ecken des Kanten-LP, davon 36 gebrochen", "32 verletzen das Dreieck, 4 nur die Fünferkreis-Ungleichung",
          "16 Facetten", "ohne die Kreisfacette entstehen 4 gebrochene Ecken", "Greedy 172, Optimum 221")


def test_dreiecksfacette_im_rad_bringt_eine_01_ecke():
    rad = graph("rad")
    fac = P.facettenbeschreibung(rad).facetten
    k = next(k for k in ST.kandidaten(rad, fac) if k.zeile == ((1, 1, 0, 0, 0, 1), 1))
    r = ST.streiche(rad, fac, k)
    assert (len(r.neu_gebrochen), len(r.neu_ganz)) == (0, 1)
    steht("eine 0/1-Ecke, die keine stabile Menge ist")


def test_familien_namen_decken_die_stufen():
    assert FA.HOECHSTE_NAMEN == ("nur Kanten", "bis Cliquen", "bis Kreise und Antilöcher", "andere Rangungleichungen", "Koeffizient über 1")
