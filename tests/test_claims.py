"""Jede Zahl der README und der Preset-Hilfen wird aus den Bändern beziehungsweise der Rechnung nachgerechnet und muss im Text stehen (DEMO-PLAYBOOK §1b). Es gibt keine Zeiten."""

import statistics as st
from pathlib import Path

import nas_constants as C
import nas_evaluation as ev

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
ROWS = ev.load_bands()["rows"]
NAME = {k: v[0] for k, v in C.POLICIES.items()}


def d(x, digits=1):
    return f"{x:.{digits}f}".replace(".", ",")


def sel(n, which="fest", share=50):
    return [r for r in ROWS if r["n"] == n and r["set"] == which and r["known"] == share]


def gap(r, k):
    return 100 * (r["res"][k]["cost"] / r["ref"] - 1)


def mean_gap(rows, k):
    return st.mean(gap(r, k) for r in rows)


def mean_ch(rows, k):
    return st.mean(r["res"][k]["changes"] for r in rows)


def arrivals(rows):
    return st.mean(r["arrivals"] for r in rows)


def share_of_neu(rows, k):
    base, top = mean_gap(rows, "EINF"), mean_gap(rows, "NEU")
    return 100 * (base - mean_gap(rows, k)) / (base - top)


def paired(rows, a, b):
    c = [r["res"][a]["cost"] - r["res"][b]["cost"] for r in rows]
    return sum(1 for x in c if x < -1e-9), sum(1 for x in c if abs(x) <= 1e-9), sum(1 for x in c if x > 1e-9)


def test_the_main_table():
    for k in C.POLICY_KEYS:
        cells = [f"{d(mean_gap(sel(n), k))} ({d(mean_ch(sel(n), k))})" for n in C.BAND_SIZES]
        row = f"| {NAME[k]} | " + " | ".join(cells) + " |"
        assert row in README, row
    off = "| Offline-Plan (alle Kunden bekannt) | " + " | ".join(d(st.mean(100 * (r["offline"] / r["ref"] - 1) for r in sel(n))) for n in C.BAND_SIZES) + " |"
    assert off in README, off
    assert [len(sel(n)) for n in C.BAND_SIZES] == [20, 16, 16, 8]
    assert f"(Eintreffen je Tag {d(arrivals(sel(12)), 0)} / {d(arrivals(sel(25)), 0)} / {d(arrivals(sel(50)), 0)} / {d(arrivals(sel(100)), 0)} bei n = 12 / 25 / 50 / 100)" in README


def test_the_neu_split_findings():
    p = {n: paired(sel(n), "SPLIT", "EINF") for n in C.BAND_SIZES}
    text = "Länge gepaart billiger / gleich / teurer: " + ", ".join(f"n = {n}: {p[n][0]} / {p[n][1]} / {p[n][2]}" for n in C.BAND_SIZES)
    assert text in README, text
    assert [p[n][0] for n in C.BAND_SIZES] == [19, 16, 16, 7]
    for k in ("SPLIT", "EINF+LS", "NEU"):
        assert " / ".join(d(mean_ch(sel(n), k) / arrivals(sel(n))) for n in (25, 50, 100)) in README, k
    assert f"fängt **{d(share_of_neu(sel(25), 'SPLIT'), 0)} / {d(share_of_neu(sel(50), 'SPLIT'), 0)} / {d(share_of_neu(sel(100), 'SPLIT'), 0)} %**" in README
    ratio = [d(100 * mean_ch(sel(n), "SPLIT") / mean_ch(sel(n), "NEU"), 0) for n in (25, 50, 100)]
    assert f"mit **{ratio[0]} / {ratio[1]} / {ratio[2]} %** von deren Änderungen" in README
    assert [d(share_of_neu(sel(n), "SPLIT"), 0) for n in (25, 50, 100)] == ["53", "60", "58"] and ratio == ["9", "9", "3"]


