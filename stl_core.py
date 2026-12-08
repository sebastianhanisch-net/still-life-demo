"""Kern der Demo (nur numpy und Standardbibliothek): Life-Schritt, Prüfer, Zeilen-DP, Klauseln, Torus.

Brett n x n, 1 = lebt. Still Life = ein Life-Schritt (Überleben bei 2 oder 3 Nachbarn, Geburt bei genau 3) ändert nichts.
Variante A: Brett in die Ebene gesetzt, alles außerhalb ist tot, aber der Ring um das Brett darf nichts gebären.
Variante B: nur Zellen im Brett werden geprüft (außerhalb wird tot gehalten).
Jede Funktion ist eine Einheit ohne versteckten Zustand (DEMO-PLAYBOOK 1b)."""

import itertools
import math
from dataclasses import dataclass

import numpy as np

NEG = -10 ** 6


# ---------------------------------------------------------------- Muster aus Text
def parse_muster(text: str, max_size: int = 12):
    """Text mit # (lebt) und . (tot) in ein Feld. Rückgabe (Feld, Fehlertext); genau eines von beiden ist None."""
    rows = [r.strip() for r in str(text).replace("\r", "").split("\n") if r.strip()]
    if not rows:
        return None, "Das Muster ist leer."
    if len(rows) > max_size or any(len(r) > max_size for r in rows):
        return None, f"Das Muster darf höchstens {max_size} × {max_size} Zellen groß sein."
    if len({len(r) for r in rows}) != 1:
        return None, "Alle Zeilen müssen gleich lang sein."
    allowed = set("#.01Xx_")
    if any(set(r) - allowed for r in rows):
        return None, "Erlaubt sind nur # (lebt) und . (tot)."
    g = np.array([[1 if ch in "#1Xx" else 0 for ch in r] for r in rows], dtype=np.int8)
    return g, None


def muster_text(grid) -> str:
    """Feld als Text (Gegenstück zu parse_muster)."""
    g = np.asarray(grid)
    return "\n".join("".join("#" if v else "." for v in row) for row in g)


# ---------------------------------------------------------------- Life-Schritt (zwei Wege)
def neighbour_counts(x) -> np.ndarray:
    """Zahl lebender Nachbarn je Zelle (8er-Nachbarschaft, außerhalb des Feldes tot) per Verschiebesummen."""
    x = np.asarray(x, dtype=np.int16)
    h, w = x.shape
    p = np.pad(x, 1)
    s = np.zeros((h, w), dtype=np.int16)
    for di in (0, 1, 2):
        for dj in (0, 1, 2):
            if di != 1 or dj != 1:
                s += p[di:di + h, dj:dj + w]
    return s


def step_life(x) -> np.ndarray:
    """Ein Life-Schritt auf dem Feld (außerhalb tot), Weg 1: Verschiebesummen."""
    x = np.asarray(x, dtype=np.int8)
    s = neighbour_counts(x)
    return ((s == 3) | ((x == 1) & (s == 2))).astype(np.int8)


def step_life_loop(x) -> np.ndarray:
    """Ein Life-Schritt auf dem Feld (außerhalb tot), Weg 2: Schleife über Zellen und Nachbarn."""
    xl = np.asarray(x, dtype=np.int8).tolist()
    h, w = len(xl), len(xl[0])
    y = np.zeros((h, w), dtype=np.int8)
    for i in range(h):
        for j in range(w):
            s = 0
            for a in (i - 1, i, i + 1):
                for b in (j - 1, j, j + 1):
                    if (a, b) != (i, j) and 0 <= a < h and 0 <= b < w:
                        s += xl[a][b]
            y[i, j] = 1 if (s == 3 or (xl[i][j] and s == 2)) else 0
    return y


def step_life_torus(x) -> np.ndarray:
    """Ein Life-Schritt auf dem Torus (Ränder verbunden)."""
    x = np.asarray(x, dtype=np.int8)
    s = np.zeros(x.shape, dtype=np.int16)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if di or dj:
                s += np.roll(np.roll(x, di, axis=0), dj, axis=1)
    return ((s == 3) | ((x == 1) & (s == 2))).astype(np.int8)


