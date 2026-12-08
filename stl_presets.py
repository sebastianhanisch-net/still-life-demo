"""Permalink (Begrenzen, Einrasten), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio).

Jeder Regler der Seitenleiste steht in SETTING_SPECS: das aktive Preset ist zustandslos der Preset, dessen Werte ALLE Regler gleichen
(ein Preset ohne Eintrag meint den Standardwert); `apply_preset` setzt jeden Regler."""

import random
from dataclasses import dataclass

import streamlit as st

import stl_constants as C
import stl_core as K


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: object = None
    hi: object = None
    options: tuple = ()          # bei Auswahlreglern: erlaubte Werte (lo, hi unbenutzt)


SETTING_SPECS = {
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX),
    "variant_radio": SettingSpec("v", str, C.DEFAULT_VARIANT, options=C.VARIANTS),
    "loeser_radio": SettingSpec("l", str, C.DEFAULT_LOESER, options=C.LOESER),
    "lam_radio": SettingSpec("lam", int, C.DEFAULT_LAMBDA, options=C.LAMBDAS),
    "steps_select": SettingSpec("steps", int, C.DEFAULT_STEPS, options=C.STEP_OPTIONS),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "beispiel_select": SettingSpec("bsp", str, C.DEFAULT_BEISPIEL, options=C.BEISPIELE),
    "muster_text": SettingSpec("muster", str, C.MUSTER[C.DEFAULT_MUSTER]),
}
PRESET_KEYS = {"n": "n_slider", "variant": "variant_radio", "loeser": "loeser_radio", "lam": "lam_radio", "steps": "steps_select",
               "seed": "seed_input", "beispiel": "beispiel_select", "muster": "muster_text"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def _from_url(spec: SettingSpec, raw):
    """Wert aus der Adresszeile, begrenzt bzw. eingerastet; None, wenn er nicht gilt."""
    if spec.url_param == "muster":
        text = str(raw).replace("/", "\n")
        grid, err = K.parse_muster(text, C.BOARD_MAX_TEXT)
        return K.muster_text(grid) if err is None else None
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.options:
        return value if value in spec.options else None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = _from_url(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            param = SETTING_SPECS[state_key].url_param
            st.query_params[param] = str(value).replace("\n", "/") if param == "muster" else str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler (auch den, zu dem das Preset nichts sagt, auf seinen Standardwert)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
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
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def load_example():
    """Beim Wechsel des Beispielmusters: Textfeld mit dem Beispiel füllen („eigenes Muster“ lässt den Text stehen)."""
    name = st.session_state.get("beispiel_select")
    if name in C.BEISPIEL_TEXT:
        st.session_state["muster_text"] = C.BEISPIEL_TEXT[name]


def mark_own_pattern():
    """Beim Bearbeiten des Textfeldes: das Beispiel-Auswahlfeld zeigt „eigenes Muster“."""
    st.session_state["beispiel_select"] = C.EIGENES_MUSTER


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
