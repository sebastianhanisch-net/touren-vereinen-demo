"""Die Ergebniszahlen aus README und App, nachgerechnet aus der eingefrorenen Messung mit denselben Funktionen wie in der App.

Die Messung selbst (Rohdaten in tools/roh/) wird in test_daten.py gegen die JSON und an einzelnen Karten neu gerechnet. Zeiten
stehen in keinem Test."""

import json
from pathlib import Path

import pytest

import tvr_beispiel as H
import tvr_constants as C
import tvr_daten as D
import tvr_evaluation as ev
import tvr_union as U

ROH = Path(__file__).resolve().parent.parent / "tools" / "roh"


def _runde(v: ev.Vergleich):
    return (round(v.median, 3), round(v.mittel, 3), round(v.se, 3), v.kuerzer, v.gleich, v.laenger)


def _zellen():
    return [(n, g, k) for n in C.MESS_N for g in C.GUETEN for k in C.MESS_K if D.vorhanden(n, g, k)]


# ---------------------------------------------------------------- Umfang
def test_umfang_der_messung():
    assert [len(D.zeilen(n, "lang", 10)) for n in C.MESS_N] == [60, 60, 200]
    assert [sum(z["optimum"] for z in D.zeilen(n, "lang", 10)) for n in C.MESS_N] == [60, 58, 0]
    assert len(_zellen()) == 24


def test_b1_nie_laenger_als_die_beste_zutat():
    paare = [(z["vereint"], z["beste_einzel"]) for n, g, k in _zellen() for z in D.zeilen(n, g, k)]
    assert len(paare) == 2280 and all(v <= b for v, b in paare)
    assert sum(z["vereint"] < z["beste_einzel"] for z in D.zeilen(500, "lang", 10)) == 198


# ---------------------------------------------------------------- Fast alle Kanten, oft nicht die ganze Tour (200 Orte)
@pytest.mark.parametrize("guete, k, je_ort, anteil, ganz", [
    ("kurz", 2, 1.15, 93.8, 10), ("kurz", 5, 1.33, 98.2, 23), ("kurz", 10, 1.44, 99.4, 39),
    ("lang", 2, 1.10, 96.2, 23), ("lang", 5, 1.21, 98.8, 38), ("lang", 10, 1.27, 99.4, 44),
    ("abstieg", 2, 1.25, 88.1, 0), ("abstieg", 5, 1.60, 96.1, 2), ("abstieg", 10, 1.87, 98.5, 9),
])
def test_b2_abdeckung_bei_200_orten(guete, k, je_ort, anteil, ganz):
    a = ev.abdeckung(D.zeilen(200, guete, k), 200)
    assert a.m == 60 and a.ganz == ganz
    assert a.kanten_je_ort == pytest.approx(je_ort, abs=0.006) and a.anteil == pytest.approx(anteil, abs=0.06)


def test_b2_gleich_lang_geht_auch_ohne_die_bezugstour():
    faelle = [(n, g, k) for n, g, k in _zellen() if n <= 200 for z in D.zeilen(n, g, k)
              if z["optimum"] and z["vereint"] == z["bezug"] and z["ref_dabei"] < n]
    assert len(faelle) == 8
    assert all(z["vereint"] == z["bezug"] for n, g, k in _zellen() if n <= 200 for z in D.zeilen(n, g, k)
               if z["optimum"] and z["bewiesen"] and z["ref_dabei"] == n)


# ---------------------------------------------------------------- 500 Orte, 10 Touren
@pytest.mark.parametrize("guete, feld, soll", [
    ("lang", "suche_zeit", (0.055, 0.190, 0.032, 169, 11, 20)),
    ("lang", "suche_zuege", (0.078, 0.207, 0.032, 174, 11, 15)),
    ("lang", "drei_zuege", (0.068, 0.103, 0.010, 172, 12, 16)),
    ("lang", "quad_zuege", (0.053, 0.186, 0.032, 167, 13, 20)),
    ("kurz", "suche_zeit", (0.065, 0.202, 0.051, 153, 4, 43)),
    ("kurz", "suche_zuege", (0.173, 0.309, 0.051, 176, 1, 23)),
    ("kurz", "drei_zuege", (0.205, 0.269, 0.036, 184, 3, 13)),
    ("kurz", "quad_zuege", (0.141, 0.281, 0.046, 173, 2, 25)),
])
def test_b7_gegner_bei_500_orten(guete, feld, soll):
    ist = _runde(ev.vergleich(D.zeilen(500, guete, 10), feld))
    assert ist[3:] == soll[3:]
    assert ist[:3] == pytest.approx(soll[:3], abs=0.0011)


