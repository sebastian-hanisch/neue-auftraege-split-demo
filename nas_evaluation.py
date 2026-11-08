"""Formate, Live-Läufe, Bänder und Verdikte. Verdikte sind reine Funktionen (Art, Text): die App ruft st.<Art>(Text), die Tests prüfen jede Zahl im Text."""

import json
import statistics as st
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import nas_algorithm as A
import nas_constants as C
import nas_ls as L
import nas_stream as T
from nas_scenario import Instance, make_instance


@dataclass(frozen=True)
class Settings:
    n: int = C.DEFAULT_N
    family: int = C.DEFAULT_FAMILY
    depot: int = C.DEFAULT_DEPOT
    routes: int = C.DEFAULT_ROUTES
    fill: int = C.DEFAULT_FILL
    seed: int = C.DEFAULT_SEED
    known: int = C.DEFAULT_KNOWN
    policy: int = C.DEFAULT_POLICY
    window: int = C.DEFAULT_WINDOW


# ----------------------------------------------------------------------------------------------------------------------------------- Formate

def de(x: float, digits: int = 2) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def pct(x: float, digits: int = 1) -> str:
    return f"{de(x, digits)} %"


def signed_pct(x: float, digits: int = 1) -> str:
    """Mit Vorzeichen (echtes Minus); -0,0 wird zu 0,0."""
    text = de(abs(x), digits)
    if float(text.replace(",", ".")) == 0.0:
        return f"{text} %"
    return f"{'+' if x > 0 else '−'}{text} %"


def routes_word(k: int) -> str:
    return f"{k} Route" if k == 1 else f"{k} Routen"


def instances_word(k: int) -> str:
    return f"{k} Instanz" if k == 1 else f"{k} Instanzen"


def changes_word(k: int) -> str:
    return f"{k} Änderung" if k == 1 else f"{k} Änderungen"


def gap_percent(cost: float, reference: float) -> float:
    if reference <= 0 or abs(cost - reference) <= C.TOL:
        return 0.0
    return 100.0 * (cost - reference) / reference


def routes_text(routes) -> str:
    return " ‖ ".join("(" + " ".join(str(c) for c in r) + ")" for r in routes)


def policy_name(key: str) -> str:
    return C.POLICIES[key][0] if key in C.POLICIES else C.LIVE_NAMES[key]


# ----------------------------------------------------------------------------------------------------------------------------------- Live

def hand_instance() -> Instance:
    return Instance(C.HAND_XY, C.HAND_DEMAND, C.HAND_CAPACITY)


def build_instance(s: Settings) -> Instance:
    if s.family == C.HAND_FAMILY:
        return hand_instance()
    return make_instance(s.n, s.family, s.depot, s.routes, s.seed, s.fill)


@dataclass(frozen=True, eq=False)
class Live:
    settings: Settings
    inst: Instance
    order: tuple
    n0: int
    streams: dict            # Schlüssel in C.LIVE_POLICIES -> Stream
    offline: float           # Länge des Offline-Plans (alle Kunden bekannt, bestes von 9 λ + Rundreise)
    reference: float
    reference_label: str

    def gap(self, key: str) -> float:
        return gap_percent(self.streams[key].cost, self.reference)


def live_run(s: Settings) -> Live:
    """Ein Tag auf der Instanz der Seitenleiste (höchstens LIVE_N_MAX Kunden): alle Politiken auf derselben Eintreffensreihenfolge (Seed = Instanzseed)."""
    inst = build_instance(s)
    if inst.n > C.LIVE_N_MAX:
        raise ValueError(f"live nur bis {C.LIVE_N_MAX} Kunden")
    P = L.Prob(inst)
    order = T.arrival_order(inst.n, s.seed)
    n0 = T.known_count(inst.n, s.known)
    streams = {k: T.run_stream(inst, P, order, n0, *(("SPLITK", s.window) if k == "SPLITK" else (k, 1))) for k in C.LIVE_POLICIES}
    offline = L.plan_len(P, T.subset_plan(inst, list(range(1, inst.n + 1))))
    if inst.n <= C.EXACT_MAX:
        ref, label = A.exact_cvrp(inst).cost, "exaktes Optimum"
    else:
        ref, label = min([offline] + [x.cost for x in streams.values()]), "beste Lösung dieser Seite (keine Untergrenze)"
    return Live(s, inst, tuple(order), n0, streams, offline, ref, label)


@dataclass(frozen=True, eq=False)
class OneArrival:
    t: int
    customer: int
    old: tuple               # Plan vor dem Eintreffen (der des Neu-Split-Laufs)
    einf: tuple              # Einfügen in die Routen
    split: tuple             # Einfügen in die Riesentour + Neu-Split
    position: int            # Stelle in der Riesentour
    einf_changes: int
    split_changes: int
    einf_cost: float
    split_cost: float
    old_cost: float


