"""Wählt die Zufalls-Seeds der Presets und der Live-Karten und friert die Zählungen dazu ein (data/tvr_voreinstellungen.json).

WAHLREGELN, VOR DEM LAUF FESTGELEGT. Grundsatz: die Karte mit dem beschriebenen Ausgang, deren Wert dem Median am nächsten ist
(bei Gleichstand der kleinere Seed). Familie „gleichverteilt“, wenn nichts anderes dasteht.
  p1 „Zehn Touren, 200 Orte“   n 200, kurz, k 10, Seeds 1 bis 30. Gewinn = (beste Einzeltour − vereint) in % der besten
                               Einzeltour. Unter den Karten mit Gewinn > 0: nächst am Median aller 30.
  p2 „Kein Gewinn“             n 100, lang, k 5, Seeds 1 bis 30. Der kleinste Seed, bei dem vereint = beste Einzeltour.
  p3 „Zehn schlechte Touren“   n 100, abstieg, k 10, Seeds 1 bis 30. Wie p1.
  p4 „Enge Haufen“             n 200, enge Haufen, kurz, k 10, Seeds 1 bis 30. Wie p1.
  e2 (Experiment 2)            n 100, kurz, k 2, Seeds 1 bis 40, kürzeste Rundreise bewiesen. Fälle: alle Kanten dabei /
                               Kanten fehlen, trotzdem gleich lang / Kanten fehlen und länger. Unter „länger“: Abstand zur
                               kürzesten nächst am Median dieser Gruppe.
  e4 (Experiment 4, Karte)     n 100, abstieg, k 2, Seeds 1 bis 40, Gegner eine Suche mit gleich vielen bewerteten Zügen.
                               Unter den Karten, auf denen die Suche kürzer ist als vereint: Abstand von vereint zur
                               kürzesten Rundreise nächst am Median dieser Gruppe.
Aufruf: tvr_voreinstellungen.py [--check]
"""

import json
import os
import sys
from pathlib import Path
from statistics import median

os.environ.setdefault("OMP_NUM_THREADS", "1")
HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))

import tvr_basis as B  # noqa: E402
import tvr_daten as D  # noqa: E402
import tvr_nachbarn as N  # noqa: E402
import tvr_union as U  # noqa: E402

ZEIT = 60.0


def karte(familie, n, seed, guete, k):
    d = B.abstaende(B.punkte(familie, n, seed))
    nb = N.naechste(d)
    touren = U.zutaten(d, nb, guete, seed, k)
    return d, nb, touren, U.vereinen(d, [t.tour for t in touren], zeitlimit=ZEIT)


def gewinn_wahl(familie, n, guete, k, seeds=range(1, 31)):
    zeilen = []
    for seed in seeds:
        _, _, _, v = karte(familie, n, seed, guete, k)
        zeilen.append((seed, 100 * (v.beste_einzel - v.wert) / v.beste_einzel, v.bewiesen, v.kanten, v.in_allen))
    med = median(z[1] for z in zeilen)
    kandidaten = [z for z in zeilen if z[1] > 0 and z[2]]
    w = min(kandidaten, key=lambda z: (abs(z[1] - med), z[0]))
    return {"seed": w[0], "gewinn": round(w[1], 4), "kanten": w[3], "in_allen": w[4], "karten": len(zeilen),
            "kuerzer": sum(z[1] > 0 for z in zeilen), "gleich": sum(z[1] == 0 for z in zeilen),
            "nicht_bewiesen": sum(not z[2] for z in zeilen), "median": round(med, 4)}


def kein_gewinn(familie="gleich", n=100, guete="lang", k=5, seeds=range(1, 31)):
    treffer, gleich = None, 0
    for seed in seeds:
        _, _, _, v = karte(familie, n, seed, guete, k)
        if v.bewiesen and v.wert == v.beste_einzel:
            gleich += 1
            treffer = treffer or (seed, v)
    return {"seed": treffer[0], "karten": len(seeds), "gleich": gleich, "kanten": treffer[1].kanten, "in_allen": treffer[1].in_allen}


def e2_wahl(seeds=range(1, 41)):
    faelle = {"alle_dabei": [], "gleich_lang": [], "laenger": [], "offen": []}
    for seed in seeds:
        d, _, touren, v = karte("gleich", 100, seed, "kurz", 2)
        o = U.optimum(d, v.tour, ZEIT)
        if not (o.bewiesen and v.bewiesen):
            faelle["offen"].append((seed,))
            continue
        union = U.kanten(touren[0].tour) | U.kanten(touren[1].tour)
        fehlen = len(U.kanten(o.tour) - union)
        ueber = 100 * (v.wert - o.wert) / o.wert
        fall = "alle_dabei" if fehlen == 0 else ("gleich_lang" if v.wert == o.wert else "laenger")
        faelle[fall].append((seed, ueber, fehlen, len(union)))
    med = median(z[1] for z in faelle["laenger"])
    w = min(faelle["laenger"], key=lambda z: (abs(z[1] - med), z[0]))
    return {"seed": w[0], "ueber": round(w[1], 4), "fehlen": w[2], "kanten": w[3], "karten": len(seeds), "median_laenger": round(med, 4),
            **{k: len(v) for k, v in faelle.items()}}


def e4_wahl(seeds=range(1, 41)):
    zeilen = []
    for seed in seeds:
        d, nb, touren, v = karte("gleich", 100, seed, "abstieg", 2)
        s_wert, s_tour = U.eine_suche(d, nb, seed, sum(t.bewertet for t in touren))
        o = U.optimum(d, s_tour if s_wert < v.wert else v.tour, ZEIT)
        if not (o.bewiesen and v.bewiesen):
            continue
        zeilen.append((seed, 100 * (v.wert - o.wert) / o.wert, 100 * (s_wert - o.wert) / o.wert, s_wert, v.wert,
                       100 * (v.beste_einzel - o.wert) / o.wert))
    kurz = [z for z in zeilen if z[3] < z[4]]
    med = median(z[1] for z in kurz)
    w = min(kurz, key=lambda z: (abs(z[1] - med), z[0]))
    return {"seed": w[0], "zutat": round(w[5], 4), "vereint": round(w[1], 4), "suche": round(w[2], 4), "karten": len(zeilen),
            "suche_kuerzer": len(kurz), "gleich": sum(z[3] == z[4] for z in zeilen), "suche_laenger": sum(z[3] > z[4] for z in zeilen)}


def berechne() -> dict:
    aus = {}
    for name, f in (("p1", lambda: gewinn_wahl("gleich", 200, "kurz", 10)), ("p2", kein_gewinn),
                    ("p3", lambda: gewinn_wahl("gleich", 100, "abstieg", 10)), ("p4", lambda: gewinn_wahl("cluster_eng", 200, "kurz", 10)),
                    ("e2", e2_wahl), ("e4", e4_wahl)):
        aus[name] = f()
        print(name, aus[name], flush=True)
    return aus


if __name__ == "__main__":
    neu = berechne()
    if "--check" in sys.argv:
        alt = json.loads(D.VOREINSTELLUNGEN.read_text(encoding="utf-8"))
        fehler = [k for k in neu if neu[k] != alt.get(k)]
        print(f"GESAMT: {len(neu)} Prüfungen, {len(fehler)} Fehler {fehler}")
        sys.exit(1 if fehler else 0)
    D.VOREINSTELLUNGEN.parent.mkdir(exist_ok=True)
    D.VOREINSTELLUNGEN.write_text(json.dumps(neu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("geschrieben:", D.VOREINSTELLUNGEN)
