"""Presets: Vollständigkeit, gültige Werte, Standard-Preset gleich Standardeinstellung, Eigenschaften der Beispielinstanzen."""

import pytest

import gze_constants as C
import gze_evaluation as E
import gze_familien as FA
import gze_presets as P
import gze_scenario as SC


def test_every_preset_has_help():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    assert all(C.PRESET_HELP.values())


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_werte_liegen_in_den_grenzen(name):
    preset = C.PRESETS[name]
    assert preset["quelle"] in C.QUELLEN
    for key, wert in preset.items():
        state_key = P.PRESET_KEYS[key]
        assert P.begrenze(state_key, wert) == wert, (name, key)
    assert {P.PRESET_KEYS[k] for k in preset} >= {"quelle_radio", *P.SICHTBAR[preset["quelle"]]}


def test_standard_preset_entspricht_den_standardwerten():
    preset = C.PRESETS[C.DEFAULT_PRESET]
    assert P.preset_passt(preset, lambda k: P.SETTING_SPECS[k].default)


def test_jedes_preset_ist_von_den_anderen_unterscheidbar():
    for name, preset in C.PRESETS.items():
        werte = {P.PRESET_KEYS[k]: v for k, v in preset.items()}
        einstellung = lambda k, w=werte: w.get(k, P.SETTING_SPECS[k].default)  # noqa: E731
        assert [n for n, pr in C.PRESETS.items() if P.preset_passt(pr, einstellung)] == [name]


def _szenario(preset):
    return SC.baue(preset["quelle"], preset.get("hand", C.DEFAULT_HAND), preset.get("n", C.DEFAULT_N), preset.get("l", C.DEFAULT_L),
                   preset.get("q", C.DEFAULT_Q), preset.get("p", C.DEFAULT_P), preset.get("seed", C.DEFAULT_SEED))


def test_beispiel_konfliktgraph_hat_genau_einen_fuenferkreis_und_ein_dreieck_und_zusatzkanten():
    s = _szenario(C.PRESETS["Konfliktgraph 8"])
    assert len(FA.ungerade_kreise(s.adj, 5)) == 1 and len(FA.dreiecke(s.adj)) == 1 and s.zusatz
    assert E.ist_bipartit(s.adj) is False


def test_jedes_preset_zeigt_einen_anderen_fall():
    """Die Presets sind nicht austauschbar: höchste nötige Familie und Zahl der gebrochenen Ecken."""
    werte = {}
    for name, preset in C.PRESETS.items():
        a = E.analysiere(_szenario(preset).adj)
        werte[name] = (a.hoechste, len(a.gebrochen))
    assert werte == {"Pfad": (0, 0), "Fünferkreis": (2, 1), "K4": (1, 5), "Rad": (4, 22), "Zwei Dreiecke": (1, 13),
                     "Konfliktgraph 8": (2, 36)}
