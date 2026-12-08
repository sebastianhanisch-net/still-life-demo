"""Kennzahlen und Verdikte (reine Funktionen) der Demo „Muster suchen: Still Life maximaler Dichte“.

Jedes Verdikt ist `verdict_*(...) -> (Art, Text)` mit Art in success / info / warning und bekommt Zahlen, nicht Zufalls-Seeds; die App ruft `getattr(st, Art)(Text)`.
Zahlen stammen aus der Live-Rechnung (Zeilen-DP, Prüfer, Lokalsuche) oder aus `referenz.json` (eingefrorene Löser- und Lokalsuchmessungen,
Erzeuger: tools/stl_make_tables.py). Löser laufen nie in der App."""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import stl_constants as C

REFERENZ_PFAD = Path(__file__).with_name("referenz.json")


@dataclass(frozen=True)
class Settings:
    n: int = C.DEFAULT_N
    variant: str = C.DEFAULT_VARIANT
    loeser: str = C.DEFAULT_LOESER
    lam: int = C.DEFAULT_LAMBDA
    steps: int = C.DEFAULT_STEPS
    seed: int = C.DEFAULT_SEED


# ---------------------------------------------------------------- Zahlenformate (deutsch)
def de(x: float, stellen: int = 1) -> str:
    """Dezimalkomma, Tausender mit geschütztem Leerzeichen."""
    s = f"{x:,.{stellen}f}"
    return s.replace(",", " ").replace(".", ",") if stellen else s.replace(",", " ")


def ganz(x: float) -> str:
    return de(int(round(x)), 0)


def bound_int(bound) -> int | None:
    """Obere Schranke als ganze Zahl (die Zielfunktion ist ganzzahlig: abrunden mit Rundungstoleranz)."""
    return None if bound is None else int(math.floor(bound + 1e-6))


# ---------------------------------------------------------------- Zugriff auf die eingefrorenen Tabellen
@lru_cache(maxsize=4)
def load_referenz(pfad: str = str(REFERENZ_PFAD)) -> dict:
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def literatur(n: int):
    return C.LITERATUR_A.get(n)


def dp_frozen(ref: dict, variant: str, n: int):
    e = ref["dp"][variant].get(str(n))
    return None if e is None else (e["max"], e["count"])


def runs(ref: dict, variant: str, n: int, loeser: str) -> list:
    return [r for r in ref["loeser"] if (r["variant"], r["n"], r["loeser"]) == (variant, n, loeser)]


def primary_run(ref: dict, variant: str, n: int, loeser: str):
    rs = runs(ref, variant, n, loeser)
    return rs[0] if rs else None


def counter_text(rec: dict) -> str:
    """Zähleinheit des Lösers: CP-SAT Konflikte, HiGHS Knoten (nie gegeneinander rechnen)."""
    if "conflicts" in rec:
        return f"{ganz(rec['conflicts'])} Konflikte"
    return f"{ganz(rec['nodes'])} Knoten"


def gap_cells(rec: dict):
    b = bound_int(rec["bound"])
    return None if b is None or rec["value"] is None else b - rec["value"]


def sa_cell(ref: dict, variant: str, n: int, lam: int, steps: int):
    for c in ref["sa"]:
        if (c["variant"], c["n"], c["lam"], c["steps"]) == (variant, n, lam, steps):
            return c
    return None


# ---------------------------------------------------------------- Verdikte
def n_muster(c: int) -> str:
    return "1 optimales Muster" if c == 1 else f"{c} optimale Muster"


def verdict_regel(n: int, a, b, count_a, count_b, lit):
    """Experiment 1: höchste Zellenzahl eines Still Life je Variante (Zeilen-DP, exakt). a, b = None, wenn nicht gerechnet (n >= 10)."""
    if a is None or b is None:
        lit_t = f"Literaturwert a({n}) = {lit} (Variante A, aus der Literatur, Kurzfassung gelesen)" if lit is not None else "kein Literaturwert in dieser Demo"
        return "info", (f"Für n = {n} rechnet die Zeilen-DP hier nicht (live bis n = {C.N_DP_LIVE}, eingefroren bis n = {C.N_DP_FROZEN}); {lit_t}. "
                        "Für größere Bretter liefern nur die Löser und die Literatur Werte (Experimente 2 und 3).")
    if a == b:
        return "info", (f"Bei n = {n} ist die Höchstzahl in beiden Varianten gleich: A: a({n}) = {a} ({n_muster(count_a)}), B: b({n}) = {b} ({n_muster(count_b)}). "
                        "Die Wahl der Variante ändert hier nichts; ein Unterschied tritt zuerst bei n = 4 auf (8 gegen 12).")
    return "info", (f"Bei n = {n}: A (Ebene): a({n}) = {a} ({n_muster(count_a)}), B (nur Brett geprüft): b({n}) = {b} ({n_muster(count_b)}). "
                    f"Variante B erlaubt {b - a} Zellen mehr: sie prüft den Ring um das Brett nicht, Geburten außerhalb des Bretts zählen dort nicht (Zeilen-DP, exakt).")


