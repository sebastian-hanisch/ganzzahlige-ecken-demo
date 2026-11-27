"""Matroid-Brücke: Austauschaxiom mit Zeuge, Greedy auf dem Mengensystem der stabilen Mengen.

Ein Mengensystem (leere Menge enthalten, abgeschlossen unter Teilmengen) ist ein Matroid, wenn das Austauschaxiom gilt:
Zu je zwei Mengen A und B des Systems mit |A| < |B| gibt es ein v in B ohne A, sodass A mit v wieder zum System gehört.
Hier ist das System die Menge der stabilen Mengen eines Graphen.
"""

from itertools import combinations

from gze_konflikt import bits


def austausch_zeuge(mengen) -> tuple | None:
    """Erste Verletzung des Austauschaxioms als (A, B) mit |A| < |B|, sonst None. Reihenfolge: kleinstes |B|, dann Masken.
    Es genügt, Paare mit |B| = |A| + 1 zu prüfen: Das System ist unter Teilmengen abgeschlossen, aus jedem größeren B nimmt man eine Teilmenge
    der Größe |A| + 1. Das Prüfen läuft über alle solchen Paare."""
    system = set(mengen)
    nach_groesse = {}
    for m in sorted(mengen):
        nach_groesse.setdefault(m.bit_count(), []).append(m)
    for k in sorted(nach_groesse):
        for b in nach_groesse.get(k + 1, []):
            for a in nach_groesse[k]:
                if not any(a | 1 << v in system for v in bits(b & ~a)):
                    return a, b
    return None


def ist_cliquenvereinigung(adj) -> bool:
    """Ist der Graph eine disjunkte Vereinigung von Cliquen? (Kein induzierter Pfad mit drei Knoten.)"""
    for v in range(len(adj)):
        for u, w in combinations(list(bits(adj[v])), 2):
            if not adj[u] >> w & 1:
                return False
    return True


def matroid_zeuge(adj, mengen) -> tuple | None:
    """None, wenn die stabilen Mengen ein Matroid bilden, sonst ein Zeuge (A, B). Bei einer disjunkten Vereinigung von Cliquen ist es ein
    Partitionsmatroid; sonst findet die Suche den Zeugen schon bei |A| = 1 (ein induzierter Pfad a - b - c: A = {b}, B = {a, c})."""
    if ist_cliquenvereinigung(adj):
        return None
    return austausch_zeuge(mengen)


def greedy(adj, gewichte) -> int:
    """Greedy: Knoten nach (Gewicht absteigend, Nummer) durchgehen und nehmen, wenn die Menge stabil bleibt. Rückgabe als Bitmaske."""
    gewaehlt = 0
    for v in sorted(range(len(adj)), key=lambda i: (-gewichte[i], i)):
        if not adj[v] & gewaehlt:
            gewaehlt |= 1 << v
    return gewaehlt


def gewicht(menge: int, gewichte) -> int:
    return sum(gewichte[i] for i in bits(menge))


def beste_menge(mengen, gewichte) -> tuple:
    """(größtes Gewicht, erste Menge mit diesem Gewicht) durch Aufzählen."""
    beste = max(mengen, key=lambda m: (gewicht(m, gewichte), -m.bit_count(), -m))
    return gewicht(beste, gewichte), beste
