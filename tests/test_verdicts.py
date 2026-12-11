"""Verdikte und Kennzahlen an von Hand gesetzten Werten: jeder Zweig und jede Zahl im Text."""

import math

import pytest

import tvr_evaluation as ev


def _zeilen(paare, bezug=1000):
    """paare: (Gegner, vereint)."""
    return [{"gegner": g, "vereint": v, "bezug": bezug} for g, v in paare]


def test_zahlen_in_deutscher_schreibweise():
    assert ev.zahl(0.0781) == "0,08" and ev.zahl_vz(0.255) in ("+0,25", "+0,26") and ev.zahl_vz(-0.5, 1) == "-0,5"
    assert ev.ganz(15386177) == "15.386.177"
    assert ev.prozent_klein(0.004) == "weniger als 0,01 %" and ev.prozent_klein(0.19) == "0,19 %" and ev.prozent_klein(0.0) == "0,00 %"


def test_vergleich_zaehlt_und_mittelt_von_hand():
    v = ev.vergleich(_zeilen([(1002, 1000), (1000, 1000), (999, 1000), (1007, 1000)]), "gegner")
    assert (v.m, v.kuerzer, v.gleich, v.laenger) == (4, 2, 1, 1)
    assert v.mittel == pytest.approx((0.2 + 0.0 - 0.1 + 0.7) / 4)
    assert v.median == pytest.approx(0.1)
    werte = [0.2, 0.0, -0.1, 0.7]
    m = sum(werte) / 4
    assert v.se == pytest.approx(math.sqrt(sum((x - m) ** 2 for x in werte) / 3 / 4))


@pytest.mark.parametrize("mittel, se, lage", [(0.21, 0.1, "vereinen"), (0.2, 0.1, "offen"), (-0.2, 0.1, "offen"), (-0.21, 0.1, "gegner"),
                                              (0.0, 0.0, "offen")])
def test_lage_braucht_mehr_als_zwei_standardfehler(mittel, se, lage):
    assert ev.Vergleich(10, 5, 0, 5, 0.0, mittel, se).lage == lage


def test_eine_karte_ist_nie_gesichert():
    assert ev.vergleich(_zeilen([(1100, 1000)]), "gegner").lage == "offen"


def test_vergleich_ohne_karten_ist_ein_fehler():
    with pytest.raises(ValueError):
        ev.vergleich([], "gegner")


def test_vorzeichentest_von_hand():
    assert ev.vorzeichentest(0, 0) == 1.0
    assert ev.vorzeichentest(5, 0) == pytest.approx(2 / 32)
    assert ev.vorzeichentest(4, 1) == pytest.approx(2 * 6 / 32)
    assert ev.vorzeichentest(3, 3) == 1.0


def test_abdeckung_zerlegung_und_tail_von_hand():
    zeilen = [
        {"kanten": 15, "ref_dabei": 10, "vereint": 1000, "beste_einzel": 1002, "suche_zeit": 1010, "bezug": 1000},
        {"kanten": 13, "ref_dabei": 8, "vereint": 1001, "beste_einzel": 1004, "suche_zeit": 1000, "bezug": 1000},
    ]
    a = ev.abdeckung(zeilen, 10)
    assert (a.m, a.kanten_je_ort, a.anteil, a.ganz) == (2, 1.4, 90.0, 1)
    z = ev.zerlegung(zeilen)
    assert z.neustarten == pytest.approx((0.8 - 0.4) / 2) and z.vereinen == pytest.approx((0.2 + 0.3) / 2)
    assert z.neustarten + z.vereinen == pytest.approx(ev.vergleich(zeilen, "suche_zeit").mittel)
    t = ev.tail(zeilen, "suche_zeit")
    assert t.mittel == pytest.approx(0.5) and t.groesste == pytest.approx(1.0) and t.ueber_halb == 1


def test_luecke_ueber_dem_bezug():
    assert ev.luecke(1005, 1000) == pytest.approx(0.5) and ev.luecke(1000, 1000) == 0.0


# ---------------------------------------------------------------- Experiment 1
def test_uebereinander_kuerzer():
    kind, text = ev.verdict_uebereinander(10, 294, 124, 9980, 10000, True)
    assert kind == "success"
    assert "Aus 10 Touren bleiben **294 Kanten** (124 in allen)" in text and "**0,20 % kürzer**" in text
    assert "Länger kann sie nicht sein" in text and "Experiment 3" in text


def test_uebereinander_winziger_gewinn_wird_nicht_null_genannt():
    assert "weniger als 0,01 % kürzer" in ev.verdict_uebereinander(3, 20, 5, 99999, 100000, True)[1]


