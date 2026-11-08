"""Konstanten: Regler-Grenzen, Politiken, Bänder, Farben und Presets."""

N_MIN, N_MAX, DEFAULT_N = 6, 100, 6
SEED_MAX, DEFAULT_SEED = 999999, 0
ROUTES_MIN, ROUTES_MAX, DEFAULT_ROUTES = 2, 4, 3
FILL_MIN, FILL_MAX, FILL_STEP, DEFAULT_FILL = 60, 100, 2, 90   # Auslastung in Prozent: Kapazität = aufgerundet Gesamtnachfrage / (Zielroutenzahl · Auslastung)
CLUSTERS, CLUSTER_SIGMA = 3, 7.0              # Familie „In Gruppen“
FAMILIES = ("Kleine Karte (ganze Zahlen)", "Zufällig verteilt (0 bis 100)", "In Gruppen (0 bis 100)", "Handinstanz (n = 6)")
FAMILY_KEYS = ("small", "random", "clustered")   # Familie 3 (Handinstanz) hat keinen Generator
HAND_FAMILY = 3
DEFAULT_FAMILY = HAND_FAMILY
DEPOTS = ("In der Mitte", "In der Ecke")
DEFAULT_DEPOT = 0
EXACT_MAX = 12                                # bis zu dieser Größe rechnet die App das exakte Optimum
TOL = 1e-9                                    # Gleichstände und Gleichheit von Kosten: absolut
TIE = 1e-12                                   # Beim Einfügen zählt ein Kandidat nur als besser, wenn er um mehr als TIE besser ist
LEVEL_PP = 0.5                                # „gleichauf“: Unterschied unter einem halben Prozentpunkt

# Handinstanz aus den Stücken 1 bis 4 (Depot (0,0), Kapazität 7, Optimum 44,3623 mit den Routen (1 4) und (2 6 3 5))
HAND_XY = ((0.0, 0.0), (6.0, -6.0), (-2.0, 5.0), (-4.0, -4.0), (0.0, -7.0), (-1.0, -1.0), (-6.0, 3.0))
HAND_DEMAND = (3, 2, 2, 4, 2, 1)
HAND_CAPACITY = 7

NEIGHBORS = 8                                 # Nachbarn je Kunde für Verschieben und Tauschen in der Lokalsuche
LAMS = (0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0)

# Politiken beim Eintreffen eines Auftrags: Schlüssel -> (Name, Farbe). Reihenfolge = Reihenfolge der Tabellen.
POLICIES = {
    "EINF": ("Einfügen in die Routen", "#9aa5b1"),
    "EINF+LS": ("Einfügen + Lokalsuche", "#d8a13a"),
    "SPLIT": ("Neu-Split nach jedem Auftrag", "#2F6B65"),
    "SPLIT+LS": ("Neu-Split + Lokalsuche", "#4c78a8"),
    "SPLIT_5": ("Sammelfenster, alle 5 Aufträge", "#8fb8b3"),
    "SPLIT_10": ("Sammelfenster, alle 10 Aufträge", "#5f9d96"),
    "NEU": ("Neuplanung von Grund auf", "#c0504d"),
}
POLICY_KEYS = tuple(POLICIES)
# In der App wählbar: Politik und die Fensterbreite k des Sammelfensters
LIVE_POLICIES = ("EINF", "EINF+LS", "SPLIT", "SPLIT+LS", "SPLITK", "NEU")
LIVE_NAMES = {"EINF": "Einfügen in die Routen", "EINF+LS": "Einfügen + Lokalsuche", "SPLIT": "Neu-Split nach jedem Auftrag", "SPLIT+LS": "Neu-Split + Lokalsuche",
              "SPLITK": "Sammelfenster (Neu-Split alle k Aufträge)", "NEU": "Neuplanung von Grund auf"}
