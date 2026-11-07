"""Handwerte (DEMO-PLAYBOOK §1b), Orakel und Eigenschaften der Fortschreibung: Einfügen, Einfügen in die Riesentour, Neu-Split, Sammelfenster, Änderungszähler."""

import itertools
import math
import random

import pytest

import nas_constants as C
import nas_ls as L
import nas_stream as T
from nas_scenario import Instance, make_instance

S2, S18, S20, S29, S32, S37, S53, S72, S85 = (math.sqrt(v) for v in (2, 18, 20, 29, 32, 37, 53, 72, 85))
OPT = (S72 + S37 + 7) + (S29 + S20 + S53 + S18 + S2)
START_HAND = (S72 + S37 + 7) + (S32 + S85 + S29)        # Kunden 1 bis 4: (4 1) und (3 2), von Hand aus Wurzeln (41,8296)

LINE = Instance(((0.0, 0.0), (-1.0, 0.0), (-3.0, 0.0), (4.0, 0.0), (-4.0, 0.0), (1.0, 0.0)), (1, 1, 1, 1, 1), 4)      # das Linienbeispiel: Kunden 1 bis 4 bekannt, Kunde 5 trifft ein


def prob(inst):
    return L.Prob(inst)


# --- Handwerte ---------------------------------------------------------------------------------------------------------------------------

def test_hand_instance_start_plan_and_both_arrivals(hand):
    P = prob(hand)
    start = T.subset_plan(hand, [1, 2, 3, 4])
    assert sorted(map(sorted, start)) == [[1, 4], [2, 3]] and L.plan_len(P, start) == pytest.approx(START_HAND, abs=1e-9)
    assert START_HAND == pytest.approx(41.8296, abs=5e-5) and OPT == pytest.approx(44.3623, abs=5e-5)
    for policy in ("EINF", "SPLIT"):
        s = T.run_stream(hand, P, [1, 2, 3, 4, 5, 6], 4, policy)
        assert s.arrivals == 2 and s.steps[0].cost == pytest.approx(START_HAND, abs=1e-9) and s.cost == pytest.approx(OPT, abs=1e-9) and s.total_changes == 0, policy
        assert sorted(map(sorted, s.routes)) == [[1, 4], [2, 3, 5, 6]]


def test_line_example_by_hand():
    """Depot 0; Kunden auf einer Geraden: 1 bei -1, 2 bei -3, 3 bei +4, 4 bei -4, Kapazität 4, alle Nachfragen 1; Plan (3 4 2 1): 4 + 8 + 1 + 2 + 1 = 16. Kunde 5 bei +1 trifft ein.
    Einfügen: die Route ist voll, neue Route (5): 16 + 2 = 18, keine Änderung. Riesentour (3 4 2 1): Platz 0: (5 3 4 2 1), Zerlegung (5 3) = 1 + 3 + 4 = 8 und (4 2 1) = 4 + 1 + 2 + 1 = 8: 16;
    Platz 1: (3 5 4 2 1), (3 5) = 4 + 3 + 1 = 8 und (4 2 1) = 8: ebenfalls 16 (Gleichstand: der kleinste Platz 0 gewinnt). Geändert wird genau ein Stopp: 4 hat Vorgänger 3 und danach das Depot."""
    P = prob(LINE)
    old = [[3, 4, 2, 1]]
    assert L.plan_len(P, old) == pytest.approx(16.0)
    einf = T.cheapest_insert(P, old, 5)
    assert einf == [[3, 4, 2, 1], [5]] and L.plan_len(P, einf) == pytest.approx(18.0) and T.changes(old, einf, [5]) == 0
    split, pos = T.giant_insert(P, old, 5)
    assert pos == 0 and split == [[5, 3], [4, 2, 1]] and L.plan_len(P, split) == pytest.approx(16.0)
    assert T.changes(old, split, [5]) == 1 and T.route_changes(old, split, [5]) == 1
    assert T.split_sub(P, [3, 5, 4, 2, 1])[0] == pytest.approx(16.0) and T.split_sub(P, [5, 3, 4, 2, 1])[0] == pytest.approx(16.0)


