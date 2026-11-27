"""Verdikte an von Hand gesetzten Werten: jeder Zweig, jede Schwelle und jede Zahl im Text."""

from fractions import Fraction as F

import pytest

import gze_evaluation as ev


# ---------------------------------------------------------------- Experiment 1

def test_ecken_bipartit():
    art, text = ev.verdict_ecken(5, 5, 0, 0, True)
    assert art == "success" and text == "Der Graph ist bipartit: Alle 5 Ecken des Kanten-LP sind stabile Mengen, es fehlt nichts."
    assert ev.verdict_ecken(5, 5, 0, 0, False)[1].startswith("Alle 5 Ecken")


def test_ecken_eine_gebrochen_und_eine_ungleichung_fehlt():
    art, text = ev.verdict_ecken(11, 12, 1, 1, False)
    assert art == "warning" and text == "11 stabile Mengen, 12 Ecken des Kanten-LP: **eine ist gebrochen.** Eine Ungleichung fehlt."


def test_ecken_mehrere_fehlende_facetten():
    text = ev.verdict_ecken(12, 34, 22, 6, False)[1]
    assert "**22 sind gebrochen.**" in text and "Dem Kanten-LP fehlen 6 Facetten." in text


# ---------------------------------------------------------------- Experiment 2

def test_stufe_kanten():
    art, text = ev.verdict_stufe_kanten(22, 21, 1)
    assert art == "info" and "22 gebrochene Ecken" in text and "21 verletzen eine Dreiecksungleichung, 1 nur die eines Kreises ab 5" in text
    assert ev.verdict_stufe_kanten(1, 0, 1)[1].startswith("1 gebrochene Ecke.")
    assert ev.verdict_stufe_kanten(0, 0, 0)[0] == "success"


def test_stufe_kanten_meldet_widerspruch_statt_zu_behaupten():
    art, text = ev.verdict_stufe_kanten(5, 3, 1)
    assert art == "error" and "Nur 4 von 5" in text


def test_stufe_ohne_aenderung():
    art, text = ev.verdict_stufe("+ Dreiecke", "Kanten", 1, 0, 0, 1)
    assert art == "info" and "ändert sich nichts: 1 gebrochene Ecke bleibt" in text
    assert ev.verdict_stufe("x", "Kanten", 3, 0, 0, 3)[1].endswith("3 gebrochene Ecken bleiben.")
    assert "Es gibt keine gebrochene Ecke" in ev.verdict_stufe("x", "y", 0, 0, 0, 0)[1]


def test_stufe_neue_ecke_wie_im_k4():
    art, text = ev.verdict_stufe("+ Dreiecke", "Kanten", 5, 5, 1, 1, "⅓ überall")
    assert art == "warning"
    assert text == ("+ Dreiecke: Von den gebrochenen Ecken der Stufe „Kanten“ (5) verschwinden alle, aber **1 neue kommt hinzu** (⅓ überall).")


def test_stufe_neue_und_alte_ecken():
    text = ev.verdict_stufe("s", "v", 5, 2, 3, 6)[1]
    assert "(5) verschwinden 2, aber **3 neue kommen hinzu**. Zusammen sind es jetzt 6." in text
    assert "(4) verschwindet keine, aber" in ev.verdict_stufe("s", "v", 4, 0, 1, 5)[1]
    assert "(4) verschwindet 1, aber" in ev.verdict_stufe("s", "v", 4, 1, 1, 4)[1]


def test_stufe_nur_abschneiden():
    art, text = ev.verdict_stufe("s", "v", 13, 13, 0, 0)
    assert art == "success" and "verschwinden alle, keine kommt hinzu. Jede Ecke ist jetzt ganzzahlig." in text
    text = ev.verdict_stufe("s", "v", 22, 21, 0, 1)[1]
    assert "verschwinden 21, keine kommt hinzu. 1 gebrochene Ecke bleibt." in text
    assert "verschwindet die einzige" in ev.verdict_stufe("s", "v", 1, 1, 0, 0)[1]


# ---------------------------------------------------------------- Experiment 3

def test_streichen_keine_facette():
    art, text = ev.verdict_streichen(False, False, 0, 0)
    assert art == "info" and text == "**Gültig, aber keine Facette:** Streichen ändert die Hülle nicht."
    assert ev.verdict_streichen(False, False, 1, 0)[0] == "error"
    assert ev.verdict_streichen(False, True, 0, 0)[0] == "error"


