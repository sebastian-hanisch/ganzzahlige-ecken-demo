"""Konstanten: Regler-Grenzen, Obergrenzen der Aufzählungen, Farben und Presets."""

# Regler. n bis 12: Facetten, alle Ecken und alle Stufen werden bei jeder Eingabe neu gerechnet (Rechenzeiten in der README).
N_MIN, N_MAX, DEFAULT_N = 4, 12, 8
L_MIN, L_MAX, DEFAULT_L = 1, 40, 15          # mittlere Auftragsdauer auf dem Zeitraster 0 bis 99
Q_MIN, Q_MAX, DEFAULT_Q = 0, 500, 100        # Zusatzregel ohne Zeitbezug, in Promille
P_MIN, P_MAX, DEFAULT_P = 0, 1000, 400       # Kantenwahrscheinlichkeit von G(n, p), in Promille
Q_SCHRITT, P_SCHRITT = 10, 10
SEED_MAX, DEFAULT_SEED = 999999, 78

QUELLEN = {"hand": "Handgraph", "konflikt": "Konfliktgraph", "gnp": "Zufallsgraph G(n, p)"}
DEFAULT_QUELLE = "konflikt"
HANDGRAPHEN = {"pfad": "Pfad a–b–c", "c5": "Fünferkreis", "k4": "K4", "rad": "Rad mit fünf Speichen", "zwei": "Zwei Dreiecke mit Brücke"}
DEFAULT_HAND = "c5"

# Obergrenzen. Wird eine überschritten, meldet die App "nicht bestimmt" statt weiterzurechnen.
MAX_ECKEN = 20_000              # Ecken des Kanten-LP (Ecken-Regel)
MAX_STRAHLEN_STUFE = 4_500      # doppelte Beschreibung der Zwischenstufen (nur die Dreiecksstufe dichter Graphen stößt daran)
MAX_PAARE_STUFE = 3_000_000
MAX_STRAHLEN_STREICHEN = 5_000  # doppelte Beschreibung beim Streichen einer Ungleichung
MAX_PAARE_STREICHEN = 4_000_000

