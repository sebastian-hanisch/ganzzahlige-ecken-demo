"""Ungleichungsfamilien, die Stufen der Beschreibung und die Einordnung von Facetten.

Familien (jede ist gültig für alle stabilen Mengen):
  Kante        x_u + x_v <= 1
  Dreieck      x(T) <= 1
  Clique       x(K) <= 1            (K Clique, hier die maximalen)
  Kreis        x(C) <= (|C|-1)/2    (C induzierter Kreis mit ungerader Länge ab 5)
  Antiloch     x(A) <= 2            (A Komplement eines induzierten ungeraden Kreises ab 7 Knoten)
  Rang         x(S) <= alpha(S)     (alpha = Größe einer größten stabilen Menge in S)
Darüber stehen Facetten mit einem Koeffizienten über 1.

Die Graphen sind klein (bis 12 Knoten); Cliquen, Kreise und Antilöcher werden durch Durchsuchen aller Knotenteilmengen bestimmt.
"""

from gze_konflikt import bits, kanten
from gze_polytop import komponenten

STUFEN = ("kanten", "dreiecke", "cliquen", "kreise", "antiloecher", "huelle")
# Mit welcher Stufe jede verglichen wird. Die Dreiecke sind ein Seitenzweig: Die maximalen Cliquen enthalten jedes Dreieck in einer Clique,
# deshalb wird auch die Cliquenstufe mit dem Kanten-LP verglichen.
VORGAENGER = {"dreiecke": "kanten", "cliquen": "kanten", "kreise": "cliquen", "antiloecher": "kreise", "huelle": "antiloecher"}
STUFEN_NAMEN = {
    "kanten": "Kanten (Kanten-LP)",
    "dreiecke": "+ Dreiecke",
    "cliquen": "+ maximale Cliquen",
    "kreise": "+ ungerade Kreise ab 5",
    "antiloecher": "+ ungerade Antilöcher ab 7",
    "huelle": "ganze Hülle",
}

# Klassen einer Facette, aufsteigend; STUFE_DER_KLASSE ist die höchste nötige Familie (0 bis 4)
KLASSEN = ("nichtnegativ", "knoten", "kante", "clique", "kreis", "antiloch", "rang", "koeffizient")
KLASSEN_NAMEN = {
    "nichtnegativ": "x_v ≥ 0",
    "knoten": "x_v ≤ 1 (isolierter Knoten)",
    "kante": "Kante",
    "clique": "Clique ab 3 Knoten",
    "kreis": "ungerader Kreis ohne Sehne ab 5",
    "antiloch": "ungerades Antiloch ab 7",
    "rang": "andere Rangungleichung",
    "koeffizient": "Koeffizient über 1",
}
STUFE_DER_KLASSE = {"nichtnegativ": 0, "knoten": 0, "kante": 0, "clique": 1, "kreis": 2, "antiloch": 2, "rang": 3, "koeffizient": 4}
HOECHSTE_NAMEN = ("nur Kanten", "bis Cliquen", "bis Kreise und Antilöcher", "andere Rangungleichungen", "Koeffizient über 1")


# ---------------------------------------------------------------- Strukturen im Graphen

def ist_clique(adj, menge: int) -> bool:
    return all(menge & ~adj[v] == 1 << v for v in bits(menge))


def max_cliquen(adj) -> list:
    """Alle maximalen Cliquen als Bitmasken, aufsteigend nach Größe und Maske."""
    n = len(adj)
    out = []
    for m in range(1, 1 << n):
        if ist_clique(adj, m) and not any(adj[v] & m == m for v in range(n) if not m >> v & 1):
            out.append(m)
    return sorted(out, key=lambda m: (m.bit_count(), m))


def cliquen(adj, mindestens: int = 3) -> list:
    """Alle Cliquen ab `mindestens` Knoten."""
    out = [m for m in range(1, 1 << len(adj)) if m.bit_count() >= mindestens and ist_clique(adj, m)]
    return sorted(out, key=lambda m: (m.bit_count(), m))


def dreiecke(adj) -> list:
    return [m for m in cliquen(adj, 3) if m.bit_count() == 3]


def ist_kreis(adj, menge: int) -> bool:
    """Erzeugt `menge` einen einzigen Kreis (zusammenhängend, jeder Knoten genau zwei Nachbarn in der Menge)?"""
    return (menge.bit_count() >= 3 and all((adj[v] & menge).bit_count() == 2 for v in bits(menge))
            and sum(1 for _ in komponenten(adj, menge)) == 1)


def ungerade_kreise(adj, mindestens: int = 5) -> list:
    """Knotenmengen aller induzierten (sehnenlosen) Kreise ungerader Länge ab `mindestens`."""
    out = [m for m in range(1, 1 << len(adj))
           if m.bit_count() >= mindestens and m.bit_count() % 2 == 1 and ist_kreis(adj, m)]
    return sorted(out, key=lambda m: (m.bit_count(), m))


