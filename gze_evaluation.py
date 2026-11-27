"""Kennzahlen, die Falle mit dem LP-Wert und die Verdikte (reine Funktionen aus gerechneten Werten)."""

from dataclasses import dataclass
from fractions import Fraction

import gze_dd as D
import gze_familien as FA
import gze_matroid as M
import gze_polytop as P
import gze_stufen as ST

TOLERANZ = 1e-6          # für die gebrochenen Einträge der Löserlösung

BRUCHZEICHEN = {(1, 2): "½", (1, 3): "⅓", (2, 3): "⅔", (1, 4): "¼", (3, 4): "¾", (1, 5): "⅕", (2, 5): "⅖", (3, 5): "⅗", (4, 5): "⅘"}


def bruch(x) -> str:
    """Bruch als Zeichen: 1/2 als ½, 2/5 als ⅖, sonst 'z/n'; ganze Zahlen ohne Nenner."""
    x = Fraction(x)
    if x.denominator == 1:
        return str(x.numerator)
    return BRUCHZEICHEN.get((x.numerator, x.denominator), f"{x.numerator}/{x.denominator}")


def anzahl(zahl: int, einzahl: str, mehrzahl: str) -> str:
    return f"1 {einzahl}" if zahl == 1 else f"{zahl} {mehrzahl}"


# ---------------------------------------------------------------- Analyse einer Instanz

@dataclass(frozen=True)
class Analyse:
    adj: tuple
    stabil: int                 # Zahl der stabilen Mengen, die leere eingeschlossen
    facetten: tuple             # ((a, b), ...)
    pruefung: tuple             # Verstöße der exakten Nachprüfung (leer = bestanden)
    klassen: dict               # Facettenzahl je Klasse
    hoechste: int               # höchste nötige Familie, Index in FA.HOECHSTE_NAMEN
    kanten_ecken: tuple         # alle Ecken des Kanten-LP
    fehlend: int                # Facetten, die keine Zeile des Kanten-LP sind (und nicht x >= 0)

    @property
    def gebrochen(self) -> tuple:
        return tuple(x for x in self.kanten_ecken if not P.ist_ganz(x))

    @property
    def groesster_koeffizient(self) -> int:
        return max((max(a) for a, _ in self.facetten), default=0)


def ist_bipartit(adj) -> bool:
    voll = (1 << len(adj)) - 1
    return not any(P.hat_ungeraden_kreis(adj, c) for c in P.komponenten(adj, voll))


def fehlende_facetten(adj, facetten) -> int:
    return sum(1 for a, b in facetten if FA.klasse(adj, a, b) not in ("nichtnegativ", "kante", "knoten"))


def analysiere(adj) -> Analyse:
    """Alles, was die Primäransicht braucht. Wirft D.ZuGross, wenn eine Obergrenze greift."""
    adj = tuple(adj)
    h = P.facettenbeschreibung(adj)
    return Analyse(
        adj=adj,
        stabil=len(P.stabile_mengen(adj)),
        facetten=h.facetten,
        pruefung=tuple(P.pruefe_facetten(adj)),
        klassen=FA.klassen_zaehlen(adj, h.facetten),
        hoechste=FA.hoechste_stufe(adj, h.facetten),
        kanten_ecken=tuple(ST.ecken_der_stufe(adj, "kanten")),
        fehlend=fehlende_facetten(adj, h.facetten),
    )


def mustertext(x) -> str:
    """Kurzbeschreibung einer Ecke nach ihren gebrochenen Werten: z. B. '3 × ½, 1 Eins' oder '⅓ überall'."""
    gebrochen, einsen = ST.muster(x)
    if not gebrochen:
        return "ganzzahlig"
    if len(gebrochen) == 1 and gebrochen[0][1] == len(x):
        return f"{bruch(gebrochen[0][0])} überall"
    teile = ", ".join(f"{n} × {bruch(w)}" for w, n in gebrochen)
    return teile + (f", {anzahl(einsen, 'Eins', 'Einsen')}" if einsen else ", keine Eins")


