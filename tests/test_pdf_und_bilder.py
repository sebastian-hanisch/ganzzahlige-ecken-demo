"""PDF-Export (nur Latin-1) und die Abbildungen: Zeichen, Struktur, gesperrte Achsen."""

import pytest

import gze_constants as C
import gze_evaluation as E
import gze_pdf_export as PDF
import gze_polytop as P
import gze_scenario as SC
import gze_visualization as V


@pytest.mark.parametrize("name", list(C.HANDGRAPHEN))
def test_pdf_fuer_jeden_handgraphen(name):
    s = SC.handgraph(name)
    a = E.analysiere(s.adj)
    verdikte = [E.verdict_ecken(a.stabil, len(a.kanten_ecken), len(a.gebrochen), a.fehlend, False)[1],
                E.verdict_matroid(False, 1, 2, False, 1, 2)[1], E.verdict_haeufigkeit(4)[1],
                E.verdict_streichen(True, False, 1, 1)[1], "„Anführung“ – Strich ⅖ ≥ 0"]
    daten = PDF.erzeuge_pdf(SC.titel(s), a, s.namen, verdikte)
    assert daten[:4] == b"%PDF" and len(daten) > 1000


def test_pdf_fuer_einen_dichten_konfliktgraphen_mit_zusatzkanten():
    s = SC.konfliktszenario(12, 25, 300, 4)
    a = E.analysiere(s.adj)
    assert PDF.erzeuge_pdf(SC.titel(s), a, s.namen, [])[:4] == b"%PDF"


def test_latin1_ersetzt_alle_zeichen_und_meldet_unbekannte():
    assert PDF.latin1("½ ⅓ ≤ α – „x“") == '1/2 1/3 <= alpha - "x"'
    with pytest.raises(UnicodeEncodeError):
        PDF.latin1("∑")


def test_ungleichung_in_worten():
    namen = ("a", "b", "N")
    assert PDF.ungleichung((1, 1, 0), 1, namen) == "x(a) + x(b) ≤ 1"
    assert PDF.ungleichung((1, 1, 2), 2, namen) == "x(a) + x(b) + 2 x(N) ≤ 2"
    assert PDF.ungleichung((0, -1, 0), 0, namen) == "x(b) ≥ 0"


def test_facettenzeilen_ohne_nichtnegativitaet_in_familienreihenfolge():
    s = SC.handgraph("rad")
    a = E.analysiere(s.adj)
    zeilen = PDF.facettenzeilen(s.adj, a.facetten, s.namen)
    assert len(zeilen) == 6 and [z[0] for z in zeilen] == ["Clique ab 3 Knoten"] * 5 + ["Koeffizient über 1"]
    assert zeilen[-1][1] == "x(1) + x(2) + x(3) + x(4) + x(5) + 2 x(N) ≤ 2"


def _achsen_gesperrt(fig):
    layout = fig.to_plotly_json()["layout"]
    return all(layout[k].get("fixedrange") for k in layout if k.startswith(("xaxis", "yaxis")))


@pytest.mark.parametrize("name", list(C.HANDGRAPHEN))
def test_graph_zeichnet_jede_kante_und_jeden_knoten(name):
    s = SC.handgraph(name)
    fig = V.build_graph(s, x=P.als_brueche(s.n, 1, 0), markiert=0b11)
    linien = [t for t in fig.data if t.mode == "lines"]
    kanten = sum(list(t.x).count(None) for t in linien)
    assert kanten == sum(a.bit_count() for a in s.adj) // 2
    assert len(fig.layout.annotations) == s.n and _achsen_gesperrt(fig)
    assert fig.layout.yaxis.scaleanchor == "x"


def test_graph_trennt_zusatzkanten_und_markierung():
    s = SC.konfliktszenario(8, 15, 100, 78)
    fig = V.build_graph(s)
    namen = {t.name for t in fig.data if t.mode == "lines"}
    assert namen == {"Konflikt", "nur Zusatzregel"}
    fig2 = V.build_graph(s, markiert=(1 << 8) - 1)
    assert {t.name for t in fig2.data if t.mode == "lines"} == {"in der markierten Menge"}


def test_zeitplan_hat_einen_balken_je_auftrag():
    s = SC.konfliktszenario(8, 15, 100, 78)
    fig = V.build_zeitplan(s)
    assert len(fig.data[0].y) == 8 and list(fig.data[0].base) == [a for a, _ in s.intervalle] and _achsen_gesperrt(fig)


def test_3d_polytop_des_pfads():
    s = SC.handgraph("pfad")
    a = E.analysiere(s.adj)
    mengen = P.stabile_mengen(s.adj)
    punkte = [P.punkt(m, 3) for m in mengen]
    flaechen, kanten = V.flaechen_und_kanten(punkte, a.facetten)
    assert len(flaechen) == 5 and sorted(len(f) for f in flaechen) == [3, 3, 3, 3, 4]
    assert len(kanten) == 8                                                  # Euler: 5 Ecken - 8 Kanten + 5 Flächen = 2
    fig = V.build_polytop_3d(punkte, a.facetten, s.namen, [str(m) for m in mengen])
    assert sum(t.type == "mesh3d" for t in fig.data) == 5


def test_haeufigkeit_anteile_summieren_zu_100():
    fig = V.build_haeufigkeit([("a", [1, 1, 2, 0, 0]), ("b", [0, 0, 0, 0, 5])], 2)
    summen = [sum(t.x[i] for t in fig.data) for i in range(2)]
    assert summen == [pytest.approx(100), pytest.approx(100)] and _achsen_gesperrt(fig)
    assert fig.data[2].name.endswith("(diese Instanz)")
