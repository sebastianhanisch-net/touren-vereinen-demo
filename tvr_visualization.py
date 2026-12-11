"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import tvr_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _linien(orte, kantenliste):
    x, y = [], []
    for a, b in kantenliste:
        x += [orte[a][0], orte[b][0], None]
        y += [orte[a][1], orte[b][1], None]
    return x, y


def _karte(fig, orte, hoehe=430, beschriften=False):
    """Orte zeichnen, gleicher Maßstab auf beiden Achsen (ohne festen Bereich, zwei unsichtbare Ecken halten den Rand)."""
    n = len(orte)
    fig.add_trace(go.Scatter(
        x=[p[0] for p in orte], y=[p[1] for p in orte], mode="markers+text" if beschriften else "markers",
        text=[str(i) for i in range(n)] if beschriften else None, textposition="top center",
        marker=dict(size=9 if beschriften else (7 if n <= 60 else (5 if n <= 100 else 4)), color=C.COLOR_ORT),
        hovertemplate="Ort %{pointNumber}<extra></extra>", showlegend=False))
    xs, ys = [p[0] for p in orte], [p[1] for p in orte]
    rand = 0.03 * max(max(xs) - min(xs), max(ys) - min(ys), 1)
    fig.add_trace(go.Scatter(x=[min(xs) - rand, max(xs) + rand], y=[min(ys) - rand, max(ys) + rand * (3 if beschriften else 1)],
                             mode="markers", marker=dict(size=0.1, opacity=0), hoverinfo="skip", showlegend=False))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
    fig.update_layout(height=hoehe, margin=dict(l=5, r=5, t=5, b=5), plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.02, yanchor="top"))
    return lock_axes(fig)


def karte_union(orte, zaehlung: dict, k: int):
    """Vereinigung: Strichstärke und Deckkraft wachsen mit der Zahl der Touren, die die Kante benutzen."""
    fig = go.Figure()
    for anzahl in range(1, k + 1):
        kanten = [e for e, c in zaehlung.items() if c == anzahl]
        if not kanten:
            continue
        x, y = _linien(orte, kanten)
        anteil = anzahl / k
        name = f"in allen {k}" if anzahl == k else f"in {anzahl} von {k}"
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name=name, hoverinfo="skip", opacity=0.35 + 0.65 * anteil,
                                 line=dict(color=C.COLOR_UNION, width=0.7 + 3.8 * anteil)))
    return _karte(fig, orte)


def karte_tour(orte, tour, farbe=C.COLOR_TOUR, name="Tour", hoehe=430, beschriften=False):
    fig = go.Figure()
    kanten = [(tour[i], tour[(i + 1) % len(tour)]) for i in range(len(tour))]
    x, y = _linien(orte, kanten)
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name=name, hoverinfo="skip", line=dict(color=farbe, width=2.2)))
    return _karte(fig, orte, hoehe, beschriften)


def karte_kanten(orte, gruppen, hoehe=260, beschriften=True):
    """gruppen: Liste von (Name, Kanten, Farbe, Breite, Strichart)."""
    fig = go.Figure()
    for name, kanten, farbe, breite, strich in gruppen:
        x, y = _linien(orte, kanten)
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name=name, hoverinfo="skip", line=dict(color=farbe, width=breite, dash=strich)))
    return _karte(fig, orte, hoehe, beschriften)


def karte_fehlend(orte, union: set, optimal: set):
    """Experiment 2: Kanten der Vereinigung (grau), Kanten der kürzesten Rundreise darin (blau) und fehlende (rot)."""
    dabei = sorted(optimal & union)
    fehlt = sorted(optimal - union)
    rest = sorted(union - optimal)
    return karte_kanten(orte, [
        ("übrige Kanten der Touren", rest, "rgba(150,150,150,0.6)", 1.0, "solid"),
        ("Kanten der kürzesten Tour, dabei", dabei, C.COLOR_TOUR, 2.2, "solid"),
        ("Kanten der kürzesten Tour, fehlen", fehlt, C.COLOR_MISSING, 3.0, "dash"),
    ], hoehe=460, beschriften=False)


