"""Konstanten: Regler-Grenzen, feste Annahmen, Literaturwerte, Beispielmuster, Farben und Presets.

Brett n x n, Zelle lebt oder ist tot. Variante A = „Ebene“ (alles außerhalb tot, der Ring um das Brett darf nichts gebären),
Variante B = nur Zellen im Brett werden geprüft. Ohne Angabe gilt A."""

N_MIN, N_MAX, DEFAULT_N = 1, 12, 8
N_DP_LIVE = 8                       # Zeilen-DP live nur bis hier (n = 8: 0,6 bis 0,8 s lokal); n = 9 steht in referenz.json
N_DP_FROZEN = 9
N_SA_MIN = 2                        # Lokalsuche ab n = 2 (bei n = 1 ist a(1) = 0: nichts zu suchen)
VARIANTS = ("A", "B")
VARIANT_NAMES = {"A": "A: Ebene (Ring um das Brett mitgeprüft)", "B": "B: nur Zellen im Brett geprüft"}
DEFAULT_VARIANT = "A"

LOESER = ("highs", "cpsat", "cpsat_lin2")
LOESER_NAMES = {
    "highs": "HiGHS (Big-M, ein Faden)",
    "cpsat": "CP-SAT, Standard-Parameter (ein Faden)",
    "cpsat_lin2": "CP-SAT, linearization_level = 2 (ein Faden)",
}
DEFAULT_LOESER = "highs"
LOESER_N = tuple(range(4, 13))      # Brettgrößen der eingefrorenen Löserläufe (Variante A)

LAMBDAS = (1, 2, 3)                 # Strafgewicht je verletzter Zelle
DEFAULT_LAMBDA = 2
SA_T0, SA_T1 = 1.5, 0.35            # geometrische Abkühlung (grob abgestimmt, Vormessung h5_tune: n = 8 und 10, 300 000 Schritte)
STEP_OPTIONS = (10_000, 20_000, 50_000, 100_000, 200_000, 500_000)   # Obergrenze 5·10^5 Schritte: etwa 2,5 s lokal
DEFAULT_STEPS = 200_000
SA_FROZEN_STEPS = (200_000, 2_000_000, 10_000_000)
SA_SEEDS = tuple(range(100, 120))   # Zufalls-Seeds der eingefrorenen Verteilungen (20 Läufe)
SEED_MAX, DEFAULT_SEED = 999_999, 100

# OEIS A055397 (Stufe K: Kurzfassung der Seite gelesen, vor Veröffentlichung am Original prüfen). Nur n bis 12 sowie 20 und 30:
# a(24) und a(26) wurden am 27. Juli 2026 berichtigt, ältere Abschriften können falsch sein.
LITERATUR_A = {1: 0, 2: 4, 3: 6, 4: 8, 5: 16, 6: 18, 7: 28, 8: 36, 9: 43, 10: 54, 11: 64, 12: 76, 20: 210, 30: 467}
BOARD_MAX_TEXT = 12                 # Muster im Textfeld höchstens 12 x 12

# Beispielmuster (Zeichen # lebt, . tot). Die Lebensspiel-Namen sind Eigennamen und bleiben englisch.
MUSTER = {
    "Block": "##\n##",
    "Tub": ".#.\n#.#\n.#.",
    "Boat": "##.\n#.#\n.#.",
    "Beehive": ".##.\n#..#\n.##.",
    "Ship": "##.\n#.#\n.##",
    "Loaf": ".##.\n#..#\n.#.#\n..#.",
    "Pond": ".##.\n#..#\n#..#\n.##.",
    "Blinker (kein Still Life)": "###",
    "Gleiter (kein Still Life)": ".#.\n..#\n###",
    "Ring 4 × 4 (Optimum in B)": "####\n#..#\n#..#\n####",
}
DEFAULT_MUSTER = "Beehive"
FALLE_B_MUSTER_NAME = "Optimum in B, n = 6 (Falle)"
FALLE_B_TEXT = "######\n#....#\n#.##.#\n#.##.#\n#....#\n######"   # 24 Zellen: Optimum der Variante B bei n = 6 (Zeilen-DP), in A kein Still Life
EIGENES_MUSTER = "eigenes Muster"
BEISPIELE = tuple(MUSTER) + (FALLE_B_MUSTER_NAME, EIGENES_MUSTER)
BEISPIEL_TEXT = {**MUSTER, FALLE_B_MUSTER_NAME: FALLE_B_TEXT}
DEFAULT_BEISPIEL = DEFAULT_MUSTER

COLOR_ALIVE = "#2F6B65"
COLOR_DEAD = "#eef1f1"
COLOR_BAD = "#c0392b"
COLOR_DIES = "#e08a1e"
COLOR_HIGHS = "#4c78a8"
COLOR_CPSAT = "#e07b39"
COLOR_LIN2 = "#59a14f"
COLOR_BOUND = "rgba(120,120,120,0.9)"
LOESER_COLOR = {"highs": COLOR_HIGHS, "cpsat": COLOR_CPSAT, "cpsat_lin2": COLOR_LIN2}

PRESETS = {
    "Standard: Variante A, n = 8": {},
    "Falle: B-Optimum in der Ebene": {"n": 6, "variant": "B", "beispiel": FALLE_B_MUSTER_NAME, "muster": FALLE_B_TEXT},
    "Ohne Effekt: n = 3, A gleich B": {"n": 3, "variant": "A", "beispiel": "Tub", "muster": MUSTER["Tub"]},
    "Schwierig: n = 10, linearization_level = 2": {"n": 10, "variant": "A", "loeser": "cpsat_lin2"},
    "Gefunden, nicht bewiesen: n = 11": {"n": 11, "variant": "A", "loeser": "highs"},
    "Variante B ist für HiGHS leichter: n = 10": {"n": 10, "variant": "B", "loeser": "highs"},
    "Lokalsuche, kurze Kette: n = 12": {"n": 12, "variant": "A", "steps": 200_000, "lam": 2},
}
PRESET_HELP = {
    "Standard: Variante A, n = 8": "Brett 8 × 8, Variante A, HiGHS, Lokalsuche mit 200 000 Schritten, Lambda 2, Beispielmuster Beehive.",
    "Falle: B-Optimum in der Ebene": "Das beste Muster 6 × 6 der Variante B (24 Zellen) ist in der Ebene (A) kein Still Life: am Rand werden Zellen geboren.",
    "Ohne Effekt: n = 3, A gleich B": "Bei n = 3 sind beide Varianten gleich (je 6 Zellen); die Wahl der Variante ändert hier nichts.",
    "Schwierig: n = 10, linearization_level = 2": "Brett 10 × 10, CP-SAT mit linearization_level = 2 und einem Faden (eingefrorene Messung).",
    "Gefunden, nicht bewiesen: n = 11": "Brett 11 × 11, HiGHS mit einem Faden: Wert und Schranke aus der eingefrorenen Messung (Zeitgrenze 600 s).",
    "Variante B ist für HiGHS leichter: n = 10": "Brett 10 × 10, Variante B, HiGHS mit einem Faden: eingefrorene Messung mit Zeitgrenze 300 s.",
    "Lokalsuche, kurze Kette: n = 12": "Brett 12 × 12, eine Kette mit 200 000 Schritten und Lambda 2, Zufalls-Seed 100.",
}
