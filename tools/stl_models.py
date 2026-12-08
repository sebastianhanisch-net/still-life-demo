"""Löser und Relaxation für Still Life (nur Test-venv und Erzeugerskript: ortools, highspy, scipy). Die App importiert dieses Modul nie.

Gleiches Modell, zwei Kodierungen (Plan 7, Modell):
* CP-SAT: bedingte Ungleichungen (`OnlyEnforceIf`),
* HiGHS (highspy) und LP/scipy.milp: Big-M-Zeilen.
Je geprüfte Zelle ist s die Zahl lebender Nachbarn im Brett. Lebend: 2 <= s <= 3. Tot: s != 3, kodiert mit einer Hilfsbinärvariable d
(d = 0: s <= 2, d = 1: s >= 4). Ziel: Summe der lebenden Zellen. Variante A prüft zusätzlich den Ring um das Brett (dort sind die Zellen tot),
Variante B nur die Zellen im Brett. Das Modell kennt keine Symmetriebrechung und keine Zusatzschnitte."""

import time

import numpy as np


def cells_and_neighbours(n: int, variant: str):
    rng = range(-1, n + 1) if variant == "A" else range(n)
    out = []
    for i in rng:
        for j in rng:
            nbs = [(a, b) for a in (i - 1, i, i + 1) for b in (j - 1, j, j + 1) if (a, b) != (i, j) and 0 <= a < n and 0 <= b < n]
            out.append((i, j, nbs, 0 <= i < n and 0 <= j < n))
    return out


# ---------------------------------------------------------------- CP-SAT
def build_model_cpsat(n: int, variant: str, fix_value=None, fix_d=True):
    """CP-SAT-Modell. `fix_d`: die Hilfsvariable d einer lebenden Zelle wird auf 0 festgelegt (sonst zählt `enumerate_all_solutions`
    jedes Muster mehrfach). `fix_value`: Summe der lebenden Zellen gleich diesem Wert (für die Aufzählung), sonst Maximierung."""
    from ortools.sat.python import cp_model
    m = cp_model.CpModel()
    x = {(i, j): m.NewBoolVar(f"x{i}_{j}") for i in range(n) for j in range(n)}
    for (i, j, nbs, inside) in cells_and_neighbours(n, variant):
        if not nbs:
            continue
        s = sum(x[c] for c in nbs)
        d = m.NewBoolVar(f"d{i}_{j}")
        if inside:
            xv = x[(i, j)]
            m.Add(s >= 2).OnlyEnforceIf(xv)
            m.Add(s <= 3).OnlyEnforceIf(xv)
            if fix_d:
                m.Add(d == 0).OnlyEnforceIf(xv)
            m.Add(s <= 2).OnlyEnforceIf([xv.Not(), d])
            m.Add(s >= 4).OnlyEnforceIf([xv.Not(), d.Not()])
        else:
            m.Add(s <= 2).OnlyEnforceIf(d)
            m.Add(s >= 4).OnlyEnforceIf(d.Not())
    if fix_value is None:
        m.Maximize(sum(x.values()))
    else:
        m.Add(sum(x.values()) == fix_value)
    return m, x


def solve_cpsat(n: int, variant: str, tlim: float, lin=None, seed: int = 0) -> dict:
    """Ein Faden, feste Zeitgrenze. Rückgabe: Status, Wert, obere Schranke, Konflikte, Sekunden, verbessernde Lösungen (Sekunde, Wert), Muster."""
    from ortools.sat.python import cp_model
    m, x = build_model_cpsat(n, variant)
    events = []

    class CB(cp_model.CpSolverSolutionCallback):
        def __init__(self):
            super().__init__()
            self.t0 = time.perf_counter()

        def on_solution_callback(self):
            events.append((round(time.perf_counter() - self.t0, 3), int(round(self.ObjectiveValue()))))

    sol = cp_model.CpSolver()
    sol.parameters.num_workers = 1
    sol.parameters.max_time_in_seconds = float(tlim)
    sol.parameters.random_seed = int(seed)
    if lin is not None:
        sol.parameters.linearization_level = int(lin)
    t0 = time.perf_counter()
    st = sol.Solve(m, CB())
    dt = time.perf_counter() - t0
    grid = value = None
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        grid = np.array([[sol.Value(x[(i, j)]) for j in range(n)] for i in range(n)], dtype=np.int8)
        value = int(grid.sum())
    bound = float(sol.BestObjectiveBound()) if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None   # UNKNOWN: die Auskunft 0 wäre keine Schranke
    return dict(status=sol.StatusName(st), proven=st == cp_model.OPTIMAL, value=value, bound=bound,
                conflicts=int(sol.NumConflicts()), seconds=round(dt, 3), events=events, grid=grid)


