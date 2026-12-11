"""Baut data/tvr_messung.json aus den Rohdaten in tools/roh/ (erzeugt von tvr_messen.py).

Aufruf:  tvr_make_tables.py            JSON neu schreiben
         tvr_make_tables.py --check    JSON gegen die Rohdaten prüfen und einige Karten neu rechnen
         tvr_make_tables.py --bericht  alle Tabellen der Messung als Text (die Quelle der Zahlen in der README)
Zeiten stehen nur in den Rohdaten, nicht in der JSON.
"""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))

import tvr_basis as B  # noqa: E402
import tvr_daten as D  # noqa: E402
import tvr_evaluation as E  # noqa: E402

FELDER = ("vereint", "beste_einzel", "suche_zeit", "suche_zuege", "kanten", "in_allen", "ref_dabei", "bewiesen", "drei_zuege",
          "quad_zuege")
GROESSEN = (100, 200, 500)


def lies(datei: Path) -> list:
    return [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines() if z.strip()]


def vollstaendige_bloecke(zeilen: list) -> list:
    """Nur Seeds, für die alle Familien gemessen sind, in fester Reihenfolge."""
    je_seed = {}
    for z in zeilen:
        je_seed.setdefault(z["seed"], {})[z["familie"]] = z
    return [je_seed[s][f] for s in sorted(je_seed) if len(je_seed[s]) == len(B.FAMILIEN) for f in B.FAMILIEN]


def baue() -> dict:
    daten = {"felder": list(FELDER), "groessen": {}}
    for n in GROESSEN:
        zeilen = vollstaendige_bloecke(lies(HIER / "roh" / f"n{n}.jsonl"))
        zellen = list(zeilen[0]["zellen"])
        karten = [[z["familie"], z["seed"], z["bezug"], int(z["opt"] is not None)] for z in zeilen]
        daten["groessen"][str(n)] = {
            "karten": karten,
            "zellen": {c: [[int(z["zellen"][c][f]) if f in z["zellen"][c] else None for f in FELDER] for z in zeilen] for c in zellen},
        }
    return daten


def als_text(daten: dict) -> str:
    return json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n"


def stichprobe() -> tuple:
    """Rechnet die plattformfesten Werte weniger Karten neu (n = 100: alle Zellen, n = 500: eine kurze Zelle)."""
    import tvr_nachbarn as N
    import tvr_union as U

    pruefungen, fehler = 0, []
    plan = [(100, 0, ("abstieg:2", "abstieg:10", "kurz:5", "lang:10")), (100, 7, ("abstieg:5", "kurz:10")),
            (200, 3, ("kurz:10",)), (500, 0, ("kurz:2",))]
    daten = D.lade()
    for n, index, zellen in plan:
        familie, seed = daten["groessen"][str(n)]["karten"][index][:2]
        d = B.abstaende(B.punkte(familie, n, seed))
        nb = N.naechste(d)
        for c in zellen:
            guete, k = c.split(":")
            soll = D.zeilen(n, guete, int(k))[index]
            touren = U.zutaten(d, nb, guete, seed, int(k))
            v = U.vereinen(d, [t.tour for t in touren], zeitlimit=120.0)
            budget = sum(t.bewertet for t in touren)
            suche = U.suche_mit_marken(d, nb, seed * 100 + U.SUCHE_OFFSET, {"x": budget}).nach_zuegen["x"]
            ist = {"vereint": v.wert, "beste_einzel": v.beste_einzel, "kanten": v.kanten, "in_allen": v.in_allen, "suche_zuege": suche}
            for name, wert in ist.items():
                pruefungen += 1
                if wert != soll[name]:
                    fehler.append(f"n={n} {familie} {seed} {c} {name}: {soll[name]} gegen {wert}")
    return pruefungen, fehler


