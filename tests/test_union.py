"""Einheiten des Kerns an Mini-Instanzen: Zutaten, Kantenzählung, Prüfer, Suche mit Marken, Nachbarlisten, Randfälle."""

import dataclasses

import pytest

import tvr_basis as B
import tvr_beispiel as H
import tvr_nachbarn as N
import tvr_suche as S
import tvr_union as U
from conftest import laenge_von

D5 = B.abstaende([(0, 0), (1000, 0), (2000, 0), (2000, 1000), (0, 1000)])
D40 = B.abstaende(B.punkte("cluster", 40, 3))
NB40 = N.naechste(D40)


def test_tour_seeds_sind_je_guete_und_nummer_verschieden():
    seeds = [U.tour_seed(7, g, r) for g in U.GUETEN for r in range(U.K_MAX)]
    assert len(set(seeds)) == 30 and U.SUCHE_OFFSET not in [s - 700 for s in seeds]
    assert not set(s - 700 for s in seeds) & set(U.DREI_OFFSETS)


def test_kanten_und_zaehlung_von_hand():
    assert U.kanten((0, 2, 1)) == {(0, 2), (1, 2), (0, 1)}
    z = U.zaehle_kanten([(0, 1, 2, 3), (0, 1, 3, 2)])
    assert z == {(0, 1): 2, (0, 2): 1, (0, 3): 1, (1, 2): 1, (1, 3): 1, (2, 3): 2}


@pytest.mark.parametrize("guete", U.GUETEN)
def test_zutat_ist_eine_tour_mit_richtiger_laenge_und_wiederholbar(guete):
    a = U.zutat(D40, NB40, guete, 123)
    b = U.zutat(D40, NB40, guete, 123)
    assert sorted(a.tour) == list(range(40)) and a.laenge == laenge_von(D40, a.tour)
    assert (a.tour, a.laenge, a.bewertet) == (b.tour, b.laenge, b.bewertet)
    assert a.bewertet > 0


def test_lange_suche_bewertet_mehr_zuege_als_kurze():
    kurz = U.zutat(D40, NB40, "kurz", 5)
    lang = U.zutat(D40, NB40, "lang", 5)
    assert lang.bewertet > 2 * kurz.bewertet and lang.laenge <= kurz.laenge


def test_die_ersten_k_zutaten_sind_immer_dieselben():
    drei = U.zutaten(D40, NB40, "kurz", 9, 3)
    fuenf = U.zutaten(D40, NB40, "kurz", 9, 5)
    assert [t.tour for t in fuenf[:3]] == [t.tour for t in drei]


def test_mitgezaehlte_laenge_stimmt_nach_jedem_zug():
    s = S.Suche(D40, NB40)
    s.setze(S.zufallstour(40, 8))
    ausgefuehrt = 0
    for _ in range(3):
        for a in range(40):
            for zug in (s.zug_2opt, s.zug_oropt):
                vorher = s.laenge
                zug(a)
                assert s.laenge == laenge_von(D40, s.t) <= vorher
                ausgefuehrt += s.laenge < vorher
    assert ausgefuehrt > 10


def test_mitgezaehlte_laenge_stimmt_nach_jedem_kick():
    lauf = S.Ils(D40, NB40, None, 3, U.SCHWELLE, U.SEGMENT)
    for _ in range(200):
        lauf.kick()
        assert lauf.aktuell == lauf.suche.laenge == laenge_von(D40, lauf.suche.t)
        assert lauf.beste == laenge_von(D40, lauf.beste_tour) <= lauf.aktuell


def test_unbekannte_guete_und_leere_eingabe():
    with pytest.raises(ValueError):
        U.zutat(D40, NB40, "super", 1)
    with pytest.raises(ValueError):
        U.vereinen(D40, [])


def test_eine_einzige_tour_und_lauter_gleiche_touren():
    t = U.zutat(D40, NB40, "abstieg", 4).tour
    eine = U.vereinen(D40, [t])
    assert eine.wert == laenge_von(D40, t) and eine.kanten == 40 == eine.in_allen and eine.bewiesen
    viele = U.vereinen(D40, [t] * 4)
    assert viele.wert == eine.wert and viele.in_allen == 40


def test_fuenf_orte():
    touren = [(0, 1, 2, 3, 4), (0, 2, 1, 4, 3)]
    v = U.vereinen(D5, touren)
    assert v.bewiesen and v.wert == laenge_von(D5, touren[0]) and U.pruefe_vereint(D5, touren, v) == []


