# Was mache ich mit dem alten Speicher? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-alte-erfahrungen-demo.streamlit.app/)**

Zweites Stück der Reihe **Umlernen** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Ein Lagerroboter merkt sich seine Schritte (sein Speicher). Dann ändert sich etwas in der Halle, und beim neuen Lernen übt er gemerkte Schritte immer wieder nach.

## Warum dieses Problem

Lernverfahren mit Speicher heben alte Erfahrungen auf, um sie mehrfach zu nutzen. Nach einer Änderung stimmt ein Teil davon nicht mehr. Die Demo fragt: Die alten Erinnerungen behalten, ihre Punkte neu ausrechnen oder nur noch Neues merken?

## Modell

* Halle 10 × 10, Regale etwa 22 % (Zufalls-Seed der Halle, Hallen 0 bis 29), Start unten links, Ziel oben rechts. Vier Richtungen; in 10 % der Schritte rutscht der Roboter quer (je 5 %). Der Roboter fährt nie gegen ein Regal, das er neben sich sieht; rutschen kann er trotzdem dagegen. Das gilt beim Lernen und im Vergleichsmaß. Der alte Speicher hielt sich an die alte Halle: Nach einem neuen Regal stehen darin auch Schritte gegen dieses Regal.
* Q-Learning **von null** mit Nachüben: je Schritt 1 Update auf den neuen Schritt und k = 4 aus dem Speicher (alt und neu gemischt), α = 0,5, ε = 0,1, −1 je Schritt, +10 am Ziel, γ = 0,99.
* **Alter Speicher:** die ersten M Schritte (2 000, 10 000 oder 30 000) eines Lernlaufs ohne Nachüben in der alten Halle.
* **Änderungen:** *Ziel weit weg* (in der vom alten Ziel weiter entfernten Hälfte), *ein paar Felder weiter* (1 bis 4 Schritte vom alten Ziel), *neues Regal* (auf einem kürzesten Weg).
* **Güte:** Welchen Teil des bestmöglichen Werts am Ziel die Regel vom Start aus erreicht (10 Punkte am Ziel, je Schritt 1 % weniger), exakt ausgerechnet. 95 % heißt ungefähr: höchstens 5 Schritte Umweg.

## Methodik

* Drei Verfahren: **nur neu** (ohne alten Speicher), **alt behalten**, **alt neu belohnt** (Punkte und Fahrtende jedes alten Schritts mit dem neuen Ziel ausgerechnet, Schritte aus dem neuen Ziel verworfen; dafür muss man das Ziel kennen).
* Je 9 Läufe mit gleichen Zufalls-Seeds, verglichen werden die Schritte bis 95 % Güte (Median). Ein Lauf endet am ersten Prüfpunkt ab 3 000 Schritten, sobald 95 % erreicht waren, spätestens nach 15 000 Schritten. Die Güte wird nur an Prüfpunkten gemessen (alle 100 Schritte bis 3 000, alle 250 bis 10 000, dann alle 1 000).
* **Klar** schneller oder langsamer heißt: in mindestens 8 der 9 Läufe.
* Die Schritte in der alten Halle zählen nicht mit.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen: 30 Hallen, je Halle der Median aus 9 Läufen (`tools/aer_erzeugen.py`, Ergebnis in `aer_daten.json`, Belege in `tests/test_claims.py`). Schritte bis 95 %; „s./gl./l.“: Hallen, in denen das Verfahren schneller, gleich, langsamer als „nur neu“ ist.