def bericht() -> None:
    namen = {"einzel": "beste Einzeltour", "zeit": "eine Suche, gleiche Zeit", "zuege": "eine Suche, gleiche Züge",
             "drei": "drei Suchen, gleiche Züge", "quad": "Quadranten-Liste, gleiche Züge"}
    felder = {"einzel": "beste_einzel", "zeit": "suche_zeit", "zuege": "suche_zuege", "drei": "drei_zuege", "quad": "quad_zuege"}
    daten = D.lade()
    for n in GROESSEN:
        g = daten["groessen"][str(n)]
        offen = sum(1 for k in g["karten"] if not k[3])
        roh = vollstaendige_bloecke(lies(HIER / "roh" / f"n{n}.jsonl"))
        print(f"\n=================== n = {n}: {len(g['karten'])} Karten, Zufalls-Seeds {g['karten'][0][1]} bis {g['karten'][-1][1]}, "
              f"ohne bewiesenes Optimum: {offen}")
        for c in g["zellen"]:
            guete, k = c.split(":")
            rows = D.zeilen(n, guete, int(k))
            s_t = sorted(z["zellen"][c]["s_touren"] for z in roh)
            s_l = sorted(z["zellen"][c]["s_loeser"] for z in roh)
            print(f"\n--- {c}: Löser nicht fertig auf {sum(1 for z in rows if not z['bewiesen'])} von {len(rows)}; "
                  f"Sekunden Touren Median {s_t[len(s_t) // 2]:.2f}, Löser Median {s_l[len(s_l) // 2]:.2f}, größte {s_l[-1]:.2f}")
            a = E.abdeckung(rows, n)
            print(f"    Kanten je Ort {a.kanten_je_ort:.2f}, Kanten der Bezugstour dabei {a.anteil:.2f} %, ganz dabei {a.ganz}/{a.m}")
            gleich_ohne = sum(1 for z in rows if z["vereint"] == z["bezug"] and z["ref_dabei"] < n)
            ganz_aber_laenger = sum(1 for z in rows if z["ref_dabei"] == n and z["vereint"] != z["bezug"] and z["bewiesen"])
            print(f"    Bezugstour ganz dabei, aber vereint länger: {ganz_aber_laenger}; vereint = Bezugslänge ohne Bezugstour: {gleich_ohne}")
            for name, feld in (("vereint", "vereint"), ("beste Einzeltour", "beste_einzel"), ("Suche Zeit", "suche_zeit"),
                               ("Suche Züge", "suche_zuege"), ("drei", "drei_zuege"), ("quad", "quad_zuege")):
                if rows[0][feld] is None:
                    continue
                t = E.tail(rows, feld)
                print(f"    Lücke {name:<17} Mittel {t.mittel:.3f} %  größte {t.groesste:.3f} %  über 0,5 % auf {t.ueber_halb}")
            for gegner, feld in felder.items():
                if rows[0][feld] is None:
                    continue
                v = E.vergleich(rows, feld)
                print(f"    gegen {namen[gegner]:<31} Median {v.median:+.3f}  Mittel {v.mittel:+.3f} ± {v.se:.3f}  "
                      f"kürzer/gleich/länger {v.kuerzer}/{v.gleich}/{v.laenger}  p {E.vorzeichentest(v.kuerzer, v.laenger):.2g}  -> {v.lage}")
            z = E.zerlegung(rows)
            neu = E.vergleich([{**r, "vereint": r["beste_einzel"]} for r in rows], "suche_zeit")
            print(f"    Zerlegung (gleiche Zeit): Neustarten {z.neustarten:+.3f}, Vereinen {z.vereinen:+.3f}; beste von k kürzer als die Suche "
                  f"{neu.kuerzer}, gleich {neu.gleich}, länger {neu.laenger}, Mittel {neu.mittel:+.3f} ± {neu.se:.3f}")
            both = sum(1 for r in rows if r["vereint"] == r["bezug"] and r["suche_zeit"] == r["bezug"])
            kuerzer_als_zutat = sum(1 for r in rows if r["vereint"] < r["beste_einzel"])
            laenger_als_zutat = sum(1 for r in rows if r["vereint"] > r["beste_einzel"])
            print(f"    beide am Bezug: {both}; vereint strikt kürzer als beste Einzeltour: {kuerzer_als_zutat}; länger: {laenger_als_zutat}")
        for familie in B.FAMILIEN:
            for c in (("lang:10", "kurz:10", "abstieg:10", "abstieg:5") if n < 500 else ("lang:10", "kurz:10")):
                guete, k = c.split(":")
                rows = D.zeilen(n, guete, int(k), familie)
                v, w = E.vergleich(rows, "suche_zeit"), E.vergleich(rows, "suche_zuege")
                print(f"  Familie {familie:<11} {c:<10} Zeit: Median {v.median:+.3f} Mittel {v.mittel:+.3f} ± {v.se:.3f} "
                      f"{v.kuerzer}/{v.gleich}/{v.laenger} | Züge: Median {w.median:+.3f} Mittel {w.mittel:+.3f} ± {w.se:.3f} "
                      f"{w.kuerzer}/{w.gleich}/{w.laenger} | vereint Lücke {E.tail(rows, 'vereint').mittel:.3f} % Suche {E.tail(rows, 'suche_zeit').mittel:.3f} %")

    rows = D.zeilen(500, "lang", 10)
    zeit, zuege = E.vergleich(rows, "suche_zeit"), E.vergleich(rows, "suche_zuege")
    if zeit.mittel > 2 * zeit.se and zuege.mittel > 2 * zuege.se:
        urteil = "A gesichert"
    elif zeit.mittel < -2 * zeit.se:
        urteil = "D Suche"
    elif zeit.kuerzer > zeit.laenger and E.vorzeichentest(zeit.kuerzer, zeit.laenger) < 0.01:
        urteil = "B meist"
    else:
        urteil = "C offen"
    print(f"\nURTEIL nach tools/tvr_regel_gross.md ({len(rows)} Karten): {urteil}")
    for name in ("drei_zuege", "quad_zuege"):
        v = E.vergleich(rows, name)
        print(f"  {name}: Mittel {v.mittel:+.3f} ± {v.se:.3f}; über 2 SE: {v.mittel > 2 * v.se}; unter der Hälfte von {zuege.mittel:.3f}: {v.mittel < zuege.mittel / 2}")


