"""Was mache ich mit dem alten Speicher? – interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Lagerroboter übt beim Lernen gemerkte Schritte nach. In seiner Halle ändert sich etwas (Ziel versetzt oder Regal dazu). Verglichen wird: nur neue Schritte merken, den alten Speicher
unverändert behalten oder ihn mit dem neuen Ziel neu belohnen. Jede Ansicht rechnet 9 Läufe je Verfahren live; die Zahlen über 30 Hallen liegen in `aer_daten.json`
(Neuberechnung: `tools/aer_erzeugen.py`).

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import: gleiche Rundung auf jedem Rechner
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import aer_constants as C
import aer_evaluation as ev
from aer_layout import dunkles_design, kopf_css
from aer_pdf_export import bericht
from aer_presets import (
    andere_halle,
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)
from aer_visualization import figur_guete, figur_halle

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Was mache ich mit dem alten Speicher? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=64)
def _analyse(aenderung, m, halle):
    return ev.analyse(ev.Settings(aenderung, m, halle))


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in aer_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧠 Was mache ich mit dem alten Speicher?")

st.markdown(
    """
Ein Lagerroboter lernt, zum Ziel zu fahren, und **merkt sich seine Schritte**: sein **Speicher**. Dann ändert sich etwas in der Halle, und beim neuen Lernen **übt er gemerkte Schritte immer wieder nach**.
Soll er die **alten Erinnerungen behalten**, ihre **Punkte neu ausrechnen** oder **nur noch Neues merken**?