def test_b7_urteil_nach_der_vorab_festgelegten_regel():
    rows = D.zeilen(500, "lang", 10)
    zeit, zuege = ev.vergleich(rows, "suche_zeit"), ev.vergleich(rows, "suche_zuege")
    assert zeit.lage == zuege.lage == "vereinen"                                   # Ausgang A
    drei, quad = ev.vergleich(rows, "drei_zuege"), ev.vergleich(rows, "quad_zuege")
    assert drei.lage == quad.lage == "vereinen"                                    # der Vorsprung bleibt gegen beide
    assert drei.mittel == pytest.approx(zuege.mittel / 2, rel=0.05)                # ist gegen drei Suchen aber nur etwa halb so groß
    assert drei.mittel < zuege.mittel / 2                                          # Zusatzpflicht der Regel: unter der Hälfte
    assert zuege.mittel / 2 < quad.mittel < zuege.mittel


@pytest.mark.parametrize("guete, k, soll", [
    ("lang", 2, (0.009, 0.141, 0.060, 106, 2, 92)), ("lang", 5, (0.054, 0.181, 0.033, 157, 8, 35)),
    ("kurz", 2, (-0.131, 0.041, 0.126, 72, 0, 128)), ("kurz", 5, (0.012, 0.161, 0.062, 109, 2, 89)),
])
def test_500_orte_mit_weniger_touren(guete, k, soll):
    ist = _runde(ev.vergleich(D.zeilen(500, guete, k), "suche_zeit"))
    assert ist[3:] == soll[3:]
    assert ist[:3] == pytest.approx(soll[:3], abs=0.0011)


def test_b7_je_kartenfamilie():
    mittel, kuerzer = {}, {}
    for f in C.FAMILIEN:
        v = ev.vergleich(D.zeilen(500, "lang", 10, f), "suche_zeit")
        assert v.m == 40 and v.kuerzer > v.laenger
        mittel[f], kuerzer[f] = v.mittel, v.kuerzer
    assert (min(kuerzer.values()), max(kuerzer.values())) == (31, 37)
    assert min(mittel, key=mittel.get) == "gitter" and max(mittel, key=mittel.get) == "netz"
    assert mittel["gitter"] == pytest.approx(0.087, abs=0.001) and mittel["netz"] == pytest.approx(0.309, abs=0.001)
    # Ausnahme, die in der README steht: Gitter mit kurzen Zutaten liegt im Mittel hinten, obwohl öfter kürzer
    v = ev.vergleich(D.zeilen(500, "kurz", 10, "gitter"), "suche_zeit")
    assert v.mittel < 0 < v.median and v.kuerzer > v.laenger


def test_zahlen_der_kernbotschaft_so_wie_sie_dastehen():
    rows = D.zeilen(500, "lang", 10)
    zeit = ev.vergleich(rows, "suche_zeit")
    assert (zeit.kuerzer, zeit.m, ev.zahl(zeit.median)) == (169, 200, "0,06")
    assert (ev.zahl(ev.vergleich(rows, "drei_zuege").mittel), ev.zahl(ev.vergleich(rows, "suche_zuege").mittel)) == ("0,10", "0,21")
    mittel = ev.vergleich(D.zeilen(200, "lang", 10), "suche_zeit")
    assert (mittel.gleich, mittel.kuerzer, mittel.laenger, mittel.m) == (31, 22, 7, 60)
    a = ev.abdeckung(D.zeilen(200, "kurz", 10), 200)
    assert (ev.zahl(a.anteil, 1), a.m - a.ganz, a.m) == ("99,4", 21, 60)


def test_b4_tail():
    rows = D.zeilen(500, "lang", 10)
    suche, vereint = ev.tail(rows, "suche_zeit"), ev.tail(rows, "vereint")
    assert (round(suche.mittel, 2), round(suche.groesste, 2), suche.ueber_halb) == (0.21, 3.67, 16)
    assert (round(vereint.mittel, 2), vereint.ueber_halb) == (0.02, 0)
    assert ev.zahl(vereint.groesste) == "0,29"