def verdict_muster(rows: int, cols: int, cells: int, still_a: bool, still_b: bool, changes_a: list, changes_b: list):
    """Experiment 1: Prüfer für das eigene Muster. changes_*: Liste (i, j, 'stirbt'|'geboren') der Zellen, die sich im Life-Schritt ändern."""
    dim = f"{rows} × {cols}, {cells} lebende Zellen"
    if still_a:
        return "success", f"Das Muster ({dim}) ist ein Still Life, in der Ebene (A) und damit auch in B: der Life-Schritt ändert nichts."
    if still_b:
        born = [c for c in changes_a if c[2] == "geboren"]
        return "warning", (f"Das Muster ({dim}) ist nur in Variante B ein Still Life. In der Ebene (A) werden {len(born)} Zellen außerhalb des Bretts "
                           "geboren: nach Variante A ist es kein Still Life.")
    died = sum(c[2] == "stirbt" for c in changes_b)
    born = sum(c[2] == "geboren" for c in changes_b)
    return "error", (f"Das Muster ({dim}) ist kein Still Life: im Brett sterben {died} Zellen und {born} werden geboren "
                     f"(in A kommen {sum(c[2] == 'geboren' for c in changes_a) - born} Geburten im Ring um das Brett dazu).")


def verdict_schwierigkeit(rec: dict, dp_max, seeds_runs: list):
    """Experiment 2: ein eingefrorener Löserlauf (Variante, n, Einstellung)."""
    name = C.LOESER_NAMES[rec["loeser"]]
    head = f"{name}, Variante {rec['variant']}, n = {rec['n']}, Zeitgrenze {rec['tlim']:g} s: bester Wert {rec['value']}, obere Schranke {bound_int(rec['bound'])}"
    zeit = f"{de(rec['seconds'], 1)} s Wanduhr (Einzelmessung), {counter_text(rec)}"
    streu = ""
    if len(seeds_runs) > 1:
        secs = [r["seconds"] for r in seeds_runs]
        streu = (f" Mit {len(seeds_runs)} Zufalls-Seeds des Lösers ({', '.join(str(r['seed']) for r in seeds_runs)}): "
                 f"{de(min(secs), 1)} bis {de(max(secs), 1)} s.")
    dp = f" Zeilen-DP (exakt): {dp_max}." if dp_max is not None else ""
    if rec["proven"]:
        return "success", f"{head}: **bewiesen** (Auskunft des Lösers; Wert gleich Schranke). {zeit}.{streu}{dp}"
    gap = gap_cells(rec)
    return "warning", (f"{head}: **nur gefunden, nicht bewiesen** (Lücke {gap} Zellen zwischen Wert und Schranke nach {rec['tlim']:g} s). {zeit}.{streu}{dp}")


def verdict_gefunden(rec: dict, lit):
    """Experiment 3: Wert gefunden gegen Schranke bewiesen (nur für die gemessene Zeitgrenze und Einstellung)."""
    name = C.LOESER_NAMES[rec["loeser"]]
    b = bound_int(rec["bound"])
    kopf = f"{name}, Variante {rec['variant']}, n = {rec['n']}, Zeitgrenze {rec['tlim']:g} s"
    if rec["proven"]:
        t = f" Der Literaturwert {lit} wird nach {de(rec['first_lit_s'], 1)} s erstmals erreicht." if rec.get("first_lit_s") is not None else ""
        return "success", f"{kopf}: Wert {rec['value']} gefunden **und** bewiesen (Schranke {b}) nach {de(rec['seconds'], 1)} s.{t}"
    gap = gap_cells(rec)
    if lit is not None and rec["variant"] == "A" and rec["value"] == lit:
        t = f" nach {de(rec['first_lit_s'], 1)} s" if rec.get("first_lit_s") is not None else ""
        return "warning", (f"{kopf}: Der Löser findet den Literaturwert {lit}{t}, beweist ihn aber nicht: obere Schranke {b}, Lücke {gap} Zellen. "
                           "Ohne die Schranke bleibt der Wert eine Vermutung; dass er stimmt, steht hier nur in der Literatur.")
    if lit is not None and rec["variant"] == "A":
        return "warning", f"{kopf}: bester Wert {rec['value']} gegen Literaturwert {lit} (Differenz {lit - rec['value']}), obere Schranke {b}: weder den Literaturwert gefunden noch etwas bewiesen."
    return "warning", f"{kopf}: bester Wert {rec['value']}, obere Schranke {b}, Lücke {gap} Zellen: nicht bewiesen."


