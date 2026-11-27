"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


# ---------------------------------------------------------------- Zusätze zur Vorlage: Auswahlfelder, Verdikte je Preset, Erklärungen

import pytest  # noqa: E402

import gze_constants as C  # noqa: E402
import gze_familien as FA  # noqa: E402


def _texte(at, art=("success", "info", "warning", "error")):
    return [el.value for k in art for el in getattr(at, k)]


def _alle_markdown(at):
    return "\n".join(m.value for m in at.markdown) + "\n".join(c.value for c in at.caption)


def _preset(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


ERWARTET = {
    "Pfad": ["Der Graph ist bipartit: Alle 5 Ecken", "Kein Matroid.** Greedy verliert 1 (3 statt 4)", "Schon die Kantenungleichungen genügen",
             "höchste nötige Familie: **nur Kanten**", "Klasse A"],
    "Fünferkreis": ["11 stabile Mengen, 12 Ecken des Kanten-LP: **eine ist gebrochen.** Eine Ungleichung fehlt.", "bis Kreise und Antilöcher",
                    "Klasse E", "Ohne sie entsteht 1 gebrochene Ecke"],
    "K4": ["**5 sind gebrochen.** Eine Ungleichung fehlt.", "Ein Matroid", "bis Cliquen", "Klasse D", "Ohne sie ist die Beschreibung unbeschränkt"],
    "Rad": ["**22 sind gebrochen.** Dem Kanten-LP fehlen 6 Facetten.", "eine Facette hat einen Koeffizienten über 1 (größter: 2)",
            "**Koeffizient über 1**", "Klasse D"],
    "Zwei Dreiecke": ["**13 sind gebrochen.**", "Klasse D:** LP-Wert 3 ist eine ganze Zahl, erreichbar ist 2."],
    "Konfliktgraph 8": ["48 stabile Mengen, 84 Ecken des Kanten-LP: **36 sind gebrochen.**", "Ohne sie entstehen 4 gebrochene Ecken", "Klasse C",
                        "32 verletzen eine Dreiecksungleichung, 4 nur die eines Kreises ab 5 Knoten"],
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_verdikte_je_preset(name):
    texte = " ".join(_texte(_preset(name)))
    for teil in ERWARTET[name]:
        assert teil in texte, (name, teil, texte)
    assert "Widerspruch" not in texte and "Nachprüfung" not in texte


def test_erster_aufruf_zeigt_den_konfliktgraphen():
    at = _fresh_app()
    assert [m.value for m in at.metric][:4] == ["48", "84", "36", "16"]


@pytest.mark.parametrize("stufe", list(FA.STUFEN))
@pytest.mark.parametrize("preset", ["K4", "Rad", "Konfliktgraph 8", "Pfad"])
def test_jede_stufe_laeuft_und_erklaert_sich(preset, stufe):
    at = _preset(preset)
    at.selectbox(key="stufe_select").set_value(stufe).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert C.STUFEN_TEXTE[stufe] in _alle_markdown(at)


def test_k4_dreiecke_melden_die_neue_ecke():
    at = _preset("K4")
    at.selectbox(key="stufe_select").set_value("dreiecke").run(timeout=TIMEOUT)
    texte = " ".join(_texte(at))
    assert "verschwinden alle" in texte and "1 neue kommt hinzu" in texte and "⅓ überall" in texte


def test_rad_kranz_ist_gueltig_aber_keine_facette():
    at = _preset("Rad")
    box = next(b for b in at.selectbox if b.label == "Ungleichung streichen")
    index = next(i for i, o in enumerate(box.options) if o.startswith("keine Facette") and "x(1) + x(2) + x(3) + x(4) + x(5) ≤ 2" in o)
    box.set_value(index).run(timeout=TIMEOUT)
    assert not at.exception
    assert any("Gültig, aber keine Facette" in t for t in _texte(at))


@pytest.mark.parametrize("preset", ["Fünferkreis", "Konfliktgraph 8", "Rad"])
@pytest.mark.parametrize("radio,wahl", [("greedy_werte", "alle 1"), ("greedy_werte", "Werte der Instanz"), ("falle_werte", "Werte der Instanz")])
def test_werteschalter(preset, radio, wahl):
    at = _preset(preset)
    at.radio(key=radio).set_value(wahl).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


def test_alle_erklaerungen_stehen_auf_der_seite():
    at = _fresh_app()
    tabellen = " ".join(str(df.value.to_dict()) for df in at.dataframe)
    for zeile in C.FAMILIEN_TABELLE:
        for teil in zeile:
            assert teil in tabellen, teil


@pytest.mark.parametrize("quelle", list(C.QUELLEN))
def test_quellen_und_ihre_erklaerung(quelle):
    at = _fresh_app()
    at.sidebar.radio(key="quelle_radio").set_value(quelle).run(timeout=TIMEOUT)
    assert not at.exception
    assert C.QUELLEN_TEXTE[quelle] in _alle_markdown(at)
    sichtbar = {w.key for w in list(at.sidebar.slider) + list(at.sidebar.selectbox) + list(at.sidebar.number_input)}
    from gze_presets import SICHTBAR
    assert sichtbar == set(SICHTBAR[quelle])


@pytest.mark.parametrize("hand", list(C.HANDGRAPHEN))
def test_jeder_handgraph(hand):
    at = _preset("Fünferkreis")
    at.sidebar.selectbox(key="hand_select").set_value(hand).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert C.HAND_TEXTE[hand] in _alle_markdown(at)


@pytest.mark.parametrize("quelle,werte", [("konflikt", {"n_slider": 12, "l_slider": 1, "q_slider": 0}),
                                          ("konflikt", {"n_slider": 12, "l_slider": 40, "q_slider": 500}),
                                          ("konflikt", {"n_slider": 4, "l_slider": 40, "q_slider": 500}),
                                          ("gnp", {"n_slider": 12, "p_slider": 0}), ("gnp", {"n_slider": 12, "p_slider": 1000}),
                                          ("gnp", {"n_slider": 4, "p_slider": 1000}), ("gnp", {"n_slider": 4, "p_slider": 0})])
def test_eckfaelle_der_regler_in_kombination(quelle, werte):
    at = _fresh_app()
    at.sidebar.radio(key="quelle_radio").set_value(quelle).run(timeout=TIMEOUT)
    for key, wert in werte.items():
        at.sidebar.slider(key=key).set_value(wert).run(timeout=TIMEOUT)
        assert not at.exception, (key, [str(e) for e in at.exception])
    at.selectbox(key="stufe_select").set_value("dreiecke").run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    at.radio(key="falle_werte").set_value("Werte der Instanz").run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


def test_dichter_graph_meldet_nicht_bestimmt_auf_der_dreiecksstufe():
    at = _fresh_app()
    at.sidebar.radio(key="quelle_radio").set_value("gnp").run(timeout=TIMEOUT)
    at.sidebar.slider(key="n_slider").set_value(12).run(timeout=TIMEOUT)
    at.sidebar.slider(key="p_slider").set_value(1000).run(timeout=TIMEOUT)
    at.selectbox(key="stufe_select").set_value("dreiecke").run(timeout=TIMEOUT)
    assert not at.exception
    assert any("Nicht bestimmt" in w.value for w in at.warning)


def test_zufalls_seed_knopf_wechselt_den_seed():
    at = _preset("Konfliktgraph 8")
    knopf = next(b for b in at.sidebar.button if b.label.startswith("🎲"))
    vorher = at.sidebar.number_input(key="seed_input").value
    knopf.click().run(timeout=TIMEOUT)
    assert not at.exception and at.sidebar.number_input(key="seed_input").value != vorher


def test_pdf_wird_erst_auf_klick_erzeugt():
    at = _fresh_app()
    assert "pdf" not in at.session_state
    at.button(key="pdf_erstellen").click().run(timeout=TIMEOUT)
    assert not at.exception and at.session_state["pdf"][1][:4] == b"%PDF"


def test_permalink_begrenzt_und_uebernimmt_die_werte():
    at = AppTest.from_file(APP_PATH)
    at.query_params["quelle"] = "gnp"
    at.query_params["n"] = "99"
    at.query_params["p"] = "433"
    at.query_params["seed"] = "5"
    at.run(timeout=TIMEOUT)
    assert not at.exception
    assert at.sidebar.slider(key="n_slider").value == 12 and at.sidebar.slider(key="p_slider").value == 430
    assert at.sidebar.number_input(key="seed_input").value == 5


def test_permalink_mit_unsinn_faellt_auf_den_standard_zurueck():
    at = AppTest.from_file(APP_PATH)
    at.query_params["quelle"] = "unsinn"
    at.query_params["n"] = "abc"
    at.run(timeout=TIMEOUT)
    assert not at.exception and at.sidebar.radio(key="quelle_radio").value == C.DEFAULT_QUELLE
    assert at.sidebar.slider(key="n_slider").value == C.DEFAULT_N
