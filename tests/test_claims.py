"""Jede Zahl aus README und App: aus `aer_daten.json` gelesen bzw. billig neu gerechnet; Stichproben der teuren Messreihen werden neu gerechnet."""

from pathlib import Path

import pytest

import aer_constants as C
import aer_evaluation as ev
import aer_messung as M
import aer_welten as W
from aer_change import kuerzester_weg

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
D = ev.daten()
ZEILEN = {"weit": "Ziel weit weg", "nah": "ein paar Felder weiter", "regal": "Neues Regal"}


def im_readme(*teile):
    for t in teile:
        assert t in README, t


# ---------------------------------------------------------------- Stichproben gegen die Datei

def test_hauptreihe_stichprobe():
    neu = M.haupt((19,), groessen=(2000, 30000))
    for art in C.AENDERUNGEN:
        assert neu[art]["neu"] == [D["haupt"][art]["neu"][19]]
        for m, eintrag in neu[art]["speicher"].items():
            for name, werte in eintrag.items():
                if werte:
                    datei = D["haupt"][art]["speicher"][m][name][19]
                    assert werte == ([pytest.approx(datei)] if name == "treffer" else [datei]), (art, m, name)


def test_achsen_stichprobe():
    neu = M.achsen((2,), teile=("alpha=0.1", "spaet", "gleich"))
    for art in neu:
        for name, eintrag in neu[art].items():
            for verfahren, werte in eintrag.items():
                assert werte == [D["achsen"][art][name][verfahren][2]], (art, name, verfahren)


def test_presets_stichprobe():
    name = "Alter Speicher hilft"
    assert M.preset_pruefung((name,))[name] == D["presets"][name]


def test_datei_deckt_alle_hallen():
    for art in C.AENDERUNGEN:
        assert len(D["haupt"][art]["neu"]) == 30 and set(D["haupt"][art]["speicher"]) == {str(m) for m in C.SPEICHER}
    assert set(D["achsen"]["weit"]) == set(M.ACHSEN) and set(D["achsen"]["nah"]) == set(M.ACHSEN_NAH)


# ---------------------------------------------------------------- Zahlen in README

@pytest.mark.parametrize("art", C.AENDERUNGEN)
@pytest.mark.parametrize("m", C.SPEICHER)
def test_tabelle_im_readme(art, m):
    z = ev.zusammen(D, art, m)

    def spalte(v):
        return f"{v['schneller']}/{v['gleich']}/{v['langsamer']} ({v['klar_schneller']}/{v['klar_langsamer']})"

    v = z["behalten"]
    belohnt = ev.ganz(z["belohnt"]["a"]) if art != "regal" else "entfällt"
    zeile = f"| {ZEILEN[art]}, {ev.ganz(m)} | {ev.ganz(v['b'])} | {ev.ganz(v['a'])} | {belohnt} | {spalte(v)} | {spalte(z['belohnt']) if art != 'regal' else ''}"
    im_readme(zeile.rstrip())


def test_gegen_den_unveraenderten_speicher():
    for art, (lo, hi) in (("weit", (20, 22)), ("nah", (27, 28))):
        werte = [ev.zusammen(D, art, m)["belohnt_behalten"] for m in C.SPEICHER]
        assert (min(v["schneller"] for v in werte), max(v["schneller"] for v in werte)) == (lo, hi)
    assert max(ev.zusammen(D, "weit", m)["belohnt_behalten"]["langsamer"] for m in C.SPEICHER) == 1
    im_readme("in 20 bis 22 Hallen schneller (höchstens 1 langsamer), beim nahen in 27 bis 28")


def test_kleiner_speicher_und_weites_ziel():
    """„Ganz ohne langsamere Halle nur beim kleinen Speicher“: M = 2 000 hat keine, die größeren schon."""
    langsamer = [ev.zusammen(D, "weit", m)["belohnt"]["langsamer"] for m in C.SPEICHER]
    assert langsamer[0] == 0 and all(x > 0 for x in langsamer[1:])