def verdict_lokalsuche(n: int, lam: int, steps: int, seed: int, value: int, lit, cell):
    """Experiment 4: eine Kette live und, wenn eingefroren, die Verteilung über die Zufalls-Seeds derselben Zelle."""
    if n < C.N_SA_MIN or lit == 0:
        return "info", f"Bei n = {n} ist a({n}) = 0: es gibt kein nichtleeres Still Life, die Lokalsuche hat nichts zu suchen."
    kette = f"n = {n}, λ = {lam}, {ganz(steps)} Schritte, Zufalls-Seed {seed}"
    if value == 0:
        satz = f"Diese Kette ({kette}) fand **kein nichtleeres zulässiges Muster**: Wert 0 ist ein Ergebnis dieser Kette, kein Fehler."
        kind = "warning"
    else:
        ratio = value / lit if lit else None
        lit_t = f"; Literaturwert a({n}) = {lit} (Variante A): {value} ÷ {lit} = {de(ratio, 3)} (Zähler gefundener Wert, Nenner Literaturwert)" if lit else ""
        satz = f"Diese Kette ({kette}) fand ein zulässiges Muster mit **{value}** lebenden Zellen{lit_t}."
        kind = "info"
    if cell is None:
        return kind, satz + " Für diese Kombination aus n, λ und Schrittzahl liegt keine eingefrorene Verteilung vor."
    vals = cell["values"]
    m = cell["mean_all"]
    frozen = (f" Eingefroren ({len(vals)} Zufalls-Seeds {cell['seeds'][0]} bis {cell['seeds'][-1]}, Variante {cell['variant']}, λ = {cell['lam']}, "
              f"{ganz(cell['steps'])} Schritte): Mittel über alle Läufe {de(m, 2)} (Läufe ohne Muster als 0 gezählt: {cell['none_count']} von {len(vals)}), "
              f"Mittel ÷ Literaturwert = {de(m / lit, 3)}; Einzelwerte von {min(vals)} bis {max(vals)}")
    if cell["hits"] is not None:
        frozen += f"; Literaturwert in {cell['hits']} von {len(vals)} Läufen erreicht."
    else:
        frozen += "."
    return kind, satz + frozen


def verdict_lp(n: int, lp, optimum, optimum_quelle: str, wurzel):
    """Experiment 5: Wurzelrelaxation (Big-M-Fassung) gegen das Optimum."""
    if optimum in (None, 0):
        return "info", f"Bei n = {n} ist das Optimum {optimum}: ein Verhältnis zum LP-Wert ist nicht definiert (Nenner 0)."
    w = f" Nach dem Wurzelknoten von HiGHS (Presolve und Schnitte): {de(wurzel, 0)}." if wurzel is not None else ""
    return "info", (f"LP-Wert der Big-M-Fassung bei n = {n}: {de(lp, 2)} gegen Optimum {optimum} ({optimum_quelle}): Verhältnis {de(lp / optimum, 2)} "
                    f"(Zähler LP-Wert, Nenner Optimum; Varianten A und B haben denselben LP-Wert).{w} Eine andere Kodierung gibt andere Werte.")