def count_optimal_cpsat(n: int, variant: str, value: int) -> int:
    """Zahl der Muster mit genau `value` lebenden Zellen, die ein Still Life sind (CP-SAT-Aufzählung, d bei lebender Zelle festgelegt)."""
    from ortools.sat.python import cp_model
    m, _ = build_model_cpsat(n, variant, fix_value=value, fix_d=True)

    class Zaehler(cp_model.CpSolverSolutionCallback):
        def __init__(self):
            super().__init__()
            self.k = 0

        def on_solution_callback(self):
            self.k += 1

    sol = cp_model.CpSolver()
    sol.parameters.enumerate_all_solutions = True
    sol.parameters.num_workers = 1
    z = Zaehler()
    sol.Solve(m, z)
    return z.k


# ---------------------------------------------------------------- HiGHS (Big-M)
def solve_highs(n: int, variant: str, tlim: float, seed: int = 0) -> dict:
    """highspy, `threads = 1`, Lücken 0. Rückgabe wie bei CP-SAT, statt Konflikten die Zahl der Knoten."""
    import highspy
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("time_limit", float(tlim))
    h.setOptionValue("mip_rel_gap", 0.0)
    h.setOptionValue("mip_abs_gap", 0.0)
    h.setOptionValue("random_seed", int(seed))
    inf = highspy.kHighsInf
    idx = {}
    for i in range(n):
        for j in range(n):
            idx[(i, j)] = h.getNumCol()
            h.addVar(0, 1)
            h.changeColIntegrality(idx[(i, j)], highspy.HighsVarType.kInteger)
            h.changeColCost(idx[(i, j)], -1.0)

    def row(lo, hi, terms):
        cols = np.array([c for c, _ in terms], dtype=np.int32)
        vals = np.array([float(v) for _, v in terms])
        h.addRow(lo, hi, len(cols), cols, vals)

    for (i, j, nbs, inside) in cells_and_neighbours(n, variant):
        if not nbs:
            continue
        base = [(idx[c], 1) for c in nbs]
        d = h.getNumCol()
        h.addVar(0, 1)
        h.changeColIntegrality(d, highspy.HighsVarType.kInteger)
        if inside:
            xc = idx[(i, j)]
            row(0, inf, base + [(xc, -2)])                 # lebend: s >= 2
            row(-inf, 8, base + [(xc, 5)])                 # lebend: s <= 3
            row(-inf, 2, base + [(d, -6), (xc, -8)])       # tot: s <= 2 oder d = 1
            row(0, inf, base + [(d, -4), (xc, 4)])         # tot, d = 1: s >= 4
        else:
            row(-inf, 2, base + [(d, -6)])
            row(0, inf, base + [(d, -4)])
    events = []
    t0 = time.perf_counter()
    h.cbMipImprovingSolution.subscribe(
        lambda e: events.append((round(time.perf_counter() - t0, 3), int(round(-e.data_out.objective_function_value)))))
    h.run()
    dt = time.perf_counter() - t0
    info = h.getInfo()
    sol = h.getSolution()
    status = str(h.modelStatusToString(h.getModelStatus()))
    grid = value = None
    if info.primal_solution_status == 2 and len(sol.col_value) > 0:
        g = np.zeros((n, n), dtype=np.int8)
        for (i, j), c in idx.items():
            g[i, j] = int(round(sol.col_value[c]))
        grid, value = g, int(g.sum())
    bound = float(-info.mip_dual_bound) if info.mip_dual_bound > -1e20 else None
    return dict(status=status, proven=status == "Optimal", value=value, bound=bound, nodes=int(info.mip_node_count),
                seconds=round(dt, 3), events=events, grid=grid)


# ---------------------------------------------------------------- LP-Relaxation und Wurzelknoten (Big-M-Fassung)
def _bigm_rows(n: int, variant: str):
    """Zeilen (Koeffizientenvektor, untere, obere Grenze) der Big-M-Fassung über den Variablen x (n * n) und d (je geprüfter Zelle)."""
    nx = n * n
    cells = [c for c in cells_and_neighbours(n, variant) if c[2]]
    nd = len(cells)
    rows, lo, hi = [], [], []

    def add(coefs, l, h):
        r = np.zeros(nx + nd)
        for c, v in coefs.items():
            r[c] += v
        rows.append(r)
        lo.append(l)
        hi.append(h)

    for k, (i, j, nbs, inside) in enumerate(cells):
        base = {a * n + b: 1.0 for a, b in nbs}
        dcol = nx + k
        if inside:
            xc = i * n + j
            add({**base, xc: -2.0}, 0, np.inf)
            add({**base, xc: 5.0}, -np.inf, 8)
            add({**base, dcol: -6.0, xc: -8.0}, -np.inf, 2)
            add({**base, dcol: -4.0, xc: 4.0}, 0, np.inf)
        else:
            add({**base, dcol: -6.0}, -np.inf, 2)
            add({**base, dcol: -4.0}, 0, np.inf)
    return np.array(rows), np.array(lo), np.array(hi), nx, nd