def one_arrival(live: Live, t: int) -> OneArrival:
    """Das t-te Eintreffen von Hand: derselbe alte Plan (der des Neu-Split-Laufs nach t − 1 Eintreffen), einmal in die Routen, einmal in die Riesentour eingefügt."""
    P = L.Prob(live.inst)
    sp = live.streams["SPLIT"]
    old = [list(r) for r in (sp.start_routes if t == 1 else sp.steps[t - 2].routes)]
    u = live.order[live.n0 + t - 1]
    einf = T.cheapest_insert(P, old, u)
    split, pos = T.giant_insert(P, old, u)
    return OneArrival(t, u, T._freeze(old), T._freeze(einf), T._freeze(split), pos, T.changes(old, einf, [u]), T.changes(old, split, [u]), L.plan_len(P, einf), L.plan_len(P, split), L.plan_len(P, old))


def changed_stops(old, new, exclude=()) -> list[int]:
    ex = set(exclude)
    po, pn = T.preds(old), T.preds(new)
    return sorted(c for c in po if c not in ex and c in pn and po[c] != pn[c] and pn[c] not in ex)


def window_row(live: Live, k: int) -> dict:
    """Sammelfenster der Breite k auf der Live-Instanz: Endlänge, Änderungen, mittlere Wartezeit bis zur Zusage (in Eintreffen)."""
    inst = live.inst
    P = L.Prob(inst)
    sp = T.run_stream(inst, P, live.order, live.n0, "SPLITK", k)
    na = sp.arrivals
    waits = []
    start = 0
    while start < na:
        size = min(k, na - start)
        waits += [size - 1 - j for j in range(size)]
        start += size
    return {"k": k, "cost": sp.cost, "changes": sp.total_changes, "wait": (st.mean(waits) if waits else 0.0), "routes": len(sp.routes), "stream": sp}


# ----------------------------------------------------------------------------------------------------------------------------------- Bänder

@lru_cache(maxsize=1)
def load_bands() -> dict:
    path = Path(__file__).with_name(C.BAND_FILE)
    if not path.exists():
        return {"meta": {}, "rows": []}
    return json.loads(path.read_text(encoding="utf-8"))


def band_rows(n: int, which: str = "fest", share: int = 50) -> list[dict]:
    return [r for r in load_bands()["rows"] if r["n"] == n and r["set"] == which and r["known"] == share]


def row_gap(row: dict, key: str) -> float:
    return gap_percent(row["res"][key]["cost"], row["ref"])


def band_stats(n: int, which: str = "fest", share: int = 50) -> dict:
    """Je Politik: Mittel und Median der Lücke zur Referenz, Mittel der Änderungen je Tag und je Eintreffen, Mittel der Routenzahl und der Routen mit geänderter Stoppmenge, Anteil am Gewinn der Neuplanung
    gegenüber dem Einfügen; dazu der Offline-Plan."""
    rows = band_rows(n, which, share)
    if not rows:
        return {}
    out = {"count": len(rows), "arrivals": st.mean(r["arrivals"] for r in rows), "policies": {}}
    for k in C.POLICY_KEYS:
        gaps = [row_gap(r, k) for r in rows]
        ch = [r["res"][k]["changes"] for r in rows]
        out["policies"][k] = {"mean": st.mean(gaps), "median": st.median(gaps), "changes": st.mean(ch), "per_arrival": st.mean(ch) / out["arrivals"] if out["arrivals"] else 0.0,
                              "routes": st.mean(r["res"][k]["routes"] for r in rows), "route_changes": st.mean(r["res"][k]["route_changes"] for r in rows)}
    out["offline"] = st.mean(gap_percent(r["offline"], r["ref"]) for r in rows)
    base, top = out["policies"]["EINF"]["mean"], out["policies"]["NEU"]["mean"]
    for k in C.POLICY_KEYS:
        out["policies"][k]["share"] = 100.0 * (base - out["policies"][k]["mean"]) / (base - top) if abs(base - top) > 1e-9 else None
        out["policies"][k]["gain_per_change"] = (base - out["policies"][k]["mean"]) / out["policies"][k]["changes"] if out["policies"][k]["changes"] > 0 else None
    return out


def band_paired(n: int, a: str, b: str, which: str = "fest", share: int = 50) -> dict:
    """a gegen b auf denselben Instanzen: Kosten besser / gleich / schlechter, Änderungen weniger / gleich / mehr."""
    rows = band_rows(n, which, share)
    cost = [r["res"][a]["cost"] - r["res"][b]["cost"] for r in rows]
    ch = [r["res"][a]["changes"] - r["res"][b]["changes"] for r in rows]
    return {"cost": (sum(1 for x in cost if x < -C.TOL), sum(1 for x in cost if abs(x) <= C.TOL), sum(1 for x in cost if x > C.TOL)),
            "changes": (sum(1 for x in ch if x < 0), sum(1 for x in ch if x == 0), sum(1 for x in ch if x > 0))}


# ----------------------------------------------------------------------------------------------------------------------------------- Verdikte

