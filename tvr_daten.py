"""Die eingefrorene Messung (data/tvr_messung.json), erzeugt von tools/tvr_make_tables.py."""

import json
from functools import lru_cache
from pathlib import Path

DATEI = Path(__file__).resolve().parent / "data" / "tvr_messung.json"
VOREINSTELLUNGEN = Path(__file__).resolve().parent / "data" / "tvr_voreinstellungen.json"


@lru_cache(maxsize=1)
def lade() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def lade_voreinstellungen() -> dict:
    return json.loads(VOREINSTELLUNGEN.read_text(encoding="utf-8"))


def vorhanden(n: int, guete: str, k: int) -> bool:
    return f"{guete}:{k}" in lade()["groessen"][str(n)]["zellen"]


def zeilen(n: int, guete: str, k: int, familie: str = "alle") -> list:
    """Je Karte der Zelle (n, Güte, k) ein dict; `familie` schränkt auf eine Kartenfamilie ein."""
    daten = lade()
    felder = daten["felder"]
    g = daten["groessen"][str(n)]
    aus = []
    for karte, werte in zip(g["karten"], g["zellen"][f"{guete}:{k}"]):
        fam, seed, bezug, bewiesen_optimal = karte
        if familie != "alle" and fam != familie:
            continue
        z = dict(zip(felder, werte))
        z.update(familie=fam, seed=seed, bezug=bezug, optimum=bool(bewiesen_optimal))
        aus.append(z)
    return aus


def bezug_text(rows: list, kurz: bool = False) -> str:
    """Wie der Bezug dieser Zeilen heißt: „kürzeste Rundreise“ nur, wenn sie auf jeder Karte bewiesen ist. `kurz`: für Sätze, in
    denen die Erklärung zum gemischten Fall zu lang wäre (sie steht dann in der Bildunterschrift)."""
    offen = sum(1 for z in rows if not z["optimum"])
    if offen == 0:
        return "über der kürzesten Rundreise"
    if offen == len(rows):
        return "über der besten bekannten Tour"
    if kurz:
        return "über der besten Rundreise"
    return f"über der kürzesten Rundreise (auf {offen} von {len(rows)} Karten nur über der besten bekannten Tour)"
