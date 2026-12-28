"""Verdikte als reine Funktionen: jeder Zweig, die Grenzen und die Zahlentexte."""

import pytest

import aer_evaluation as ev
import aer_lernen as L


@pytest.mark.parametrize("a, b, erwartet", [
    ([1] * 9, [2] * 9, "schneller"),
    ([1] * 8 + [3], [2] * 9, "schneller"),
    ([1] * 7 + [3, 3], [2] * 9, "unklar"),
    ([3] * 8 + [1], [2] * 9, "langsamer"),
    ([2] * 9, [2] * 9, "unklar"),
])
def test_urteil_acht_von_neun(a, b, erwartet):
    assert L.urteil(a, b) == erwartet


def test_erster_satz_bremst_hilft_unklar_gleich():
    assert ev.verdict_behalten(600, 1500, "langsamer") == ("warning", "Der alte Speicher bremst: 1 500 statt 600 Schritte.")
    assert ev.verdict_behalten(1000, 700, "schneller") == ("success", "Hier hilft er: 700 statt 1 000 Schritte.")
    kind, text = ev.verdict_behalten(800, 900, "unklar")
    assert kind == "info" and text == "Kein klarer Unterschied; die Läufe streuen. Mit altem Speicher 900 Schritte, nur neu 800 (Median)."
    kind, text = ev.verdict_behalten(900, 900, "unklar")
    assert kind == "info" and "gleich viele Schritte: 900" in text


@pytest.mark.parametrize("urteil, wort", [("langsamer", "bremst"), ("schneller", "hilft")])
def test_erster_satz_klar_aber_gleicher_median(urteil, wort):
    kind, text = ev.verdict_behalten(500, 500, urteil)
    assert kind == "info" and f"In den meisten Läufen {wort} der alte Speicher" in text and "500 statt" not in text


@pytest.mark.parametrize("s_neu, s_alt, wer", [(15001, 100, "„nur neu“"), (100, 15001, "der alte Speicher"), (15001, 15001, "beide Verfahren")])
def test_95_prozent_nie_erreicht(s_neu, s_alt, wer):
    kind, text = ev.verdict_behalten(s_neu, s_alt, "langsamer")
    assert kind == "warning" and "nicht erreicht" in text and wer in text and "mehr als 15 000" in text


def test_zweiter_satz_neu_belohnt():
    assert ev.verdict_belohnt(900, 500, "schneller").endswith("hilft: 500 statt 900 Schritte.")
    assert ev.verdict_belohnt(900, 1300, "langsamer").endswith("bremst: 1 300 statt 900 Schritte.")
    assert "kein klarer Unterschied, gleich viele Schritte wie „nur neu“: 600" in ev.verdict_belohnt(600, 600, "unklar")
    assert "kein klarer Unterschied, 400 Schritte, nur neu 600" in ev.verdict_belohnt(600, 400, "unklar")
    assert "95 % nicht erreicht" in ev.verdict_belohnt(900, 15001, "langsamer")
    assert all("Ziel" in ev.verdict_belohnt(900, 500, u) for u in ("schneller", "langsamer", "unklar"))      # sagt, dass man das Ziel kennen muss


def test_zahlentexte():
    assert ev.ganz(30000) == "30 000" and ev.komma(3.333, 1) == "3,3"
    assert ev.schritte_text(15001) == "mehr als 15 000" and ev.schritte_text(15000) == "15 000"
    assert ev.hallen_wort(1) == "1 Halle" and ev.hallen_wort(22) == "22 Hallen"


def test_vergleich_zaehlt_hallen_und_klare_urteile():
    a = [[100] * 9, [200] * 9, [400] * 9]
    b = [[200] * 9, [200] * 9, [300] * 9]
    v = ev.vergleich(a, b)
    assert (v["schneller"], v["gleich"], v["langsamer"], v["klar_schneller"], v["klar_langsamer"]) == (1, 1, 1, 1, 1)
    assert (v["a"], v["b"]) == (200.0, 200.0)
    drei = ev.vergleich([[1, 1, 1]], [[2, 2, 2]])
    assert drei["klar_schneller"] == 0                                    # bei 3 Läufen (Achsen) kein klares Urteil


def test_kurven_fuellen_beendete_laeufe_mit_dem_letzten_wert():
    erg = [{"guete": [0.0, 0.5, 1.0]}, {"guete": [0.0, 0.9]}, {"guete": [0.0, 0.3]}]
    assert ev.kurven(erg, 3) == pytest.approx([0.0, 0.5, 0.9])
