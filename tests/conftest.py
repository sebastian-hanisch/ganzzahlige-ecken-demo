"""Gemeinsame Mini-Instanzen: jede Einheit wird an Graphen geprüft, deren Ergebnis von Hand nachrechenbar ist.

Knoten sind ab 0 nummeriert. pfad: a-b-c. c5: Fünferkreis. k4: vollständiger Graph. rad: Kranz 0..4 mit Nabe 5. zwei: Dreiecke {0,1,2} und
{3,4,5}, verbunden durch die Kante 2-3."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import gze_konflikt as K  # noqa: E402

KANTEN = {
    "pfad": (3, [(0, 1), (1, 2)]),
    "c5": (5, [(0, 1), (1, 2), (2, 3), (3, 4), (0, 4)]),
    "k4": (4, [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]),
    "rad": (6, [(0, 1), (1, 2), (2, 3), (3, 4), (0, 4), (0, 5), (1, 5), (2, 5), (3, 5), (4, 5)]),
    "zwei": (6, [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (2, 3)]),
}
# Konfliktgraph K(8; 15; 100) zum Zufalls-Seed 78: Kanten, Belegungen und Zusatzkanten von Hand nach der Zugregel nachgerechnet
K78_KANTEN = [(0, 4), (1, 3), (1, 7), (2, 3), (2, 4), (2, 5), (2, 6), (4, 6), (6, 7)]
K78_INTERVALLE = ((36, 46), (57, 75), (4, 33), (3, 9), (27, 32), (11, 17), (19, 32), (80, 82))
K78_WERTE = (60, 66, 46, 57, 78, 28, 67, 27)
K78_ZUSATZ = ((0, 4), (1, 3), (1, 7), (6, 7))


def graph(name: str) -> tuple:
    n, kanten = KANTEN[name]
    return K.adj_aus_kanten(n, kanten)


@pytest.fixture
def graphen():
    return {name: graph(name) for name in KANTEN}
