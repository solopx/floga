import pytest

import theme


@pytest.mark.parametrize("value,expected", [
    (0, "0"), (999, "999"), (1885, "1.885"), (1234567, "1.234.567"), (12.7, "12"),
])
def test_fmt_int(value, expected):
    assert theme.fmt_int(value) == expected


@pytest.mark.parametrize("value,decimals,expected", [
    (30.14, 1, "30,1%"), (0, 1, "0,0%"), (28.4, 0, "28%"), (1234.5, 1, "1.234,5%"),
])
def test_fmt_pct(value, decimals, expected):
    assert theme.fmt_pct(value, decimals) == expected


def test_fmt_dec():
    assert theme.fmt_dec(0.2861, 2) == "0,29"
    assert theme.fmt_dec(1536.5, 2) == "1.536,50"


def test_sort_levels_severity_first_unknown_last():
    levels = ["information", "zeta", "warning", "critical", "notice", "alpha"]
    assert theme.sort_levels(levels) == ["critical", "warning", "notice", "information", "alpha", "zeta"]
    assert theme.sort_levels(["error", "alert", "emergency", "critical"]) == ["emergency", "alert", "critical", "error"]


def _luminance(hex_color):
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def test_every_known_level_has_a_shade():
    assert set(theme.LEVEL_CLASS) <= set(theme.LEVEL_SHADE)


def test_shades_darken_with_severity_inside_each_class():
    for cls in ("critical", "warning", "info"):
        ordered = [lv for lv in theme.LEVEL_ORDER if theme.LEVEL_CLASS.get(lv) == cls]
        lums = [_luminance(theme.level_color(lv)) for lv in ordered]
        assert lums == sorted(lums), cls


def test_distinct_shades_for_utm_levels():
    colors = [theme.level_color(lv) for lv in ("critical", "high", "medium", "low", "info")]
    assert len(set(colors)) == 5


def test_level_color_fallback_for_unknown():
    assert theme.level_color("custom", 1) == theme.FALLBACK_PALETTE[1]


def test_level_and_action_maps_follow_engine_sets():
    from log_engine import ALLOW_ACTIONS, BLOCK_ACTIONS, CRITICAL_LEVELS
    assert {lv for lv, cls in theme.LEVEL_CLASS.items() if cls == "critical"} == CRITICAL_LEVELS
    assert {a for a, cls in theme.ACTION_CLASS.items() if cls == "critical"} == BLOCK_ACTIONS
    assert {a for a, cls in theme.ACTION_CLASS.items() if cls == "success"} == ALLOW_ACTIONS
    assert theme.ACTION_CLASS["drop"] == "critical"
    assert theme.LEVEL_CLASS["high"] == "critical"


@pytest.mark.parametrize("level,action,expected", [
    ("information", "deny", "critical"),
    ("information", "drop", "critical"),
    ("notice", "blocked", "critical"),
    ("critical", "accept", "critical"),
    ("warning", "accept", "warning"),
    ("notice", "accept", "notice"),
    ("information", "accept", "info"),
    ("information", "close", "info"),
    ("custom", "accept", "success"),
    ("", "deny", "critical"),
    ("", "accept", "success"),
    (None, None, None),
    ("custom", "close", None),
    ("  INFORMATION ", "DENY", "critical"),
])
def test_row_class_priority(level, action, expected):
    assert theme.row_class(level, action) == expected


def test_fmt_bytes_scales_units():
    assert theme.fmt_bytes(0) == '0 B'
    assert theme.fmt_bytes(1023) == '1.023 B'
    assert theme.fmt_bytes(1536) == '1,5 KB'
    assert theme.fmt_bytes(5 * 1024 ** 3) == '5,0 GB'