def test_streichen_facette():
    assert ev.verdict_streichen(True, True, 0, 0) == ("success", "**Facette:** Ohne sie ist die Beschreibung unbeschränkt.")
    assert ev.verdict_streichen(True, False, 1, 0)[1] == "**Facette:** Ohne sie entsteht 1 gebrochene Ecke."
    assert ev.verdict_streichen(True, False, 4, 0)[1] == "**Facette:** Ohne sie entstehen 4 gebrochene Ecken."
    assert ev.verdict_streichen(True, False, 0, 1)[1] == "**Facette:** Ohne sie entsteht 1 0/1-Ecke, die keine stabile Menge ist."
    assert ev.verdict_streichen(True, False, 2, 3)[1] == ("**Facette:** Ohne sie entstehen 2 gebrochene Ecken und 3 0/1-Ecken, "
                                                          "die keine stabile Menge sind.")
    assert ev.verdict_streichen(True, False, 0, 0)[0] == "error"


# ---------------------------------------------------------------- Experiment 4

def test_matroid_fall_des_vorgaengers():
    art, text = ev.verdict_matroid(True, 3, 3, False, 0, 1)
    assert art == "success" and "Partitionsmatroid" in text and "Greedy trifft bei diesen Werten das Optimum (3)" in text


def test_matroid_pfad_greedy_verliert_und_kanten_genuegen():
    art, text = ev.verdict_matroid(False, 3, 4, True, 0, 1)
    assert art == "info" and "**Kein Matroid.**" in text and "Greedy verliert 1 (3 statt 4)." in text
    assert "Die Hülle ist trotzdem ganzzahlig beschrieben: Schon die Kantenungleichungen genügen." in text


def test_matroid_rang_genuegt_ohne_ganzzahliges_kanten_lp():
    text = ev.verdict_matroid(False, 6, 6, False, 0, 1)[1]
    assert text.endswith("Die Rangungleichungen x(S) ≤ α(S) genügen trotzdem.")


def test_matroid_koeffizient_ueber_1():
    art, text = ev.verdict_matroid(False, 3, 4, False, 1, 2)
    assert art == "warning" and "eine Facette hat einen Koeffizienten über 1 (größter: 2)." in text
    assert "3 Facetten haben einen Koeffizienten" in ev.verdict_matroid(False, 3, 4, False, 3, 2)[1]


# ---------------------------------------------------------------- Experimente 5 und 6, Obergrenze

@pytest.mark.parametrize("stufe,name", [(0, "nur Kanten"), (1, "bis Cliquen"), (2, "bis Kreise und Antilöcher"),
                                        (3, "andere Rangungleichungen"), (4, "Koeffizient über 1")])
def test_haeufigkeit_nennt_nur_die_eigene_instanz(stufe, name):
    assert ev.verdict_haeufigkeit(stufe) == ("info", f"Für diese Instanz ist die höchste nötige Familie: **{name}**.")


def test_falle_alle_klassen():
    assert ev.verdict_falle("A", F(2), 2)[0] == "success"
    assert ev.verdict_falle("B", F(221), 221)[0] == "info" and "über dem Optimum" in ev.verdict_falle("B", F(221), 221)[1]
    art, text = ev.verdict_falle("C", F(4), 4)
    assert art == "warning" and "Der Wert stimmt (4)" in text and "nicht festgelegt" in text
    assert ev.verdict_falle("D", F(3), 2) == ("error", "**Klasse D:** LP-Wert 3 ist eine ganze Zahl, erreichbar ist 2.")
    assert ev.verdict_falle("E", F(5, 2), 2) == ("warning", "**Klasse E:** LP-Wert 5/2 ist gebrochen und liegt über dem Optimum 2.")
    with pytest.raises(ValueError):
        ev.verdict_falle("F", F(1), 1)


def test_nicht_bestimmt():
    art, text = ev.verdict_nicht_bestimmt("Die Rechnung")
    assert art == "warning" and text == "**Nicht bestimmt:** Die Rechnung überschreitet die Obergrenze der Aufzählung."


def test_bruchzeichen_und_anzahl():
    assert [ev.bruch(F(a, b)) for a, b in ((1, 2), (1, 3), (2, 5), (1, 5), (4, 9), (3, 1), (0, 1))] == ["½", "⅓", "⅖", "⅕", "4/9", "3", "0"]
    assert ev.anzahl(1, "Ecke", "Ecken") == "1 Ecke" and ev.anzahl(0, "Ecke", "Ecken") == "0 Ecken"
    assert ev.anzahl(2, "Ecke", "Ecken") == "2 Ecken"
