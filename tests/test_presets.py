"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; die Zahlen in den Hilfetexten stehen in test_claims.py."""

import nas_constants as C
import nas_evaluation as ev
import nas_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_control_bounds():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            assert spec.lo <= preset[key] <= spec.hi, (name, key)
        assert (preset["fill"] - C.FILL_MIN) % C.FILL_STEP == 0, name
        assert preset["known"] in C.KNOWN_SHARES, name


def test_default_preset_equals_the_default_settings():
    first = next(iter(C.PRESETS.values()))
    assert ev.Settings(**first) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_every_preset_has_a_distinct_configuration():
    assert len({tuple(sorted(p.items())) for p in C.PRESETS.values()}) == len(C.PRESETS)


def test_constants_are_consistent():
    assert C.N_MAX >= max(C.BAND_SIZES) >= C.LIVE_N_MAX >= C.EXACT_MAX and C.EXACT_MAX in C.BAND_SIZES
    assert set(C.LIVE_POLICIES) == set(C.LIVE_NAMES) == set(C.LIVE_COLORS) and 0 <= C.DEFAULT_POLICY < len(C.LIVE_POLICIES)
    assert set(C.POLICY_KEYS) == set(C.POLICIES) and C.DEFAULT_KNOWN in C.KNOWN_SHARES and C.WINDOW_MIN <= C.DEFAULT_WINDOW <= C.WINDOW_MAX
    assert set(C.FRESH_SIZES) <= set(C.BAND_SIZES) and set(C.SHARE_SIZES) <= set(C.BAND_SIZES) and C.FRESH_ORDERS >= 1