NO_TIME = "Eintreffen vor der Abfahrt, ohne Zeitachse: die Antwortzeit des Sammelfensters ist hier nicht bepreist (Stück 14)."


def verdict_one(a: OneArrival) -> tuple[str, str]:
    base = f"Kunde {a.customer} trifft ein (Eintreffen {a.t})."
    if a.split_cost < a.einf_cost - C.TOL:
        head = f"{base} Das Einfügen in die Riesentour mit Neu-Split ist {de(a.einf_cost - a.split_cost)} kürzer als das Einfügen in die Routen ({de(a.split_cost)} gegen {de(a.einf_cost)})"
        kind = "success"
    elif a.split_cost > a.einf_cost + C.TOL:
        head = f"{base} Das Einfügen in die Riesentour mit Neu-Split ist {de(a.split_cost - a.einf_cost)} länger als das Einfügen in die Routen ({de(a.split_cost)} gegen {de(a.einf_cost)})"
        kind = "warning"
    else:
        head = f"{base} Beide Wege liefern dieselbe Länge ({de(a.split_cost)})"
        kind = "info"
    return kind, (f"{head}; geänderte Stopps (Vorgänger): Einfügen {a.einf_changes}, Neu-Split {a.split_changes}. Die Stelle in der Riesentour ist Platz {a.position + 1}.")


def verdict_live(live: Live) -> tuple[str, str]:
    s = live.streams
    n_arr = s["EINF"].arrivals
    if n_arr == 0:
        return "info", "Alle Kunden sind von Anfang an bekannt; es treffen keine Aufträge ein."
    neu, einf, split = s["NEU"], s["EINF"], s["SPLIT"]
    gain_neu = einf.cost - neu.cost
    text = (f"Von {live.inst.n} Kunden sind {live.n0} bekannt, {n_arr} treffen ein. Das Einfügen in die Routen endet {pct(live.gap('EINF'))} über der Referenz, der Neu-Split {pct(live.gap('SPLIT'))} mit "
            f"{changes_word(split.total_changes)}, die Neuplanung von Grund auf {pct(live.gap('NEU'))} mit {changes_word(neu.total_changes)}; Einfügen + Lokalsuche {pct(live.gap('EINF+LS'))} mit {changes_word(s['EINF+LS'].total_changes)}. ")
    if gain_neu > C.TOL:
        text += f"Der Neu-Split fängt {de(100 * (einf.cost - split.cost) / gain_neu, 0)} % des Gewinns der Neuplanung ein. "
    else:
        text += "Die Neuplanung gewinnt hier nichts gegen das Einfügen. "
    text += f"Referenz: {live.reference_label}. {NO_TIME}"
    return "info", text


def verdict_window(rows: list[dict]) -> tuple[str, str]:
    base = rows[0]
    same = all(abs(r["cost"] - base["cost"]) <= C.TOL for r in rows)
    parts = ", ".join(f"k = {r['k']}: {r['changes']} Änderungen, Wartezeit {de(r['wait'], 1)} Eintreffen" for r in rows)
    text = (f"{parts}. " + ("Die Endlänge ist für jede Fensterbreite dieselbe, weil dieselben Aufträge in derselben Folge eingefügt werden; das Fenster spart nur Zwischenänderungen (nach der Zählregel dieser Demo) und kostet Antwortzeit. " if same else
                           "Die Endlängen unterscheiden sich hier. ") + NO_TIME)
    return "info", text


def verdict_bands(n: int, which: str = "fest", share: int = 50) -> tuple[str, str]:
    stats = band_stats(n, which, share)
    if not stats:
        return "warning", "Für diese Auswahl liegen keine Bänder vor."
    p = stats["policies"]
    text = (f"{n} Kunden, {instances_word(stats['count'])} ({'frisch' if which == 'frisch' else 'fest'}), {share} % von Anfang an bekannt, im Mittel {de(stats['arrivals'], 0)} Eintreffen. Endlücke zur Referenz: Einfügen {pct(p['EINF']['mean'])}, "
            f"Neu-Split {pct(p['SPLIT']['mean'])} mit {de(p['SPLIT']['changes'], 1)} Änderungen je Tag, Einfügen + Lokalsuche {pct(p['EINF+LS']['mean'])} ({de(p['EINF+LS']['changes'], 1)}), "
            f"Neuplanung {pct(p['NEU']['mean'])} ({de(p['NEU']['changes'], 1)}); Offline-Plan {pct(stats['offline'])}. ")
    if p["SPLIT"]["share"] is not None:
        text += f"Neu-Split fängt {de(p['SPLIT']['share'], 0)} % des Gewinns der Neuplanung ein. "
    text += "Die Referenz ist " + ("das Optimum. " if n <= C.EXACT_MAX else "PyVRP (5 Sekunden), keine Untergrenze. ")
    text += "Ein Lauf je Instanz und Eintreffensreihenfolge. " + NO_TIME
    return "info", text
