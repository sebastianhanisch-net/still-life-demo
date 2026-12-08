"""Szenarien über AppTest: was die Seite zu bekannten Eingaben tatsächlich zeigt (Verdikte aus den Zahlen, nicht nur „kein Fehler“)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import stl_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=240)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _preset(at, name):
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texte(at):
    return " ".join([e.value for e in at.info] + [e.value for e in at.warning] + [e.value for e in at.success] + [e.value for e in at.error] + [c.value for c in at.caption])


def test_standardansicht_zeigt_36_gegen_40_bei_n8():
    t = _texte(_app())
    assert "a(8) = 36" in t and "b(8) = 40" in t and "Variante B erlaubt 4 Zellen mehr" in t


def test_standardmuster_beehive_ist_still_life():
    at = _app()
    assert any("ist ein Still Life" in s.value for s in at.success)


def test_falle_preset_zeigt_das_b_muster_als_nur_in_b_still():
    at = _preset(_app(), "Falle: B-Optimum in der Ebene")
    assert any("nur in Variante B ein Still Life" in w.value for w in at.warning)
    assert any("a(6) = 18" in i.value and "b(6) = 24" in i.value for i in at.info)


def test_ohne_effekt_preset_n3_gleich():
    at = _preset(_app(), "Ohne Effekt: n = 3, A gleich B")
    assert any("in beiden Varianten gleich" in i.value for i in at.info)


def test_n12_rechnet_keine_zeilen_dp_und_nennt_den_literaturwert():
    at = _preset(_app(), "Lokalsuche, kurze Kette: n = 12")
    assert any("a(12) = 76" in i.value and "rechnet die Zeilen-DP hier nicht" in i.value for i in at.info)


def test_ungueltiges_muster_gibt_warnung_statt_fehler():
    at = _app()
    at.sidebar.text_area(key="muster_text").set_value("##\n#").run()
    assert not at.exception
    assert any(w.value.startswith("Eigenes Muster:") for w in at.warning)


def test_blinker_ist_kein_still_life():
    at = _app()
    at.sidebar.text_area(key="muster_text").set_value("###").run()
    assert any("ist kein Still Life" in e.value for e in at.error)


def test_bearbeiten_des_textfelds_setzt_auswahl_auf_eigenes_muster():
    at = _app()
    at.sidebar.text_area(key="muster_text").set_value("##\n##").run()
    assert at.sidebar.selectbox(key="beispiel_select").value == C.EIGENES_MUSTER
