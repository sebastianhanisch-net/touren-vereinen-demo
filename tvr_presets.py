"""Permalink (nur gültige Werte), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import tvr_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


SETTING_SPECS = {
    "n_select": SettingSpec("n", int, C.DEFAULT["n"], choices=C.N_WAHL),
    "familie_select": SettingSpec("familie", str, C.DEFAULT["familie"], choices=C.FAMILIEN),
    "k_slider": SettingSpec("k", int, C.DEFAULT["k"], C.K_MIN, C.K_MAX),
    "guete_select": SettingSpec("guete", str, C.DEFAULT["guete"], choices=C.GUETEN),
    "seed_input": SettingSpec("seed", int, C.DEFAULT["seed"], 0, C.SEED_MAX),
}
PRESET_KEYS = {"n": "n_select", "familie": "familie_select", "k": "k_slider", "guete": "guete_select", "seed": "seed_input"}


def guete_optionen(n: int) -> tuple:
    """Bei 200 Orten gibt es live keine Abstieg-Touren: Der Löser braucht dafür auf einzelnen Karten zu lange."""
    return tuple(g for g in C.GUETEN if g != "abstieg") if n >= C.N_NUR_ILS else C.GUETEN


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def parse(spec: SettingSpec, text: str):
    """Wert aus der Adresszeile: begrenzt bzw. auf gültige Auswahl geprüft; None, wenn unbrauchbar."""
    try:
        value = spec.caster(text)
    except (ValueError, TypeError):
        return None
    if spec.choices is not None:
        return value if value in spec.choices else None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def normalisiere_guete():
    """Vor dem Zeichnen der Regler: eine für diese Größe nicht angebotene Güte auf „kurze Suche“ setzen. Der Wert wird in jedem
    Lauf zurückgeschrieben, damit er den Wechsel der Auswahlliste übersteht."""
    guete = st.session_state["guete_select"]
    if guete not in guete_optionen(st.session_state["n_select"]):
        guete = "kurz"
    st.session_state["guete_select"] = guete


def apply_preset(name):
    """Setzt JEDEN Regler, auch den, zu dem das Preset nichts sagt."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte genau den aktuellen Einstellungen entsprechen, sonst None."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