def verdict_dichte(n: int, streifen_torus_fix: bool, streifen_brett_still: bool, dichte: float):
    """Experiment 6: Streifenmuster (Spalten mit geradem Index leben) auf dem Torus und als Brett mit totem Rand."""
    torus = "ein Fixpunkt des Life-Schritts auf dem Torus" if streifen_torus_fix else "kein Fixpunkt auf dem Torus"
    if not streifen_torus_fix and n % 2 == 1:
        torus += " (bei ungerader Seitenlänge stoßen am Rand zwei lebende Spalten aneinander)"
    brett = "auch als Brett mit totem Rand ein Still Life" if streifen_brett_still else "als Brett mit totem Rand **kein** Still Life (die Spaltenenden sterben)"
    kind = "info" if streifen_torus_fix and not streifen_brett_still else "warning"
    return kind, f"Das Streifenmuster {n} × {n} hat die Dichte {de(dichte, 3)}; es ist {torus} und {brett}."


# ---------------------------------------------------------------- Texte aus den eingefrorenen Zahlen
def _seeds_range(rs: list, key: str) -> str:
    vals = [r[key] for r in rs]
    return f"{ganz(min(vals))} bis {ganz(max(vals))}" if len(vals) > 1 else ganz(vals[0])


def text_gegenfall_n8(ref: dict) -> str:
    """Gegenfall zu Experiment 2: bei n = 8 beweisen alle drei Einstellungen, mit sehr verschiedenem Aufwand."""
    teile = []
    for s in ("cpsat", "cpsat_lin2", "highs"):
        rs = runs(ref, "A", 8, s)
        if not rs or not all(r["proven"] for r in rs):
            return ""
        z = "nodes" if s == "highs" else "conflicts"
        einheit = "Knoten" if s == "highs" else "Konflikte"
        teile.append(f"{C.LOESER_NAMES[s]}: {_seeds_range(rs, z)} {einheit}, {de(min(r['seconds'] for r in rs), 1)} bis {de(max(r['seconds'] for r in rs), 1)} s")
    return ("Gegenfall bei n = 8 (Variante A, ein Faden, Zufalls-Seeds des Lösers 0 bis 2): alle drei Einstellungen beweisen das Maximum 36. " + "; ".join(teile)
            + ". Die Zähleinheiten sind verschieden (Konflikte, Knoten) und stehen nicht gegeneinander; die Sekunden sind Einzelmessungen.")


def text_falle_cpsat(ref: dict) -> str:
    """Falle zu Experiment 3: CP-SAT (Standard, ein Faden) findet bei n = 10 den Literaturwert, ohne ihn zu beweisen."""
    r = primary_run(ref, "A", 10, "cpsat")
    lit = literatur(10)
    if r and not r["proven"] and r["value"] == lit:
        return (f"Falle: „CP-SAT hat das Optimum“ stimmt bei n = 10 für den Wert ({r['value']}, gleich dem Literaturwert), aber ohne Beweis: obere Schranke {bound_int(r['bound'])} "
                f"nach {r['tlim']:g} s (Standard-Parameter, ein Faden, Variante A).")
    return ""


def vergleichswerte(ref: dict, variant: str, n: int) -> list:
    """Zeilen für die Vergleichstabelle von Experiment 4: Löser, Lokalsuche (λ = 2), Greedy, Literatur; Zähleinheit und Bedingung je Zeile."""
    rows = []
    for s in C.LOESER:
        r = primary_run(ref, variant, n, s)
        if r:
            wert = f"{r['value']} (bewiesen)" if r["proven"] else f"{r['value']} (nicht bewiesen, Schranke {bound_int(r['bound'])})"
            rows.append({"Verfahren": C.LOESER_NAMES[s], "Wert": wert, "Bedingung und Aufwand": f"Zeitgrenze {r['tlim']:g} s, {de(r['seconds'], 1)} s, {counter_text(r)}"})
    for c in sorted((c for c in ref["sa"] if (c["variant"], c["n"], c["lam"]) == (variant, n, 2)), key=lambda c: c["steps"]):
        rows.append({"Verfahren": "Simulated Annealing (λ = 2)", "Wert": f"Mittel {de(c['mean_all'], 2)}, Maximum {c['max']}",
                     "Bedingung und Aufwand": f"{ganz(c['steps'])} Schritte, {len(c['values'])} Zufalls-Seeds, Läufe ohne Muster als 0"})
    if variant == "A" and literatur(n) is not None:
        rows.append({"Verfahren": "Literaturwert (K)", "Wert": str(literatur(n)), "Bedingung und Aufwand": "OEIS A055397, Kurzfassung gelesen"})
    return rows