def test_uebereinander_gleich_lang():
    kind, text = ev.verdict_uebereinander(5, 120, 80, 10000, 10000, True)
    assert kind == "info" and "Kein Gewinn" in text and "diesen 120 Kanten" in text


def test_uebereinander_nicht_fertig():
    kind, text = ev.verdict_uebereinander(5, 120, 80, 10000, 10000, False)
    assert kind == "warning" and "nicht fertig" in text and "beste Einzeltour" in text


# ---------------------------------------------------------------- Experiment 2
def test_dabei_alle_kanten():
    kind, text = ev.verdict_dabei(100, 0, 5000, 5000, True)
    assert kind == "success" and "Alle Kanten der gefundenen kürzesten Tour sind dabei" in text


def test_dabei_kanten_fehlen_gleich_lang():
    kind, text = ev.verdict_dabei(100, 3, 5000, 5000, True)
    assert kind == "info" and "3 Kanten dieser optimalen Tour fehlen" in text and "gleich kurze" in text
    assert "1 Kante dieser optimalen Tour fehlt" in ev.verdict_dabei(100, 1, 5000, 5000, True)[1]


def test_dabei_kanten_fehlen_und_laenger():
    kind, text = ev.verdict_dabei(100, 15, 5016, 5000, True)
    assert kind == "info" and "85 % der Kanten der gefundenen kürzesten Tour sind dabei, 15 fehlen" in text and "0,32 % über dem Optimum" in text
    assert "1 fehlt" in ev.verdict_dabei(50, 1, 5100, 5000, True)[1]


@pytest.mark.parametrize("optimum, bewiesen", [(None, False), (5000, False), (None, True)])
def test_dabei_ohne_beweis_keine_aussage(optimum, bewiesen):
    kind, text = ev.verdict_dabei(100, 0, 5000, optimum, bewiesen)
    assert kind == "warning" and "Nicht bewiesen" in text


# ---------------------------------------------------------------- Experiment 3
def test_gegen_die_beste_einzeltour_ist_eingebaut():
    kind, text = ev.verdict_gegner(ev.Vergleich(60, 40, 20, 0, 0.1, 0.1, 0.01), "einzel")
    assert kind == "success" and "40 kürzer, 20 gleich, 0 länger" in text and "eingebaut" in text
    assert ev.verdict_gegner(ev.Vergleich(60, 40, 19, 1, 0.1, 0.1, 0.01), "einzel")[0] == "error"


def test_gegner_offen():
    kind, text = ev.verdict_gegner(ev.Vergleich(60, 15, 21, 24, -0.004, -0.02, 0.03), "zeit")
    assert kind == "info" and "Kein gesicherter Unterschied" in text and "15 von 60" in text and "auf 24 länger" in text


def test_gegner_vereinen_vorn():
    kind, text = ev.verdict_gegner(ev.Vergleich(200, 172, 12, 16, 0.078, 0.255, 0.046), "zeit")
    assert kind == "success" and "172 von 200" in text and "länger auf 16" in text and "um 0,08 Punkte" in text


def test_gegner_vereinen_vorn_nur_im_mittel():
    for v in (ev.Vergleich(60, 10, 30, 20, 0.0, 0.3, 0.1), ev.Vergleich(60, 30, 10, 20, 0.0, 0.3, 0.1)):
        kind, text = ev.verdict_gegner(v, "zeit")
        assert kind == "info" and "Im Mittel" in text and "0,30 Punkte" in text and f"nur auf {v.kuerzer} von 60" in text


@pytest.mark.parametrize("gegner, wort", [("zeit", "Die eine Suche"), ("zuege", "Die eine Suche"), ("drei", "Der Gegner mit drei Suchen"),
                                          ("quad", "Die Suche mit Quadranten-Liste")])
def test_gegner_vorn(gegner, wort):
    kind, text = ev.verdict_gegner(ev.Vergleich(33, 4, 0, 29, -2.0, -3.44, 0.92), gegner)
    assert kind == "warning" and wort in text and "29 von 33" in text and "3,44 Punkte vorn" in text


# ---------------------------------------------------------------- vorab festgelegte Regel
@pytest.mark.parametrize("zelle, wort", [
    ((200, "lang", 10), "gesichert zugunsten des Vereinens"), ((200, "abstieg", 5), "gesichert zugunsten der Suche"),
    ((100, "kurz", 5), "nicht gesichert"), ((100, "lang", 10), "nicht gesichert"), ((500, "lang", 10), "Vorab festgelegtes Urteil"),
    ((500, "kurz", 10), "nur die Auswahl"), ((500, "lang", 5), "nur die Auswahl"),
])
def test_text_regel(zelle, wort):
    assert wort in ev.text_regel(*zelle)


