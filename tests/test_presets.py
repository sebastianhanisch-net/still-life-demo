"""Presets und Permalink: Werte gültig, jeder Preset setzt jeden Regler, aktives Preset zustandslos und eindeutig, Adresszeile begrenzt und rastet ein."""

import pytest
from streamlit.testing.v1 import AppTest

import stl_constants as C
import stl_core as K
import stl_presets as P


def test_jeder_regler_hat_einen_preset_schluessel_und_umgekehrt():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    assert len({s.url_param for s in P.SETTING_SPECS.values()}) == len(P.SETTING_SPECS)    # Adressparameter eindeutig


def test_preset_werte_liegen_in_den_grenzen_und_muster_sind_gueltig():
    for name, werte in C.PRESETS.items():
        for key, wert in werte.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            if spec.options:
                assert wert in spec.options, (name, key)
            elif spec.lo is not None:
                assert spec.lo <= wert <= spec.hi, (name, key)
        if "muster" in werte:
            assert K.parse_muster(werte["muster"])[1] is None, name


def test_jedes_preset_hat_eine_hilfe_und_die_presets_sind_verschieden():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    voll = []
    for werte in C.PRESETS.values():
        voll.append(tuple(werte.get(k, P.SETTING_SPECS[sk].default) for k, sk in P.PRESET_KEYS.items()))
    assert len(set(voll)) == len(voll)                                  # sonst wäre „das aktive Preset“ nicht eindeutig


def test_presets_nennen_nur_loeser_und_brettgroessen_mit_eingefrorener_messung():
    for name, werte in C.PRESETS.items():
        if "loeser" in werte:
            assert werte["loeser"] in C.LOESER and werte["n"] in C.LOESER_N, name


@pytest.mark.parametrize("param,raw,erwartet", [
    ("n", "99", C.N_MAX), ("n", "-5", C.N_MIN), ("n", "7", 7), ("n", "abc", None),
    ("v", "B", "B"), ("v", "C", None), ("l", "cpsat_lin2", "cpsat_lin2"), ("l", "gurobi", None),
    ("lam", "3", 3), ("lam", "4", None), ("steps", "50000", 50_000), ("steps", "123", None),
    ("seed", "5", 5), ("seed", "-1", 0), ("seed", "99999999", C.SEED_MAX),
])
def test_adresszeile_begrenzt_und_rastet_ein(param, raw, erwartet):
    spec = next(s for s in P.SETTING_SPECS.values() if s.url_param == param)
    assert P._from_url(spec, raw) == erwartet


def test_adresszeile_muster_mit_schraegstrich_und_ungueltig():
    spec = P.SETTING_SPECS["muster_text"]
    assert P._from_url(spec, "##/##") == "##\n##"
    assert P._from_url(spec, "#?/##") is None
    assert P._from_url(spec, "#" * 13) is None


def _skript():
    import streamlit as st
    import stl_constants as C
    import stl_presets as P
    P.init_session_state_defaults()
    st.write("aktiv:", P.aktives_preset() or "keins")


def test_aktives_preset_zustandslos_und_nach_aenderung_aus():
    at = AppTest.from_function(_skript, default_timeout=60)
    at.run()
    assert "aktiv: " + next(iter(C.PRESETS)) in at.markdown[0].value                # frische Sitzung = Standard-Preset
    for name in C.PRESETS:
        P_apply = AppTest.from_function(_skript_mit_preset, args=(name,), default_timeout=60)
        P_apply.run()
        assert not P_apply.exception
        assert P_apply.markdown[0].value == f"aktiv: {name}"
        for state_key in P.SETTING_SPECS:                                           # jeder Regler gesetzt
            assert state_key in P_apply.session_state


def _skript_mit_preset(name):
    import streamlit as st
    import stl_presets as P
    P.init_session_state_defaults()
    P.apply_preset(name)
    st.write("aktiv:", P.aktives_preset() or "keins")


def test_jede_aenderung_eines_reglers_hebt_das_aktive_preset_auf():
    for state_key, spec in P.SETTING_SPECS.items():
        at = AppTest.from_function(_skript_mit_aenderung, args=(state_key,), default_timeout=60)
        at.run()
        assert not at.exception
        assert at.markdown[0].value == "aktiv: keins", state_key


def _skript_mit_aenderung(state_key):
    import streamlit as st
    import stl_presets as P
    P.init_session_state_defaults()
    P.apply_preset(next(iter(__import__("stl_constants").PRESETS)))
    spec = P.SETTING_SPECS[state_key]
    alt = st.session_state[state_key]
    if spec.options:
        st.session_state[state_key] = next(o for o in spec.options if o != alt)
    elif isinstance(alt, str):
        st.session_state[state_key] = alt + "#"
    else:
        st.session_state[state_key] = alt + 1 if alt < spec.hi else alt - 1
    st.write("aktiv:", P.aktives_preset() or "keins")
