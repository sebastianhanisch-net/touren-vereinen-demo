"""Touren vereinen (Tour Merging): Zutaten-Touren bauen, ihre Kanten zusammenwerfen, die kürzeste Rundreise darauf suchen.

Dazu die Gegner: eine einzige längere Suche (Iterated Local Search) mit gleich vielen bewerteten Zügen bzw. gleich viel Zeit,
drei Suchen mit je einem Drittel der Züge, und eine Suche mit Quadranten-Nachbarliste.

Zähleinheit „bewerteter Zug“: jede berechnete Längenänderung (siehe tvr_suche). Der Bau der Starttour und der exakte Löser zählen nicht.
Alle Zufallsfolgen kommen aus SplitMix64; die Seeds der Touren leiten sich aus dem Zufalls-Seed der Karte ab.
"""

import time
from collections import Counter
from dataclasses import dataclass

import tvr_loeser as L
import tvr_suche as S

GUETEN = ("abstieg", "kurz", "lang")
K_MAX = 10
OFFSET = {"abstieg": 0, "kurz": 20, "lang": 40}   # die r-te Tour bekommt den Seed 100 * Karten-Seed + OFFSET + r
KICKS_JE_ORT = {"kurz": 1, "lang": 5}
SUCHE_OFFSET = 99                                 # die eine längere Suche
DREI_OFFSETS = (70, 71, 72)                       # die drei Suchen mit je einem Drittel
SEGMENT = 100        # Kick: zwei benachbarte Tourstücke bis zu so vielen Orten tauschen
SCHWELLE = 0.001     # weitergesucht wird von jeder Tour bis 0,1 % über dem Bestwert
NACHBARZAHL = 10


@dataclass(frozen=True)
class Zutat:
    tour: tuple
    laenge: int
    bewertet: int      # bewertete Züge
    zeit: float        # Sekunden (plattformabhängig)


@dataclass(frozen=True)
class Vereint:
    wert: int          # Länge der gezeigten Tour
    tour: tuple        # kürzeste Tour auf der Vereinigung; ohne Beweis die beste Einzeltour
    bewiesen: bool     # True: kürzeste Rundreise auf den Kanten der Vereinigung (nicht: kürzeste überhaupt)
    beste_einzel: int
    kanten: int        # Kanten der Vereinigung
    in_allen: int      # davon in jeder der k Touren
    zeit: float        # Sekunden des Lösers


def tour_seed(seed: int, guete: str, r: int) -> int:
    return seed * 100 + OFFSET[guete] + r


def zutat(d, nachbarn, guete: str, seed: int) -> Zutat:
    """Eine Zutaten-Tour. „abstieg“: Zufallstour, dann 2-opt und Or-opt bis zum Stillstand. „kurz“/„lang“: ILS mit n bzw. 5n Kicks."""
    if guete not in GUETEN:
        raise ValueError(f"unbekannte Güte: {guete}")
    n = len(d)
    t0 = time.perf_counter()
    if guete == "abstieg":
        lauf = S.lokalsuche(d, S.zufallstour(n, seed), nachbarn)
    else:
        lauf = S.ils(d, kicks=KICKS_JE_ORT[guete] * n, nachbarn=nachbarn, seed=seed, schwelle=SCHWELLE, segment_max=SEGMENT)
    return Zutat(tuple(lauf.tour), lauf.laenge, lauf.bewertet, time.perf_counter() - t0)


def zutaten(d, nachbarn, guete: str, seed: int, k: int) -> list:
    """Die ersten k Zutaten-Touren zur Karte mit Zufalls-Seed `seed` (die ersten k von 10 sind immer dieselben)."""
    return [zutat(d, nachbarn, guete, tour_seed(seed, guete, r)) for r in range(k)]


def kanten(tour) -> set:
    """Kanten einer Tour als Paare (kleinere Nummer zuerst)."""
    n = len(tour)
    return {(a, b) if a < b else (b, a) for a, b in ((tour[i], tour[(i + 1) % n]) for i in range(n))}


def zaehle_kanten(touren) -> dict:
    """Vereinigung der Kanten: je Kante die Zahl der Touren, die sie benutzen; Reihenfolge fest (sortiert nach Kante)."""
    c = Counter()
    for t in touren:
        c.update(kanten(t))
    return {e: c[e] for e in sorted(c)}


def vereinen(d, touren, zeitlimit: float = 60.0) -> Vereint:
    """Kürzeste Rundreise, die nur Kanten der gegebenen Touren benutzt (exakt mit HiGHS; Zeitgrenze in Sekunden).

    Wird der Löser nicht fertig, ist das Ergebnis die beste Eingabe und `bewiesen` False."""
    if not touren:
        raise ValueError("mindestens eine Tour")
    t0 = time.perf_counter()
    zahl = zaehle_kanten(touren)
    laengen = [S.laenge(d, list(t)) for t in touren]
    beste = min(range(len(touren)), key=lambda i: (laengen[i], i))
    start = list(touren[beste])
    r = L.loese(d, kanten=list(zahl), start=(laengen[beste], start), zeitlimit=zeitlimit)
    if r.bewiesen:
        wert, tour = r.wert, tuple(r.tour)
    else:
        wert, tour = laengen[beste], tuple(start)
    in_allen = sum(1 for v in zahl.values() if v == len(touren))
    return Vereint(wert, tour, r.bewiesen, laengen[beste], len(zahl), in_allen, time.perf_counter() - t0)


