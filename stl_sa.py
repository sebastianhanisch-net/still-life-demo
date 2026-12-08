"""Lokalsuche (Simulated Annealing) für Still Life: Flip einer Zelle, Energie = -(lebende Zellen) + lam * (verletzte geprüfte Zellen),
Metropolis-Regel, geometrische Abkühlung, bestes zulässiges Muster wird gemerkt. Nur Standardbibliothek und numpy.

Die Schleife rechnet die Delta-Bewertung inkrementell (Nachbarzähler je Zelle) und enthält den Zufallsgenerator SplitMix64 inline
(derselbe Strom wie `stl_rng.SplitMix64`; tests/test_sa.py vergleicht mit einer langsamen Referenz, die `delta_flip`, `accept` und
`cooling_ratio` aus stl_core und die Klasse SplitMix64 benutzt). Wert 0 heißt: kein nichtleeres zulässiges Muster gefunden."""

import math
from dataclasses import dataclass

import numpy as np

MASK = (1 << 64) - 1
GAMMA = 0x9E3779B97F4A7C15
C1 = 0xBF58476D1CE4E5B9
C2 = 0x94D049BB133111EB
TWO53 = float(1 << 53)


@dataclass(frozen=True)
class AnnealResult:
    n: int
    variant: str
    steps: int
    lam: float
    seed: int
    value: int            # beste zulässige Zellenzahl, 0 = kein nichtleeres zulässiges Muster gefunden
    grid: object          # np.ndarray (n x n) oder None bei value == 0
    trace: tuple          # ((Schritt, bester Wert bis dahin), ...), 20 gleich verteilte Kontrollpunkte


def anneal(n: int, variant: str, steps: int, lam: float = 2.0, seed: int = 0, T0: float = 1.5, T1: float = 0.35) -> AnnealResult:
    """Eine Kette von `steps` Schritten auf dem n x n-Brett (Variante A oder B), Start: leeres Brett."""
    W = n + 2
    N = W * W
    x = [0] * N                       # Brett mit Ring: Index i * W + j, Ring = Zeile/Spalte 0 und n + 1
    nc = [0] * N                      # lebende Nachbarn je Zelle
    nb = [None] * N
    for i in range(W):
        for j in range(W):
            nb[i * W + j] = [(i + a) * W + (j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)
                             if (a or b) and 0 <= i + a < W and 0 <= j + b < W]
    inside = [(i + 1) * W + (j + 1) for i in range(n) for j in range(n)]
    ncell = len(inside)
    checked = [True] * N if variant == "A" else [False] * N
    if variant == "B":
        for c in inside:
            checked[c] = True

    def viol(c):
        if not checked[c]:
            return 0
        s = nc[c]
        if x[c]:
            return 0 if (s == 2 or s == 3) else 1
        return 1 if s == 3 else 0

    ratio = (T1 / T0) ** (1.0 / max(steps - 1, 1))
    T = T0
    V = live = 0
    best = 0
    best_x = None
    s = seed & MASK
    every = max(steps // 20, 1)
    trace = []
    exp = math.exp
    for t in range(steps):
        s = (s + GAMMA) & MASK                                         # SplitMix64: Zelle wählen
        z = s
        z = ((z ^ (z >> 30)) * C1) & MASK
        z = ((z ^ (z >> 27)) * C2) & MASK
        z ^= z >> 31
        c = inside[z % ncell]
        aff = nb[c] + [c]
        before = 0
        for a in aff:
            before += viol(a)
        d = -1 if x[c] else 1
        x[c] += d
        for a in nb[c]:
            nc[a] += d
        after = 0
        for a in aff:
            after += viol(a)
        dE = -d + lam * (after - before)
        if dE <= 0:
            ok = True
        else:
            s = (s + GAMMA) & MASK                                     # SplitMix64: u in [0, 1)
            z = s
            z = ((z ^ (z >> 30)) * C1) & MASK
            z = ((z ^ (z >> 27)) * C2) & MASK
            z ^= z >> 31
            ok = (z >> 11) / TWO53 < exp(-dE / T)
        if ok:
            V += after - before
            live += d
            if V == 0 and live > best:
                best = live
                best_x = x[:]
        else:
            x[c] -= d
            for a in nb[c]:
                nc[a] -= d
        T *= ratio
        if (t + 1) % every == 0:
            trace.append((t + 1, best))
    grid = None
    if best_x is not None:
        grid = np.array([[best_x[(i + 1) * W + (j + 1)] for j in range(n)] for i in range(n)], dtype=np.int8)
    return AnnealResult(n, variant, steps, float(lam), seed, best, grid, tuple(trace))