def gruppiere(ecken) -> list:
    """Gebrochene Ecken nach Muster gruppiert: [(Mustertext, [Ecken])], die häufigste Gruppe zuerst, bei Gleichstand nach Text."""
    gruppen = {}
    for x in ecken:
        gruppen.setdefault(mustertext(x), []).append(x)
    return sorted(gruppen.items(), key=lambda g: (-len(g[1]), g[0]))


# ---------------------------------------------------------------- Die Falle: ganzzahliger LP-Wert

KLASSEN_FALLE = {
    "A": "Polytop ganzzahlig",
    "B": "LP-Wert = Optimum, jede optimale Ecke ganzzahlig",
    "C": "LP-Wert = Optimum, auch eine gebrochene Ecke optimal",
    "D": "LP-Wert über dem Optimum und ganzzahlig",
    "E": "LP-Wert über dem Optimum und gebrochen",
}


@dataclass(frozen=True)
class Falle:
    klasse: str
    lp: Fraction            # LP-Wert: Maximum über alle Ecken des Kanten-LP (exakt)
    optimum: int            # größtes Gewicht einer stabilen Menge
    optimale_ecken: tuple   # alle Ecken mit dem LP-Wert


def falle(adj, gewichte, ecken) -> Falle:
    """Klasse A bis E aus allen Ecken des Kanten-LP (exakt, ohne Löser)."""
    werte = [(sum(w * v for w, v in zip(gewichte, x) if v), x) for x in ecken]
    lp = max((w for w, _ in werte), default=Fraction(0))
    lp = Fraction(lp)
    optimum, _ = M.beste_menge(P.stabile_mengen(adj), gewichte)
    optimale = tuple(x for w, x in werte if w == lp)
    if all(P.ist_ganz(x) for _, x in werte):
        klasse = "A"
    elif lp == optimum:
        klasse = "C" if any(not P.ist_ganz(x) for x in optimale) else "B"
    else:
        klasse = "D" if lp.denominator == 1 else "E"
    return Falle(klasse, lp, optimum, optimale)


@dataclass(frozen=True)
class LoeserErgebnis:
    wert: float
    x: tuple                # auf Halbe gerundet, falls innerhalb der Toleranz
    halbganz: bool
    ganz: bool


def loese_kanten_lp(adj, gewichte) -> LoeserErgebnis:
    """Das Kanten-LP mit HiGHS (dualer Simplex) lösen. Welche optimale Ecke zurückkommt, ist nicht festgelegt."""
    import numpy as np
    from scipy.optimize import linprog

    zeilen = FA.kantenzeilen(adj)
    n = len(adj)
    a = np.array([z[0] for z in zeilen], float) if zeilen else None
    b = np.array([z[1] for z in zeilen], float) if zeilen else None
    r = linprog(-np.array(gewichte, float), A_ub=a, b_ub=b, bounds=[(0, None)] * n, method="highs-ds",
                options={"time_limit": 10.0})
    if r.status != 0:
        raise D.ZuGross(f"HiGHS meldet Status {r.status}")
    gerundet = [Fraction(int(round(2 * v)), 2) for v in r.x]
    halbganz = all(abs(float(g) - v) <= TOLERANZ for g, v in zip(gerundet, r.x))
    x = tuple(gerundet) if halbganz else tuple(Fraction(float(v)).limit_denominator(1000) for v in r.x)
    return LoeserErgebnis(float(-r.fun), x, halbganz, halbganz and all(v.denominator == 1 for v in x))


# ---------------------------------------------------------------- Verdikte (Art, Text)

