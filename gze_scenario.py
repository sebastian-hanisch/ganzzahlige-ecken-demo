"""Die Instanzen: fünf Handgraphen mit festen Knotenlagen und Beispielwerten, Konfliktgraphen und Zufallsgraphen.

Die Knotenlagen sind fest: Handgraphen haben eigene Koordinaten, die erzeugten Graphen liegen auf einem Kreis in der Reihenfolge der Knoten.
Dieselbe Instanz wird in allen Ansichten gleich gezeichnet.
"""

import math
from dataclasses import dataclass

import gze_constants as C
import gze_konflikt as K


@dataclass(frozen=True)
class Szenario:
    quelle: str
    kennung: str           # z. B. "c5" oder "K(8; 15; 100), Zufalls-Seed 78"
    adj: tuple
    werte: tuple           # "Werte der Instanz" (ganze Zahlen)
    namen: tuple           # Knotenbezeichnungen
    pos: tuple             # (x, y) je Knoten
    intervalle: tuple = ()
    zusatz: tuple = ()

    @property
    def n(self) -> int:
        return len(self.adj)


def kreislage(n: int, radius: float = 1.0) -> list:
    """Knoten gleichmäßig auf einem Kreis, der erste oben, dann im Uhrzeigersinn."""
    return [(radius * math.sin(2 * math.pi * i / n), radius * math.cos(2 * math.pi * i / n)) for i in range(n)]


def _ring(n):
    return [(i, (i + 1) % n) for i in range(n)]


def handgraph(name: str) -> Szenario:
    if name == "pfad":
        kanten = [(0, 1), (1, 2)]
        namen, pos, werte = ("a", "b", "c"), [(-1.0, 0.0), (0.0, 0.0), (1.0, 0.0)], (2, 3, 2)
    elif name == "c5":
        kanten = _ring(5)
        namen, pos, werte = ("1", "2", "3", "4", "5"), kreislage(5), (3, 2, 3, 2, 2)
    elif name == "k4":
        kanten = [(i, j) for i in range(4) for j in range(i + 1, 4)]
        namen, pos, werte = ("1", "2", "3", "4"), kreislage(3) + [(0.0, 0.0)], (3, 2, 2, 2)
    elif name == "rad":
        kanten = _ring(5) + [(i, 5) for i in range(5)]
        namen, pos, werte = ("1", "2", "3", "4", "5", "N"), kreislage(5) + [(0.0, 0.0)], (2, 2, 2, 2, 2, 3)
    elif name == "zwei":
        kanten = [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (2, 3)]
        namen = ("1", "2", "3", "4", "5", "6")
        pos = [(-1.5, 0.7), (-1.5, -0.7), (-0.5, 0.0), (0.5, 0.0), (1.5, 0.7), (1.5, -0.7)]
        werte = (4, 3, 2, 2, 3, 4)
    else:
        raise ValueError(f"unbekannter Handgraph {name}")
    n = len(namen)
    return Szenario("hand", name, K.adj_aus_kanten(n, kanten), werte, namen, tuple(pos))


def _erzeugt(quelle: str, kennung: str, inst: K.Instanz) -> Szenario:
    namen = tuple(str(i + 1) for i in range(inst.n))
    return Szenario(quelle, kennung, inst.adj, inst.werte, namen, tuple(kreislage(inst.n)), inst.intervalle, inst.zusatz)


def konfliktszenario(n: int, laenge: int, q: int, seed: int) -> Szenario:
    return _erzeugt("konflikt", f"K({n}; {laenge}; {q}), Zufalls-Seed {seed}", K.build(n, laenge, q, seed))


def gnp_szenario(n: int, p: int, seed: int) -> Szenario:
    return _erzeugt("gnp", f"G({n}; {p / 1000:.2f}), Zufalls-Seed {seed}".replace(".", ","), K.gnp(n, p, seed))


def baue(quelle: str, hand: str, n: int, laenge: int, q: int, p: int, seed: int) -> Szenario:
    if quelle == "hand":
        return handgraph(hand)
    if quelle == "konflikt":
        return konfliktszenario(n, laenge, q, seed)
    if quelle == "gnp":
        return gnp_szenario(n, p, seed)
    raise ValueError(f"unbekannte Quelle {quelle}")


def titel(s: Szenario) -> str:
    if s.quelle == "hand":
        return C.HANDGRAPHEN[s.kennung]
    return ("Konfliktgraph " if s.quelle == "konflikt" else "Zufallsgraph ") + s.kennung