Weiter unten: **Wo die Annahmen enden** und die **Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert Was mache ich mit dem alten Speicher?", expanded=True):
    st.markdown(
        """
1. **Halle:** 10 × 10 Felder, etwa 22 % Regale. Der Roboter startet unten links, fährt in vier Richtungen und **rutscht** in 10 % der Schritte zur Seite (5 % je Seite). Der Roboter fährt nie gegen ein Regal,
das er neben sich sieht; rutschen kann er trotzdem dagegen.
2. **Lernen:** **Q-Learning** merkt sich je Feld und Richtung eine Zahl, wie gut es von dort weitergeht (−1 Punkt je Schritt, +10 am Ziel). In der neuen Halle legt er außerdem jeden Schritt (Feld,
Richtung, Punkte, Folgefeld) in den **Speicher** und übt nach jedem neuen Schritt **4 gemerkte Schritte** nach. In der alten Halle hat er **ohne Nachüben** gelernt und seine Schritte nur gespeichert.
3. **Die Änderung:** Danach lernt der Roboter **von null** (leere Tabelle). Aus der alten Halle hat er nur den Speicher, nämlich die ersten **M** Schritte dieses Lernlaufs ohne Nachüben.
4. **Drei Möglichkeiten:** **nur neu** (alter Speicher weg), **alt behalten** (alte und neue Schritte gemischt nachüben) oder **alt neu belohnt** (die Punkte jedes alten Schritts mit dem neuen Ziel neu
ausrechnen; dafür muss man das neue Ziel kennen). Bei einem neuen Regal gibt es nichts neu auszurechnen: Die Punkte stimmen, nur manche Fahrten nicht mehr.
5. **Güte:** Welchen Teil des bestmöglichen Werts am Ziel die gelernte Regel vom Start aus erreicht (10 Punkte am Ziel, je Schritt 1 % weniger), exakt ausgerechnet. **95 %** heißt ungefähr: höchstens 5 Schritte
Umweg. Gezählt wird bis zum ersten Prüfpunkt (alle 100 bis 1 000 Schritte), an dem die Regel das schafft.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    aenderung = st.radio("Änderung", C.AENDERUNGEN, key="aenderung_wahl", format_func=C.AENDERUNG_NAMEN.get,
                         help="Weit weg: neues Ziel in der vom alten Ziel weiter entfernten Hälfte der Halle. Ein paar Felder weiter: 1 bis 4 Schritte vom alten. "
                              "Neues Regal: ein Regal auf einem kürzesten Weg.")
    m = st.radio("Größe des alten Speichers M", C.SPEICHER, key="m_wahl", format_func=ev.ganz, horizontal=True,
                 help="So viele Schritte hat der Roboter in der alten Halle gemerkt (die ersten M eines Lernlaufs ohne Nachüben dort).")
    halle = st.slider("Halle (Zufalls-Seed)", *bounds("halle_slider"), key="halle_slider", help="Legt Regale, neues Ziel und alle Zufallswerte fest.")
    st.button("🎲 Andere Halle", width="stretch", on_click=andere_halle)

sync_query_params({"aenderung_wahl": aenderung, "m_wahl": int(m), "halle_slider": int(halle)})

with st.spinner("Lernläufe werden gerechnet …"):
    a = _analyse(aenderung, int(m), int(halle))
daten = ev.daten()

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.markdown(f"**Schritte in der neuen Halle bis 95 % Güte** (Median aus {C.LAEUFE} Läufen)")
spalten = st.columns(len(a.schritte))
for spalte, (name, wert) in zip(spalten, a.schritte.items()):
    spalte.metric(C.VERFAHREN_NAMEN[name].capitalize(), ev.schritte_text(wert))

links, rechts = st.columns(2)
with links:
    st.plotly_chart(figur_halle(a), width="stretch", key="bild_halle")
    lage = "Gelb „neu“: das neue Regal." if aenderung == "regal" else "Grün „neu“: das neue Ziel, grau „alt“: das alte."
    st.caption(f"Orange: wo die alten Schritte im Speicher beginnen (je größer der Punkt, desto mehr). {lage} "
               f"Von {ev.ganz(int(m))} alten Schritten könnten **{ev.ganz(a.falsch)}** so in der neuen Halle nicht vorkommen.")
with rechts:
    st.plotly_chart(figur_guete(a), width="stretch", key="bild_guete")
    st.caption(f"Güte (Anteil am bestmöglichen Wert; 95 % heißt höchstens etwa 5 Schritte Umweg) während des Lernens in der neuen Halle (Median aus {C.LAEUFE} Läufen; ein Lauf, der schon fertig ist, zählt mit seinem letzten Wert).")

kern_art, kern_text = ev.verdict_behalten(a.schritte["neu"], a.schritte["behalten"], a.urteile["behalten"])
belohnt_text = ev.verdict_belohnt(a.schritte["neu"], a.schritte["belohnt"], a.urteile["belohnt"]) if "belohnt" in a.schritte else ""
hallen_text = ev.satz_hallen(daten, aenderung, int(m))

# Der PDF-Bericht wird erst auf Klick erzeugt.
stand = (aenderung, int(m), int(halle))
if st.button("📄 PDF erstellen", key="pdf_knopf"):
    zeilen_pdf = [("Änderung", C.AENDERUNG_NAMEN[aenderung]), ("Alter Speicher M", ev.ganz(int(m))), ("Halle (Zufalls-Seed)", str(int(halle)))]
    zeilen_pdf += [(f"Schritte bis 95 %, {C.VERFAHREN_NAMEN[n]} (Median)", ev.schritte_text(v)) for n, v in a.schritte.items()]
    zeilen_pdf.append(("Alte Schritte, die so nicht mehr vorkommen", f"{ev.ganz(a.falsch)} von {ev.ganz(int(m))}"))
    st.session_state["pdf"] = (bericht("Was mache ich mit dem alten Speicher?", zeilen_pdf, [t for t in (kern_text, belohnt_text, hallen_text) if t]), stand)
if st.session_state.get("pdf", (None, None))[1] == stand:
    st.download_button("📥 PDF herunterladen", st.session_state["pdf"][0], file_name="alter-speicher.pdf", mime="application/pdf", key="pdf_laden")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Hilft oder bremst der alte Speicher?")
getattr(st, kern_art)(kern_text)
if belohnt_text:
    st.markdown(belohnt_text)
st.markdown(hallen_text)
st.caption(
    f"„Klar“ heißt: in mindestens {C.KLAR} der {C.LAEUFE} Läufe mit gleichem Zufalls-Seed. Die Schritte in der alten Halle zählen nicht mit. "
    f"M ändert nicht nur die Menge, sondern auch den Anteil der Schritte ins alte Ziel (Speicher ohne Nachüben gesammelt; Median über 30 Hallen: {ev.treffer_text(daten)}). "
    f"{ev.satz_achsen(daten, aenderung)}"
)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was das bedeutet | Wer setzt an |
|---|---|---|
| **Die Änderung ist bekannt** | Der Wechsel wird nicht bemerkt, sondern vorausgesetzt. Für „neu belohnt“ muss auch das neue Ziel bekannt sein. | [Die Welt ändert sich (Bandits)](https://sebastianhanisch-bandit-wandel-demo.streamlit.app/) |
| **Alte und neue Schritte sind gleich viel wert** | Gezogen wird gleichmäßig. Alte Schritte nach Alter verwerfen oder gewichten ist nicht gebaut. | [DQN](https://sebastianhanisch-dqn-demo.streamlit.app/), [Zielnetz](https://sebastianhanisch-zielnetz-demo.streamlit.app/) zeigen den Speicher mit Netz |
| **Gelernt wird aus Schritten, nicht aus einem Modell** | Ein veraltetes **Modell** der Halle ist eine verwandte Frage. | [Dyna-Q](https://sebastianhanisch-dyna-q-demo.streamlit.app/) |
| **Kleine Halle** | 10 × 10 Felder, Rutschen mit p = 0,1, α = 0,5, k = 4. Für andere Größen und andere Störungen ist nichts gemessen. | - |
| **Ein neues Regal** | Je Halle ist nur ein zusätzliches Regal gemessen. Der kürzeste Weg bleibt dabei in 26 von 30 Hallen gleich lang. | - |
"""
)

