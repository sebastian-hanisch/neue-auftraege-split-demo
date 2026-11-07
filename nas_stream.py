"""Fortschreibung eines Plans, wenn Aufträge nacheinander eintreffen (Stück 13 der Linie Tourenbildung).

Modell: Von den n Kunden sind die ersten n0 einer Eintreffensreihenfolge bekannt und mit Savings (das Beste von 9 λ, Rundreise je Route) geplant; die übrigen treffen nacheinander ein, **vor der Abfahrt**:
es gibt keine Zeitachse, keine Fenster und keine Flottengrenze, nur die Kapazität. Bei jedem Eintreffen wird der Plan nach einer Politik fortgeschrieben:

  EINF      billigste zulässige Einfügung in die Routen (sonst neue Route), keine Neuplanung
  EINF+LS   EINF, danach Lokalsuche (2-opt, Verschieben, Tauschen)
  SPLIT     Einfügen in die **Riesentour** (die aneinandergehängten Routen) an der Stelle mit dem kleinsten Split, dann Neu-Split
  SPLIT+LS  SPLIT, danach Lokalsuche
  SPLITK    Sammelfenster: Aufträge werden gesammelt, alle k (und am Ende) einzeln wie SPLIT eingefügt; bis dahin gilt der alte Plan
  NEU       Neuplanung von Grund auf: Savings (λ = 1) mit Rundreise je Route über alle bekannten Aufträge

Planänderung: Zahl der schon geplanten Stopps, deren **Vorgänger** sich ändert (der Depotknoten zählt als Vorgänger 0); die neuen Aufträge selbst und ihre Rolle als Vorgänger zählen nicht (wie im Stabilitätsmaß
der Messreihe Planstabilität im Nahverkehr). Ergänzend: Zahl der Routen, deren Stoppmenge sich ändert."""

from dataclasses import dataclass

import nas_constants as C
import nas_ls as L
import nas_routing as W
import nas_savings as S
from nas_scenario import Instance

INF = float("inf")


# ----------------------------------------------------------------------------------------------------------------------------------------- Zähler

def preds(routes) -> dict:
    """Vorgänger jedes Stopps (0 = Depot)."""
    out = {}
    for r in routes:
        prev = 0
        for c in r:
            out[c] = prev
            prev = c
    return out


def changes(old, new, exclude=()) -> int:
    """Zahl der schon geplanten Stopps, deren Vorgänger sich ändert; Stopps aus `exclude` und ihre Rolle als Vorgänger zählen nicht."""
    ex = set(exclude)
    po, pn = preds(old), preds(new)
    return sum(1 for c in po if c not in ex and c in pn and po[c] != pn[c] and pn[c] not in ex)


def route_changes(old, new, exclude=()) -> int:
    """Zahl der alten Routen (ohne die Stopps aus `exclude`), deren Stoppmenge in keiner neuen Route (ohne `exclude`) wiederkommt."""
    ex = set(exclude)
    fresh = [frozenset(c for c in r if c not in ex) for r in new]
    fresh = [s for s in fresh if s]
    out = 0
    for r in old:
        s = frozenset(c for c in r if c not in ex)
        if not s:
            continue
        if s in fresh:
            fresh.remove(s)
        else:
            out += 1
    return out


def giant_tour(routes) -> list[int]:
    """Die Riesentour: die Routen aneinandergehängt."""
    return [c for r in routes for c in r]


# ----------------------------------------------------------------------------------------------------------------------------------------- Bausteine

def cheapest_insert(P: L.Prob, routes, u: int) -> list[list[int]]:
    """Kunde u an der billigsten zulässigen Stelle einer Route; passt er nirgends, eine neue Route (Gleichstand: die erste Stelle)."""
    best = None
    for ri, r in enumerate(routes):
        if sum(P.dem[c] for c in r) + P.dem[u] > P.Q:
            continue
        for pos in range(len(r) + 1):
            a = r[pos - 1] if pos > 0 else 0
            b = r[pos] if pos < len(r) else 0
            d = P.D[a][u] + P.D[u][b] - P.D[a][b]
            if best is None or d < best[0] - C.TIE:
                best = (d, ri, pos)
    out = [list(r) for r in routes]
    if best is None:
        out.append([u])
    else:
        out[best[1]].insert(best[2], u)
    return out


def split_sub(P: L.Prob, order):
    """Optimaler Split einer Folge beliebiger Kunden (nicht nur 1 bis n): kürzester Weg im Hilfsgraphen; Rückgabe (Kosten, Routen). Gleichstand: der kleinste Startknoten des letzten Bogens gewinnt."""
    n, D, dem, Q = len(order), P.D, P.dem, P.Q
    best, pred = [INF] * (n + 1), [0] * (n + 1)
    best[0] = 0.0
    for i in range(n):
        load, inner = 0, 0.0
        for j in range(i, n):
            c = order[j]
            load += dem[c]
            if load > Q:
                break
            inner = D[0][c] if j == i else inner + D[order[j - 1]][c]
            v = best[i] + inner + D[c][0]
            if v < best[j + 1] - C.TIE:
                best[j + 1], pred[j + 1] = v, i
    routes, node = [], n
    while node > 0:
        routes.append(list(order[pred[node]:node]))
        node = pred[node]
    routes.reverse()
    return best[n], routes


def giant_insert(P: L.Prob, routes, new: int):
    """Neuen Kunden in die Riesentour an die Stelle mit dem kleinsten Split einfügen und neu zerlegen; Rückgabe (Routen, Position in der Folge)."""
    seq = giant_tour(routes)
    best = None
    for pos in range(len(seq) + 1):
        cost, rr = split_sub(P, seq[:pos] + [new] + seq[pos:])
        if best is None or cost < best[0] - C.TIE:
            best = (cost, rr, pos)
    return best[1], best[2]


