"""Erzeugerskript der eingefrorenen Tabellen (`referenz.json`): Löserläufe, LP, Zeilen-DP, Lokalsuche, Greedy.

Nur Test-venv (ortools, highspy, scipy), nie die App. Ein Rechenprozess, ein Faden: OMP_NUM_THREADS=1, CP-SAT `num_workers = 1`, HiGHS `threads = 1`.

Aufruf (aus dem Demo-Ordner, immer mit vollem Pfad des Test-venv-Pythons und `< /dev/null`):
  stl_make_tables.py messen <gruppe>   Rohmessungen anhängen (tools/rohdaten/*.jsonl; schon gemessene Aufträge werden übersprungen).
                                       Gruppen: exakt, loeser_klein, sa_kern, loeser_9, loeser_10, sa_1e7, loeser_11, loeser_12, sa_lambda,
                                       sa_b, loeser_b, alle (in dieser Reihenfolge)
  stl_make_tables.py bauen             referenz.json aus den Rohdaten bauen
  stl_make_tables.py --check           referenz.json gegen die Rohdaten und gegen eine Neurechnung der billigen Teile prüfen (unter 20 s)

Entscheidungskriterien, VOR den Läufen festgelegt (2026-12-08):
* „bewiesen“ heißt: Status OPTIMAL (CP-SAT) bzw. Optimal (HiGHS) und obere Schranke gleich Wert. Alles andere ist „nur gefunden“; Lücke = Schranke - Wert in Zellen.
* Löser: ein Faden, Zeitgrenze 600 s je Lauf (n = 9 bis 12), CP-SAT Standard-Parameter (linearization_level = 1, `num_workers = 1`) und
  `linearization_level = 2`, HiGHS mit mip_rel_gap = 0. Zufalls-Seeds der Löser 0, 1, 2 (n = 8, 9), sonst 0. Konflikte (CP-SAT), Knoten (HiGHS) und Sekunden nie gegeneinander.
* Lokalsuche: Zufalls-Seeds 100 bis 119 (20 Läufe), SplitMix64, T0 = 1,5, T1 = 0,35, lam in {1, 2, 3}, Schritte 2·10^5, 2·10^6, 10^7 (dort nur 6 Zufalls-Seeds 100 bis 105).
  Läufe ohne nichtleeres zulässiges Muster zählen als Wert 0. Literaturwert = OEIS A055397 (K). Die Einstellung wurde in der Vormessung grob abgestimmt
  (Zufalls-Seeds 0 bis 19 der Python-`random`-Fassung) und hier nicht neu abgestimmt; lam 1 und 3 werden nebeneinandergestellt, nicht abgestimmt.
* Jedes gefundene Muster wird mit dem Zwei-Wege-Prüfer (`stl_core.is_still`) bestätigt; Zeilen-DP bestätigt die Löser bis n = 9 (n = 9 eingefroren)."""

import json
import os
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np  # noqa: E402

import stl_constants as C  # noqa: E402
import stl_core as K  # noqa: E402
import stl_sa  # noqa: E402
from stl_rng import SplitMix64  # noqa: E402

RAW = ROOT / "tools" / "rohdaten"
REFERENZ = ROOT / "referenz.json"
LOESER_SETTINGS = {"highs": None, "cpsat": None, "cpsat_lin2": 2}


# ---------------------------------------------------------------- Aufträge
def _jobs_loeser(variant, ns, settings, seeds_of, tlim_of):
    out = []
    for n in ns:
        for s in settings:
            for seed in seeds_of(n, s):
                out.append(("loeser", variant, n, s, seed, tlim_of(n, s)))
    return out


