"""Muster suchen: Still Life maximaler Dichte - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Stück der Reihe „Zellularautomaten“: Auf einem n × n-Brett möglichst viele lebende Zellen so setzen, dass ein Schritt des Lebensspiels nichts ändert.
Live gerechnet wird nur, was unter 10 s je Klick bleibt (Zeilen-DP bis n = 8, Prüfer, Wahrheitstafel, eine Lokalsuche-Kette); die Löser (HiGHS, CP-SAT)
laufen nie in der App, ihre Messungen stehen eingefroren in referenz.json (Erzeuger: tools/stl_make_tables.py).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import stl_constants as C
import stl_core as K
import stl_evaluation as ev
import stl_sa
import stl_visualization as V
from stl_layout import dunkles_design, kopf_css
from stl_presets import (
    bounds,
    init_session_state_defaults,
    load_example,
    load_permalink_settings,
    mark_own_pattern,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Muster suchen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _referenz():
    return ev.load_referenz()


@st.cache_data(show_spinner=False)
def _dp(n, variant):
    r = K.row_dp(n, variant)
    return r.maximum, r.count, r.grid


@st.cache_data(show_spinner=False)
def _anneal(n, variant, steps, lam, seed):
    from stl_constants import SA_T0, SA_T1
    return stl_sa.anneal(n, variant, steps, lam=lam, seed=seed, T0=SA_T0, T1=SA_T1)


@st.cache_data(show_spinner=False)
def _truth_table():
    return len(K.clauses_for_cell()), K.truth_table_mismatches()


def _verdict(kind_text):
    kind, text = kind_text
    getattr(st, kind)(text)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in stl_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Muster suchen: Still Life maximaler Dichte")
st.markdown(
    """
Ein **Stillleben (englisch Still Life)** ist ein Muster im Lebensspiel, das sich von einem Schritt zum nächsten **nicht ändert**. Gesucht ist auf einem
**n × n-Brett** das Muster mit den **meisten lebenden Zellen**. Drei Wege führen dahin und zeigen etwas anderes: die **exakte Zeilen-DP** (rechnet für kleine
Bretter die Wahrheit aus), die **Löser** HiGHS und CP-SAT (finden ein Muster und können zusätzlich beweisen, dass kein besseres existiert) und die
**Lokalsuche** Simulated Annealing (findet Muster, beweist nie etwas). Der Kern: **Gefunden ist nicht bewiesen**, und was ein Löser beweist, hängt an seiner Einstellung.

