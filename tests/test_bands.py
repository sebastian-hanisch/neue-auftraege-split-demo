"""Die Bänder: Aufbau, Vollständigkeit, Stichproben gegen eine frische Rechnung mit den Kernen dieser Demo (Zeiten gibt es nicht)."""

import pytest

import nas_constants as C
import nas_evaluation as ev
import nas_ls as L
import nas_stream as T
from nas_scenario import make_instance

B = ev.load_bands()
ROWS = B["rows"]
FIELDS = {"set", "n", "family", "depot", "seed", "order_seed", "known", "ref", "ref_kind", "arrivals", "offline", "res"}


def test_counts():
    cnt = {(r["set"], r["n"], r["known"]) for r in ROWS}
    assert {n: len(ev.band_rows(n)) for n in C.BAND_SIZES} == {12: 20, 25: 16, 50: 16, 100: 8}
    for n in C.SHARE_SIZES:
        assert len(ev.band_rows(n, "fest", 25)) == len(ev.band_rows(n, "fest", 75)) == 16
    assert {n: len(ev.band_rows(n, "frisch")) for n in C.FRESH_SIZES} == {25: 8 * C.FRESH_ORDERS, 50: 8 * C.FRESH_ORDERS}
    assert not ev.band_rows(100, "frisch") and not ev.band_rows(12, "frisch") and not ev.band_rows(12, "fest", 25) and not ev.band_rows(100, "fest", 75)
    assert len(ROWS) == 20 + 3 * 16 + 3 * 16 + 8 + 6 * 8 and ("fest", 100, 50) in cnt


def test_every_row_is_complete_and_has_no_times():
    for r in ROWS:
        assert FIELDS <= set(r) and not any("time" in k or "seconds" in k for k in r)
        assert set(r["res"]) == set(C.POLICY_KEYS) and all(set(v) == {"cost", "changes", "route_changes", "routes"} for v in r["res"].values())
        assert r["ref"] > 0 and r["offline"] > 0 and r["arrivals"] == r["n"] - T.known_count(r["n"], r["known"]) and r["ref_kind"]


def test_plain_insertion_never_changes_and_the_collection_window_equals_neu_split():
    for r in ROWS:
        assert r["res"]["EINF"]["changes"] == 0 and r["res"]["EINF"]["route_changes"] == 0
        for k in ("SPLIT_5", "SPLIT_10"):
            assert r["res"][k]["cost"] == pytest.approx(r["res"]["SPLIT"]["cost"], abs=1e-9) and r["res"][k]["routes"] == r["res"]["SPLIT"]["routes"]
            assert r["res"][k]["changes"] <= r["res"]["SPLIT"]["changes"]
        assert r["res"]["SPLIT_10"]["changes"] <= r["res"]["SPLIT_5"]["changes"] + 2


def test_exact_rows_have_the_optimum_as_reference_and_no_cost_is_below_it():
    for r in ROWS:
        if r["n"] <= C.EXACT_MAX:
            assert r["ref_kind"] == "exakt" and all(v["cost"] >= r["ref"] - 1e-9 for v in r["res"].values()) and r["offline"] >= r["ref"] - 1e-9


def test_fresh_rows_use_new_seeds_and_three_orders_each():
    fresh = [r for r in ROWS if r["set"] == "frisch"]
    assert all(r["seed"] >= 200000 for r in fresh) and all(r["seed"] >= 300000 for r in ROWS if r["set"] == "fest")
    for n in C.FRESH_SIZES:
        seeds = {r["seed"] for r in fresh if r["n"] == n}
        assert len(seeds) == 8 and all(len({r["order_seed"] for r in fresh if r["n"] == n and r["seed"] == s}) == C.FRESH_ORDERS for s in seeds)


def _recompute(row):
    inst = make_instance(row["n"], row["family"], row["depot"], C.BAND_ROUTES, row["seed"], C.BAND_FILL)
    P = L.Prob(inst)
    order = T.arrival_order(row["n"], row["order_seed"])
    n0 = T.known_count(row["n"], row["known"])
    out = {}
    for key in C.POLICY_KEYS:
        kind, k = T.policy_spec(key)
        s = T.run_stream(inst, P, order, n0, kind, k)
        out[key] = {"cost": s.cost, "changes": s.total_changes, "route_changes": s.total_route_changes, "routes": len(s.routes)}
    return out, L.plan_len(P, T.subset_plan(inst, list(range(1, row["n"] + 1))))


@pytest.mark.parametrize("which,n,share,idx", [("fest", 12, 50, 0), ("fest", 12, 50, 13), ("fest", 25, 50, 5), ("fest", 25, 25, 2), ("fest", 25, 75, 9), ("frisch", 25, 50, 4)])
def test_samples_are_reproduced_exactly(which, n, share, idx):
    row = ev.band_rows(n, which, share)[idx]
    res, offline = _recompute(row)
    assert offline == pytest.approx(row["offline"], abs=1e-9)
    for key, v in res.items():
        assert v["cost"] == pytest.approx(row["res"][key]["cost"], abs=1e-9), key
        assert (v["changes"], v["route_changes"], v["routes"]) == (row["res"][key]["changes"], row["res"][key]["route_changes"], row["res"][key]["routes"]), key


def test_band_stats_and_pairs_are_consistent():
    for n in C.BAND_SIZES:
        stats = ev.band_stats(n)
        p = stats["policies"]
        assert stats["count"] == len(ev.band_rows(n)) and p["EINF"]["changes"] == 0 and p["EINF"]["share"] == pytest.approx(0.0) and p["NEU"]["share"] == pytest.approx(100.0)
        v = ev.band_paired(n, "SPLIT", "EINF")
        assert sum(v["cost"]) == sum(v["changes"]) == stats["count"]
    assert not ev.band_stats(100, "frisch")


def test_band_verdict_mentions_the_numbers_and_the_missing_time_axis():
    for n, which, share in ((12, "fest", 50), (25, "frisch", 50), (50, "fest", 75)):
        kind, text = ev.verdict_bands(n, which, share)
        p = ev.band_stats(n, which, share)["policies"]
        assert kind == "info" and f"{n} Kunden" in text and ev.pct(p["EINF"]["mean"]) in text and ev.pct(p["SPLIT"]["mean"]) in text and ev.de(p["SPLIT"]["changes"], 1) in text and ev.NO_TIME in text
        assert ("das Optimum" in text) == (n <= C.EXACT_MAX)