def verdict_ecken(stabil: int, ecken: int, gebrochen: int, fehlend: int, bipartit: bool) -> tuple:
    if gebrochen == 0:
        grund = "Der Graph ist bipartit: " if bipartit else ""
        return "success", f"{grund}Alle {ecken} Ecken des Kanten-LP sind stabile Mengen, es fehlt nichts."
    kopf = f"{stabil} stabile Mengen, {ecken} Ecken des Kanten-LP: " + (
        "**eine ist gebrochen.**" if gebrochen == 1 else f"**{gebrochen} sind gebrochen.**")
    if fehlend == 1:
        return "warning", f"{kopf} Eine Ungleichung fehlt."
    return "warning", f"{kopf} Dem Kanten-LP fehlen {fehlend} Facetten."


def verdict_stufe_kanten(gebrochen: int, dreieck: int, nur_kreis: int) -> tuple:
    """Erste Stufe: welche ungerade Kreisungleichung schneidet die gebrochenen Ecken ab?"""
    if gebrochen == 0:
        return "success", "Das Kanten-LP hat keine gebrochene Ecke. Hier gibt es nichts abzuschneiden."
    if dreieck + nur_kreis != gebrochen:
        return "error", f"Nur {dreieck + nur_kreis} von {gebrochen} gebrochenen Ecken verletzen eine ungerade Kreisungleichung (Widerspruch zum Argument)."
    ecke = anzahl(gebrochen, "gebrochene Ecke", "gebrochene Ecken")
    return "info", (f"{ecke}. **Jede verletzt eine ungerade Kreisungleichung:** "
                    f"{dreieck} verletzen eine Dreiecksungleichung, {nur_kreis} nur die eines Kreises ab 5 Knoten.")


def verdict_stufe(name: str, vorstufe: str, vorher: int, weg: int, neu: int, jetzt: int, neues_muster: str = "") -> tuple:
    """Verdikt für jede Stufe nach dem Kanten-LP, verglichen mit ihrer Vorstufe."""
    if weg == 0 and neu == 0:
        if jetzt == 0:
            return "info", f"Gegenüber der Stufe „{vorstufe}“ ändert sich nichts: Es gibt keine gebrochene Ecke."
        return "info", (f"Gegenüber der Stufe „{vorstufe}“ ändert sich nichts: "
                        f"{anzahl(jetzt, 'gebrochene Ecke bleibt', 'gebrochene Ecken bleiben')}.")
    if weg == vorher:
        verschwinden = "verschwinden alle" if vorher > 1 else "verschwindet die einzige"
    elif weg == 0:
        verschwinden = "verschwindet keine"
    else:
        verschwinden = f"{'verschwindet' if weg == 1 else 'verschwinden'} {weg}"
    kopf = f"{name}: Von den gebrochenen Ecken der Stufe „{vorstufe}“ ({vorher}) {verschwinden}"
    if neu:
        beschreibung = f" ({neues_muster})" if neues_muster else ""
        rest = f" Zusammen sind es jetzt {jetzt}." if jetzt != neu else ""
        return "warning", f"{kopf}, aber **{anzahl(neu, 'neue kommt', 'neue kommen')} hinzu**{beschreibung}.{rest}"
    if jetzt == 0:
        return "success", f"{kopf}, keine kommt hinzu. Jede Ecke ist jetzt ganzzahlig."
    return "success", f"{kopf}, keine kommt hinzu. {anzahl(jetzt, 'gebrochene Ecke bleibt', 'gebrochene Ecken bleiben')}."


