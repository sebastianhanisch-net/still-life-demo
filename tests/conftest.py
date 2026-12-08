"""Gemeinsame Fixtures und Hilfen: Pfade (Wurzel und tools/), Mini-Instanzen von Hand (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import stl_core as K  # noqa: E402

# Handbeispiele (Zellen je Muster, von Hand gezählt): Name -> (Zellenzahl, Zeilen als Text)
HAND_MUSTER = {
    "Block": 4, "Tub": 4, "Boat": 5, "Beehive": 6, "Ship": 6, "Loaf": 7, "Pond": 8,
}
# Maxima je n aus der Handrechnung des Plans (Aufzählung bis n = 4, Zeilen-DP darüber; OEIS A055397 bestätigt A bis n = 12)
HAND_A = {1: 0, 2: 4, 3: 6, 4: 8, 5: 16, 6: 18, 7: 28}
HAND_B = {1: 0, 2: 4, 3: 6, 4: 12, 5: 16, 6: 24, 7: 30}


@pytest.fixture
def mini():
    """Das Beehive: 6 Zellen im 3 × 4-Feld, Still Life in A und B (Handrechnung: jede lebende Zelle hat 2 oder 3 Nachbarn, jede tote nicht genau 3)."""
    return K.parse_muster(".##.\n#..#\n.##.")[0]


@pytest.fixture
def ring4():
    """Der Ring 4 × 4 (12 Zellen): in B das einzige Optimum bei n = 4, in A kein Still Life (acht Geburten außerhalb)."""
    g = np.ones((4, 4), dtype=np.int8)
    g[1:3, 1:3] = 0
    return g
