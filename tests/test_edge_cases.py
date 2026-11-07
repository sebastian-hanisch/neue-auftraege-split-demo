"""Randfälle: kein Eintreffen, ein Eintreffen, alle Eintreffende, leerer Anfangsplan, Kapazität gleich Nachfrage, Aufträge, die eine neue Route verlangen."""

import pytest

import nas_constants as C
import nas_evaluation as ev
import nas_ls as L
import nas_stream as T
from nas_scenario import Instance, make_instance

POLICIES = [("EINF", 1), ("EINF+LS", 1), ("SPLIT", 1), ("SPLIT+LS", 1), ("SPLITK", 3), ("NEU", 1)]


def test_no_arrival_leaves_the_start_plan():
    inst = make_instance(8, 1, 0, 2, 3, 90)
    P = L.Prob(inst)
    for policy, k in POLICIES:
        s = T.run_stream(inst, P, list(range(1, 9)), 8, policy, k)
        assert s.arrivals == 0 and s.routes == s.start_routes and s.cost == s.start_cost and s.total_changes == 0


def test_one_arrival_for_every_policy():
    inst = make_instance(8, 1, 0, 2, 3, 90)
    P = L.Prob(inst)
    for policy, k in POLICIES:
        s = T.run_stream(inst, P, list(range(1, 9)), 7, policy, k)
        assert s.arrivals == 1 and L.is_valid_plan(P, [list(r) for r in s.routes])


def test_all_customers_arrive_from_an_empty_plan():
    inst = make_instance(6, 1, 0, 2, 5, 90)
    P = L.Prob(inst)
    for policy, k in POLICIES:
        s = T.run_stream(inst, P, list(range(1, 7)), 0, policy, k)
        assert s.start_routes == () and s.arrivals == 6 and L.is_valid_plan(P, [list(r) for r in s.routes]), policy


def test_capacity_equal_to_the_demand_gives_one_route_per_customer():
    inst = Instance(((0.0, 0.0), (1.0, 0.0), (0.0, 2.0), (-3.0, 0.0), (0.0, -4.0)), (5, 5, 5, 5), 5)
    P = L.Prob(inst)
    for policy, k in POLICIES:
        s = T.run_stream(inst, P, [1, 2, 3, 4], 2, policy, k)
        assert len(s.routes) == 4 and all(len(r) == 1 for r in s.routes), policy


def test_an_order_that_fits_nowhere_opens_a_new_route():
    inst = Instance(((0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)), (4, 4, 4), 4)
    P = L.Prob(inst)
    assert T.cheapest_insert(P, [[1], [2]], 3) == [[1], [2], [3]]
    new, pos = T.giant_insert(P, [[1], [2]], 3)
    assert len(new) == 3 and sorted(c for r in new for c in r) == [1, 2, 3]


def test_unknown_policy_is_rejected():
    inst = make_instance(6, 1, 0, 2, 5, 90)
    with pytest.raises(ValueError):
        T.run_stream(inst, L.Prob(inst), list(range(1, 7)), 3, "FOO")


def test_live_only_for_small_instances_and_settings_default_to_the_hand_instance():
    with pytest.raises(ValueError):
        ev.live_run(ev.Settings(C.LIVE_N_MAX + 1, 1, 0, 3, 90, 1))
    live = ev.live_run(ev.Settings())
    assert live.inst.n == 6 and live.n0 == 3 and live.streams["SPLIT"].arrivals == 3
    assert live.reference == pytest.approx(44.3623, abs=5e-5) and all(x.cost >= live.reference - 1e-9 for x in live.streams.values()) and live.offline >= live.reference - 1e-9


def test_window_row_waits_and_final_plan():
    live = ev.live_run(ev.Settings(14, 1, 0, 3, 90, 4))
    rows = {k: ev.window_row(live, k) for k in (1, 2, 3, 5, 10)}
    assert rows[1]["wait"] == 0.0 and rows[2]["wait"] == pytest.approx(3 / 7)          # 7 Eintreffen, k = 2: Fenster (2, 2, 2, 1): Wartezeiten 1, 0, 1, 0, 1, 0, 0
    assert all(r["cost"] == pytest.approx(rows[1]["cost"], abs=1e-12) for r in rows.values())
    assert rows[5]["changes"] <= rows[1]["changes"]
    # 7 Eintreffen, k = 3: Fenster (3, 3, 1): Wartezeiten 2, 1, 0, 2, 1, 0, 0 -> Mittel 6 / 7
    assert ev.window_row(live, 3)["wait"] == pytest.approx(6 / 7)


def test_one_arrival_shows_the_same_old_plan_for_both_ways():
    live = ev.live_run(ev.Settings(14, 1, 0, 3, 90, 4))
    a = ev.one_arrival(live, 3)
    assert a.customer == live.order[live.n0 + 2]
    assert a.old == live.streams["SPLIT"].steps[1].routes
    assert sorted(c for r in a.einf for c in r) == sorted(c for r in a.split for c in r) == sorted([c for r in a.old for c in r] + [a.customer])
    assert a.einf_changes == 0 and a.split_cost == pytest.approx(L.plan_len(L.Prob(live.inst), [list(r) for r in a.split]))


def test_formats():
    assert ev.de(3.14159) == "3,14" and ev.pct(12.345) == "12,3 %" and ev.signed_pct(-0.04) == "0,0 %" and ev.signed_pct(2.5) == "+2,5 %" and ev.signed_pct(-2.5) == "−2,5 %"
    assert ev.routes_word(1) == "1 Route" and ev.routes_word(3) == "3 Routen" and ev.instances_word(1) == "1 Instanz" and ev.changes_word(1) == "1 Änderung" and ev.changes_word(0) == "0 Änderungen"
    assert ev.gap_percent(10.0, 10.0) == 0.0 and ev.gap_percent(11.0, 10.0) == pytest.approx(10.0) and ev.gap_percent(1.0, 0.0) == 0.0
    assert ev.routes_text([[1, 2], [3]]) == "(1 2) ‖ (3)"