def pruefe_vereint(d, touren, v: Vereint) -> list:
    """Unabhängiger Prüfer auf Rohdaten; Rückgabe: Liste der verletzten Regeln (leer = alles in Ordnung)."""
    n = len(d)
    fehler = []
    if sorted(v.tour) != list(range(n)):
        return ["die Tour besucht nicht jeden Ort genau einmal"]
    wert = sum(d[v.tour[i]][v.tour[(i + 1) % n]] for i in range(n))
    if wert != v.wert:
        fehler.append("die angegebene Länge stimmt nicht")
    erlaubt = set()
    for t in touren:
        erlaubt |= {frozenset((t[i], t[(i + 1) % n])) for i in range(n)}
    if any(frozenset((v.tour[i], v.tour[(i + 1) % n])) not in erlaubt for i in range(n)):
        fehler.append("die Tour benutzt eine Kante, die in keiner Eingabe vorkommt")
    kuerzeste = min(sum(d[t[i]][t[(i + 1) % n]] for i in range(n)) for t in touren)
    if wert > kuerzeste:
        fehler.append("die Tour ist länger als die beste Eingabe")
    return fehler


@dataclass(frozen=True)
class Marken:
    """Bestwerte einer Suche an vorgegebenen Marken."""

    nach_zuegen: dict    # Name -> beste Länge, sobald so viele Züge bewertet sind
    nach_zeit: dict      # Name -> beste Länge, sobald so viele Sekunden vergangen sind
    tour: tuple          # beste Tour am Ende des Laufs
    laenge: int
    bewertet: int


def suche_mit_marken(d, nachbarn, seed: int, zuege: dict, zeit: dict | None = None) -> Marken:
    """Eine einzige Iterated Local Search; hält den Bestwert fest, sobald die jeweilige Zug- bzw. Zeitmarke erreicht ist.

    Der Kick, mit dem eine Marke überschritten wird, zählt mit. Die Zeit schließt Starttour und ersten Abstieg ein."""
    zeit = zeit or {}
    t0 = time.perf_counter()
    lauf = S.Ils(d, nachbarn, None, seed, SCHWELLE, SEGMENT)
    offen_z = sorted(zuege.items(), key=lambda kv: kv[1])
    offen_t = sorted(zeit.items(), key=lambda kv: kv[1])
    wz, wt = {}, {}
    i = j = 0
    n = len(d)
    while i < len(offen_z) or j < len(offen_t):
        jetzt = time.perf_counter() - t0
        stillstand = n < 4   # dort ändert kein Kick etwas
        while i < len(offen_z) and (stillstand or lauf.bewertet >= offen_z[i][1] or lauf.kicks >= offen_z[i][1]):
            wz[offen_z[i][0]] = lauf.beste
            i += 1
        while j < len(offen_t) and (stillstand or jetzt >= offen_t[j][1]):
            wt[offen_t[j][0]] = lauf.beste
            j += 1
        if i < len(offen_z) or j < len(offen_t):
            lauf.kick()
    return Marken(wz, wt, tuple(lauf.beste_tour), lauf.beste, lauf.bewertet)


def eine_suche(d, nachbarn, seed: int, zuege: int) -> tuple:
    """Eine Suche mit `zuege` bewerteten Zügen; Rückgabe (Länge, Tour)."""
    m = suche_mit_marken(d, nachbarn, seed * 100 + SUCHE_OFFSET, {"x": zuege})
    return m.laenge, m.tour


def drei_suchen(d, nachbarn, seed: int, zuege: dict) -> dict:
    """Drei Suchen mit neuen Seeds, jede mit einem Drittel der Züge; je Marke zählt die beste der drei."""
    drittel = {name: wert / 3 for name, wert in zuege.items()}
    laeufe = [suche_mit_marken(d, nachbarn, seed * 100 + o, drittel) for o in DREI_OFFSETS]
    return {name: min(m.nach_zuegen[name] for m in laeufe) for name in zuege}


@dataclass(frozen=True)
class Optimum:
    wert: int | None
    tour: tuple | None
    bewiesen: bool


def optimum(d, start_tour, zeitlimit: float) -> Optimum:
    """Kürzeste Rundreise über ALLE Kanten (exakt), mit `start_tour` als erster Lösung. Ohne Beweis ist wert None."""
    start = list(start_tour)
    r = L.loese(d, start=(S.laenge(d, start), start), zeitlimit=zeitlimit)
    if not r.bewiesen:
        return Optimum(None, None, False)
    return Optimum(r.wert, tuple(r.tour), True)
