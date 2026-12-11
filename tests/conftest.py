"""Gemeinsame Helfer: Importpfad, ein Thread, unabhängige Rechenwege für kleine Karten."""

import itertools
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def laenge_von(d, tour) -> int:
    return sum(d[tour[i]][tour[(i + 1) % len(tour)]] for i in range(len(tour)))


def kantenmenge(tour) -> set:
    return {frozenset((tour[i], tour[(i + 1) % len(tour)])) for i in range(len(tour))}


def alle_rundreisen(n: int):
    """Jede Rundreise genau einmal: Start bei Ort 0, Richtung durch p[0] < p[-1] festgelegt."""
    for p in itertools.permutations(range(1, n)):
        if n < 3 or p[0] < p[-1]:
            yield (0,) + p


def kuerzeste_per_aufzaehlung(d, erlaubt):
    """Länge der kürzesten Rundreise nur über die erlaubten Kanten, durch Aufzählen (None: es gibt keine)."""
    werte = [laenge_von(d, t) for t in alle_rundreisen(len(d)) if kantenmenge(t) <= erlaubt]
    return min(werte, default=None)


def kuerzeste_per_dp(d, erlaubt):
    """Dasselbe per dynamischer Programmierung über Teilmengen (Held-Karp-Algorithmus), nur über erlaubte Kanten."""
    n = len(d)
    gross = 10 ** 12
    nachbarn = [[w for w in range(n) if w != v and frozenset((v, w)) in erlaubt] for v in range(n)]
    tab = {(1, 0): 0}
    for menge in range(1, 1 << n, 2):
        for ende in range(n):
            wert = tab.get((menge, ende))
            if wert is None:
                continue
            for w in nachbarn[ende]:
                if menge >> w & 1:
                    continue
                neu = wert + d[ende][w]
                schluessel = (menge | 1 << w, w)
                if neu < tab.get(schluessel, gross):
                    tab[schluessel] = neu
    voll = (1 << n) - 1
    return min((tab[(voll, e)] + d[e][0] for e in nachbarn[0] if (voll, e) in tab), default=None)
