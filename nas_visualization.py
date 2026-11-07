"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import math

import plotly.graph_objects as go

import nas_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.2), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_map(inst, routes, title_prefix="Route", rays=None, start_ray=None, legend=True):
    """Karte: Depot als Quadrat, Kunden als Kreise (Größe = Nachfrage, Beschriftung = Nummer), jede Route eine Farbe. `rays`: Winkel (Bogenmaß) der Schnitte zwischen den Clustern als gestrichelte
    Strahlen vom Depot, `start_ray`: Winkel des Startkunden (durchgezogener grauer Strahl). Gleicher Maßstab in x und y über scaleanchor mit autorange; der Rand kommt von zwei unsichtbaren Eckmarken."""
    xs = [p[0] for p in inst.xy]
    ys = [p[1] for p in inst.xy]
    pad = 0.08 * max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[min(xs) - pad, max(xs) + pad], y=[min(ys) - pad, max(ys) + pad], mode="markers", marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    reach = 1.15 * max(math.dist(inst.xy[0], p) for p in inst.xy[1:]) if inst.n else 1.0
    for angle, dash, name in [(a, "dot", "Schnitt") for a in (rays or [])] + ([(start_ray, "solid", "Start")] if start_ray is not None else []):
        fig.add_trace(go.Scatter(x=[inst.xy[0][0], inst.xy[0][0] + reach * math.cos(angle)], y=[inst.xy[0][1], inst.xy[0][1] + reach * math.sin(angle)], mode="lines",
                                 line=dict(color="rgba(120,120,120,0.55)", width=1.5, dash=dash), hoverinfo="skip", showlegend=False))
    for r, route in enumerate(routes):
        pts = [inst.xy[0]] + [inst.xy[c] for c in route] + [inst.xy[0]]
        fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[p[1] for p in pts], mode="lines", line=dict(color=C.ROUTE_COLORS[r % len(C.ROUTE_COLORS)], width=3),
                                 name=f"{title_prefix} {r + 1} (Last {inst.load(route)} von {inst.capacity})", hoverinfo="skip"))
    customers = list(range(1, inst.n + 1))
    fig.add_trace(go.Scatter(
        x=[inst.xy[c][0] for c in customers], y=[inst.xy[c][1] for c in customers], mode="markers+text", text=[str(c) for c in customers], textposition="top center",
        marker=dict(size=[9 + 2.5 * inst.demand[c - 1] for c in customers], color="rgba(150,150,150,0.55)", line=dict(color="#555", width=1)),
        customdata=[[inst.demand[c - 1]] for c in customers], hovertemplate="Kunde %{text}: Nachfrage %{customdata[0]}<extra></extra>", name="Kunden (Größe = Nachfrage)"))
    fig.add_trace(go.Scatter(x=[inst.xy[0][0]], y=[inst.xy[0][1]], mode="markers", marker=dict(symbol="square", size=15, color="#222"), name="Depot", hoverinfo="skip"))
    fig.update_yaxes(scaleanchor="x", scaleratio=1, showgrid=False, zeroline=False, showticklabels=False)
    fig.update_xaxes(showgrid=False, zeroline=False, showticklabels=False)
    fig = _base(fig, 380 if legend else 300)
    if not legend:
        fig.update_layout(showlegend=False)
    return fig


def build_map_changes(inst, routes, changed=(), new=None, title_prefix="Route", legend=False):
    """Karte wie build_map; die Stopps mit geändertem Vorgänger sind rot umrandet, der neue Kunde orange hervorgehoben."""
    fig = build_map(inst, routes, title_prefix=title_prefix, legend=legend)
    for cs, color, name in ((list(changed), C.COLOR_CHANGED, "geänderter Vorgänger"), ([new] if new else [], C.COLOR_NEW, "neuer Kunde")):
        if cs:
            fig.add_trace(go.Scatter(x=[inst.xy[c][0] for c in cs], y=[inst.xy[c][1] for c in cs], mode="markers", marker=dict(size=[16 + 2.5 * inst.demand[c - 1] for c in cs], color="rgba(0,0,0,0)", line=dict(color=color, width=3)),
                                     name=name, hoverinfo="skip", showlegend=legend))
    return fig


def build_stream_curves(streams, reference, names, colors):
    """Zwei Teile untereinander: Länge des Plans und kumulierte Planänderungen über die Eintreffen, je Politik eine Linie."""
    from plotly.subplots import make_subplots
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1, subplot_titles=("Länge des Plans", "Planänderungen (kumuliert)"))
    for key, s in streams.items():
        xs = [0] + [x.t for x in s.steps]
        costs = [s.start_cost] + [x.cost for x in s.steps]
        cum, tot = [0], 0
        for x in s.steps:
            tot += x.changes
            cum.append(tot)
        fig.add_trace(go.Scatter(x=xs, y=costs, mode="lines+markers", name=names[key], line=dict(color=colors[key], width=3, shape="hv"), marker=dict(size=5), legendgroup=key,
                                 hovertemplate="Eintreffen %{x}: %{y:.2f}<extra>" + names[key] + "</extra>"), row=1, col=1)
        fig.add_trace(go.Scatter(x=xs, y=cum, mode="lines", name=names[key], line=dict(color=colors[key], width=3, shape="hv"), legendgroup=key, showlegend=False,
                                 hovertemplate="Eintreffen %{x}: %{y}<extra>" + names[key] + "</extra>"), row=2, col=1)
    fig.add_hline(y=reference, line=dict(color=C.COLOR_REF, width=1.5, dash="dot"), annotation_text=f"Referenz {reference:.2f}", annotation_position="top left", annotation_font_size=11, row=1, col=1)
    fig.update_xaxes(title_text="Eintreffen (Nummer)", row=2, col=1)
    fig = _base(fig, 520)
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=60), legend=dict(orientation="h", y=-0.2))
    return fig


def build_cost_changes(points):
    """Streudiagramm: Änderungen je Tag (x) gegen die mittlere Endlücke zur Referenz (y), je Politik ein Punkt; `points`: {Schlüssel: (Änderungen, Lücke)}."""
    fig = go.Figure()
    for key, (x, y) in points.items():
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers+text", text=[key], textposition="top center", name=C.POLICIES[key][0], marker=dict(size=13, color=C.POLICIES[key][1], line=dict(color="#555", width=1)),
                                 hovertemplate=C.POLICIES[key][0] + ": %{x:.1f} Änderungen, %{y:.1f} %<extra></extra>"))
    top = max((p[1] for p in points.values()), default=1.0)
    fig.update_xaxes(title_text="Planänderungen je Tag (Mittel)", rangemode="tozero")
    fig.update_yaxes(title_text="Mittlere Endlücke zur Referenz in %", range=[-0.06 * top - 0.3, 1.15 * top + 0.5])
    fig = _base(fig, 420)
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=60), legend=dict(orientation="h", y=-0.3, font=dict(size=10)))
    return fig
