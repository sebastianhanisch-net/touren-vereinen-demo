"""Die kopierten gemeinsamen Module der Linie (Instanzbasis, Zufall, Suche, Trennung, Löser) liefern die eingefrorenen Werte."""

import json
from pathlib import Path

import pytest

import rr_kern_eingefroren as E
import tvr_basis
import tvr_loeser
import tvr_suche
import tvr_trennung

HIER = Path(__file__).resolve().parent


def test_instanzbasis_wie_eingefroren():
    soll = json.loads((HIER / "rr_eingefroren.json").read_text(encoding="utf-8"))
    assert set(soll) == set(tvr_basis.FAMILIEN)
    for familie, werte in soll.items():
        orte = tvr_basis.punkte(familie, 12)
        assert [list(p) for p in orte] == werte["orte"], familie
        assert tvr_basis.tourlaenge(tvr_basis.abstaende(orte), list(range(12))) == werte["laenge_in_reihenfolge"], familie


@pytest.mark.parametrize("abschnitt, rechne", [
    ("suche", lambda: E.abschnitt_suche(tvr_basis, tvr_suche)),
    ("trennung", lambda: E.abschnitt_trennung(tvr_trennung)),
    ("loeser", lambda: E.abschnitt_loeser(tvr_basis, tvr_loeser)),
])
def test_kopie_wie_eingefroren(abschnitt, rechne):
    soll = json.loads(E.DATEI.read_text(encoding="utf-8"))
    assert E.vergleiche(soll[abschnitt], json.loads(json.dumps(rechne()))) == []
