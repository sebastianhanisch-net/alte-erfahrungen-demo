"""Die Hallen und ihre drei Änderungen (neues Ziel ein paar Felder weiter, neues Ziel weit weg, ein neues Regal) und der alte Speicher: die gemerkten Schritte aus der alten Halle."""

import numpy as np

import aer_rng as rng
from aer_change import BEL, STROM_AENDERUNG, abstand_zu, erlaubt, mit_ziel, regal_dazu
from aer_lernen import GROESSE, lerne_schritte, zellnr
from aer_world import neue_welt

HALLEN = 30                 # Hallen 0 bis 29 (Zufalls-Seeds); für alle drei Änderungen sind sie definiert
P_RUTSCH = 0.1
QUELLE_SEED, QUELLE_SCHRITTE = 100, 40000      # Lernlauf in der alten Halle
NAH = 4                     # „ein paar Felder weiter“: 1 bis NAH Schritte vom alten Ziel
_ZAEHLER = {"nah": 3, "weit": 4}
AENDERUNGEN = ("weit", "nah", "regal")


def halle(h):
    """Halle mit Zufalls-Seed h: 10 x 10, Regale etwa 22 %, Rutschen quer mit p = 0,1, Start unten links, Ziel oben rechts."""
    return neue_welt(GROESSE, seed=h, p=P_RUTSCH)


def zielkandidaten(w, art):
    """Zellen für das neue Ziel (nie Start, nie altes Ziel), Abstand als kürzester Weg ohne Rutschen.
    'nah': 1 bis 4 Schritte vom alten Ziel. 'weit': die vom alten Ziel weiter entfernte Hälfte (Abstand >= Median aller möglichen Zellen)."""
    e = abstand_zu(w, w.ziel)
    frei = (np.arange(w.n) != w.start) & (e > 0)
    if art == "nah":
        return np.flatnonzero(frei & (e <= NAH))
    if art == "weit":
        return np.flatnonzero(frei & (e >= np.median(e[frei])))
    raise ValueError("art muss 'nah' oder 'weit' sein")


def ziel_neu(w, art, seed=1):
    """Neues Ziel: gleichverteilt aus den Kandidaten, fest je Halle (SplitMix64)."""
    kand = zielkandidaten(w, art)
    if not len(kand):
        raise ValueError("kein passendes Ziel")
    return mit_ziel(w, int(kand[int(rng.ganzzahl(seed, STROM_AENDERUNG, w.seed, _ZAEHLER[art], len(kand)))]))


def aendern(w, art, seed=1):
    """Die neue Halle zur Änderung 'weit', 'nah' oder 'regal' ('regal': ein Regal auf einem kürzesten Weg)."""
    if art in _ZAEHLER:
        return ziel_neu(w, art, seed)
    if art == "regal":
        return regal_dazu(w, 1)
    raise ValueError("art muss 'weit', 'nah' oder 'regal' sein")


def neue_regalzellen(w_alt, w_neu):
    """Zellen, die erst in der neuen Halle ein Regal sind."""
    return [(int(r), int(c)) for r, c in np.argwhere(w_neu.wand & ~w_alt.wand)]


def alte_daten(w, m):
    """Die ersten m Schritte (s, a, r, s2, ende) des Lernlaufs (ohne Nachüben) in der alten Halle, je Gitterzelle. Weil alle Zufallswerte zählerbasiert sind, ist das
    genau der Anfang des langen Laufs über 40 000 Schritte."""
    return lerne_schritte(w, m, lauf=w.seed, seed=QUELLE_SEED, aufzeichnen=True, messen=False)["daten"]


def neu_belohnt(daten, w_neu):
    """„Neu belohnt“: Belohnung und Ende jedes alten Schritts mit dem neuen Ziel neu ausrechnen (dafür muss man das neue Ziel kennen), Schritte AUS dem
    neuen Ziel verwerfen (dort endet jetzt die Fahrt). Nur bei einem versetzten Ziel sinnvoll."""
    s, a, r, s2, t = daten
    zg = zellnr(w_neu)[w_neu.ziel]
    ist = (s2 == zg) & (s2 != s)
    bleibt = s != zg
    rn = np.where(ist, BEL.schritt + BEL.ziel, BEL.schritt)
    return (s[bleibt], a[bleibt], rn[bleibt], s2[bleibt], (s2 == zg)[bleibt])


def anzahl_falsch(daten, w_neu):
    """Wie viele alte Schritte könnten so in der neuen Halle nicht vorkommen (Richtung jetzt verboten, Folgefeld unmöglich, Punkte oder Ende anders)?"""
    z = zellnr(w_neu)
    nummer = {int(c): i for i, c in enumerate(z)}
    tab = BEL.tabelle(w_neu)
    wahl = erlaubt(w_neu)
    falsch = 0
    for s, a, r, s2, t in zip(*[x.tolist() for x in daten]):
        i = nummer.get(s)
        ok = False
        if i is not None and wahl[i, a]:
            for d in range(4):
                if w_neu.W[a, d] > 0 and z[w_neu.bewegung[i, d]] == s2 and abs(tab[i, d] - r) < 1e-9 and bool(w_neu.endzustand[w_neu.bewegung[i, d]]) == t:
                    ok = True
                    break
        falsch += not ok
    return falsch


def herkunft(daten):
    """{Feld (Zeile, Spalte): wie viele alte Schritte von dort starten}."""
    zellen, anzahl = np.unique(daten[0], return_counts=True)
    return {(int(z) // GROESSE, int(z) % GROESSE): int(n) for z, n in zip(zellen, anzahl)}
