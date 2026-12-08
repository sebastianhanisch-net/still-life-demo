"""Orakel-Tests gegen die Definition: Höchstzahl und Zahl der Optima des Zeilen-DP (die Wahrheit der App) werden unabhängig neu bestimmt.

Drei unabhängige Wege, je nach Größe:
* n <= 4: alle 2^(n·n) Bretter, Stabilität mit scipy.ndimage.convolve (dritter Rechenweg, nicht der Schritt der App),
* n <= 7: HiGHS (Big-M) bzw. CP-SAT als Löser, n <= 6: Zahl der Optima per CP-SAT-Aufzählung,
* n <= 8: OEIS A055397 (Literaturwerte in stl_constants, Variante A).
Die Definition steht in der Moduldoku von stl_constants: A prüft den Ring um das Brett mit, B nur die Zellen im Brett."""

import numpy as np
import pytest
from scipy import ndimage

import stl_constants as C
import stl_core as K
from conftest import HAND_A, HAND_B

KERN = np.array([[[1, 1, 1], [1, 0, 1], [1, 1, 1]]])


def alle_bretter(n):
    k = np.arange(1 << (n * n), dtype=np.int64)
    return ((k[:, None] >> np.arange(n * n)) & 1).reshape(-1, n, n).astype(np.int8)


def enumerate_still(n, variant):
    """Zahl der Still Lifes je Zellenzahl auf allen Brettern: Nachbarsumme per ndimage.convolve, Regel direkt aus der Definition."""
    B = alle_bretter(n)
    P = np.pad(B, ((0, 0), (2, 2), (2, 2)))
    N = ndimage.convolve(P, KERN, mode="constant", cval=0)
    nxt = ((N == 3) | ((P == 1) & (N == 2))).astype(np.int8)
    if variant == "A":
        ok = (nxt[:, 1:-1, 1:-1] == P[:, 1:-1, 1:-1]).all(axis=(1, 2))
    else:
        ok = (nxt[:, 2:-2, 2:-2] == B).all(axis=(1, 2))
    zellen = B.reshape(len(B), -1).sum(axis=1)
    return {int(z): int(((zellen == z) & ok).sum()) for z in np.unique(zellen[ok])}


@pytest.mark.parametrize("variant", ["A", "B"])
@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_dp_gegen_aufzaehlung_aller_bretter(n, variant):
    e = enumerate_still(n, variant)
    r = K.row_dp(n, variant)
    assert r.maximum == max(e)
    assert r.count == e[max(e)]
    assert K.is_still(r.grid, variant) and int(r.grid.sum()) == r.maximum


def test_aufzaehlung_stimmt_mit_den_handwerten():
    assert max(enumerate_still(4, "A")) == HAND_A[4] == 8
    assert max(enumerate_still(4, "B")) == HAND_B[4] == 12
    assert enumerate_still(2, "A") == {0: 1, 4: 1}                     # nur das leere Brett und der Block


@pytest.mark.parametrize("variant", ["A", "B"])
def test_dp_gegen_handwerte(variant):
    soll = HAND_A if variant == "A" else HAND_B
    for n, m in soll.items():
        assert K.row_dp(n, variant).maximum == m


def test_dp_gegen_literatur_bis_n8():
    for n in range(1, C.N_DP_LIVE + 1):
        assert K.row_dp(n, "A").maximum == C.LITERATUR_A[n]


@pytest.mark.parametrize("variant", ["A", "B"])
@pytest.mark.parametrize("n", [5, 6, 7])
def test_dp_gegen_hights_und_cpsat(n, variant):
    import stl_models as M
    dp = K.row_dp(n, variant).maximum
    h = M.solve_highs(n, variant, 100)
    assert h["proven"] and h["value"] == dp
    c = M.solve_cpsat(n, variant, 100)
    assert c["proven"] and c["value"] == dp
    for lauf in (h, c):
        assert K.is_still(lauf["grid"], variant)                          # die gelieferten Muster sind wirklich Still Lifes


@pytest.mark.parametrize("variant", ["A", "B"])
@pytest.mark.parametrize("n", [4, 5, 6])
def test_zahl_der_optima_gegen_cpsat_aufzaehlung(n, variant):
    import stl_models as M
    r = K.row_dp(n, variant)
    assert M.count_optimal_cpsat(n, variant, r.maximum) == r.count


def test_zeitgrenze_null_stuerzt_nicht_ab_und_behauptet_nichts():
    import stl_models as M
    for r in (M.solve_highs(7, "A", 0.0), M.solve_cpsat(7, "A", 0.0), M.solve_cpsat(7, "A", 0.0, lin=2)):
        assert not r["proven"]
        if r["value"] is not None:
            assert r["value"] <= 28 and K.is_still(r["grid"], "A")


def test_lp_relaxation_big_m_von_hand_und_gleich_in_a_und_b():
    import stl_models as M
    assert abs(M.lp_relaxation(4, "A") - 12.75) < 1e-6                 # Plan B6 (Handbeispiel Teil 5)
    assert abs(M.lp_relaxation(8, "A") - 45.8144) < 1e-3
    for n in (4, 6):
        assert abs(M.lp_relaxation(n, "A") - M.lp_relaxation(n, "B")) < 1e-9
        assert M.lp_relaxation(n, "A") >= K.row_dp(n, "A").maximum


def test_milp_scipy_gleich_zeilen_dp():
    import stl_models as M
    for v in ("A", "B"):
        for n in (4, 5, 6):
            assert M.milp_value(n, v) == K.row_dp(n, v).maximum


def test_variante_b_mindestens_so_gut_wie_a():
    for n in range(1, 8):
        assert K.row_dp(n, "B").maximum >= K.row_dp(n, "A").maximum