def test_weites_ziel_bremst_und_neu_belohnt_haengt_an_der_einstellung():
    behalten = [ev.zusammen(D, "weit", m)["behalten"] for m in C.SPEICHER]
    assert (min(v["langsamer"] for v in behalten), max(v["langsamer"] for v in behalten)) == (18, 20)
    assert (min(v["gleich"] for v in behalten), max(v["gleich"] for v in behalten)) == (9, 10)
    achsen = ev.achsen_zahlen(D, "weit")
    a1, spaet = achsen["alpha=0.1"]["belohnt"], achsen["spaet"]["belohnt"]
    assert (a1["a"], a1["b"], a1["langsamer"]) == (750, 450, 18)
    assert (spaet["schneller"], spaet["langsamer"]) == (1, 16)
    im_readme("in 18 bis 20 von 30 Hallen (9 bis 10 gleich)", "750 gegen 450 Schritte, 18 Hallen langsamer", "1 Halle schneller und 16 sind langsamer")


def test_falsche_erinnerungen_und_treffer():
    assert ev.zusammen(D, "weit", 10000)["falsch"] == 440.5          # Mittel der beiden mittleren Hallen
    im_readme("im Median rund 440 von 10 000 alten Schritten", "0,5 %, 3,3 % und 3,9 %")
    assert ev.treffer_text(D) == "0,5 % bei M = 2 000, 3,3 % bei M = 10 000 und 3,9 % bei M = 30 000"


def test_andere_einstellungen():
    weit, nah = ev.achsen_zahlen(D, "weit"), ev.achsen_zahlen(D, "nah")
    assert (min(v["behalten"]["langsamer"] for v in weit.values()), max(v["behalten"]["langsamer"] for v in weit.values())) == (20, 23)
    assert max(v["behalten"]["schneller"] for v in weit.values()) == 3
    rest = [nah[n]["belohnt"]["schneller"] for n in ("alpha=1", "spaet", "gleich")]
    assert (min(rest), max(rest)) == (20, 23)
    a1 = nah["alpha=0.1"]["belohnt"]
    assert (a1["a"], a1["b"], a1["schneller"], a1["langsamer"]) == (2150, 1950, 11, 16)
    im_readme("in 20 bis 23 Hallen langsamer als „nur neu“, in höchstens 3 schneller", "in 20 bis 23 Hallen schneller als „nur neu“", "2 150 gegen 1 950 Schritte; 11 Hallen schneller, 16 langsamer")
    assert "in 20 bis 23 von 30 Hallen langsamer" in ev.satz_achsen(D, "weit") and "höchstens 3 schneller" in ev.satz_achsen(D, "weit")
    assert "20 bis 23 von 30 Hallen" in ev.satz_achsen(D, "nah") and "2 150 gegen 1 950" in ev.satz_achsen(D, "nah")
    assert ev.satz_achsen(D, "regal") == ""


def test_presets_im_readme():
    for name, zahlen in (("Alter Speicher bremst", "(weit, 10 000, Halle 19) 600 / 1 500 / 600"), ("Alter Speicher hilft", "(Regal, 10 000, Halle 5) 1 000 / 700"),
                         ("Kaum ein Unterschied", "(nah, 10 000, Halle 1) 900 / 900 / 500"), ("Auch neu belohnt bremst", "(weit, 30 000, Halle 27) 900 / 6 500 / 1 300")):
        preset = C.PRESETS[name]
        a = ev.analyse(ev.Settings(preset["aenderung"], preset["m"], preset["halle"]))
        assert zahlen.split(") ")[1] == " / ".join(ev.ganz(v) for v in a.schritte.values())
        im_readme(f"„{name}“ {zahlen}")


def test_neues_regal_verlaengert_den_weg_meist_nicht():
    """README und App: ein zusätzliches Regal je Halle, der kürzeste Weg bleibt in 26 von 30 Hallen gleich lang."""
    laenger = []
    for h in range(W.HALLEN):
        w = W.halle(h)
        laenger.append(len(kuerzester_weg(W.aendern(w, "regal"))) - len(kuerzester_weg(w)))
    assert (len(laenger), sum(d == 0 for d in laenger)) == (30, 26)
    app = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
    im_readme("in 26 von 30 Hallen gleich lang")
    assert "in 26 von 30 Hallen gleich lang" in app
