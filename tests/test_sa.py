"""Lokalsuche (stl_sa.anneal): Einheiten und Orakel.

Referenz: eine langsame Fassung, die dieselbe Kette mit den Einheiten aus stl_core (`delta_flip`, `accept`, `cooling_ratio`, `violations`)
und der Klasse SplitMix64 rechnet. Sie bewertet jede Änderung voll neu; die schnelle Fassung rechnet inkrementell und mit eingebautem Zufallsstrom."""

import math

import numpy as np
import pytest

import stl_core as K
import stl_sa as S
from stl_rng import SplitMix64


def referenz_kette(n, variant, steps, lam, seed, T0=1.5, T1=0.35):
    """Gleiche Kette wie `anneal`, aber Schritt für Schritt über die Einheiten und mit voller Neubewertung."""
    g = np.zeros((n, n), dtype=np.int8)
    rng = SplitMix64(seed)
    ratio = K.cooling_ratio(steps, T0, T1)
    T = T0
    V = live = best = 0
    best_g = None
    for _ in range(steps):
        cell = rng.below(n * n)
        i, j = divmod(cell, n)
        d = -1 if g[i, j] else 1
        dV = K.delta_flip(g, i, j, variant)
        dE = -d + lam * dV
        u = rng.random() if dE > 0 else 0.0
        if K.accept(dE, T, u):
            g[i, j] ^= 1
            V += dV
            live += d
            assert V == K.violations(g, variant) and live == int(g.sum())          # volle Neubewertung stimmt mit der Fortschreibung überein
            if V == 0 and live > best:
                best, best_g = live, g.copy()
        T *= ratio
    return best, best_g


@pytest.mark.parametrize("variant", ["A", "B"])
@pytest.mark.parametrize("n,seed", [(4, 1), (5, 2), (6, 3)])
def test_schnelle_fassung_gleich_langsamer_referenz(n, seed, variant):
    steps = 1500
    r = S.anneal(n, variant, steps, lam=2, seed=seed)
    best, best_g = referenz_kette(n, variant, steps, 2, seed)
    assert r.value == best
    assert (r.grid is None) == (best_g is None)
    if best_g is not None:
        assert np.array_equal(r.grid, best_g)


def test_zusaetzliche_gleichheit_mit_lam_1_und_3():
    for lam in (1, 3):
        r = S.anneal(5, "A", 1200, lam=lam, seed=7)
        best, best_g = referenz_kette(5, "A", 1200, lam, 7)
        assert r.value == best and (best_g is None or np.array_equal(r.grid, best_g))


def test_gleicher_zufalls_seed_gleiches_muster_anderer_seed_anderer_verlauf():
    a = S.anneal(7, "A", 5000, 2, 11)
    b = S.anneal(7, "A", 5000, 2, 11)
    c = S.anneal(7, "A", 5000, 2, 12)
    assert a.value == b.value and a.trace == b.trace and np.array_equal(a.grid, b.grid)
    assert a.trace != c.trace


@pytest.mark.parametrize("variant", ["A", "B"])
def test_jedes_gemerkte_muster_besteht_den_pruefer_und_die_zahl_stimmt(variant):
    for seed in range(6):
        r = S.anneal(6, variant, 20_000, 2, seed)
        if r.grid is not None:
            assert K.is_still(r.grid, variant)
            assert int(r.grid.sum()) == r.value > 0
        else:
            assert r.value == 0


def test_wert_null_heisst_kein_zulaessiges_muster():
    r = S.anneal(12, "A", 50, 2, 100)           # 50 Schritte reichen für kein nichtleeres Muster
    assert r.value == 0 and r.grid is None


def test_n_gleich_1_hat_kein_nichtleeres_still_life():
    r = S.anneal(1, "A", 2000, 2, 3)
    assert r.value == 0 and r.grid is None


def test_trace_hat_zwanzig_kontrollpunkte_und_waechst_nicht_ab():
    r = S.anneal(6, "A", 20_000, 2, 1)
    assert [s for s, _ in r.trace] == [1000 * k for k in range(1, 21)]
    werte = [b for _, b in r.trace]
    assert werte == sorted(werte) and werte[-1] == r.value


def test_nullschritte_und_ein_schritt():
    assert S.anneal(5, "A", 0, 2, 1).value == 0
    assert S.anneal(5, "A", 1, 2, 1).value == 0       # ein einzelnes Aufleben ist verletzt (die Zelle stirbt)


def test_akzeptanzregel_von_hand():
    assert K.accept(0, 1.0, 0.999)                     # Gleichstand wird immer angenommen
    assert K.accept(-3, 1.0, 0.999)
    assert math.isclose(math.exp(-1 / 1.5), 0.5134171, rel_tol=1e-6)
    assert K.accept(1, 1.5, 0.5134)                    # 0,5134 < 0,51342
    assert not K.accept(1, 1.5, 0.5135)
    assert not K.accept(2, 0.35, 0.0034)               # exp(-2/0,35) = 0,00331


def test_abkuehlung_geometrisch_endet_bei_t1():
    steps = 2_000_000
    ratio = K.cooling_ratio(steps, 1.5, 0.35)
    assert 0.999999 < ratio < 1
    assert abs(1.5 * ratio ** (steps - 1) - 0.35) < 1e-9
    assert K.cooling_ratio(1, 1.5, 0.35) == 0.35 / 1.5   # ein Schritt: Faktor ohne Division durch 0


def test_energie_von_hand():
    assert K.energy(4, 0, 2) == -4                       # Block ohne Verletzung
    assert K.energy(1, 1, 2) == 1                        # Einzelzelle: -1 + 2 · 1