def _padded(g, variant: str) -> np.ndarray:
    g = np.asarray(g, dtype=np.int8)
    return np.pad(g, 2) if variant == "A" else g


def is_still(g, variant: str = "A") -> bool:
    """Prüfer: Ist das Muster ein Still Life? Beide Wege (Verschiebesummen, Schleife) müssen übereinstimmen, sonst AssertionError."""
    p = _padded(g, variant)
    a = bool(np.array_equal(step_life(p), p))
    b = bool(np.array_equal(step_life_loop(p), p))
    assert a == b, "Prüfer: die beiden Rechenwege widersprechen sich"
    return a


def changed_cells(g, variant: str = "A") -> list:
    """Geprüfte Zellen, die sich im Life-Schritt ändern: Liste (i, j, 'stirbt'|'geboren'), Koordinaten im Brett (außerhalb negativ oder >= n)."""
    g = np.asarray(g, dtype=np.int8)
    p = _padded(g, variant)
    new = step_life(p)
    off = 2 if variant == "A" else 0
    out = []
    for i, j in zip(*np.nonzero(new != p)):
        i, j = int(i), int(j)
        if variant == "A" and not (1 <= i <= p.shape[0] - 2 and 1 <= j <= p.shape[1] - 2):
            continue  # weiter außen als der Ring: ohne lebende Nachbarn, nichts zu prüfen
        out.append((i - off, j - off, "stirbt" if p[i, j] else "geboren"))
    return out


def violations(g, variant: str = "A") -> int:
    """Zahl der geprüften Zellen, die ihren Zustand im Life-Schritt ändern (volle Neubewertung)."""
    return len(changed_cells(g, variant))


def checked_cells(n: int, variant: str) -> list:
    """Geprüfte Zellen eines n x n-Bretts: A mit dem Ring (n + 2)², B nur das Brett."""
    r = range(-1, n + 1) if variant == "A" else range(n)
    return [(i, j) for i in r for j in r]


def local_violations(g, i: int, j: int, variant: str = "A") -> int:
    """Verletzte geprüfte Zellen im 3 x 3-Fenster um (i, j) (für die Delta-Bewertung einer Umkehr der Zelle (i, j))."""
    g = np.asarray(g, dtype=np.int8)
    n = g.shape[0]
    p = np.pad(g, 2)
    new = step_life(p)
    cnt = 0
    for a in (i - 1, i, i + 1):
        for b in (j - 1, j, j + 1):
            inside = 0 <= a < n and 0 <= b < g.shape[1]
            if variant == "B" and not inside:
                continue
            if new[a + 2, b + 2] != p[a + 2, b + 2]:
                cnt += 1
    return cnt


def delta_flip(g, i: int, j: int, variant: str = "A") -> int:
    """Änderung der Verletzungszahl, wenn die Zelle (i, j) umgekehrt wird (nur das 3 x 3-Fenster zählt)."""
    g = np.asarray(g, dtype=np.int8)
    h = g.copy()
    h[i, j] ^= 1
    return local_violations(h, i, j, variant) - local_violations(g, i, j, variant)


# ---------------------------------------------------------------- Metropolis und Abkühlung (Einheiten der Lokalsuche)
def accept(dE: float, T: float, u: float) -> bool:
    """Metropolis-Regel: Verbesserung oder Gleichstand immer, sonst mit Wahrscheinlichkeit exp(-dE/T) (u gleichverteilt in [0, 1))."""
    return dE <= 0 or u < math.exp(-dE / T)


def cooling_ratio(steps: int, T0: float, T1: float) -> float:
    """Faktor je Schritt der geometrischen Abkühlung von T0 nach T1 über `steps` Schritte."""
    return (T1 / T0) ** (1.0 / max(steps - 1, 1))


def energy(live: int, viol: int, lam: float) -> float:
    """Energie = -(lebende Zellen) + lam * (verletzte geprüfte Zellen)."""
    return -live + lam * viol