QUELLEN_TEXTE = {
    "hand": "Fünf kleine Graphen von Hand, jeder zeigt einen anderen Fall.",
    "konflikt": "Aufträge auf einem Zeitraster (ausgedachtes Modell): Zwei Aufträge schließen sich aus, wenn sie sich zeitlich überschneiden "
                "oder eine Zusatzregel ohne Zeitbezug greift.",
    "gnp": "Zufallsgraph ohne Struktur: Jede Kante kommt unabhängig mit derselben Wahrscheinlichkeit.",
}
HAND_TEXTE = {
    "pfad": "Drei Knoten a, b, c in einer Reihe, Kanten a–b und b–c.",
    "c5": "Fünf Knoten im Kreis.",
    "k4": "Vier Knoten, jede Kante vorhanden (vollständiger Graph).",
    "rad": "Ein Kranz aus fünf Knoten und eine Nabe N, die mit allen verbunden ist.",
    "zwei": "Zwei Dreiecke, verbunden durch eine Brücke zwischen Knoten 3 und 4.",
}
STUFEN_TEXTE = {
    "kanten": "Nur das Kanten-LP: x ≥ 0 und je Kante x_u + x_v ≤ 1 (je isoliertem Knoten x_v ≤ 1).",
    "dreiecke": "Kanten-LP plus je Dreieck x(T) ≤ 1. Verglichen wird mit dem Kanten-LP.",
    "cliquen": "Je maximaler Clique x(K) ≤ 1; sie ersetzen die Kanten und Dreiecke darin. Verglichen wird mit dem Kanten-LP.",
    "kreise": "Dazu je ungeradem Kreis ohne Sehne ab 5 Knoten x(C) ≤ (|C| − 1)/2. Verglichen wird mit der Cliquenstufe.",
    "antiloecher": "Dazu je ungeradem Antiloch ab 7 Knoten x(A) ≤ 2. Verglichen wird mit der Kreisstufe.",
    "huelle": "Alle Facetten der Hülle. Verglichen wird mit der Antilochstufe.",
}
# Name, Ungleichung, in Worten, Beispiel
FAMILIEN_TABELLE = (
    ("Kante", "x_u + x_v ≤ 1", "Von zwei verbundenen Knoten höchstens einer.", "im Pfad a–b: x_a + x_b ≤ 1"),
    ("Dreieck", "x(T) ≤ 1", "Von drei paarweise verbundenen Knoten höchstens einer.", "in K4: x₁ + x₂ + x₃ ≤ 1"),
    ("Clique", "x(K) ≤ 1", "Von paarweise verbundenen Knoten höchstens einer.", "in K4: x(alle vier) ≤ 1"),
    ("Ungerader Kreis ohne Sehne", "x(C) ≤ (|C| − 1)/2",
     "Im Kreis mit 5, 7, … Knoten höchstens jeder zweite, abgerundet. Ohne Sehne: keine Kante quer durch den Kreis.", "Fünferkreis: x(C) ≤ 2"),
    ("Ungerades Antiloch", "x(A) ≤ 2", "Komplement eines ungeraden Kreises ab 7 Knoten.", "Komplement des 7er-Kreises: x(A) ≤ 2"),
    ("Rangungleichung", "x(S) ≤ α(S)",
     "α(S) ist die Größe der größten stabilen Menge in S. Alle Zeilen oben sind Rangungleichungen.", "jede Facette mit Koeffizienten 0 und 1"),
    ("Koeffizient über 1", "z. B. x(Kranz) + 2 x_N ≤ 2", "Facetten, in denen ein Knoten mehrfach zählt.", "Rad mit fünf Speichen"),
)

COLOR_NODE = "#e8eef0"
COLOR_EDGE = "#8a97a0"
COLOR_EXTRA_EDGE = "#c98b2e"    # Kanten nur aus der Zusatzregel
COLOR_MARK = "#c0392b"          # verletzte Ungleichung
COLOR_HALF = "#f4b183"
COLOR_ONE = "#2F6B65"
COLOR_ZERO = "#f2f2f2"
COLOR_BAR = "#4c78a8"

PRESETS = {
    "Pfad": {"quelle": "hand", "hand": "pfad"},
    "Fünferkreis": {"quelle": "hand", "hand": "c5"},
    "K4": {"quelle": "hand", "hand": "k4"},
    "Rad": {"quelle": "hand", "hand": "rad"},
    "Zwei Dreiecke": {"quelle": "hand", "hand": "zwei"},
    "Konfliktgraph 8": {"quelle": "konflikt", "n": 8, "l": 15, "q": 100, "seed": 78},
}
DEFAULT_PRESET = "Konfliktgraph 8"
PRESET_HELP = {
    "Pfad": "Drei Knoten in einer Reihe: Das Kanten-LP ist schon ganzzahlig, aber die stabilen Mengen bilden kein Matroid.",
    "Fünferkreis": "Ein Kreis mit fünf Knoten: genau eine gebrochene Ecke und eine fehlende Ungleichung.",
    "K4": "Vier Knoten, alle verbunden: Die Dreiecksungleichungen schneiden alle gebrochenen Ecken ab und erzeugen eine neue.",
    "Rad": "Fünferkreis mit Nabe: Hier reicht keine Rangungleichung, eine Facette hat den Koeffizienten 2.",
    "Zwei Dreiecke": "Zwei Dreiecke, durch eine Kante verbunden: Der LP-Wert ist eine ganze Zahl und trotzdem nicht erreichbar.",
    "Konfliktgraph 8": "Acht Aufträge auf einem Zeitraster, dazu vier Zusatzkonflikte ohne Zeitbezug (Zufalls-Seed 78).",
}
