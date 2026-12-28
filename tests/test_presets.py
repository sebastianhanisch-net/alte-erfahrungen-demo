"""Die vier Presets: Zahlen und Verdikte, Permalink-Abbildung, Prüfung in weiteren Gruppen."""

import numpy as np
import pytest

import aer_constants as C
import aer_evaluation as ev
import aer_presets as P

ERWARTET = {
    "Alter Speicher bremst": ({"neu": 600, "behalten": 1500, "belohnt": 600}, "warning", "Der alte Speicher bremst: 1 500 statt 600 Schritte."),
    "Alter Speicher hilft": ({"neu": 1000, "behalten": 700}, "success", "Hier hilft er: 700 statt 1 000 Schritte."),
    "Kaum ein Unterschied": ({"neu": 900, "behalten": 900, "belohnt": 500}, "info", None),
    "Auch neu belohnt bremst": ({"neu": 900, "behalten": 6500, "belohnt": 1300}, "warning", "Der alte Speicher bremst: 6 500 statt 900 Schritte."),
}


def test_jedes_preset_setzt_alle_regler_und_hat_eine_hilfe():
    assert list(C.PRESETS) == list(ERWARTET) == list(C.PRESET_HELP)
    for preset in C.PRESETS.values():
        assert set(preset) == set(P.PRESET_KEYS)
        assert preset["aenderung"] in C.AENDERUNGEN and preset["m"] in C.SPEICHER and 0 <= preset["halle"] <= C.HALLEN_MAX


def test_erstes_preset_ist_die_voreinstellung():
    assert next(iter(C.PRESETS.values())) == {"aenderung": C.DEFAULT_AENDERUNG, "m": C.DEFAULT_M, "halle": C.DEFAULT_HALLE}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_zahlen_und_verdikt(name):
    preset = C.PRESETS[name]
    a = ev.analyse(ev.Settings(preset["aenderung"], preset["m"], preset["halle"]))
    zahlen, art, text = ERWARTET[name]
    assert a.schritte == zahlen
    kind, satz = ev.verdict_behalten(a.schritte["neu"], a.schritte["behalten"], a.urteile["behalten"])
    assert kind == art
    if text is not None:
        assert satz == text


def test_preset_auch_neu_belohnt_bremst_und_kaum_ein_unterschied():
    a = ev.analyse(ev.Settings("weit", 30000, 27))
    assert ev.verdict_belohnt(a.schritte["neu"], a.schritte["belohnt"], a.urteile["belohnt"]).endswith("bremst: 1 300 statt 900 Schritte.")
    b = ev.analyse(ev.Settings("nah", 10000, 1))
    assert b.urteile["behalten"] == "unklar" and "gleich viele Schritte: 900" in ev.verdict_behalten(900, 900, b.urteile["behalten"])[1]


def test_preset_urteile_stehen_in_fuenf_weiteren_gruppen():
    """Aus den Daten: die Richtung, die ein Preset zeigt, kommt in 5 weiteren Gruppen zu 9 Läufen wieder heraus."""
    d = ev.daten()["presets"]
    assert d["Alter Speicher bremst"]["behalten"] == ["langsamer"] * C.PRUEFGRUPPEN
    assert d["Alter Speicher hilft"]["behalten"] == ["schneller"] * C.PRUEFGRUPPEN
    assert d["Kaum ein Unterschied"]["behalten"] == ["unklar"] * C.PRUEFGRUPPEN
    assert d["Auch neu belohnt bremst"]["behalten"] == d["Auch neu belohnt bremst"]["belohnt"] == ["langsamer"] * C.PRUEFGRUPPEN


def test_kurven_stehen_auf_derselben_achse():
    a = ev.analyse(ev.Settings("weit", 30000, 27))
    assert set(a.kurven) == {"neu", "behalten", "belohnt"}
    assert all(len(k) == len(a.punkte) for k in a.kurven.values())
    assert a.punkte[0] == 0 and np.all(np.diff(a.punkte) > 0)
