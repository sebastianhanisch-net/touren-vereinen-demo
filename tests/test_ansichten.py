"""AppTest je Ansicht: jedes Experiment, jede Auswahl, die Ränder der Regler, Permalink und die Fälle, in denen sich die
Auswahllisten ändern."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import tvr_constants as C
import tvr_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**query) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in query.items():
        at.query_params[k] = v
    at.run()
    _ok(at)
    return at


def _ok(at):
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def _texte(at) -> str:
    teile = [m.value for art in ("success", "info", "warning") for m in getattr(at, art)]
    return "\n".join(teile)


def test_start_zeigt_alle_abschnitte():
    at = _app()
    ueberschriften = [s.value for s in at.subheader]
    for wort in ("Experiment 2", "Experiment 3", "Experiment 4", "Experiment 5", "Wo die Annahmen enden"):
        assert any(wort in u for u in ueberschriften), wort
    assert any("Experiment 1" in m.value for m in at.markdown)
    titel = [e.label for e in at.expander]
    assert "So funktioniert Touren vereinen" in titel and "📐 Mathematische Formulierung" in titel
    assert "⚠️ Annahmen, Grenzen und bekannte Probleme" in titel


def test_start_verdikte():
    text = _texte(_app())
    assert "kürzer** als die beste Einzeltour" in text                 # Experiment 1
    assert "der Kanten der gefundenen kürzesten Tour sind dabei" in text   # Experiment 2
    assert "Vereinen ist auf" in text and "Karten kürzer" in text       # Experiment 3
    assert "Die Suche ist auf" in text                                  # Experiment 4
    assert "Im Mittel bringt das Neustarten" in text or "Neustarts allein" in text   # Experiment 5


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_zeigt_was_sein_name_sagt(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    _ok(at)
    text = _texte(at)
    if name == "Kein Gewinn":
        assert "**Kein Gewinn:**" in text
    else:
        assert "kürzer** als die beste Einzeltour" in text and "**Kein Gewinn:**" not in text


@pytest.mark.parametrize("n", [20, 100])
@pytest.mark.parametrize("guete", C.GUETEN)
@pytest.mark.parametrize("k", [C.K_MIN, C.K_MAX])
def test_raender_der_karte(n, guete, k):
    at = _app(n=str(n), guete=guete, k=str(k), familie="cluster_eng", seed="0")
    assert at.sidebar.select_slider(key="n_select").value == n
    assert at.sidebar.selectbox(key="guete_select").value == guete


@pytest.mark.parametrize("familie", C.FAMILIEN)
def test_jede_familie(familie):
    _app(n="40", familie=familie, seed=str(C.SEED_MAX))


def test_bei_200_orten_gibt_es_keine_abstieg_touren():
    at = _app(n="100", guete="abstieg")
    assert at.sidebar.selectbox(key="guete_select").value == "abstieg"
    at.sidebar.select_slider(key="n_select").set_value(200).run()
    _ok(at)
    assert at.sidebar.selectbox(key="guete_select").value == "kurz"
    assert len(at.sidebar.selectbox(key="guete_select").options) == 2
    at.sidebar.select_slider(key="n_select").set_value(50).run()
    _ok(at)
    assert at.sidebar.selectbox(key="guete_select").value == "kurz" and len(at.sidebar.selectbox(key="guete_select").options) == 3


def test_permalink_mit_unsinn_faellt_auf_gueltige_werte_zurueck():
    at = _app(n="123", familie="mond", k="99", guete="super", seed="-5")
    assert at.sidebar.select_slider(key="n_select").value == C.DEFAULT["n"]
    assert at.sidebar.selectbox(key="familie_select").value == C.DEFAULT["familie"]
    assert at.sidebar.slider(key="k_slider").value == C.K_MAX
    assert at.sidebar.number_input(key="seed_input").value == 0
    assert P.parse(P.SETTING_SPECS["k_slider"], "x") is None


@pytest.mark.parametrize("n, k, guete", [(20, 2, "abstieg"), (20, 10, "lang"), (100, 10, "abstieg"), (100, 2, "lang"), (60, 5, "kurz")])
def test_experiment_2_regler(n, k, guete):
    at = _app()
    at.select_slider(key="e2_n").set_value(n)
    at.slider(key="e2_k").set_value(k)
    at.selectbox(key="e2_guete").set_value(guete)
    at.run()
    _ok(at)
    assert (at.select_slider(key="e2_n").value, at.slider(key="e2_k").value) == (n, k)


@pytest.mark.parametrize("n", C.MESS_N)
@pytest.mark.parametrize("k", C.MESS_K)
def test_experiment_3_jede_zelle_und_jeder_gegner(n, k):
    at = _app()
    at.selectbox(key="e3_n").set_value(n).run()
    at.selectbox(key="e3_k").set_value(k).run()
    _ok(at)
    gegner = at.radio(key="e3_gegner")
    erwartet = 5 if (n == 500 and k == 10) else 3
    assert len(gegner.options) == erwartet
    for g in C.GEGNER[:erwartet]:
        at.radio(key="e3_gegner").set_value(g).run()
        _ok(at)
        assert at.radio(key="e3_gegner").value == g
    for guete in list(at.selectbox(key="e3_guete").options):
        assert guete != C.GUETE_TEXT["abstieg"] or n < 500
    if n <= 100:
        assert "Eine Karte, keine Regel" in _texte(at)


def test_experiment_3_starker_gegner_verschwindet_ohne_fehler():
    at = _app()
    at.radio(key="e3_gegner").set_value("quad").run()
    _ok(at)
    at.selectbox(key="e3_n").set_value(100).run()
    _ok(at)
    assert at.radio(key="e3_gegner").value == "zuege"
    at.selectbox(key="e3_guete").set_value("abstieg").run()
    _ok(at)
    at.selectbox(key="e3_n").set_value(500).run()
    _ok(at)
    assert at.selectbox(key="e3_guete").value == "lang"


@pytest.mark.parametrize("guete", C.GUETEN)
@pytest.mark.parametrize("familie", ["alle", "netz"])
def test_experiment_4_auswahl(guete, familie):
    at = _app()
    at.selectbox(key="e4_guete").set_value(guete)
    at.selectbox(key="e4_familie").set_value(familie)
    at.selectbox(key="e4_k").set_value(2)
    at.run()
    _ok(at)
    at.number_input(key="e4_seed").set_value(0).run()
    _ok(at)


@pytest.mark.parametrize("n", C.MESS_N)
@pytest.mark.parametrize("k", C.MESS_K)
def test_experiment_5_jede_zelle(n, k):
    at = _app()
    at.selectbox(key="e5_n").set_value(n).run()
    at.selectbox(key="e5_k").set_value(k).run()
    _ok(at)
    for guete in C.GUETEN:
        if n == 500 and guete == "abstieg":
            continue
        at.selectbox(key="e5_guete").set_value(guete).run()
        _ok(at)


def test_neue_karte_generieren():
    at = _app()
    at.sidebar.button[len(C.PRESETS)].click().run()
    _ok(at)


def test_app_ruft_modul_frisch_vor_und_nach_den_hilfsimporten():
    import ast

    app = Path(APP)
    importe, aufrufe = [], []
    for k in ast.parse(app.read_bytes()).body:
        if isinstance(k, ast.Expr) and ast.unparse(k.value) == "modul_frisch.aktualisieren(__file__)":
            aufrufe.append(k.lineno)
        elif isinstance(k, (ast.Import, ast.ImportFrom)):
            namen = [a.name for a in k.names] if isinstance(k, ast.Import) else [k.module]
            if any(n != "modul_frisch" and (app.parent / f"{n}.py").is_file() for n in namen):
                importe.append((k.lineno, k.end_lineno))
    assert importe and aufrufe and min(aufrufe) < importe[0][0] and max(aufrufe) > importe[-1][1]