def text_greedy(ref: dict, n: int) -> str:
    g = ref["greedy"].get(str(n))
    if not g:
        return "Greedy-Vergleichswert: nur für n = 4 bis 12 (Variante A) gerechnet."
    return (f"Greedy (Stückebibliothek aller zusammenhängenden Still Lifes bis 4 × 4, Variante A, n = {n}): Mittel {de(g['mean'], 2)}, Maximum {g['max']} über {g['runs']} Läufe "
            "mit verschiedenen Zufalls-Seeds: ein schwacher Vergleichswert, für diese Demo gebaut.")


def lp_rows(ref: dict) -> list:
    out = []
    for k in range(4, 13):
        e = ref["lp"][str(k)]
        dp = dp_frozen(ref, "A", k)
        opt, quelle = (dp[0], "Zeilen-DP") if dp else (literatur(k), "Literaturwert (K)")
        out.append({"n": k, "lp": e["lp"], "wurzel": e["wurzel"], "opt": opt, "opt_quelle": quelle})
    return out


def grenzen_markdown(ref: dict) -> str:
    a6, b6 = dp_frozen(ref, "A", 6)[0], dp_frozen(ref, "B", 6)[0]
    a8, b8 = dp_frozen(ref, "A", 8)[0], dp_frozen(ref, "B", 8)[0]
    return f"""
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **„Außerhalb tot“ meint eine Variante** | Variante A (Ring mitgeprüft) und B (nur Brett) geben meist verschiedene Höchstwerte: n = 6: {a6} gegen {b6}, n = 8: {a8} gegen {b8}. Das beste B-Muster 6 × 6 ist in der Ebene kein Still Life. Jede Zahl nennt ihre Variante; ohne Angabe gilt A. | – |
| **Ein Faden, gemessene Einstellungen** | Die Aussagen über CP-SAT und HiGHS gelten nur für `num_workers = 1` bzw. `threads = 1` und die gemessenen Parameter (Standard, `linearization_level = 2`). Mehr Fäden, weitere Parameter und Symmetriebrechung sind **nicht gemessen**; eine feste Rangfolge der Löser folgt aus den Messungen nicht. | – |
| **Das Brett ist klein** | n ≤ 12 liegt weit unter den Größen, an denen die Literatur Löser verglich (Spezialkodierungen von Chu und Stuckey, nur über die Projektseite der Autoren gelesen). Die Aussagen gelten nicht für n > 12. | – |
| **Einzelmessungen** | Löserläufe ab n = 10 liegen je Zelle nur einmal vor; Sekunden stammen von einem geteilten Rechner. Konflikte und Knoten sind plattformabhängig und wurden hier nicht auf Linux gemessen. | – |
| **Die Lokalsuche ist abgestimmt** | Sie ist nur grob abgestimmt (Vormessung bei n = 8 und 10, 300 000 Schritte, nicht neu abgestimmt); λ = 1, 2, 3 stehen nebeneinander; gemessen ist λ nur bei n = 10 und 12, dort ist λ = 2 von der besten Einstellung nicht zu unterscheiden, über andere n ist nichts gemessen. Aussagen gelten für diese Einstellung und diese Zufalls-Seeds. | – |
| **Die Zeilen-DP reicht weit genug** | Sie ist exakt, ihr Speicher und ihre Zeit wachsen aber stark mit n (n = 8 etwa 1 s, n = 9 rund 6 s lokal, darüber nicht gerechnet). Für n ≥ 10 kommt die Wahrheit nur von der Löserauskunft und der Literatur. | – |
| **Der LP-Wert ist eine Eigenschaft des Modells** | Er gehört zur Big-M-Fassung; eine andere Kodierung gibt andere Werte, und die Schranke von HiGHS nach dem Wurzelknoten ist kleiner. | [Kardinalität kodieren](https://sebastianhanisch-kardinalitaet-kodieren-demo.streamlit.app/) (Übersetzung von Zählbedingungen) |
| **„Dichte höchstens 1/2“ gilt für das Brett** | Nur für die unendliche Ebene (Elkies); auf n × n-Brettern liegt a(n) ÷ n² bei den meisten n der Tabelle darüber (n = 8: 36 ÷ 64 = 0,56), bei n = 4 und n = 6 genau bei 1/2 und bei n = 1 darunter. | – |
| **Das Gitter bildet etwas ab** | Es ist ein Modell auf einem Gitter mit erfundenen Mustern, keine Aussage über Lebewesen, Räume oder Anlagen und keine Beratung. | – |
"""
