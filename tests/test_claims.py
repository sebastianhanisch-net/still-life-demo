"""Aussagen der App und der README als Tests (Zahl -> Test). Zeilen-DP bis n = 8 wird hier neu gerechnet, n = 9 steht im Erzeugerskript.

Teil 1: Aussagen über die Regel (live gerechnet). Teil 2: Aussagen über die eingefrorenen Messungen (README-Abschnitt „Befunde“)."""

import numpy as np
import pytest

import stl_constants as C
import stl_core as K
import stl_evaluation as E


@pytest.fixture(scope="module")
def ref():
    return E.load_referenz()


@pytest.fixture(scope="module")
def dp():
    """Zeilen-DP bis n = 8, beide Varianten: {(Variante, n): (Maximum, Zahl der Optima)}."""
    return {(v, n): (lambda r: (r.maximum, r.count))(K.row_dp(n, v)) for v in ("A", "B") for n in range(1, C.N_DP_LIVE + 1)}


# ---------------------------------------------------------------- Teil 1: die Regel
def test_a_gleich_b_genau_bei_n_1_2_3_5(dp, ref):
    gleich = [n for n in range(1, C.N_DP_FROZEN + 1) if (dp[("A", n)][0] if n <= 8 else ref["dp"]["A"]["9"]["max"]) == (dp[("B", n)][0] if n <= 8 else ref["dp"]["B"]["9"]["max"])]
    assert gleich == [1, 2, 3, 5]                                         # „bei n = 1, 2, 3 und 5 sind A und B gleich“ (README, App)
    assert (dp[("A", 4)][0], dp[("B", 4)][0]) == (8, 12)                  # „ab n = 4 meist verschiedene Höchstwerte (n = 4: 8 gegen 12)“


def test_n3_beide_varianten_je_6_zellen_und_2_optima(dp):
    assert dp[("A", 3)] == dp[("B", 3)] == (6, 2)


def test_falle_b_bei_n6(dp):
    assert (dp[("A", 6)][0], dp[("B", 6)][0]) == (18, 24)                  # Preset „Falle“ und Grenzentabelle
    g = K.parse_muster(C.FALLE_B_TEXT)[0]
    assert int(g.sum()) == 24 and K.is_still(g, "B") and not K.is_still(g, "A")
    assert {c[2] for c in K.changed_cells(g, "A")} == {"geboren"}         # in A: nur Geburten, außerhalb des Bretts


def test_zeilen_dp_aufwand_waechst_wie_8_hoch_n():
    for n in (2, 3, 4, 5):
        assert K.good_triples(n, "A").size == 8 ** n                       # Tabelle der Zeilentripel: (2^n)^3 Einträge (App: „etwa 8^n“)


def test_klauselzahl_ist_134_und_wahrheitstafel_stimmt():
    assert len(K.clauses_for_cell()) == 70 + 8 + 56 == 134
    assert K.truth_table_mismatches() == (0, 284)


def test_dichte_der_literaturtabelle():
    """Experiment 6 und Grenzentabelle: a(n) ÷ n² liegt bei den meisten n der Tabelle über 1/2, bei n = 4 und 6 genau bei 1/2, bei n = 1 darunter."""
    ueber = [n for n, a in C.LITERATUR_A.items() if a > n * n / 2]
    gleich = [n for n, a in C.LITERATUR_A.items() if a == n * n / 2]
    unter = [n for n, a in C.LITERATUR_A.items() if a < n * n / 2]
    assert gleich == [4, 6] and unter == [1] and set(ueber) == set(C.LITERATUR_A) - {1, 4, 6}
    assert abs(36 / 64 - 0.5625) < 1e-12                                    # Grenzentabelle: „n = 8: 36 ÷ 64 = 0,56“


@pytest.mark.parametrize("n", [4, 6, 8, 10, 12])
def test_streifenmuster_gerades_n_fixpunkt_auf_dem_torus_dichte_halb(n):
    s = K.stripes(n)
    assert K.is_fixed_on_torus(s) and K.density(s) == 0.5 and not K.is_still(s, "B")


@pytest.mark.parametrize("n", [5, 7, 9, 11])
def test_streifenmuster_ungerades_n_kein_fixpunkt(n):
    s = K.stripes(n)
    assert not K.is_fixed_on_torus(s)