LIVE_COLORS = {"EINF": "#9aa5b1", "EINF+LS": "#d8a13a", "SPLIT": "#2F6B65", "SPLIT+LS": "#4c78a8", "SPLITK": "#8fb8b3", "NEU": "#c0504d"}
DEFAULT_POLICY = 2
WINDOW_MIN, WINDOW_MAX, DEFAULT_WINDOW = 1, 10, 5
KNOWN_SHARES = (25, 50, 75)                    # Anteil der von Anfang an bekannten Kunden in Prozent
DEFAULT_KNOWN = 50

# Bänder
BAND_SIZES = (12, 25, 50, 100)
FRESH_SIZES = (25, 50)
FRESH_ORDERS = 3                               # Eintreffensreihenfolgen je frischer Instanz
SHARE_SIZES = (25, 50)                         # Größen, für die auch 25 und 75 % bekannt gemessen sind (nur feste Instanzen)
BAND_FILE = "nas_bands.json"
BAND_SETS = ("fest", "frisch")
BAND_CELLS = ((1, 0), (2, 0), (1, 1), (2, 1))           # Karte (1 zufällig, 2 in Gruppen) und Depot (0 Mitte, 1 Ecke)
BAND_ROUTES, BAND_FILL = 3, 90
SOURCE_BANDS = "tvw_bands.json"                # Instanzen und Referenzen aus tourenbildung-verfahrenswahl-demo (Stück 15)

# Flottengrenze (Z107): Vorrechnung bei Auslastung 98 %, K = Mindestroutenzahl
FLEET_FILL = 98

# Live-Rechnung der App
LIVE_N_MAX = 25

ROUTE_COLORS = ("#2F6B65", "#c0504d", "#4c78a8", "#d8a13a", "#7b5ea7", "#8c564b", "#17becf", "#e377c2")
COLOR_REF = "#c0504d"
COLOR_CHANGED = "#c0504d"
COLOR_NEW = "#d8a13a"

