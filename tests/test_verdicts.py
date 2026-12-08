"""Verdikte und Formatierung (reine Funktionen): jeder Zweig mit Mini-Eingaben von Hand, ohne referenz.json und ohne Löser."""

import pytest

import stl_evaluation as E


def rec(**kw):
    base = dict(variant="A", n=10, loeser="cpsat", tlim=300.0, status="FEASIBLE", proven=False, value=54, bound=60.0, seconds=300.5, seed=0, conflicts=1_234_567)
    base.update(kw)
    return base


# ---------------------------------------------------------------- Formate
def test_zahlenformat_deutsch():
    assert E.de(1234.5, 1) == "1 234,5" and E.de(3.14159, 3) == "3,142" and E.de(12345, 0) == "12 345"
    assert E.ganz(2.6) == "3" and E.ganz(1_000_000) == "1 000 000"
    assert E.bound_int(54.0) == 54 and E.bound_int(53.9999999) == 54 and E.bound_int(54.4) == 54 and E.bound_int(None) is None


def test_zaehleinheit_und_luecke():
    assert E.counter_text({"conflicts": 1234}) == "1 234 Konflikte" and E.counter_text({"nodes": 77}) == "77 Knoten"
    assert E.gap_cells(rec()) == 6 and E.gap_cells(rec(bound=None)) is None and E.gap_cells(rec(value=None)) is None
    assert E.n_muster(1) == "1 optimales Muster" and E.n_muster(2) == "2 optimale Muster" and E.n_muster(0) == "0 optimale Muster"


# ---------------------------------------------------------------- Experiment 1
def test_regel_nicht_gerechnet():
    art, t = E.verdict_regel(10, None, None, None, None, 54)
    assert art == "info" and "a(10) = 54" in t and "rechnet die Zeilen-DP hier nicht" in t
    assert "kein Literaturwert" in E.verdict_regel(9, None, None, None, None, None)[1]


def test_regel_gleich_und_verschieden():
    art, t = E.verdict_regel(3, 6, 6, 1, 1, 6)
    assert art == "info" and "gleich" in t and "ändert hier nichts" in t
    art, t = E.verdict_regel(4, 8, 12, 1, 1, 8)
    assert "4 Zellen mehr" in t and "8" in t and "12" in t
    assert "2 optimale Muster" in E.verdict_regel(5, 16, 16, 2, 2, 16)[1]


def test_muster_drei_faelle():
    assert E.verdict_muster(2, 2, 4, True, True, [], [])[0] == "success"
    art, t = E.verdict_muster(4, 4, 12, False, True, [(-1, 1, "geboren"), (1, -1, "geboren")], [])
    assert art == "warning" and "nur in Variante B" in t and "2 Zellen außerhalb" in t
    art, t = E.verdict_muster(1, 3, 3, False, False, [(0, 0, "stirbt"), (0, 2, "stirbt"), (-1, 1, "geboren"), (1, 1, "geboren")], [(0, 0, "stirbt"), (0, 2, "stirbt"), (1, 1, "geboren")])
    assert art == "error" and "2 Zellen" in t and "1 werden geboren" in t and "1 Geburten im Ring" in t


# ---------------------------------------------------------------- Experiment 2
def test_schwierigkeit_bewiesen_und_nicht():
    art, t = E.verdict_schwierigkeit(rec(proven=True, bound=54.0, seconds=12.34), 54, [])
    assert art == "success" and "**bewiesen**" in t and "Zeilen-DP (exakt): 54" in t and "12,3 s" in t and "1 234 567 Konflikte" in t
    art, t = E.verdict_schwierigkeit(rec(), None, [rec(seed=0, seconds=290.0), rec(seed=1, seconds=300.0)])
    assert art == "warning" and "nicht bewiesen" in t and "Lücke 6 Zellen" in t and "0, 1" in t and "290,0 bis 300,0 s" in t and "Zeilen-DP" not in t
    h = {k: v for k, v in rec(loeser="highs", nodes=900, proven=True, bound=54.0).items() if k != "conflicts"}
    t = E.verdict_schwierigkeit(h, 54, [])[1]
    assert "900 Knoten" in t and "HiGHS" in t and "Konflikte" not in t


# ---------------------------------------------------------------- Experiment 3
def test_gefunden_zweige():
    art, t = E.verdict_gefunden(rec(proven=True, bound=54.0, first_lit_s=3.0), 54)
    assert art == "success" and "gefunden **und** bewiesen" in t and "3,0 s erstmals" in t
    assert "erstmals" not in E.verdict_gefunden(rec(proven=True, bound=54.0), 54)[1]
    art, t = E.verdict_gefunden(rec(first_lit_s=7.2), 54)
    assert art == "warning" and "beweist ihn aber nicht" in t and "7,2 s" in t and "Vermutung" in t
    assert "7,2 s" not in E.verdict_gefunden(rec(), 54)[1]
    t = E.verdict_gefunden(rec(value=52), 54)[1]
    assert "Differenz 2" in t and "weder den Literaturwert gefunden" in t
    t = E.verdict_gefunden(rec(variant="B"), None)[1]
    assert t.endswith("bester Wert 54, obere Schranke 60, Lücke 6 Zellen: nicht bewiesen.") and "Literaturwert" not in t
    assert "Lücke 0 Zellen" in E.verdict_gefunden(rec(variant="B", value=60), None)[1]


