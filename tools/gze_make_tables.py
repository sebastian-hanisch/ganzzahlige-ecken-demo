"""Erzeugt die eingefrorenen Tabellen gze_tabellen.json.

  python tools/gze_make_tables.py           rechnet neu und schreibt gze_tabellen.json
  python tools/gze_make_tables.py --check   rechnet neu und vergleicht mit gze_tabellen.json (Exit 1 bei Abweichung)
  python tools/gze_make_tables.py --atlas   schreibt die Graphenliste tools/gze_atlas.json neu (braucht networkx)

Teile:
  census    alle Graphen mit 2 bis 7 Knoten bis auf Isomorphie (Graphenliste aus dem Atlas von networkx, als Daten in gze_atlas.json)
  familien  höchste nötige Familie je Instanz für K(n; 15; 100) und G(n; 0,4), feste Zufalls-Seeds
  falle     Klassen A bis E, exakt über alle Ecken des Kanten-LP
  highs     was der duale Simplex von HiGHS in Klasse C zurückgibt: hängt an Löser und Version und wird beim Vergleich nur als Band geprüft
Alle Teile außer "highs" sind Rechnungen mit ganzen Zahlen und Brüchen und müssen auf jeder Plattform gleich sein.
"""

import argparse
import json
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import gze_dd as D  # noqa: E402
import gze_evaluation as E  # noqa: E402
import gze_familien as FA  # noqa: E402
import gze_konflikt as K  # noqa: E402
import gze_matroid as M  # noqa: E402
import gze_polytop as P  # noqa: E402
import gze_stufen as ST  # noqa: E402

TABELLEN = ROOT / "gze_tabellen.json"
ATLAS = Path(__file__).resolve().parent / "gze_atlas.json"
SEED_START = 21000
FAMILIEN = (("K(n; 15; 100)", "konflikt"), ("G(n; 0,4)", "gnp"))
GROESSEN = ((8, 500), (10, 500), (12, 200))
FALLE_N, FALLE_ANZAHL = 8, 2000
CENSUS_STUFEN = ("kanten", "dreiecke", "cliquen", "kreise", "antiloecher")
HIGHS_BAND = 0.15       # erlaubte relative Abweichung der löserabhängigen Zählung


def paare(n):
    return [(i, j) for i in range(n) for j in range(i + 1, n)]


