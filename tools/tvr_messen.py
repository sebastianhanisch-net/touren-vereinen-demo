"""Messung der Demo „Touren vereinen“. Ergebnis: je Karte eine JSON-Zeile in tools/roh/.

Aufruf:  tvr_messen.py <n> <erster Zufalls-Seed> <Karten je Familie> <Datei> [--zellen kurz:10,lang:10] [--max-sekunden S]
         [--ohne-optimum]
Fertige Karten in der Datei werden übersprungen (ein abgebrochener Lauf lässt sich fortsetzen).

VORAB FESTGELEGT (geschrieben vor dem ersten Lauf; Urteilsregel für n = 500 in tools/tvr_regel_gross.md):
* Zelle = (n, Güte der Touren, k). Güte: „abstieg“ (Zufallstour + 2-opt/Or-opt), „kurz“ (ILS mit n Kicks), „lang“ (ILS mit
  5n Kicks); Einstellung der ILS in tvr_union.py (geprüft auf Abstimm-Seeds ab 9000, tools/tvr_abstimmen.py).
* Vereint = kürzeste Rundreise nur auf den Kanten der k Touren (exakt, highspy, Zeitgrenze 60 s). Ohne Beweis zählt die beste
  Einzeltour.
* Gegner „beste Einzeltour“ (= beste von k Neustarts ohne Löser).
* Gegner „eine Suche“: eigener Zufalls-Seed, gleiche Einstellung, abgelesen (a) bei gleicher Zahl bewerteter Züge wie die
  k Läufe zusammen (der Löser ist dann geschenkt) und (b) bei gleicher Zeit wie die k Läufe plus Löser.
* Nur bei n >= 500 und k = 10, bei gleichen Zügen: „drei Suchen“ (je ein Drittel, beste zählt) und „Suche mit
  Quadranten-Nachbarliste“.
* Maß: gepaarte Differenz (Gegner − vereint) in Prozent des Bezugs; positiv = Vereinen besser. Bezug: bei n <= 200 die
  kürzeste Rundreise (exakt bewiesen, Zeitgrenze 120 s), sonst bzw. ohne Beweis die beste bekannte Tour.
* Für n <= 200 heißt eine Zelle nur dann „gesichert zugunsten des Vereinens“, wenn das Mittel gegen die eine Suche bei
  gleicher Zeit UND bei gleichen Zügen über zwei Standardfehlern liegt und ein zweiter Lauf mit neuen Zufalls-Seeds
  (ab 100500) dasselbe zeigt. Für die Suche entsprechend mit umgekehrtem Vorzeichen.
Zeiten sind Wanduhr eines einzelnen Prozesses mit einem Faden auf einem Rechner, auf dem andere Arbeit lief.
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tvr_basis as B  # noqa: E402
import tvr_nachbarn as N  # noqa: E402
import tvr_suche as S  # noqa: E402
import tvr_union as U  # noqa: E402

ALLE_ZELLEN = tuple(f"{g}:{k}" for g in U.GUETEN for k in (2, 5, 10))
LOESER_ZEIT = 60.0
OPTIMUM_ZEIT = 120.0
ALLES_ZEIT = 60.0


def miss_karte(familie: str, n: int, seed: int, zellen, mit_optimum: bool) -> dict:
    t_start = time.perf_counter()
    orte = B.punkte(familie, n, seed)
    d = B.abstaende(orte)
    nb = N.naechste(d)
    gross = n >= 500

    brauche = {}
    for z in zellen:
        g, k = z.split(":")
        brauche[g] = max(brauche.get(g, 0), int(k))
    touren = {g: U.zutaten(d, nb, g, seed, k) for g, k in brauche.items()}
    for g in touren:
        for t in touren[g]:
            assert S.laenge(d, list(t.tour)) == t.laenge and sorted(t.tour) == list(range(n))

    vereint = {}
    zuege, zeit = {}, {}
    for z in zellen:
        g, k = z.split(":")
        teil = touren[g][: int(k)]
        v = U.vereinen(d, [t.tour for t in teil], zeitlimit=LOESER_ZEIT)
        assert U.pruefe_vereint(d, [t.tour for t in teil], v) == [], (familie, n, seed, z)
        vereint[z] = v
        zuege[z] = sum(t.bewertet for t in teil)
        zeit[z] = sum(t.zeit for t in teil) + v.zeit

    lang = U.suche_mit_marken(d, nb, seed * 100 + U.SUCHE_OFFSET, zuege, zeit)
    assert S.laenge(d, list(lang.tour)) == lang.laenge

    staerker = [z for z in zellen if gross and z.endswith(":10")]
    drei, quad = {}, {}
    quad_tour = None
    if staerker:
        budgets = {z: zuege[z] for z in staerker}
        drei = U.drei_suchen(d, nb, seed, budgets)
        m = U.suche_mit_marken(d, N.quadranten(orte, d), seed * 100 + U.SUCHE_OFFSET, budgets)
        quad = m.nach_zuegen
        quad_tour = m.tour

    # Bezug: beste gefundene Tour, dazu einmal alles Gute vereinen; bis n = 200 die bewiesene kürzeste
    kandidaten = [(v.wert, v.tour) for v in vereint.values()] + [(lang.laenge, lang.tour)]
    kandidaten += [(t.laenge, t.tour) for liste in touren.values() for t in liste]
    if quad_tour is not None:
        kandidaten.append((S.laenge(d, list(quad_tour)), quad_tour))
    bk, bk_tour = min(kandidaten, key=lambda x: x[0])
    gute = [bk_tour, lang.tour] + [v.tour for v in vereint.values()] + ([quad_tour] if quad_tour is not None else [])
    alles = U.vereinen(d, gute, zeitlimit=ALLES_ZEIT)
    if alles.wert < bk:
        bk, bk_tour = alles.wert, alles.tour

    opt, opt_tour, t_opt = None, None, 0.0
    if n <= 200 and mit_optimum:
        t0 = time.perf_counter()
        o = U.optimum(d, bk_tour, OPTIMUM_ZEIT)
        t_opt = time.perf_counter() - t0
        if o.bewiesen:
            assert o.wert <= bk and S.laenge(d, list(o.tour)) == o.wert
            opt, opt_tour = o.wert, o.tour
    # Von den drei kurzen Suchen sind nur die Längen bekannt. Ist eine davon die kürzeste (nur bei n >= 500 möglich), dann ist der
    # Bezug etwas kürzer als `bk_tour`, und `ref_dabei` zählt die Kanten von `bk_tour`. Bei n >= 500 wird `ref_dabei` nicht benutzt.
    drei_und_quad = list(drei.values()) + list(quad.values())
    bk = min([bk] + drei_und_quad + list(lang.nach_zuegen.values()) + list(lang.nach_zeit.values()))
    bezug = opt if opt is not None else bk
    ref_kanten = U.kanten(opt_tour if opt_tour is not None else bk_tour)

    zeile = {"n": n, "familie": familie, "seed": seed, "opt": opt, "bezug": bezug, "zellen": {}}
    for z in zellen:
        g, k = z.split(":")
        v = vereint[z]
        union = set()
        for t in touren[g][: int(k)]:
            union |= U.kanten(t.tour)
        eintrag = {
            "vereint": v.wert, "bewiesen": v.bewiesen, "kanten": v.kanten, "in_allen": v.in_allen,
            "beste_einzel": v.beste_einzel, "ref_dabei": len(ref_kanten & union), "zuege": zuege[z],
            "suche_zuege": lang.nach_zuegen[z], "suche_zeit": lang.nach_zeit[z],
            "s_touren": round(zeit[z] - v.zeit, 3), "s_loeser": round(v.zeit, 3),
        }
        if z in drei:
            eintrag["drei_zuege"] = drei[z]
            eintrag["quad_zuege"] = quad[z]
        zeile["zellen"][z] = eintrag
    zeile["sek"] = round(time.perf_counter() - t_start, 2)
    zeile["sek_optimum"] = round(t_opt, 2)
    return zeile


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("n", type=int)
    p.add_argument("seed0", type=int)
    p.add_argument("je_familie", type=int)
    p.add_argument("datei")
    p.add_argument("--zellen", default=",".join(ALLE_ZELLEN))
    p.add_argument("--max-sekunden", type=float, default=1e9)
    p.add_argument("--ohne-optimum", action="store_true")
    a = p.parse_args()
    zellen = a.zellen.split(",")
    datei = Path(a.datei)
    datei.parent.mkdir(parents=True, exist_ok=True)
    fertig = set()
    if datei.exists():
        for zeile in datei.read_text(encoding="utf-8").splitlines():
            if zeile.strip():
                z = json.loads(zeile)
                fertig.add((z["seed"], z["familie"]))
    start = time.perf_counter()
    zahl = 0
    # Reihenfolge: Seed für Seed über alle Familien, damit jeder Zwischenstand ausgewogen ist
    for i in range(a.je_familie):
        seed = a.seed0 + i
        offen = [f for f in B.FAMILIEN if (seed, f) not in fertig]
        if offen and time.perf_counter() - start > a.max_sekunden:
            print(f"Zeitgrenze erreicht vor Block {i}", flush=True)
            break
        for familie in offen:
            z = miss_karte(familie, a.n, seed, zellen, not a.ohne_optimum)
            with open(datei, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(z) + "\n")
            zahl += 1
            c = z["zellen"][zellen[-1]]
            b = z["bezug"]
            print(f"n={a.n} {familie:<11} {seed} {z['sek']:6.1f} s (Optimum {z['sek_optimum']:5.1f} s, {'ja' if z['opt'] else 'nein'}) "
                  f"| {zellen[-1]}: vereint {100 * (c['vereint'] / b - 1):.3f} %, Suche/Züge {100 * (c['suche_zuege'] / b - 1):.3f} %, "
                  f"Suche/Zeit {100 * (c['suche_zeit'] / b - 1):.3f} % | bewiesen {c['bewiesen']}", flush=True)
    print(f"FERTIG: {zahl} neue Karten in {time.perf_counter() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