def kurve_abdeckung(tabelle: list):
    """tabelle: dicts mit guete, k, anteil (Prozent der Kanten dabei), ganz_prozent (Prozent der Karten mit ganzer Tour)."""
    fig = go.Figure()
    farben = {"abstieg": C.COLOR_MISSING, "kurz": C.COLOR_SUCHE, "lang": C.COLOR_UNION}
    for guete in C.GUETEN:
        teil = [z for z in tabelle if z["guete"] == guete]
        x = [str(z["k"]) for z in teil]
        fig.add_trace(go.Scatter(x=x, y=[z["anteil"] for z in teil], mode="lines+markers", name=f"{C.GUETE_TEXT[guete]}: Kanten dabei",
                                 line=dict(color=farben[guete], width=2.5), hovertemplate="%{x} Touren: %{y:.1f} % der Kanten<extra></extra>"))
        fig.add_trace(go.Scatter(x=x, y=[z["ganz_prozent"] for z in teil], mode="lines+markers", name=f"{C.GUETE_TEXT[guete]}: ganze Tour dabei",
                                 line=dict(color=farben[guete], width=2.0, dash="dot"),
                                 hovertemplate="%{x} Touren: ganz dabei auf %{y:.0f} % der Karten<extra></extra>"))
    fig.update_xaxes(title_text="Zahl der vereinten Touren", type="category")
    fig.update_yaxes(title_text="Prozent", range=[0, 105])
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.25, yanchor="top"))
    return lock_axes(fig)


def punkte_je_karte(zeilen: list, feld: str, median: float):
    """Je Karte ein Punkt: Differenz Gegner − vereint in Punkten, getrennt nach Kartenfamilie. Rechts von null: Vereinen kürzer."""
    fig = go.Figure()
    familien = [f for f in C.FAMILIEN if any(z["familie"] == f for z in zeilen)]
    for i, fam in enumerate(familien):
        teil = [z for z in zeilen if z["familie"] == fam]
        x = [100.0 * (z[feld] - z["vereint"]) / z["bezug"] for z in teil]
        y = [i + ((z["seed"] * 37) % 41 - 20) / 70 for z in teil]   # fester Versatz, damit Punkte sich nicht verdecken
        fig.add_trace(go.Scatter(x=x, y=y, mode="markers", name=C.FAMILIEN_TEXT[fam], customdata=[z["seed"] for z in teil],
                                 marker=dict(size=7, color=C.FAMILIEN_FARBE[fam], opacity=0.75),
                                 hovertemplate=C.FAMILIEN_TEXT[fam] + ", Zufalls-Seed %{customdata}: %{x:.3f} Punkte<extra></extra>"))
    fig.add_vline(x=0, line=dict(color="#444444", width=1.5))
    fig.add_vline(x=median, line=dict(color=C.COLOR_MISSING, width=1.5, dash="dash"))
    fig.update_yaxes(tickvals=list(range(len(familien))), ticktext=[C.FAMILIEN_TEXT[f] for f in familien])
    fig.update_xaxes(title_text="Gegner minus vereint in Punkten (rechts von null: Vereinen kürzer)")
    fig.update_layout(height=120 + 60 * len(familien), margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
    return lock_axes(fig)


def balken_luecken(namen: list, werte: list, farben: list, achse: str):
    fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=farben, text=[f"{w:.3f} %".replace(".", ",") for w in werte],
                           textposition="outside", cliponaxis=False, hovertemplate="%{x}: %{y:.3f} %<extra></extra>"))
    fig.update_yaxes(title_text=achse, range=[0, max(max(werte) * 1.25, 0.01)])
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=10), plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
    return lock_axes(fig)


def verteilung(reihen: list):
    """reihen: Liste von (Name, Lücken in Prozent, Farbe). Je Reihe ein Kasten mit allen Karten als Punkten (der Tail zählt)."""
    fig = go.Figure()
    for name, werte, farbe in reihen:
        fig.add_trace(go.Box(x=werte, name=name, boxpoints="all", jitter=0.5, pointpos=0, marker=dict(color=farbe, size=4),
                             line=dict(color=farbe, width=1), fillcolor="rgba(0,0,0,0)", hovertemplate="%{x:.3f} %<extra></extra>"))
    fig.update_xaxes(title_text="Länge über dem Bezug in Prozent (je Punkt eine Karte)")
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(height=330, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
    return lock_axes(fig)