| Änderung, M | nur neu | alt behalten | neu belohnt | behalten: s./gl./l. (klar s./l.) | neu belohnt: s./gl./l. (klar s./l.) |
|---|---|---|---|---|---|
| Ziel weit weg, 2 000 | 300 | 400 | 200 | 2/10/18 (0/4) | 21/9/0 (2/0) |
| Ziel weit weg, 10 000 | 300 | 500 | 200 | 1/9/20 (0/13) | 5/20/5 (0/3) |
| Ziel weit weg, 30 000 | 300 | 500 | 250 | 1/9/20 (0/16) | 3/15/12 (0/6) |
| ein paar Felder weiter, 2 000 | 800 | 800 | 600 | 14/8/8 (1/0) | 27/2/1 (14/0) |
| ein paar Felder weiter, 10 000 | 800 | 900 | 600 | 11/4/15 (4/8) | 26/1/3 (14/1) |
| ein paar Felder weiter, 30 000 | 800 | 1 050 | 650 | 6/2/22 (1/12) | 24/3/3 (13/1) |
| Neues Regal, 2 000 | 1 050 | 800 | entfällt | 29/1/0 (19/0) | |
| Neues Regal, 10 000 | 1 050 | 700 | entfällt | 30/0/0 (23/0) | |
| Neues Regal, 30 000 | 1 050 | 800 | entfällt | 25/5/0 (12/0) | |

* **Weites Ziel:** Den alten Speicher unverändert zu behalten, bremst im Median und in 18 bis 20 von 30 Hallen (9 bis 10 gleich). Neu belohnt mildert das gegenüber dem unveränderten Speicher stark. Gegen „nur neu“ hängt es an der Einstellung: In der Voreinstellung ist beim kleinen Speicher keine Halle langsamer, bei den größeren schon. Bei α 0,1 ist neu belohnt auch im Median langsamer (750 gegen 450 Schritte, 18 Hallen langsamer; 3 Läufe, M = 10 000), bei spätem Speicher ist 1 Halle schneller und 16 sind langsamer.
* **Gegen den unveränderten Speicher** ist neu belohnt beim weiten Ziel in 20 bis 22 Hallen schneller (höchstens 1 langsamer), beim nahen in 27 bis 28.
* **Neues Regal:** Der alte Speicher hilft, obwohl ein Teil der Erinnerungen nicht mehr stimmt.
* **Nur ein Teil der Erinnerungen ist falsch:** Beim weiten Ziel kommen im Median rund 440 von 10 000 alten Schritten so nicht mehr vor.
* **M ändert nicht nur die Menge:** Der Anteil der Schritte ins alte Ziel ist 0,5 %, 3,3 % und 3,9 % bei M = 2 000, 10 000 und 30 000 (Speicher ohne Nachüben gesammelt).
* **Andere Einstellungen** (3 Läufe je Halle, M = 10 000; α 0,1 und 1,0, k 1 und 12, später und gleichverteilter Speicher, ε 0,02 und 0,3): Beim weiten Ziel ist der unveränderte Speicher in 20 bis 23 Hallen langsamer als „nur neu“, in höchstens 3 schneller. Beim nahen Ziel ist „neu belohnt“ bei α 1,0, spätem und gleichverteiltem Speicher in 20 bis 23 Hallen schneller als „nur neu“, **bei α 0,1 aber nicht** (2 150 gegen 1 950 Schritte; 11 Hallen schneller, 16 langsamer).

**Presets** (Schritte nur neu / alt behalten / neu belohnt): „Alter Speicher bremst“ (weit, 10 000, Halle 19) 600 / 1 500 / 600; „Alter Speicher hilft“ (Regal, 10 000, Halle 5) 1 000 / 700; „Kaum ein Unterschied“ (nah, 10 000, Halle 1) 900 / 900 / 500; „Auch neu belohnt bremst“ (weit, 30 000, Halle 27) 900 / 6 500 / 1 300. In 5 weiteren Gruppen zu je 9 Läufen kommen die Urteile der Presets wieder heraus, mit einer Ausnahme: Bei „Kaum ein Unterschied“ ist „neu belohnt“ in einer Gruppe nicht klar schneller (500 gegen 900).

## Ehrliche Grenzen