# ---------------------------------------------------------------- Experiment 4
def zelle(**kw):
    c = dict(variant="A", n=8, lam=2, steps=200_000, values=[36, 34, 0, 36], seeds=[100, 101, 102, 103], mean_all=26.5, none_count=1, max=36, hits=2)
    c.update(kw)
    return c


def test_lokalsuche_zweige():
    art, t = E.verdict_lokalsuche(1, 2, 1000, 100, 0, 0, None)
    assert art == "info" and "kein nichtleeres Still Life" in t
    art, t = E.verdict_lokalsuche(8, 2, 200_000, 100, 0, 36, zelle())
    assert art == "warning" and "kein nichtleeres zulässiges Muster" in t and "kein Fehler" in t
    art, t = E.verdict_lokalsuche(8, 2, 200_000, 100, 34, 36, zelle())
    assert art == "info" and "**34**" in t and "0,944" in t and "Mittel über alle Läufe 26,5" in t and "1 von 4" in t and "in 2 von 4 Läufen" in t
    assert "2 von 4 Läufen erreicht" in t
    t = E.verdict_lokalsuche(8, 2, 200_000, 100, 34, 36, zelle(hits=None))[1]
    assert t.endswith("bis 36.") and "erreicht" not in t
    assert "keine eingefrorene Verteilung" in E.verdict_lokalsuche(8, 3, 123, 100, 34, 36, None)[1]


# ---------------------------------------------------------------- Experiment 5 und 6
def test_lp_und_dichte():
    assert "Nenner 0" in E.verdict_lp(1, 0.0, 0, "Zeilen-DP", None)[1]
    t = E.verdict_lp(8, 52.5, 36, "Zeilen-DP", 40.0)[1]
    assert "52,50" in t and "1,46" in t and "Nach dem Wurzelknoten von HiGHS" in t and "40" in t
    assert "Wurzelknoten" not in E.verdict_lp(8, 52.5, 36, "Zeilen-DP", None)[1]
    art, t = E.verdict_dichte(8, True, False, 0.5)
    assert art == "info" and "Fixpunkt des Life-Schritts auf dem Torus" in t and "**kein** Still Life" in t and "0,500" in t
    art, t = E.verdict_dichte(5, False, False, 0.6)
    assert art == "warning" and "ungerader Seitenlänge" in t
    assert E.verdict_dichte(6, True, True, 0.5)[0] == "warning"


# ---------------------------------------------------------------- Texte aus Tabellen
def mini_ref(proven_all=True):
    def r(l, **kw):
        d = dict(variant="A", n=8, loeser=l, tlim=60, proven=proven_all, value=36, bound=36.0, seconds=1.0, seed=0)
        d.update(kw)
        return d
    return {"loeser": [r("cpsat", conflicts=100), r("cpsat", conflicts=300, seed=1, seconds=2.0), r("cpsat_lin2", conflicts=50), r("highs", nodes=7), r("highs", nodes=9, seed=1, seconds=3.0)],
            "sa": [{"variant": "A", "n": 8, "lam": 2, "steps": 200_000, "values": [30, 36], "mean_all": 33.0, "max": 36, "none_count": 0, "hits": 1, "seeds": [100, 101]}],
            "greedy": {"8": {"mean": 20.5, "max": 24, "runs": 20}},
            "dp": {"A": {"6": {"max": 18, "count": 1}, "8": {"max": 36, "count": 1}}, "B": {"6": {"max": 24, "count": 1}, "8": {"max": 40, "count": 3}}},
            "lp": {str(k): {"lp": 10.0 * k, "wurzel": None} for k in range(4, 13)}}


def test_gegenfall_und_falle():
    t = E.text_gegenfall_n8(mini_ref())
    assert "100 bis 300 Konflikte" in t and "7 bis 9 Knoten" in t and "50 Konflikte" in t and "1,0 bis 2,0 s" in t
    assert E.text_gegenfall_n8(mini_ref(False)) == ""
    ref = {"loeser": [rec(n=10, loeser="cpsat")]}
    assert "obere Schranke 60" in E.text_falle_cpsat(ref) and "ohne Beweis" in E.text_falle_cpsat(ref)
    assert E.text_falle_cpsat({"loeser": [rec(n=10, value=50)]}) == ""
    assert E.text_falle_cpsat({"loeser": []}) == ""


def test_vergleichswerte_greedy_lp_grenzen():
    ref = mini_ref()
    zeilen = E.vergleichswerte(ref, "A", 8)
    verf = [z["Verfahren"] for z in zeilen]
    assert any("HiGHS" in v for v in verf) and any("Simulated Annealing" in v for v in verf) and verf[-1].startswith("Literaturwert")
    assert [z["Wert"] for z in zeilen if "Literatur" in z["Verfahren"]] == ["36"]
    assert E.vergleichswerte(ref, "B", 8) == []                                  # keine B-Läufe, kein Literaturwert für B
    assert "Mittel 20,50, Maximum 24 über 20 Läufe" in E.text_greedy(ref, 8) and "nur für n = 4 bis 12" in E.text_greedy(ref, 3)
    rows = E.lp_rows(ref)
    assert [r["n"] for r in rows] == list(range(4, 13)) and rows[0]["opt_quelle"] == "Literaturwert (K)" and rows[0]["opt"] == 8
    md = E.grenzen_markdown(ref)
    assert "n = 6: 18 gegen 24" in md and "n = 8: 36 gegen 40" in md