def test_gain_per_change_and_the_lokalsuche_comparison():
    def gpc(n, k):
        rows = sel(n)
        return (mean_gap(rows, "EINF") - mean_gap(rows, k)) / mean_ch(rows, k)
    for k in ("EINF+LS", "SPLIT", "NEU"):
        assert " / ".join(d(gpc(n, k), 2) for n in (25, 50, 100)) in README, k
    v = paired(sel(100), "SPLIT+LS", "EINF+LS")
    assert f"{v[0]} / {v[1]} / {v[2]}" in README and v == (3, 0, 5)


def test_the_window_findings():
    equal = sum(1 for r in ROWS if abs(r["res"]["SPLIT_5"]["cost"] - r["res"]["SPLIT"]["cost"]) <= 1e-9 and abs(r["res"]["SPLIT_10"]["cost"] - r["res"]["SPLIT"]["cost"]) <= 1e-9)
    assert equal == len(ROWS) and f"In {equal} von {len(ROWS)} Zeilen ist die Endlänge" in README
    for n in (25, 50):
        rows = sel(n)
        assert " / ".join(d(mean_ch(rows, k)) for k in ("SPLIT", "SPLIT_5", "SPLIT_10")) in README


def test_route_counts_and_the_fleet_pre_run():
    for k in ("SPLIT", "EINF"):
        assert " / ".join(d(st.mean(r["res"][k]["routes"] for r in sel(n)), 2) for n in C.BAND_SIZES) in README, k
    # Vorrechnung der Planung (vormessung/run_tb_13c.log, nicht Teil der Bänder): nur als Text geprüft
    for text in ("97,6 bis 100 %", "Einfügen 99,5 %, Einfügen + Lokalsuche 97,6 %, Neu-Split 99,0 %, Neuplanung 99,5 %", "100,0 / 99,5 / 100,0 / 98,8 %", "`tb13c_flotte98.py`"):
        assert text in README, text


def test_the_fresh_and_share_tables():
    for k in C.POLICY_KEYS:
        cells = [f"{d(mean_gap(sel(n, 'frisch'), k))} ({d(mean_ch(sel(n, 'frisch'), k))})" for n in C.FRESH_SIZES]
        assert f"| {NAME[k]} | " + " | ".join(cells) + " |" in README, k
    assert [len(sel(n, "frisch")) for n in C.FRESH_SIZES] == [24, 24]
    for share in C.KNOWN_SHARES:
        for n in C.SHARE_SIZES:
            rows = sel(n, "fest", share)
            cells = " | ".join(f"{d(mean_gap(rows, k))} ({d(mean_ch(rows, k))})" for k in ("EINF", "SPLIT", "EINF+LS", "NEU"))
            assert f"| {share} % | n = {n} | {cells} |" in README, (share, n)


def test_the_corrections_section():
    assert f"auf eine Nachkommastelle mit der Planungsmessung überein ({d(st.mean(100 * (r['offline'] / r['ref'] - 1) for r in sel(50)))} und {d(st.mean(100 * (r['offline'] / r['ref'] - 1) for r in sel(100)))} %)" in README


# --- Handinstanz, Linienbeispiel und Presets ---------------------------------------------------------------------------------------------

def test_the_hand_instance_numbers():
    live = ev.live_run(ev.Settings())
    s = live.streams
    assert (d(s["EINF"].cost, 2), s["EINF"].total_changes, d(s["SPLIT"].cost, 2), s["SPLIT"].total_changes, len(s["SPLIT"].routes), d(s["NEU"].cost, 2), s["NEU"].total_changes) == ("44,36", 0, "49,45", 1, 3, "44,36", 4)
    assert live.order == (5, 3, 2, 1, 6, 4) and live.n0 == 3
    for text in ("Einfügen 44,36 (das Optimum) ohne Änderung, Neu-Split 49,45 mit 1 Änderung und drei Routen, Neuplanung 44,36 mit 4 Änderungen", "die Kunden 5, 3, 2 bekannt, 1, 6, 4 treffen ein", "endet bei 18 ohne Änderung", "endet bei 16"):
        assert text in README, text


