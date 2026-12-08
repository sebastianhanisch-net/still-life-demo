"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.

Gitter sind nicht nur Farbe: lebende Zellen tragen ein ●, sterbende ein ✕, geborene ein +, dazu Hover-Text und eine Beschriftung im Titel."""

import numpy as np
import plotly.graph_objects as go

import stl_constants as C
import stl_core as K


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_grid(grid, title: str, variant: str = "A", changes=None, height=None):
    """Muster als Gitter. Variante A zeigt den Ring um das Brett mit. `changes` = Liste (i, j, 'stirbt'|'geboren') (Koordinaten im Brett)."""
    g = np.asarray(grid, dtype=np.int8)
    h, w = g.shape
    pad = 1 if variant == "A" else 0
    z = np.zeros((h + 2 * pad, w + 2 * pad))
    txt = np.full(z.shape, "", dtype=object)
    hover = np.full(z.shape, "", dtype=object)
    for i in range(h):
        for j in range(w):
            if g[i, j]:
                z[i + pad, j + pad] = 1
                txt[i + pad, j + pad] = "●"
                hover[i + pad, j + pad] = f"Zeile {i + 1}, Spalte {j + 1}: lebt"
    for (i, j, art) in (changes or []):
        a, b = i + pad, j + pad
        if 0 <= a < z.shape[0] and 0 <= b < z.shape[1]:
            if art == "stirbt":
                z[a, b], txt[a, b] = 2, "✕"
                hover[a, b] = f"Zeile {i + 1}, Spalte {j + 1}: lebt, stirbt im nächsten Schritt"
            else:
                z[a, b], txt[a, b] = 3, "+"
                hover[a, b] = f"Zeile {i + 1}, Spalte {j + 1}: wird geboren"
    colorscale = [[0.0, C.COLOR_DEAD], [0.3333, C.COLOR_ALIVE], [0.6666, C.COLOR_DIES], [1.0, C.COLOR_BAD]]
    fig = go.Figure(go.Heatmap(z=z, text=txt, texttemplate="%{text}", customdata=hover, hovertemplate="%{customdata}<extra></extra>", zmin=0, zmax=3,
                               colorscale=colorscale, showscale=False, xgap=2, ygap=2))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, autorange="reversed", scaleanchor="x")
    fig.update_layout(title=dict(text=title, font=dict(size=13)), height=height or min(420, 60 + 38 * z.shape[0]), margin=dict(l=10, r=10, t=40, b=10),
                      plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_difficulty(rows: list, loeser: str, lit_values: dict, dp_values: dict):
    """Experiment 2: Wert (gefüllt) und obere Schranke (leer) je n für eine Einstellung; Literaturwert als Linie, Zeilen-DP als Raute."""
    xs = [r["n"] for r in rows]
    col = C.LOESER_COLOR[loeser]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[r["bound"] for r in rows], mode="markers+lines", name="obere Schranke", line=dict(color=col, dash="dot"),
                             marker=dict(symbol="circle-open", size=10, color=col), hovertemplate="n = %{x}: Schranke %{y}<extra></extra>"))
    fig.add_trace(go.Scatter(x=xs, y=[r["value"] for r in rows], mode="markers+lines", name="gefundener Wert", line=dict(color=col),
                             marker=dict(symbol="circle", size=8, color=col), hovertemplate="n = %{x}: Wert %{y}<extra></extra>"))
    lx = [n for n in sorted(lit_values) if n in xs]
    fig.add_trace(go.Scatter(x=lx, y=[lit_values[n] for n in lx], mode="markers", name="Literaturwert (K)",
                             marker=dict(symbol="x", size=9, color="rgba(60,60,60,0.9)"), hovertemplate="n = %{x}: Literatur %{y}<extra></extra>"))
    dx = [n for n in sorted(dp_values) if n in xs]
    fig.add_trace(go.Scatter(x=dx, y=[dp_values[n] for n in dx], mode="markers", name="Zeilen-DP (exakt)",
                             marker=dict(symbol="diamond-open", size=11, color="rgba(60,60,60,0.9)"), hovertemplate="n = %{x}: DP %{y}<extra></extra>"))
    fig.update_xaxes(title_text="Brettgröße n", dtick=1)
    fig.update_yaxes(title_text="lebende Zellen")
    return _base(fig)


def build_progress(rec: dict, lit):
    """Experiment 3: Wert über die Zeit (verbessernde Lösungen) neben der oberen Schranke am Ende."""
    ev = rec["events"]
    xs = [0.0] + [t for t, _ in ev] + [rec["seconds"]]
    ys = [None] + [v for _, v in ev] + [ev[-1][1] if ev else None]
    col = C.LOESER_COLOR[rec["loeser"]]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs[1:], y=ys[1:], mode="lines+markers", line=dict(color=col, shape="hv"), marker=dict(size=6, color=col),
                             name="bester gefundener Wert", hovertemplate="%{x} s: %{y}<extra></extra>"))
    b = bound_for_plot(rec)
    if b is not None:
        fig.add_hline(y=b, line=dict(color=C.COLOR_BOUND, dash="dash"), annotation_text=f"obere Schranke am Ende: {b}", annotation_position="top left")
    if lit is not None and rec["variant"] == "A":
        fig.add_hline(y=lit, line=dict(color="rgba(60,60,60,0.6)", dash="dot"), annotation_text=f"Literaturwert (K): {lit}", annotation_position="bottom right")
    fig.update_xaxes(title_text="Sekunden Wanduhr (Einzelmessung, ein Faden)")
    fig.update_yaxes(title_text="lebende Zellen")
    return _base(fig)


def bound_for_plot(rec):
    import math
    return None if rec["bound"] is None else int(math.floor(rec["bound"] + 1e-6))


def build_sa_distribution(cells: list, lit):
    """Experiment 4: Verteilung der besten zulässigen Werte über die Zufalls-Seeds, je (λ, Schritte) ein Kasten mit allen Punkten."""
    fig = go.Figure()
    for c in cells:
        label = f"λ = {c['lam']}<br>{c['steps']:,}".replace(",", " ") + " Schritte"
        fig.add_trace(go.Box(y=c["values"], name=label, boxpoints="all", jitter=0.4, pointpos=0, marker=dict(color=C.COLOR_HIGHS), showlegend=False,
                             hovertemplate="Wert %{y}<extra></extra>"))
    if lit:
        fig.add_hline(y=lit, line=dict(color="rgba(60,60,60,0.7)", dash="dot"), annotation_text=f"Literaturwert (K): {lit}", annotation_position="top left")
    fig.update_yaxes(title_text="bester zulässiger Wert (0 = kein Muster)")
    return _base(fig, 380)


def build_trace(trace, lit):
    """Experiment 4 (live): bester zulässiger Wert der Kette über die Schritte."""
    fig = go.Figure(go.Scatter(x=[s for s, _ in trace], y=[b for _, b in trace], mode="lines+markers", line=dict(color=C.COLOR_HIGHS, shape="hv"),
                               hovertemplate="Schritt %{x}: %{y}<extra></extra>", name="bester zulässiger Wert"))
    if lit:
        fig.add_hline(y=lit, line=dict(color="rgba(60,60,60,0.7)", dash="dot"), annotation_text=f"Literaturwert (K): {lit}", annotation_position="bottom right")
    fig.update_xaxes(title_text="Schritte")
    fig.update_yaxes(title_text="bester zulässiger Wert (0 = noch keiner)")
    return _base(fig, 300)


def build_lp(rows: list):
    """Experiment 5: LP-Wert (Big-M) gegen Optimum je n; Optimum = Zeilen-DP bis n = 9, sonst Literaturwert."""
    xs = [r["n"] for r in rows]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=xs, y=[r["lp"] for r in rows], name="LP-Wert (Big-M)", marker_color="rgba(76,120,168,0.45)", hovertemplate="n = %{x}: LP %{y:.2f}<extra></extra>"))
    fig.add_trace(go.Bar(x=xs, y=[r["opt"] for r in rows], name="Optimum", marker_color=C.COLOR_ALIVE, hovertemplate="n = %{x}: Optimum %{y}<extra></extra>"))
    wx = [r["n"] for r in rows if r.get("wurzel") is not None]
    fig.add_trace(go.Scatter(x=wx, y=[r["wurzel"] for r in rows if r.get("wurzel") is not None], mode="markers", name="Schranke nach dem Wurzelknoten (HiGHS)",
                             marker=dict(symbol="diamond", size=9, color=C.COLOR_CPSAT), hovertemplate="n = %{x}: %{y}<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="Brettgröße n", dtick=1)
    fig.update_yaxes(title_text="lebende Zellen")
    return _base(fig)


def build_density(points: list):
    """Experiment 6: a(n) ÷ n² (Literatur, K) gegen n, Linie bei 1/2."""
    xs = [p[0] for p in points]
    fig = go.Figure(go.Scatter(x=xs, y=[p[1] / (p[0] ** 2) for p in points], mode="markers+lines", name="a(n) ÷ n² (Literatur, K)",
                               marker=dict(size=8, color=C.COLOR_HIGHS), hovertemplate="n = %{x}: %{y:.3f}<extra></extra>"))
    fig.add_hline(y=0.5, line=dict(color=C.COLOR_BOUND, dash="dash"), annotation_text="1/2 (Grenze der Ebene, Elkies)", annotation_position="bottom right")
    fig.update_xaxes(title_text="Brettgröße n")
    fig.update_yaxes(title_text="Dichte", rangemode="tozero")
    return _base(fig)
