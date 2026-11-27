"""Permalink, Presets und Zufalls-Seed-Button (Muster des Portfolios, mit ausblendbaren Reglern).

Je nach Quelle sind andere Regler sichtbar. Streamlit löscht den Zustand eines Reglers, der in einem Lauf nicht gezeichnet wird; deshalb
steht der zuletzt gewählte Wert jedes ausblendbaren Reglers zusätzlich unter einem eigenen Schlüssel (KEPT). Preset und Permalink schreiben
nur dorthin, und `seed_widget` setzt den Reglerzustand erst unmittelbar vor dem Zeichnen.
"""

import random
from dataclasses import dataclass
from typing import Callable

import streamlit as st

import gze_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: Callable
    default: object
    lo: float | None = None
    hi: float | None = None


def _wahl(optionen):
    def umwandeln(wert):
        wert = str(wert)
        if wert not in optionen:
            raise ValueError(wert)
        return wert
    return umwandeln


SETTING_SPECS = {
    "quelle_radio": SettingSpec("quelle", _wahl(C.QUELLEN), C.DEFAULT_QUELLE),
    "hand_select": SettingSpec("graph", _wahl(C.HANDGRAPHEN), C.DEFAULT_HAND),
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX),
    "l_slider": SettingSpec("L", int, C.DEFAULT_L, C.L_MIN, C.L_MAX),
    "q_slider": SettingSpec("q", int, C.DEFAULT_Q, C.Q_MIN, C.Q_MAX),
    "p_slider": SettingSpec("p", int, C.DEFAULT_P, C.P_MIN, C.P_MAX),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {"quelle": "quelle_radio", "hand": "hand_select", "n": "n_slider", "l": "l_slider", "q": "q_slider", "p": "p_slider",
               "seed": "seed_input"}
SCHRITTE = {"q_slider": C.Q_SCHRITT, "p_slider": C.P_SCHRITT}
# Regler je Quelle (außer der Quellenwahl selbst, die immer sichtbar ist)
SICHTBAR = {"hand": ("hand_select",), "konflikt": ("n_slider", "l_slider", "q_slider", "seed_input"),
            "gnp": ("n_slider", "p_slider", "seed_input")}
KEPT = {key: f"_kept_{key}" for key in SETTING_SPECS if key != "quelle_radio"}


def init_session_state_defaults():
    if "quelle_radio" not in st.session_state:
        st.session_state["quelle_radio"] = SETTING_SPECS["quelle_radio"].default


def wert(state_key):
    """Der geltende Wert eines Reglers, auch wenn er gerade ausgeblendet ist."""
    if state_key in st.session_state:
        return st.session_state[state_key]
    return st.session_state.get(KEPT.get(state_key, state_key), SETTING_SPECS[state_key].default)


def seed_widget(state_key):
    """Vor dem Zeichnen eines ausblendbaren Reglers: fehlt sein Zustand, kommt der zuletzt gewählte (oder der Standard-)Wert."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)


def merke(state_key):
    """Nach dem Zeichnen: den Wert behalten, falls der Regler später ausgeblendet wird."""
    st.session_state[KEPT[state_key]] = st.session_state[state_key]


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def begrenze(state_key, roh):
    """Wert aus der Adresszeile: umwandeln, auf die Grenzen beschränken, auf die Schrittweite runden."""
    spec = SETTING_SPECS[state_key]
    wert_ = spec.caster(roh)
    if spec.lo is not None:
        wert_ = max(spec.lo, min(spec.hi, wert_))
    schritt = SCHRITTE.get(state_key)
    if schritt:
        wert_ = int(spec.lo + round((wert_ - spec.lo) / schritt) * schritt)
    return wert_


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                st.session_state[KEPT.get(state_key, state_key)] = begrenze(state_key, qp[spec.url_param])
            except (ValueError, TypeError, OverflowError):
                continue
    st.session_state["permalink_loaded"] = True


def sync_query_params(quelle: str):
    """Die Adresszeile zeigt die Quelle und die Regler, die sie benutzt."""
    try:
        werte = {"quelle_radio": quelle, **{k: wert(k) for k in SICHTBAR[quelle]}}
        parameter = {SETTING_SPECS[k].url_param: str(v) for k, v in werte.items()}
        for spec in SETTING_SPECS.values():
            if spec.url_param not in parameter and spec.url_param in st.query_params:
                del st.query_params[spec.url_param]
        for k, v in parameter.items():
            st.query_params[k] = v
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key not in C.PRESETS[name]:
            continue
        if state_key in KEPT:
            st.session_state[KEPT[state_key]] = C.PRESETS[name][key]
            st.session_state.pop(state_key, None)
        else:
            st.session_state[state_key] = C.PRESETS[name][key]


def preset_passt(preset: dict, einstellung: Callable) -> bool:
    """Entspricht die Einstellung (Funktion Schlüssel -> Wert) dem Preset? Verglichen werden die Quelle und die bei ihr sichtbaren Regler."""
    schluessel_von = {state_key: key for key, state_key in PRESET_KEYS.items()}
    quelle = preset["quelle"]
    if einstellung("quelle_radio") != quelle:
        return False
    return all(einstellung(k) == preset.get(schluessel_von[k], SETTING_SPECS[k].default) for k in SICHTBAR[quelle])


def aktives_preset():
    for name, preset in C.PRESETS.items():
        if preset_passt(preset, wert):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
    st.session_state[KEPT["seed_input"]] = st.session_state["seed_input"]
