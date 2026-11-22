# Neue Aufträge: Neu-Split oder Einfügen – Streamlit-Demo

<!-- TODO nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-neue-auftraege-split-demo.streamlit.app/)** -->

Dreizehntes Stück der **Tourenbildung**-Linie in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (Verfahren: **Riesentour und Split**, ein Verfahren mit wachsendem Beispiel). Die Stücke 1 bis 11 haben statische Pläne gebaut; hier **treffen Aufträge nacheinander ein**, und der Plan wird fortgeschrieben: durch Einfügen in die Routen, durch Einfügen in die Riesentour (englisch Giant Tour; [riesentour-split-demo](https://github.com/sebastian-hanisch/riesentour-split-demo)) mit **Neu-Split**, durch die Lokalsuche oder durch Neuplanung von Grund auf. Gezählt werden die Länge des Endplans und die **Planänderungen**. Die Aufträge treffen **vor der Abfahrt** ein; die Zeitachse kommt in Stück 14.

## Kernfrage

Neu-Split nach jedem Auftrag oder im Sammelfenster? Die Demo zeigt ein Eintreffen von Hand (derselbe alte Plan, einmal in die Routen, einmal in die Riesentour eingefügt, geänderte Stopps hervorgehoben), einen Tag mit Eintreffen (alle Politiken auf derselben Reihenfolge, live bis 25 Kunden), vorberechnete Bänder über feste und frische Instanzen bis 100 Kunden (Endlücke gegen Planänderungen) und das Sammelfenster (Fensterbreite, Änderungen, Wartezeit). Alle Zahlen sind eigene Messungen an eigenen Instanzen.

## Modell

Wie in den Stücken 1 bis 11: ein Depot, n Kunden mit ganzzahliger Nachfrage, gleiche Fahrzeuge der Kapazität Q (ohne Flottengrenze), euklidische Entfernungen, keine Zeitfenster; die Kapazität folgt aus der Auslastung (90 %, drei Zielrouten). **Ein Tag:** die ersten n/2 Kunden einer Zufallsreihenfolge sind bekannt und mit dem besten von 9 λ (Savings, Rundreise je Route) zu einem Plan gebaut, die übrigen treffen nacheinander ein, **vor der Abfahrt**. **Politiken:** *Einfügen* (billigste zulässige Stelle in den Routen, sonst neue Route), *Einfügen + Lokalsuche* (2-opt, Verschieben, Tauschen), *Neu-Split* (der neue Kunde wird in die Riesentour, die aneinandergehängten Routen, an der Stelle mit dem kleinsten Split eingefügt, dann neu zerlegt; Gleichstand: der kleinste Platz), *Neu-Split + Lokalsuche*, *Sammelfenster* (alle k Aufträge, einzeln wie Neu-Split eingefügt) und *Neuplanung von Grund auf* (Savings mit Rundreise über alle Bekannten nach jedem Auftrag). **Planänderung:** Zahl der schon geplanten Stopps, deren Vorgänger sich ändert (das Depot zählt als Vorgänger 0); der neue Kunde und seine Rolle als Vorgänger zählen nicht (wie im Stabilitätsmaß der Messreihe Planstabilität im Nahverkehr). Ergänzend steht in den Bändern die Zahl der Routen, deren Stoppmenge sich ändert.

## Methodik

- **Lücke:** Abstand der Endlänge zur Referenz in Prozent der Referenz, im Mittel über die Instanzen einer Größe. Die Referenz ist bis 12 Kunden das exakte Optimum, darüber PyVRP 0.14.1 (5 Sekunden; bei den frischen Instanzen der kleinere Wert von zwei Seeds) und keine Untergrenze. Der **Offline-Plan** (alle Kunden von Anfang an bekannt, bestes von 9 λ mit Rundreise) steht daneben.
- **Anteil am Gewinn der Neuplanung:** (Lücke des Einfügens − Lücke der Politik) / (Lücke des Einfügens − Lücke der Neuplanung) in Prozent, aus den Mitteln.
- **Daten:** die 60 **festen** Instanzen der Stücke 4 bis 11 (n = 12: 20, 25: 16, 50: 16, 100: 8; Instanzen und Referenzen aus `tourenbildung-verfahrenswahl-demo`), je eine Eintreffensreihenfolge (Seed = Instanzseed), 50 % bekannt; bei 25 und 50 Kunden zusätzlich 25 und 75 % bekannt; dazu **frische** Instanzen (Seeds ab 200000, 8 je Größe 25 und 50) mit je drei Eintreffensreihenfolgen. Zusammen 172 Zeilen mit je sieben Politiken. **Keine Zeiten.**
- **Eine Lokalsuche, ein Lauf je Politik:** die Politiken sind deterministisch; die Streuung kommt aus der Eintreffensreihenfolge und der Instanz.

## Befunde (gemessen, keine Behauptungen)

**1. Neu-Split ist die stabile Neuplanung: er halbiert die Lücke des einfachen Einfügens (bei 12 Kunden mehr als das) und ändert dabei ab 25 Kunden im Mittel 0,5 bis 0,7 Stopps je Eintreffen.** Mittel über die festen Instanzen, 50 % von Anfang an bekannt (Eintreffen je Tag 6 / 13 / 25 / 50 bei n = 12 / 25 / 50 / 100):

| Endlücke zur Referenz in % (Planänderungen je Tag) | n = 12 | 25 | 50 | 100 |
|---|---|---|---|---|
| Einfügen in die Routen | 23,2 (0,0) | 30,6 (0,0) | 37,5 (0,0) | 47,8 (0,0) |
| Einfügen + Lokalsuche | 3,2 (9,2) | 6,9 (29,0) | 10,6 (77,9) | 7,5 (158,8) |
| Neu-Split nach jedem Auftrag | 3,9 (3,8) | 16,0 (6,4) | 18,0 (18,1) | 23,8 (25,1) |
| Neu-Split + Lokalsuche | 1,6 (8,7) | 5,1 (31,2) | 5,4 (98,2) | 7,7 (191,5) |
| Sammelfenster, alle 5 Aufträge | 3,9 (1,4) | 16,0 (2,9) | 18,0 (7,1) | 23,8 (11,4) |
| Sammelfenster, alle 10 Aufträge | 3,9 (0,7) | 16,0 (1,9) | 18,0 (4,1) | 23,8 (6,4) |
| Neuplanung von Grund auf | 2,4 (13,9) | 3,2 (73,7) | 5,1 (204,9) | 6,4 (729,2) |
| Offline-Plan (alle Kunden bekannt) | 1,4 | 1,5 | 2,5 | 4,0 |

Neu-Split gegen Einfügen, Länge gepaart billiger / gleich / teurer: n = 12: 19 / 0 / 1, n = 25: 16 / 0 / 0, n = 50: 16 / 0 / 0, n = 100: 7 / 0 / 1. Je Eintreffen ändert der Neu-Split im Mittel 0,5 / 0,7 / 0,5 Stopps (n = 25 / 50 / 100), die Lokalsuche 2,2 / 3,1 / 3,2, die Neuplanung von Grund auf 5,7 / 8,2 / 14,6. Der Neu-Split fängt **53 / 60 / 58 %** des Gewinns der Neuplanung ein, mit **9 / 9 / 3 %** von deren Änderungen. Der Grund für die geringe Änderungszahl: der Split verschiebt nur Schnittstellen, die Reihenfolge der Folge bleibt.

**2. Die Lokalsuche holt mehr, aber zu einem Vielfachen der Änderungen.** Gewinn gegen das Einfügen je Änderung (Prozentpunkte der Lücke): Einfügen + Lokalsuche 0,82 / 0,35 / 0,25, Neu-Split 2,29 / 1,07 / 0,95, Neuplanung 0,37 / 0,16 / 0,06 (n = 25 / 50 / 100). Neu-Split + Lokalsuche liegt bei n = 100 (8 Instanzen) nicht besser als Einfügen + Lokalsuche (Länge gepaart besser / gleich / schlechter: 3 / 0 / 5); bei 25 und 50 Kunden ist er besser (5,1 gegen 6,9 % und 5,4 gegen 10,6 %), mit mehr Änderungen.

**3. Das Sammelfenster ändert den Endplan nicht, nur den Weg dorthin.** In 172 von 172 Zeilen ist die Endlänge für k = 5 und k = 10 gleich der des Neu-Splits nach jedem Auftrag: dieselben Einfügeschritte, nur später. Das Fenster spart nach der Zählregel dieser Demo Zwischenänderungen (Änderungen je Tag bei k = 1 / 5 / 10: n = 25: 6,4 / 2,9 / 1,9; n = 50: 18,1 / 7,1 / 4,1; Kunden desselben Fensters zählen dabei nicht als geänderte Stopps) und kostet **Antwortzeit** (im Mittel (k − 1) / 2 Eintreffen bis zur Zusage bei vollen Fenstern). Diese Wartezeit ist in diesem Modell **nicht bepreist**: ohne Zeitachse ist „das Sammelfenster fängt den größten Teil der Verbesserung ein“ trivial wahr (100 %) und beantwortet die Frage nicht. Die Messreihe Planstabilität im Nahverkehr (mit Fahrzeugen, die abfahren, und Lokalsuche) fand das Gegenteil: periodische Neuplanung fängt bei einem Viertel der Änderungen nur gut ein Drittel des Gewinns ein. Die Zeit gehört zu Stück 14.

**4. Der Neu-Split erhöht die Routenzahl.** Mittlere Routenzahl des Endplans (n = 12 / 25 / 50 / 100): Neu-Split 3,15 / 3,38 / 3,31 / 3,62, Einfügen 3,05 / 3,00 / 3,00 / 3,00: die kürzere Strecke des Splits geht mit mehr Routen einher (gemessen ist nur das gemeinsame Auftreten, eine Ursache ist nicht gezeigt). Mit knapper Flotte (Vorrechnung: höchstens die Mindestroutenzahl, Auslastung 98 %, 25 und 50 Kunden, je 16 Instanzen) nehmen alle Politiken 97,6 bis 100 % der Eintreffenden an, ohne Unterschied zugunsten einer Politik (n = 25: Einfügen 99,5 %, Einfügen + Lokalsuche 97,6 %, Neu-Split 99,0 %, Neuplanung 99,5 %; n = 50: 100,0 / 99,5 / 100,0 / 98,8 %). Diese Vorrechnung (`tb13c_flotte98.py` der Planung) ist nicht Teil der Demo und wird nicht nachgerechnet.

**5. Frische Instanzen zeigen für Neu-Split gegen Einfügen dasselbe Bild (8 Instanzen mit je 3 Eintreffensreihenfolgen).**

| Frische Instanzen: Endlücke in % (Änderungen je Tag) | n = 25 | n = 50 |
|---|---|---|
| Einfügen in die Routen | 30,7 (0,0) | 42,0 (0,0) |
| Einfügen + Lokalsuche | 4,6 (27,4) | 10,1 (69,8) |
| Neu-Split nach jedem Auftrag | 12,0 (8,1) | 17,3 (14,2) |
| Neu-Split + Lokalsuche | 3,8 (28,2) | 6,0 (77,0) |
| Sammelfenster, alle 5 Aufträge | 12,0 (3,5) | 17,3 (6,6) |
| Sammelfenster, alle 10 Aufträge | 12,0 (2,1) | 17,3 (4,2) |
| Neuplanung von Grund auf | 2,5 (67,4) | 2,9 (202,9) |

**6. Je mehr Aufträge eintreffen, desto mehr bringt der Neu-Split in Prozentpunkten gegen das Einfügen; als Anteil am Gewinn der Neuplanung gilt das nicht durchgängig.** Endlücke in % (Änderungen je Tag) bei 25, 50 und 75 % von Anfang an bekannt:

| Von Anfang an bekannt | Größe | Einfügen | Neu-Split | Einfügen + Lokalsuche | Neuplanung |
|---|---|---|---|---|---|
| 25 % | n = 25 | 41,1 (0,0) | 11,8 (11,4) | 9,2 (36,5) | 3,2 (88,7) |
| 25 % | n = 50 | 50,5 (0,0) | 15,9 (22,0) | 13,1 (84,0) | 5,1 (266,2) |
| 50 % | n = 25 | 30,6 (0,0) | 16,0 (6,4) | 6,9 (29,0) | 3,2 (73,7) |
| 50 % | n = 50 | 37,5 (0,0) | 18,0 (18,1) | 10,6 (77,9) | 5,1 (204,9) |
| 75 % | n = 25 | 21,3 (0,0) | 10,0 (5,0) | 8,7 (21,4) | 3,2 (48,2) |
| 75 % | n = 50 | 28,1 (0,0) | 16,0 (9,4) | 7,6 (50,2) | 5,1 (127,0) |

**Handinstanz** (Stück 1 bis 4, Kapazität 7, Seed 0: die Kunden 5, 3, 2 bekannt, 1, 6, 4 treffen ein): Einfügen 44,36 (das Optimum) ohne Änderung, Neu-Split 49,45 mit 1 Änderung und drei Routen, Neuplanung 44,36 mit 4 Änderungen: Neu-Split ist nicht auf jeder Instanz besser. Das **Linienbeispiel** (Kunden bei −1, −3, +4, −4, Kapazität 4, Nachfragen 1, Plan (3 4 2 1) mit 16; Kunde 5 bei +1): Einfügen eröffnet die Route (5) und endet bei 18 ohne Änderung; Neu-Split ändert genau einen Stopp (Kunde 4 hat danach das Depot als Vorgänger) und endet bei 16.

## Ehrliche Grenzen

- **Eintreffen vor der Abfahrt, keine Zeitachse:** alle Aufträge treffen ein, bevor ein Fahrzeug abfährt; es gibt weder Fenster noch Fristen. Deshalb ist die **Antwortzeit** des Sammelfensters (der Kunde erfährt erst am Fensterende, ob und wo sein Auftrag im Plan steht) hier nicht bepreist, und der Endplan von Neu-Split und Sammelfenster ist derselbe. Die Zeit gehört zu Stück 14.
- **Keine Flottengrenze:** die Zahl der Routen ist frei. Der Neu-Split erhöht sie; seine kürzere Strecke geht mit mehr Routen einher (gemessen ist nur das gemeinsame Auftreten). Eine Vorrechnung mit knapper Flotte (höchstens die Mindestroutenzahl, Auslastung 98 %, 25 und 50 Kunden) zeigte keinen Unterschied in den Annahmen zugunsten einer Politik; sie ist nicht Teil der Demo.
- **Eine einfache Lokalsuche:** erste Verbesserung mit 2-opt, Verschieben und Tauschen (acht nächste Nachbarn je Kunde); kein 2-opt-Stern, kein CROSS, keine Strafen. Wie sich der Gewinn je Änderung mit reicheren Nachbarschaften ändert, ist nicht gemessen.
- **Eigene Instanzen und eine Eintreffensreihenfolge:** Uchoa-artige Karten (zufällig oder in Gruppen, Depot in der Mitte oder in der Ecke), höchstens 100 Kunden, Kapazität über die Auslastung (90 %), drei Zielrouten. Je Instanz eine Zufallsreihenfolge (feste Instanzen), bei den frischen drei; bei 100 Kunden nur 8 Instanzen.
- **Planänderung:** gezählt werden die schon geplanten Stopps, deren Vorgänger sich ändert; der neue Kunde und seine Rolle als Vorgänger zählen nicht. Andere Maße (Fahrer, Kunden, Routenzuordnung) können anders ausfallen; die Zahl der Routen mit geänderter Stoppmenge steht ergänzend in den Bändern.
- **Referenz und Lücke:** die Lücke misst gegen die Referenz (bis 12 Kunden das Optimum, darüber PyVRP mit 5 Sekunden, bei den frischen Instanzen der kleinere Wert von zwei Seeds); sie ist keine Untergrenze. Der Offline-Plan (alle Kunden von Anfang an bekannt) ist das beste von 9 λ mit Rundreise.
- **Keine Zeiten:** die Bänder enthalten keine Rechenzeiten, kein Test misst eine.

## Befunde und Korrekturen gegenüber dem Plan

- **Offline-Plan:** Der Offline-Plan rechnet hier mit den Kunden in der Reihenfolge 1 bis n (das Savings-Tiebreaking hängt an der Nummerierung); die Planungsmessung nahm die Eintreffensreihenfolge. Die Mittel stimmen bei n = 50 und 100 auf eine Nachkommastelle mit der Planungsmessung überein (2,5 und 4,0 %).
- **Flottengrenze (Z107):** Die Vorrechnung bei Auslastung 98 % zeigte keinen sichtbaren Unterschied der Annahmen zugunsten einer Politik (Differenzen von höchstens 2,4 Prozentpunkten, in wechselnder Richtung). Deshalb gibt es **vier statt fünf Experimente**; die Flottengrenze steht nur in den Grenzen.
- **Bänder:** Die festen Zeilen mit 50 % bekannt reproduzieren die Planungsmessung bitgleich (420 Werte); neu sind die Gegenproben mit 25 und 75 % bekannt und die frischen Instanzen mit je drei Eintreffensreihenfolgen.
- **Handinstanz:** Mit den Kunden 5 und 6 als Eintreffende liefern beide Wege auf der Handinstanz dasselbe (44,36). Die Voreinstellung der App (Seed 0: 5, 3, 2 bekannt, 1, 6, 4 treffen ein) ist eine andere Reihenfolge, und dort verliert der Neu-Split (49,45 gegen 44,36). Das Linienbeispiel zeigt den Fall, in dem er gewinnt.

## Verifikation

- **Handwerte:** die Handinstanz (Startplan 41,8296 aus Wurzeln, beide Eintreffende, 44,3623, 0 Änderungen), das Linienbeispiel (16, 18, ein geänderter Stopp, Gleichstand zweier Plätze), der Änderungszähler an einem Beispiel von Hand (`tests/test_stream.py`).
- **Orakel:** Split einer Folge gegen die Aufzählung aller Schnittmengen (n ≤ 8); jede Politik liefert nach jedem Eintreffen vollständige, kapazitätsgerechte Pläne mit der gerechneten Länge, nie unter dem Optimum der bekannten Kunden (n = 7, Aufzählung aller Zerlegungen und Reihenfolgen).
- **Eigenschaften:** Einfügen ändert nie etwas; der Neu-Split ändert die Reihenfolge der Folge nie, und jeder geänderte Stopp beginnt eine Route im alten oder im neuen Plan; das Sammelfenster endet im selben Plan wie der Neu-Split nach jedem Auftrag; die Neuplanung endet im Savings-Plan über alle Kunden; gleicher Seed, gleicher Lauf.
- **Randfälle:** kein Eintreffen, ein Eintreffen, alle Kunden eintreffend (leerer Anfangsplan), Kapazität gleich Nachfrage, ein Auftrag, der eine neue Route verlangt, unbekannte Politik (`tests/test_edge_cases.py`).
- **Verdikte:** jede Verzweigung und jede Zahl im Text (`tests/test_verdicts.py`).
- **Zahlen der README und der Preset-Hilfen:** `tests/test_claims.py`; die vorberechneten Bänder auf Aufbau, Vollständigkeit und gegen eine frische Rechnung von Stichproben (`tests/test_bands.py`). **Zeiten gibt es nicht.**
- **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler am Minimum und Maximum), alle Politiken, Fensterbreiten, Anteile und Größen, PDF (`tests/test_app.py`, `tests/test_experiments.py`), Footer, Layout, Laufzeit-Importe.

## Tests

129 Tests. Laufzeit lokal rund vier Minuten (gemessen: 254 Sekunden, bei hoher Rechnerlast).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Zwischenstände der Rechnung |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `generate_precomputed.py` | erzeugt `nas_bands.json` aus den Instanzen und Referenzen von Stück 15 (bis zu 12 Prozesse) |
| `nas_algorithm.py` | Kern aus Stück 1: Split, Hilfsgraph, exakter Löser |
| `nas_bands.json` | vorberechnete Bänder (172 Zeilen mit je sieben Politiken, ohne Zeiten) |
| `nas_constants.py` | Regler-Grenzen, Politiken, Bänder, Farben, Presets, Annahmentext |
| `nas_evaluation.py` | Live-Läufe, Bänder, Kennzahlen, Verdikt-Logik |
| `nas_layout.py` | Fester Kopf und Tabellenregel (Stylesheet) |
| `nas_ls.py` | Lokalsuche auf Listen (aus Stück 7, auch für Teilmengen von Kunden) |
| `nas_pdf_export.py` | PDF-Export des Tages |
| `nas_presets.py` | Permalink, Presets (Schnellstart in der Seitenleiste), Zufalls-Seed-Button |
| `nas_routing.py` | Rundreise je Route (aus Stück 6) |
| `nas_savings.py` | Savings (aus Stück 4) |
| `nas_scenario.py` | Instanzen (aus Stück 1, mit Auslastung als Parameter) |
| `nas_stream.py` | Fortschreibung: Einfügen, Einfügen in die Riesentour, Neu-Split, Sammelfenster, Änderungszähler |
| `nas_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tests/` | Handwerte, Orakel, Eigenschaften, Randfälle, Verdikte, Claims, Bänder, Presets, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

- **Zeitachse, Fenster, Fristen, Annahme und Ablehnung:** Stück 14 (Warten oder Fahren, Annehmen oder Ablehnen); hier treffen alle Aufträge vor der Abfahrt ein.
- **Flottengrenze:** nur in den Grenzen und in der Vorrechnung der Planung, kein Experiment.
- **Wartestrategien, Szenarioplanung, stochastische Ankunftsmodelle, lernende Verfahren:** Literatur (Bent und Van Hentenryck 2004, EURO Meets NeurIPS), nicht nachgebaut.
- **Reichere Lokalsuche (2-opt-Stern, CROSS), ILS, VNS, ALNS:** Trajektorien-Linie.
- **Mehr als eine Eintreffensreihenfolge je feste Instanz** und mehr als 8 Instanzen bei 100 Kunden.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