def komplement(adj) -> tuple:
    voll = (1 << len(adj)) - 1
    return tuple(voll & ~a & ~(1 << i) for i, a in enumerate(adj))


def antiloecher(adj, mindestens: int = 7) -> list:
    """Knotenmengen aller induzierten Antilöcher ungerader Länge ab `mindestens` (Kreise im Komplement)."""
    return ungerade_kreise(komplement(adj), mindestens)


def alpha(adj, menge: int | None = None) -> int:
    """Größe einer größten stabilen Menge innerhalb von `menge` (Verzweigen nach einem Knoten mit größtem Grad)."""
    menge = (1 << len(adj)) - 1 if menge is None else menge
    if not menge:
        return 0
    v = max(bits(menge), key=lambda u: ((adj[u] & menge).bit_count(), -u))
    if not adj[v] & menge:
        return menge.bit_count()
    return max(alpha(adj, menge & ~(1 << v)), 1 + alpha(adj, menge & ~(1 << v) & ~adj[v]))


# ---------------------------------------------------------------- Zeilen (a, b), a·x <= b

def zeile(n: int, menge: int, b: int) -> tuple:
    """Ungleichung x(menge) <= b."""
    return (tuple(menge >> i & 1 for i in range(n)), b)


def kantenzeilen(adj) -> list:
    n = len(adj)
    z = [zeile(n, 1 << i | 1 << j, 1) for i, j in kanten(adj)]
    return z + [zeile(n, 1 << v, 1) for v in range(n) if not adj[v]]


def familie(adj, name: str) -> list:
    """Die Zeilen, die mit der Stufe `name` hinzukommen (maximale Cliquen als Cliquenzeilen)."""
    n = len(adj)
    if name == "kanten":
        return kantenzeilen(adj)
    if name == "dreiecke":
        return [zeile(n, m, 1) for m in dreiecke(adj)]
    if name == "cliquen":
        return [zeile(n, m, 1) for m in max_cliquen(adj)]
    if name == "kreise":
        return [zeile(n, m, (m.bit_count() - 1) // 2) for m in ungerade_kreise(adj, 5)]
    if name == "antiloecher":
        return [zeile(n, m, 2) for m in antiloecher(adj, 7)]
    raise ValueError(f"unbekannte Familie {name}")


def stufenzeilen(adj, stufe: str) -> list:
    """Alle Zeilen der Stufe (ohne x >= 0). Ab den maximalen Cliquen ersetzen diese die Kanten und Dreiecke, die sie enthalten."""
    if stufe == "kanten":
        return familie(adj, "kanten")
    if stufe == "dreiecke":
        # Eine Kante in einem Dreieck ist überflüssig: x_u + x_v <= x_u + x_v + x_w <= 1 (wegen x_w >= 0). Ohne diese Zeilen rechnet
        # die doppelte Beschreibung deutlich schneller, das Polytop bleibt dasselbe.
        tri = familie(adj, "dreiecke")
        kanten_frei = [z for z in familie(adj, "kanten") if not any(all(x <= y for x, y in zip(z[0], t[0])) for t in tri)]
        return kanten_frei + tri
    z = familie(adj, "cliquen")
    if stufe == "cliquen":
        return z
    z = z + familie(adj, "kreise")
    if stufe == "kreise":
        return z
    if stufe == "antiloecher":
        return z + familie(adj, "antiloecher")
    raise ValueError(f"die Stufe {stufe} hat keine eigene Zeilenliste")


# ---------------------------------------------------------------- Einordnung einer Facette

def klasse(adj, a, b) -> str:
    """Welcher Familie gehört die Ungleichung a·x <= b an? (Reihenfolge der Prüfung wie in KLASSEN.)"""
    n = len(adj)
    traeger = [i for i in range(n) if a[i]]
    m = sum(1 << i for i in traeger)
    k = len(traeger)
    if b == 0 and k == 1 and a[traeger[0]] == -1:
        return "nichtnegativ"
    if any(a[i] < 0 for i in traeger) or not k:
        raise ValueError(f"keine Ungleichung einer bekannten Form: {a} <= {b}")
    if any(a[i] != 1 for i in traeger):
        return "koeffizient"
    if b == 1 and ist_clique(adj, m):
        return {1: "knoten", 2: "kante"}.get(k, "clique")
    if k >= 5 and k % 2 == 1 and b == (k - 1) // 2 and ist_kreis(adj, m):
        return "kreis"
    if k >= 7 and k % 2 == 1 and b == 2 and ist_kreis(komplement(adj), m):
        return "antiloch"
    return "rang"


def klassen_zaehlen(adj, facetten) -> dict:
    zahl = {k: 0 for k in KLASSEN}
    for a, b in facetten:
        zahl[klasse(adj, a, b)] += 1
    return zahl


def hoechste_stufe(adj, facetten) -> int:
    """Höchste Familie, die die Hülle braucht (Index in HOECHSTE_NAMEN)."""
    return max((STUFE_DER_KLASSE[klasse(adj, a, b)] for a, b in facetten), default=0)