def verdict_streichen(facette: bool, unbeschraenkt: bool, gebrochen: int, ganz: int) -> tuple:
    if not facette:
        if gebrochen or ganz or unbeschraenkt:
            return "error", "Eine Nicht-Facette ändert beim Streichen die Hülle (Widerspruch)."
        return "info", "**Gültig, aber keine Facette:** Streichen ändert die Hülle nicht."
    if unbeschraenkt:
        return "success", "**Facette:** Ohne sie ist die Beschreibung unbeschränkt."
    if not gebrochen and not ganz:
        return "error", "Eine Facette ändert beim Streichen nichts (Widerspruch)."
    teile = []
    if gebrochen:
        teile.append(anzahl(gebrochen, "gebrochene Ecke", "gebrochene Ecken"))
    if ganz:
        teile.append(anzahl(ganz, "0/1-Ecke, die keine stabile Menge ist,", "0/1-Ecken, die keine stabile Menge sind,"))
    verb = "entsteht" if gebrochen + ganz == 1 else "entstehen"
    return "success", f"**Facette:** Ohne sie {verb} {' und '.join(teile).rstrip(',')}."


def verdict_matroid(matroid: bool, greedy: int, optimum: int, kanten_ganz: bool, koeffizienten_facetten: int, groesster: int) -> tuple:
    """Matroid, Greedy-Verlust und die Frage, ob Rangungleichungen genügen."""
    if matroid:
        kopf = "**Ein Matroid** (ein Partitionsmatroid: je Clique höchstens ein Knoten), der Fall des Matroid-Polytops."
    else:
        kopf = "**Kein Matroid.**"
    if greedy < optimum:
        gier = f"Greedy verliert {optimum - greedy} ({greedy} statt {optimum})."
    else:
        gier = f"Greedy trifft bei diesen Werten das Optimum ({optimum})."
    if koeffizienten_facetten:
        facetten = "eine Facette hat" if koeffizienten_facetten == 1 else f"{koeffizienten_facetten} Facetten haben"
        beschreibung = f"**Rangungleichungen genügen nicht:** {facetten} einen Koeffizienten über 1 (größter: {groesster})."
        return "warning", f"{kopf} {gier} {beschreibung}"
    if matroid:
        return "success", f"{kopf} {gier} Die Rangungleichungen genügen."
    if kanten_ganz:
        return "info", f"{kopf} {gier} Die Hülle ist trotzdem ganzzahlig beschrieben: Schon die Kantenungleichungen genügen."
    return "info", f"{kopf} {gier} Die Rangungleichungen x(S) ≤ α(S) genügen trotzdem."


def verdict_haeufigkeit(hoechste: int) -> tuple:
    return "info", f"Für diese Instanz ist die höchste nötige Familie: **{FA.HOECHSTE_NAMEN[hoechste]}**."


def verdict_falle(klasse: str, lp, optimum: int) -> tuple:
    lp_text = bruch(lp) if Fraction(lp).denominator == 1 else f"{Fraction(lp).numerator}/{Fraction(lp).denominator}"
    if klasse == "A":
        return "success", f"**Klasse A:** Jede Ecke des Kanten-LP ist ganzzahlig. Hier sind LP-Wert und Optimum {optimum}; auch für jede andere Wahl der Werte stimmen beide überein."
    if klasse == "B":
        return "info", (f"**Klasse B:** LP-Wert und Optimum sind {optimum}, jede optimale Ecke ist ganzzahlig. Das Polytop hat trotzdem "
                        "gebrochene Ecken: Mit den Koeffizienten einer verletzten Facette als Werten läge das LP über dem Optimum.")
    if klasse == "C":
        return "warning", (f"**Klasse C:** Der Wert stimmt ({optimum}), aber es gibt auch eine gebrochene optimale Ecke; "
                           "welche der Löser zeigt, ist nicht festgelegt.")
    if klasse == "D":
        return "error", f"**Klasse D:** LP-Wert {lp_text} ist eine ganze Zahl, erreichbar ist {optimum}."
    if klasse == "E":
        return "warning", f"**Klasse E:** LP-Wert {lp_text} ist gebrochen und liegt über dem Optimum {optimum}."
    raise ValueError(f"unbekannte Klasse {klasse}")


def verdict_nicht_bestimmt(was: str) -> tuple:
    return "warning", f"**Nicht bestimmt:** {was} überschreitet die Obergrenze der Aufzählung."
