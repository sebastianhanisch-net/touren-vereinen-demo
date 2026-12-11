# Bestätigungslauf für 100 und 200 Orte

Geschrieben 2026-12-11 nach dem ersten Lauf (Zufalls-Seeds 100000 bis 100011) und **vor** dem Bestätigungslauf.

Die Regel steht seit vor dem ersten Lauf im Kopf von `tvr_messen.py`: Eine Zelle heißt nur dann „gesichert“, wenn das Mittel gegen
die eine Suche bei gleicher Zeit **und** bei gleichen Zügen um mehr als zwei Standardfehler auf derselben Seite liegt **und** ein zweiter
Lauf mit neuen Zufalls-Seeds (ab 100500) dasselbe zeigt.

Den ersten Schritt erfüllen (Ausgabe `roh/regel_klein_erster_lauf.txt`):

| n | zugunsten des Vereinens | zugunsten der Suche |
|---|---|---|
| 100 | kurz:5 | abstieg:2, abstieg:5 |
| 200 | kurz:10, lang:5, lang:10 | abstieg:2, abstieg:5 |

Genau diese acht Zellen werden wiederholt, gleiche Kartenzahl (12 je Familie), Zufalls-Seeds 100500 bis 100511:

    tvr_messen.py 100 100500 12 tools/roh/bestaetigung_n100.jsonl --zellen abstieg:2,abstieg:5,kurz:5
    tvr_messen.py 200 100500 12 tools/roh/bestaetigung_n200.jsonl --zellen abstieg:2,abstieg:5,kurz:10,lang:5,lang:10

Auswertung: `tvr_make_tables.py --regel-klein tools/roh/bestaetigung_n100.jsonl tools/roh/bestaetigung_n200.jsonl`.
Bestätigt ist eine Zelle, wenn dort bei Zeit und Zügen wieder dieselbe Seite um mehr als zwei Standardfehler vorn liegt. Was nicht
bestätigt ist, heißt in README und App „nicht gesichert“. Es werden keine weiteren Zellen, Seeds oder Kartenzahlen nachgeschoben.