st.markdown("---")

# --- Mathematik -----------------------------------------------------------------------------------------------------------------------------

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist eine Halle als Raster mit Start, Ziel und Rutschen, die sich einmal ändert, und gemerkte Schritte aus der Zeit davor. Gesucht ist eine Regel (je Feld eine Richtung), die vom Start möglichst schnell
zum Ziel führt. Der Lerner kennt die Halle nicht.

| Symbol | Bedeutung |
|---|---|
| $s$, $a$ | Feld, Richtung (gewählt wird nur eine erlaubte: nicht gegen Wand oder Regal der Halle, in der der Schritt entsteht) |
| $Q(s,a)$ | gelernter Wert der Richtung $a$ im Feld $s$ |
| $(s,a,r,s')$ | ein gemerkter Schritt: Feld, Richtung, Punkte, Folgefeld |
| $r$ | Punkte des Schritts: $-1$, am Ziel $-1+10$ |
| $M$ | Zahl der alten gemerkten Schritte |
| $k = 4$ | nachgeübte Schritte je neuem Schritt |
| $\alpha = 0{,}5$, $\varepsilon = 0{,}1$ | Schrittweite, Anteil zufälliger Schritte |
| $\gamma = 0{,}99$, $p = 0{,}1$ | Abzinsung je Schritt, Wahrscheinlichkeit zu rutschen |

**Lernschritt** (Q-Learning mit Speicher): erst der neue Schritt, dann $k$ Schritte, gleichmäßig aus altem und neuem Speicher gezogen:
$\;Q(s,a) \leftarrow Q(s,a) + \alpha\,\big(r + \gamma \max_{a'} Q(s',a') - Q(s,a)\big)$. Endet die Fahrt am Ziel, entfällt der Folgeterm.

**Neu belohnt:** Für jeden alten Schritt wird $r$ und das Fahrtende mit dem **neuen** Ziel ausgerechnet; Schritte **aus** dem neuen Ziel werden verworfen (dort endet jetzt die Fahrt). Die Bewegung selbst bleibt, weil sich die Halle
nicht geändert hat.

**Güte.** Für die Regel $\pi$ wird ihr Wert unter einer Messbelohnung ausgerechnet (nur $+10$ am Ziel): $V^{\pi} = (I - \gamma P_{\pi})^{-1} r_{\pi}$. Die Güte ist $V^{\pi}(\text{Start}) / V^{*}(\text{Start})$.

**Einordnung.** Sutton und Barto (2018, Kapitel 8) zeigen am Planen mit einem gelernten Modell, was passieren kann, wenn das Modell nach einer Änderung nicht mehr stimmt. Andrychowicz u. a. (2017, Abschnitt 3) merken Schritte zusätzlich mit anderen
Zielen und rechnen dabei die Belohnung neu (Hindsight Experience Replay); das geht, weil das Ziel die Bewegung nicht beeinflusst. Hier endet die Fahrt am Ziel, deshalb wird auch das Ende neu gesetzt. Wie man alte Proben beim Übertragen gewichtet, untersuchen
Tirinzoni u. a. (2018); nur noch die jüngsten Beobachtungen zu verwenden (ein Fenster) kommt bei Cheung u. a. (2020) und Gajane u. a. (2018) vor. Beides ist hier nicht gebaut.

**Literatur.** R. S. Sutton, A. G. Barto: *Reinforcement Learning: An Introduction*, 2. Auflage, MIT Press 2018.
M. Andrychowicz u. a.: *Hindsight Experience Replay*, 2017.
A. Tirinzoni u. a.: *Importance Weighted Transfer of Samples in Reinforcement Learning*, 2018.
W. C. Cheung, D. Simchi-Levi, R. Zhu: *Reinforcement Learning for Non-Stationary Markov Decision Processes: The Blessing of (More) Optimism*, 2020.
P. Gajane, R. Ortner, P. Auer: *A Sliding-Window Algorithm for Markov Decision Processes with Arbitrarily Changing Rewards and Transitions*, 2018.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
