"""Kern (stl_core): Life-Schritt auf drei Wegen, Prüfer, Muster aus Text, Randfälle, Falle „außerhalb tot“, Torus.

Mini-Instanzen von Hand gerechnet (Handbeispiele des Plans). Der Mengen-Schritt in der unendlichen Ebene unten ist ein eigener, dritter Rechenweg."""

from collections import Counter

import numpy as np
import pytest

import stl_constants as C
import stl_core as K
from conftest import HAND_MUSTER


def step_set(live):
    """Ein Life-Schritt in der unendlichen Ebene auf einer Menge lebender Zellen (Geburt bei genau 3, Überleben bei 2 oder 3)."""
    cnt = Counter((x + dx, y + dy) for (x, y) in live for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
    return {c for c, k in cnt.items() if k == 3 or (k == 2 and c in live)}


def cells_of(grid):
    return {(i, j) for i in range(grid.shape[0]) for j in range(grid.shape[1]) if grid[i, j]}


@pytest.mark.parametrize("name,zellen", sorted(HAND_MUSTER.items()))
def test_bekannte_still_lifes_drei_wege(name, zellen):
    g = K.parse_muster(C.MUSTER[name])[0]
    assert int(g.sum()) == zellen                                   # von Hand gezählt
    assert step_set(cells_of(g)) == cells_of(g)                     # Weg 3: Mengen-Schritt in der Ebene
    assert K.is_still(g, "A") and K.is_still(g, "B")                # Weg 1 und 2 (Verschiebesummen, Schleife) im Prüfer


def test_blinker_und_gleiter_sind_keine_still_lifes():
    for name in ("Blinker (kein Still Life)", "Gleiter (kein Still Life)"):
        g = K.parse_muster(C.MUSTER[name])[0]
        assert not K.is_still(g, "A") and step_set(cells_of(g)) != cells_of(g)


def test_reihe_aus_drei_zellen_in_b_enden_sterben():
    g = np.array([[1, 1, 1]], dtype=np.int8)
    assert not K.is_still(g, "B")
    assert K.violations(g, "B") == 2                                 # die zwei Enden haben 1 Nachbarn, die Mitte hat 2 und bleibt


def test_violations_von_hand():
    assert K.violations(np.array([[1, 1], [1, 1]]), "A") == 0        # Block
    assert K.violations(np.array([[0, 0, 0], [0, 1, 0], [0, 0, 0]]), "A") == 1       # eine Zelle stirbt
    assert K.violations(np.array([[1, 1, 0], [0, 0, 0], [0, 0, 0]]), "A") == 2       # zwei Nachbarn: beide sterben, keine Geburt
    assert K.violations(np.array([[1, 1], [1, 0]]), "A") == 1                          # L: Geburt der vierten Zelle, die drei bleiben
    assert K.violations(np.array([[1, 1], [1, 0]]), "B") == 1


def test_zwei_wege_stimmen_auf_zufallsfeldern_ueberein():
    rng = np.random.default_rng(5)
    for _ in range(60):
        g = (rng.random((rng.integers(1, 7), rng.integers(1, 7))) < 0.45).astype(np.int8)
        assert np.array_equal(K.step_life(g), K.step_life_loop(g))


def test_torus_streifen_fixpunkt_bei_gerader_seitenlaenge():
    for n in (4, 6, 8):
        s = K.stripes(n)
        assert K.is_fixed_on_torus(s) and K.density(s) == 0.5
        assert not K.is_still(s, "B")                                 # als Brett mit totem Rand sterben die Spaltenenden
    assert not K.is_fixed_on_torus(K.stripes(5))                      # ungerade: am Rand stoßen zwei lebende Spalten zusammen
    assert not K.is_still(K.stripes(5), "B")


def test_ring_4x4_nur_in_b_still(ring4):
    assert K.is_still(ring4, "B") and not K.is_still(ring4, "A")
    ch = K.changed_cells(ring4, "A")
    assert len(ch) == 8 and all(c[2] == "geboren" for c in ch)        # zwei Geburten je Seite, alle außerhalb des Bretts
    assert all(not (0 <= i < 4 and 0 <= j < 4) for i, j, _ in ch)
    assert K.changed_cells(ring4, "B") == []


def test_parse_muster_und_rueckweg():
    g, err = K.parse_muster("##.\n#.#\n.#.")
    assert err is None and g.shape == (3, 3) and int(g.sum()) == 5
    assert K.muster_text(g) == "##.\n#.#\n.#."
    assert K.parse_muster("")[1] and K.parse_muster("##\n#")[1] and K.parse_muster("#?")[1]
    assert K.parse_muster("#" * 13)[1] and K.parse_muster("\n".join(["#"] * 13))[1]
    assert K.parse_muster("#" * 12)[1] is None


@pytest.mark.parametrize("variant", ["A", "B"])
def test_randfaelle_n_1_2_3(variant):
    assert K.is_still(np.zeros((1, 1)), variant)                      # das leere Brett ist immer still
    assert not K.is_still(np.ones((1, 1)), variant)                   # eine einzelne Zelle stirbt
    assert K.is_still(np.ones((2, 2)), variant)                       # der Block
    assert K.row_dp(1, variant).maximum == 0 and K.row_dp(2, variant).maximum == 4 and K.row_dp(3, variant).maximum == 6


def test_falle_b_muster_24_zellen_in_der_ebene_kein_still_life():
    g = K.parse_muster(C.FALLE_B_TEXT)[0]
    assert int(g.sum()) == 24 and K.is_still(g, "B") and not K.is_still(g, "A")
    born = [c for c in step_set(cells_of(g)) - cells_of(g) if not (0 <= c[0] < 6 and 0 <= c[1] < 6)]
    assert len(born) >= 1                                              # Geburten außerhalb des Bretts (Ebene)
    assert K.row_dp(6, "A").maximum == 18 and K.row_dp(6, "B").maximum == 24
    assert np.array_equal(K.row_dp(6, "B").grid, g)                    # das einzige B-Optimum bei n = 6 ist dieses Muster


def test_wahrheitstafel_der_klauseln():
    kl = K.clauses_for_cell()
    assert len(kl) == 134 == 70 + 8 + 56
    assert K.truth_table_mismatches(kl) == (0, 284)                    # 84 lebende (C(8,2) + C(8,3)) + 200 tote (256 - C(8,3)) Belegungen
    # Gegenprobe: eine fehlende Klausel lässt eine verbotene Belegung durch
    assert K.truth_table_mismatches(kl[1:])[0] > 0


def test_beispielmuster_der_app_sind_wie_beschriftet():
    for name, text in C.MUSTER.items():
        g = K.parse_muster(text)[0]
        if name.startswith("Ring"):
            continue                                                  # nur in B still, eigener Test unten
        assert K.is_still(g, "A") == ("kein Still Life" not in name), name
    ring = K.parse_muster(C.MUSTER["Ring 4 × 4 (Optimum in B)"])[0]
    assert K.is_still(ring, "B") and not K.is_still(ring, "A")


@pytest.mark.parametrize("variant", ["A", "B"])
def test_pruefer_gegen_mengenschritt_auf_300_zufallsfeldern(variant):
    """Dritter Weg: Mengen-Schritt in der unendlichen Ebene. A: ganze Ebene gleich; B: nur die Zellen im Brett gleich."""
    rng = np.random.default_rng(21 if variant == "A" else 22)
    n_still = 0
    for _ in range(300):
        h, w = int(rng.integers(1, 6)), int(rng.integers(1, 6))
        g = (rng.random((h, w)) < rng.choice([0.2, 0.4, 0.6])).astype(np.int8)
        live = cells_of(g)
        nxt = step_set(live)
        if variant == "A":
            soll = nxt == live
        else:
            soll = {c for c in nxt if 0 <= c[0] < h and 0 <= c[1] < w} == live
        assert K.is_still(g, variant) == soll
        n_still += soll
    assert n_still >= 3                                                # das Zufallsfeld trifft auch Still Lifes (sonst wäre der Test blind)


@pytest.mark.parametrize("variant", ["A", "B"])
def test_delta_bewertung_gleich_voller_neubewertung(variant):
    rng = np.random.default_rng(31)
    for _ in range(300):
        n = int(rng.integers(1, 7))
        g = (rng.random((n, n)) < 0.4).astype(np.int8)
        i, j = int(rng.integers(0, n)), int(rng.integers(0, n))
        h = g.copy()
        h[i, j] ^= 1
        assert K.delta_flip(g, i, j, variant) == K.violations(h, variant) - K.violations(g, variant)


@pytest.mark.parametrize("variant", ["A", "B"])
def test_drehung_und_spiegelung_eines_optimums_ist_ein_optimum(variant):
    for n in (4, 5, 6, 7):
        g = K.row_dp(n, variant).grid
        for h in (np.rot90(g), np.rot90(g, 2), np.rot90(g, 3), np.fliplr(g), np.flipud(g), g.T):
            assert K.is_still(h, variant) and int(h.sum()) == int(g.sum())


def test_a_waechst_mit_n_und_b_ist_nie_schlechter_live():
    a = [K.row_dp(n, "A").maximum for n in range(1, 9)]
    assert a == sorted(a)


def test_cell_lists_checked_cells():
    assert len(K.checked_cells(5, "A")) == 49 and len(K.checked_cells(5, "B")) == 25
