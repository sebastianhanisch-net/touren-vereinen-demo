# Touren vereinen – aus zehn guten eine bessere? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-touren-vereinen-demo.streamlit.app/)**

Stück der Reihe zur Rundreise (Travelling Salesman Problem, TSP) in den „Konzepten“ der Website „Sebastian Hanisch – Operations Research und
Machine Learning“. Mehrere gute Rundreisen werden übereinandergelegt, und ein exakter Löser sucht die kürzeste Rundreise, die **nur ihre
Kanten** benutzt (englisch *Tour Merging*). Die Orte sind erfunden.

## Warum dieses Problem

Gute Suchverfahren finden schnell ordentliche Rundreisen; bei vielen Orten aber selten zweimal dieselbe. Was die eine an einer Stelle falsch
macht, macht eine andere dort vielleicht richtig. Statt eine auszuwählen, kann man alle ihre Kanten behalten und einen Löser neu
zusammensetzen lassen. Die Frage ist, ob sich das gegenüber „einfach länger suchen“ lohnt.

Ein verwandter Gedanke steckt in einer Rekordrechnung: Für eine Rundreise zu 81.998 Bars in Südkorea (gemessen in Gehzeiten) führte Keld
Helsgaun 47 Touren seines Verfahrens LKH zusammen und erhielt die Länge 15.386.177, die später als optimal bewiesen wurde
([Projektseite](https://www.math.uwaterloo.ca/tsp/korea/computation.html), in Teilen gelesen). Die Seite nennt das Verfahren LKH+MERGE;
dass dort wie hier exakt auf der Vereinigung der Kanten gelöst wurde, steht in den gelesenen Teilen nicht.

## Die Antwort in Kürze

**Legt man 10 gute Rundreisen übereinander und sucht die kürzeste Rundreise nur auf ihren Kanten, ist das Ergebnis nie länger als die beste
der zehn; das ist eingebaut.** Spannend ist der Vergleich mit einer einzigen längeren Suche in derselben Zeit:

* **500 Orte:** Das Vereinen gewinnt meist (auf 169 von 200 Karten), aber nur knapp (im Median 0,06 % der Tourlänge).
* **200 Orte:** Es liegt im Mittel vorn. Auf 31 von 60 Karten sind beide gleich lang, auf 22 ist das Vereinen kürzer, auf 7 länger.
* **100 Orte:** Kein Vorteil gesichert.
* Mit **schlechten Zutaten** (2 bei 100 Orten, 2 oder 5 bei 200) ist die längere Suche gesichert besser.
* Treten bei 500 Orten **drei kürzere Suchen** statt einer langen an (gleich viele Züge, Zutaten aus langer Suche), halbiert sich der
  mittlere Vorsprung etwa: 0,10 statt 0,21 Punkte.

Gemessen auf erfundenen Karten, mit einer einfachen Suche in Python.

## Modell

* n Orte mit ganzzahligen Koordinaten in einem Quadrat der Seitenlänge 10.000; Abstände sind aufgerundete Luftlinien; die Rundreise ist in
  beide Richtungen gleich lang. Fünf Kartenfamilien: gleichverteilt, geclustert, enge Haufen, Gitter mit Rauschen, Straßennetz.
* **Zutaten-Touren** in drei Güten: *Abstieg* (Zufallstour, dann 2-opt und Or-opt bis zum Stillstand), *kurze Suche* (iterierte Lokalsuche,
  Iterated Local Search, mit n Kicks), *lange Suche* (5n Kicks). Die Suche startet mit der Nächster-Nachbar-Tour ab einem zufälligen Ort,
  betrachtet die 10 nächsten Nachbarn je Ort, tauscht im Kick zwei benachbarte Tourstücke (bis 100 Orte) und sucht von jeder Tour bis 0,1 %
  über dem Bestwert weiter.
* **Vereinen:** die kürzeste Rundreise auf der Vereinigung der Kanten, als ganzzahliges Programm mit nachgeladenen Subtour-Bedingungen
  (HiGHS, ein Thread; nach jeder Trennrunde startet das Programm neu). „Exakt“ heißt: die kürzeste **auf diesen Kanten**, nicht überhaupt.
  Wird der Löser nicht fertig, zählt die beste Einzeltour.
* Die Formulierung steht im Abschnitt „📐 Mathematische Formulierung“ der App.

## Methodik

**Gegner**

| Gegner | Was er bekommt |
|---|---|
| beste Einzeltour | die kürzeste der Zutaten (Neustarten ohne Löser) |
| eine Suche, gleiche Zeit | eine einzige iterierte Lokalsuche, so lange wie alle Zutaten und der Löser zusammen |
| eine Suche, gleiche Züge | dieselbe Suche bis zur gleichen Zahl bewerteter Züge wie die Zutaten zusammen; den Löser bekommt das Vereinen geschenkt |
| drei Suchen, gleiche Züge | drei Suchen mit je einem Drittel der Züge, die beste zählt (nur 500 Orte, 10 Touren) |
| Suche mit Quadranten-Liste, gleiche Züge | eine Suche mit Nachbarn aus allen vier Himmelsrichtungen (nur 500 Orte, 10 Touren) |

Ein *bewerteter Zug* ist eine berechnete Längenänderung (ein 2-opt-Kandidat bzw. eine Or-opt-Einfügestelle).

**Maß:** je Karte (Länge des Gegners − Länge der vereinten Tour) geteilt durch die Länge der Bezugstour, in Prozentpunkten („Punkte“);
positiv heißt: vereint ist kürzer. Bezug ist die kürzeste Rundreise (bewiesen: alle 60 Karten bei 100 Orten, 58 von 60 bei 200), sonst die
beste bekannte Tour (alle 200 Karten bei 500 Orten).

**Vorab festgelegt** (so in den genannten Dateien vermerkt, jeweils vor dem Lauf):

* 500 Orte (`tools/tvr_regel_gross.md`): 200 neue Karten (40 je Familie); das Urteil fällt an 10 Touren aus langer Suche gegen die eine
  Suche. „Gesichert“ heißt: Mittel bei gleicher Zeit **und** bei gleichen Zügen um mehr als zwei Standardfehler vorn.
* 100 und 200 Orte (Kopf von `tools/tvr_messen.py`): dieselbe Schwelle **und** ein zweiter Lauf mit neuen Karten
  (`tools/tvr_bestaetigung.md`), je 60 Karten.
* Die Einstellung der Suche wurde auf eigenen Karten geprüft (Zufalls-Seeds 9000 und 9001, `tools/roh/abstimmen.txt`): Auf den 10
  Abstimmkarten mit 500 Orten war keine der fünf anderen Einstellungen um zwei Standardfehler besser. Sie gilt für Zutaten und Gegner; der
  Quadranten-Gegner benutzt allerdings eine andere Nachbarliste.

## Befunde (gemessen, keine Behauptungen)

### 500 Orte, 10 Touren, 200 Karten

Gegner minus vereint in Punkten (`tests/test_claims.py::test_b7_gegner_bei_500_orten`):

| Zutaten, Gegner | Median | kürzer / gleich / länger | Mittel ± Standardfehler |
|---|---|---|---|
| lange Suche; eine Suche, gleiche Zeit | +0,055 | 169 / 11 / 20 | +0,190 ± 0,032 |
| lange Suche; eine Suche, gleiche Züge | +0,078 | 174 / 11 / 15 | +0,207 ± 0,032 |
| lange Suche; drei Suchen, gleiche Züge | +0,068 | 172 / 12 / 16 | +0,103 ± 0,010 |
| lange Suche; Quadranten-Liste, gleiche Züge | +0,053 | 167 / 13 / 20 | +0,186 ± 0,032 |
| kurze Suche; eine Suche, gleiche Zeit | +0,065 | 153 / 4 / 43 | +0,202 ± 0,051 |
| kurze Suche; eine Suche, gleiche Züge | +0,173 | 176 / 1 / 23 | +0,309 ± 0,051 |
| kurze Suche; drei Suchen, gleiche Züge | +0,205 | 184 / 3 / 13 | +0,269 ± 0,036 |
| kurze Suche; Quadranten-Liste, gleiche Züge | +0,141 | 173 / 2 / 25 | +0,281 ± 0,046 |

* **Urteil nach der vorab festgelegten Regel: gesichert** (`test_b7_urteil_nach_der_vorab_festgelegten_regel`). Der Vorsprung bleibt auch
  gegen beide stärkeren Gegner über zwei Standardfehlern. Mit Zutaten aus langer Suche ist er gegen drei Suchen im Mittel nur etwa halb so
  groß wie gegen eine Suche mit gleich vielen Zügen.
* **Je Kartenfamilie** (lange Suche, gleiche Zeit): in allen fünf öfter kürzer als länger (31 bis 37 von 40), im Mittel zwischen +0,087
  (Gitter) und +0,309 (Straßennetz). Mit Zutaten aus kurzer Suche liegt beim Gitter im Mittel die Suche knapp vorn, obwohl die vereinte Tour
  dort öfter kürzer ist (`test_b7_je_kartenfamilie`).
* **Der Tail zieht das Mittel:** Die eine Suche liegt im Mittel 0,21 % über der besten bekannten Tour, auf der schlechtesten Karte 3,67 %,
  auf 16 Karten mehr als 0,5 %. Vereint: im Mittel 0,02 %, höchstens 0,29 % (`test_b4_tail`). Darum steht der Median vorn.
* **Neustarten oder Vereinen?** Vom mittleren Vorsprung 0,19 bringt das Neustarten (beste von 10) 0,04 und das Vereinen 0,15. Allein sind
  die zehn Neustarts nicht gesichert besser als eine Suche: auf 60 Karten kürzer, auf 134 länger (`test_b5_neustarten_oder_vereinen`).
* **Weniger Touren** (gleiche Zeit; `test_500_orte_mit_weniger_touren`): lange Suche mit 5 Touren +0,181 ± 0,033 (157 / 8 / 35), mit 2
  Touren +0,141 ± 0,060 bei fast ausgeglichener Zählung (106 / 2 / 92). Kurze Suche mit 2 Touren: kein Unterschied gesichert, die vereinte
  Tour ist öfter länger (72 / 0 / 128).
* Der Löser wurde bei 10 Touren aus langer Suche auf allen 200 Karten fertig, bei kurzer Suche auf 6 Karten nicht
  (`test_loeser_nicht_fertig`).

### 100 und 200 Orte

Gesichert (beide Läufe, `test_gesichert_folgt_aus_beiden_laeufen`), Mittel bei gleicher Zeit, erster Lauf / Bestätigungslauf:

| Orte, Zutaten | vorn | erster Lauf | Bestätigungslauf |
|---|---|---|---|
| 200, 10 aus kurzer Suche | Vereinen | +0,134 ± 0,057 | +0,223 ± 0,088 |
| 200, 5 aus langer Suche | Vereinen | +0,131 ± 0,055 | +0,215 ± 0,088 |
| 200, 10 aus langer Suche | Vereinen | +0,074 ± 0,036 | +0,157 ± 0,072 |
| 100, 2 Abstieg-Touren | Suche | −5,570 ± 1,232 | −5,077 ± 1,150 |
| 200, 2 Abstieg-Touren | Suche | −7,742 ± 1,391 | −7,279 ± 1,355 |
| 200, 5 Abstieg-Touren | Suche | −3,054 ± 0,635 | −1,997 ± 0,416 |

* Bei 200 Orten ist der Vorsprung eine Sache des Mittels: Mit 10 Touren aus langer Suche ist der Median null, die vereinte Tour auf 22 von 60
  Karten kürzer, auf 31 gleich lang und auf 7 länger (`test_bei_200_orten_nur_im_mittel_vorn`). Bei langen Zutaten kommt er dort vor allem
  vom Neustarten (0,06 gegen 0,02 Punkte), bei kurzen vor allem vom Vereinen (0,12 gegen 0,02).
* Bei 100 Orten ist kein Vorteil des Vereinens gesichert. Eine Zelle (5 Touren aus kurzer Suche) lag im ersten Lauf über der Schwelle, im
  Bestätigungslauf nicht.

### Fast alle Kanten ist nicht die ganze Tour (200 Orte, 60 Karten)

`tests/test_claims.py::test_b2_abdeckung_bei_200_orten`

| Zutaten | Touren | Kanten je Ort | Kanten der Bezugstour dabei | Bezugstour ganz dabei |
|---|---|---|---|---|
| kurze Suche | 2 / 5 / 10 | 1,15 / 1,33 / 1,44 | 93,8 / 98,2 / 99,4 % | 10 / 23 / 39 von 60 |
| lange Suche | 2 / 5 / 10 | 1,10 / 1,21 / 1,27 | 96,2 / 98,8 / 99,4 % | 23 / 38 / 44 von 60 |
| Abstieg | 2 / 5 / 10 | 1,25 / 1,60 / 1,87 | 88,1 / 96,1 / 98,5 % | 0 / 2 / 9 von 60 |

Ist die kürzeste Rundreise ganz dabei, hat die vereinte Tour ihre Länge. Umgekehrt nicht: Bei 100 und 200 Orten gab es 8 Fälle mit gleicher
Länge ohne diese Tour, weil es mehrere gleich kurze gibt.

### Schlechte Zutaten (200 Orte)

Länge über dem Bezug, Mittel (`test_b6_abstieg_bei_200_orten`):

| Abstieg-Touren | beste Zutat | vereint | eine Suche, gleiche Zeit | Suche kürzer als vereint |
|---|---|---|---|---|
| 2 | 9,38 % | 8,87 % | 1,13 % | 58 von 60 |
| 5 | 6,63 % | 3,32 % | 0,27 % | 53 von 60 |
| 10 | 5,22 % | 0,75 % | 0,19 % | 41 von 60 |

Mit 2 Touren bringt das Vereinen wenig. Ab 5 Touren verbessert es die beste Zutat stark und liegt im Mittel trotzdem hinter der Suche. Mit
10 Touren ist nichts mehr gesichert (bei gleicher Zeit liegt die Suche vorn, bei gleichen Zügen nicht klar). Auf engen Haufen und im
Straßennetz bleiben vereinte Abstieg-Touren am weitesten weg (10 Touren: 1,25 % und 1,96 %).

### Das Handbeispiel

Acht Orte in zwei Reihen. Tour A ist links über Kreuz, Tour B rechts; beide sind 21.212 lang. Zusammen haben sie 12 von 28 möglichen Kanten,
darauf gibt es vier Rundreisen, die kürzeste ist 18.000 lang und zugleich die kürzeste überhaupt. Fehlt allen Touren dieselbe nötige Kante,
bleibt der Fehler. Geprüft durch Aufzählen aller 2520 Rundreisen (`tests/test_handbeispiel.py`).

## Ehrliche Grenzen

* Der Vorsprung ist klein. Bei 500 Orten und 10 Touren aus langer Suche liegt er im Median unter einem Zehntel Prozent.
* **„Gleiche Zeit“ hängt an dieser Umsetzung:** Die Suche läuft in Python, der Löser ist kompiliert. Mit einer kompilierten Suche wäre der
  Löser im Verhältnis teurer. Nicht gemessen.
* Die Gegner sind einfach. LKH und der genetische Algorithmus mit Edge Assembly Crossover wurden nicht gemessen; das
  Vereinen selbst bekam auch keine Quadranten-Liste.
* Bei 500 Orten ist keine kürzeste Rundreise bewiesen; der Bezug ist die beste bekannte Tour, oft die vereinte selbst. Darum gibt es dort
  keine Zahl dazu, wie viele ihrer Kanten dabei sind.
* Nicht gemessen: mehr als 10 Touren, mehr als 500 Orte, Abstieg-Touren bei 500 Orten.
* Zeiten sind Wanduhr eines einzelnen Prozesses auf einem Rechner, auf dem andere Arbeit lief. Die Zählung „gleiche Züge“ ist davon
  unabhängig; ob der Löser in seiner Zeitgrenze fertig wird, hängt aber am Rechner.
* Erfundene Karten mit Luftlinien; über echte Straßennetze mit Einbahnstraßen sagt die Messung nichts.

## Korrekturen gegenüber dem Plan

Der Bauplan beruhte auf einer Vormessung mit anderem Zufallsgenerator. Mit den Modulen der Demo neu gemessen:

| Plan | Jetzt gemessen |
|---|---|
| Bei 200 Orten ist kein Vorteil gesichert. | **Falsch:** im Mittel gesichert für 10 Touren (kurz oder lang) und 5 aus langer Suche, in zwei Läufen. Im Median fast nichts. |
| 500 Orte: auf 172 von 200 Karten kürzer, Median 0,08 % | auf 169 von 200, Median 0,06 % (gleiche Zeit) |
| Stärkere Gegner nehmen dem Mittel gut ein Drittel (75 Karten) | über alle 200 Karten, mit langen Zutaten und gleichen Zügen: drei Suchen halbieren das Mittel etwa, die Quadranten-Liste nimmt rund ein Zehntel |
| Mittel zwischen +0,095 (Gitter) und +0,62 (enge Haufen) | zwischen +0,087 (Gitter) und +0,309 (Straßennetz) |
| Löser auf 1 von 200 Karten nicht fertig | auf 0 von 200 (lange Suche), 6 von 200 (kurze Suche) |
| Voreinstellungs-Seeds 23, 10, 32 (Experimente 1, 2, 4) | nach denselben Regeln neu bestimmt: 8, 8, 40 (`tools/tvr_voreinstellungen.py`) |
| Experiment 2: Kanten fehlen auf 24 von 40 Karten | auf 16 von 40; auf 24 sind alle dabei |
| Experiment 4, Live-Karten: Suche auf 22 von 40 kürzer | auf 28 von 40 |

## Verifikation

413 Tests.

- **Kern:** das Handbeispiel durch Aufzählung und dynamische Programmierung; Zähler und Längen an Mini-Instanzen; unabhängiger Prüfer auf
  Rohdaten (jede Kante der vereinten Tour kommt in einer Zutat vor, keine Zutat ist kürzer).
- **Orakel gegen die Definition:** die kürzeste Rundreise auf der Kantenmenge gegen Aufzählung und gegen eine dynamische Programmierung, die
  nur diese Kanten benutzen darf (`tests/test_oracle_vereinen.py`).
- **Kopierte Module** (Instanzen, Zufall, Suche, Trennung, Löser) gegen eingefrorene Werte (`tests/test_kopien.py`).
- **Messung:** JSON gegen Rohdaten, einzelne Karten neu gerechnet (`tests/test_daten.py`); die Ergebniszahlen hier in `tests/test_claims.py`.
- **App:** jede Voreinstellung, jede Auswahl, die Ränder der Regler, Verdikt-Zweige an Mini-Daten.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `tvr_union.py` | Zutaten bauen, vereinen, prüfen; die Gegner |
| `tvr_nachbarn.py` | Nachbarlisten (10 nächste, Quadranten) |
| `tvr_basis.py`, `tvr_rng.py` | Karten, Abstände, Zufallsgenerator SplitMix64 |
| `tvr_suche.py` | 2-opt, Or-opt, iterierte Lokalsuche |
| `tvr_loeser.py`, `tvr_trennung.py` | ganzzahliges Programm mit nachgeladenen Subtour-Bedingungen |
| `tvr_evaluation.py` | Kennzahlen und Verdikte |
| `tvr_daten.py`, `data/` | eingefrorene Messung und Voreinstellungen |
| `tvr_visualization.py`, `tvr_layout.py`, `tvr_presets.py`, `tvr_constants.py`, `tvr_beispiel.py` | Oberfläche |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `tools/` | Messung, Abstimmung, Voreinstellungen, Tabellenbau; Rohdaten in `tools/roh/` |
| `tests/` | siehe Verifikation |

## Bewusst nicht umgesetzt

* *Partition Crossover* und *Edge Assembly Crossover*: nur benannt.
* Tour Merging nach Cook und Seymour (*Tour Merging via Branch-Decomposition*, INFORMS Journal on Computing 15(3), 2003) löst auf der
  Vereinigung mit einer Zweigzerlegung; hier ein ganzzahliges Programm. Verglichen wird dort mit der besten der Zutaten, nicht mit einer
  längeren Suche.
* Wie Branch and Cut beweist, zeigt die Demo „Das Optimum beweisen“; Kandidatenkanten aus Regeln statt aus fertigen Touren die Demo
  „Welche Nachbarn muss man kennen?“.
* Verwandte Demos des Portfolios: `trichter-demo` und `hill-climbing-demo` zeigen, dass gute Touren sich ähneln; `genetic-algorithm-demo`
  und `memetic-demo` kombinieren Touren über viele Generationen; `routenpool-auswahl-demo` lässt einen Löser aus gesammelten Routen wählen.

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

Messung neu erzeugen (einige Stunden): `python tools/tvr_messen.py` (Aufruf im Kopf der Datei), dann `python tools/tvr_make_tables.py`;
Prüfung mit `python tools/tvr_make_tables.py --check`.

Gebaut mit Streamlit, Plotly, NumPy und HiGHS (`highspy`). Idee, Modell, Code und Erklärtexte KI-gestützt, Prüfung automatisiert und
Stichproben.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Rundreise: Start, Schranke, Beweis, Einbahn](https://sebastianhanisch.net/konzepte-rundreise.html).
