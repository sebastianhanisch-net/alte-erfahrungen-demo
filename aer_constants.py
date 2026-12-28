"""Regler-Grenzen, feste Annahmen, Farben und Presets."""

HALLEN_MAX = 29                 # Hallen 0 bis 29
LAEUFE = 9                      # Läufe je Halle und Verfahren
KLAR = 8                        # „klar schneller/langsamer“: in mindestens so vielen der 9 Läufe
BUDGET = 15000                  # höchstens so viele Schritte je Lauf
STOP_AB = 3000                  # ein Lauf endet am ersten Prüfpunkt ab hier, sobald er einmal 95 % Güte hatte
K = 4                           # Wiederholungen aus dem Speicher je Schritt
PRUEFGRUPPEN = 5                # weitere Neuner-Gruppen, in denen jedes Preset geprüft ist

AENDERUNGEN = ("weit", "nah", "regal")
AENDERUNG_NAMEN = {"weit": "Ziel weit weg", "nah": "Ziel ein paar Felder weiter", "regal": "Neues Regal"}
SPEICHER = (2000, 10000, 30000)
DEFAULT_AENDERUNG, DEFAULT_M, DEFAULT_HALLE = "weit", 10000, 19

VERFAHREN = ("neu", "behalten", "belohnt")
VERFAHREN_NAMEN = {"neu": "nur neu", "behalten": "alt behalten", "belohnt": "alt neu belohnt"}
FARBEN = {"neu": "#4c78a8", "behalten": "#e45756", "belohnt": "#54a24b"}

PRESETS = {
    "Alter Speicher bremst": {"aenderung": "weit", "m": 10000, "halle": 19},
    "Alter Speicher hilft": {"aenderung": "regal", "m": 10000, "halle": 5},
    "Kaum ein Unterschied": {"aenderung": "nah", "m": 10000, "halle": 1},
    "Auch neu belohnt bremst": {"aenderung": "weit", "m": 30000, "halle": 27},
}
PRESET_HELP = {
    "Alter Speicher bremst": "Halle 19, Ziel weit weg: Der unveränderte Speicher braucht viel länger als von vorn.",
    "Alter Speicher hilft": "Halle 5, neues Regal: Der alte Speicher spart Schritte, obwohl einige Erinnerungen nicht mehr stimmen.",
    "Kaum ein Unterschied": "Halle 1, Ziel ein paar Felder weiter: Behalten macht kaum einen Unterschied.",
    "Auch neu belohnt bremst": "Halle 27, Ziel weit weg, großer Speicher: Selbst mit neu ausgerechneten Belohnungen ist der alte Speicher hier langsamer als von vorn (1 300 statt 900).",
}