def test_change_counter_by_hand():
    old, new = [[1, 2, 3], [4, 5]], [[1, 3], [2, 4, 5]]
    # Vorgänger alt: 1:0, 2:1, 3:2, 4:0, 5:4; neu: 1:0, 3:1, 2:0, 4:2, 5:4 -> geändert 3 (2 -> 1), 2 (1 -> 0), 4 (0 -> 2)
    assert T.preds(old) == {1: 0, 2: 1, 3: 2, 4: 0, 5: 4} and T.preds(new) == {1: 0, 3: 1, 2: 0, 4: 2, 5: 4}
    assert T.changes(old, new) == 3 and T.route_changes(old, new) == 2          # beide alten Routen kommen nicht unverändert wieder
    assert T.changes(old, old) == 0 and T.route_changes(old, old) == 0
    # der neue Kunde 9 und seine Rolle als Vorgänger zählen nicht
    assert T.changes([[1, 2]], [[1, 9, 2]], [9]) == 0 and T.changes([[1, 2]], [[2, 1, 9]], [9]) == 2
    assert T.changes([[1, 2], [3]], [[1, 2, 3]], []) == 1


def test_split_of_a_sequence_matches_all_cut_sets_by_enumeration():
    rnd = random.Random(3)
    for _ in range(40):
        n = rnd.randint(2, 8)
        inst = make_instance(max(n, 6), 1, 0, 2, rnd.randint(0, 99999), 90)
        P = prob(inst)
        seq = rnd.sample(range(1, inst.n + 1), n)
        best = math.inf
        for cuts in itertools.product((0, 1), repeat=n - 1):
            blocks, cur = [], [seq[0]]
            for c, cut in zip(seq[1:], cuts):
                if cut:
                    blocks.append(cur)
                    cur = [c]
                else:
                    cur.append(c)
            blocks.append(cur)
            if all(sum(P.dem[c] for c in b) <= P.Q for b in blocks):
                best = min(best, L.plan_len(P, blocks))
        assert T.split_sub(P, seq)[0] == pytest.approx(best, abs=1e-9)


# --- Orakel ------------------------------------------------------------------------------------------------------------------------------

def _partitions(items):
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for part in _partitions(rest):
        yield [[first]] + part
        for i in range(len(part)):
            yield part[:i] + [[first] + part[i]] + part[i + 1:]


def _tour(P, group):
    return min(L.route_len(P, list(p)) for p in itertools.permutations(group))


def brute_optimum(P, customers):
    best = math.inf
    for part in _partitions(list(customers)):
        if all(sum(P.dem[c] for c in g) <= P.Q for g in part):
            best = min(best, sum(_tour(P, g) for g in part))
    return best


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("policy,k", [("EINF", 1), ("EINF+LS", 1), ("SPLIT", 1), ("SPLIT+LS", 1), ("SPLITK", 3), ("NEU", 1)])
def test_every_policy_gives_valid_plans_never_below_the_optimum(policy, k, seed):
    inst = make_instance(7, 1 + seed % 2, seed % 2, 2, seed, 90)
    P = prob(inst)
    order = T.arrival_order(7, seed)
    s = T.run_stream(inst, P, order, 3, policy, k)
    known = set(order[:3])
    for step in s.steps:
        known_now = known | set(order[3:3 + step.t]) - set(step.pending)
        assert L.is_valid_plan(P, [list(r) for r in step.routes], known_now), (policy, step.t)
        assert step.cost == pytest.approx(L.plan_len(P, [list(r) for r in step.routes]), abs=1e-9)
        assert step.cost >= brute_optimum(P, known_now) - 1e-9, (policy, step.t)
    assert L.is_valid_plan(P, [list(r) for r in s.routes], range(1, 8))


# --- Eigenschaften -----------------------------------------------------------------------------------------------------------------------

INSTANCES = [make_instance(n, 1 + s % 2, s % 2, 3, 300000 + s, 90) for n, s in ((12, 0), (14, 1), (16, 2), (18, 3), (20, 4))]


