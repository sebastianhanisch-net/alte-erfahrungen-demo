"""Orakel: eine zweite Lernschleife mit Speicher und Güterechnung in reinem Python (eigenes SplitMix64, eigene Halle aus der Wandmatrix, Gauß-Seidel statt
linearem Gleichungssystem), dazu eine Gegenzählung für „neu belohnt“ und für die falschen Erinnerungen.

Verglichen werden die Q-Tabellen (gleiche Rechenreihenfolge: exakt) und die Güte an jedem Prüfpunkt (Toleranz)."""

import numpy as np
import pytest

import aer_lernen as L
import aer_welten as W

MASK = (1 << 64) - 1
SCHRITT = ((-1, 0), (0, 1), (1, 0), (0, -1))


def splitmix(seed, idx):
    z = (seed + (idx + 1) * 0x9E3779B97F4A7C15) & MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)


def uniform(seed, strom, lauf, zaehler):
    return (splitmix(seed, (strom << 48) | (lauf << 32) | zaehler) >> 11) / (1 << 53)


def ganzzahl(seed, strom, lauf, zaehler, n):
    return ((splitmix(seed, (strom << 48) | (lauf << 32) | zaehler) >> 32) * n) >> 32


class Halle:
    """Die Halle nur aus Wandmatrix, Start- und Zielzelle."""

    def __init__(self, w):
        self.zellen = list(w.zellen)
        frei = {z for z in self.zellen}
        self.start, self.ziel = w.zellen[w.start], w.zellen[w.ziel]
        self.folge = {(z, d): ((z[0] + SCHRITT[d][0], z[1] + SCHRITT[d][1]) if (z[0] + SCHRITT[d][0], z[1] + SCHRITT[d][1]) in frei else z)
                      for z in self.zellen for d in range(4)}
        self.erlaubt = {(r, c): [0, 1, 2, 3] for r in range(10) for c in range(10)}      # Zellen ohne Zustand (Regal, abgeschnitten): alles erlaubt
        self.erlaubt.update({z: ([d for d in range(4) if self.folge[z, d] != z] or [0, 1, 2, 3]) for z in self.zellen})
        self.p = w.p

    def nr(self, z):
        return 10 * z[0] + z[1]

    def guete(self, q, lauf, seed):
        """Regel: unter den erlaubten Richtungen mit Q >= Maximum - 1e-9 die mit der größten festen Priorität; Güte = V(Start) / V*(Start)."""
        pi = {}
        for i, z in enumerate(self.zellen):
            zeile = q.get(z, [0.0] * 4)
            grenze = max(zeile[d] for d in self.erlaubt[z]) - 1e-9
            pi[z] = max((d for d in self.erlaubt[z] if zeile[d] >= grenze), key=lambda d: uniform(seed, 14, lauf, i * 4 + d))

        def wert(aktionen):
            v = {z: 0.0 for z in self.zellen}
            for _ in range(20000):
                delta = 0.0
                for z in self.zellen:
                    if z == self.ziel:
                        continue
                    werte = []
                    for a in aktionen(z):
                        g = 0.0
                        for d, prob in ((a, 1 - self.p), ((a + 1) % 4, self.p / 2), ((a + 3) % 4, self.p / 2)):
                            z2 = self.folge[z, d]
                            g += prob * ((10.0 if z2 == self.ziel and z2 != z else 0.0) + 0.99 * v[z2])
                        werte.append(g)
                    neu = max(werte)
                    delta, v[z] = max(delta, abs(neu - v[z])), neu
                if delta < 1e-11:
                    return v[self.start]
            raise AssertionError("keine Konvergenz")

        return wert(lambda z: [pi[z]]) / wert(lambda z: self.erlaubt[z])


def lerne(w, budget, lauf, seed, q0=None, k=None, alt=(), punkte=()):
    h = Halle(w)
    q = {(r, c): (list(map(float, q0[10 * r + c])) if q0 is not None else [0.0] * 4) for r in range(10) for c in range(10)}      # je Gitterzelle
    speicher, werte = [], []
    if 0 in punkte:
        werte.append(h.guete(q, lauf, seed))
    s, t, ep = h.start, 0, 0

    def ziel_wert(r, z2, ende):
        return r if ende else r + 0.99 * max(q[z2][d] for d in h.erlaubt[z2])

    for g in range(budget):
        z = ep * 80 + t
        wahl = h.erlaubt[s]
        if uniform(seed, 10, lauf, z) < 0.1:
            a = ganzzahl(seed, 11, lauf, z, 4)
            if a not in wahl:
                a = wahl[int(uniform(seed, 51, lauf, g) * len(wahl))]
        else:
            grenze = max(q[s][d] for d in wahl) - 1e-9
            a = max((d for d in wahl if q[s][d] >= grenze), key=lambda d: uniform(seed, 13, lauf, z * 4 + d))
        u = uniform(seed, 12, lauf, z)
        richtung = (a + 1) % 4 if u < h.p / 2 else ((a + 3) % 4 if u < h.p else a)
        s2 = h.folge[s, richtung]
        r = -1.0 + (10.0 if s2 == h.ziel and s2 != s else 0.0)
        ende = s2 == h.ziel
        q[s][a] += 0.5 * (ziel_wert(r, s2, ende) - q[s][a])
        if k is not None:
            speicher.append((s, a, r, s2, ende))
            anzahl = len(alt) + g + 1
            for j in range(g * k, g * k + k):
                i = int(uniform(seed, 41, lauf, j) * anzahl)
                x, b, rr, y, f = alt[i] if i < len(alt) else speicher[i - len(alt)]
                q[x][b] += 0.5 * (ziel_wert(rr, y, f) - q[x][b])
        t, s = t + 1, s2
        if ende or t >= 80:
            s, t, ep = h.start, 0, ep + 1
        if g + 1 in punkte:
            werte.append(h.guete(q, lauf, seed))
    tabelle = np.zeros((100, 4))
    for zelle, zeile in q.items():
        tabelle[h.nr(zelle)] = zeile
    return tabelle, werte


