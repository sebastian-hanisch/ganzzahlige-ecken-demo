"""Ausblendbare Regler: Permalink und Preset legen ihren Wert nur unter dem Merkschlüssel ab, nie im Zustand des Reglers. Sonst zeigt der
Regler später den Mindestwert, während die App mit dem gesetzten Wert rechnet (nur im echten Browser sichtbar; der Zustand ist hier die
prüfbare Invariante)."""

import pytest
from streamlit.testing.v1 import AppTest

import gze_constants as C
import gze_presets as P


def _load(module):
    import importlib

    import streamlit as st
    P = importlib.import_module(module)
    P.load_permalink_settings()
    st.session_state["stale"] = sorted(k for k in P.KEPT if k in st.session_state)
    st.session_state["kept"] = sorted(v for v in P.KEPT.values() if v in st.session_state)


def _preset(module, name):
    import importlib

    import streamlit as st
    P = importlib.import_module(module)
    P.apply_preset(name)
    st.session_state["stale"] = sorted(k for k in P.KEPT if k in st.session_state)
    st.session_state["gemerkt"] = {k: st.session_state[v] for k, v in P.KEPT.items() if v in st.session_state}
    for key in st.session_state["gemerkt"]:
        P.seed_widget(key)
    st.session_state["gesetzt"] = {key: st.session_state[key] for key in st.session_state["gemerkt"]}


def test_permalink_schreibt_nur_merkschluessel():
    at = AppTest.from_function(_load, args=("gze_presets",))
    for state_key, spec in P.SETTING_SPECS.items():
        if state_key in P.KEPT:
            at.query_params[spec.url_param] = str(spec.default)
    at.run()
    assert not at.exception
    assert at.session_state["stale"] == []
    assert at.session_state["kept"] == sorted(P.KEPT.values())


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_schreibt_nur_merkschluessel_und_seed_widget_stellt_sie_her(name):
    at = AppTest.from_function(_preset, args=("gze_presets", name))
    at.run()
    assert not at.exception
    assert at.session_state["stale"] == []
    erwartet = {P.PRESET_KEYS[k]: v for k, v in C.PRESETS[name].items() if P.PRESET_KEYS[k] in P.KEPT}
    assert at.session_state["gemerkt"] == erwartet == at.session_state["gesetzt"]


def test_begrenze():
    assert P.begrenze("n_slider", "99") == 12 and P.begrenze("n_slider", "1") == 4
    assert P.begrenze("p_slider", "433") == 430 and P.begrenze("q_slider", "-5") == 0
    assert P.begrenze("quelle_radio", "gnp") == "gnp"
    for schluessel, roh in (("n_slider", "x"), ("hand_select", "x"), ("quelle_radio", "x")):
        with pytest.raises(ValueError):
            P.begrenze(schluessel, roh)