def schreibe_atlas():
    import networkx as nx

    graphen = []
    for g in nx.graph_atlas_g():
        n = g.number_of_nodes()
        if n < 2:
            continue
        g = nx.convert_node_labels_to_integers(g)
        maske = 0
        for k, (i, j) in enumerate(paare(n)):
            if g.has_edge(i, j):
                maske |= 1 << k
        graphen.append([n, maske])
    ATLAS.write_text(json.dumps({"quelle": f"networkx {nx.__version__}, graph_atlas_g, 2 bis 7 Knoten", "graphen": graphen},
                                separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(graphen)} Graphen geschrieben")


def lade_atlas(max_n: int = 7) -> list:
    daten = json.loads(ATLAS.read_text(encoding="utf-8"))
    out = []
    for n, maske in daten["graphen"]:
        if n <= max_n:
            out.append(K.adj_aus_kanten(n, [p for k, p in enumerate(paare(n)) if maske >> k & 1]))
    return out


def census_zaehler(adj) -> dict:
    """Alle Zählungen eines Graphen (Summanden des Census)."""
    n = len(adj)
    fac = P.facettenbeschreibung(adj).facetten
    z = {"graphen": 1}
    ecken = {s: ST.ecken_der_stufe(adj, s) for s in CENSUS_STUFEN}
    geb = {s: ST.gebrochen(e) for s, e in ecken.items()}
    stabil = len(P.stabile_mengen(adj))
    for s in CENSUS_STUFEN:
        assert len(ecken[s]) - len(geb[s]) == stabil, "ganzzahlige Ecken ungleich stabile Mengen"
        z[f"gebrochen_{s}"] = len(geb[s])
        z[f"ganzzahlig_{s}"] = int(not geb[s])
        z[f"nenner_{s}"] = {}
        for x in geb[s]:
            k = str(P.nenner(x))
            z[f"nenner_{s}"][k] = z[f"nenner_{s}"].get(k, 0) + 1
        vor = FA.VORGAENGER.get(s)
        if vor:
            alt = set(geb[vor])
            z[f"neu_{s}"] = sum(1 for x in geb[s] if x not in alt)
            z[f"mehr_{s}"] = int(len(geb[s]) > len(geb[vor]))
        if s != "kanten":
            erste = set(geb["kanten"])
            z[f"neu_gegen_kanten_{s}"] = sum(1 for x in geb[s] if x not in erste)
    # welche ungerade Kreisungleichung schneidet die Ecken des Kanten-LP ab?
    tri = FA.familie(adj, "dreiecke")
    kreise = FA.familie(adj, "kreise")
    z["schnitt_dreieck"] = z["schnitt_nur_kreis"] = z["schnitt_keine"] = 0
    for x in geb["kanten"]:
        if ST.verletzt(tri, x):
            z["schnitt_dreieck"] += 1
        elif ST.verletzt(kreise, x):
            z["schnitt_nur_kreis"] += 1
        else:
            z["schnitt_keine"] += 1
    # neue Ecken erst nach Cliquen und Kreisen
    z["neu_nach_cliquen_und_kreisen"] = int(bool(geb["kreise"]))
    t_zeilen = FA.kantenzeilen(adj) + tri + kreise
    z["t_perfekt"] = int(all(P.ist_ganz(x) for x in D.ecken(n, t_zeilen)))
    klassen = FA.klassen_zaehlen(adj, fac)
    for k in ("clique", "kreis", "antiloch", "rang", "koeffizient"):
        z[f"facetten_{k}"] = klassen[k]
    z["facetten_ohne_schnitt"] = sum(
        1 for a, b in fac
        if FA.klasse(adj, a, b) not in ("nichtnegativ", "kante", "knoten") and not any(D.wert(a, x) > b for x in geb["kanten"]))
    rang_genuegt = klassen["koeffizient"] == 0
    z["rang_genuegt"] = int(rang_genuegt)
    z["koeffizient_noetig"] = int(not rang_genuegt)
    matroid = M.austausch_zeuge(P.stabile_mengen(adj)) is None
    assert matroid == M.ist_cliquenvereinigung(adj)
    z["matroid"] = int(matroid)
    z["rang_ohne_matroid"] = int(rang_genuegt and not matroid)
    hoechste = FA.hoechste_stufe(adj, fac)
    z["hoechste"] = {str(hoechste): 1}
    return z


def addiere(ziel: dict, z: dict) -> None:
    for k, v in z.items():
        if isinstance(v, dict):
            d = ziel.setdefault(k, {})
            for k2, v2 in v.items():
                d[k2] = d.get(k2, 0) + v2
        else:
            ziel[k] = ziel.get(k, 0) + v


def census(max_n: int = 7) -> dict:
    je_n = {}
    summe = {}
    for adj in lade_atlas(max_n):
        z = census_zaehler(adj)
        addiere(je_n.setdefault(str(len(adj)), {}), z)
        addiere(summe, z)
    for d in list(je_n.values()) + [summe]:
        for k in list(d):
            if isinstance(d[k], dict):
                d[k] = dict(sorted(d[k].items()))
    return {"je_n": je_n, "summe": summe}


def instanz(art: str, n: int, seed: int) -> K.Instanz:
    return K.build(n, 15, 100, seed) if art == "konflikt" else K.gnp(n, 400, seed)


def familie_zeile(art: str, n: int, anzahl: int, start: int = SEED_START) -> dict:
    hoechste = [0] * 5
    facetten, gebrochen, kanten = [], [], 0
    for k in range(anzahl):
        inst = instanz(art, n, start + k)
        fac = P.facettenbeschreibung(inst.adj).facetten
        hoechste[FA.hoechste_stufe(inst.adj, fac)] += 1
        facetten.append(len(fac))
        gebrochen.append(sum(1 for h, _ in P.halbganze_ecken(inst.adj) if h))
        kanten += len(K.kanten(inst.adj))
    return {"art": art, "n": n, "anzahl": anzahl, "seed_von": start, "seed_bis": start + anzahl - 1, "hoechste": hoechste,
            "kanten_gesamt": kanten, "facetten_median": median(facetten), "facetten_max": max(facetten),
            "gebrochen_median": median(gebrochen), "gebrochen_max": max(gebrochen)}


def familien() -> list:
    return [familie_zeile(art, n, anzahl) for _, art in FAMILIEN for n, anzahl in GROESSEN]


def falle_instanzen(art: str, anzahl: int = FALLE_ANZAHL) -> list:
    if art == "atlas":
        return [(adj, (1,) * len(adj), (1,) * len(adj)) for adj in lade_atlas()]
    out = []
    for k in range(anzahl):
        inst = instanz(art, FALLE_N, SEED_START + k)
        out.append((inst.adj, (1,) * FALLE_N, inst.werte))
    return out


def falle_zeile(name: str, paare_) -> tuple:
    """(exakte Zeile, löserabhängige Zählung)"""
    zahl = {k: 0 for k in "ABCDE"}
    ganz_in_c = 0
    for adj, w in paare_:
        ecken = ST.ecken_der_stufe(adj, "kanten")
        f = E.falle(adj, w, ecken)
        zahl[f.klasse] += 1
        if f.klasse in "BC":
            loesung = E.loese_kanten_lp(adj, w)
            assert abs(loesung.wert - float(f.lp)) < 1e-6
            if f.klasse == "C" and loesung.ganz:
                ganz_in_c += 1
    return {"name": name, "anzahl": len(paare_), **zahl}, {"name": name, "c": zahl["C"], "ganzzahlig_in_c": ganz_in_c}


def falle_tabellen() -> tuple:
    zeilen, loeser = [], []
    atlas = [(adj, w) for adj, w, _ in falle_instanzen("atlas")]
    z, h = falle_zeile("Atlas 2 bis 7 Knoten, Werte 1", atlas)
    zeilen.append(z)
    loeser.append(h)
    for titel, art in (("G(8; 0,4)", "gnp"), ("K(8; 15; 100)", "konflikt")):
        inst = falle_instanzen(art)
        for zusatz, idx in ((", Werte 1", 1), (", Werte 1 bis 100", 2)):
            z, h = falle_zeile(titel + zusatz, [(t[0], t[idx]) for t in inst])
            zeilen.append(z)
            loeser.append(h)
    return zeilen, loeser


def rechne() -> dict:
    import scipy

    c = census()
    print("census fertig", flush=True)
    f = familien()
    print("familien fertig", flush=True)
    zeilen, loeser = falle_tabellen()
    print("falle fertig", flush=True)
    return {"census": c, "familien": f, "falle": zeilen,
            "highs": {"scipy": scipy.__version__, "methode": "highs-ds", "toleranz": E.TOLERANZ, "zeilen": loeser}}


def vergleiche(neu: dict, alt: dict) -> list:
    """Verstöße: die exakten Teile müssen gleich sein, die löserabhängige Zählung darf um HIGHS_BAND abweichen."""
    fehler = [k for k in ("census", "familien", "falle") if neu[k] != alt.get(k)]
    for z_neu, z_alt in zip(neu["highs"]["zeilen"], alt.get("highs", {}).get("zeilen", [])):
        if z_neu["c"] != z_alt["c"] or abs(z_neu["ganzzahlig_in_c"] - z_alt["ganzzahlig_in_c"]) > HIGHS_BAND * max(z_alt["c"], 1):
            fehler.append(f"highs {z_neu['name']}: {z_alt} gegen {z_neu}")
    return fehler


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--atlas", action="store_true")
    args = ap.parse_args()
    if args.atlas:
        schreibe_atlas()
        return 0
    daten = json.loads(json.dumps(rechne()))
    if args.check:
        fehler = vergleiche(daten, json.loads(TABELLEN.read_text(encoding="utf-8")))
        if fehler:
            print("ABWEICHUNG:", *fehler, sep="\n  ")
            return 1
        print("gze_tabellen.json stimmt mit der Neurechnung überein.")
        return 0
    TABELLEN.write_text(json.dumps(daten, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("geschrieben:", TABELLEN)
    return 0


if __name__ == "__main__":
    sys.exit(main())