@pytest.mark.parametrize("zelle", [(100, "kurz", 5), (100, "lang", 10), (200, "lang", 10), (200, "abstieg", 5), (500, "lang", 10)])
def test_nie_gruen_neben_nicht_gesichert(zelle):
    farbe = ev.farbe_nach_regel("success", *zelle)
    assert farbe == ("info" if "nicht gesichert" in ev.text_regel(*zelle) or "zugunsten der Suche" in ev.text_regel(*zelle) else "success")
    assert ev.farbe_nach_regel("warning", *zelle) == "warning"


# ---------------------------------------------------------------- Einzelkarten
@pytest.mark.parametrize("vereint, suche, wort", [(10, 12, "Vereinen kürzer"), (10, 10, "gleich lang"), (12, 10, "Vereinen länger")])
def test_karte(vereint, suche, wort):
    kind, text = ev.verdict_karte(vereint, suche, True)
    assert kind == "info" and wort in text and "Eine Karte, keine Regel" in text


@pytest.mark.parametrize("vereint, suche, wort", [(12, 10, "**kürzer als**"), (10, 10, "**gleich lang wie**"), (10, 12, "**länger als**")])
def test_schlecht_karte(vereint, suche, wort):
    assert wort in ev.verdict_schlecht_karte(vereint, suche, True)[1]


def test_karten_ohne_beweis():
    assert ev.verdict_karte(1, 2, False)[0] == "warning" and ev.verdict_schlecht_karte(1, 2, False)[0] == "warning"


# ---------------------------------------------------------------- Experiment 4
def test_schlecht_suche_vorn():
    kind, text = ev.verdict_schlecht(5, "abstieg", ev.Vergleich(33, 4, 0, 29, -3.0, -3.4, 0.9), 3.73, 0.28, "über der kürzesten Rundreise")
    assert kind == "warning" and "Aus 5 Abstieg-Touren" in text and "**3,73 %** über der kürzesten Rundreise" in text
    assert "**0,28 %**" in text and "29 von 33 Karten kürzer" in text


def test_schlecht_vereinen_vorn_und_offen():
    kind, text = ev.verdict_schlecht(10, "lang", ev.Vergleich(60, 40, 15, 5, 0.1, 0.2, 0.05), 0.01, 0.21, "über der besten bekannten Tour")
    assert kind == "success" and "trotzdem das Vereinen" in text and "40 von 60" in text and "Touren aus langer Suche" in text
    kind, text = ev.verdict_schlecht(10, "abstieg", ev.Vergleich(60, 20, 5, 35, -0.1, -0.1, 0.2), 1.0, 0.9, "x")
    assert kind == "info" and "Kein gesicherter Unterschied" in text and "20 von 60" in text and "länger auf 35" in text


# ---------------------------------------------------------------- Experiment 5
def _v(mittel, se=0.05, m=60):
    return ev.Vergleich(m, 40, 10, 10, 0.1, mittel, se)


def test_groesse_beide_teile_positiv():
    kind, text = ev.verdict_groesse(500, "lang", _v(0.26), ev.Zerlegung(0.06, 0.2), 0)
    assert kind == "success" and "Neustarten 0,06 Punkte, das Vereinen obendrauf 0,20" in text and "wenig zu gewinnen" not in text


def test_groesse_neustarts_allein_zurueck():
    kind, text = ev.verdict_groesse(500, "kurz", _v(0.26), ev.Zerlegung(-0.1, 0.36), 0)
    assert kind == "success" and "Neustarts allein liegen im Mittel 0,10 Punkte zurück, das Vereinen holt 0,36" in text


def test_groesse_offen_und_suche_vorn():
    assert "Kein gesicherter Unterschied" in ev.verdict_groesse(200, "lang", _v(0.05), ev.Zerlegung(0.0, 0.05), 0)[1]
    kind, text = ev.verdict_groesse(200, "abstieg", _v(-0.5), ev.Zerlegung(-3.0, 2.5), 0)
    assert kind == "warning" and "Hier gewinnt die eine Suche" in text and "0,50 Punkte vorn" in text


def test_groesse_wenig_zu_gewinnen_nur_bei_kleinen_karten_mit_guten_touren():
    z = ev.Zerlegung(0.0, 0.01)
    assert "Auf 30 von 60 Karten finden beide die kürzeste Tour" in ev.verdict_groesse(100, "lang", _v(0.01), z, 30)[1]
    assert "wenig zu gewinnen" not in ev.verdict_groesse(100, "lang", _v(0.01), z, 29)[1]
    assert "wenig zu gewinnen" not in ev.verdict_groesse(100, "abstieg", _v(0.01), z, 60)[1]
    assert "wenig zu gewinnen" not in ev.verdict_groesse(200, "lang", _v(0.01), z, 60)[1]
