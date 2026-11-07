"""Lokalsuche und Hilfen auf Listen (Stück 13 der Linie Tourenbildung, aus Stück 7 übernommen).

Züge: 2-opt (ein Stück einer Route umkehren), Verschieben (ein Kunde an eine bessere Stelle, auch in eine andere Route; Ziele: die acht nächsten Kunden), Tauschen (zwei Kunden aus verschiedenen Routen).
Erste Verbesserung, bis ein Durchgang nichts findet (höchstens 100 Durchgänge); ein Zug zählt nur bei einem Gewinn von mehr als 1e-10. Die Suche arbeitet auf den Kunden, die in den Routen stehen: für die
Fortschreibung mit noch nicht eingetroffenen Kunden (Nachbarn, die nicht im Plan stehen, werden übersprungen). Die Instanz liegt als Listen vor (schneller als numpy im inneren Schleifenwerk)."""

import math

import nas_constants as C
from nas_scenario import Instance, distance_matrix

INF = math.inf
ALL_MOVES = frozenset({"2opt", "move", "swap"})


class Prob:
    def __init__(self, inst: Instance):
        self.inst = inst
        self.n = inst.n
        self.D = [list(map(float, row)) for row in distance_matrix(inst)]
        self.dem = [0] + list(inst.demand)
        self.Q = inst.capacity
        self.near = [[]] + [sorted((c for c in range(1, self.n + 1) if c != u), key=lambda c: (self.D[u][c], c))[:C.NEIGHBORS] for u in range(1, self.n + 1)]


def route_len(P: Prob, r) -> float:
    if not r:
        return 0.0
    D = P.D
    return D[0][r[0]] + sum(D[a][b] for a, b in zip(r, r[1:])) + D[r[-1]][0]


def plan_len(P: Prob, routes) -> float:
    return sum(route_len(P, r) for r in routes)


def is_valid_plan(P: Prob, routes, customers=None) -> bool:
    """Unabhängiger Prüfer: jeder Kunde aus `customers` (Voreinstellung: alle) genau einmal, keine Route über der Kapazität."""
    want = sorted(customers if customers is not None else range(1, P.n + 1))
    seen = sorted(c for r in routes for c in r)
    return seen == want and all(sum(P.dem[c] for c in r) <= P.Q for r in routes)


def local_search(P, routes, moves=ALL_MOVES, max_rounds=100):
    """Erste Verbesserung mit den gewählten Zügen (Teilmenge von {'2opt', 'move', 'swap'}); arbeitet auf den Kunden, die in `routes` stehen (auch eine Teilmenge aller Kunden der Instanz); gibt (Kosten, Routen, Zahl der Züge) zurück."""
    D, dem, Q = P.D, P.dem, P.Q
    routes = [list(r) for r in routes if r]
    load = [sum(dem[c] for c in r) for r in routes]
    where = {}

    def reindex(ri):
        for pi, c in enumerate(routes[ri]):
            where[c] = (ri, pi)

    for ri in range(len(routes)):
        reindex(ri)
    nmoves = 0
    for _ in range(max_rounds):
        improved = False
        if "2opt" in moves:
            for ri, r in enumerate(routes):
                m = len(r)
                if m < 2:
                    continue
                path = [0] + r + [0]
                done = False
                while not done:
                    done = True
                    for i in range(1, m):
                        for j in range(i + 1, m + 1):
                            a, b, c, d = path[i - 1], path[i], path[j], path[j + 1]
                            if D[a][c] + D[b][d] - D[a][b] - D[c][d] < -1e-10:
                                path[i:j + 1] = path[i:j + 1][::-1]
                                done = False
                                improved = True
                                nmoves += 1
                routes[ri] = path[1:-1]
                reindex(ri)
        if "move" in moves:
            for u in sorted(where):
                ru, pu = where[u]
                r = routes[ru]
                pa = r[pu - 1] if pu > 0 else 0
                nb = r[pu + 1] if pu + 1 < len(r) else 0
                gain = D[pa][u] + D[u][nb] - D[pa][nb]
                done = False
                for v in P.near[u]:
                    if v not in where:
                        continue
                    rv, pv = where[v]
                    if rv != ru and load[rv] + dem[u] > Q:
                        continue
                    for after in (True, False):
                        if rv == ru:
                            rest = r[:pu] + r[pu + 1:]
                            pos = rest.index(v) + (1 if after else 0)
                            a = rest[pos - 1] if pos > 0 else 0
                            b = rest[pos] if pos < len(rest) else 0
                            if D[a][u] + D[u][b] - D[a][b] - gain < -1e-10:
                                rest.insert(pos, u)
                                routes[ru] = rest
                                reindex(ru)
                                done = True
                        else:
                            t = routes[rv]
                            pos = pv + (1 if after else 0)
                            a = t[pos - 1] if pos > 0 else 0
                            b = t[pos] if pos < len(t) else 0
                            if D[a][u] + D[u][b] - D[a][b] - gain < -1e-10:
                                r.pop(pu)
                                t.insert(pos, u)
                                load[ru] -= dem[u]
                                load[rv] += dem[u]
                                reindex(ru)
                                reindex(rv)
                                done = True
                        if done:
                            break
                    if done:
                        break
                if done:
                    improved = True
                    nmoves += 1
        if "swap" in moves:
            for u in sorted(where):
                ru, pu = where[u]
                for v in P.near[u]:
                    if v not in where:
                        continue
                    rv, pv = where[v]
                    if rv == ru or load[ru] - dem[u] + dem[v] > Q or load[rv] - dem[v] + dem[u] > Q:
                        continue
                    r, t = routes[ru], routes[rv]
                    a1, b1 = (r[pu - 1] if pu > 0 else 0), (r[pu + 1] if pu + 1 < len(r) else 0)
                    a2, b2 = (t[pv - 1] if pv > 0 else 0), (t[pv + 1] if pv + 1 < len(t) else 0)
                    delta = D[a1][v] + D[v][b1] - D[a1][u] - D[u][b1] + D[a2][u] + D[u][b2] - D[a2][v] - D[v][b2]
                    if delta < -1e-10:
                        r[pu], t[pv] = v, u
                        load[ru] += dem[v] - dem[u]
                        load[rv] += dem[u] - dem[v]
                        reindex(ru)
                        reindex(rv)
                        improved = True
                        nmoves += 1
                        break
        if not improved:
            break
    return plan_len(P, routes), [r for r in routes if r], nmoves
