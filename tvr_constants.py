"""Konstanten: Regler-Grenzen, Zeitgrenzen, Farben, Presets."""

import tvr_basis as B

# Karte der Primäransicht (Seitenleiste). Komplexität: k Suchläufe mit n bzw. 5n Kicks, danach ein ganzzahliges Programm mit
# höchstens k*n Variablen. Bei n = 200 sind Abstieg-Touren live zu teuer (der Löser braucht auf einzelnen Karten viele Sekunden).
N_WAHL = (20, 30, 40, 50, 60, 70, 80, 90, 100, 200)
N_NUR_ILS = 200                      # ab dieser Größe live nur ILS-Zutaten
N_KLEIN_WAHL = (20, 30, 40, 50, 60, 70, 80, 90, 100)   # Experiment 2 (kürzeste Rundreise live)
K_MIN, K_MAX = 2, 10
SEED_MAX = 999999
FAMILIEN = B.FAMILIEN
FAMILIEN_TEXT = {
    "gleich": "gleichverteilt",
    "cluster": "geclustert",
    "cluster_eng": "enge Haufen",
    "gitter": "Gitter mit Rauschen",
    "netz": "Straßennetz",
}
GUETEN = ("abstieg", "kurz", "lang")
GUETE_TEXT = {"abstieg": "Abstieg (schlecht)", "kurz": "kurze Suche", "lang": "lange Suche"}
GUETE_MEHRZAHL = {"abstieg": "Abstieg-Touren", "kurz": "Touren aus kurzer Suche", "lang": "Touren aus langer Suche"}

# Zeitgrenzen des Lösers in Sekunden (die Cloud rechnet langsamer; jeder Klick soll unter 10 s bleiben)
LOESER_ZEIT_GROSS = 3.0              # n = 200
LOESER_ZEIT_KLEIN = 5.0              # n <= 100
OPTIMUM_ZEIT = 5.0                   # kürzeste Rundreise über alle Kanten, n <= 100

# Experiment 3 und 5: eingefrorene Messung
MESS_N = (100, 200, 500)
MESS_K = (2, 5, 10)
GEGNER = ("einzel", "zeit", "zuege", "drei", "quad")
GEGNER_NUR_GROSS = ("drei", "quad")  # nur n = 500, k = 10 gemessen
GEGNER_TEXT = {
    "einzel": "beste Einzeltour",
    "zeit": "eine Suche, gleiche Zeit",
    "zuege": "eine Suche, gleiche Züge",
    "drei": "drei Suchen, gleiche Züge",
    "quad": "Suche mit Quadranten-Liste, gleiche Züge",
}
GEGNER_FELD = {"einzel": "beste_einzel", "zeit": "suche_zeit", "zuege": "suche_zuege", "drei": "drei_zuege", "quad": "quad_zuege"}

# Urteil der vorab festgelegten Regel für 100 und 200 Orte (Kopf von tools/tvr_messen.py, tools/tvr_bestaetigung.md): Mittel gegen
# die eine Suche bei gleicher Zeit UND bei gleichen Zügen über zwei Standardfehler, in beiden Läufen. Alles andere: nicht gesichert.
# tests/test_claims.py leitet diese Liste aus den Rohdaten beider Läufe neu her.
GESICHERT = {
    (100, "abstieg", 2): "gegner",
    (200, "abstieg", 2): "gegner",
    (200, "abstieg", 5): "gegner",
    (200, "kurz", 10): "vereinen",
    (200, "lang", 5): "vereinen",
    (200, "lang", 10): "vereinen",
}

COLOR_UNION = "#2F6B65"
COLOR_TOUR = "#1f77b4"
COLOR_MISSING = "#d62728"
COLOR_ORT = "#555555"
COLOR_SUCHE = "#e07b39"
COLOR_EINZEL = "#9aa0a6"
FAMILIEN_FARBE = {"gleich": "#4c78a8", "cluster": "#72b7b2", "cluster_eng": "#e45756", "gitter": "#54a24b", "netz": "#b279a2"}

# Experiment 2 und 4: Startwerte der eigenen Regler. Die Zufalls-Seeds wurden mit tools/tvr_voreinstellungen.py nach einer
# vorab festgelegten Regel gewählt (siehe dort); tests/test_claims.py prüft, dass jede Karte zeigt, was beschrieben ist.
E2_START = {"n": 100, "k": 2, "guete": "kurz", "seed": 8}
E2_FAMILIE = "gleich"
E3_START = {"n": 500, "k": 10, "guete": "lang", "gegner": "zeit", "seed": 1}
E4_START = {"n": 200, "k": 5, "guete": "abstieg", "familie": "alle"}
E4_LIVE = {"n": 100, "k": 2, "guete": "abstieg", "familie": "gleich", "seed": 40}
E5_START = {"n": 500, "k": 10, "guete": "lang"}

# Presets der Seitenleiste (Primäransicht). Wahlregel: tools/tvr_voreinstellungen.py.
PRESETS = {
    "Zehn Touren, 200 Orte": {"n": 200, "familie": "gleich", "k": 10, "guete": "kurz", "seed": 8},
    "Kein Gewinn": {"n": 100, "familie": "gleich", "k": 5, "guete": "lang", "seed": 1},
    "Zehn schlechte Touren": {"n": 100, "familie": "gleich", "k": 10, "guete": "abstieg", "seed": 10},
    "Enge Haufen": {"n": 200, "familie": "cluster_eng", "k": 10, "guete": "kurz", "seed": 13},
}
PRESET_HELP = {
    "Zehn Touren, 200 Orte": "Zehn Touren aus kurzer Suche: Auf ihren Kanten gibt es eine Rundreise, die kürzer ist als jede der zehn.",
    "Kein Gewinn": "Fünf gründlich gesuchte Touren auf 100 Orten: Alle fünf sind dieselbe Tour, es gibt nichts zu vereinen.",
    "Zehn schlechte Touren": "Zehn Zufallstouren, nur einmal verbessert: Das Vereinen macht daraus eine kürzere Tour als die beste von ihnen.",
    "Enge Haufen": "200 Orte in acht engen Haufen, zehn Touren aus kurzer Suche.",
}
DEFAULT = PRESETS["Zehn Touren, 200 Orte"]