def test_torus_schritt_ist_der_mengenschritt_modulo_n():
    """Zweiter Weg für den Torus: Mengenschritt mit Nachbarn modulo n gegen step_life_torus."""
    rng = np.random.default_rng(11)
    for _ in range(20):
        n = int(rng.integers(4, 8))
        g = (rng.random((n, n)) < 0.4).astype(np.int8)
        live = {(i, j) for i in range(n) for j in range(n) if g[i, j]}
        neu = set()
        for i in range(n):
            for j in range(n):
                k = sum((((i + a) % n, (j + b) % n) in live) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)
                if k == 3 or (k == 2 and (i, j) in live):
                    neu.add((i, j))
        assert neu == {(i, j) for i in range(n) for j in range(n) if K.step_life_torus(g)[i, j]}


def test_literatur_a_bis_n9_gleich_zeilen_dp(dp, ref):
    for n in range(1, 9):
        assert dp[("A", n)][0] == C.LITERATUR_A[n]
    assert ref["dp"]["A"]["9"]["max"] == C.LITERATUR_A[9] == 43


# ---------------------------------------------------------------- Teil 2: eingefrorene Messungen (README „Befunde“)
def lauf(ref, variant, n, loeser):
    return E.runs(ref, variant, n, loeser)


def test_a_highs_beweist_bis_n10_und_nicht_n11_n12(ref):
    for n in range(4, 11):
        rs = lauf(ref, "A", n, "highs")
        assert rs and all(r["proven"] and r["value"] == C.LITERATUR_A[n] for r in rs), n
    for n in (11, 12):
        r = lauf(ref, "A", n, "highs")[0]
        assert not r["proven"] and r["value"] == C.LITERATUR_A[n]                           # gefunden, nicht bewiesen
        assert (n, E.bound_int(r["bound"])) in {(11, 70), (12, 84)}                         # Schranken 70 und 84 nach 600 s


def test_a_cpsat_standard_beweist_bis_n8_und_ab_n9_nichts(ref):
    for n in range(4, 9):
        assert all(r["proven"] for r in lauf(ref, "A", n, "cpsat")), n
    for n in range(9, 13):
        r = lauf(ref, "A", n, "cpsat")[0]
        assert not r["proven"] and E.bound_int(r["bound"]) == n * n and r["tlim"] == 600     # obere Schranke bleibt n²


def test_a_cpsat_lin2_beweist_n9_und_n10_aber_nicht_n11_n12(ref):
    for n in range(4, 11):
        assert all(r["proven"] for r in lauf(ref, "A", n, "cpsat_lin2")), n
    assert [E.bound_int(lauf(ref, "A", n, "cpsat_lin2")[0]["bound"]) for n in (11, 12)] == [72, 86]
    assert not any(lauf(ref, "A", n, "cpsat_lin2")[0]["proven"] for n in (11, 12))


def test_a_literaturwert_gefunden_n11_von_allen_n12_nicht_von_lin2(ref):
    """Änderung gegenüber dem Plan: dort fand CP-SAT bei n = 11 und 12 nur 63 und 75; hier (Modell mit festgelegtem d) findet es bei n = 11 die 64."""
    for n in range(4, 11):
        for s in C.LOESER:
            assert all(r["value"] == C.LITERATUR_A[n] for r in lauf(ref, "A", n, s)), (n, s)
    assert [lauf(ref, "A", 11, s)[0]["value"] for s in C.LOESER] == [64, 64, 64]
    assert [lauf(ref, "A", 12, s)[0]["value"] for s in C.LOESER] == [76, 76, 75]
    assert lauf(ref, "A", 12, "cpsat_lin2")[0]["first_lit_s"] is None


def test_n8_alle_drei_beweisen_mit_sehr_verschiedenem_aufwand(ref):
    c, l2, h = (lauf(ref, "A", 8, s) for s in ("cpsat", "cpsat_lin2", "highs"))
    assert all(r["proven"] and r["tlim"] == 170 for r in c + l2 + h) and len(c) == len(l2) == len(h) == 3
    assert (min(r["conflicts"] for r in c), max(r["conflicts"] for r in c)) == (355_306, 363_107)
    assert (min(r["conflicts"] for r in l2), max(r["conflicts"] for r in l2)) == (1_178, 1_399)
    assert (min(r["nodes"] for r in h), max(r["nodes"] for r in h)) == (1_463, 2_278)
    kleinstes = min(r["conflicts"] for r in c) / max(r["conflicts"] for r in l2)
    groesstes = max(r["conflicts"] for r in c) / min(r["conflicts"] for r in l2)
    assert round(kleinstes) == 254 and round(groesstes) == 308                                # „das 254- bis 308-fache der Konflikte“ (Konflikte, kein Zeitvergleich)


def test_n9_drei_zufalls_seeds_der_loeser(ref):
    assert [r["seed"] for r in lauf(ref, "A", 9, "highs")] == [0, 1, 2] == [r["seed"] for r in lauf(ref, "A", 9, "cpsat_lin2")]
    assert len(lauf(ref, "A", 9, "cpsat")) == 1 and all(len(lauf(ref, "A", n, s)) == 1 for n in (10, 11, 12) for s in C.LOESER)


