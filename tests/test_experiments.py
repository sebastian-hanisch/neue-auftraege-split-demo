"""Die vier Experimente der App per AppTest: ein Eintreffen von Hand, ein Tag, Kosten gegen Änderungen, das Sammelfenster; dazu das PDF."""

import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

import nas_constants as C
import nas_evaluation as ev
from nas_pdf_export import build_pdf

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
SETTING_KEYS = {"n": "n_slider", "family": "family_select", "depot": "depot_select", "routes": "routes_slider", "fill": "fill_slider", "seed": "seed_input",
                "known": "known_select", "policy": "policy_select", "window": "window_slider"}
HAND = next(iter(C.PRESETS))


def _app(preset=None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    if preset:
        at.session_state["permalink_loaded"] = True
        for key, state_key in SETTING_KEYS.items():
            at.session_state[state_key] = C.PRESETS[preset][key]
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texts(at):
    return " ".join([x.value for x in at.success] + [x.value for x in at.info] + [x.value for x in at.warning] + [x.value for x in at.error])


def test_the_default_shows_the_hand_instance_with_both_ways_and_the_missing_time_axis():
    text = _texts(_app())
    assert "Von 6 Kunden sind 3 bekannt, 3 treffen ein" in text and "ohne Zeitachse" in text and "Kunde " in text and "trifft ein (Eintreffen " in text


def test_every_policy_and_every_window_runs():
    at = _app()
    for i in range(len(C.LIVE_POLICIES)):
        at.selectbox(key="policy_select").set_value(i).run()
        assert not at.exception, i
    for k in (C.WINDOW_MIN, 2, C.DEFAULT_WINDOW, C.WINDOW_MAX):
        at.slider(key="window_slider").set_value(k).run()
        assert not at.exception, k
        assert "Wartezeit" in _texts(at)


def test_the_arrival_slider_and_the_known_share():
    at = _app("Neu-Split gegen Einfügen (25 Kunden)")
    sl = next(s for s in at.slider if s.key and s.key.startswith("arrival_"))
    for t in (sl.min, sl.max):
        sl.set_value(t).run()
        assert not at.exception, t
        sl = next(s for s in at.slider if s.key and s.key.startswith("arrival_"))
    for share in C.KNOWN_SHARES:
        at.select_slider(key="known_select").set_value(share).run()
        assert not at.exception, share
    at.select_slider(key="known_select").set_value(75).run()
    assert not at.exception and "treffen ein" in _texts(at)


def test_large_instances_show_only_the_bands():
    at = _app()
    at.selectbox(key="family_select").set_value(1).run()
    at.slider(key="n_slider").set_value(60).run()
    assert not at.exception and any("Live gerechnet wird nur bis" in i.value for i in at.info)


def test_the_band_selection_for_every_size_set_and_share():
    at = _app()
    for n in C.BAND_SIZES:
        at.radio(key="band_n").set_value(n).run()
        assert not at.exception, n
        for s in C.BAND_SETS:
            at.radio(key="band_set").set_value(s).run()
            assert not at.exception, (n, s)
        at.radio(key="band_set").set_value("fest").run()
        for share in C.KNOWN_SHARES:
            at.radio(key="band_share").set_value(share).run()
            assert not at.exception, (n, share)
        at.radio(key="band_share").set_value(50).run()


def test_every_preset_loads_without_exception():
    for name in C.PRESETS:
        _app(name)


def test_pdf_download_button_exists_and_the_pdf_is_built_for_every_preset():
    assert len(_app().get("download_button")) == 1
    for preset in C.PRESETS.values():
        s = ev.Settings(**preset)
        live = ev.live_run(s) if (6 if s.family == C.HAND_FAMILY else s.n) <= C.LIVE_N_MAX else None
        data = build_pdf(s, live)
        assert data[:5] == b"%PDF-" and len(data) > 1500