def queue(group: str):
    seeds_small = lambda n, s: (0, 1, 2) if n == 8 else (0,)                      # noqa: E731
    seeds_9 = lambda n, s: (0, 1, 2) if s in ("highs", "cpsat_lin2") else (0,)    # noqa: E731
    one = lambda n, s: (0,)                                                       # noqa: E731
    t_small = lambda n, s: 170                                                    # noqa: E731
    t600 = lambda n, s: 600                                                       # noqa: E731
    sets3 = ("highs", "cpsat", "cpsat_lin2")
    sa = lambda v, ns, lams, steps, seeds: [("sa", v, n, lam, st, sd) for n in ns for lam in lams for st in steps for sd in seeds]  # noqa: E731
    s20, s6 = C.SA_SEEDS, C.SA_SEEDS[:6]
    g = {
        "exakt": [("exakt",)],
        "loeser_klein": _jobs_loeser("A", range(4, 9), sets3, seeds_small, t_small) + _jobs_loeser("B", range(4, 9), sets3, one, t_small),
        "sa_kern": sa("A", (8, 9, 10, 11, 12), (2,), (200_000, 2_000_000), s20),
        "loeser_9": _jobs_loeser("A", (9,), sets3, seeds_9, t600),
        "loeser_10": _jobs_loeser("A", (10,), sets3, one, t600),
        "sa_1e7": sa("A", (10, 12), (2,), (10_000_000,), s6),
        "loeser_11": _jobs_loeser("A", (11,), sets3, one, t600),
        "loeser_12": _jobs_loeser("A", (12,), sets3, one, t600),
        "sa_lambda": sa("A", (10, 12), (1, 3), (200_000, 2_000_000), s20),
        "sa_b": sa("B", (9, 10), (2,), (2_000_000,), s20),
        "loeser_b": _jobs_loeser("B", (9, 10), sets3, one, lambda n, s: 300),
    }
    if group == "alle":
        order = ["exakt", "loeser_klein", "sa_kern", "loeser_9", "loeser_10", "sa_1e7", "loeser_11", "loeser_12", "sa_lambda", "sa_b", "loeser_b"]
        return [j for k in order for j in g[k]]
    return g[group]


def job_key(job) -> str:
    return json.dumps(list(job), ensure_ascii=False)


