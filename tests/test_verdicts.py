"""Verdikte sind reine Funktionen: jede Zahl im Text stammt aus der Rechnung, Art und Wortlaut folgen den Schwellen."""

import nas_constants as C
import nas_evaluation as ev


def _a(einf, split, ec=0, sc=1):
    return ev.OneArrival(t=2, customer=7, old=((1, 2),), einf=((1, 2), (7,)), split=((7, 1), (2,)), position=0, einf_changes=ec, split_changes=sc, einf_cost=einf, split_cost=split, old_cost=10.0)


def test_one_arrival_verdict_levels():
    kind, text = ev.verdict_one(_a(18.0, 16.0))
    assert kind == "success" and "Kunde 7 trifft ein (Eintreffen 2)" in text and "2,00 kürzer" in text and "(16,00 gegen 18,00)" in text and "Einfügen 0, Neu-Split 1" in text and "Platz 1" in text
    kind, text = ev.verdict_one(_a(16.0, 18.5))
    assert kind == "warning" and "2,50 länger" in text
    kind, text = ev.verdict_one(_a(16.0, 16.0))
    assert kind == "info" and "dieselbe Länge (16,00)" in text


def test_live_verdict_for_the_hand_instance_and_without_arrivals():
    live = ev.live_run(ev.Settings())
    kind, text = ev.verdict_live(live)
    s = live.streams
    assert kind == "info" and "Von 6 Kunden sind 3 bekannt, 3 treffen ein" in text and ev.pct(live.gap("EINF")) in text and ev.pct(live.gap("SPLIT")) in text and ev.pct(live.gap("NEU")) in text
    assert ev.changes_word(s["SPLIT"].total_changes) in text and ev.changes_word(s["NEU"].total_changes) in text and "exaktes Optimum" in text and ev.NO_TIME in text
    kind, text = ev.verdict_live(ev.live_run(ev.Settings(known=100)))
    assert kind == "info" and "Alle Kunden sind von Anfang an bekannt" in text


def test_live_verdict_share_of_the_gain_only_when_the_replanning_gains():
    live = ev.live_run(ev.Settings(14, 1, 0, 3, 90, 4))
    s = live.streams
    gain = s["EINF"].cost - s["NEU"].cost
    kind, text = ev.verdict_live(live)
    if gain > C.TOL:
        assert f"fängt {ev.de(100 * (s['EINF'].cost - s['SPLIT'].cost) / gain, 0)} % des Gewinns" in text
    else:
        assert "gewinnt hier nichts" in text


def test_window_verdict_same_end_plan_and_different():
    rows = [{"k": 1, "cost": 20.0, "changes": 9, "wait": 0.0}, {"k": 5, "cost": 20.0, "changes": 4, "wait": 2.0}]
    kind, text = ev.verdict_window(rows)
    assert kind == "info" and "k = 1: 9 Änderungen, Wartezeit 0,0 Eintreffen" in text and "k = 5: 4 Änderungen, Wartezeit 2,0 Eintreffen" in text and "Endlänge ist für jede Fensterbreite dieselbe" in text and ev.NO_TIME in text
    rows[1]["cost"] = 21.0
    assert "Die Endlängen unterscheiden sich hier." in ev.verdict_window(rows)[1]


def test_band_verdict_without_rows():
    kind, text = ev.verdict_bands(100, "frisch", 50)
    assert kind == "warning" and "keine Bänder" in text
