# Alle Ecken, alle Facetten – Streamlit-Demo

<!-- TODO nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-ganzzahlige-ecken-demo.streamlit.app/)** -->

Konzept-Demo zur polyedrischen Kombinatorik in der „Konzepte“-Reihe der Website „Sebastian Hanisch – Operations Research und Machine Learning“. Gesucht sind **stabile Mengen** in kleinen Graphen, also Knotenmengen ohne Kante (Aufträge, die sich nicht ausschließen). Die App zeigt **alle Ecken** des Kanten-LP neben **allen Facetten** der ganzzahligen Hülle.

Vorher steht [matroid-polytop-demo](https://github.com/sebastian-hanisch/matroid-polytop-demo): Dort war die Beschreibung vollständig bekannt, und Greedy genügte. Hier gilt das Austauschaxiom im Allgemeinen nicht mehr. Darauf bauen [totale-unimodularitaet-demo](https://github.com/sebastian-hanisch/totale-unimodularitaet-demo) (wann ist das LP von selbst ganzzahlig?) und [stabile-mengen-polytop-demo](https://github.com/sebastian-hanisch/stabile-mengen-polytop-demo) (größere Graphen, Ungleichungen nachladen) auf.

## Warum dieses Problem

Eine ganzzahlige Optimierungsaufgabe lässt sich als LP schreiben, sobald man alle Ungleichungen ihrer ganzzahligen Hülle kennt. Für stabile Mengen ist das Kanten-LP (x ≥ 0, x_u + x_v ≤ 1 je Kante, x_v ≤ 1 je isoliertem Knoten) die naheliegende Beschreibung, und sie ist oft zu groß: Bei 1 103 der 1 251 Graphen mit 2 bis 7 Knoten hat sie gebrochene Ecken. Die Kernfrage: **Welche Ungleichungen fehlen, und welche schneidet welche gebrochene Ecke ab?** Bei kleinen Graphen lässt sich das vollständig ausrechnen, statt es nur zu behaupten.

## Modell

- Graph G = (V, E), Werte w_v ≥ 0 je Knoten; gesucht eine stabile Menge mit größtem Gesamtwert.
- **STAB(G)** ist die konvexe Hülle der 0/1-Vektoren aller stabilen Mengen. Sie ist volldimensional, ihre Facetten sind eindeutig bis auf positive Faktoren.
- **Kanten-LP:** x ≥ 0, x_u + x_v ≤ 1 je Kante, x_v ≤ 1 je isoliertem Knoten. Jede Ecke hat nur Einträge 0, ½ und 1 (Balinski zugeschrieben, nicht im Original gelesen).
- **Familien**, jede für jede stabile Menge gültig: Cliquen x(K) ≤ 1; ungerade Kreise ohne Sehne x(C) ≤ (|C| − 1)/2; ungerade Antilöcher x(A) ≤ 2; Rangungleichungen x(S) ≤ α(S); darüber Facetten mit einem Koeffizienten über 1.
- **Ecken-Regel:** Ein zulässiger Punkt mit Einträgen 0, ½, 1 ist genau dann eine Ecke, wenn jede Zusammenhangskomponente der ½-Knoten einen ungeraden Kreis enthält.
- **Jede gebrochene Ecke des Kanten-LP verletzt eine ungerade Kreisungleichung** (Dreieck eingeschlossen; eigene Herleitung aus der Ecken-Regel): Eine Komponente der ½-Knoten enthält einen ungeraden Kreis, ein kürzester solcher Kreis C hat keine Sehne, und auf ihm ist x(C) = |C|/2 > (|C| − 1)/2.
- **Matroid:** Die stabilen Mengen bilden genau dann ein Matroid, wenn G eine disjunkte Vereinigung von Cliquen ist (ein Pfad a–b–c ohne Kante a–c verletzt den Austausch zwischen {b} und {a, c}; umgekehrt ist es ein Partitionsmatroid).
- **Perfekte Graphen:** x ≥ 0 und die Cliquenungleichungen beschreiben STAB(G) genau für perfekte Graphen (Chvátal 1975, hier nach einer Zweitquelle: arXiv:1509.05586, Satz 1.1).

Die Formeln stehen auch im Expander „📐 Mathematische Formulierung“ der App.

**Konfliktgraph** (ausgedachtes Modell, Zufall nur über SplitMix64, `gze_konflikt.py`): K(n; L; q). Je Auftrag i werden in fester Reihenfolge gezogen: Start `below(100)`, Dauer 1 + `below(2L − 1)`, Wert 1 + `below(100)`, dann je früherem Auftrag j ein Zug `below(1000)`. Zwei Aufträge schließen sich aus, wenn sie sich zeitlich überschneiden oder dieser Zug unter q (Promille) liegt. Die Instanz mit n Aufträgen ist Teilgraph der mit n + 1; mehr q fügt nur Kanten hinzu; q = 0 ergibt einen Intervallgraphen. **G(n, p):** je Knoten erst der Wert, dann je früherem Knoten eine Kante bei `below(1000)` < p.

## Methodik

- **Facetten:** doppelte Beschreibung in ganzen Zahlen (`gze_dd.py`): aus allen stabilen Mengen die Extremstrahlen des Kegels der gültigen Ungleichungen. Jede Facette wird exakt nachgeprüft (gültig, straffe Punkte vom affinen Rang n − 1), die Vollständigkeit durch die Gegenrichtung (jede Ecke des beschriebenen Polytops ist eine stabile Menge). Punktreihenfolge und Obergrenzen (Strahlen, Strahlenpaare) sind fest; wird eine Grenze überschritten, meldet die App „nicht bestimmt“.
- **Ecken des Kanten-LP:** Ecken-Regel; die Tests prüfen sie gegen die doppelte Beschreibung und gegen die Basisaufzählung mit Brüchen.
- **Leiter:** Kanten-LP, dazu Dreiecke (Seitenzweig), maximale Cliquen, ungerade Kreise ab 5, ungerade Antilöcher ab 7, ganze Hülle. Je gebrochener Ecke nennt die App die erste Familie darüber, die sie abschneidet, und ob die Ecke auf dieser Stufe neu ist. Dreiecke und Cliquen werden mit dem Kanten-LP verglichen, die weiteren Stufen mit der jeweils vorigen.
- **Streichen:** Ausgangspunkt sind alle Facetten (bei einer Nicht-Facette zusätzlich diese). Alle Koeffizienten sind ≥ 0; kommt ein Knoten in keiner Zeile mehr vor, ist das System unbeschränkt, sonst rechnet die doppelte Beschreibung die Ecken neu.
- **Falle:** LP-Wert als Maximum über alle Ecken (exakt), Optimum durch Vergleich aller stabilen Mengen, Klassen A bis E; daneben die Ecke, die HiGHS (dualer Simplex, `scipy.optimize.linprog`) zurückgibt.

## Befunde (gemessen, keine Behauptungen)

Die Zahlen dieses Abschnitts außer der Rechenzeit werden in `tests/test_claims.py` neu gerechnet (die HiGHS-Zahl nur als Band); die Tabellen liegen eingefroren in `gze_tabellen.json` (`python tools/gze_make_tables.py --check`). „Zähleinheit“ ist je Zeile angegeben.

### Alle kleinen Graphen

1 251 Graphen mit 2 bis 7 Knoten (bis auf Isomorphie; Graphenliste aus dem Atlas von networkx, als Daten in `tools/gze_atlas.json`). Gebrochene Ecken je Stufe, summiert über die Graphen:

| Stufe | gebrochene Ecken | davon keine Ecke des Kanten-LP | Graphen ohne gebrochene Ecke | größter Nenner |
|---|---|---|---|---|
| Kanten-LP | 41 046 | – | 148 | 2 |
| + Dreiecke | 5 654 | 5 282 | 724 | 4 |
| + maximale Cliquen | 375 | 3 | 1 104 | 3 |
| + ungerade Kreise ab 5 | 238 | 238 | 1 172 | 9 |
| + ungerade Antilöcher ab 7 | 237 | 237 | 1 173 | 9 |

- 40 674 der 41 046 gebrochenen Ecken verletzen eine Dreiecksungleichung, 372 nur die eines ungeraden Kreises ab 5 Knoten; jede verletzt also eine der beiden Arten (das folgt auch aus der Herleitung oben).
- **Neue** Ecken gibt es nach den Cliquen nur wenige, nach den Kreisen ist dagegen keine mehr eine Ecke des Kanten-LP: 372 der 375 gebrochenen Ecken nach den Cliquen sind alte Ecken des Kanten-LP, 3 sind neu (Nenner 3). Keine der 238 gebrochenen Ecken nach Cliquen und Kreisen ist eine Ecke des Kanten-LP (2 davon gab es schon auf der Cliquenstufe). 79 Graphen haben danach noch gebrochene Ecken. Bei 32 Graphen steigt die Zahl der gebrochenen Ecken durch die Kreisungleichungen.
- Ohne die größeren Cliquen erzeugen die Dreiecke allein 5 282 neue Ecken.
- Mit Kanten und allen ungeraden Kreisen ohne Sehne (Dreiecke eingeschlossen), ohne größere Cliquen, sind 789 Graphen ganzzahlig (solche Graphen heißen t-perfekt).
- **Jenseits der Matroide:** Die Rangungleichungen x(S) ≤ α(S) (mit x ≥ 0) beschreiben die Hülle bei **1 232** der 1 251 Graphen; bei **19** Graphen (einer mit 6, 18 mit 7 Knoten) braucht die Hülle eine Facette mit einem Koeffizienten über 1. Die stabilen Mengen bilden nur bei **43** Graphen ein Matroid; die Rangungleichungen genügen also bei 1 189 Graphen ohne Matroid.

Facetten außer x ≥ 0, Kanten und x_v ≤ 1, summiert über alle Graphen (jede schneidet mindestens eine Ecke des Kanten-LP ab):

| Familie | Facetten |
|---|---|
| Clique ab 3 Knoten | 3 314 |
| ungerader Kreis ohne Sehne ab 5 | 103 |
| ungerades Antiloch ab 7 | 1 |
| andere Rangungleichung | 75 |
| Koeffizient über 1 | 21 |

### Wie oft braucht man was? (Familien)

Je Instanz die höchste Familie, die eine Facette braucht (jede Stufe schließt die vorigen ein). Zufallsfamilien, Zufalls-Seeds 21000 aufwärts, je Zeile die genannte Zahl von Instanzen; letzte zwei Spalten: Facetten bzw. gebrochene Ecken des Kanten-LP als Median / größte Zahl.

| Instanzen | Anzahl | nur Kanten | bis Cliquen | bis Kreise und Antilöcher | andere Rangungleichungen | Koeffizient über 1 | Facetten | gebrochene Ecken |
|---|---|---|---|---|---|---|---|---|
| alle Graphen 2 bis 7 Knoten | 1251 | 148 | 956 | 69 | 59 | 19 | – | – |
| K(8; 15; 100) | 500 | 45 | 416 | 20 | 19 | 0 | 13 / 21 | 55 / 198 |
| K(10; 15; 100) | 500 | 5 | 353 | 56 | 81 | 5 | 17 / 26 | 376 / 866 |
| K(12; 15; 100) | 200 | 0 | 101 | 24 | 61 | 14 | 22 / 37 | 2 014,5 / 3 658 |
| G(8; 0,4) | 500 | 36 | 302 | 86 | 69 | 7 | 15 / 22 | 68 / 150 |
| G(10; 0,4) | 500 | 3 | 133 | 82 | 195 | 87 | 22 / 44 | 444 / 768 |
| G(12; 0,4) | 200 | 0 | 11 | 5 | 66 | 118 | 33 / 77 | 2 393,5 / 3 373 |

Dass eine Hülle einen Koeffizienten über 1 braucht, heißt nicht, dass jedes Ziel (etwa die Werte einer Instanz) ihn braucht.

### Die Falle: ganzzahliger LP-Wert

Klassen je Instanz (Graph und Werte), exakt über alle Ecken des Kanten-LP, also ohne Löser: **A** Polytop ganzzahlig; **B** LP-Wert = Optimum und jede optimale Ecke ganzzahlig; **C** LP-Wert = Optimum, aber auch eine gebrochene Ecke optimal; **D** LP-Wert über dem Optimum und ganzzahlig; **E** LP-Wert über dem Optimum und gebrochen. Zufallsfamilien: je 2 000 Instanzen, Zufalls-Seeds 21000 bis 22999.

| Instanzen | Anzahl | A | B | C | D | E |
|---|---|---|---|---|---|---|
| Atlas 2 bis 7 Knoten, Werte 1 | 1 251 | 148 | 187 | 135 | 83 | 698 |
| G(8; 0,4), Werte 1 | 2 000 | 137 | 182 | 956 | 497 | 228 |
| G(8; 0,4), Werte 1 bis 100 | 2 000 | 137 | 1 119 | 15 | 348 | 381 |
| K(8; 15; 100), Werte 1 | 2 000 | 188 | 149 | 605 | 510 | 548 |
| K(8; 15; 100), Werte 1 bis 100 | 2 000 | 188 | 913 | 17 | 398 | 484 |

- Bei G(8; 0,4) mit Werten 1 haben 497 der 725 Instanzen mit Lücke einen ganzzahligen LP-Wert (Klasse D); über alle Graphen bis 7 Knoten sind es 83 der 781 Graphen mit Lücke.
- In Klasse C gab HiGHS in dieser Messung (scipy 1.18.1, dualer Simplex, Toleranz 1e-6) bei G(8; 0,4) mit Werten 1 eine ganzzahlige Ecke zurück bei 558 von 956 Instanzen, obwohl das Polytop dort auch gebrochene optimale Ecken hat. Diese Zahl hängt am Löser (im Test nur als Band).
- **Negativbefund:** Weder ein ganzzahliger LP-Wert noch eine ganzzahlige Antwort des Lösers beweist, dass das Polytop ganzzahlig ist.

### Die Handgraphen

| Graph | stabile Mengen | Ecken des Kanten-LP | davon gebrochen | Facetten |
|---|---|---|---|---|
| Pfad a–b–c | 5 | 5 | 0 | 5 |
| Fünferkreis | 11 | 12 | 1 | 11 |
| K4 | 5 | 10 | 5 | 5 |
| Rad mit fünf Speichen | 12 | 34 | 22 | 12 |
| Zwei Dreiecke mit Brücke | 15 | 28 | 13 | 9 |

- **Pfad:** ganzzahlig, aber kein Matroid. Mit den Werten (2, 3, 2) gilt: Greedy nimmt nur b (Wert 3), das Optimum ist a und c (Wert 4). Als einziger Graph hat er ein Bild im Raum.
- **Fünferkreis:** genau eine gebrochene Ecke, ½ überall, eine fehlende Facette (LP-Wert 5/2, Optimum 2 bei Werten 1).
- **K4:** Die vier Dreiecksungleichungen schneiden alle 5 gebrochenen Ecken ab und erzeugen eine neue: überall ⅓ (Summe 4/3). Die Hülle ist x(K4) ≤ 1 mit x ≥ 0.
- **Rad:** Von den 22 gebrochenen Ecken: 21 verletzen ein Dreieck, eine nur die Ungleichung des Kranzes (Kranz ½, Nabe 0). Nach der Kreisungleichung entsteht die neue Ecke Kranz ⅖, Nabe ⅕; erst x(Kranz) + 2·x_Nabe ≤ 2 schließt. Der Kranz allein ist keine Facette; 12 Facetten. Streicht man eine Dreiecksfacette, entsteht eine 0/1-Ecke, die keine stabile Menge ist.
- **Zwei Dreiecke:** LP-Wert 3, Optimum 2 bei Werten 1 (Klasse D).
- **Beispiel-Konfliktgraph K(8; 15; 100), Zufalls-Seed 78:** 48 stabile Mengen, 84 Ecken des Kanten-LP, davon 36 gebrochen; 32 verletzen das Dreieck, 4 nur die Fünferkreis-Ungleichung; 16 Facetten; ohne die Kreisfacette entstehen 4 gebrochene Ecken. Mit den Werten der Instanz: Greedy 172, Optimum 221.

### Rechenzeit (Messung dieser README, nicht im Test)

Laufzeit-venv mit Python 3.14 unter Windows, alles, was ein Lauf rechnet, ohne Zwischenspeicher, 42 Reglerstellungen bei 12 Knoten (Konfliktgraph mit L von 1 bis 40 und q von 0 bis 500; G(12, p) mit p von 0 bis 1): in der Standardstufe längster Lauf rund 1,5 s, Median rund 0,5 s. Die Dreiecksstufe braucht bis rund 2 s und ist bei 10 der 42 Stellungen dieser Auswahl (dichte Graphen) „nicht bestimmt“; die anderen Stufen blieben unter 1 s. Die Zeiten gelten für diesen Rechner.

## Befunde und Korrekturen gegenüber früheren Rechnungen

- **Eigene Stufe für die Dreiecke.** Mit maximalen Cliquen ist der K4 in einem Schritt erledigt (x(K4) ≤ 1 ist selbst die Clique). Die neue Ecke ⅓ zeigt sich erst, wenn man zuerst nur die Dreiecke hinzunimmt; deshalb ist die Dreiecksstufe als Seitenzweig ergänzt.
- **„Neu“ braucht eine Bezugsstufe.** Alle 238 gebrochenen Ecken nach Cliquen und Kreisen sind neu gegenüber dem Kanten-LP; gegenüber der Cliquenstufe sind es 236.
- **Streichen einer Facette** bringt nicht immer eine gebrochene Ecke: Es können auch 0/1-Vektoren entstehen, die keine stabile Menge sind, oder die Beschreibung wird unbeschränkt. Das Verdikt nennt, was wirklich entsteht.
- **Vollständigkeit** wird exakt über die Gegenrichtung der doppelten Beschreibung geprüft, nicht über zufällige Ziele in Gleitkomma.
- **Obergrenzen** sind gezählt (Strahlen und Strahlenpaare), nicht in Sekunden gemessen; sie greifen auf jedem Rechner an derselben Stelle.

## Ehrliche Grenzen

- Nur stabile Mengen, nur Graphen bis 12 Knoten. Alle Ecken und Facetten auszuschreiben ist kein Lösungsverfahren.
- Die Zählung über alle Graphen endet bei 7 Knoten; 8 Knoten sind nicht gerechnet.
- Die Familien sind je eine Reihe von Zufalls-Seeds; eine zweite Reihe zur Streuung gibt es nicht.
- Die Facettenzahl ist keine Aussage darüber, wie schwer eine Instanz ist.
- Konfliktgraph, Zufallsgraph und Handgraphen sind ausgedacht; die Häufigkeiten gelten nur für diese Familien.
- Welche optimale Ecke HiGHS zurückgibt, ist nicht festgelegt.
- Die Stufe mit den Dreiecken ist bei dichten Graphen mit 12 Knoten teils „nicht bestimmt“.
- Die verwendeten Sätze sind Lehrbuchstoff. Die Herleitung zur Kreisungleichung ist eine eigene Herleitung und nicht extern geprüft; die Tests prüfen sie auf Instanzen.

## Verifikation

- **Orakel** (`tests/test_oracle_ganzzahlige_ecken.py`): Facetten gegen Qhull (n ≤ 7) und gegen die Definition (gültig, affiner Rang n − 1 mit eigener Bruchrechnung, LP über die Facetten = bestes ganzzahliges Ziel); Ecken aller Stufen gegen eine Basisaufzählung mit Brüchen (n ≤ 5), die Ecken-Regel gegen die doppelte Beschreibung (6 bis 9 Knoten); Cliquen, Kreise, Antilöcher und α gegen networkx; Sätze als Gegenprobe (Kanten-LP ganzzahlig genau bei bipartit, Cliquen genügen genau bei perfekt, Intervallgraphen sind perfekt, Matroid genau bei Cliquenvereinigung mit Austauschprüfung über alle Paare); Hülle auf Zufallspunkten gegen Qhull.
- **Einheiten** (`tests/test_dd.py`, `tests/test_kern.py`, `tests/test_rng_und_konflikt.py`): jede Einheit an Mini-Instanzen, Zugregel des Konfliktgraphen gegen eine zweite SplitMix64-Fassung, beide Nachbarschaftstests der doppelten Beschreibung auf Zufallsmasken gleich, Nachprüfung findet fehlende, ungültige und überflüssige Ungleichungen.
- **Eigenschaften** (`tests/test_eigenschaften_ganzzahlige_ecken.py`): Umnummerieren ändert keine Anzahl; stabile Mengen sind auf jeder Stufe Ecken; jede gebrochene Ecke verletzt eine Facette, deren Koeffizienten als Werte das LP über das Optimum heben.
- **Randfälle, Verdikte, Presets, Layout, App, PDF, Bilder, Claims** und der Kopier-Test des Zufallsgenerators (übersprungen, wenn die Vorlage nicht neben dem Repo liegt).

Zusammen 779 Tests.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Lauf |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App mit sechs Experimenten |
| `gze_constants.py` | Regler-Grenzen, Obergrenzen, Texte der Auswahlen, Farben, Presets |
| `gze_dd.py` | Doppelte Beschreibung in ganzen Zahlen: Hülle, Ecken, Nachprüfung, Obergrenzen |
| `gze_evaluation.py` | Analyse, Falle, Verdikte (reine Funktionen) |
| `gze_familien.py` | Cliquen, Kreise, Antilöcher, Stufen, Einordnung der Facetten |
| `gze_konflikt.py` | Konfliktgraph K(n; L; q) und G(n, p) |
| `gze_layout.py` | Fester Kopf (Stylesheet) |
| `gze_matroid.py` | Austauschaxiom mit Zeuge, Greedy, beste stabile Menge |
| `gze_pdf_export.py` | PDF-Zusammenfassung (fpdf2) |
| `gze_polytop.py` | Stabile Mengen, Ecken-Regel, Facetten mit Nachprüfung |
| `gze_presets.py` | Permalink, Presets, ausblendbare Regler |
| `gze_rng.py` | SplitMix64 (unveränderte Kopie der Vorlage aus dem Website-Repo) |
| `gze_scenario.py` | Handgraphen mit festen Lagen, erzeugte Graphen auf einem Kreis |
| `gze_stufen.py` | Ecken je Stufe, abschneidende Familien, Streichen |
| `gze_tabellen.json` | Eingefrorene Tabellen (alle Graphen bis 7 Knoten, Familien, Falle) |
| `gze_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `modul_frisch.py` | Hilfsmodule nach einem Update neu laden |
| `requirements-dev.txt` | Laufzeit plus pytest und networkx (nur für die Gegenproben) |
| `requirements.txt` | Laufzeit-Bibliotheken |
| `tests/` | siehe Verifikation |
| `tools/gze_atlas.json` | Graphenliste: alle Graphen mit 2 bis 7 Knoten (aus networkx) |
| `tools/gze_make_tables.py` | Erzeugt `gze_tabellen.json`, mit `--check` |

## Bewusst nicht umgesetzt

- Kein Trennverfahren und kein Nachladen von Ungleichungen für große Graphen (das ist Gegenstand der [stabile-mengen-polytop-demo](https://github.com/sebastian-hanisch/stabile-mengen-polytop-demo)).
- Kein Chvátal-Gomory-Rang ([chvatal-gomory-demo](https://github.com/sebastian-hanisch/chvatal-gomory-demo)) und keine totale Unimodularität.
- Keine anderen Polytope (Matching, Rundreise).
- Kein Greedy-Dual, keine Facettenregel für Matroide (siehe matroid-polytop-demo).
- Halbganzzahligkeit wird nicht neu gemessen; den Kern der Knotenüberdeckung zeigt [vertex-cover-demo](https://github.com/sebastian-hanisch/vertex-cover-demo).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Für die Streamlit Community Cloud ist Python 3.14 vorgesehen; die CI testet mit Python 3.12.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
python tools/gze_make_tables.py --check
```

Gebaut mit Streamlit, Plotly, NumPy, SciPy, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Fehlende Ungleichungen: von Ecken bis Runden](https://sebastianhanisch.net/konzepte-polyeder.html).