def test_b_beweise_und_schranken(ref):
    for s in ("highs", "cpsat_lin2"):
        for n, wert in ((9, 48), (10, 60)):
            r = lauf(ref, "B", n, s)[0]
            assert r["proven"] and r["value"] == wert and r["tlim"] == 300, (n, s)
    for n, wert in ((9, 48), (10, 60)):
        r = lauf(ref, "B", n, "cpsat")[0]
        assert not r["proven"] and r["value"] == wert and E.bound_int(r["bound"]) == n * n   # Standard: Wert gefunden, Schranke n²
    assert ref["dp"]["B"]["9"]["max"] == 48                                                   # b(9) auch von der Zeilen-DP bestätigt; b(10) nur Löserauskunft


def test_b_ist_fuer_highs_leichter_als_a(ref):
    for n in (9, 10):
        assert lauf(ref, "B", n, "highs")[0]["nodes"] < lauf(ref, "A", n, "highs")[0]["nodes"] / 8       # Knoten, gleiche Einheit (n = 9: 3 458 gegen 30 274)
        assert lauf(ref, "B", n, "highs")[0]["seconds"] < lauf(ref, "A", n, "highs")[0]["seconds"] / 5


def test_lokalsuche_2_mio_schritte_lambda_2(ref):
    erwartet = {9: (0.979, 43, 4), 10: (0.981, 54, 7), 11: (0.930, 62, 0), 12: (0.942, 75, 0)}     # Mittel ÷ Literaturwert, Maximum, Treffer von 20
    for n, (verh, maxi, hits) in erwartet.items():
        c = E.sa_cell(ref, "A", n, 2, 2_000_000)
        assert len(c["values"]) == 20 and c["none_count"] == 0
        assert round(c["mean_all"] / C.LITERATUR_A[n], 3) == verh and c["max"] == maxi and c["hits"] == hits


def test_lokalsuche_zehn_mio_schritte_sechs_seeds(ref):
    for n, mittel in ((10, 53.5), (12, 73.833)):
        c = E.sa_cell(ref, "A", n, 2, 10_000_000)
        assert c["seeds"] == list(range(100, 106)) and abs(c["mean_all"] - mittel) < 1e-3


def test_lokalsuche_kurze_kette_viele_laeufe_ohne_muster(ref):
    ohne = {n: E.sa_cell(ref, "A", n, 2, 200_000)["none_count"] for n in (8, 9, 10, 11, 12)}
    assert ohne == {8: 1, 9: 4, 10: 11, 11: 12, 12: 16}
    assert E.sa_cell(ref, "A", 12, 1, 200_000)["none_count"] == 20                           # λ = 1, n = 12: kein einziger Lauf mit Muster


def test_lokalsuche_lambda_vergleich(ref):
    m = {(n, lam): E.sa_cell(ref, "A", n, lam, 2_000_000)["mean_all"] for n in (10, 12) for lam in (1, 2, 3)}
    assert m[(10, 3)] < m[(10, 2)] < m[(10, 1)]                                              # n = 10: λ = 3 am schwächsten
    assert m[(12, 1)] < m[(12, 3)] < m[(12, 2)]                                              # n = 12: λ = 1 verfehlt in der Hälfte der Läufe jedes Muster
    assert E.sa_cell(ref, "A", 12, 1, 2_000_000)["none_count"] == 10


def test_lokalsuche_variante_b(ref):
    c9, c10 = E.sa_cell(ref, "B", 9, 2, 2_000_000), E.sa_cell(ref, "B", 10, 2, 2_000_000)
    assert (c9["max"], c10["max"]) == (48, 58)                                                # b(10) = 60 wird von keinem der 20 Läufe erreicht
    assert 60 not in c10["values"] and c10["values"].count(58) == sum(v == 58 for v in c10["values"])


def test_greedy_schwacher_vergleichswert(ref):
    g = ref["greedy"]
    assert (g["12"]["mean"], g["12"]["max"]) == (39.65, 47) and g["12"]["runs"] == 40
    assert ref["bibliothek_stuecke"] == 35
    assert g["12"]["mean"] < E.sa_cell(ref, "A", 12, 2, 2_000_000)["mean_all"]


def test_lp_big_m_verhaeltnisse(ref):
    for k, verh in ((8, 1.27), (9, 1.33), (10, 1.29), (11, 1.31), (12, 1.30)):
        e = ref["lp"][str(k)]
        opt = C.LITERATUR_A[k]
        assert round(e["lp"] / opt, 2) == verh
    assert (ref["lp"]["4"]["lp"], ref["lp"]["8"]["lp"]) == (12.75, 45.8144)
    assert [ref["lp"][str(k)]["wurzel"] for k in (6, 8, 9, 10)] == [22.0, 39.0, 49.0, 61.0]