def sub_instance(inst: Instance, ids) -> Instance:
    return Instance((inst.xy[0],) + tuple(inst.xy[c] for c in ids), tuple(inst.demand[c - 1] for c in ids), inst.capacity)


def subset_plan(inst: Instance, ids) -> list[list[int]]:
    """Savings (das Beste von 9 λ) mit Rundreise je Route auf den Kunden `ids` (Originalnummern); Routen in Originalnummern."""
    if not ids:
        return []
    sub = sub_instance(inst, ids)
    best = min((W.reoptimize(sub, S.savings_routes(sub, S.Params(lam))) for lam in C.LAMS), key=lambda p: p.cost)
    return [[ids[c - 1] for c in r] for r in best.routes]


def subset_savings(inst: Instance, ids) -> list[list[int]]:
    """Savings (λ = 1) mit Rundreise je Route auf den Kunden `ids` (Neuplanung von Grund auf)."""
    sub = sub_instance(inst, ids)
    p = W.reoptimize(sub, S.savings_routes(sub))
    return [[ids[c - 1] for c in r] for r in p.routes]


# ----------------------------------------------------------------------------------------------------------------------------------------- Läufe

def policy_spec(key: str) -> tuple[str, int]:
    """Schlüssel der Bänder -> (Art, Fensterbreite): SPLIT_5 -> (SPLITK, 5)."""
    if key.startswith("SPLIT_"):
        return "SPLITK", int(key.split("_")[1])
    return key, 1


@dataclass(frozen=True)
class Step:
    t: int                                  # Nummer des Eintreffens (1-basiert)
    customer: int                           # der eingetroffene Kunde
    routes: tuple                           # Plan nach diesem Eintreffen (beim Sammelfenster bis zum Fensterende der alte)
    cost: float
    changes: int                            # Vorgänger-Änderungen bei diesem Schritt (beim Sammelfenster am Fensterende)
    route_changes: int
    pending: tuple                          # eingetroffen, noch nicht eingeplant


@dataclass(frozen=True)
class Stream:
    policy: str
    k: int
    order: tuple
    n_known: int
    start_routes: tuple
    start_cost: float
    steps: tuple

    @property
    def routes(self) -> tuple:
        return self.steps[-1].routes if self.steps else self.start_routes

    @property
    def cost(self) -> float:
        return self.steps[-1].cost if self.steps else self.start_cost

    @property
    def total_changes(self) -> int:
        return sum(s.changes for s in self.steps)

    @property
    def total_route_changes(self) -> int:
        return sum(s.route_changes for s in self.steps)

    @property
    def arrivals(self) -> int:
        return len(self.steps)


def _freeze(routes):
    return tuple(tuple(r) for r in routes)


def run_stream(inst: Instance, P: L.Prob, order, n0: int, policy: str, k: int = 1) -> Stream:
    """Ein Tag: die ersten n0 Kunden der Folge `order` sind bekannt, die übrigen treffen in der Reihenfolge ein. `policy` in EINF, EINF+LS, SPLIT, SPLIT+LS, SPLITK (mit `k`), NEU."""
    order = list(order)
    known = order[:n0]
    arrivals = order[n0:]
    start = subset_plan(inst, known)
    routes = [list(r) for r in start]
    known_now = list(known)
    pending: list[int] = []
    steps = []
    for t, u in enumerate(arrivals, start=1):
        old = [list(r) for r in routes]
        ch = rch = 0
        if policy in ("EINF", "EINF+LS"):
            routes = cheapest_insert(P, routes, u)
            if policy == "EINF+LS":
                routes = L.local_search(P, routes)[1]
            known_now.append(u)
            ch, rch = changes(old, routes, [u]), route_changes(old, routes, [u])
        elif policy in ("SPLIT", "SPLIT+LS"):
            routes = giant_insert(P, routes, u)[0]
            if policy == "SPLIT+LS":
                routes = L.local_search(P, routes)[1]
            known_now.append(u)
            ch, rch = changes(old, routes, [u]), route_changes(old, routes, [u])
        elif policy == "SPLITK":
            pending.append(u)
            if len(pending) == k or t == len(arrivals):
                for v in pending:
                    routes = giant_insert(P, routes, v)[0]
                ch, rch = changes(old, routes, pending), route_changes(old, routes, pending)
                known_now += pending
                pending = []
        elif policy == "NEU":
            known_now.append(u)
            routes = subset_savings(inst, known_now)
            ch, rch = changes(old, routes, [u]), route_changes(old, routes, [u])
        else:
            raise ValueError(f"unbekannte Politik {policy!r}")
        steps.append(Step(t, u, _freeze(routes), L.plan_len(P, routes), ch, rch, tuple(pending)))
    return Stream(policy, k, tuple(order), n0, _freeze(start), L.plan_len(P, start), tuple(steps))


def arrival_order(n: int, seed: int) -> list[int]:
    """Eintreffensreihenfolge: eine Zufallsmischung der Kunden 1 bis n (feste Eingabe, gleicher Seed, gleiche Folge)."""
    import random
    order = list(range(1, n + 1))
    random.Random(seed).shuffle(order)
    return order


def known_count(n: int, share: int) -> int:
    """Zahl der von Anfang an bekannten Kunden bei `share` Prozent (abgerundet, mindestens 1 bei n >= 1)."""
    return max(1, n * share // 100) if n else 0
