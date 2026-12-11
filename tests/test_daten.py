"""Die eingefrorene Messung: Vollständigkeit, Zusammenhänge, die immer gelten müssen, und einige Karten neu gerechnet.

Neu gerechnet werden nur plattformfeste Größen: Längen (die kürzeste auf einer Kantenmenge ist als Zahl eindeutig), Kantenzahlen
und die Suche mit gleich vielen bewerteten Zügen. Was an der Uhr hängt (gleiche Zeit), wird nicht nachgerechnet."""

import sys
from pathlib import Path

import pytest

import tvr_basis as B
import tvr_constants as C
import tvr_daten as D
import tvr_evaluation as ev
import tvr_nachbarn as N
import tvr_union as U

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import tvr_make_tables as T  # noqa: E402

ZELLEN = [(n, g, k) for n in C.MESS_N for g in C.GUETEN for k in C.MESS_K if not (n == 500 and g == "abstieg")]


def test_json_passt_zu_den_rohdaten():
    assert D.DATEI.read_text(encoding="utf-8") == T.als_text(T.baue())


def test_bezug_text_sagt_kuerzeste_nur_mit_beweis():
    bewiesen, offen = {"optimum": True}, {"optimum": False}
    assert D.bezug_text([bewiesen] * 3) == D.bezug_text([bewiesen] * 3, kurz=True) == "über der kürzesten Rundreise"
    assert D.bezug_text([offen] * 3) == D.bezug_text([offen] * 3, kurz=True) == "über der besten bekannten Tour"
    assert "auf 1 von 3 Karten" in D.bezug_text([bewiesen, bewiesen, offen])
    assert D.bezug_text([bewiesen, offen], kurz=True) == "über der besten Rundreise"


def test_genau_die_erwarteten_zellen():
    assert [(n, g, k) for n in C.MESS_N for g in C.GUETEN for k in C.MESS_K if D.vorhanden(n, g, k)] == ZELLEN


@pytest.mark.parametrize("n, guete, k", ZELLEN)
def test_was_immer_gelten_muss(n, guete, k):
    rows = D.zeilen(n, guete, k)
    je_familie = {f: sum(1 for z in rows if z["familie"] == f) for f in C.FAMILIEN}
    assert len(set(je_familie.values())) == 1 and len(rows) >= (60 if n < 500 else 100)
    assert len({(z["familie"], z["seed"]) for z in rows}) == len(rows)
    assert all(z["seed"] >= B.SERIEN_SEED_AB for z in rows)             # nie die Abstimm-Karten
    for z in rows:
        assert z["vereint"] <= z["beste_einzel"]                        # eingebaut
        for feld in ("vereint", "beste_einzel", "suche_zeit", "suche_zuege"):
            assert z[feld] >= z["bezug"]                                # nichts ist kürzer als der Bezug
        assert n <= z["kanten"] <= k * n and 0 <= z["in_allen"] <= n and 0 <= z["ref_dabei"] <= n
        if z["ref_dabei"] == n and z["bewiesen"] and z["optimum"]:
            assert z["vereint"] == z["bezug"]                           # kürzeste Tour dabei: vereint hat ihre Länge
        if not z["bewiesen"]:
            assert z["vereint"] == z["beste_einzel"]
        staerker = n == 500 and k == 10
        assert (z["drei_zuege"] is not None) == staerker == (z["quad_zuege"] is not None)
        if staerker:
            assert z["drei_zuege"] >= z["bezug"] and z["quad_zuege"] >= z["bezug"]
    if n == 500:
        assert not any(z["optimum"] for z in rows)                      # dort gibt es keinen Beweis: nie „Optimum“ sagen


@pytest.mark.parametrize("n, guete, k", ZELLEN)
def test_jeder_verdikttext_passt_zu_seinen_zaehlungen(n, guete, k):
    """Die Verdikte entscheiden nach dem Mittel, nennen aber Zählungen. Für jede Auswahl der App müssen beide in dieselbe Richtung
    zeigen: „Die Suche ist auf x Karten kürzer“ nur, wenn sie öfter kürzer als länger ist."""
    familien = ("alle",) + (C.FAMILIEN if n == 200 else ())
    for familie in familien:
        rows = D.zeilen(n, guete, k, familie)
        for gegner in C.GEGNER:
            feld = C.GEGNER_FELD[gegner]
            if gegner == "einzel" or rows[0][feld] is None or (familie != "alle" and gegner != "zeit"):
                continue
            v = ev.vergleich(rows, feld)
            if v.lage == "gegner":
                assert v.laenger > v.kuerzer, (familie, gegner, v)


@pytest.mark.parametrize("n, index, zelle", [(100, 0, "abstieg:2"), (100, 0, "lang:10"), (100, 7, "abstieg:5"), (100, 13, "kurz:10"),
                                             (200, 3, "kurz:5"), (500, 0, "kurz:2")])
def test_karte_neu_gerechnet(n, index, zelle):
    guete, k = zelle.split(":")
    soll = D.zeilen(n, guete, int(k))[index]
    d = B.abstaende(B.punkte(soll["familie"], n, soll["seed"]))
    nb = N.naechste(d)
    touren = U.zutaten(d, nb, guete, soll["seed"], int(k))
    v = U.vereinen(d, [t.tour for t in touren], zeitlimit=120.0)
    assert (v.beste_einzel, v.kanten, v.in_allen) == (soll["beste_einzel"], soll["kanten"], soll["in_allen"])
    assert v.bewiesen and v.wert == soll["vereint"]
    suche = U.suche_mit_marken(d, nb, soll["seed"] * 100 + U.SUCHE_OFFSET, {"x": sum(t.bewertet for t in touren)})
    assert suche.nach_zuegen["x"] == soll["suche_zuege"]
