"""Randfälle: alle Reglerenden, unbrauchbare Permalink-Werte, PDF."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import aer_constants as C
import aer_evaluation as ev
import aer_presets as P
import aer_welten as W

APP = str(Path(__file__).resolve().parent.parent / "app.py")
ZEIT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


@pytest.mark.parametrize("halle", [0, C.HALLEN_MAX])
@pytest.mark.parametrize("m", [C.SPEICHER[0], C.SPEICHER[-1]])
@pytest.mark.parametrize("art", C.AENDERUNGEN)
def test_reglerenden_in_der_app(art, m, halle):
    at = AppTest.from_file(APP, default_timeout=ZEIT)
    at.query_params["a"] = art
    at.query_params["m"] = str(m)
    at.query_params["h"] = str(halle)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.sidebar.radio(key="aenderung_wahl").value == art
    assert at.sidebar.radio(key="m_wahl").value == m
    assert at.sidebar.slider(key="halle_slider").value == halle
    assert len(at.metric) == (2 if art == "regal" else 3) and all(x.value for x in at.metric)


@pytest.mark.parametrize("parameter, roh, key, erwartet", [
    ("h", "999", "halle_slider", C.HALLEN_MAX),
    ("h", "abc", "halle_slider", C.DEFAULT_HALLE),
    ("m", "5000", "m_wahl", C.DEFAULT_M),
    ("m", "2000", "m_wahl", 2000),
    ("a", "unsinn", "aenderung_wahl", C.DEFAULT_AENDERUNG),
])
def test_permalink_werte_werden_geprueft(parameter, roh, key, erwartet):
    at = AppTest.from_file(APP, default_timeout=ZEIT)
    at.query_params[parameter] = roh
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state[key] == erwartet


def test_andere_halle_waehlt_nie_dieselbe():
    for _ in range(2):
        at = AppTest.from_file(APP, default_timeout=ZEIT)
        at.run()
        vorher = at.sidebar.slider(key="halle_slider").value
        next(b for b in at.sidebar.button if b.label == "🎲 Andere Halle").click().run()
        assert at.sidebar.slider(key="halle_slider").value != vorher


def test_begrenze_nimmt_nur_gueltige_werte():
    spec = P.SETTING_SPECS["m_wahl"]
    assert P.begrenze(spec, "1e9") is None and P.begrenze(spec, "7") is None and P.begrenze(spec, "30000") == 30000


def test_alle_hallen_haben_alle_drei_aenderungen():
    for h in range(C.HALLEN_MAX + 1):
        w = W.halle(h)
        for art in C.AENDERUNGEN:
            assert W.aendern(w, art).n >= 2


def test_unbekannte_aenderung():
    with pytest.raises(ValueError):
        W.aendern(W.halle(0), "boden")
    with pytest.raises(ValueError):
        W.zielkandidaten(W.halle(0), "boden")


def test_pdf_hat_inhalt_und_ersetzt_sonderzeichen():
    from aer_pdf_export import bericht, latin1

    assert latin1("α ≥ 95 → „x“ −1") == 'alpha >= 95 -> "x" -1'
    pdf = bericht("Titel", [("Änderung", "Ziel weit weg")], [ev.verdict_behalten(600, 1500, "langsamer")[1]])
    assert pdf[:4] == b"%PDF" and len(pdf) > 800
