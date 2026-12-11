"""Das Handbeispiel: acht Orte in zwei Reihen, zwei Touren mit je einer überkreuzten Hälfte.

Alle Zahlen sind von Hand nachrechenbar und werden in tests/test_handbeispiel.py durch Aufzählen aller 2520 Rundreisen geprüft.
"""

import tvr_basis as B

# unten 0 bis 3 von links nach rechts, oben 4 bis 7 von rechts nach links
ORTE = [(1000, 1000), (3000, 1000), (5000, 1000), (7000, 1000), (7000, 4000), (5000, 4000), (3000, 4000), (1000, 4000)]
TOUR_A = (1, 7, 0, 6, 5, 4, 3, 2)   # links über Kreuz, rechts gut
TOUR_B = (1, 0, 7, 6, 5, 3, 4, 2)   # links gut, rechts über Kreuz
TOUR_C = (1, 7, 0, 6, 5, 3, 4, 2)   # beide Hälften über Kreuz


def abstaende() -> list:
    return B.abstaende(ORTE)