def lp_relaxation(n: int, variant: str = "A") -> float:
    """Wert der LP-Relaxation (alle Variablen in [0, 1]) der Big-M-Fassung. Obere Schranke für das Maximum."""
    from scipy.optimize import linprog
    A, lo, hi, nx, nd = _bigm_rows(n, variant)
    A_ub, b_ub = [], []
    for r, l, h in zip(A, lo, hi):
        if np.isfinite(h):
            A_ub.append(r)
            b_ub.append(h)
        if np.isfinite(l):
            A_ub.append(-r)
            b_ub.append(-l)
    c = np.concatenate([-np.ones(nx), np.zeros(nd)])
    res = linprog(c, A_ub=np.array(A_ub), b_ub=np.array(b_ub), bounds=[(0, 1)] * (nx + nd), method="highs")
    assert res.status == 0
    return float(-res.fun)


def root_bound_highs(n: int, variant: str = "A", time_limit: float = 120.0):
    """Obere Schranke nach dem Wurzelknoten (HiGHS mit Presolve und Schnitten, `node_limit = 1`) der Big-M-Fassung über scipy.milp."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    A, lo, hi, nx, nd = _bigm_rows(n, variant)
    res = milp(np.concatenate([-np.ones(nx), np.zeros(nd)]), constraints=LinearConstraint(A, lo, hi), integrality=np.ones(nx + nd),
               bounds=Bounds(0, 1), options={"node_limit": 1, "time_limit": time_limit})
    bound = getattr(res, "mip_dual_bound", None)
    return None if bound is None or not np.isfinite(bound) else float(-bound)


def milp_value(n: int, variant: str) -> int:
    """Maximum über scipy.milp (HiGHS, `mip_rel_gap = 0`): dieselbe Big-M-Fassung über eine andere Schnittstelle (nur kleine n)."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    A, lo, hi, nx, nd = _bigm_rows(n, variant)
    res = milp(np.concatenate([-np.ones(nx), np.zeros(nd)]), constraints=LinearConstraint(A, lo, hi), integrality=np.ones(nx + nd),
               bounds=Bounds(0, 1), options={"mip_rel_gap": 0.0})
    assert res.status == 0
    return int(round(-res.fun))


# ---------------------------------------------------------------- Greedy mit Stückebibliothek (Vergleichswert)
def piece_library():
    """Alle zusammenhängenden Still Lifes (Variante A) in einer 4 x 4-Box, bis auf Verschiebung eindeutig."""
    import stl_core as K
    from scipy.ndimage import label
    pats, seen = [], set()
    for code in range(1, 1 << 16):
        g = np.array([(code >> k) & 1 for k in range(16)], dtype=np.int8).reshape(4, 4)
        r = np.where(g.any(axis=1))[0]
        c = np.where(g.any(axis=0))[0]
        crop = g[r[0]:r[-1] + 1, c[0]:c[-1] + 1]
        key = (crop.shape, crop.tobytes())
        if key in seen:
            continue
        seen.add(key)
        if label(crop, structure=np.ones((3, 3)))[1] != 1:
            continue
        if K.is_still(crop, "A"):
            pats.append(crop.copy())
    return pats


def greedy(n: int, variant: str, rng, lib) -> np.ndarray:
    """Stücke werden platziert, wenn die Vereinigung ein Still Life bleibt; je Runde wird ein Stück mit größtem Zuwachs gewählt
    (`rng.below` bei Gleichstand). Schwacher Vergleichswert, für diese Demo gebaut."""
    import stl_core as K
    cur = np.zeros((n, n), dtype=np.int8)
    while True:
        best, bestscore = [], 0
        for p in lib:
            h, w = p.shape
            score = int(p.sum())
            if score < bestscore:
                continue
            for i in range(n - h + 1):
                for j in range(n - w + 1):
                    if (cur[i:i + h, j:j + w] & p).any():
                        continue
                    new = cur.copy()
                    new[i:i + h, j:j + w] |= p
                    pad = np.pad(new, 2) if variant == "A" else new     # schneller Weg; das Endergebnis prüft der Aufrufer mit is_still
                    if np.array_equal(K.step_life(pad), pad):
                        if score > bestscore:
                            bestscore, best = score, [new]
                        else:
                            best.append(new)
        if not best:
            return cur
        cur = best[rng.below(len(best))]
