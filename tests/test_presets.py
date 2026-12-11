"""Presets: Jedes zeigt, was sein Name und sein Hilfetext sagen; die Seeds sind die der vorab festgelegten Wahlregel."""

import pytest

import tvr_basis as B
import tvr_constants as C
import tvr_daten as D
import tvr_nachbarn as N
import tvr_presets as P
import tvr_union as U


def _karte(einstellung):
    d = B.abstaende(B.punkte(einstellung["familie"], einstellung["n"], einstellung["seed"]))
    touren = U.zutaten(d, N.naechste(d), einstellung["guete"], einstellung["seed"], einstellung["k"])
    return d, touren, U.vereinen(d, [t.tour for t in touren], zeitlimit=120.0)


@pytest.mark.parametrize("name, schluessel", list(zip(C.PRESETS, ("p1", "p2", "p3", "p4"))))
def test_seed_kommt_aus_der_wahlregel(name, schluessel):
    assert C.PRESETS[name]["seed"] == D.lade_voreinstellungen()[schluessel]["seed"]


def test_seeds_der_live_karten_kommen_aus_der_wahlregel():
    v = D.lade_voreinstellungen()
    assert C.E2_START["seed"] == v["e2"]["seed"] and C.E4_LIVE["seed"] == v["e4"]["seed"]


@pytest.mark.parametrize("name, schluessel", list(zip(C.PRESETS, ("p1", "p2", "p3", "p4"))))
def test_preset_zeigt_was_sein_name_sagt(name, schluessel):
    einstellung = C.PRESETS[name]
    soll = D.lade_voreinstellungen()[schluessel]
    d, touren, v = _karte(einstellung)
    assert v.bewiesen and U.pruefe_vereint(d, [t.tour for t in touren], v) == []
    assert (v.kanten, v.in_allen) == (soll["kanten"], soll["in_allen"])
    if name == "Kein Gewinn":
        assert v.wert == v.beste_einzel
    else:
        assert v.wert < v.beste_einzel
        assert 100 * (v.beste_einzel - v.wert) / v.beste_einzel == pytest.approx(soll["gewinn"], abs=1e-4)


def test_preset_regler_passen_zu_ihren_namen():
    assert C.PRESETS["Zehn Touren, 200 Orte"]["k"] == 10 and C.PRESETS["Zehn Touren, 200 Orte"]["n"] == 200
    assert C.PRESETS["Zehn schlechte Touren"]["k"] == 10 and C.PRESETS["Zehn schlechte Touren"]["guete"] == "abstieg"
    assert C.PRESETS["Enge Haufen"]["familie"] == "cluster_eng"
    assert C.DEFAULT == C.PRESETS[next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_werte_sind_gueltig(name):
    assert set(C.PRESETS[name]) == set(P.PRESET_KEYS) and name in C.PRESET_HELP
    for key, wert in C.PRESETS[name].items():
        spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
        assert P.parse(spec, str(wert)) == wert
    assert C.PRESETS[name]["guete"] in P.guete_optionen(C.PRESETS[name]["n"])


def test_guete_optionen_an_der_grenze():
    assert P.guete_optionen(100) == C.GUETEN and P.guete_optionen(200) == ("kurz", "lang")


@pytest.mark.parametrize("key, text, wert", [("k_slider", "1", 2), ("k_slider", "11", 10), ("k_slider", "a", None),
                                             ("n_select", "30", 30), ("n_select", "35", None), ("seed_input", "-1", 0),
                                             ("seed_input", "9999999", C.SEED_MAX), ("familie_select", "netz", "netz"),
                                             ("guete_select", "x", None)])
def test_werte_aus_der_adresszeile(key, text, wert):
    assert P.parse(P.SETTING_SPECS[key], text) == wert
