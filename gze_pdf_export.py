"""PDF-Zusammenfassung der aktuellen Instanz (fpdf2, Kernschrift Helvetica: nur Zeichen aus Latin-1)."""

from fpdf import FPDF

import gze_evaluation as E
import gze_familien as FA

ERSATZ = {"½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4", "⅕": "1/5", "⅖": "2/5", "⅗": "3/5", "⅘": "4/5",
          "≤": "<=", "≥": ">=", "α": "alpha", "–": "-", "—": "-", "„": '"', "“": '"', "”": '"', "’": "'", "×": "x", "−": "-",
          "→": "->", "…": "...", "**": ""}


def latin1(text: str) -> str:
    """Zeichen ersetzen, die Helvetica nicht darstellen kann; was dann noch fehlt, meldet die Funktion als Fehler."""
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    text.encode("latin-1")
    return text


def ungleichung(a, b, namen) -> str:
    """Eine Ungleichung in Worten, z. B. 'x(1) + x(2) + 2 x(N) <= 2'; Nichtnegativität als 'x(1) >= 0'."""
    traeger = [(namen[i], c) for i, c in enumerate(a) if c]
    if b == 0 and len(traeger) == 1 and traeger[0][1] == -1:
        return f"x({traeger[0][0]}) ≥ 0"
    return " + ".join(("" if c == 1 else f"{c} ") + f"x({n})" for n, c in traeger) + f" ≤ {b}"


def facettenzeilen(adj, facetten, namen) -> list:
    """[(Familienname, Ungleichung)] für alle Facetten außer x >= 0, geordnet nach Familie."""
    reihe = {k: i for i, k in enumerate(FA.KLASSEN)}
    out = [(FA.klasse(adj, a, b), a, b) for a, b in facetten]
    out = sorted((z for z in out if z[0] != "nichtnegativ"), key=lambda z: (reihe[z[0]], z[2], z[1][::-1]))
    return [(FA.KLASSEN_NAMEN[k], ungleichung(a, b, namen)) for k, a, b in out]


def erzeuge_pdf(titel: str, analyse, namen, verdikte) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()

    def zeile(text, groesse=11, stil="", hoehe=6):
        pdf.set_font("Helvetica", stil, groesse)
        pdf.multi_cell(0, hoehe, latin1(text), new_x="LMARGIN", new_y="NEXT")

    zeile("Alle Ecken, alle Facetten", 16, "B", 9)
    zeile(titel, 12)
    pdf.ln(2)
    zeile(f"Knoten: {len(analyse.adj)}; stabile Mengen (mit der leeren): {analyse.stabil}")
    zeile(f"Ecken des Kanten-LP: {len(analyse.kanten_ecken)}, davon gebrochen: {len(analyse.gebrochen)}")
    zeile(f"Facetten der Hülle: {len(analyse.facetten)}, davon x(v) >= 0: {analyse.klassen['nichtnegativ']}")
    if analyse.gebrochen:
        pdf.ln(2)
        zeile("Gebrochene Ecken des Kanten-LP nach Muster", 12, "B")
        for text, ecken in E.gruppiere(analyse.gebrochen):
            zeile(f"{len(ecken)} x : {text}")
    pdf.ln(2)
    zeile("Facetten außer x(v) >= 0", 12, "B")
    for familie, text in facettenzeilen(analyse.adj, analyse.facetten, namen):
        zeile(f"{text}   ({familie})", 10, "", 5)
    pdf.ln(2)
    zeile("Befunde zu dieser Instanz", 12, "B")
    for verdikt in verdikte:
        zeile(verdikt, 10, "", 5)
        pdf.ln(1)
    pdf.ln(2)
    zeile("Rechnung mit ganzen Zahlen und Brüchen; ausgedachte Beispielgraphen, keine echten Daten.", 9, "I", 5)
    return bytes(pdf.output())
