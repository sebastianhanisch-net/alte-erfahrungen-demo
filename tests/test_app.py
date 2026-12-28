"""Die App im AppTest: jedes Preset, jede Änderung, die Sätze, die auf der Seite stehen müssen, und was dort nicht stehen darf."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import aer_constants as C
import aer_evaluation as ev

APP = str(Path(__file__).resolve().parent.parent / "app.py")
ZEIT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def lauf(**qp):
    at = AppTest.from_file(APP, default_timeout=ZEIT)
    for k, v in qp.items():
        at.query_params[k] = str(v)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def seite(at):
    teile = [m.value for m in at.markdown] + [c.value for c in at.caption]
    for art in (at.success, at.warning, at.info):
        teile += [x.value for x in art]
    return "\n".join(teile)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_per_klick_zeigt_verdikt_und_hallensatz(name):
    at = lauf()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    preset = C.PRESETS[name]
    a = ev.analyse(ev.Settings(preset["aenderung"], preset["m"], preset["halle"]))
    assert [x.value for x in (*at.success, *at.warning, *at.info)] == [ev.verdict_behalten(a.schritte["neu"], a.schritte["behalten"], a.urteile["behalten"])[1]]
    text = seite(at)
    assert ev.satz_hallen(ev.daten(), preset["aenderung"], preset["m"]) in text
    assert [m.value for m in at.metric] == [ev.schritte_text(v) for v in a.schritte.values()]
    if "belohnt" in a.schritte:
        assert ev.verdict_belohnt(a.schritte["neu"], a.schritte["belohnt"], a.urteile["belohnt"]) in text
    else:
        assert "**Neu belohnt**" not in text


def test_pflichtsaetze_stehen_auf_der_seite():
    text = seite(lauf())
    assert "Der Roboter fährt nie gegen ein Regal,\ndas er neben sich sieht; rutschen kann er trotzdem dagegen." in text
    assert "dafür muss man das neue Ziel kennen" in text
    assert "95 %** heißt ungefähr: höchstens 5 Schritte" in text
    assert "Gegen den unveränderten Speicher ist neu belohnt in" in text


def test_beim_regal_steht_nichts_von_neu_belohnt_im_ergebnis():
    at = lauf(a="regal", h=5)
    assert len(at.metric) == 2 and "Gegen den unveränderten Speicher" not in seite(at)


@pytest.mark.parametrize("art", C.AENDERUNGEN)
def test_verbotene_saetze_stehen_nirgends(art):
    text = seite(lauf(a=art, h=3))
    for verboten in ("beseitigt das Bremsen", "die alten Belohnungen sind falsch", "verwerfen ist besser", "veraltetes Modell schadet", "wegen des Fahrverbots"):
        assert verboten not in text


def test_pdf_wird_erst_auf_klick_erzeugt():
    at = lauf()
    assert not at.get("download_button")
    at.button(key="pdf_knopf").click().run()
    assert not at.exception and at.get("download_button")
    at.sidebar.slider(key="halle_slider").set_value(9).run()
    assert not at.get("download_button")
