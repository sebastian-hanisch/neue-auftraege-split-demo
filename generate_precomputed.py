"""Erzeugt nas_bands.json: die Bänder der Fortschreibung bei eintreffenden Aufträgen (Stück 13 der Linie Tourenbildung).

Instanzen und Referenzen stammen aus tvw_bands.json der tourenbildung-verfahrenswahl-demo (Stück 15, Ordner daneben): die 60 festen Instanzen (n = 12: 20, 25: 16, 50: 16, 100: 8; Auslastung 90 %, drei Zielrouten; Referenz
exakt bis 12 Kunden, PyVRP 0.14.1 darüber) und die frischen Instanzen der Größen 25 und 50 (je 8, Seeds ab 200000). Je Instanz und Eintreffensreihenfolge rechnet dieses Skript alle sieben Politiken
(nas_stream.run_stream) und den Offline-Plan (alle Kunden bekannt, bestes von 9 λ mit Rundreise):
  fest:    eine Reihenfolge je Instanz (Seed = Instanzseed), 50 % der Kunden von Anfang an bekannt; bei n = 25 und 50 zusätzlich 25 % und 75 %
  frisch:  drei Reihenfolgen je Instanz (Seeds seed, seed + 7919, seed + 15838), 50 % bekannt
Es werden keine Zeiten gespeichert. Die Zeilen sind unabhängig und werden mit bis zu 12 Prozessen gerechnet.

Aufruf:  python generate_precomputed.py          schreibt nas_bands.json"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import nas_constants as C
import nas_ls as L
import nas_stream as T
from nas_scenario import make_instance

HERE = Path(__file__).resolve().parent
TARGET = HERE / C.BAND_FILE
SOURCE = HERE.parent / "tourenbildung-verfahrenswahl-demo" / C.SOURCE_BANDS
ORDER_STEP = 7919


def job(args) -> dict:
    which, n, family, depot, seed, order_seed, share, ref, ref_kind = args
    inst = make_instance(n, family, depot, C.BAND_ROUTES, seed, C.BAND_FILL)
    P = L.Prob(inst)
    order = T.arrival_order(n, order_seed)
    n0 = T.known_count(n, share)
    res = {}
    for key in C.POLICY_KEYS:
        kind, k = T.policy_spec(key)
        s = T.run_stream(inst, P, order, n0, kind, k)
        assert L.is_valid_plan(P, [list(r) for r in s.routes]), (key, args)
        res[key] = {"cost": s.cost, "changes": s.total_changes, "route_changes": s.total_route_changes, "routes": len(s.routes)}
    offline = L.plan_len(P, T.subset_plan(inst, list(range(1, n + 1))))
    print("row", which, n, seed, order_seed, share, flush=True)
    return {"set": which, "n": n, "family": family, "depot": depot, "seed": seed, "order_seed": order_seed, "known": share, "ref": ref, "ref_kind": ref_kind, "arrivals": n - n0,
            "offline": offline, "res": res}


def jobs() -> list[tuple]:
    src = json.loads(SOURCE.read_text(encoding="utf-8"))["cvrp"]
    out = []
    for r in src:
        if r["set"] == "fest":
            shares = C.KNOWN_SHARES if r["n"] in C.SHARE_SIZES else (50,)
            for share in shares:
                out.append(("fest", r["n"], r["family"], r["depot"], r["seed"], r["seed"], share, r["ref"], r["ref_kind"]))
        elif r["n"] in C.FRESH_SIZES:
            for j in range(C.FRESH_ORDERS):
                out.append(("frisch", r["n"], r["family"], r["depot"], r["seed"], r["seed"] + j * ORDER_STEP, 50, r["ref"], r["ref_kind"]))
    return out


def main():
    todo = sorted(jobs(), key=lambda a: -a[1])           # große Zeilen zuerst
    with ProcessPoolExecutor(max_workers=12) as pool:
        rows = list(pool.map(job, todo))
    cell = {c: i for i, c in enumerate(C.BAND_CELLS)}
    rows.sort(key=lambda r: (r["set"] != "fest", r["n"], r["known"], cell[(r["family"], r["depot"])], r["seed"], r["order_seed"]))
    meta = {"source": f"Instanzen und Referenzen aus {C.SOURCE_BANDS} (tourenbildung-verfahrenswahl-demo, Stück 15); Referenz bis 12 Kunden exakt, darüber PyVRP (5 s; frische Instanzen: kleinerer Wert von zwei Seeds)",
            "policies": list(C.POLICY_KEYS), "shares": list(C.KNOWN_SHARES), "fresh_orders": C.FRESH_ORDERS, "order_step": ORDER_STEP,
            "counts": {w: {str(n): sum(1 for r in rows if r["set"] == w and r["n"] == n) for n in C.BAND_SIZES} for w in C.BAND_SETS}}
    TARGET.write_text(json.dumps({"meta": meta, "rows": rows}, ensure_ascii=False), encoding="utf-8")
    print("geschrieben:", TARGET.name, len(rows), "Zeilen")


if __name__ == "__main__":
    sys.exit(main())
