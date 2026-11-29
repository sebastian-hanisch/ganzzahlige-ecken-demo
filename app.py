"""Alle Ecken, alle Facetten - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Stabile Mengen an kleinen Graphen: alle Ecken des Kanten-LP neben allen Facetten der ganzzahligen Hülle, welche Ungleichung welche gebrochene
Ecke abschneidet, was beim Streichen einer Ungleichung passiert, was jenseits der Matroide gilt und warum ein ganzzahliger LP-Wert wenig sagt.

Lauffähig mit: streamlit run app.py
"""

import json
from pathlib import Path

import pandas as pd
import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import gze_constants as C
import gze_dd as D
import gze_evaluation as E
import gze_familien as FA
import gze_matroid as M
import gze_pdf_export as PDF
import gze_polytop as P
import gze_scenario as SC
import gze_stufen as ST
import gze_visualization as V
from gze_layout import dunkles_design, kopf_css
from gze_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    merke,
    randomize_seed,
    seed_widget,
    sidebar_presets,
    sync_query_params,
    wert,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Alle Ecken, alle Facetten – Sebastian Hanisch", layout="wide")

TABELLEN = Path(__file__).resolve().parent / "gze_tabellen.json"
REPO = "https://github.com/sebastian-hanisch/"


@st.cache_data(show_spinner=False)
def _tabellen():
    return json.loads(TABELLEN.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False, max_entries=64)
def _analyse(adj):
    return E.analysiere(adj)


@st.cache_data(show_spinner=False, max_entries=256)
def _ecken(adj, stufe):
    return ST.ecken_der_stufe(adj, stufe)


@st.cache_data(show_spinner=False, max_entries=128)
def _bericht(adj, stufe, facetten):
    return ST.stufenbericht(adj, stufe, facetten, lambda s: _ecken(adj, s))


@st.cache_data(show_spinner=False, max_entries=128)
def _streiche(adj, facetten, kandidat):
    return ST.streiche(adj, facetten, kandidat)


@st.cache_data(show_spinner=False, max_entries=128)
def _loese(adj, gewichte):
    return E.loese_kanten_lp(adj, gewichte)


def zahl(n) -> str:
    """Ganze Zahl mit geschütztem Leerzeichen als Tausendertrennung."""
    return f"{n:,}".replace(",", " ")


def zeige(verdikt):
    art, text = verdikt
    getattr(st, art)(text)


def menge_text(maske, namen):
    return "{" + ", ".join(namen[i] for i in range(len(namen)) if maske >> i & 1) + "}"


def maske_von(zeile_):
    return sum(1 << i for i, c in enumerate(zeile_[0]) if c)