# ---------------------------------------------------------------- Zeilen-DP (exakte Wahrheit, zweites Verfahren)
@dataclass(frozen=True)
class DPResult:
    n: int
    variant: str
    maximum: int
    count: int          # Zahl optimaler Muster (alle Muster mit der Höchstzahl)
    grid: np.ndarray    # ein optimales Muster


def _row_tables(n: int):
    """T3[v, jj]: lebende Zellen der Zeile v in den Spalten j-1..j+1 für j = -1..n (jj = j + 1)."""
    R = 1 << n
    cols = list(range(-1, n + 1))
    T3 = np.zeros((R, len(cols)), dtype=np.int8)
    bits = np.zeros((R, n + 2), dtype=np.int8)       # Spalte jj = j + 1 (j = -1 und n sind tot)
    for j in range(n):
        bits[:, j + 1] = (np.arange(R) >> j) & 1
    for jj in range(n + 2):
        for d in (-1, 0, 1):
            if 0 <= jj + d < n + 2:
                T3[:, jj] += bits[:, jj + d]
    return T3, bits


def good_triples(n: int, variant: str) -> np.ndarray:
    """good[b, a, c] ist wahr genau dann, wenn Zeile b mit Vorgängerzeile a und Nachfolgerzeile c in allen geprüften Spalten stabil ist.
    A prüft die Spalten -1..n, B die Spalten 0..n-1. Bit j einer Zeile = Spalte j."""
    R = 1 << n
    T3, bits = _row_tables(n)
    jjs = list(range(0, n + 2)) if variant == "A" else list(range(1, n + 1))
    good = np.empty((R, R, R), dtype=bool)
    for b in range(R):
        ok = np.ones((R, R), dtype=bool)
        for jj in jjs:
            nb_b = (bits[b, jj - 1] if jj >= 1 else 0) + (bits[b, jj + 1] if jj + 1 < n + 2 else 0)
            s = T3[:, jj][:, None] + T3[:, jj][None, :] + np.int8(nb_b)
            if bits[b, jj]:
                ok &= (s == 2) | (s == 3)
            else:
                ok &= s != 3
        good[b] = ok
    return good


def row_dp(n: int, variant: str = "A") -> DPResult:
    """Höchstzahl lebender Zellen eines Still Life auf dem n x n-Brett per Dynamischer Programmierung über die Zeilen (exakt, ohne Löser).

    Zustand = (vorletzte Zeile, letzte Zeile) als Bitmasken, Zeile 0 und n + 1 sind tot. A prüft zusätzlich die Zeilen 0 und n + 1
    (Geburten im Ring), B nur die Zeilen 1..n. Bis n = 8 live (R = 256 Zeilenmuster), n = 9 etwa 8 s."""
    if n < 1:
        raise ValueError("n >= 1")
    R = 1 << n
    pop = np.array([bin(v).count("1") for v in range(R)], dtype=np.int32)
    good = good_triples(n, variant)
    val = np.full((R, R), NEG, dtype=np.int32)
    cnt = np.zeros((R, R), dtype=np.int64)
    val[0, 0] = 0
    cnt[0, 0] = 1
    stufen = [val.copy()]
    for step in range(n + 1):
        last = step == n
        nval = np.full((R, R), NEG, dtype=np.int32)
        ncnt = np.zeros((R, R), dtype=np.int64)
        for b in range(R):
            col = val[:, b]
            if (col < 0).all():
                continue
            allowed = np.ones((R, R), dtype=bool) if (variant == "B" and step == 0) else good[b]
            if last:
                allowed = allowed.copy()
                allowed[:, 1:] = False                           # Nachfolgerzeile n + 1 ist tot
            cand = np.where(allowed & (col[:, None] >= 0), col[:, None], NEG)
            mx = cand.max(axis=0)
            reach = mx >= 0
            gain = 0 if last else pop
            nval[b] = np.where(reach, mx + gain, NEG)
            eq = (cand == mx[None, :]) & reach[None, :]
            ncnt[b] = (cnt[:, b][:, None] * eq).sum(axis=0)
        val, cnt = nval, ncnt
        stufen.append(val.copy())
    best, count, best_a = NEG, 0, None
    for a in range(R):
        if val[a, 0] < 0:
            continue
        if variant == "A" and not good[0, a, 0]:
            continue
        if val[a, 0] > best:
            best, count, best_a = int(val[a, 0]), int(cnt[a, 0]), a
        elif val[a, 0] == best:
            count += int(cnt[a, 0])
    grid = _dp_trace(n, variant, stufen, good, pop, best, best_a)
    return DPResult(n, variant, best, count, grid)