def regel_klein(dateien: list) -> None:
    """Vorab festgelegte Regel für n <= 200 (Kopf von tvr_messen.py), erster Schritt: Welche Zelle liegt gegen die eine Suche bei
    gleicher Zeit UND bei gleichen Zügen um mehr als zwei Standardfehler auf derselben Seite?"""
    for datei in dateien:
        zeilen = vollstaendige_bloecke(lies(Path(datei)))
        print(f"\n{datei}: n = {zeilen[0]['n']}, {len(zeilen)} Karten, Zufalls-Seeds {zeilen[0]['seed']} bis {zeilen[-1]['seed']}")
        for c in zeilen[0]["zellen"]:
            rows = [{**z["zellen"][c], "bezug": z["bezug"]} for z in zeilen]
            zeit, zuege = E.vergleich(rows, "suche_zeit"), E.vergleich(rows, "suche_zuege")
            marke = zeit.lage if zeit.lage == zuege.lage and zeit.lage != "offen" else "nicht gesichert"
            print(f"  {c:<11} Zeit {zeit.mittel:+.3f} ± {zeit.se:.3f} ({zeit.kuerzer}/{zeit.gleich}/{zeit.laenger})  "
                  f"Züge {zuege.mittel:+.3f} ± {zuege.se:.3f} ({zuege.kuerzer}/{zuege.gleich}/{zuege.laenger})  -> {marke}")


def main() -> int:
    if "--regel-klein" in sys.argv:
        regel_klein(sys.argv[sys.argv.index("--regel-klein") + 1:])
        return 0
    if "--bericht" in sys.argv:
        bericht()
        return 0
    neu = als_text(baue())
    if "--check" in sys.argv:
        alt = D.DATEI.read_text(encoding="utf-8")
        fehler = [] if alt == neu else ["data/tvr_messung.json passt nicht zu den Rohdaten"]
        pruefungen, mehr = stichprobe()
        fehler += mehr
        for f in fehler:
            print(f)
        print(f"GESAMT: {pruefungen + 1} Prüfungen, {len(fehler)} Fehler")
        return 1 if fehler else 0
    D.DATEI.parent.mkdir(exist_ok=True)
    D.DATEI.write_text(neu, encoding="utf-8", newline="\n")
    print(f"geschrieben: {D.DATEI} ({D.DATEI.stat().st_size} Bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