def test_hand_preset():
    name = "Handinstanz: zwei Wege"
    live = ev.live_run(ev.Settings(**C.PRESETS[name]))
    s = live.streams
    h = C.PRESET_HELP[name]
    assert d(100 * (s["SPLIT"].cost / live.reference - 1)) == "11,5"
    for text in ("Seed 0", "5, 3, 2", "1, 6, 4", "44,36", "49,45", "+11,5 %", "1 Änderung", "4 Änderungen"):
        assert text in h, text


def test_instance_presets_with_live_numbers():
    name = "Neu-Split gegen Einfügen (25 Kunden)"
    live = ev.live_run(ev.Settings(**C.PRESETS[name]))
    s = live.streams
    h = C.PRESET_HELP[name]
    vals = {"EINF": ("657,53", "44,2", 0), "SPLIT": ("498,31", "9,3", 9), "EINF+LS": ("513,48", "12,6", 35), "NEU": ("455,89", "0,0", 46)}
    for k, (cost, g, ch) in vals.items():
        assert (d(s[k].cost, 2), d(live.gap(k)), s[k].total_changes) == (cost, g, ch), k
        assert f"{cost} (+{g} %)" in h or f"{cost} (0,0 %)" in h, k
    assert "Referenz 455,89 (gleich dem Offline-Plan)" in h and abs(live.offline - live.reference) < 1e-9
    assert d(live.reference, 2) == "455,89" and live.n0 == 12 and s["SPLIT"].arrivals == 13
    h2 = C.PRESET_HELP["Das Sammelfenster ändert nur den Weg (25 Kunden)"]
    row = ev.window_row(live, 5)
    assert (d(row["cost"], 2), row["changes"], d(row["wait"])) == ("498,31", 3, "1,8")
    for text in ("k = 5", "498,31", "3 statt 9 Änderungen", "1,8 Eintreffen"):
        assert text in h2, text
    live3 = ev.live_run(ev.Settings(**C.PRESETS["Die Neuplanung ändert viel (25 Kunden)"]))
    s3 = live3.streams
    h3 = C.PRESET_HELP["Die Neuplanung ändert viel (25 Kunden)"]
    assert (d(s3["NEU"].cost, 2), d(live3.gap("NEU")), s3["NEU"].total_changes, d(s3["SPLIT"].cost, 2), d(live3.gap("SPLIT")), s3["SPLIT"].total_changes) == ("565,80", "4,8", 91, "565,57", "4,8", 10)
    assert (d(s3["EINF"].cost, 2), d(live3.gap("EINF")), d(s3["EINF+LS"].cost, 2), d(live3.gap("EINF+LS")), s3["EINF+LS"].total_changes) == ("836,13", "54,9", "612,33", "13,4", 38)
    for text in ("565,80 (+4,8 %) mit 91 Änderungen", "565,57 (+4,8 %) mit 10", "836,13 (+54,9 %)", "612,33 (+13,4 %) mit 38 Änderungen"):
        assert text in h3, text


def test_bands_preset():
    rows = sel(50, "fest", 75)
    h = C.PRESET_HELP["Nur Bänder: 50 Kunden, 75 % bekannt"]
    assert len(rows) == 16 and d(arrivals(rows), 0) == "13"
    for k, text in (("EINF", "28,1 %"), ("SPLIT", "16,0 %"), ("EINF+LS", "7,6 %"), ("NEU", "5,1 %")):
        assert d(mean_gap(rows, k)) + " %" == text and text in h, k
    for k, text in (("SPLIT", "9,4 Änderungen"), ("EINF+LS", "50,2"), ("NEU", "127,0")):
        assert d(mean_ch(rows, k)) in text and text in h, k
    assert d(share_of_neu(rows, "SPLIT"), 0) == "53" and "53 % des Gewinns" in h and "16 feste Instanzen" in h
