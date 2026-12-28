"""Die beiden Bilder: die Halle mit alter und neuer Lage und der Herkunft der alten Schritte, und die Güte über die Schritte. Alle Achsen sind fest (fixedrange)."""

import plotly.graph_objects as go

import aer_constants as C
from aer_grid import hallenbild
from aer_lernen import SCHWELLE
from aer_welten import neue_regalzellen


def figur_halle(a):
    """Punkte: Von wo die alten Schritte im Speicher ausgehen (Fläche nach Anzahl). Dazu neues Ziel (grün) und altes (grau) bzw. das neue Regal (gelb)."""
    w, n = a.alt_w, a.neu_w
    regale = [(int(r), int(c)) for r, c in zip(*w.wand.nonzero())]
    start, alt_ziel, neu_ziel = w.zellen[w.start], w.zellen[w.ziel], n.zellen[n.ziel]
    if a.settings.aenderung == "regal":
        ziele, marken = [(alt_ziel, "Ziel")], neue_regalzellen(w, n)
        texte = {z: "neu" for z in marken}
    else:
        ziele, marken, texte = [(neu_ziel, "neu"), (alt_ziel, "alt")], (), None
    return hallenbild(w.zeilen, w.spalten, regale=regale, start=start, ziele=ziele, marken=marken, punkte=a.herkunft, texte=texte, hoehe_px=360)


def figur_guete(a):
    """Güte (Median über 9 Läufe) über die Schritte in der neuen Halle, gestrichelt die 95-%-Linie."""
    fig = go.Figure()
    for name, werte in a.kurven.items():
        fig.add_trace(go.Scatter(x=a.punkte, y=[100 * g for g in werte], name=C.VERFAHREN_NAMEN[name], line=dict(color=C.FARBEN[name], width=3),
                                 hovertemplate="%{x} Schritte: %{y:.0f} %<extra>" + C.VERFAHREN_NAMEN[name] + "</extra>"))
    fig.add_hline(y=100 * SCHWELLE, line=dict(color="#111111", width=1, dash="dash"), annotation_text="95 %", annotation_position="bottom right")
    fig.update_xaxes(title_text="Schritte in der neuen Halle", fixedrange=True)
    fig.update_yaxes(title_text="Güte in %", range=[-2, 105], fixedrange=True)
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return fig
