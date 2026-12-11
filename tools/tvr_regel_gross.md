# Große Messung bei 500 Orten: Regel (geschrieben am 2026-12-11, vor dem Lauf mit den Modulen der Demo)

Vorbild ist die Vormessung (`rundreise-planung/vormessung/ep/v05_regel_gross.md`). Hier mit dem Instanz- und Zufallsgenerator
der Demo (SplitMix64) und neuen Zufalls-Seeds.

**Frage:** Ist bei 500 Orten das Vereinen von 10 gründlich gebauten Touren (`lang:10`) kürzer als eine einzige längere Suche?

**Lauf:** `tvr_messen.py 500 102000 40 tools/roh/n500.jsonl --zellen kurz:2,kurz:5,kurz:10,lang:2,lang:5,lang:10 --max-sekunden 14400`:
200 neue Karten (5 Familien × 40, Zufalls-Seeds 102000 bis 102039, nirgends vorher benutzt), ein Prozess, ein Faden.
Reihenfolge Seed für Seed über alle Familien, damit jeder Zwischenstand ausgewogen ist. Reicht die Zeit nicht, zählen die
vollständigen Blöcke, mindestens 20 (100 Karten). Alte Läufe und die Abstimm-Karten fließen nicht in das Urteil ein.

**Maß:** gepaarte Differenz (Gegner − vereint) in Prozent der besten bekannten Tour; positiv = Vereinen besser.

**Urteil allein nach `lang:10` gegen die eine Suche:**

| Ausgang | Bedingung | Folge für die Botschaft |
|---|---|---|
| A gesichert | Mittel größer als zwei Standardfehler bei gleicher Zeit **und** bei gleicher Zahl bewerteter Züge | „kleiner, aber verlässlicher Vorsprung bei 500 Orten“ |
| B meist | nicht A, aber bei gleicher Zeit öfter kürzer als länger mit Vorzeichentest p < 0,01 (Gleichstände weggelassen) | „gewinnt oft ein wenig, im Mittel nicht sicher“ |
| C offen | weder A noch B, und nicht D | „kein gesicherter Unterschied, auch bei 500 Orten“; der Hauptsitzung melden |
| D Suche | Mittel kleiner als minus zwei Standardfehler bei gleicher Zeit | „die längere Suche gewinnt“; der Hauptsitzung melden |

**Stärkere Gegner** (`drei Suchen`, `Quadranten-Liste`; `lang:10`, gleiche Züge, alle Karten), ebenfalls vorab festgelegt:

* Mittel (Gegner − vereint) größer als zwei Standardfehler: Der Vorsprung besteht auch gegen diesen Gegner.
* Liegt dieses Mittel unter der Hälfte des Mittels gegen die eine Suche (gleiche Züge), darf die Größe des Vorsprungs nicht
  ohne diesen Zusatz in der Kernbotschaft stehen.
* Mittel höchstens zwei Standardfehler: Die Botschaft „verlässlich“ gilt gegen diesen Gegner nicht und muss das sagen.

`kurz:10`, `k = 2`, `k = 5`, Neustarten ohne Löser (beste Einzeltour) und die Aufteilung nach Familien werden berichtet,
entscheiden aber nichts.
