"""Die Messreihen über die 30 Hallen (rechnet `tools/aer_erzeugen.py`, Ergebnis in `aer_daten.json`; die Tests rechnen Stichproben davon neu).

Jede Funktion nimmt die Liste der Hallen, damit ein Test dieselbe Rechnung für wenige Hallen wiederholen kann."""

import numpy as np

import aer_constants as C
import aer_lernen as L
import aer_rng as rng
import aer_welten as W
from aer_change import BEL, erlaubt
from aer_world import rutsch_richtung

ALLE = tuple(range(C.HALLEN_MAX + 1))
ACHSEN_M = 10000
# Name -> (Herkunft der alten Schritte, Abweichungen der Lernschleife)
ACHSEN = {"alpha=0.1": ("frueh", dict(alpha=0.1)), "alpha=1": ("frueh", dict(alpha=1.0)), "k=1": ("frueh", dict(k=1)), "k=12": ("frueh", dict(k=12)),
          "spaet": ("spaet", {}), "gleich": ("gleich", {}), "eps=0.02": ("frueh", dict(eps=0.02)), "eps=0.3": ("frueh", dict(eps=0.3))}
ACHSEN_NAH = ("alpha=0.1", "alpha=1", "spaet", "gleich")


def speicher_variante(w, herkunft, m):
    """Die alten Schritte: 'frueh' (die ersten m des Lernlaufs), 'spaet' (die letzten m von 40 000), 'gleich' (Felder und Richtungen gleichverteilt)."""
    if herkunft == "frueh":
        return W.alte_daten(w, m)
    if herkunft == "spaet":
        return tuple(x[-m:] for x in W.alte_daten(w, W.QUELLE_SCHRITTE))
    z = L.zellnr(w)
    frei = np.flatnonzero(~w.endzustand)
    s = frei[rng.ganzzahl(100, rng.STROM_DATEN, w.seed, np.arange(m), len(frei))]
    e = erlaubt(w)[s]
    k = rng.ganzzahl(101, rng.STROM_DATEN, w.seed, np.arange(m), e.sum(axis=1))
    a = (np.cumsum(e, axis=1) <= k[:, None]).sum(axis=1)                # gleichverteilt unter den erlaubten Richtungen
    d = rutsch_richtung(a, rng.uniform(102, rng.STROM_DATEN, w.seed, np.arange(m)), w.p, "quer")
    s2 = w.bewegung[s, d]
    return (z[s], a.astype(np.int64), BEL.tabelle(w)[s, d], z[s2], w.endzustand[s2])


def gruppe(neu_w, h, alt, n=C.LAEUFE, gruppe_nr=0, k=C.K, alpha=L.ALPHA, eps=L.EPS):
    """n Läufe (Lauf-Seeds 1000 * gruppe_nr + n * h + r): Schritte bis 95 % (nie erreicht: Budget + 1)."""
    aus = []
    for r in range(n):
        e = L.lerne_schritte(neu_w, C.BUDGET, lauf=1000 * gruppe_nr + n * h + r, alpha=alpha, eps=eps, k=k, alt=alt, stop=(L.SCHWELLE, C.STOP_AB))
        aus.append(L.schritte_bis(e["punkte"], e["guete"]))
    return aus


def haupt(hallen=ALLE, groessen=C.SPEICHER):
    """Je Änderung: „nur neu“ (9 Läufe je Halle) und je Speichergröße „behalten“ und „neu belohnt“, dazu falsche Einträge und Anteil der Schritte ins alte Ziel."""
    aus = {art: {"neu": [], "speicher": {str(m): {"behalten": [], "belohnt": [], "falsch": [], "treffer": []} for m in groessen}} for art in C.AENDERUNGEN}
    for h in hallen:
        w = W.halle(h)
        voll = W.alte_daten(w, max(groessen))
        for art in C.AENDERUNGEN:
            neu_w = W.aendern(w, art)
            aus[art]["neu"].append(gruppe(neu_w, h, None))
            for m in groessen:
                d = tuple(x[:m] for x in voll)
                z = aus[art]["speicher"][str(m)]
                z["behalten"].append(gruppe(neu_w, h, d))
                if art != "regal":
                    z["belohnt"].append(gruppe(neu_w, h, W.neu_belohnt(d, neu_w)))
                z["falsch"].append(W.anzahl_falsch(d, neu_w))
                z["treffer"].append(float(np.mean(d[4])))
    return aus


def achsen(hallen=ALLE, n=3, teile=None):
    """Andere Werte für α, k, ε, späte oder gleichverteilte alte Schritte (M = 10 000), 3 Läufe je Halle; beim nahen Ziel nur ein Teil davon."""
    aus = {"weit": {}, "nah": {}}
    for art in aus:
        for name, (herkunft, kw) in ACHSEN.items():
            if (art == "nah" and name not in ACHSEN_NAH) or (teile is not None and name not in teile):
                continue
            eintrag = {"neu": [], "behalten": [], "belohnt": []}
            for h in hallen:
                w = W.halle(h)
                neu_w = W.aendern(w, art)
                d = speicher_variante(w, herkunft, ACHSEN_M)
                eintrag["neu"].append(gruppe(neu_w, h, None, n, **kw))
                eintrag["behalten"].append(gruppe(neu_w, h, d, n, **kw))
                eintrag["belohnt"].append(gruppe(neu_w, h, W.neu_belohnt(d, neu_w), n, **kw))
            aus[art][name] = eintrag
    return aus


def preset_pruefung(namen=None):
    """Jedes Preset in 5 weiteren, unabhängigen Gruppen von je 9 Läufen: Urteil je Gruppe gegen „nur neu“."""
    aus = {}
    for name, preset in C.PRESETS.items():
        if namen is not None and name not in namen:
            continue
        h, art, m = preset["halle"], preset["aenderung"], preset["m"]
        w = W.halle(h)
        neu_w = W.aendern(w, art)
        d = W.alte_daten(w, m)
        quellen = {"behalten": d}
        if art != "regal":
            quellen["belohnt"] = W.neu_belohnt(d, neu_w)
        urteile = {n: [] for n in quellen}
        for j in range(1, C.PRUEFGRUPPEN + 1):
            neu = gruppe(neu_w, h, None, gruppe_nr=j)
            for n, alt in quellen.items():
                urteile[n].append(L.urteil(gruppe(neu_w, h, alt, gruppe_nr=j), neu, C.KLAR))
        aus[name] = urteile
    return aus


ABSCHNITTE = {"haupt": haupt, "achsen": achsen, "presets": preset_pruefung}
