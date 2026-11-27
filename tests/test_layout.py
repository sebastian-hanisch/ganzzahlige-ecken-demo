"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Welche Regler sichtbar sind, hängt von der Quelle ab. Die Hervorhebung vergleicht die Quelle und die bei ihr sichtbaren Regler
(`preset_passt`); der Test unten stellt sicher, dass jeder sichtbare Regler in SETTING_SPECS steht und seine Änderung die Markierung aufhebt."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import gze_constants as C
import gze_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    """Button-Typ je Preset-Name (die Preset-Buttons der Seitenleiste)."""
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def _hervorgehoben(at):
    return [n for n, typ in _typen(at).items() if typ == "primary"]


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    assert _hervorgehoben(_app()) == [C.DEFAULT_PRESET]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _hervorgehoben(at) == [name]
    at.run()
    assert _hervorgehoben(at) == [name]


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs():
    for quelle in C.QUELLEN:
        at = _app()
        at.sidebar.radio(key="quelle_radio").set_value(quelle).run()
        schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
        assert schluessel == {"quelle_radio"} | set(P.SICHTBAR[quelle])
        assert schluessel <= set(P.SETTING_SPECS)


def test_jeder_regler_ist_bei_mindestens_einer_quelle_sichtbar():
    assert {"quelle_radio"} | {k for v in P.SICHTBAR.values() for k in v} == set(P.SETTING_SPECS)


def _preset_zur(quelle):
    return next((n for n, pr in C.PRESETS.items() if pr["quelle"] == quelle), None)


@pytest.mark.parametrize("state_key", [k for k in P.SETTING_SPECS if k != "quelle_radio"])
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    """Regler der Konflikt- und Handquelle: vom passenden Preset aus ändern. p_slider (nur G(n, p), kein Preset): Quelle wechseln hebt auf."""
    quelle = next(q for q, ks in P.SICHTBAR.items() if state_key in ks and _preset_zur(q)) if state_key != "p_slider" else "gnp"
    at = _app()
    name = _preset_zur(quelle)
    if name:
        at.sidebar.button(key=f"preset_{name}").click().run()
        assert _hervorgehoben(at) == [name]
    else:
        at.sidebar.radio(key="quelle_radio").set_value(quelle).run()
        assert _hervorgehoben(at) == []
    spec = P.SETTING_SPECS[state_key]
    regler = _regler(at, state_key)
    if state_key == "hand_select":
        regler.set_value("k4" if regler.value != "k4" else "rad").run()
        assert _hervorgehoben(at) == [n for n, pr in C.PRESETS.items() if pr.get("hand") == regler.value]
        return
    neu = spec.hi if regler.value != spec.hi else spec.lo
    regler.set_value(neu).run()
    assert not at.exception
    assert _hervorgehoben(at) == []
    if name:
        at.sidebar.button(key=f"preset_{name}").click().run()
        assert _hervorgehoben(at) == [name]


def test_quellenwechsel_hebt_auf_und_rueckkehr_markiert_wieder():
    at = _app()
    at.sidebar.radio(key="quelle_radio").set_value("gnp").run()
    assert _hervorgehoben(at) == []
    at.sidebar.radio(key="quelle_radio").set_value("konflikt").run()
    assert _hervorgehoben(at) == [C.DEFAULT_PRESET]


def test_ausgeblendete_werte_bleiben_erhalten():
    at = _app()
    at.sidebar.slider(key="n_slider").set_value(11).run()
    at.sidebar.slider(key="q_slider").set_value(250).run()
    at.sidebar.radio(key="quelle_radio").set_value("hand").run()
    at.sidebar.radio(key="quelle_radio").set_value("konflikt").run()
    assert at.sidebar.slider(key="n_slider").value == 11 and at.sidebar.slider(key="q_slider").value == 250