* Nur 10 × 10 Felder, Rutschen p = 0,1, α = 0,5, k = 4; die Zahlen gelten für diesen Simulator.
* Die Änderung und (für „neu belohnt“) das neue Ziel werden als bekannt vorausgesetzt.
* Die Achsen (α, k, Herkunft, ε) sind nur für M = 10 000 gemessen, beim nahen Ziel nur ein Teil davon, beim Regal keine.
* Beim nahen Ziel hängt der Vorteil von „neu belohnt“ an der Schrittweite.
* Beim neuen Regal ist je Halle nur ein zusätzliches Regal gemessen. Der kürzeste Weg bleibt dabei in 26 von 30 Hallen gleich lang.

## Befunde und Korrekturen gegenüber dem Plan

* Die geplanten Zahlen wurden mit der App-Lernschleife neu gerechnet und sind unverändert.
* Der Plan nennt „ganz weg ist das Bremsen nur beim kleinen Speicher“: gemeint ist die Zählung über die Hallen (M = 2 000, Speicher ohne Nachüben gesammelt: keine Halle langsamer als von vorn). Einzelne Läufe streuen weiter.

## Verifikation

* **Zweiter Rechenweg** (`tests/test_oracle_alte_erfahrungen.py`): eigene Lernschleife mit Speicher in reinem Python mit eigenem SplitMix64, Güte mit Gauß-Seidel, Gegenzählung für „neu belohnt“ und für die falschen Erinnerungen.
* **Handbeispiel:** Flur mit fünf Feldern und fünf alten Schritten: unverändert nachgeübt zeigt Feld 2 in die falsche Richtung, neu belohnt in die richtige; drei der fünf alten Schritte sind falsch.
* **Fahrverbot:** Ein Schritt wählt nur eine Richtung, die in der Halle erlaubt ist, in der er entsteht (nicht gegen Rand oder Regal). Nach einem neuen Regal enthält der alte Speicher deshalb Schritte gegen dieses Regal.
* **Zahlen:** `tools/aer_erzeugen.py --check` rechnet alle Messreihen neu; `tests/test_claims.py` rechnet Stichproben und prüft diesen Text.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `aer_lernen.py` | Lernschleife (Q-Learning mit Fahrverbot und Speicher) und Güte |
| `aer_welten.py` | Hallen, Änderungen, alter Speicher, „neu belohnt“ |
| `aer_evaluation.py` | Auswertung einer Ansicht, Verdikte, Sätze über die 30 Hallen |
| `aer_messung.py`, `tools/aer_erzeugen.py`, `aer_daten.json` | Messreihen über 30 Hallen |
| `aer_world.py`, `aer_change.py`, `aer_solver.py`, `aer_rng.py`, `aer_grid.py` | gemeinsamer Kern der Reihe (Halle, Änderungen, Lösung, Zufall, Hallenbild) |
| `aer_visualization.py`, `aer_pdf_export.py`, `aer_presets.py`, `aer_constants.py`, `aer_layout.py` | Bilder, PDF, Presets und Permalink, Konstanten, fester Kopf |
| `modul_frisch.py` | lädt geänderte Module nach einem Update neu |
| `tests/` | Tests |

## Bewusst nicht umgesetzt

* Alte Erinnerungen nach Alter verwerfen (Fenster) oder gewichten.
* Andere Hallengrößen und Rutschwahrscheinlichkeiten; die Achsen sind nicht mit anderen M gekreuzt.
* Der Fall, dass die Welt nach der Änderung einfacher wird.
* Verwandt: [Dyna-Q](https://sebastianhanisch-dyna-q-demo.streamlit.app/) (veraltetes Modell), [DQN](https://sebastianhanisch-dqn-demo.streamlit.app/) und [Zielnetz](https://sebastianhanisch-zielnetz-demo.streamlit.app/) (Speicher mit Netz), [Die Welt ändert sich](https://sebastianhanisch-bandit-wandel-demo.streamlit.app/).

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
