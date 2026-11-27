"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import math

import plotly.graph_objects as go

import gze_constants as C
import gze_evaluation as E
import gze_familien as FA

KNOTEN_GROESSE = 34


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _basis(fig, hoehe):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.15))
    return lock_axes(fig)


def _knotenfarbe(wert):
    if wert is None:
        return C.COLOR_NODE
    if wert == 0:
        return C.COLOR_ZERO
    if wert == 1:
        return C.COLOR_ONE
    return C.COLOR_HALF


def _beschriftung(name, wert):
    return name if wert is None else f"{name}: {E.bruch(wert)}"


def build_graph(s, x=None, markiert: int = 0, hoehe: int = 380, unterschrift=None):
    """Der Graph mit festen Lagen. x: Werte je Knoten (Ecke oder stabile Menge); markiert: Knoten einer verletzten Ungleichung.
    unterschrift: optionaler Text je Knoten (ersetzt die Wertanzeige, z. B. Gewichte)."""
    fig = go.Figure()
    extra = set(s.zusatz)
    gruppen = {"Konflikt": ([], [], C.COLOR_EDGE, "solid", 2), "nur Zusatzregel": ([], [], C.COLOR_EXTRA_EDGE, "dash", 2),
               "in der markierten Menge": ([], [], C.COLOR_MARK, "solid", 4)}
    for i in range(s.n):
        for j in range(i + 1, s.n):
            if not s.adj[i] >> j & 1:
                continue
            if markiert >> i & 1 and markiert >> j & 1:
                art = "in der markierten Menge"
            elif (i, j) in extra:
                art = "nur Zusatzregel"
            else:
                art = "Konflikt"
            xs, ys = gruppen[art][0], gruppen[art][1]
            xs += [s.pos[i][0], s.pos[j][0], None]
            ys += [s.pos[i][1], s.pos[j][1], None]
    zeige_legende = bool(gruppen["nur Zusatzregel"][0])
    for name, (xs, ys, farbe, strich, breite) in gruppen.items():
        if xs:
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name=name, line=dict(color=farbe, width=breite, dash=strich),
                                     hoverinfo="skip", showlegend=zeige_legende and name != "Konflikt"))
    farben = [_knotenfarbe(None if x is None else x[i]) for i in range(s.n)]
    rand = [C.COLOR_MARK if markiert >> i & 1 else "#44525c" for i in range(s.n)]
    breiten = [4 if markiert >> i & 1 else 1.5 for i in range(s.n)]
    hover = [_beschriftung(s.namen[i], None if x is None else x[i]) + f" (Wert der Instanz {s.werte[i]})" for i in range(s.n)]
    fig.add_trace(go.Scatter(x=[p[0] for p in s.pos], y=[p[1] for p in s.pos], mode="markers", showlegend=False,
                             marker=dict(size=KNOTEN_GROESSE, color=farben, line=dict(color=rand, width=breiten), opacity=1),
                             hovertext=hover, hoverinfo="text"))
    texte = unterschrift or [_beschriftung(s.namen[i], None if x is None else x[i]) for i in range(s.n)]
    for i, (px, py) in enumerate(s.pos):
        fig.add_annotation(x=px, y=py, text=texte[i], showarrow=False, font=dict(size=13, color="#101418"),
                           bgcolor="rgba(255,255,255,0.88)", borderpad=1)
    xs = [p[0] for p in s.pos]
    ys = [p[1] for p in s.pos]
    fig.add_trace(go.Scatter(x=[min(xs) - 0.35, max(xs) + 0.35], y=[min(ys) - 0.3, max(ys) + 0.3], mode="markers",
                             marker=dict(opacity=0, size=1), showlegend=False, hoverinfo="skip"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
    return _basis(fig, hoehe)


def build_zeitplan(s):
    """Die Aufträge des Konfliktgraphen als Balken auf dem Zeitraster."""
    namen = [f"Auftrag {n}" for n in s.namen]
    starts = [a for a, _ in s.intervalle]
    dauern = [b - a for a, b in s.intervalle]
    fig = go.Figure(go.Bar(y=namen, x=dauern, base=starts, orientation="h", marker_color=C.COLOR_BAR,
                           hovertemplate="%{y}: Beginn %{base}, Dauer %{x}<extra></extra>"))
    fig.update_xaxes(title_text="Zeit", range=[0, max([100] + [b for _, b in s.intervalle]) + 2])
    fig.update_yaxes(autorange="reversed")
    return _basis(fig, 60 + 26 * s.n)


# ---------------------------------------------------------------- 3D-Bild (nur beim Pfad)

def _ordne_flaeche(punkte, normale):
    """Die Ecken einer Seitenfläche im Umlaufsinn um ihren Schwerpunkt."""
    m = [sum(p[k] for p in punkte) / len(punkte) for k in range(3)]
    u = [punkte[0][k] - m[k] for k in range(3)]
    v = [normale[1] * u[2] - normale[2] * u[1], normale[2] * u[0] - normale[0] * u[2], normale[0] * u[1] - normale[1] * u[0]]
    laenge_u = math.sqrt(sum(c * c for c in u))
    laenge_v = math.sqrt(sum(c * c for c in v))

    def winkel(p):
        d = [p[k] - m[k] for k in range(3)]
        return math.atan2(sum(a * b for a, b in zip(d, v)) / laenge_v, sum(a * b for a, b in zip(d, u)) / laenge_u)

    return sorted(punkte, key=winkel)


def flaechen_und_kanten(punkte, facetten):
    """Seitenflächen (je Facette die straffen Punkte, im Umlauf) und Kanten eines 3D-Polytops aus Punkten und Facetten."""
    straff = [[p for p in punkte if sum(a * c for a, c in zip(f[0], p)) == f[1]] for f in facetten]
    flaechen = [_ordne_flaeche(s, f[0]) for s, f in zip(straff, facetten)]
    kanten = set()
    for fl in flaechen:
        for k in range(len(fl)):
            kanten.add(tuple(sorted((tuple(fl[k]), tuple(fl[(k + 1) % len(fl)])))))
    return flaechen, sorted(kanten)


def build_polytop_3d(punkte, facetten, namen, labels):
    """Das 3D-Polytop (Pfad mit drei Knoten): Seitenflächen halbdurchsichtig, Kanten und Ecken beschriftet."""
    flaechen, kanten = flaechen_und_kanten(punkte, facetten)
    fig = go.Figure()
    for fl in flaechen:
        xs, ys, zs = zip(*fl)
        n = len(fl)
        fig.add_trace(go.Mesh3d(x=xs, y=ys, z=zs, i=[0] * (n - 2), j=list(range(1, n - 1)), k=list(range(2, n)),
                                color=C.COLOR_BAR, opacity=0.18, hoverinfo="skip"))
    for a, b in kanten:
        fig.add_trace(go.Scatter3d(x=[a[0], b[0]], y=[a[1], b[1]], z=[a[2], b[2]], mode="lines",
                                   line=dict(color="#2c4a66", width=5), hoverinfo="skip", showlegend=False))
    xs, ys, zs = zip(*punkte)
    fig.add_trace(go.Scatter3d(x=xs, y=ys, z=zs, mode="markers+text", marker=dict(size=6, color=C.COLOR_ONE), text=labels,
                               textposition="top center", hovertext=labels, hoverinfo="text", showlegend=False))
    achse = dict(range=[-0.1, 1.25], tickvals=[0, 1])
    fig.update_layout(height=420, margin=dict(l=0, r=0, t=0, b=0),
                      scene=dict(xaxis=dict(title=f"x({namen[0]})", **achse), yaxis=dict(title=f"x({namen[1]})", **achse),
                                 zaxis=dict(title=f"x({namen[2]})", **achse), aspectmode="cube",
                                 camera=dict(eye=dict(x=1.6, y=1.5, z=0.9))))
    return fig


# ---------------------------------------------------------------- Häufigkeiten

FARBEN_STUFEN = ("#cfd8dc", "#90b7a9", "#4f9487", "#e0a458", "#c0392b")


def build_haeufigkeit(zeilen, hervor: int):
    """Gestapelte Anteile der höchsten nötigen Familie je Instanzfamilie; die Stufe der aktuellen Instanz ist hervorgehoben.
    zeilen: [(Name, [Zahl je Stufe 0 bis 4])]."""
    fig = go.Figure()
    namen = [n for n, _ in zeilen]
    for k, stufe in enumerate(FA.HOECHSTE_NAMEN):
        anteile = [100 * z[k] / sum(z) for _, z in zeilen]
        fig.add_trace(go.Bar(y=namen, x=anteile, name=stufe + (" (diese Instanz)" if k == hervor else ""), orientation="h",
                             marker=dict(color=FARBEN_STUFEN[k], line=dict(color="#101418", width=2 if k == hervor else 0)),
                             customdata=[z[k] for _, z in zeilen],
                             hovertemplate="%{y}: " + stufe + " bei %{customdata} Instanzen (%{x:.1f} %)<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title_text="Anteil der Instanzen (%)", range=[0, 100])
    fig.update_yaxes(autorange="reversed")
    fig = _basis(fig, 120 + 40 * len(zeilen))
    fig.update_layout(legend=dict(orientation="h", y=-0.3, traceorder="normal"))
    return fig
