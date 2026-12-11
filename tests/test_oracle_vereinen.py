"""Orakel: „kürzeste Rundreise auf der Vereinigung“ gegen die Definition (Aufzählung bzw. dynamische Programmierung, die nur
diese Kanten benutzen darf), dazu die Eigenschaften, die aus der Definition folgen. Anderer Rechenweg als das ganzzahlige
Programm der Demo."""

import pytest

import tvr_basis as B
import tvr_nachbarn as N
import tvr_suche as S
import tvr_union as U
from conftest import kantenmenge, kuerzeste_per_aufzaehlung, kuerzeste_per_dp, laenge_von


def _karte(seed, n):
    familie = B.FAMILIEN[seed % len(B.FAMILIEN)]
    return B.abstaende(B.punkte(familie, n, 500 + seed))


def _zufallstouren(n, seed, k):
    return [tuple(S.zufallstour(n, 1000 * seed + r)) for r in range(k)]


@pytest.mark.parametrize("seed", range(40))
def test_vereinen_gleich_aufzaehlung_und_dp_n8(seed):
    d = _karte(seed, 8)
    touren = _zufallstouren(8, seed, 2 + seed % 3)
    erlaubt = set().union(*[kantenmenge(t) for t in touren])
    soll = kuerzeste_per_aufzaehlung(d, erlaubt)
    assert soll == kuerzeste_per_dp(d, erlaubt)
    v = U.vereinen(d, touren)
    assert v.bewiesen and v.wert == soll
    assert U.pruefe_vereint(d, touren, v) == []
    assert v.kanten == len(erlaubt)
    assert v.in_allen == len(set.intersection(*[kantenmenge(t) for t in touren]))


@pytest.mark.parametrize("seed", range(40))
def test_vereinen_gleich_dp_n12(seed):
    d = _karte(seed, 12)
    nb = N.naechste(d)
    guete = U.GUETEN[seed % 3]
    zufall = _zufallstouren(12, seed, 2)
    gute = [t.tour for t in U.zutaten(d, nb, guete, seed, 2)]
    for touren in (zufall, gute + zufall[:1]):
        erlaubt = set().union(*[kantenmenge(t) for t in touren])
        v = U.vereinen(d, touren)
        assert v.bewiesen and v.wert == kuerzeste_per_dp(d, erlaubt)
        assert all(v.wert <= laenge_von(d, t) for t in touren)


@pytest.mark.parametrize("seed", range(12))
def test_reihenfolge_egal_und_mehr_touren_nie_schlechter(seed):
    d = _karte(seed, 30)
    touren = _zufallstouren(30, seed, 5)
    v = U.vereinen(d, touren)
    assert U.vereinen(d, touren[::-1]).wert == v.wert
    werte = [U.vereinen(d, touren[:k]).wert for k in range(1, 6)]   # geschachtelte Kantenmengen
    assert werte == sorted(werte, reverse=True)
    assert werte[0] == laenge_von(d, touren[0])


@pytest.mark.parametrize("seed", range(10))
def test_liegt_die_kuerzeste_in_der_vereinigung_hat_vereint_ihre_laenge(seed):
    d = _karte(seed, 10)
    opt = kuerzeste_per_dp(d, {frozenset((i, j)) for i in range(10) for j in range(i + 1, 10)})
    o = U.optimum(d, list(range(10)), 20.0)
    assert o.bewiesen and o.wert == opt
    v = U.vereinen(d, [o.tour] + _zufallstouren(10, seed, 2))
    assert v.wert == opt


def test_menge_ohne_die_beste_tour_darf_laenger_sein():
    d = _karte(3, 10)
    o = U.optimum(d, list(range(10)), 20.0)
    schlecht = _zufallstouren(10, 7, 2)
    assert U.vereinen(d, schlecht).wert > o.wert


def test_gitter_mit_gleichstaenden_vergleicht_laengen_nicht_kanten():
    orte = [(x * 1000, y * 1000) for y in range(3) for x in range(4)]
    d = B.abstaende(orte)
    touren = _zufallstouren(12, 4, 4)
    erlaubt = set().union(*[kantenmenge(t) for t in touren])
    assert U.vereinen(d, touren).wert == kuerzeste_per_dp(d, erlaubt)
