"""Handbeispiel (Flur mit fünf Feldern), Güte, Fahrverbot, die Änderungen an der Halle und der alte Speicher."""

import numpy as np
import pytest

import aer_change as ch
import aer_lernen as L
import aer_welten as W

N, O, S, WEST = range(4)

# Fünf gemerkte Schritte aus der alten Halle (Ziel in Feld 4): (Feld, Richtung, Punkte, Folgefeld, Ende); der letzte geht vom neuen Ziel (Feld 0) aus
ALT = [(3, O, 9.0, 4, True), (2, O, -1.0, 3, False), (1, WEST, -1.0, 0, False), (2, WEST, -1.0, 1, False), (0, O, -1.0, 1, False)]


def als_arrays(schritte):
    s, a, r, s2, e = zip(*schritte)
    return np.array(s), np.array(a), np.array(r, float), np.array(s2), np.array(e, bool)


def einmal_nachueben(daten):
    """Jeden Schritt einmal in der Reihenfolge, alpha = 1, leere Tabelle (von Hand)."""
    frei = lambda s: [a for a, ok in ((O, s < 4), (WEST, s > 0)) if ok]
    q = np.zeros((5, 4))
    for s, a, r, s2, e in zip(*daten):
        q[s, a] = r + (0.0 if e else 0.99 * max(q[s2, i] for i in frei(s2)))
    return q


def test_handbeispiel_unveraendert_zeigt_in_die_falsche_richtung():
    q = einmal_nachueben(als_arrays(ALT))
    assert (q[2, O], q[2, WEST]) == pytest.approx((-1 + 0.99 * 9, -1.0))          # Ost 7,91 gegen West -1: nach Osten, weg vom neuen Ziel


def test_handbeispiel_neu_belohnt_dreht_die_richtung(flur):
    _, neu = flur
    nb = W.neu_belohnt(als_arrays(ALT), neu)
    assert len(nb[0]) == 4                                   # der Schritt aus dem neuen Ziel ist verworfen
    assert list(nb[2]) == [-1.0, -1.0, 9.0, -1.0]
    assert list(nb[4]) == [False, False, True, False]
    q = einmal_nachueben(nb)
    assert (q[2, O], q[2, WEST]) == pytest.approx((-1.0, -1 + 0.99 * 9))           # West 7,91 gegen Ost -1: zum neuen Ziel


def test_handbeispiel_drei_von_fuenf_alten_schritten_sind_falsch(flur):
    _, neu = flur
    assert W.anzahl_falsch(als_arrays(ALT), neu) == 3        # ins alte Ziel, ins neue Ziel, aus dem neuen Ziel


def test_neu_belohnt_laesst_die_bewegung_unveraendert():
    w = W.halle(19)
    neu = W.aendern(w, "weit")
    d = W.alte_daten(w, 2000)
    nb = W.neu_belohnt(d, neu)
    behalten = d[0] != L.zellnr(neu)[neu.ziel]
    for i in (0, 1, 3):
        assert np.array_equal(nb[i], d[i][behalten])
    assert set(np.unique(nb[2])) <= {-1.0, 9.0}
    assert np.array_equal(nb[4], nb[2] == 9.0)


def test_alter_speicher_hat_m_schritte_und_die_herkunft_zaehlt_alle():
    w = W.halle(19)
    for m in (2000, 10000, 30000):
        d = W.alte_daten(w, m)
        assert all(len(x) == m for x in d)
        assert sum(W.herkunft(d).values()) == m
        assert set(W.herkunft(d)) <= set(w.zellen)


@pytest.mark.parametrize("h", [0, 5, 19, 27, 29])
def test_bestmoegliche_regel_hat_guete_eins(h):
    w = W.halle(h)
    pi = ch.loese_erlaubt(w, L.MESS)[2]
    assert L.Guete(w).von_politik(pi) == pytest.approx(1.0, abs=1e-9)


@pytest.mark.parametrize("art", W.AENDERUNGEN)
def test_fahrverbot_auch_beim_lernen_und_im_speicher(art):
    """Kein Schritt (neu gelernt oder aus dem alten Speicher) wählt eine Richtung gegen Rand oder Regal der Halle, in der er entstand."""
    w = W.halle(3)
    neu = W.aendern(w, art)
    s, a = L.lerne_schritte(neu, 3000, lauf=7, messen=False, aufzeichnen=True)["daten"][:2]
    assert L.erlaubt_zellen(neu)[s, a].all()
    s, a = W.alte_daten(w, 3000)[:2]
    assert L.erlaubt_zellen(w)[s, a].all()


@pytest.mark.parametrize("h", range(30))
def test_aenderungen_sind_wie_beschrieben(h):
    w = W.halle(h)
    e = ch.abstand_zu(w, w.ziel)
    weit, nah, regal = (W.aendern(w, art) for art in W.AENDERUNGEN)
    assert 1 <= e[nah.ziel] <= 4 and nah.ziel not in (w.start, w.ziel)
    frei = e[(np.arange(w.n) != w.start) & (e > 0)]
    assert e[weit.ziel] >= np.median(frei) and weit.ziel not in (w.start, w.ziel)
    zellen = W.neue_regalzellen(w, regal)
    assert len(zellen) == 1 and zellen[0] in ch.kuerzester_weg(w)
    assert regal.zellen[regal.ziel] == w.zellen[w.ziel]


def test_pruefpunkte_und_schritte_bis():
    p = L.pruefpunkte(15000)
    assert p[:3] == [0, 100, 200] and p[-1] == 15000 and 3000 in p and 3250 in p and 11000 in p
    assert L.schritte_bis([0, 100, 200], [0.1, 0.96, 0.2]) == 100
    assert L.schritte_bis([0, 100, 200], [0.1, 0.2, 0.3]) == 201
