"""Das Handbeispiel (acht Orte in zwei Reihen): jede Zahl durch Aufzählen aller 2520 Rundreisen und per DP."""

import math

import tvr_beispiel as H
import tvr_suche as S
import tvr_union as U
from conftest import alle_rundreisen, kantenmenge, kuerzeste_per_aufzaehlung, kuerzeste_per_dp, laenge_von

D = H.abstaende()
VOLL = {frozenset((i, j)) for i in range(8) for j in range(i + 1, 8)}
AUSSEN = (0, 1, 2, 3, 4, 5, 6, 7)


def test_abstaende_von_hand():
    assert D[0][1] == 2000 and D[0][7] == 3000
    assert D[1][7] == 3606 and 3605 ** 2 < 2000 ** 2 + 3000 ** 2 < 3606 ** 2


def test_die_drei_touren():
    assert laenge_von(D, H.TOUR_A) == 3606 + 3000 + 3606 + 2000 + 2000 + 3000 + 2000 + 2000 == 21212
    assert laenge_von(D, H.TOUR_B) == 21212
    assert laenge_von(D, H.TOUR_C) == 24424


def test_optimum_ueber_alle_2520_rundreisen_ist_der_aussenrand():
    rundreisen = list(alle_rundreisen(8))
    assert len(rundreisen) == math.factorial(7) // 2 == 2520
    werte = sorted(laenge_von(D, t) for t in rundreisen)
    assert werte[0] == 18000 < werte[1]
    assert laenge_von(D, AUSSEN) == 18000
    assert kuerzeste_per_dp(D, VOLL) == 18000
    assert U.optimum(D, H.TOUR_A, 10.0).wert == 18000


def test_vereinigung_von_a_und_b_hat_zwoelf_kanten_und_vier_rundreisen():
    union = kantenmenge(H.TOUR_A) | kantenmenge(H.TOUR_B)
    assert len(union) == 12 and len(VOLL) == 28
    assert len(kantenmenge(H.TOUR_A) & kantenmenge(H.TOUR_B)) == 4
    darin = sorted(laenge_von(D, t) for t in alle_rundreisen(8) if kantenmenge(t) <= union)
    assert darin == [18000, 21212, 21212, 24424]
    assert kantenmenge(AUSSEN) <= union


def test_vereinen_liefert_die_kuerzeste_rundreise_auf_diesen_kanten():
    v = U.vereinen(D, [H.TOUR_A, H.TOUR_B])
    assert (v.wert, v.beste_einzel, v.kanten, v.in_allen, v.bewiesen) == (18000, 21212, 12, 4, True)
    assert kantenmenge(v.tour) == kantenmenge(AUSSEN)
    assert U.pruefe_vereint(D, [H.TOUR_A, H.TOUR_B], v) == []


def test_gegenfall_gemeinsamer_fehler_bleibt():
    union = kantenmenge(H.TOUR_A) | kantenmenge(H.TOUR_C)
    assert frozenset((0, 1)) not in union and frozenset((6, 7)) not in union
    assert len(kantenmenge(AUSSEN) - union) == 2
    assert kuerzeste_per_aufzaehlung(D, union) == 21212 == kuerzeste_per_dp(D, union)
    v = U.vereinen(D, [H.TOUR_A, H.TOUR_C])
    assert v.wert == 21212 == v.beste_einzel


def test_ein_einziger_2opt_zug_repariert_a_oder_b():
    for tour in (H.TOUR_A, H.TOUR_B):
        nachbarn = [tour[:i] + tuple(reversed(tour[i:j + 1])) + tour[j + 1:] for i in range(7) for j in range(i + 1, 8)]
        assert min(laenge_von(D, t) for t in nachbarn) == 18000
        assert S.lokalsuche(D, list(tour), k=7).laenge == 18000


def test_im_3x3_raster_gibt_es_acht_kuerzeste_rundreisen():
    raster = [(x * 1000, y * 1000) for y in range(3) for x in range(3)]
    import tvr_basis as B

    d = B.abstaende(raster)
    werte = {t: laenge_von(d, t) for t in alle_rundreisen(9)}
    beste = [t for t, w in werte.items() if w == min(werte.values())]
    assert min(werte.values()) == 8 * 1000 + 1415 and len(beste) == 8
    # „vereint ist optimal“ heißt nicht „diese optimale Tour ist dabei“
    assert not kantenmenge(beste[1]) <= kantenmenge(beste[0])
    assert U.vereinen(d, [beste[0]]).wert == min(werte.values())