def _dp_trace(n, variant, stufen, good, pop, best, a_last):
    """Rückverfolgung eines optimalen Musters durch die Stufen (Zeilen 1..n als n x n-Feld)."""
    R = 1 << n
    # Zustand nach Stufe n + 1 ist (Zeile n, Zeile n + 1 = 0) = (a_last, 0)
    pa, pb = a_last, 0
    zeilen = [pb, pa]                      # Zeile n + 1, Zeile n
    for t in range(n, -1, -1):
        gain = 0 if t == n else int(pop[pb])
        prev = None
        for cand in range(R):
            if stufen[t][cand, pa] < 0:
                continue
            if not ((variant == "B" and t == 0) or good[pa, cand, pb]):
                continue
            if stufen[t][cand, pa] + gain == stufen[t + 1][pa, pb]:
                prev = cand
                break
        zeilen.append(prev)
        pa, pb = prev, pa
    zeilen = zeilen[::-1]                  # Zeile -1, 0, 1, ..., n + 1
    return np.array([[(r >> j) & 1 for j in range(n)] for r in zeilen[2:2 + n]], dtype=np.int8)


# ---------------------------------------------------------------- Klauseln der Regel (Wahrheitstafel)
def clauses_for_cell() -> list:
    """Direkte Klauseln (ohne Hilfsvariablen) für eine Zelle mit allen 8 Nachbarn: Variable 9 = Zelle, 1..8 = Nachbarn.
    Literal +v = Variable wahr, -v = falsch. Die Zelle behält ihren Zustand: lebend mit 2 oder 3 Nachbarn, tot nicht mit genau 3."""
    X = 9
    kl = []
    nb = list(range(1, 9))
    for T in itertools.combinations(nb, 4):          # lebend: nicht mindestens 4 Nachbarn
        kl.append([-X] + [-v for v in T])
    for T in itertools.combinations(nb, 7):          # lebend: nicht höchstens 1 Nachbar (jede 7er-Auswahl enthält einen lebenden)
        kl.append([-X] + list(T))
    for T in itertools.combinations(nb, 3):          # tot: nicht genau 3 Nachbarn
        rest = [v for v in nb if v not in T]
        kl.append([X] + [-v for v in T] + rest)
    return kl


def truth_table_mismatches(clauses=None) -> tuple:
    """Alle 512 Belegungen (8 Nachbarn, Zelle): (Zahl der Abweichungen zwischen Klauseln und Regel, Zahl der erfüllenden Belegungen)."""
    kl = clauses_for_cell() if clauses is None else clauses
    falsch = erfuellt_n = 0
    for belegung in itertools.product((0, 1), repeat=9):
        wert = {v + 1: belegung[v] for v in range(8)}
        wert[9] = belegung[8]
        s = sum(belegung[:8])
        soll = (s in (2, 3)) if belegung[8] else (s != 3)
        erfuellt = all(any((wert[abs(lit)] == 1) if lit > 0 else (wert[abs(lit)] == 0) for lit in k) for k in kl)
        falsch += erfuellt != soll
        erfuellt_n += erfuellt
    return falsch, erfuellt_n


# ---------------------------------------------------------------- Dichte
def density(g) -> float:
    g = np.asarray(g)
    return float(g.sum()) / float(g.size)


def stripes(n: int) -> np.ndarray:
    """Streifenmuster der Dichte 1/2: Spalten mit geradem Index leben."""
    g = np.zeros((n, n), dtype=np.int8)
    g[:, ::2] = 1
    return g


def is_fixed_on_torus(g) -> bool:
    g = np.asarray(g, dtype=np.int8)
    return bool(np.array_equal(step_life_torus(g), g))