def test_zweig_jede_loesereinstellung_und_variante_kommt_vor(ref):
    for v in ("A", "B"):
        for s in C.LOESER:
            assert {r["n"] for r in ref["loeser"] if r["variant"] == v and r["loeser"] == s} >= ({4, 5, 6, 7, 8, 9, 10, 11, 12} if v == "A" else {4, 5, 6, 7, 8, 9, 10}), (v, s)
    for v in ("A", "B"):
        assert {r["proven"] for r in ref["loeser"] if r["variant"] == v} == {True, False}, v          # keine Nullspalte: je Variante beide Ausgänge vorhanden
    for s in ("cpsat", "cpsat_lin2"):
        assert {r["proven"] for r in ref["loeser"] if r["loeser"] == s} == {True, False}, s


def test_zahlen_der_readme_stehen_in_der_eingefrorenen_tabelle(ref):
    """Einzelzahlen der README-Tabelle (Konflikte, Knoten, Sekunden, Schranken) gegen referenz.json; eingefroren, nicht neu gemessen."""
    def r(v, n, s, i=0):
        return lauf(ref, v, n, s)[i]
    assert [x["nodes"] for x in lauf(ref, "A", 9, "highs")] == [30_274, 31_827, 24_880]
    assert [round(x["seconds"], 1) for x in lauf(ref, "A", 9, "highs")] == [90.7, 110.4, 78.8]
    assert [x["conflicts"] for x in lauf(ref, "A", 9, "cpsat_lin2")] == [62_674, 71_424, 63_028]
    assert [round(x["seconds"], 1) for x in lauf(ref, "A", 9, "cpsat_lin2")] == [110.4, 124.7, 102.1]
    assert (r("A", 10, "highs")["nodes"], round(r("A", 10, "highs")["seconds"], 1)) == (86_054, 304.5)
    assert (r("A", 10, "cpsat_lin2")["conflicts"], round(r("A", 10, "cpsat_lin2")["seconds"], 1)) == (91_163, 198.1)
    assert [round(x["seconds"], 1) for x in lauf(ref, "A", 8, "cpsat")] == [13.3, 13.4, 13.5]
    assert [round(r("A", n, s)["first_lit_s"], 1) for n, s in ((11, "highs"), (11, "cpsat"), (11, "cpsat_lin2"), (12, "highs"), (12, "cpsat"))] == [10.9, 40.1, 54.6, 15.3, 23.2]
    assert [(E.bound_int(r("A", n, "cpsat")["bound"])) for n in (9, 10, 11, 12)] == [81, 100, 121, 144]
    assert [(round(r("B", n, s)["seconds"], 1), r("B", n, s).get("nodes", r("B", n, s).get("conflicts"))) for n, s in ((9, "highs"), (10, "highs"), (9, "cpsat_lin2"), (10, "cpsat_lin2"))] == [
        (9.7, 3_458), (11.9, 3_059), (7.1, 8_665), (30.3, 22_953)]
    assert [E.bound_int(r("B", n, "cpsat")["bound"]) for n in (9, 10)] == [81, 100]
    assert [ref["dp"]["A"][str(n)]["count"] for n in range(1, 10)] == [1, 1, 2, 3, 1, 48, 2, 1, 76]
    assert [ref["dp"]["B"][str(n)]["count"] for n in range(1, 10)] == [1, 1, 2, 1, 1, 1, 48, 1, 620]
    assert [ref["dp"]["B"][str(n)]["max"] for n in range(1, 10)] == [0, 4, 6, 12, 16, 24, 30, 40, 48]
    assert E.sa_cell(ref, "A", 10, 2, 10_000_000)["hits"] == 3
    assert [E.sa_cell(ref, "A", 10, lam, 2_000_000)["mean_all"] for lam in (1, 2, 3)] == [53.25, 52.95, 51.3]
    assert [E.sa_cell(ref, "A", 12, lam, 2_000_000)["mean_all"] for lam in (1, 2, 3)] == [36.6, 71.6, 70.7]
    assert (E.sa_cell(ref, "B", 9, 2, 2_000_000)["mean_all"], E.sa_cell(ref, "B", 10, 2, 2_000_000)["mean_all"]) == (47.65, 56.05)
    assert 6.0 <= ref["dp"]["A"]["9"]["seconds"] <= 7.0                                                   # Band: „6,3 s lokal“ hängt an Rechner und Last
