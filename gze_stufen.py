"""Die Leiter der Beschreibungen: Ecken je Stufe, welche Familie welche gebrochene Ecke abschneidet, und was beim Streichen passiert."""

from dataclasses import dataclass
from math import lcm

import gze_constants as C
import gze_dd as D
import gze_familien as FA
import gze_polytop as P


def ecken_der_stufe(adj, stufe: str) -> list:
    """Alle Ecken der Beschreibung auf dieser Stufe als sortierte Liste von Bruch-Tupeln (mit x >= 0).
    Kanten-LP über die Halbganzzahligkeits-Regel, ganze Hülle sind die stabilen Mengen, dazwischen doppelte Beschreibung."""
    n = len(adj)
    if stufe == "kanten":
        return sorted(P.als_brueche(n, h, s) for h, s in P.halbganze_ecken(adj, C.MAX_ECKEN))
    if stufe == "huelle":
        return sorted(P.als_brueche(n, 0, m) for m in P.stabile_mengen(adj))
    return D.ecken(n, FA.stufenzeilen(adj, stufe), C.MAX_STRAHLEN_STUFE, C.MAX_PAARE_STUFE)


def gebrochen(ecken) -> list:
    return [x for x in ecken if not P.ist_ganz(x)]


def mit_nenner(x) -> tuple:
    """Eine Ecke als (ganzzahlige Zähler, gemeinsamer Nenner): x_v = Zähler_v / Nenner. Der Vergleich mit Zeilen braucht dann keine Brüche."""
    n = lcm(*(v.denominator for v in x)) if x else 1
    return tuple(v.numerator * (n // v.denominator) for v in x), n


def verletzt(zeilen, x) -> list:
    """Indizes der Zeilen (a, b), die x verletzt (a·x > b)."""
    z, n = mit_nenner(x)
    return [i for i, (a, b) in enumerate(zeilen) if D.wert(a, z) > b * n]


def schnittzaehlung(ecken, zeilen) -> int:
    """Wie viele der Ecken verletzen mindestens eine der Zeilen?"""
    return sum(1 for x in ecken if verletzt(zeilen, x))


def schneidende_familien(adj, stufe: str, facetten) -> list:
    """Die Familien oberhalb der Stufe in fester Reihenfolge, als (Schlüssel, Zeilen). Zuletzt die Facetten der Hülle, die zu keiner Familie gehören."""
    reihe = list(FA.STUFEN[1:-1])
    start = FA.STUFEN.index(stufe)
    out = [(name, FA.familie(adj, name)) for name in reihe[start:]]
    rest = [(a, b) for a, b in facetten if FA.klasse(adj, a, b) in ("rang", "koeffizient")]
    return out + [("weitere", rest)]


def erste_schneidende(adj, x, familien) -> tuple | None:
    """(Familienschlüssel, verletzte Zeilen) der ersten Familie, die x abschneidet; None, wenn keine x verletzt (dann ist x in der Hülle)."""
    for name, zeilen in familien:
        v = verletzt(zeilen, x)
        if v:
            return name, [zeilen[i] for i in v]
    return None


def muster(x) -> tuple:
    """Muster einer Ecke: sortierte Liste der gebrochenen Werte mit ihrer Anzahl und die Zahl der Einsen."""
    zahl = {}
    for v in x:
        if v.denominator > 1:
            zahl[v] = zahl.get(v, 0) + 1
    return tuple(sorted(zahl.items())), sum(1 for v in x if v == 1)


@dataclass(frozen=True)
class Stufenbericht:
    stufe: str
    ecken: int             # alle Ecken der Stufe
    gebrochen: tuple       # gebrochene Ecken der Stufe
    neu: tuple             # davon keine Ecke der vorigen Stufe
    weg: int               # gebrochene Ecken der vorigen Stufe, die diese Stufe nicht mehr hat
    vorher: int            # Zahl der gebrochenen Ecken der vorigen Stufe
    schneider: tuple       # je gebrochener Ecke (Familienschlüssel, verletzte Zeilen)


def stufenbericht(adj, stufe: str, facetten, ecken_je_stufe=None) -> Stufenbericht:
    """Bericht zu einer Stufe. ecken_je_stufe: optionaler Rechner Stufe -> Ecken (für einen Zwischenspeicher)."""
    rechne = ecken_je_stufe or (lambda s: ecken_der_stufe(adj, s))
    ecken = rechne(stufe)
    geb = gebrochen(ecken)
    vorstufe = FA.VORGAENGER.get(stufe)
    vorher = gebrochen(rechne(vorstufe)) if vorstufe else []
    alt = set(vorher)
    jetzt = set(geb)
    neu = tuple(x for x in geb if x not in alt) if vorstufe else ()
    weg = sum(1 for x in vorher if x not in jetzt)
    schneider = ()
    if geb:
        familien = schneidende_familien(adj, stufe, facetten)
        schneider = tuple(erste_schneidende(adj, x, familien) for x in geb)
    return Stufenbericht(stufe, len(ecken), tuple(geb), neu, weg, len(vorher), schneider)


# ---------------------------------------------------------------- Nötig oder überflüssig?

@dataclass(frozen=True)
class Kandidat:
    zeile: tuple          # (a, b)
    klasse: str
    facette: bool


def kandidaten(adj, facetten) -> list:
    """Streichbare Ungleichungen: alle Facetten außer x >= 0, dazu die gültigen Nicht-Facetten aus den Familien (Kanten, Cliquen, ungerade Kreise)."""
    out = [Kandidat(z, FA.klasse(adj, *z), True) for z in facetten if FA.klasse(adj, *z) != "nichtnegativ"]
    vorhanden = set(facetten)
    zusatz = FA.kantenzeilen(adj)
    zusatz += [FA.zeile(len(adj), m, 1) for m in FA.cliquen(adj, 3)]
    zusatz += FA.familie(adj, "kreise")
    for z in dict.fromkeys(zusatz):
        if z not in vorhanden:
            out.append(Kandidat(z, FA.klasse(adj, *z), False))
    reihenfolge = {k: i for i, k in enumerate(FA.KLASSEN)}
    return sorted(out, key=lambda k: (not k.facette, reihenfolge[k.klasse], k.zeile))


@dataclass(frozen=True)
class Streichung:
    facette: bool
    unbeschraenkt: bool
    neu_gebrochen: tuple       # neue gebrochene Ecken
    neu_ganz: tuple            # neue 0/1-Ecken, die keine stabile Menge sind


def streiche(adj, facetten, kandidat: Kandidat) -> Streichung:
    """Beschreibung = alle Facetten (bei einer Nicht-Facette zusätzlich diese Zeile); dann die gewählte Ungleichung streichen und die Ecken neu bestimmen."""
    n = len(adj)
    zeilen = [z for z in facetten if FA.klasse(adj, *z) != "nichtnegativ"]
    if kandidat.facette:
        zeilen = [z for z in zeilen if z != kandidat.zeile]
    # Alle Koeffizienten sind >= 0 (die Hülle ist nach unten abgeschlossen): Das System ist genau dann unbeschränkt, wenn ein Knoten in keiner
    # Zeile mehr vorkommt. Dann ist keine Eckenrechnung nötig.
    if any(not any(a[v] > 0 for a, _ in zeilen) for v in range(n)):
        return Streichung(kandidat.facette, True, (), ())
    stabil = {P.als_brueche(n, 0, m) for m in P.stabile_mengen(adj)}
    ecken = D.ecken(n, zeilen, C.MAX_STRAHLEN_STREICHEN, C.MAX_PAARE_STREICHEN)
    neu = [x for x in ecken if x not in stabil]
    return Streichung(kandidat.facette, False, tuple(x for x in neu if not P.ist_ganz(x)), tuple(x for x in neu if P.ist_ganz(x)))