Alle Zahlen stammen aus einem Modell mit erfundenen Mustern, keine Beratung. Weiter unten: sechs Experimente mit Verdikt, **🚧 Wo die Annahmen enden** und der Expander
**📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert die Suche nach dem Still Life", expanded=True):
    st.markdown(
        """
1. **Die Regel.** Eine lebende Zelle bleibt am Leben, wenn sie **2 oder 3** lebende Nachbarn hat (die acht umliegenden Zellen); eine tote Zelle wird lebendig, wenn sie
   **genau 3** hat. Ein Stillleben ist ein Muster, bei dem **keine** Zelle ihren Zustand ändert.
2. **Zwei Randvarianten.** **Variante A (Ebene):** das Brett liegt in der unendlichen Ebene, alles außerhalb ist tot, und die Zellen im Ring um das Brett dürfen nichts gebären.
   **Variante B:** nur die Zellen im Brett werden geprüft, außerhalb wird tot *gehalten*. Ohne Angabe gilt A. Beide geben ab n = 4 meist verschiedene Höchstwerte (n = 4: 8 gegen 12); gleich sind sie bei n = 1, 2, 3 und 5.
3. **Drei Wege.** Die **Zeilen-DP** (Dynamische Programmierung über die Zeilen) zählt alle zulässigen Zeilenfolgen und liefert die Wahrheit, solange das Brett klein ist.
   Die **Löser** bekommen die Regel als Ungleichungen für binäre Variable: sie suchen Muster und liefern zugleich eine **obere Schranke**; stimmen Wert und Schranke überein, ist das Maximum **bewiesen**
   (so sagt es der Löser, Zeilen-DP bestätigt das bis n = 9). **Simulated Annealing** kippt zufällig Zellen, bestraft verletzte Zellen mit dem Gewicht λ und nimmt Verschlechterungen mit der
   Wahrscheinlichkeit exp(−ΔE/T) an, die mit sinkender Temperatur T abnimmt.
4. **Was hier nicht live läuft.** Löser und LP-Relaxation rechnen nur im Erzeugerskript; die App zeigt ihre eingefrorenen Messungen. Zeitangaben sind Einzelmessungen auf einem
   geteilten Rechner, Zähleinheiten (Konflikte bei CP-SAT, Knoten bei HiGHS, Schritte der Lokalsuche) werden nie gegeneinander verglichen.
        """
    )
    st.markdown(
        """
| Begriff | Gemeint |
|---|---|
| **Zeilen-DP** | Dynamische Programmierung: der Zustand sind die letzten zwei Zeilen als Bitmuster; jede neue Zeile muss die mittlere stabil machen. Exakt, aber der Aufwand wächst etwa mit 8^n. |
| **CP-SAT** | Löser für Constraint Programming (OR-Tools). Lernt aus Konflikten; „Konflikt“ ist seine Zähleinheit. Hier mit einem Faden (`num_workers = 1`). |
| **`linearization_level`** | CP-SAT-Parameter: wie viele lineare Relaxationen der Löser zusätzlich aufbaut (Voreinstellung 1; hier auch 2). |
| **HiGHS** | Löser für gemischt-ganzzahlige Programme (Branch-and-Bound mit Schnittebenen); „Knoten“ ist seine Zähleinheit. Hier mit einem Faden (`threads = 1`). |
| **Big-M** | Kodierung einer Wenn-dann-Bedingung mit einer großen Konstanten M in einer linearen Ungleichung. |
| **obere Schranke** (englisch upper bound) | Eine Zahl, über der es sicher kein Muster gibt; Wert gleich Schranke heißt: bewiesen. |
| **LP-Relaxation** | Dasselbe Modell, aber die Variablen dürfen Werte zwischen 0 und 1 annehmen; ihr Wert ist eine obere Schranke. |
| **Simulated Annealing** | Lokalsuche mit Metropolis-Regel und fallender Temperatur; hier mit λ als Strafgewicht je verletzter Zelle. |
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Brett**")
    n = st.slider("Brettgröße n", *bounds("n_slider"), key="n_slider",
                  help="Kantenlänge des quadratischen Bretts. Zeilen-DP live bis n = 8; Löserläufe eingefroren für n = 4 bis 12.")
    variant = st.radio("Variante", C.VARIANTS, key="variant_radio", format_func=lambda v: C.VARIANT_NAMES[v],
                       help="A: Ring um das Brett mitgeprüft (Ebene). B: nur Zellen im Brett geprüft.")
    st.markdown("**Löser (Experimente 2 und 3)**")
    loeser = st.radio("Einstellung", C.LOESER, key="loeser_radio", format_func=lambda s: C.LOESER_NAMES[s],
                      help="Eingefrorene Messungen, jeweils ein Faden. CP-SAT mit Standard-Parametern oder mit linearization_level = 2, oder HiGHS.")
    st.markdown("**Lokalsuche (Experiment 4)**")
    lam = st.radio("Strafgewicht λ je verletzter Zelle", C.LAMBDAS, key="lam_radio", horizontal=True,
                   help="Energie = −(lebende Zellen) + λ · (verletzte geprüfte Zellen).")
    steps = st.select_slider("Schritte der Kette", C.STEP_OPTIONS, key="steps_select", format_func=lambda s: f"{s:,}".replace(",", " "),
                             help="Eine Kette live; höchstens 500 000 Schritte (etwa 2,5 s lokal).")
    seed = st.number_input("Zufalls-Seed der Kette", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neuen Zufalls-Seed würfeln", width="stretch", on_click=randomize_seed)
    st.markdown("**Muster zeichnen (Experiment 1)**")
    st.selectbox("Beispielmuster", C.BEISPIELE, key="beispiel_select", on_change=load_example,
                 help="Lädt ein Beispiel ins Textfeld. Das Textfeld bleibt frei bearbeitbar.")
    muster = st.text_area("Muster (# lebt, . tot)", key="muster_text", height=150, on_change=mark_own_pattern,
                          help="Eine Zeile je Brettzeile, alle gleich lang, höchstens 12 × 12.")

sync_query_params({"n_slider": int(n), "variant_radio": variant, "loeser_radio": loeser, "lam_radio": int(lam), "steps_select": int(steps),
                   "seed_input": int(seed), "beispiel_select": st.session_state["beispiel_select"], "muster_text": muster})

ref = _referenz()
lit = ev.literatur(n)

# --- Experiment 1 ---------------------------------------------------------------------------------------------------------------------------
st.markdown("## 🎯 Ergebnis")
st.subheader("🔬 1. Die Regel und das Brett: wie viele Zellen passen?")
st.caption(f"Live gerechnet: Zeilen-DP bis n = {C.N_DP_LIVE} (exakte Wahrheit, kein Löser), Prüfer mit zwei Rechenwegen. n = {C.N_DP_FROZEN}: eingefroren.")
if n <= C.N_DP_LIVE:
    if n >= 7:
        with st.spinner(f"Zeilen-DP für n = {n}, beide Varianten (etwa 1 bis 2 s) …"):
            a, ca, ga = _dp(n, "A")
            b, cb, gb = _dp(n, "B")
    else:
        a, ca, ga = _dp(n, "A")
        b, cb, gb = _dp(n, "B")
    grids = {"A": ga, "B": gb}
else:
    fa, fb = ev.dp_frozen(ref, "A", n), ev.dp_frozen(ref, "B", n)
    a, ca = fa if fa else (None, None)
    b, cb = fb if fb else (None, None)
    grids = {}
m1, m2, m3, m4 = st.columns(4)
m1.metric("A: höchste Zellenzahl a(n)", "–" if a is None else a)
m2.metric("A: optimale Muster", "–" if a is None else ca)
m3.metric("B: höchste Zellenzahl b(n)", "–" if b is None else b)
m4.metric("B: optimale Muster", "–" if b is None else cb)
_verdict(ev.verdict_regel(n, a, b, ca, cb, lit))

left, right = st.columns(2)
with left:
    if variant in grids and grids[variant] is not None and int(grids[variant].sum()) > 0:
        g = grids[variant]
        st.plotly_chart(V.build_grid(g, f"Ein optimales Muster, Variante {variant}, n = {n}: {int(g.sum())} lebende Zellen (●)", variant=variant),
                        width="stretch", key="grid_optimum")
        st.caption("Ein Beispiel unter eventuell mehreren optimalen Mustern. ● lebt; in Variante A ist der Ring um das Brett mit eingezeichnet.")
    elif variant in grids:
        st.info(f"Bei n = {n} gibt es in Variante {variant} kein nichtleeres Still Life: das einzige optimale Muster ist das leere Brett.")
    else:
        st.info(f"Für n = {n} zeigt die App kein optimales Muster (Zeilen-DP live nur bis n = {C.N_DP_LIVE}).")
with right:
    grid, err = K.parse_muster(muster, C.BOARD_MAX_TEXT)
    if err:
        st.warning(f"Eigenes Muster: {err}")
    else:
        ch_a, ch_b = K.changed_cells(grid, "A"), K.changed_cells(grid, "B")
        still_a, still_b = K.is_still(grid, "A"), K.is_still(grid, "B")
        shown = ch_a if variant == "A" else ch_b
        st.plotly_chart(V.build_grid(grid, f"Das eigene Muster aus der Seitenleiste, Ansicht Variante {variant} (✕ stirbt, + wird geboren)", variant=variant, changes=shown),
                        width="stretch", key="grid_eigen")
        _verdict(ev.verdict_muster(grid.shape[0], grid.shape[1], int(grid.sum()), still_a, still_b, ch_a, ch_b))

st.markdown("**Höchstzahlen, exakt (Zeilen-DP) und aus der Literatur**")
tab_rows = []
for k in range(1, C.N_DP_FROZEN + 1):
    fa_k, fb_k = ev.dp_frozen(ref, "A", k), ev.dp_frozen(ref, "B", k)
    tab_rows.append({"n": k, "A: a(n)": fa_k[0], "A: optimale Muster": fa_k[1], "B: b(n)": fb_k[0], "B: optimale Muster": fb_k[1],
                     "Literatur a(n) (K)": ev.literatur(k), "A gleich B": "ja" if fa_k[0] == fb_k[0] else "nein"})
st.dataframe(tab_rows, hide_index=True, width="stretch")
st.caption("Eingefrorene Zeilen-DP-Werte (tests/test_claims.py rechnet sie bis n = 8 neu, n = 9 im Erzeugerskript). Gegenfall: bei n = 1, 2, 3 und 5 sind A und B gleich. "
           "Falle: das beste B-Muster 6 × 6 (24 Zellen, Beispielmuster „Optimum in B, n = 6“) ist in der Ebene kein Still Life; das Maximum in A ist dort 18.")

st.markdown("---")

# --- Experiment 2 ---------------------------------------------------------------------------------------------------------------------------
st.subheader("🔬 2. Wie wächst die Schwierigkeit mit n?")
st.caption(f"Eingefroren, Variante {variant}, Einstellung: {C.LOESER_NAMES[loeser]}. Ein Faden, Zeitgrenze 170 s bis n = 8, 600 s ab n = 9 (Variante B: 300 s ab n = 9), Wanduhr als Einzelmessung "
           "auf einem geteilten Rechner. Zähleinheiten: Konflikte (CP-SAT), Knoten (HiGHS), nie gegeneinander.")
rows2 = [r for r in (ev.primary_run(ref, variant, k, loeser) for k in C.LOESER_N) if r]
lit_vals = {k: v for k, v in C.LITERATUR_A.items() if k <= 12} if variant == "A" else {}
dp_vals = {k: ref["dp"][variant][str(k)]["max"] for k in range(4, C.N_DP_FROZEN + 1)}
st.plotly_chart(V.build_difficulty(rows2, loeser, lit_vals, dp_vals), width="stretch", key="chart_schwierigkeit")
cell_rows = []
for s in C.LOESER:
    r = ev.primary_run(ref, variant, n, s)
    if r:
        cell_rows.append({"Einstellung": C.LOESER_NAMES[s], "Wert": r["value"], "obere Schranke": ev.bound_int(r["bound"]), "bewiesen": "ja" if r["proven"] else "nein",
                          "Sekunden (Einzelmessung)": ev.de(r["seconds"], 1), "Aufwand": ev.counter_text(r), "Zeitgrenze (s)": ev.ganz(r["tlim"])})
if cell_rows:
    st.dataframe(cell_rows, hide_index=True, width="stretch")
rec2 = ev.primary_run(ref, variant, n, loeser)
if rec2:
    dp_max = dp_vals.get(n)
    _verdict(ev.verdict_schwierigkeit(rec2, dp_max, ev.runs(ref, variant, n, loeser)))
else:
    st.info(f"Für n = {n}, Variante {variant} liegt kein Löserlauf vor (gemessen: Variante A n = 4 bis 12, Variante B n = 4 bis 10). Nicht gemessen heißt nicht: kein Fall.")
st.caption(ev.text_gegenfall_n8(ref))

st.markdown("---")

# --- Experiment 3 ---------------------------------------------------------------------------------------------------------------------------
st.subheader("🔬 3. Gefunden ist nicht bewiesen")
st.caption("Der Verlauf der verbessernden Lösungen (Sekunde, Wert) zusammen mit der oberen Schranke am Ende des Laufs; eingefroren, für die gewählte Brettgröße und Einstellung.")
if rec2:
    st.plotly_chart(V.build_progress(rec2, lit if variant == "A" else None), width="stretch", key="chart_verlauf")
    _verdict(ev.verdict_gefunden(rec2, lit if variant == "A" else None))
else:
    st.info("Kein Löserlauf für diese Brettgröße und Variante (siehe Experiment 2).")
falle = ev.text_falle_cpsat(ref)
if falle:
    st.caption(falle)

st.markdown("---")

# --- Experiment 4 ---------------------------------------------------------------------------------------------------------------------------
st.subheader("🔬 4. Lokalsuche gegen Löser")
st.caption(f"Live: eine Kette (Variante {variant}, n = {n}, λ = {lam}, {steps:,} Schritte, Zufalls-Seed {seed}; Startzustand leer, Abkühlung geometrisch von T = {C.SA_T0} auf {C.SA_T1}).".replace(",", " "))
if n >= C.N_SA_MIN:
    if steps >= 100_000:
        with st.spinner(f"Lokalsuche läuft: {steps:,} Schritte, etwa {steps / 220_000:.1f} s lokal …".replace(",", " ")):
            res = _anneal(n, variant, int(steps), int(lam), int(seed))
    else:
        res = _anneal(n, variant, int(steps), int(lam), int(seed))
    sa_value = res.value
    c_left, c_right = st.columns(2)
    with c_left:
        st.plotly_chart(V.build_trace(res.trace, lit if variant == "A" else None), width="stretch", key="chart_sa_trace")
    with c_right:
        if res.grid is not None:
            ok = K.is_still(res.grid, variant)
            st.plotly_chart(V.build_grid(res.grid, f"Bestes zulässiges Muster dieser Kette: {sa_value} Zellen, Prüfer: {'bestanden' if ok else 'NICHT bestanden'}", variant=variant),
                            width="stretch", key="grid_sa")
        else:
            st.info("Diese Kette fand kein nichtleeres zulässiges Muster (Wert 0).")
else:
    sa_value = 0
cell = ev.sa_cell(ref, variant, n, int(lam), int(steps))
_verdict(ev.verdict_lokalsuche(n, int(lam), int(steps), int(seed), sa_value, lit if variant == "A" else None, cell))
st.markdown("**Eingefroren: Verteilung über 20 Zufalls-Seeds (100 bis 119; bei 10 000 000 Schritten 6 Zufalls-Seeds, 100 bis 105) und die Vergleichswerte**")
cells4 = [c for c in ref["sa"] if c["variant"] == variant and c["n"] == n]
if cells4:
    cells4 = sorted(cells4, key=lambda c: (c["steps"], c["lam"]))
    st.plotly_chart(V.build_sa_distribution(cells4, lit if variant == "A" else None), width="stretch", key="chart_sa_verteilung")
    st.dataframe([{"λ": c["lam"], "Schritte": ev.ganz(c["steps"]), "Läufe": len(c["values"]), "ohne Muster": c["none_count"], "Mittel über alle (ohne Muster = 0)": ev.de(c["mean_all"], 2),
                   "Maximum": c["max"], "Literaturwert erreicht": "–" if c["hits"] is None else f"{c['hits']} von {len(c['values'])}"} for c in cells4],
                 hide_index=True, width="stretch")
else:
    st.info(f"Für Variante {variant}, n = {n} liegt keine eingefrorene Verteilung vor (gemessen: Variante A n = 8 bis 12, Variante B n = 9 und 10).")
cmp_rows = ev.vergleichswerte(ref, variant, n)
if cmp_rows:
    st.dataframe(cmp_rows, hide_index=True, width="stretch")
st.caption(ev.text_greedy(ref, n))

st.markdown("---")

# --- Experiment 5 ---------------------------------------------------------------------------------------------------------------------------
st.subheader("🔬 5. Wie fest ist die Schranke der Relaxation?")
st.caption("Eingefroren: LP-Wert der Big-M-Fassung (Variante A und B gleich) gegen das Optimum, dazu die Schranke von HiGHS nach dem Wurzelknoten (Presolve und Schnitte). "
           "Optimum: Zeilen-DP bis n = 9, darüber der Literaturwert (K).")
rows5 = ev.lp_rows(ref)
st.plotly_chart(V.build_lp(rows5), width="stretch", key="chart_lp")
row_n = next((r for r in rows5 if r["n"] == n), None)
if row_n:
    _verdict(ev.verdict_lp(n, row_n["lp"], row_n["opt"], row_n["opt_quelle"], row_n["wurzel"]))
else:
    st.info(f"Für n = {n} liegt kein LP-Wert vor (gerechnet für n = 4 bis 12).")
n_kl, (fal, erf) = _truth_table()
c5a, c5b, c5c = st.columns(3)
c5a.metric("Klauseln je Zelle ohne Hilfsvariable", n_kl, help="C(8,4) + C(8,7) + C(8,3) = 70 + 8 + 56")
c5b.metric("Belegungen der Wahrheitstafel", 512, help="2^9: acht Nachbarn und die Zelle")
c5c.metric("Abweichungen von der Regel", fal, help=f"{erf} der 512 Belegungen erfüllen alle Klauseln")
st.caption("Live gerechnet: alle 512 Belegungen von Zelle und Nachbarn gegen die 134 Klauseln. Die Kodierung der Zählbedingung „genau 2 oder 3 von 8“ als Klauseln wächst schnell; "
           "ihre Übersetzungen im Vergleich zeigt die Demo [Kardinalität kodieren](https://sebastianhanisch-kardinalitaet-kodieren-demo.streamlit.app/).")

st.markdown("---")

# --- Experiment 6 ---------------------------------------------------------------------------------------------------------------------------
st.subheader("🔬 6. Dichte und Rand")
st.caption("Literaturwerte (OEIS A055397, Kurzfassung gelesen, vor Veröffentlichung am Original zu prüfen) getrennt von Messwerten: "
           "Elkies: kein Still Life der **unendlichen Ebene** hat eine Dichte über 1/2; auf endlichen Brettern ist mehr möglich.")
dens_pts = [(k, v) for k, v in sorted(C.LITERATUR_A.items()) if k >= 2]
st.plotly_chart(V.build_density(dens_pts), width="stretch", key="chart_dichte")
st.dataframe([{"n": k, "a(n) (Literatur, K)": v, "a(n) ÷ n²": ev.de(v / k ** 2, 3), "n² ÷ 2": ev.de(k * k / 2, 1), "a(n) − n² ÷ 2": ev.de(v - k * k / 2, 1)} for k, v in dens_pts],
             hide_index=True, width="stretch")
if n >= 4:
    stripes = K.stripes(n)
    _verdict(ev.verdict_dichte(n, K.is_fixed_on_torus(stripes), K.is_still(stripes, "B"), K.density(stripes)))
else:
    st.info("Das Streifenmuster wird erst ab n = 4 gezeigt (auf kleineren Tori zählen sich Nachbarn mehrfach).")

st.markdown("---")

# --- Grenzen --------------------------------------------------------------------------------------------------------------------------------
st.subheader("🚧 Wo die Annahmen enden")
st.markdown(ev.grenzen_markdown(ref))

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist die Brettgröße $n$; gesucht ist ein 0-1-Muster $x$ mit möglichst vielen Einsen, das ein Still Life ist.

| Symbol | Bedeutung |
|---|---|
| $x_{ij} \in \{0,1\}$ | Zelle $(i,j)$ im Brett lebt (1) oder ist tot (0) |
| $s_{ij}$ | Zahl der lebenden Nachbarn (acht Nachbarn, nur Zellen im Brett zählen) |
| $d_{ij} \in \{0,1\}$ | Hilfsvariable: $d=0$ heißt $s \le 2$, $d=1$ heißt $s \ge 4$ |
| $\lambda$ | Strafgewicht je verletzter Zelle in der Lokalsuche |
| $T$ | Temperatur der Lokalsuche |

**Regel.** Lebend bleibt eine Zelle bei 2 oder 3 Nachbarn, tot bleibt sie, wenn nicht genau 3 Nachbarn leben.

**Zielfunktion.**

$$\max \sum_{i,j} x_{ij}$$

**Lebende Zelle** ($x_{ij}=1$), als Ungleichungen mit Big-M:

$$s_{ij} \ge 2\,x_{ij}$$

$$s_{ij} + 5\,x_{ij} \le 8$$

**Tote Zelle** ($x_{ij}=0$, $s_{ij} \ne 3$) mit der Hilfsvariable $d_{ij}$:

$$s_{ij} \le 2 + 6\,d_{ij} + 8\,x_{ij}$$

$$s_{ij} \ge 4\,d_{ij} - 4\,x_{ij}$$

**Variante A** prüft zusätzlich jede Zelle des Rings um das Brett (dort $x=0$, also $s \le 2 + 6d$ und $s \ge 4d$); **Variante B** prüft nur die Zellen im Brett.
In CP-SAT stehen dieselben Bedingungen als bedingte Ungleichungen (`OnlyEnforceIf`); HiGHS bekommt die Big-M-Zeilen oben. Das ist dasselbe Modell in zwei Kodierungen.

**LP-Relaxation.** Alle $x_{ij}, d_{ij}$ dürfen in $[0,1]$ liegen; der Wert dieser Aufgabe ist eine obere Schranke für das Maximum (nur für die Big-M-Fassung).

**Zeilen-DP.** Mit den Zeilen $r_0, r_1, \dots, r_{n+1}$ als Bitmuster ($r_0 = r_{n+1} = 0$) ist der Zustand das Paar $(r_{t-1}, r_t)$:

$$f_t(r_t, r_{t+1}) = |r_{t+1}| + \max_{r_{t-1}} \{\, f_{t-1}(r_{t-1}, r_t) \;:\; \text{Zeile } r_t \text{ ist mit } r_{t-1}, r_{t+1} \text{ stabil} \,\}$$

Variante A prüft zusätzlich die Zeilen $r_0$ und $r_{n+1}$ (Geburten im Ring), Variante B nicht.

**Klauseln ohne Hilfsvariable** (eine Zelle mit allen acht Nachbarn):

$$\binom{8}{4} + \binom{8}{7} + \binom{8}{3} = 70 + 8 + 56 = 134$$

**Lokalsuche.** Flip einer zufälligen Zelle im Brett; $V(x)$ ist die Zahl der geprüften Zellen, die sich im Life-Schritt ändern:

$$E(x) = -\sum_{i,j} x_{ij} + \lambda\, V(x)$$

Eine Änderung mit Energieunterschied $\Delta E$ wird bei Temperatur $T$ mit dieser Wahrscheinlichkeit angenommen:

$$P = \min\bigl(1,\; e^{-\Delta E / T}\bigr)$$

Die Temperatur fällt geometrisch von $T_0 = 1{,}5$ auf $T_1 = 0{,}35$ über die Schritte $t = 0, \dots, N-1$:

$$T_t = T_0 \left(\frac{T_1}{T_0}\right)^{t/(N-1)}$$

Der Wert einer Kette ist die größte Zellenzahl über alle besuchten Zustände mit $V = 0$ (Wert 0: keiner mit mindestens einer lebenden Zelle).

**Literatur** (Kurzfassungen gelesen, vor Veröffentlichung am Original zu prüfen): Elkies, N. D., *The still-Life density problem and its generalizations*, arXiv math/9905194 (Dichte eines Still Life der Ebene höchstens 1/2);
OEIS A055397 (Höchstwerte je n); Chu, G. und Stuckey, P. J., *A complete solution to the Maximum Density Still Life Problem*, Artificial Intelligence 184–185 (2012) (nur über die Projektseite der Autoren gelesen).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