# Presets (die Zahlen in den Hilfetexten prüft tests/test_claims.py); das erste ist die Voreinstellung
_H = {"n": 6, "family": 3, "depot": 0, "routes": 3, "fill": 90, "seed": 0, "known": 50, "policy": 2, "window": 5}
_K = {"n": 25, "family": 1, "depot": 0, "routes": 3, "fill": 90, "known": 50, "window": 5}
PRESETS = {
    "Handinstanz: zwei Wege": dict(_H),
    "Neu-Split gegen Einfügen (25 Kunden)": {**_K, "seed": 2, "policy": 2},
    "Das Sammelfenster ändert nur den Weg (25 Kunden)": {**_K, "seed": 2, "policy": 4},
    "Die Neuplanung ändert viel (25 Kunden)": {**_K, "seed": 3, "policy": 5},
    "Nur Bänder: 50 Kunden, 75 % bekannt": {"n": 50, "family": 1, "depot": 0, "routes": 3, "fill": 90, "seed": 1, "known": 75, "policy": 2, "window": 5},
}
PRESET_HELP = {
    "Handinstanz: zwei Wege": "Die Handinstanz der Stücke 1 bis 4, Seed 0: die Kunden 5, 3, 2 sind bekannt, 1, 6, 4 treffen in dieser Reihenfolge ein. Das Einfügen in die Routen trifft das Optimum 44,36 ohne Änderung; der Neu-Split endet bei 49,45 (+11,5 %) "
                              "mit 1 Änderung und drei Routen, die Neuplanung bei 44,36 mit 4 Änderungen. Neu-Split ist nicht auf jeder Instanz besser.",
    "Neu-Split gegen Einfügen (25 Kunden)": "25 Kunden, Karte zufällig, Depot in der Mitte, Seed 2, 12 bekannt, 13 treffen ein, Referenz 455,89 (gleich dem Offline-Plan). Einfügen endet bei 657,53 (+44,2 %) ohne Änderung; Neu-Split bei 498,31 (+9,3 %) mit 9 Änderungen; "
                                           "Einfügen + Lokalsuche bei 513,48 (+12,6 %) mit 35 Änderungen; die Neuplanung bei 455,89 (0,0 %) mit 46 Änderungen.",
    "Das Sammelfenster ändert nur den Weg (25 Kunden)": "Dieselbe Instanz, Sammelfenster mit k = 5: dieselbe Endlänge 498,31 wie der Neu-Split nach jedem Auftrag, aber 3 statt 9 Änderungen. Der Preis, die mittlere Wartezeit bis zur Zusage von 1,8 Eintreffen, "
                                                       "ist in diesem Modell ohne Zeitachse nicht bepreist.",
    "Die Neuplanung ändert viel (25 Kunden)": "25 Kunden, Seed 3. Die Neuplanung von Grund auf endet bei 565,80 (+4,8 %) mit 91 Änderungen, der Neu-Split bei 565,57 (+4,8 %) mit 10: dieselbe Länge mit einem Zehntel der Änderungen. "
                                              "Das Einfügen endet bei 836,13 (+54,9 %), Einfügen + Lokalsuche bei 612,33 (+13,4 %) mit 38 Änderungen.",
    "Nur Bänder: 50 Kunden, 75 % bekannt": "Über 25 Kunden rechnet die App nicht live, die Experimente „Kosten gegen Änderungen“ zeigen die Bänder. Bei 50 Kunden und 75 % von Anfang an bekannt (16 feste Instanzen, im Mittel 13 Eintreffen) endet das Einfügen "
                                           "28,1 % über der Referenz, der Neu-Split bei 16,0 % mit 9,4 Änderungen je Tag (53 % des Gewinns der Neuplanung), Einfügen + Lokalsuche bei 7,6 % mit 50,2, die Neuplanung bei 5,1 % mit 127,0.",
}
ASSUMPTIONS_MARKDOWN = """- **Eintreffen vor der Abfahrt, keine Zeitachse:** alle Aufträge treffen ein, bevor ein Fahrzeug abfährt; es gibt weder Fenster noch Fristen. Deshalb ist die **Antwortzeit** des Sammelfensters (der Kunde erfährt erst am Fensterende, ob und wo sein Auftrag im Plan steht) hier nicht bepreist, und der Endplan von Neu-Split und Sammelfenster ist derselbe. Die Zeit gehört zu Stück 14.
- **Keine Flottengrenze:** die Zahl der Routen ist frei. Der Neu-Split erhöht sie; seine kürzere Strecke geht mit mehr Routen einher (gemessen ist nur das gemeinsame Auftreten). Eine Vorrechnung mit knapper Flotte (höchstens die Mindestroutenzahl, Auslastung 98 %, 25 und 50 Kunden) zeigte keinen Unterschied in den Annahmen zugunsten einer Politik; sie ist nicht Teil der Demo.
- **Eine einfache Lokalsuche:** erste Verbesserung mit 2-opt, Verschieben und Tauschen (acht nächste Nachbarn je Kunde); kein 2-opt-Stern, kein CROSS, keine Strafen. Wie sich der Gewinn je Änderung mit reicheren Nachbarschaften ändert, ist nicht gemessen.
- **Eigene Instanzen und eine Eintreffensreihenfolge:** Uchoa-artige Karten (zufällig oder in Gruppen, Depot in der Mitte oder in der Ecke), höchstens 100 Kunden, Kapazität über die Auslastung (90 %), drei Zielrouten. Je Instanz eine Zufallsreihenfolge (feste Instanzen), bei den frischen drei; bei 100 Kunden nur 8 Instanzen.
- **Planänderung:** gezählt werden die schon geplanten Stopps, deren Vorgänger sich ändert; der neue Kunde und seine Rolle als Vorgänger zählen nicht. Andere Maße (Fahrer, Kunden, Routenzuordnung) können anders ausfallen; die Zahl der Routen mit geänderter Stoppmenge steht ergänzend in den Bändern.
- **Referenz und Lücke:** die Lücke misst gegen die Referenz (bis 12 Kunden das Optimum, darüber PyVRP mit 5 Sekunden, bei den frischen Instanzen der kleinere Wert von zwei Seeds); sie ist keine Untergrenze. Der Offline-Plan (alle Kunden von Anfang an bekannt) ist das beste von 9 λ mit Rundreise.
- **Keine Zeiten:** die Bänder enthalten keine Rechenzeiten, kein Test misst eine.
"""