def tabelle(spalten: dict):
    st.dataframe(pd.DataFrame(spalten), hide_index=True, width="stretch")


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in gze_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Alle Ecken, alle Facetten")
st.markdown(
    f"""
Beim [Matroid-Polytop]({REPO}matroid-polytop-demo) war die Beschreibung vollständig bekannt, und Greedy genügte. Hier gilt das Austauschaxiom
im Allgemeinen nicht mehr: Gesucht sind **stabile Mengen** (Knotenmengen ohne Kante) in kleinen Graphen. Die App zeigt **alle Ecken** des **Kanten-LP** neben
**allen Facetten** der ganzzahligen Hülle und fragt, welche Ungleichung welche gebrochene Ecke abschneidet.
Unten folgen sechs Experimente (🔬), der Abschnitt **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/halbe-auftraege-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Die Demo stellt sich Aufträge vor, von denen sich manche **ausschließen**. Gesucht ist eine Auswahl ohne solche Paare mit möglichst großem Gesamtwert. Ein Rechenverfahren, das nur eine Regel je ausschließendem Paar kennt, erlaubt auch **Anteile** und antwortet dann manchmal mit halben Aufträgen.

Die Demo zeigt bei kleinen Beispielen alle **Ecken** dieses Verfahrens, also die äußersten erlaubten Antworten. Daneben stehen die Regeln, die nur brauchbare Ecken übrig lassen. Sie verfolgen, welche Regel welche unbrauchbare Ecke abschneidet: für Gruppen, in denen sich alle ausschließen, für bestimmte Ringe und für schwierigere Muster. Außerdem sehen Sie, dass eine ganze Antwort nicht beweist, dass alle Ecken ganz sind.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/halbe-auftraege-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert Alle Ecken, alle Facetten", expanded=True):
    st.markdown(
        """
1. **Kanten-LP:** Jeder Knoten bekommt eine Zahl $x_v$ zwischen 0 und 1, und je Kante gilt $x_u + x_v \\le 1$. Die ganzzahligen Lösungen sind genau
   die stabilen Mengen. Diese Beschreibung ist eine LP-Relaxierung: Die Bedingung „ganzzahlig“ ist weggelassen.
2. **Ecken:** Die Eckpunkte dieses Polytops sind entweder stabile Mengen oder **gebrochen**. Beim Kanten-LP stehen dort nur 0, ½ und 1.
3. **Hülle:** Das kleinste Polytop, das alle stabilen Mengen enthält, hat seine eigenen Ungleichungen. Eine **Facette** ist eine davon, ohne
   die die Beschreibung größer würde. Die App rechnet alle Facetten mit ganzen Zahlen aus und prüft sie einzeln nach.
4. **Leiter:** Zwischen Kanten-LP und Hülle liegen bekannte Familien: Dreiecke und Cliquen, ungerade Kreise, Antilöcher, Rangungleichungen.
        """
    )

with st.expander("Die Ungleichungsfamilien: was ist was?", expanded=True):
    tabelle({"Familie": [f[0] for f in C.FAMILIEN_TABELLE], "Ungleichung": [f[1] for f in C.FAMILIEN_TABELLE],
             "In Worten": [f[2] for f in C.FAMILIEN_TABELLE], "Beispiel": [f[3] for f in C.FAMILIEN_TABELLE]})
    st.caption("$x(S)$ steht für die Summe der $x_v$ über alle Knoten $v$ in $S$. Alle Familien sind für jede stabile Menge erfüllt.")

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    quelle = st.radio("Quelle des Graphen", list(C.QUELLEN), format_func=C.QUELLEN.get, key="quelle_radio")
    st.caption(C.QUELLEN_TEXTE[quelle])
    if quelle == "hand":
        seed_widget("hand_select")
        hand = st.selectbox("Handgraph", list(C.HANDGRAPHEN), format_func=C.HANDGRAPHEN.get, key="hand_select")
        merke("hand_select")
        st.caption(C.HAND_TEXTE[hand])
    else:
        seed_widget("n_slider")
        st.slider("Knoten n", *bounds("n_slider"), key="n_slider",
                  help="Zahl der Knoten (Aufträge). Bis 12 rechnet die App alle Facetten und alle Ecken des Kanten-LP; einzelne Zwischenstufen sind bei dichten Graphen „nicht bestimmt“.")
        merke("n_slider")
        if quelle == "konflikt":
            seed_widget("l_slider")
            st.slider("Mittlere Auftragsdauer L", *bounds("l_slider"), key="l_slider",
                      help="Dauer gleichverteilt von 1 bis 2L − 1, Start von 0 bis 99. Längere Aufträge überschneiden sich öfter.")
            merke("l_slider")
            seed_widget("q_slider")
            st.slider("Zusatzregel q (Promille)", *bounds("q_slider"), key="q_slider", step=C.Q_SCHRITT,
                      help="Wahrscheinlichkeit je Auftragspaar für einen Konflikt ohne Zeitbezug. Bei q = 0 bleibt ein Intervallgraph.")
            merke("q_slider")
        else:
            seed_widget("p_slider")
            st.slider("Kantenwahrscheinlichkeit p (Promille)", *bounds("p_slider"), key="p_slider", step=C.P_SCHRITT,
                      help="Jede Kante kommt unabhängig mit dieser Wahrscheinlichkeit vor.")
            merke("p_slider")
        seed_widget("seed_input")
        st.number_input("Zufalls-Seed der Instanz", *bounds("seed_input"), key="seed_input", step=1)
        merke("seed_input")
        st.button("🎲 Neue Instanz generieren", width="stretch", on_click=randomize_seed)

sync_query_params(quelle)
s = SC.baue(quelle, wert("hand_select"), int(wert("n_slider")), int(wert("l_slider")), int(wert("q_slider")), int(wert("p_slider")),
            int(wert("seed_input")))
signatur = f"{s.quelle}-{s.kennung}-{len(s.adj)}-{hash(s.adj)}"   # nur für Widget-Schlüssel innerhalb der Sitzung

# --- Ergebnis --------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
try:
    with st.spinner("Rechne alle Ecken und Facetten (bei 12 Knoten bis etwa 2 Sekunden) ..."):
        a = _analyse(s.adj)
except D.ZuGross:
    zeige(E.verdict_nicht_bestimmt("Die Beschreibung dieses Graphen"))
    st.stop()
if a.pruefung:
    st.error("Die exakte Nachprüfung der Facetten ist fehlgeschlagen: " + "; ".join(a.pruefung))

links, rechts = st.columns([1, 1])
with links:
    st.markdown(f"**{SC.titel(s)}**")
    st.plotly_chart(V.build_graph(s), width="stretch", key=f"graph_{signatur}")
    if s.zusatz:
        st.caption("Gestrichelt: Konflikte nur aus der Zusatzregel, ohne Überschneidung der Zeiten.")
    if s.intervalle:
        with st.expander("Zeitplan der Aufträge"):
            st.plotly_chart(V.build_zeitplan(s), width="stretch", key=f"zeit_{signatur}")
with rechts:
    m1, m2 = st.columns(2)
    m1.metric("Stabile Mengen (mit der leeren)", a.stabil)
    m2.metric("Ecken des Kanten-LP", len(a.kanten_ecken))
    m3, m4 = st.columns(2)
    m3.metric("davon gebrochen", len(a.gebrochen))
    m4.metric("Facetten der Hülle", len(a.facetten))
    zahlen = [(FA.KLASSEN_NAMEN[k], a.klassen[k]) for k in FA.KLASSEN if a.klassen[k]]
    tabelle({"Facetten nach Familie": [z[0] for z in zahlen], "Anzahl": [z[1] for z in zahlen]})
    if not a.pruefung:
        st.caption("Jede Facette ist exakt nachgeprüft: gültig, ihre straffen Punkte spannen eine Seitenfläche auf, und zusammen "
                   "beschreiben sie genau die Hülle (doppelte Beschreibung in beide Richtungen, ohne Gleitkomma).")
with st.expander("Alle Facetten als Ungleichungen (ohne x_v ≥ 0)"):
    zeilen_ = PDF.facettenzeilen(s.adj, a.facetten, s.namen)
    tabelle({"Ungleichung": [z[1] for z in zeilen_], "Familie": [z[0] for z in zeilen_]})

pdf_platz = st.container()
st.markdown("---")

# --- 1 -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 1. Alle Ecken neben der Hülle")
verdikt1 = E.verdict_ecken(a.stabil, len(a.kanten_ecken), len(a.gebrochen), a.fehlend, E.ist_bipartit(s.adj))
zeige(verdikt1)
if a.gebrochen:
    gruppen = E.gruppiere(a.gebrochen)
    tabelle({"Muster der gebrochenen Ecke": [g[0] for g in gruppen], "Anzahl": [len(g[1]) for g in gruppen],
             "größter Nenner": [max(P.nenner(x) for x in g[1]) for g in gruppen]})
    sp1, sp2 = st.columns([1, 2])
    with sp1:
        gi = st.selectbox("Muster zeigen", range(len(gruppen)), format_func=lambda i: gruppen[i][0], key=f"g1_{signatur}")
        ecken_g = gruppen[gi][1]
        nr = 1
        if len(ecken_g) > 1:
            nr = st.slider("Ecke Nr. in diesem Muster", 1, len(ecken_g), 1, key=f"nr1_{signatur}_{gi}")
        ecke = ecken_g[nr - 1]
        st.markdown(f"Summe der Einträge: **{E.bruch(sum(ecke))}**, größte stabile Menge: **{FA.alpha(s.adj)}** Knoten.")
    with sp2:
        st.plotly_chart(V.build_graph(s, x=ecke, hoehe=340), width="stretch", key=f"ecke1_{signatur}")
else:
    st.caption("Jede Ecke des Kanten-LP ist der 0/1-Vektor einer stabilen Menge.")
if s.quelle == "hand" and s.kennung == "pfad":   # 3D nur bei drei Knoten
    st.markdown("**Das Polytop im Raum** (nur beim Pfad: drei Knoten, also drei Koordinaten)")
    mengen = P.stabile_mengen(s.adj)
    punkte = [P.punkt(m_, 3) for m_ in mengen]
    st.plotly_chart(V.build_polytop_3d(punkte, a.facetten, s.namen, [menge_text(m_, s.namen) for m_ in mengen]), width="stretch",
                    key="polytop3d")
    st.caption("Fünf Ecken, jede eine stabile Menge. Kanten-LP und Hülle sind hier dasselbe Polytop.")

st.markdown("---")

# --- 2 -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 2. Welche Ungleichung schneidet welche Ecke ab?")
stufe = st.selectbox("Stufe der Beschreibung", list(FA.STUFEN), format_func=FA.STUFEN_NAMEN.get, key="stufe_select")
st.caption(C.STUFEN_TEXTE[stufe])
verdikt2 = None
try:
    with st.spinner("Rechne die Ecken dieser Stufe (bei dichten Graphen bis etwa 2 Sekunden) ..."):
        b = _bericht(s.adj, stufe, a.facetten)
except D.ZuGross:
    verdikt2 = E.verdict_nicht_bestimmt(f"Die Ecken der Stufe „{FA.STUFEN_NAMEN[stufe]}“ (oder ihrer Vorstufe) bei diesem Graphen")
    zeige(verdikt2)
    st.caption("Bei dichten Graphen hat die Stufe mit den Dreiecken sehr viele Ecken. Bitte eine andere Stufe wählen.")
else:
    if stufe == "kanten":
        erste = [name for name, _ in b.schneider]
        verdikt2 = E.verdict_stufe_kanten(len(b.gebrochen), erste.count("dreiecke"), erste.count("kreise"))
    else:
        muster_neu = E.mustertext(b.neu[0]) if b.neu else ""
        if len(b.neu) > 1 and len({E.mustertext(x) for x in b.neu}) > 1:
            muster_neu = f"eine davon: {muster_neu}"
        verdikt2 = E.verdict_stufe(FA.STUFEN_NAMEN[stufe], FA.STUFEN_NAMEN[FA.VORGAENGER[stufe]], b.vorher, b.weg, len(b.neu),
                                   len(b.gebrochen), muster_neu)
    zeige(verdikt2)
    st.markdown(f"Ecken dieser Stufe: **{b.ecken}**, davon gebrochen: **{len(b.gebrochen)}**.")
    if b.gebrochen:
        neu_set = set(b.neu)
        gruppen2 = {}
        for x, (familie_, _) in zip(b.gebrochen, b.schneider):
            schluessel = (E.mustertext(x), x in neu_set, familie_)
            gruppen2.setdefault(schluessel, []).append(x)
        liste = sorted(gruppen2.items(), key=lambda g: (-len(g[1]), g[0]))
        namen_familie = {**FA.STUFEN_NAMEN, "weitere": "weitere Facetten der Hülle"}
        tabelle({"Muster": [k[0] for k, _ in liste], "neu auf dieser Stufe": ["ja" if k[1] else "nein" for k, _ in liste],
                 "erste abschneidende Familie darüber": [namen_familie[k[2]].lstrip("+ ") for k, _ in liste],
                 "Anzahl": [len(v) for _, v in liste]})
        sp1, sp2 = st.columns([1, 2])
        with sp1:
            wahl = st.selectbox("Gruppe zeigen", range(len(liste)), key=f"g2_{signatur}_{stufe}",
                                format_func=lambda i: f"{liste[i][0][0]} ({'neu' if liste[i][0][1] else 'alt'})")
            ecken_g = liste[wahl][1]
            nr = 1
            if len(ecken_g) > 1:
                nr = st.slider("Ecke Nr. in dieser Gruppe", 1, len(ecken_g), 1, key=f"nr2_{signatur}_{stufe}_{wahl}")
            ecke = ecken_g[nr - 1]
            familien = ST.schneidende_familien(s.adj, stufe, a.facetten)
            familie_, verletzte = ST.erste_schneidende(s.adj, ecke, familien)
            st.markdown("Verletzt in dieser Familie:")
            for z in verletzte[:6]:
                links_wert = E.bruch(D.wert(z[0], ecke))
                st.markdown(f"- {PDF.ungleichung(z[0], z[1], s.namen)}: links steht {links_wert}")
            if len(verletzte) > 6:
                st.caption(f"und {len(verletzte) - 6} weitere")
        with sp2:
            st.plotly_chart(V.build_graph(s, x=ecke, markiert=maske_von(verletzte[0]), hoehe=340), width="stretch",
                            key=f"ecke2_{signatur}_{stufe}")
            st.caption("Rot: die Knoten der ersten verletzten Ungleichung.")

st.markdown("---")

# --- 3 -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 3. Nötig oder überflüssig?")
st.caption("Ausgangspunkt sind alle Facetten, bei einer Nicht-Facette zusätzlich diese. Die gewählte Ungleichung wird gestrichen, und "
           "die Ecken werden neu bestimmt. Die Zeilen x_v ≥ 0 bleiben immer stehen.")
kands = ST.kandidaten(s.adj, a.facetten)
verdikt3 = None
if kands:
    standard = max((i for i, k in enumerate(kands) if k.facette), default=0)
    ki = st.selectbox(
        "Ungleichung streichen", range(len(kands)), index=standard, key=f"k3_{signatur}",
        format_func=lambda i: (f"{'Facette' if kands[i].facette else 'keine Facette'}: {PDF.ungleichung(*kands[i].zeile, s.namen)} "
                               f"({FA.KLASSEN_NAMEN[kands[i].klasse]})"))
    kand = kands[ki]
    try:
        with st.spinner("Rechne die Ecken ohne diese Ungleichung ..."):
            r = _streiche(s.adj, a.facetten, kand)
    except D.ZuGross:
        verdikt3 = E.verdict_nicht_bestimmt("Die Beschreibung ohne diese Ungleichung")
        zeige(verdikt3)
    else:
        verdikt3 = E.verdict_streichen(r.facette, r.unbeschraenkt, len(r.neu_gebrochen), len(r.neu_ganz))
        zeige(verdikt3)
        neu_ecke = (r.neu_gebrochen or r.neu_ganz or (None,))[0]
        sp1, sp2 = st.columns([1, 2])
        with sp1:
            st.markdown(f"Gestrichen: **{PDF.ungleichung(*kand.zeile, s.namen)}**")
            if neu_ecke is not None:
                st.markdown(f"Eine neue Ecke: {E.mustertext(neu_ecke) if neu_ecke in r.neu_gebrochen else 'ein 0/1-Vektor, keine stabile Menge'}; "
                            f"links steht {E.bruch(D.wert(kand.zeile[0], neu_ecke))} statt höchstens {kand.zeile[1]}.")
        with sp2:
            st.plotly_chart(V.build_graph(s, x=neu_ecke, markiert=maske_von(kand.zeile), hoehe=320), width="stretch",
                            key=f"streich_{signatur}")
else:
    st.info("Dieser Graph hat keine streichbare Ungleichung.")

st.markdown("---")

# --- 4 -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 4. Jenseits der Matroide")
mengen = P.stabile_mengen(s.adj)
zeuge = M.matroid_zeuge(s.adj, mengen)
if zeuge is None:
    st.markdown("Das **Austauschaxiom** gilt: Zu je zwei stabilen Mengen A und B mit |A| < |B| lässt sich ein Knoten aus B zu A hinzufügen. "
                "Der Graph ist eine disjunkte Vereinigung von Cliquen.")
else:
    st.markdown(f"Das **Austauschaxiom** ist verletzt: A = {menge_text(zeuge[0], s.namen)} und B = {menge_text(zeuge[1], s.namen)} sind "
                "stabil, A ist kleiner als B, aber kein Knoten aus B lässt sich zu A hinzufügen.")
art4 = st.radio("Werte für Greedy und Optimum", ["Werte der Instanz", "alle 1"], key="greedy_werte", horizontal=True)
gew4 = s.werte if art4 == "Werte der Instanz" else (1,) * s.n
gierig = M.greedy(s.adj, gew4)
opt4, beste = M.beste_menge(mengen, gew4)
koeff_facetten = a.klassen["koeffizient"]
verdikt4 = E.verdict_matroid(zeuge is None, M.gewicht(gierig, gew4), opt4, not a.gebrochen, koeff_facetten, a.groesster_koeffizient)
zeige(verdikt4)
unterschrift = [f"{s.namen[i]} ({gew4[i]})" for i in range(s.n)]
sp1, sp2 = st.columns(2)
with sp1:
    st.markdown(f"**Greedy** (größter Wert zuerst, bei Gleichstand die kleinere Nummer): {menge_text(gierig, s.namen)}, "
                f"Wert {M.gewicht(gierig, gew4)}")
    st.plotly_chart(V.build_graph(s, x=P.als_brueche(s.n, 0, gierig), hoehe=300, unterschrift=unterschrift), width="stretch",
                    key=f"greedy_{signatur}")
with sp2:
    st.markdown(f"**Optimum** (alle stabilen Mengen verglichen): {menge_text(beste, s.namen)}, Wert {opt4}")
    st.plotly_chart(V.build_graph(s, x=P.als_brueche(s.n, 0, beste), hoehe=300, unterschrift=unterschrift), width="stretch",
                    key=f"opt_{signatur}")
st.caption("Dunkel: gewählte Knoten; in Klammern der Wert je Knoten.")
zensus = _tabellen()["census"]["summe"]
st.markdown(
    f"**Zum Vergleich, alle {zahl(zensus['graphen'])} Graphen mit 2 bis 7 Knoten** (bis auf Isomorphie): Die stabilen Mengen bilden bei "
    f"**{zensus['matroid']}** ein Matroid. Die Rangungleichungen (mit x ≥ 0) beschreiben die Hülle bei **{zahl(zensus['rang_genuegt'])}**, "
    f"darunter **{zahl(zensus['rang_ohne_matroid'])}** ohne Matroid; bei **{zensus['koeffizient_noetig']}** braucht die Hülle einen "
    "Koeffizienten über 1."
)

st.markdown("---")

# --- 5 -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 5. Wie oft braucht man was?")
verdikt5 = E.verdict_haeufigkeit(a.hoechste)
zeige(verdikt5)
daten = _tabellen()
namen_fam = {"konflikt": "K(n; 15; 100)", "gnp": "G(n; 0,4)"}
zeilen5 = [("alle Graphen 2 bis 7 Knoten", [daten["census"]["summe"]["hoechste"].get(str(k), 0) for k in range(5)])]
zeilen5 += [(f"{namen_fam[f['art']].replace('n;', str(f['n']) + ';')} ({f['anzahl']})", f["hoechste"]) for f in daten["familien"]]
st.plotly_chart(V.build_haeufigkeit(zeilen5, a.hoechste), width="stretch", key="haeufigkeit")
st.caption(
    "Vorgerechnet (tools/gze_make_tables.py). Je Instanz zählt die höchste Familie, die eine Facette braucht; jede Stufe schließt die "
    "vorigen ein. K(n; 15; 100): Konfliktgraph mit mittlerer Dauer 15 und Zusatzregel 100 Promille; G(n; 0,4): Zufallsgraph. Zufalls-Seeds "
    "ab 21000, Zahl der Instanzen in Klammern. Alle Familien sind ausgedacht."
)
with st.expander("Zahlen zu den Familien und zur Leiter über alle Graphen bis 7 Knoten"):
    fam = daten["familien"]
    tabelle({"Familie": [namen_fam[f["art"]].replace("n;", str(f["n"]) + ";") for f in fam], "Instanzen": [f["anzahl"] for f in fam],
             **{FA.HOECHSTE_NAMEN[k]: [f["hoechste"][k] for f in fam] for k in range(5)},
             "Facetten (Median)": [f["facetten_median"] for f in fam], "Facetten (größte Zahl)": [f["facetten_max"] for f in fam],
             "gebrochene Ecken des Kanten-LP (Median)": [f["gebrochen_median"] for f in fam],
             "(größte Zahl)": [f["gebrochen_max"] for f in fam]})
    su = daten["census"]["summe"]
    stufen_z = ("kanten", "dreiecke", "cliquen", "kreise", "antiloecher")
    tabelle({"Stufe (alle Graphen 2 bis 7 Knoten)": [FA.STUFEN_NAMEN[x] for x in stufen_z],
             "gebrochene Ecken (Summe über Graphen)": [su[f"gebrochen_{x}"] for x in stufen_z],
             "davon keine Ecke des Kanten-LP": [0 if x == "kanten" else su[f"neu_gegen_kanten_{x}"] for x in stufen_z],
             "Graphen ohne gebrochene Ecke": [su[f"ganzzahlig_{x}"] for x in stufen_z]})
    st.markdown(
        f"Von den {zahl(su['gebrochen_kanten'])} gebrochenen Ecken der Kanten-LPs verletzen {zahl(su['schnitt_dreieck'])} eine Dreiecksungleichung "
        f"und {su['schnitt_nur_kreis']} nur die eines ungeraden Kreises ab 5 Knoten; keine übersteht beide. Nach Cliquen und Kreisen haben "
        f"{su['neu_nach_cliquen_und_kreisen']} Graphen noch gebrochene Ecken, und keine davon ist eine Ecke des Kanten-LP. Bei "
        f"{su['mehr_kreise']} Graphen steigt die Zahl der gebrochenen Ecken durch die Kreisungleichungen."
    )

st.markdown("---")

# --- 6 -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 6. Falle: „Der LP-Wert ist ganzzahlig, also ist alles in Ordnung.“")
art6 = st.radio("Werte der Knoten", ["alle 1", "Werte der Instanz"], key="falle_werte", horizontal=True)
gew6 = (1,) * s.n if art6 == "alle 1" else s.werte
f = E.falle(s.adj, gew6, a.kanten_ecken)
m1, m2, m3 = st.columns(3)
m1.metric("LP-Wert (Maximum über alle Ecken)", E.bruch(f.lp))
m2.metric("Optimum (beste stabile Menge)", f.optimum)
m3.metric("Klasse", f.klasse)
verdikt6 = E.verdict_falle(f.klasse, f.lp, f.optimum)
zeige(verdikt6)
st.caption("Klassen: " + "; ".join(f"{k} = {v}" for k, v in E.KLASSEN_FALLE.items()) + ".")
sp1, sp2 = st.columns(2)


def beschriftung6(x):
    """Knotenbeschriftung mit Eckenwert und, bei den Werten der Instanz, dem Wert in Klammern."""
    return [f"{s.namen[i]}: {E.bruch(x[i])}" + ("" if art6 == "alle 1" else f" ({gew6[i]})") for i in range(s.n)]


with sp1:
    try:
        loesung = _loese(s.adj, gew6)
    except D.ZuGross as fehler:
        st.warning(f"Der Löser hat keine Lösung geliefert ({fehler}).")
    else:
        art_text = "eine ganzzahlige Ecke" if loesung.ganz else f"eine gebrochene Ecke ({E.mustertext(loesung.x)})"
        wert_text = f"{loesung.wert:g}".replace(".", ",")
        st.markdown(f"**Das liefert der Löser** (HiGHS, dualer Simplex): {art_text}, Wert {wert_text}")
        st.plotly_chart(V.build_graph(s, x=loesung.x, hoehe=300, unterschrift=beschriftung6(loesung.x)), width="stretch",
                        key=f"loeser_{signatur}")
with sp2:
    opt = f.optimale_ecken
    gebrochen_opt = [x for x in opt if not P.ist_ganz(x)]
    st.markdown(f"**Alle optimalen Ecken:** {len(opt)}, davon gebrochen: {len(gebrochen_opt)}")
    sortiert = sorted(opt, key=lambda x: (P.ist_ganz(x), x))
    j = 1
    if len(sortiert) > 1:
        j = st.slider("Optimale Ecke Nr. (gebrochene zuerst)", 1, len(sortiert), 1, key=f"opt6_{signatur}_{art6}")
    st.plotly_chart(V.build_graph(s, x=sortiert[j - 1], hoehe=300, unterschrift=beschriftung6(sortiert[j - 1])), width="stretch",
                    key=f"optecke_{signatur}")
st.markdown(
    "**Weder ein ganzzahliger LP-Wert noch eine ganzzahlige Antwort des Lösers beweist, dass das Polytop ganzzahlig ist.** "
    "Welche optimale Ecke ein Löser zurückgibt, kann sich mit Version und Einstellung ändern."
)
with st.expander("Wie oft kommt welche Klasse vor? (vorgerechnet)"):
    falle_t = daten["falle"]
    tabelle({"Instanzen": [z["name"] for z in falle_t], "Anzahl": [z["anzahl"] for z in falle_t],
             **{f"{k}: {E.KLASSEN_FALLE[k]}": [z[k] for z in falle_t] for k in "ABCDE"}})
    h = daten["highs"]
    st.markdown("In Klasse C gab HiGHS in dieser Messung (scipy " + h["scipy"] + ", dualer Simplex, Toleranz 1e-6) eine ganzzahlige Ecke "
                "zurück bei: " + "; ".join(f"{z['name']}: {z['ganzzahlig_in_c']} von {z['c']}" for z in h["zeilen"]) +
                ". Diese Zahlen hängen am Löser.")
    st.caption("Zufallsfamilien mit je 2 000 Instanzen, Zufalls-Seeds 21000 bis 22999; die Zeile „Atlas“ zählt je Graph einmal mit Werten 1.")

# --- PDF (oben unter dem Ergebnis, erst auf Klick erzeugt) ---------------------------------------------------------------------------

with pdf_platz:
    verdikte = [v[1] for v in (verdikt1, verdikt2, verdikt3, verdikt4, verdikt5, verdikt6) if v]
    schluessel_pdf = f"{signatur}-{hash(tuple(verdikte))}"
    if st.button("📄 PDF-Zusammenfassung erstellen", key="pdf_erstellen"):
        st.session_state["pdf"] = (schluessel_pdf, PDF.erzeuge_pdf(SC.titel(s), a, s.namen, verdikte))
    if st.session_state.get("pdf", (None,))[0] == schluessel_pdf:
        st.download_button("PDF herunterladen", st.session_state["pdf"][1], file_name="alle-ecken-alle-facetten.pdf",
                           mime="application/pdf", key="pdf_download")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    f"""
| Annahme | Was passiert, wenn sie nicht gilt | Wer setzt an |
|---|---|---|
| **Das Problem sind stabile Mengen.** | Andere Probleme haben andere Facetten. Für Matchings sind es Gradgrenzen und Ungleichungen für ungerade Knotenmengen. | [Matching-Polytop]({REPO}matching-polytop-demo) |
| **Der Graph hat höchstens 12 Knoten.** | Alle Facetten auszuschreiben ist kein Lösungsverfahren. Bei größeren Graphen kann man stattdessen nur verletzte Ungleichungen bekannter Familien suchen und nachladen. | [Stabile Mengen]({REPO}stabile-mengen-polytop-demo) |
| **Man will wissen, wann das LP von selbst ganzzahlig ist.** | Ecken und Facetten zeigen es nur Graph für Graph. Eine Antwort aus der Struktur der Matrix gibt die totale Unimodularität. | [Totale Unimodularität]({REPO}totale-unimodularitaet-demo) |
| **Die fehlenden Ungleichungen kennt man schon.** | Hier werden sie berechnet. Ob man sie auch aus den vorhandenen ableiten kann (Abrunden), ist eine eigene Frage. | [Chvátal-Gomory]({REPO}chvatal-gomory-demo) |
| **Viele Facetten bedeuten eine schwere Aufgabe.** | Das folgt nicht: Das Matching-Polytop kann exponentiell viele Facetten haben und lässt sich trotzdem in Polynomialzeit optimieren. Die Schwierigkeit misst die App nicht. | – |
| **Die Beispielgraphen sind echte Konfliktdaten.** | Handgraphen, Konfliktgraph und Zufallsgraph sind ausgedacht; die Häufigkeiten gelten nur für diese Familien. | – |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/halbe-auftraege-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Graph $G = (V, E)$ mit einem Wert $w_v \ge 0$ je Knoten. Gesucht ist eine stabile Menge (Knoten, zwischen denen keine Kante liegt) mit größtem Gesamtwert. Die Frage ist, welche Ungleichungen dem Kanten-LP dafür fehlen.

| Symbol | Bedeutung |
|---|---|
| $G = (V, E)$ | Graph mit Knotenmenge $V$ (Aufträge) und Kantenmenge $E$ (Ausschlüsse); $uv \in E$ ist eine Kante |
| $w_v$ | Wert des Knotens $v$ |
| $x_v$ | Anteil des Knotens $v$ (ganzzahlig: 1 gewählt, 0 nicht gewählt) |
| $x(S)$ | Summe der $x_v$ über alle Knoten $v$ in $S$ |
| $K$ | Clique: Knoten, die paarweise verbunden sind |
| $C$, $\lvert C \rvert$ | ungerader Kreis ohne Sehne und die Zahl seiner Knoten |
| $\chi^S$ | 0/1-Vektor der Knotenmenge $S$ (1 bei den Knoten in $S$) |
| $A$ | ungerades Antiloch (Komplement eines ungeraden Kreises) |
| $\alpha(S)$ | Größe einer größten stabilen Menge innerhalb von $S$ |
| $n$ | Zahl der Knoten |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/halbe-auftraege-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Das Polytop der stabilen Mengen** ist die konvexe Hülle aller stabilen Mengen:

$$
\mathrm{STAB}(G) = \mathrm{conv}\{\chi^S : S \subseteq V \text{ stabil}\}
$$

**Das Kanten-LP** (Relaxierung):

$$
\max \sum_{v \in V} w_v x_v \quad \text{mit } x \ge 0,\; x_u + x_v \le 1 \; (uv \in E),\; x_v \le 1 \text{ (} v \text{ isoliert)}
$$

**Weitere gültige Ungleichungen:**

$$
x(K) \le 1
$$

$$
x(C) \le \frac{|C| - 1}{2}
$$

$$
x(A) \le 2
$$

$$
x(S) \le \alpha(S)
$$

**Facette.** Eine gültige Ungleichung $a^\top x \le \beta$ ist eine Facette, wenn die stabilen Mengen mit $a^\top \chi^S = \beta$ einen
affinen Raum der Dimension $n - 1$ aufspannen. Da $\mathrm{STAB}(G)$ volldimensional ist, ist die Facettenbeschreibung bis auf positive
Faktoren eindeutig.

**Ecken des Kanten-LP.** Jede Ecke hat nur Einträge 0, ½ und 1 (Balinski zugeschrieben). Ein solcher zulässiger Punkt ist genau dann eine
Ecke, wenn jede Zusammenhangskomponente der Knoten mit Wert ½ einen ungeraden Kreis enthält. Die App zählt die Ecken mit dieser Regel;
die Tests prüfen sie gegen die doppelte Beschreibung.

**Jede gebrochene Ecke verletzt eine ungerade Kreisungleichung** (eigene Herleitung aus der Ecken-Regel): Eine Komponente der ½-Knoten
enthält einen ungeraden Kreis, und ein kürzester solcher Kreis $C$ hat keine Sehne. Auf ihm gilt

$$
x(C) = \frac{|C|}{2} > \frac{|C| - 1}{2}
$$

Die gebrochenen Ecken **nach** den Cliquen und Kreisen sind dagegen neu: Sie sind keine Ecken des Kanten-LP.

**Matroid.** Die stabilen Mengen bilden genau dann ein Matroid, wenn $G$ eine disjunkte Vereinigung von Cliquen ist: Ein Pfad $a - b - c$ ohne
Kante $ac$ verletzt das Austauschaxiom mit $\{b\}$ und $\{a, c\}$; umgekehrt ist es ein Partitionsmatroid.

**Perfekte Graphen.** $x \ge 0$ und die Cliquenungleichungen beschreiben $\mathrm{STAB}(G)$ genau dann, wenn $G$ perfekt ist
(Chvátal 1975, hier nach einer Zweitquelle: arXiv:1509.05586, Satz 1.1). Das Kanten-LP allein ist genau für bipartite Graphen ganzzahlig.

**Rechenweg.** Facetten und die Ecken der Zwischenstufen berechnet die App mit der doppelten Beschreibung in ganzen Zahlen und Brüchen. Jede
Facette wird einzeln nachgeprüft, die Vollständigkeit durch die Gegenrichtung (aus den Facetten zurück zu den Ecken).

**Literatur.** A. Schrijver, [*A Course in Combinatorial Optimization*](https://homepages.cwi.nl/~lex/files/dict.pdf) (Skript, CWI Amsterdam),
Abschnitt 7.4 zu perfekten Graphen (ohne den Polytopsatz).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Fehlende Ungleichungen: von Ecken bis Runden](https://sebastianhanisch.net/konzepte-polyeder.html)."
)