def test_b5_neustarten_oder_vereinen():
    rows = D.zeilen(500, "lang", 10)
    z = ev.zerlegung(rows)
    assert (round(z.neustarten, 2), round(z.vereinen, 2)) == (0.04, 0.15)
    neu = ev.vergleich([{**r, "vereint": r["beste_einzel"]} for r in rows], "suche_zeit")
    assert (neu.kuerzer, neu.gleich, neu.laenger) == (60, 6, 134)
    assert neu.lage == "offen"                                                       # die Neustarts allein: nicht gesichert


def test_loeser_nicht_fertig():
    offen = {(g, k): sum(not z["bewiesen"] for z in D.zeilen(500, g, k)) for g in ("kurz", "lang") for k in C.MESS_K}
    assert offen == {("kurz", 2): 0, ("kurz", 5): 1, ("kurz", 10): 6, ("lang", 2): 0, ("lang", 5): 0, ("lang", 10): 0}
    assert all(z["bewiesen"] for n, g, k in _zellen() if n <= 200 for z in D.zeilen(n, g, k))


# ---------------------------------------------------------------- 100 und 200 Orte: vorab festgelegte Regel mit Bestätigungslauf
def _lauf_roh(datei: str):
    """{(n, Güte, k): Seite} aus einer Rohdatei: Seite nur, wenn gleiche Zeit UND gleiche Züge dieselbe Seite zeigen."""
    zeilen = [json.loads(z) for z in (ROH / datei).read_text(encoding="utf-8").splitlines() if z.strip()]
    aus = {}
    for zelle in zeilen[0]["zellen"]:
        guete, k = zelle.split(":")
        rows = [{**z["zellen"][zelle], "bezug": z["bezug"]} for z in zeilen]
        zeit, zuege = ev.vergleich(rows, "suche_zeit"), ev.vergleich(rows, "suche_zuege")
        if zeit.lage == zuege.lage != "offen":
            aus[(zeilen[0]["n"], guete, int(k))] = zeit.lage
    return aus, zeilen


def test_gesichert_folgt_aus_beiden_laeufen():
    erster, bestaetigt = {}, {}
    for n in (100, 200):
        a, za = _lauf_roh(f"n{n}.jsonl")
        b, zb = _lauf_roh(f"bestaetigung_n{n}.jsonl")
        assert len(za) == len(zb) == 60
        assert not {z["seed"] for z in za} & {z["seed"] for z in zb}                  # wirklich neue Karten
        erster.update(a)
        bestaetigt.update({zelle: seite for zelle, seite in b.items() if a.get(zelle) == seite})
    assert bestaetigt == C.GESICHERT
    # im ersten Lauf über der Schwelle, im zweiten nicht
    assert set(erster) - set(bestaetigt) == {(100, "kurz", 5), (100, "abstieg", 5)}
    assert not any(n == 100 and seite == "vereinen" for (n, _, _), seite in C.GESICHERT.items())


@pytest.mark.parametrize("n, zelle, erster, zweiter", [
    (200, "kurz:10", (0.134, 0.057), (0.223, 0.088)), (200, "lang:5", (0.131, 0.055), (0.215, 0.088)),
    (200, "lang:10", (0.074, 0.036), (0.157, 0.072)), (100, "abstieg:2", (-5.570, 1.232), (-5.077, 1.150)),
    (200, "abstieg:2", (-7.742, 1.391), (-7.279, 1.355)), (200, "abstieg:5", (-3.054, 0.635), (-1.997, 0.416)),
])
def test_tabelle_beider_laeufe(n, zelle, erster, zweiter):
    for datei, soll in ((f"n{n}.jsonl", erster), (f"bestaetigung_n{n}.jsonl", zweiter)):
        zeilen = [json.loads(z) for z in (ROH / datei).read_text(encoding="utf-8").splitlines() if z.strip()]
        v = ev.vergleich([{**z["zellen"][zelle], "bezug": z["bezug"]} for z in zeilen], "suche_zeit")
        assert (v.mittel, v.se) == pytest.approx(soll, abs=0.0011), datei


def test_bei_200_orten_nur_im_mittel_vorn():
    v = ev.vergleich(D.zeilen(200, "lang", 10), "suche_zeit")
    assert (v.kuerzer, v.gleich, v.laenger) == (22, 31, 7) and v.median == 0.0
    assert v.mittel == pytest.approx(0.074, abs=0.001)


