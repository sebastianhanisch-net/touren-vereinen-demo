"""Kandidatenlisten der Suche: die 10 nächsten Orte (Standard) und die Quadranten-Liste (nur für den stärkeren Gegner).

Die Quadranten-Liste nimmt je Himmelsrichtung (Quadrant um den Ort) die 2 nächsten Orte und füllt mit den nächsten auf 10 auf.
So kennt jeder Ort am Rand eines Haufens auch Nachbarn außerhalb des Haufens.
"""

import tvr_suche as S

K = 10
JE_QUADRANT = 2


def naechste(d, k: int = K) -> list:
    """Je Ort die k nächsten anderen Orte (Gleichstand: kleinere Nummer zuerst)."""
    return S.nachbarlisten(d, k)


def quadrant(p, q) -> int:
    """Quadrant (0 bis 3) von q um p; die vier Halbachsen sind je genau einem Quadranten zugeschlagen. q darf nicht gleich p sein."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    if dx > 0 and dy >= 0:
        return 0
    if dx <= 0 and dy > 0:
        return 1
    if dx < 0 and dy <= 0:
        return 2
    return 3


def quadranten(orte, d, k: int = K, je: int = JE_QUADRANT) -> list:
    """Je Ort bis zu `je` nächste Orte je Quadrant, mit den nächsten übrigen auf k aufgefüllt, aufsteigend nach Abstand."""
    n = len(orte)
    listen = []
    for i in range(n):
        ordnung = sorted((j for j in range(n) if j != i), key=lambda j: (d[i][j], j))
        zahl = [0, 0, 0, 0]
        wahl = []
        for j in ordnung:
            q = quadrant(orte[i], orte[j])
            if zahl[q] < je:
                zahl[q] += 1
                wahl.append(j)
        wahl = wahl[:k]
        drin = set(wahl)
        for j in ordnung:
            if len(wahl) >= k:
                break
            if j not in drin:
                wahl.append(j)
                drin.add(j)
        wahl.sort(key=lambda j: (d[i][j], j))
        listen.append(wahl)
    return listen