def test_zeitgrenze_null_meldet_nicht_bewiesen_und_gibt_die_beste_zutat():
    touren = [U.zutat(D40, NB40, "abstieg", s).tour for s in (1, 2, 3)]
    v = U.vereinen(D40, touren, zeitlimit=0.0)
    assert not v.bewiesen
    assert v.wert == v.beste_einzel == min(laenge_von(D40, t) for t in touren)
    assert v.tour == min(touren, key=lambda t: laenge_von(D40, t))


def test_pruefer_findet_jede_verletzung():
    touren = [H.TOUR_A, H.TOUR_B]
    d = H.abstaende()
    v = U.vereinen(d, touren)
    assert U.pruefe_vereint(d, touren, v) == []
    assert "Länge" in U.pruefe_vereint(d, touren, dataclasses.replace(v, wert=v.wert + 1))[0]
    doppelt = dataclasses.replace(v, tour=(0, 0, 1, 2, 3, 4, 5, 6))
    assert "jeden Ort" in U.pruefe_vereint(d, touren, doppelt)[0]
    fremd = (0, 2, 4, 6, 1, 3, 5, 7)
    meldungen = U.pruefe_vereint(d, touren, dataclasses.replace(v, tour=fremd, wert=laenge_von(d, fremd)))
    assert any("Kante" in m for m in meldungen) and any("länger" in m for m in meldungen)


def test_suche_mit_marken_ist_monoton_und_endet_bei_der_besten_laenge():
    m = U.suche_mit_marken(D40, NB40, 77, {"a": 500, "b": 20000, "c": 60000})
    assert m.nach_zuegen["a"] >= m.nach_zuegen["b"] >= m.nach_zuegen["c"] == m.laenge == laenge_von(D40, m.tour)
    assert m.bewertet >= 60000
    nochmal = U.suche_mit_marken(D40, NB40, 77, {"b": 20000})
    assert nochmal.nach_zuegen["b"] == m.nach_zuegen["b"]


def test_suche_mit_zeitmarken_fuellt_jede_marke():
    m = U.suche_mit_marken(D40, NB40, 5, {"x": 100}, {"kurz": 0.0, "laenger": 0.05})
    assert set(m.nach_zeit) == {"kurz", "laenger"} and m.nach_zeit["kurz"] >= m.nach_zeit["laenger"]


def test_suche_haelt_auf_winzigen_karten_an():
    d3 = B.abstaende([(0, 0), (10, 0), (0, 10)])
    m = U.suche_mit_marken(d3, N.naechste(d3), 1, {"x": 10 ** 9}, {"t": 10.0})
    assert m.nach_zuegen["x"] == laenge_von(d3, (0, 1, 2)) == m.nach_zeit["t"]


def test_drei_suchen_nehmen_die_beste_mit_je_einem_drittel():
    aus = U.drei_suchen(D40, NB40, 11, {"x": 30000})
    einzeln = [U.suche_mit_marken(D40, NB40, 1100 + o, {"x": 10000}).nach_zuegen["x"] for o in U.DREI_OFFSETS]
    assert aus == {"x": min(einzeln)}


def test_eine_suche_hat_den_eigenen_seed():
    laenge, tour = U.eine_suche(D40, NB40, 11, 20000)
    assert laenge == laenge_von(D40, tour) == S.ils(D40, zuege=20000, nachbarn=NB40, seed=1199, schwelle=U.SCHWELLE,
                                                      segment_max=U.SEGMENT).laenge


def test_quadrant_ordnet_jede_richtung_genau_einmal_zu():
    p = (0, 0)
    assert [N.quadrant(p, q) for q in ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))] == [0, 0, 1, 1, 2, 2, 3, 3]


def test_quadranten_liste_von_hand():
    # Haufen rechts von Ort 0, je ein ferner Ort links, oben und unten
    orte = [(0, 0), (10, 1), (11, 2), (12, 3), (13, 4), (-500, 0), (0, 600), (0, -700)]
    d = B.abstaende(orte)
    assert N.naechste(d, 4)[0] == [1, 2, 3, 4]
    assert N.quadranten(orte, d, k=5)[0] == [1, 2, 5, 6, 7]     # 2 aus dem vollen Viertel, dazu je einer aus den anderen
    assert N.quadranten(orte, d, k=6)[0] == [1, 2, 3, 5, 6, 7]  # mit dem nächsten übrigen aufgefüllt


def test_quadranten_liste_hat_k_verschiedene_nachbarn():
    orte = B.punkte("cluster_eng", 60, 2)
    for i, liste in enumerate(N.quadranten(orte, B.abstaende(orte))):
        assert len(liste) == 10 == len(set(liste)) and i not in liste
