"""Die Auswertung einer Ansicht (9 Läufe je Verfahren), die Verdikte (reine Funktionen) und die Sätze über die 30 Hallen aus `aer_daten.json`."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import aer_constants as C
import aer_lernen as L
import aer_welten as W

DATEI = Path(__file__).resolve().parent / "aer_daten.json"


# ---------------------------------------------------------------- Zahlen als Text

def ganz(x) -> str:
    """Ganze Zahl mit Leerzeichen als Tausendertrennung: 15 000."""
    return f"{int(round(x)):,}".replace(",", " ")


def komma(x, stellen=1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def schritte_text(x, budget=C.BUDGET) -> str:
    """Schrittzahl; über dem Budget: nie erreicht."""
    return f"mehr als {ganz(budget)}" if x > budget else ganz(x)


def hallen_wort(n: int) -> str:
    return f"{n} Halle" if n == 1 else f"{n} Hallen"


# ---------------------------------------------------------------- eine Ansicht

@dataclass(frozen=True)
class Settings:
    aenderung: str = C.DEFAULT_AENDERUNG
    m: int = C.DEFAULT_M
    halle: int = C.DEFAULT_HALLE


@dataclass
class Analysis:
    settings: Settings
    alt_w: object
    neu_w: object
    herkunft: dict          # Feld -> Zahl der alten Schritte, die dort beginnen
    falsch: int             # alte Schritte, die in der neuen Halle nicht mehr vorkommen könnten
    laeufe: dict            # Verfahren -> Schritte bis 95 % je Lauf
    schritte: dict          # Verfahren -> Median
    urteile: dict           # 'behalten' / 'belohnt' -> 'schneller' | 'langsamer' | 'unklar' (gegen „nur neu“)
    punkte: list            # gemeinsame Schrittachse der Kurven
    kurven: dict            # Verfahren -> Median-Güte je Schritt


def kurven(ergebnisse, laenge):
    """Median der Güte je Prüfpunkt über die Läufe; ein Lauf, der früher endete, zählt danach mit seinem letzten Wert."""
    voll = [list(e["guete"]) + [e["guete"][-1]] * (laenge - len(e["guete"])) for e in ergebnisse]
    return np.median(np.array(voll), axis=0).tolist()


def analyse(settings: Settings) -> Analysis:
    w = W.halle(settings.halle)
    neu_w = W.aendern(w, settings.aenderung)
    daten = W.alte_daten(w, settings.m)
    quellen = {"neu": None, "behalten": daten}
    if settings.aenderung != "regal":
        quellen["belohnt"] = W.neu_belohnt(daten, neu_w)
    erg = {name: [L.lerne_schritte(neu_w, C.BUDGET, lauf=C.LAEUFE * w.seed + r, k=C.K, alt=alt, stop=(L.SCHWELLE, C.STOP_AB)) for r in range(C.LAEUFE)]
           for name, alt in quellen.items()}
    laeufe = {n: [L.schritte_bis(e["punkte"], e["guete"]) for e in es] for n, es in erg.items()}
    laengster = max((e for es in erg.values() for e in es), key=lambda e: len(e["punkte"]))
    punkte = laengster["punkte"]
    return Analysis(
        settings, w, neu_w, W.herkunft(daten), W.anzahl_falsch(daten, neu_w), laeufe, {n: int(np.median(v)) for n, v in laeufe.items()},
        {n: L.urteil(laeufe[n], laeufe["neu"], C.KLAR) for n in laeufe if n != "neu"}, punkte, {n: kurven(es, len(punkte)) for n, es in erg.items()},
    )


# ---------------------------------------------------------------- Verdikte

def verdict_behalten(s_neu: int, s_alt: int, urteil: str, budget: int = C.BUDGET) -> tuple[str, str]:
    """Erster Satz: unveränderter alter Speicher gegen „nur neu“. Zweige: nie erreicht, bremst, hilft, kein klarer Unterschied (bei gleichem Median „gleich“)."""
    x, y = schritte_text(s_alt, budget), schritte_text(s_neu, budget)
    if s_neu > budget or s_alt > budget:
        wer = "beide Verfahren" if (s_neu > budget and s_alt > budget) else ("„nur neu“" if s_neu > budget else "der alte Speicher")
        return "warning", f"95 % Güte wird in {ganz(budget)} Schritten nicht erreicht ({wer}): mit altem Speicher {x} Schritte, nur neu {y}."
    if urteil == "unklar":
        if s_alt == s_neu:
            return "info", f"Kein klarer Unterschied; die Läufe streuen. Mit und ohne alten Speicher sind es im Median gleich viele Schritte: {x}."
        return "info", f"Kein klarer Unterschied; die Läufe streuen. Mit altem Speicher {x} Schritte, nur neu {y} (Median)."
    if s_alt == s_neu:
        richtung = "bremst" if urteil == "langsamer" else "hilft"
        return "info", f"In den meisten Läufen {richtung} der alte Speicher, im Median sind es gleich viele Schritte: {x}."
    if urteil == "langsamer":
        return "warning", f"Der alte Speicher bremst: {x} statt {y} Schritte."
    return "success", f"Hier hilft er: {x} statt {y} Schritte."


def verdict_belohnt(s_neu: int, s_bel: int, urteil: str, budget: int = C.BUDGET) -> str:
    """Zweiter Satz: „alt neu belohnt“ gegen „nur neu“, gleiches Muster."""
    x, y = schritte_text(s_bel, budget), schritte_text(s_neu, budget)
    if s_neu > budget or s_bel > budget:
        return f"**Neu belohnt** (dafür muss man das neue Ziel kennen): 95 % nicht erreicht: {x} Schritte, nur neu {y}."
    vorsatz = "**Neu belohnt** (alte Punkte mit dem neuen Ziel neu ausgerechnet; dafür muss man es kennen)"
    if urteil == "unklar" or s_bel == s_neu:
        gleich = f"gleich viele Schritte wie „nur neu“: {x}" if s_bel == s_neu else f"{x} Schritte, nur neu {y}"
        return f"{vorsatz}: kein klarer Unterschied, {gleich}."
    wort = "bremst" if urteil == "langsamer" else "hilft"
    return f"{vorsatz} {wort}: {x} statt {y} Schritte."


# ---------------------------------------------------------------- 30 Hallen

def daten() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


def _je_halle(liste):
    return np.median(np.array(liste, dtype=float), axis=1)


def vergleich(a, b) -> dict:
    """a gegen b (Läufe je Halle): Median über die Hallen, Zahl der Hallen, in denen a schneller / gleich / langsamer ist, und klare Urteile."""
    ma, mb = _je_halle(a), _je_halle(b)
    u = [L.urteil(x, y, C.KLAR) for x, y in zip(a, b)] if len(a[0]) == C.LAEUFE else []
    return dict(n=len(ma), a=float(np.median(ma)), b=float(np.median(mb)), schneller=int((ma < mb).sum()), gleich=int((ma == mb).sum()),
                langsamer=int((ma > mb).sum()), klar_schneller=u.count("schneller"), klar_langsamer=u.count("langsamer"))


def zusammen(d: dict, art: str, m: int) -> dict:
    """Die Zahlen für die Sätze über die 30 Hallen."""
    z = d["haupt"][art]
    s = z["speicher"][str(m)]
    aus = {"behalten": vergleich(s["behalten"], z["neu"]), "falsch": float(np.median(s["falsch"])), "treffer": float(np.median(s["treffer"]))}
    if art != "regal":
        aus["belohnt"] = vergleich(s["belohnt"], z["neu"])
        aus["belohnt_behalten"] = vergleich(s["belohnt"], s["behalten"])
    return aus


def satz_hallen(d: dict, art: str, m: int) -> str:
    z = zusammen(d, art, m)
    v = z["behalten"]
    text = (f"**Über 30 Hallen** (je 9 Läufe, Median, M = {ganz(m)}): nur neu {ganz(v['b'])} Schritte, alt behalten {ganz(v['a'])}. Gegen nur neu ist der "
            f"unveränderte Speicher in {hallen_wort(v['schneller'])} schneller, in {v['gleich']} gleich, in {v['langsamer']} langsamer "
            f"(klar schneller in {v['klar_schneller']}, klar langsamer in {v['klar_langsamer']}).")
    if art != "regal":
        b, g = z["belohnt"], z["belohnt_behalten"]
        text += (f" Neu belohnt braucht {ganz(b['a'])} Schritte: gegen nur neu in {hallen_wort(b['schneller'])} schneller, in {b['gleich']} gleich, in "
                 f"{b['langsamer']} langsamer. Gegen den unveränderten Speicher ist neu belohnt in {hallen_wort(g['schneller'])} schneller, in {g['langsamer']} langsamer.")
    return text


def treffer_text(d: dict) -> str:
    """Anteil der alten Schritte ins alte Ziel je Speichergröße (Median über die Hallen)."""
    werte = [f"{komma(100 * zusammen(d, 'weit', m)['treffer'])} % bei M = {ganz(m)}" for m in C.SPEICHER]
    return ", ".join(werte[:-1]) + " und " + werte[-1]


NAMEN_ACHSEN = {"alpha=0.1": "α = 0,1", "alpha=1": "α = 1", "k=1": "k = 1", "k=12": "k = 12", "spaet": "später Speicher", "gleich": "gleichverteilter Speicher",
                "eps=0.02": "ε = 0,02", "eps=0.3": "ε = 0,3"}


def achsen_zahlen(d: dict, art: str) -> dict:
    """Je Variante (M = 10 000, 3 Läufe): behalten gegen neu und neu belohnt gegen neu."""
    return {name: {"behalten": vergleich(e["behalten"], e["neu"]), "belohnt": vergleich(e["belohnt"], e["neu"])} for name, e in d["achsen"][art].items()}


def satz_achsen(d: dict, art: str) -> str:
    """Wie stabil ist die Richtung gegen die versteckten Einstellungen. Nur beim weiten und nahen Ziel gemessen."""
    if art == "regal":
        return ""
    z = achsen_zahlen(d, art)
    namen = ", ".join(NAMEN_ACHSEN[n] for n in z)
    if art == "weit":
        lo, hi = min(v["behalten"]["langsamer"] for v in z.values()), max(v["behalten"]["langsamer"] for v in z.values())
        maxs = max(v["behalten"]["schneller"] for v in z.values())
        return (f"Andere Einstellungen ({namen}; M = 10 000, 3 Läufe): Der unveränderte Speicher ist in {lo} bis {hi} von 30 Hallen langsamer als nur neu, "
                f"in höchstens {maxs} schneller.")
    a1 = z["alpha=0.1"]["belohnt"]
    rest = [v["belohnt"]["schneller"] for n, v in z.items() if n != "alpha=0.1"]
    return (f"Andere Einstellungen ({namen}; M = 10 000, 3 Läufe): Neu belohnt ist schneller als nur neu in {min(rest)} bis {max(rest)} von 30 Hallen, "
            f"**bei α = 0,1 aber nicht**: {ganz(a1['a'])} gegen {ganz(a1['b'])} Schritte, {a1['schneller']} Hallen schneller, {a1['langsamer']} langsamer.")