def _read_jsonl(path: Path) -> list:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _append(path: Path, rec: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- Einzelmessungen
def run_loeser(variant, n, setting, seed, tlim) -> dict:
    import stl_models as M
    lit = C.LITERATUR_A.get(n) if variant == "A" else None
    if setting == "highs":
        r = M.solve_highs(n, variant, tlim, seed=seed)
        zaehler = {"nodes": r["nodes"]}
    else:
        r = M.solve_cpsat(n, variant, tlim, lin=LOESER_SETTINGS[setting], seed=seed)
        zaehler = {"conflicts": r["conflicts"]}
    grid = r["grid"]
    verified = bool(grid is not None and K.is_still(grid, variant) and int(grid.sum()) == r["value"])
    first_lit = next((t for t, v in r["events"] if lit is not None and v >= lit), None)
    bound = r["bound"]
    proven = bool(r["proven"] and bound is not None and r["value"] is not None and round(bound) == r["value"])
    return dict(kind="loeser", variant=variant, n=n, loeser=setting, seed=seed, tlim=tlim, status=r["status"], proven=proven, value=r["value"],
                bound=bound, seconds=r["seconds"], events=[[t, v] for t, v in r["events"]], first_lit_s=first_lit, verified=verified,
                grid=K.muster_text(grid) if grid is not None else None, **zaehler)


def run_sa(variant, n, lam, steps, seed) -> dict:
    t0 = time.perf_counter()
    r = stl_sa.anneal(n, variant, steps, lam=lam, seed=seed, T0=C.SA_T0, T1=C.SA_T1)
    dt = time.perf_counter() - t0
    verified = True if r.grid is None else bool(K.is_still(r.grid, variant) and int(r.grid.sum()) == r.value)
    return dict(kind="sa", variant=variant, n=n, lam=lam, steps=steps, seed=seed, value=r.value, seconds=round(dt, 2), verified=verified)


def run_exakt() -> dict:
    """Zeilen-DP n = 1..9 (beide Varianten), LP-Wert und Wurzelschranke (Big-M), Greedy, Klauseln."""
    import stl_models as M
    out = {"dp": {"A": {}, "B": {}}, "lp": {}, "greedy": {}, "klauseln": {}, "milp_klein": {}}
    for v in ("A", "B"):
        for n in range(1, 10):
            t0 = time.perf_counter()
            r = K.row_dp(n, v)
            assert r.maximum == 0 or K.is_still(r.grid, v)
            out["dp"][v][str(n)] = dict(max=r.maximum, count=r.count, seconds=round(time.perf_counter() - t0, 2))
    for n in range(4, 13):
        out["lp"][str(n)] = dict(lp=round(M.lp_relaxation(n, "A"), 4), lp_b=round(M.lp_relaxation(n, "B"), 4),
                                 wurzel=M.root_bound_highs(n, "A", 120.0) if n <= 10 else None)
    for v in ("A", "B"):
        for n in range(4, 7):
            out["milp_klein"][f"{v}{n}"] = M.milp_value(n, v)
    lib = M.piece_library()
    for n in range(4, 13):
        vals = []
        for sd in range(40):
            g = M.greedy(n, "A", SplitMix64(sd), lib)
            assert K.is_still(g, "A")
            vals.append(int(g.sum()))
        out["greedy"][str(n)] = dict(runs=40, mean=round(float(np.mean(vals)), 2), max=max(vals), values=vals)
    fal, erf = K.truth_table_mismatches()
    out["klauseln"] = dict(je_zelle=len(K.clauses_for_cell()), belegungen=512, erfuellend=erf, abweichungen=fal)
    out["bibliothek_stuecke"] = len(lib)
    return out


# ---------------------------------------------------------------- messen
def messen(group: str):
    import ortools
    import scipy
    jobs = queue(group)
    done_l = {job_key(("loeser", r["variant"], r["n"], r["loeser"], r["seed"], r["tlim"])) for r in _read_jsonl(RAW / "loeser.jsonl")}
    done_s = {job_key(("sa", r["variant"], r["n"], r["lam"], r["steps"], r["seed"])) for r in _read_jsonl(RAW / "sa.jsonl")}
    for job in jobs:
        key = job_key(job)
        t0 = time.perf_counter()
        try:
            if job[0] == "exakt":
                if (RAW / "exakt.json").exists():
                    continue
                rec = run_exakt()
                rec["meta"] = dict(stand=time.strftime("%Y-%m-%d"), python=platform.python_version(), plattform=platform.platform(),
                                   ortools=ortools.__version__, scipy=scipy.__version__, numpy=np.__version__)
                RAW.mkdir(parents=True, exist_ok=True)
                (RAW / "exakt.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
            elif job[0] == "loeser":
                if key in done_l:
                    continue
                rec = run_loeser(*job[1:])
                rec["stand"] = time.strftime("%Y-%m-%d %H:%M")
                _append(RAW / "loeser.jsonl", rec)
            else:
                if key in done_s:
                    continue
                rec = run_sa(*job[1:])
                _append(RAW / "sa.jsonl", rec)
        except Exception as exc:  # ein fehlgeschlagener Auftrag stoppt die Warteschlange nicht
            import traceback
            print(f"{time.strftime('%H:%M:%S')} {key} FEHLER: {exc!r}\n{traceback.format_exc()}", flush=True)
            continue
        print(f"{time.strftime('%H:%M:%S')} {key} fertig in {time.perf_counter() - t0:.1f} s", flush=True)
    print(f"GRUPPE {group} FERTIG", flush=True)


# ---------------------------------------------------------------- bauen
def sa_cells(records: list) -> list:
    """Verteilung je Zelle (Variante, n, lam, Schritte) über die Zufalls-Seeds; Wert 0 = kein nichtleeres zulässiges Muster."""
    cells = {}
    for r in records:
        cells.setdefault((r["variant"], r["n"], r["lam"], r["steps"]), []).append(r)
    out = []
    for (v, n, lam, steps), rs in sorted(cells.items()):
        rs = sorted(rs, key=lambda r: r["seed"])
        vals = [r["value"] for r in rs]
        lit = C.LITERATUR_A.get(n) if v == "A" else None
        out.append(dict(variant=v, n=n, lam=lam, steps=steps, seeds=[r["seed"] for r in rs], values=vals,
                        none_count=vals.count(0), mean_all=round(float(np.mean(vals)), 3), max=max(vals),
                        hits=(sum(x == lit for x in vals) if lit else None), literatur=lit,
                        seconds_median=round(float(np.median([r["seconds"] for r in rs])), 2), verified=all(r["verified"] for r in rs)))
    return out


def derive_from_raw() -> dict:
    """Alles, was sich aus den Rohmessungen ohne Neurechnung ableiten lässt (loeser, sa)."""
    loeser = sorted(_read_jsonl(RAW / "loeser.jsonl"), key=lambda r: (r["variant"], r["n"], C.LOESER.index(r["loeser"]), r["seed"]))
    return {"loeser": loeser, "sa": sa_cells(_read_jsonl(RAW / "sa.jsonl"))}


def bauen():
    exakt = json.loads((RAW / "exakt.json").read_text(encoding="utf-8"))
    from importlib.metadata import version
    meta = exakt.pop("meta")
    meta["highspy"] = version("highspy")
    ref = {"meta": meta,
           "literatur": {"stufe": "K (Kurzfassung der OEIS-Seite A055397 gelesen, vor Veröffentlichung am Original prüfen)",
                         "a": {str(k): v for k, v in C.LITERATUR_A.items()}}}
    ref.update(exakt)
    ref.update(derive_from_raw())
    text = json.dumps(ref, ensure_ascii=False, indent=1)
    REFERENZ.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"referenz.json geschrieben: {len(text) / 1024:.0f} KB, {len(ref['loeser'])} Löserläufe, {len(ref['sa'])} SA-Zellen")


# ---------------------------------------------------------------- check
def check() -> list:
    """Liste der Befunde (leer = in Ordnung). Rechnet die billigen Teile neu (Zeilen-DP n <= 8, LP und Wurzelschranke n <= 8, Klauseln,
    Löser n <= 6, zwei kurze Lokalsuchläufe) und prüft, dass referenz.json aus den Rohdaten ableitbar ist."""
    import stl_models as M
    fehler = []
    ref = json.loads(REFERENZ.read_text(encoding="utf-8"))
    abgeleitet = derive_from_raw()
    if ref["loeser"] != abgeleitet["loeser"] or ref["sa"] != abgeleitet["sa"]:
        fehler.append("referenz.json stimmt nicht mit tools/rohdaten überein (stl_make_tables.py bauen)")
    for v in ("A", "B"):
        for n in range(1, C.N_DP_LIVE + 1):
            r = K.row_dp(n, v)
            e = ref["dp"][v][str(n)]
            if (r.maximum, r.count) != (e["max"], e["count"]):
                fehler.append(f"DP {v} n = {n}: neu {r.maximum}/{r.count}, eingefroren {e['max']}/{e['count']}")
    for n in range(4, 9):
        e = ref["lp"][str(n)]
        if abs(M.lp_relaxation(n, "A") - e["lp"]) > 1e-3:
            fehler.append(f"LP n = {n} weicht ab")
        if M.root_bound_highs(n, "A", 60.0) != e["wurzel"]:
            fehler.append(f"Wurzelschranke n = {n} weicht ab (Band: Presolve und Schnitte hängen an der HiGHS-Version)")
    fal, erf = K.truth_table_mismatches()
    if (fal, erf, len(K.clauses_for_cell())) != (0, ref["klauseln"]["erfuellend"], ref["klauseln"]["je_zelle"]):
        fehler.append("Klauseln weichen ab")
    for rec in ref["loeser"]:
        if not rec["verified"] or (rec["grid"] and not K.is_still(K.parse_muster(rec["grid"])[0], rec["variant"])):
            fehler.append(f"Löserlauf {rec['variant']} {rec['n']} {rec['loeser']}: Muster besteht den Prüfer nicht")
        if rec["variant"] == "A" and rec["n"] <= 9 and rec["value"] != ref["dp"]["A"][str(rec["n"])]["max"] and rec["proven"]:
            fehler.append(f"Löserlauf {rec['n']}: bewiesener Wert weicht von der Zeilen-DP ab")
    for n in (4, 5, 6):
        for s in C.LOESER:
            r = M.solve_highs(n, "A", 60) if s == "highs" else M.solve_cpsat(n, "A", 60, lin=LOESER_SETTINGS[s])
            if r["value"] != ref["dp"]["A"][str(n)]["max"] or not r["proven"]:
                fehler.append(f"Löser {s} n = {n}: {r['value']}, bewiesen {r['proven']}")
    for cell in ref["sa"]:
        if cell["variant"] == "A" and cell["steps"] == 200_000 and cell["lam"] == 2 and cell["n"] == 8:
            for seed, wert in list(zip(cell["seeds"], cell["values"]))[:2]:
                if stl_sa.anneal(8, "A", 200_000, lam=2, seed=seed, T0=C.SA_T0, T1=C.SA_T1).value != wert:
                    fehler.append(f"SA n = 8, Zufalls-Seed {seed}: Neurechnung weicht ab")
    return fehler


def main(argv):
    if len(argv) >= 2 and argv[1] == "messen":
        messen(argv[2] if len(argv) > 2 else "alle")
    elif len(argv) >= 2 and argv[1] == "bauen":
        bauen()
    elif len(argv) >= 2 and argv[1] == "--check":
        f = check()
        print("\n".join(f) if f else "OK: referenz.json stimmt mit den Rohdaten und der Neurechnung überein")
        return 1 if f else 0
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    sys.exit(main(sys.argv))