def test_bei_200_orten_kommt_der_vorsprung_je_nach_zutat_woanders_her():
    lang, kurz = ev.zerlegung(D.zeilen(200, "lang", 10)), ev.zerlegung(D.zeilen(200, "kurz", 10))
    assert (round(lang.neustarten, 2), round(lang.vereinen, 2)) == (0.06, 0.02)      # vor allem das Neustarten
    assert (round(kurz.neustarten, 2), round(kurz.vereinen, 2)) == (0.02, 0.12)      # vor allem das Vereinen


# ---------------------------------------------------------------- Schlechte Zutaten
@pytest.mark.parametrize("k, beste, vereint, suche, suche_kuerzer", [(2, 9.38, 8.87, 1.13, 58), (5, 6.63, 3.32, 0.27, 53),
                                                                       (10, 5.22, 0.75, 0.19, 41)])
def test_b6_abstieg_bei_200_orten(k, beste, vereint, suche, suche_kuerzer):
    rows = D.zeilen(200, "abstieg", k)
    assert ev.tail(rows, "beste_einzel").mittel == pytest.approx(beste, abs=0.006)
    assert ev.tail(rows, "vereint").mittel == pytest.approx(vereint, abs=0.006)
    assert ev.tail(rows, "suche_zeit").mittel == pytest.approx(suche, abs=0.006)
    assert ev.vergleich(rows, "suche_zeit").laenger == suche_kuerzer


def test_b6_mit_zehn_abstieg_touren_nichts_gesichert():
    rows = D.zeilen(200, "abstieg", 10)
    assert ev.vergleich(rows, "suche_zeit").lage == "gegner" and ev.vergleich(rows, "suche_zuege").lage == "offen"
    weit = {f: ev.tail(D.zeilen(200, "abstieg", 10, f), "vereint").mittel for f in C.FAMILIEN}
    assert sorted(weit, key=weit.get)[-2:] == ["cluster_eng", "netz"]


def test_b6_enge_haufen_und_strassennetz_bleiben_weit_weg():
    assert ev.tail(D.zeilen(200, "abstieg", 10, "cluster_eng"), "vereint").mittel == pytest.approx(1.25, abs=0.01)
    assert ev.tail(D.zeilen(200, "abstieg", 10, "netz"), "vereint").mittel == pytest.approx(1.96, abs=0.01)


# ---------------------------------------------------------------- Handbeispiel (Zahlen im Expander der App)
def test_handbeispiel_zahlen_der_app():
    d = H.abstaende()
    a, b = U.kanten(H.TOUR_A), U.kanten(H.TOUR_B)
    assert (len(a | b), len(a & b)) == (12, 4)
    assert U.vereinen(d, [H.TOUR_A, H.TOUR_B]).wert == 18000
    assert U.vereinen(d, [H.TOUR_A, H.TOUR_C]).wert == 21212


# ---------------------------------------------------------------- Abstimmung
def test_abstimmung_nichts_um_zwei_standardfehler_besser():
    text = (ROH / "abstimmen.txt").read_text(encoding="utf-8")
    block = text[text.index("n=500, 10 Karten"):].splitlines()[1:7]
    for zeile in block:
        unterschied, se = zeile.split("Unterschied")[1].split("±")
        assert not float(unterschied) < -2 * float(se.split()[0]), zeile


# ---------------------------------------------------------------- Voreinstellungen
def test_zaehlungen_zu_den_startkarten():
    v = D.lade_voreinstellungen()
    e2, e4 = v["e2"], v["e4"]
    assert (e2["karten"], e2["alle_dabei"], e2["laenger"], e2["gleich_lang"], e2["offen"]) == (40, 24, 16, 0, 0)
    assert (e4["karten"], e4["suche_kuerzer"], e4["gleich"], e4["suche_laenger"]) == (40, 28, 0, 12)
    assert v["p2"]["gleich"] == v["p2"]["karten"] == 30 and v["p2"]["kanten"] == v["p2"]["in_allen"] == 100
    assert (v["p1"]["kuerzer"], v["p1"]["karten"]) == (20, 30)


def test_voreinstellungen_sind_gueltiges_json():
    assert set(json.loads(D.VOREINSTELLUNGEN.read_text(encoding="utf-8"))) == {"p1", "p2", "p3", "p4", "e2", "e4"}