def test_splitmix_referenzwerte():
    assert (splitmix(0, 0), splitmix(0, 1), splitmix(0, 2)) == (0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F)


def als_liste(daten):
    """Gitterzellen (0 bis 99) als (Zeile, Spalte)."""
    return [((int(s) // 10, int(s) % 10), int(a), float(r), (int(s2) // 10, int(s2) % 10), bool(e)) for s, a, r, s2, e in zip(*daten)]


FAELLE = [(h, art, lauf, q) for h, art, lauf in ((19, "weit", 171), (5, "regal", 45), (1, "nah", 9))
          for q in ("neu", "behalten", "belohnt") if not (art == "regal" and q == "belohnt")]          # beim Regal gibt es nichts neu auszurechnen


@pytest.mark.parametrize("h, art, lauf, quelle", FAELLE)
def test_lernschleife_mit_speicher_gegen_reines_python(h, art, lauf, quelle):
    w = W.halle(h)
    neu = W.aendern(w, art)
    alt = None
    if quelle != "neu":
        alt = W.alte_daten(w, 1500)
        if quelle == "belohnt":
            alt = W.neu_belohnt(alt, neu)
    punkte = (0, 100, 500, 1200)
    mein = L.lerne_schritte(neu, 1200, lauf=lauf, k=4, alt=alt)
    q, werte = lerne(neu, 1200, lauf, 0, k=4, alt=als_liste(alt) if alt is not None else (), punkte=punkte)
    assert np.array_equal(mein["Q"], q)
    assert [mein["guete"][mein["punkte"].index(p)] for p in punkte] == pytest.approx(werte, abs=1e-7)


def test_alter_speicher_ist_der_anfang_des_langen_lernlaufs():
    """Die ersten M Schritte des Laufs über 40 000 Schritte, unabhängig nachgerechnet."""
    w = W.halle(19)
    lang = L.lerne_schritte(w, 40000, lauf=w.seed, seed=100, aufzeichnen=True, messen=False)["daten"]
    for m in (2000, 10000, 30000):
        for a, b in zip(W.alte_daten(w, m), lang):
            assert np.array_equal(a, b[:m])
    halle = Halle(w)
    q, _ = lerne(w, 2000, w.seed, 100)
    assert np.array_equal(L.lerne_schritte(w, 2000, lauf=w.seed, seed=100, messen=False)["Q"], q) and halle.start == w.zellen[w.start]


@pytest.mark.parametrize("h, art", [(19, "weit"), (1, "nah"), (27, "weit")])
def test_neu_belohnt_gegen_gegenzaehlung(h, art):
    w = W.halle(h)
    neu = W.aendern(w, art)
    alt = als_liste(W.alte_daten(w, 3000))
    halle = Halle(neu)
    erwartet = [(s, a, -1.0 + (10.0 if s2 == halle.ziel and s2 != s else 0.0), s2, s2 == halle.ziel) for s, a, r, s2, e in alt if s != halle.ziel]
    assert als_liste(W.neu_belohnt(W.alte_daten(w, 3000), neu)) == erwartet
    assert W.anzahl_falsch(W.neu_belohnt(W.alte_daten(w, 3000), neu), neu) == 0


@pytest.mark.parametrize("h, art", [(5, "regal"), (19, "weit"), (1, "nah")])
def test_falsche_erinnerungen_gegen_gegenzaehlung(h, art):
    """Ein alter Schritt kommt in der neuen Halle so nicht mehr vor: Die Richtung a ist jetzt verboten, oder kein Rutschfall führt von s mit a zu s2 mit
    denselben Punkten und demselben Ende."""
    w = W.halle(h)
    neu = W.aendern(w, art)
    halle = Halle(neu)
    frei = set(halle.zellen)

    def moeglich(s, a, r, s2, e):
        if s not in frei or s == halle.ziel:
            return False
        if halle.folge[s, a] == s and any(halle.folge[s, k] != s for k in range(4)):        # Fahrverbot
            return False
        for d in (a, (a + 1) % 4, (a + 3) % 4):
            z2 = halle.folge[s, d]
            if z2 == s2 and r == -1.0 + (10.0 if z2 == halle.ziel and z2 != s else 0.0) and e == (z2 == halle.ziel):
                return True
        return False

    daten = W.alte_daten(w, 3000)
    assert W.anzahl_falsch(daten, neu) == sum(not moeglich(*x) for x in als_liste(daten))
