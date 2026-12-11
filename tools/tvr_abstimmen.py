"""Abstimmung der Suche (Iterated Local Search) auf Abstimm-Karten, getrennt von den Mess-Karten.

VORAB FESTGELEGT (vor dem Lauf geschrieben):
* Karten: je Familie 2, Zufalls-Seeds 9000 und 9001; n = 200 und n = 500. Diese Seeds kommen in keiner Messung vor.
* Geprüft wird die EINE LÄNGERE SUCHE (der Gegner), mit dem Budget an bewerteten Zügen von zehn „langen“ Läufen.
* Einstellungen (Stücklänge des Kicks, Annahmeschwelle): (100, 0,1 %) aus der Vormessung, dazu (30, 0,1 %), (300, 0,1 %),
  (100, 0), (30, 0), (100, 0,3 %).
* Maß: Länge in Prozent über der kürzesten Tour, die irgendeine Einstellung auf dieser Karte fand.
* Regel: Es bleibt bei (100, 0,1 %), außer eine andere Einstellung ist bei n = 500 im gepaarten Vergleich um mehr als zwei
  Standardfehler besser. Dann wird sie übernommen, und zwar für Zutaten UND Gegner.
Aufruf: tvr_abstimmen.py   (Ausgabe nach tools/roh/abstimmen.txt)
"""

import math
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))

import tvr_basis as B  # noqa: E402
import tvr_nachbarn as N  # noqa: E402
import tvr_suche as S  # noqa: E402
import tvr_union as U  # noqa: E402

EINSTELLUNGEN = ((100, 0.001), (30, 0.001), (300, 0.001), (100, 0.0), (30, 0.0), (100, 0.003))
SEEDS = (9000, 9001)


def main() -> None:
    aus = open(HIER / "roh" / "abstimmen.txt", "w", encoding="utf-8", newline="\n")

    def sage(text):
        print(text, flush=True)
        aus.write(text + "\n")
        aus.flush()

    for n in (200, 500):
        luecken = {e: [] for e in EINSTELLUNGEN}
        for seed in SEEDS:
            for familie in B.FAMILIEN:
                d = B.abstaende(B.punkte(familie, n, seed))
                nb = N.naechste(d)
                budget = 10 * U.zutat(d, nb, "lang", U.tour_seed(seed, "lang", 0)).bewertet
                werte = {}
                for seg, schwelle in EINSTELLUNGEN:
                    werte[(seg, schwelle)] = S.ils(d, zuege=budget, nachbarn=nb, seed=seed * 100 + 99, schwelle=schwelle,
                                                   segment_max=seg).laenge
                beste = min(werte.values())
                for e, w in werte.items():
                    luecken[e].append(100 * (w / beste - 1))
                sage(f"n={n} {familie:<11} {seed} Budget {budget} | " + " ".join(f"{e[0]}/{e[1]}: {100 * (w / beste - 1):.3f}" for e, w in werte.items()))
        basis = luecken[EINSTELLUNGEN[0]]
        sage(f"\nn={n}, {len(basis)} Karten: mittlere Lücke je Einstellung und gepaarter Unterschied zu (100, 0.001) (negativ = besser)")
        for e in EINSTELLUNGEN:
            diff = [a - b for a, b in zip(luecken[e], basis)]
            m = sum(diff) / len(diff)
            se = math.sqrt(sum((x - m) ** 2 for x in diff) / (len(diff) - 1) / len(diff))
            urteil = "besser um mehr als 2 SE" if m < -2 * se else ""
            sage(f"  {str(e):<12} Mittel {sum(luecken[e]) / len(diff):.3f} %  Unterschied {m:+.3f} ± {se:.3f} {urteil}")
        sage("")


if __name__ == "__main__":
    main()
