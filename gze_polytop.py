"""Das Polytop der stabilen Mengen und das Kanten-LP: stabile Mengen, die halbganzzahlige Ecken-Regel, alle Facetten.

Graphen sind Tupel von Bitmasken (gze_konflikt.py). Eine stabile Menge ist eine Knotenmenge ohne Kante; ihr Punkt ist der 0/1-Vektor.
Kanten-LP: x >= 0, x_u + x_v <= 1 je Kante, x_v <= 1 je isoliertem Knoten (sonst wäre x_v unbeschränkt).
"""

from fractions import Fraction
from functools import lru_cache

import gze_dd as D
from gze_konflikt import bits

HALB = Fraction(1, 2)


class ZuVieleEcken(D.ZuGross):
    """Die Aufzählung der Ecken hat ihre Obergrenze überschritten."""


def stabile_mengen(adj) -> list:
    """Alle stabilen Mengen als Bitmasken, die leere eingeschlossen, sortiert nach Größe und Maske."""
    out = [0]
    for v in range(len(adj)):
        out += [s | 1 << v for s in out if not s & adj[v]]
    return sorted(out, key=lambda m: (m.bit_count(), m))


def punkt(maske: int, n: int) -> tuple:
    """0/1-Vektor einer Knotenmenge."""
    return tuple(maske >> i & 1 for i in range(n))


def komponenten(adj, menge: int):
    """Zusammenhangskomponenten des von `menge` erzeugten Teilgraphen, als Bitmasken."""
    rest = menge
    while rest:
        comp = rest & -rest
        rand = comp
        while rand:
            neu = 0
            for v in bits(rand):
                neu |= adj[v] & menge
            rand = neu & ~comp
            comp |= neu
        yield comp
        rest &= ~comp


def hat_ungeraden_kreis(adj, comp: int) -> bool:
    """Enthält die zusammenhängende Knotenmenge einen ungeraden Kreis? (Zweifärbung schlägt fehl.)"""
    start = (comp & -comp).bit_length() - 1
    farbe = {start: 0}
    stapel = [start]
    while stapel:
        u = stapel.pop()
        for v in bits(adj[u] & comp):
            if v not in farbe:
                farbe[v] = 1 - farbe[u]
                stapel.append(v)
            elif farbe[v] == farbe[u]:
                return True
    return False


def ist_halbanteil(adj, halbe: int) -> bool:
    """Ecken-Regel, erster Teil: Jede Komponente der Knoten mit Wert 1/2 enthält einen ungeraden Kreis."""
    return all(hat_ungeraden_kreis(adj, c) for c in komponenten(adj, halbe))


def halbganze_ecken(adj, max_ecken: int = 200_000) -> list:
    """Alle Ecken des Kanten-LP über die Halbganzzahligkeits-Regel, als Paare (Maske der Halben, Maske der Einsen).

    Ein halbganzzahliger zulässiger Punkt ist Ecke genau dann, wenn jede Komponente der Halben einen ungeraden Kreis enthält. Zulässig heißt:
    Die Einsen sind stabil und liegen weder auf den Halben noch neben ihnen. Dass jede Ecke halbganzzahlig ist, ist ein bekannter Satz
    (Balinski zugeschrieben)."""
    n = len(adj)
    mengen = stabile_mengen(adj)
    out = []
    for halbe in range(1 << n):
        if halbe and not ist_halbanteil(adj, halbe):
            continue
        sperre = halbe
        for v in bits(halbe):
            sperre |= adj[v]
        out += [(halbe, s) for s in mengen if not s & sperre]
        if len(out) > max_ecken:
            raise ZuVieleEcken("mehr Ecken als die Obergrenze")
    return out


def als_brueche(n: int, halbe: int, einsen: int) -> tuple:
    return tuple(HALB if halbe >> i & 1 else Fraction(einsen >> i & 1) for i in range(n))


def ist_ganz(x) -> bool:
    return all(v.denominator == 1 for v in x)


def nenner(x) -> int:
    """Größter Nenner einer Ecke."""
    return max((v.denominator for v in x), default=1)


@lru_cache(maxsize=256)
def facettenbeschreibung(adj: tuple, max_strahlen: int = D.MAX_STRAHLEN, max_paare: int = D.MAX_PAARE) -> D.Huelle:
    """Alle Facetten der Hülle der stabilen Mengen (volldimensional, da die leere Menge und alle Einzelknoten stabil sind)."""
    n = len(adj)
    if n == 0:
        return D.Huelle(0, (), ())
    return D.huelle([punkt(m, n) for m in stabile_mengen(adj)], max_strahlen, max_paare)


def pruefe_facetten(adj) -> list:
    """Exakte Nachprüfung der Facetten (gültig, Facettenrang, vollständig). Leere Liste = bestanden."""
    n = len(adj)
    if n == 0:
        return []
    return D.pruefe_huelle([punkt(m, n) for m in stabile_mengen(adj)], facettenbeschreibung(adj))