def test_plain_insertion_never_changes_the_plan():
    for inst in INSTANCES:
        P = prob(inst)
        for seed in range(3):
            s = T.run_stream(inst, P, T.arrival_order(inst.n, seed), inst.n // 2, "EINF")
            assert s.total_changes == 0 and s.total_route_changes == 0


def test_neu_split_never_changes_the_order_of_the_giant_tour():
    for inst in INSTANCES:
        P = prob(inst)
        s = T.run_stream(inst, P, T.arrival_order(inst.n, 5), inst.n // 2, "SPLIT")
        prev = list(T.giant_tour(s.start_routes))
        for step in s.steps:
            now = T.giant_tour(step.routes)
            assert [c for c in now if c != step.customer] == prev
            prev = now


def test_every_changed_stop_of_a_neu_split_starts_a_route_in_the_old_or_the_new_plan():
    for inst in INSTANCES:
        P = prob(inst)
        s = T.run_stream(inst, P, T.arrival_order(inst.n, 7), inst.n // 2, "SPLIT")
        old = [list(r) for r in s.start_routes]
        for step in s.steps:
            new = [list(r) for r in step.routes]
            starts = {r[0] for r in old} | {r[0] for r in new}
            po, pn = T.preds(old), T.preds(new)
            for x in po:
                if x != step.customer and pn[x] != step.customer and po[x] != pn[x]:
                    assert x in starts
            old = new


def test_the_collection_window_ends_in_the_same_plan_as_neu_split_after_every_order():
    for inst in INSTANCES:
        P = prob(inst)
        order = T.arrival_order(inst.n, 9)
        base = T.run_stream(inst, P, order, inst.n // 2, "SPLIT")
        for k in (2, 3, 5, 10):
            w = T.run_stream(inst, P, order, inst.n // 2, "SPLITK", k)
            assert w.routes == base.routes and w.cost == pytest.approx(base.cost, abs=1e-12)
            assert w.total_changes <= base.total_changes
        assert T.run_stream(inst, P, order, inst.n // 2, "SPLITK", 1).routes == base.routes
        w5 = T.run_stream(inst, P, order, inst.n // 2, "SPLITK", 5)
        assert all(step.pending == () or step.changes == 0 for step in w5.steps)                      # zwischen den Fensterenden ändert sich nichts


def test_neu_ends_in_savings_with_rundreise_over_all_customers():
    for inst in INSTANCES[:3]:
        P = prob(inst)
        s = T.run_stream(inst, P, T.arrival_order(inst.n, 2), inst.n // 2, "NEU")
        assert [list(r) for r in s.routes] == T.subset_savings(inst, T.arrival_order(inst.n, 2))


def test_same_seed_same_run_and_policy_spec():
    inst = INSTANCES[1]
    P = prob(inst)
    a = T.run_stream(inst, P, T.arrival_order(inst.n, 4), 7, "SPLIT+LS")
    b = T.run_stream(inst, P, T.arrival_order(inst.n, 4), 7, "SPLIT+LS")
    assert a == b
    assert T.policy_spec("SPLIT_5") == ("SPLITK", 5) and T.policy_spec("SPLIT_10") == ("SPLITK", 10) and T.policy_spec("NEU") == ("NEU", 1)
    assert all(T.policy_spec(k)[0] in ("EINF", "EINF+LS", "SPLIT", "SPLIT+LS", "SPLITK", "NEU") for k in C.POLICY_KEYS)


def test_arrival_order_is_a_permutation_and_known_count_rounds_down():
    for n in (1, 2, 5, 25):
        o = T.arrival_order(n, 3)
        assert sorted(o) == list(range(1, n + 1)) and o == T.arrival_order(n, 3)
    assert [T.known_count(n, 50) for n in (0, 1, 2, 5, 12, 25, 50, 100)] == [0, 1, 1, 2, 6, 12, 25, 50]
    assert [T.known_count(25, s) for s in (25, 50, 75)] == [6, 12, 18]


def test_giant_insert_is_at_least_as_good_as_every_single_position():
    for inst in INSTANCES[:3]:
        P = prob(inst)
        order = T.arrival_order(inst.n, 1)
        routes = [list(r) for r in T.subset_plan(inst, order[:inst.n - 1])]
        u = order[-1]
        new, pos = T.giant_insert(P, routes, u)
        seq = T.giant_tour(routes)
        costs = [T.split_sub(P, seq[:p] + [u] + seq[p:])[0] for p in range(len(seq) + 1)]
        assert L.plan_len(P, new) == pytest.approx(min(costs), abs=1e-9) and costs[pos] == pytest.approx(min(costs), abs=1e-9) and pos == costs.index(min(costs))
