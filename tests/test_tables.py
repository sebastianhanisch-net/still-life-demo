"""Eingefrorene Tabellen (referenz.json): Aufbau, innere Widerspruchsfreiheit und Neurechnung der billigen Teile.

Konflikt-, Knoten- und Sekundenzahlen hängen an Plattform, Löserversion und Last und werden hier nie verlangt; geprüft wird, was aus der Definition folgt
(Muster besteht den Prüfer, Wert <= Schranke, bewiesen heißt Wert gleich Schranke, Zeilen-DP und Literatur stimmen überein)."""

import numpy as np
import pytest

import stl_constants as C
import stl_core as K
import stl_evaluation as E
import stl_sa as S


@pytest.fixture(scope="module")
def ref():
    return E.load_referenz()


def test_aufbau_und_meta(ref):
    assert {"meta", "literatur", "dp", "lp", "greedy", "klauseln", "loeser", "sa"} <= set(ref)
    assert ref["meta"]["stand"] and ref["meta"]["python"] and ref["meta"]["ortools"] and ref["meta"]["scipy"]


def test_zeilen_dp_eingefroren_gegen_literatur_und_live(ref):
    for n in range(1, C.N_DP_FROZEN + 1):
        assert ref["dp"]["A"][str(n)]["max"] == C.LITERATUR_A[n]
    for v in ("A", "B"):
        for n in range(1, 7):                                     # billig neu gerechnet; n = 7, 8 prüft tests/test_oracle_still_life.py gegen Handwerte und Löser
            e = ref["dp"][v][str(n)]
            r = K.row_dp(n, v)
            assert (r.maximum, r.count) == (e["max"], e["count"])
        assert [ref["dp"][v][str(n)]["max"] for n in range(1, 10)] == sorted(ref["dp"][v][str(n)]["max"] for n in range(1, 10))   # wächst mit n
    assert ref["dp"]["B"]["9"]["max"] >= ref["dp"]["A"]["9"]["max"]


def test_literatur_in_tabelle_gleich_konstanten(ref):
    assert {int(k): v for k, v in ref["literatur"]["a"].items()} == C.LITERATUR_A


def test_loeserlaeufe_innere_widerspruchsfreiheit(ref):
    assert ref["loeser"]
    for r in ref["loeser"]:
        schluessel = (r["variant"], r["n"], r["loeser"], r["seed"])
        assert r["verified"] and r["loeser"] in C.LOESER and r["variant"] in C.VARIANTS, schluessel
        if r["grid"] is not None:
            g = K.parse_muster(r["grid"])[0]
            assert K.is_still(g, r["variant"]) and int(g.sum()) == r["value"], schluessel     # das Muster besteht den Prüfer
        if r["bound"] is not None:
            assert E.bound_int(r["bound"]) >= r["value"], schluessel                           # Wert <= obere Schranke
        if r["proven"]:
            assert E.bound_int(r["bound"]) == r["value"] and r["status"].upper() == "OPTIMAL", schluessel
        else:
            assert r["status"].upper() != "OPTIMAL", schluessel
        if r["variant"] == "A":
            assert r["value"] <= C.LITERATUR_A[r["n"]], schluessel                              # nie über dem bewiesenen Optimum
        dp = E.dp_frozen(ref, r["variant"], r["n"])
        if dp is not None:
            assert r["value"] <= dp[0], schluessel
            if r["proven"]:
                assert r["value"] == dp[0], schluessel                                          # bewiesener Wert gleich Zeilen-DP
        if r["first_lit_s"] is not None:
            assert 0 <= r["first_lit_s"] <= r["seconds"] + 1.0, schluessel
        assert ("nodes" in r) != ("conflicts" in r), schluessel                                 # genau eine Zähleinheit


def test_loeser_ereignisse_wachsen(ref):
    for r in ref["loeser"]:
        werte = [v for _, v in r["events"]]
        zeiten = [t for t, _ in r["events"]]
        assert werte == sorted(werte) and zeiten == sorted(zeiten)
        if r["value"] is not None:
            assert werte and werte[-1] == r["value"]


def test_lokalsuche_zellen(ref):
    assert ref["sa"]
    for c in ref["sa"]:
        v = c["values"]
        assert c["seeds"] == list(C.SA_SEEDS[: len(v)]) and c["verified"]
        assert c["none_count"] == v.count(0) and c["max"] == max(v)
        assert abs(c["mean_all"] - float(np.mean(v))) < 1e-3 + 1e-3 * abs(c["mean_all"])
        if c["variant"] == "A":
            assert c["hits"] == v.count(C.LITERATUR_A[c["n"]]) and max(v) <= C.LITERATUR_A[c["n"]]
        else:
            assert c["hits"] is None
            dp = E.dp_frozen(ref, "B", c["n"])
            assert dp is None or max(v) <= dp[0]


def test_lokalsuche_zwei_ketten_neu_gerechnet(ref):
    """Zwei eingefrorene Ketten (n = 8, 200 000 Schritte) bitgleich neu: der Zufallsstrom ist plattformfest, die Akzeptanz vergleicht nur mit u."""
    z = E.sa_cell(ref, "A", 8, 2, 200_000)
    assert z is not None
    for seed, wert in list(zip(z["seeds"], z["values"]))[:2]:
        assert S.anneal(8, "A", 200_000, lam=2, seed=seed, T0=C.SA_T0, T1=C.SA_T1).value == wert


def test_lp_und_wurzel(ref):
    for k, e in ref["lp"].items():
        n = int(k)
        opt = E.dp_frozen(ref, "A", n)[0] if E.dp_frozen(ref, "A", n) else C.LITERATUR_A[n]
        assert e["lp"] >= opt - 1e-6 and abs(e["lp"] - e["lp_b"]) < 1e-6                         # Relaxation liegt über dem Optimum, A und B gleich
        if e["wurzel"] is not None:
            assert opt <= e["wurzel"] <= e["lp"] + 1e-6                                          # Schranke nach dem Wurzelknoten dazwischen


def test_lp_klein_neu_gerechnet(ref):
    import stl_models as M
    for n in (4, 5, 6):
        assert abs(M.lp_relaxation(n, "A") - ref["lp"][str(n)]["lp"]) < 1e-3


def test_greedy_und_klauseln(ref):
    for k, g in ref["greedy"].items():
        assert g["runs"] == len(g["values"]) and g["max"] == max(g["values"])
        assert abs(g["mean"] - float(np.mean(g["values"]))) < 0.01
        assert g["max"] <= C.LITERATUR_A[int(k)]
    assert ref["klauseln"] == {"je_zelle": 134, "belegungen": 512, "erfuellend": 284, "abweichungen": 0}


def test_milp_klein_gleich_zeilen_dp(ref):
    for k, w in ref["milp_klein"].items():
        assert w == ref["dp"][k[0]][k[1:]]["max"]


def test_tabelle_gleich_rohdaten():
    """referenz.json ist aus tools/rohdaten ableitbar (keine Handarbeit in der Tabelle)."""
    import stl_make_tables as T
    ref = E.load_referenz()
    abgeleitet = T.derive_from_raw()
    assert ref["loeser"] == abgeleitet["loeser"] and ref["sa"] == abgeleitet["sa"]
