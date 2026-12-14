import pytest
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.log_engine import LogEngine, FilterCriteria


# ---------------------------------------------------------------------------
# parse_line
# ---------------------------------------------------------------------------

def test_parse_fortigate_log_line():
    engine = LogEngine()
    line = 'date=2023-10-12 time=10:00:00 devname="FG-100D" srcip=192.168.1.1 action=deny'
    expected = {
        "date": "2023-10-12",
        "time": "10:00:00",
        "devname": "FG-100D",
        "srcip": "192.168.1.1",
        "action": "deny",
    }
    assert engine.parse_line(line) == expected


def test_parse_empty_line():
    engine = LogEngine()
    assert engine.parse_line("") == {}


# ---------------------------------------------------------------------------
# parse_query
# ---------------------------------------------------------------------------

def test_parse_query_empty():
    engine = LogEngine()
    assert engine.parse_query("") == []
    assert engine.parse_query("   ") == []


def test_parse_query_free_text():
    engine = LogEngine()
    conds = engine.parse_query("critical")
    assert len(conds) == 1
    assert conds[0].field is None
    assert conds[0].operator == "contains"
    assert conds[0].value == "critical"
    assert conds[0].connector == "AND"


def test_parse_query_contains():
    engine = LogEngine()
    conds = engine.parse_query("level:warning")
    assert len(conds) == 1
    assert conds[0].field == "level"
    assert conds[0].operator == "contains"
    assert conds[0].value == "warning"


def test_parse_query_eq():
    engine = LogEngine()
    conds = engine.parse_query("level==high")
    assert len(conds) == 1
    assert conds[0].field == "level"
    assert conds[0].operator == "eq"
    assert conds[0].value == "high"


def test_parse_query_neq():
    engine = LogEngine()
    conds = engine.parse_query("action!=pass")
    assert len(conds) == 1
    assert conds[0].field == "action"
    assert conds[0].operator == "neq"
    assert conds[0].value == "pass"


def test_parse_query_and():
    engine = LogEngine()
    conds = engine.parse_query("level:error AND action:deny")
    assert len(conds) == 2
    assert conds[0].field == "level"
    assert conds[1].field == "action"
    assert conds[1].connector == "AND"


def test_parse_query_or():
    engine = LogEngine()
    conds = engine.parse_query("level:error OR level:warning")
    assert len(conds) == 2
    assert conds[0].value == "error"
    assert conds[1].value == "warning"
    assert conds[1].connector == "OR"


def test_parse_query_three_conditions():
    engine = LogEngine()
    conds = engine.parse_query("level:error AND action:deny OR srcip:10.0")
    assert len(conds) == 3
    assert conds[1].connector == "AND"
    assert conds[2].connector == "OR"


def test_parse_query_case_insensitive_operators():
    engine = LogEngine()
    conds = engine.parse_query("level:error and action:deny")
    assert len(conds) == 2
    assert conds[1].connector == "AND"


def test_parse_query_field_lowercased():
    engine = LogEngine()
    conds = engine.parse_query("LEVEL:critical")
    assert conds[0].field == "level"
    assert conds[0].value == "critical"


# ---------------------------------------------------------------------------
# apply_filter — no conditions
# ---------------------------------------------------------------------------

def _engine_with_logs(logs):
    engine = LogEngine()
    engine.all_logs = logs
    engine.filtered_logs = []
    return engine


def _criteria(query="", date_start=None, date_end=None):
    engine = LogEngine()
    conditions = engine.parse_query(query)
    return FilterCriteria(conditions=conditions, date_start=date_start, date_end=date_end)


LOGS = [
    {"level": "critical", "action": "deny",  "srcip": "192.168.1.1", "dstport": "443"},
    {"level": "warning",  "action": "allow", "srcip": "10.0.0.5",    "dstport": "80"},
    {"level": "info",     "action": "pass",  "srcip": "10.0.0.6",    "dstport": "443"},
    {"level": "high",     "action": "block", "srcip": "172.16.0.1",  "dstport": "8080"},
    {"action": "deny",    "srcip": "1.2.3.4"},
]


def test_no_conditions_returns_all():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria(""))
    assert len(engine.filtered_logs) == len(LOGS)


# ---------------------------------------------------------------------------
# apply_filter — contains (:)
# ---------------------------------------------------------------------------

def test_filter_contains_match():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("level:critical"))
    assert len(engine.filtered_logs) == 1
    assert engine.filtered_logs[0]["level"] == "critical"


def test_filter_contains_substring():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("srcip:10.0"))
    assert len(engine.filtered_logs) == 2


def test_filter_contains_no_match():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("level:emergency"))
    assert engine.filtered_logs == []


# ---------------------------------------------------------------------------
# apply_filter — exact (==)
# ---------------------------------------------------------------------------

def test_filter_eq_match():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("level==high"))
    assert len(engine.filtered_logs) == 1
    assert engine.filtered_logs[0]["level"] == "high"


def test_filter_eq_no_partial_match():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("level==crit"))
    assert engine.filtered_logs == []


def test_filter_eq_absent_field_no_match():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("level==deny"))
    assert engine.filtered_logs == []


# ---------------------------------------------------------------------------
# apply_filter — not equal (!=) — including absent field fix
# ---------------------------------------------------------------------------

def test_filter_neq_excludes_value():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("action!=deny"))
    results = [l["action"] for l in engine.filtered_logs]
    assert "deny" not in results


def test_filter_neq_absent_field_excluded():
    logs = [
        {"level": "info",  "action": "pass"},
        {"action": "pass"},
    ]
    engine = _engine_with_logs(logs)
    engine.apply_filter(_criteria("level!=info"))
    assert len(engine.filtered_logs) == 0


def test_filter_neq_absent_field_not_counted():
    logs = [
        {"level": "critical", "srcip": "1.1.1.1"},
        {"srcip": "2.2.2.2"},
    ]
    engine = _engine_with_logs(logs)
    engine.apply_filter(_criteria("level!=critical"))
    assert len(engine.filtered_logs) == 0


# ---------------------------------------------------------------------------
# apply_filter — AND / OR connectors
# ---------------------------------------------------------------------------

def test_filter_and_both_must_match():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("level:critical AND action:deny"))
    assert len(engine.filtered_logs) == 1


def test_filter_and_one_missing():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("level:critical AND action:allow"))
    assert engine.filtered_logs == []


def test_filter_or_either_matches():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("level:critical OR level:warning"))
    assert len(engine.filtered_logs) == 2


def test_filter_or_neither_matches():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("level:emergency OR level:debug"))
    assert engine.filtered_logs == []


def test_filter_left_to_right_evaluation():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("level:critical AND action:deny OR level:warning"))
    results = {l["level"] for l in engine.filtered_logs}
    assert results == {"critical", "warning"}


# ---------------------------------------------------------------------------
# apply_filter — free text
# ---------------------------------------------------------------------------

def test_filter_free_text_matches_any_field():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("172.16"))
    assert len(engine.filtered_logs) == 1
    assert engine.filtered_logs[0]["srcip"] == "172.16.0.1"


def test_filter_free_text_no_match():
    engine = _engine_with_logs(LOGS)
    engine.apply_filter(_criteria("nonexistent"))
    assert engine.filtered_logs == []


# ---------------------------------------------------------------------------
# apply_filter — date range
# ---------------------------------------------------------------------------

DATE_LOGS = [
    {"date": "2024-01-01", "time": "08:00:00", "level": "info"},
    {"date": "2024-01-02", "time": "12:00:00", "level": "warning"},
    {"date": "2024-01-03", "time": "18:00:00", "level": "critical"},
]


def test_filter_date_start_excludes_earlier():
    engine = _engine_with_logs(DATE_LOGS)
    engine.apply_filter(FilterCriteria(
        conditions=[],
        date_start=datetime(2024, 1, 2, 0, 0, 0),
        date_end=None,
    ))
    assert len(engine.filtered_logs) == 2
    assert engine.filtered_logs[0]["level"] == "warning"


def test_filter_date_end_excludes_later():
    engine = _engine_with_logs(DATE_LOGS)
    engine.apply_filter(FilterCriteria(
        conditions=[],
        date_start=None,
        date_end=datetime(2024, 1, 2, 23, 59, 59),
    ))
    assert len(engine.filtered_logs) == 2


def test_filter_date_range():
    engine = _engine_with_logs(DATE_LOGS)
    engine.apply_filter(FilterCriteria(
        conditions=[],
        date_start=datetime(2024, 1, 2, 0, 0, 0),
        date_end=datetime(2024, 1, 2, 23, 59, 59),
    ))
    assert len(engine.filtered_logs) == 1
    assert engine.filtered_logs[0]["level"] == "warning"


def test_filter_date_excludes_logs_without_date():
    logs = [
        {"date": "2024-01-01", "time": "08:00:00", "level": "info"},
        {"level": "warning"},
    ]
    engine = _engine_with_logs(logs)
    engine.apply_filter(FilterCriteria(
        conditions=[],
        date_start=datetime(2024, 1, 1, 0, 0, 0),
        date_end=None,
    ))
    assert len(engine.filtered_logs) == 1


@pytest.mark.parametrize("value", ["=1+1", "+cmd|calc", "-2+3", "@SUM(A1)", "\tx", "\rx"])
def test_csv_safe_escapes_formula_prefixes(value):
    assert LogEngine._csv_safe(value) == "'" + value


@pytest.mark.parametrize("value", ["accept", "192.168.0.1", "", "a=b"])
def test_csv_safe_keeps_plain_values(value):
    assert LogEngine._csv_safe(value) == value


def test_export_csv_neutralizes_formulas(tmp_path):
    import csv
    engine = LogEngine()
    engine.columns = ["user", "msg"]
    engine.filtered_logs = [{"user": "=HYPERLINK(\"http://x\")", "msg": "ok"}]
    out = tmp_path / "out.csv"
    engine.export_csv(str(out))
    raw = out.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    with open(out, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f, delimiter=";"))
    assert rows[0] == ["user", "msg"]
    assert rows[1] == ["'=HYPERLINK(\"http://x\")", "ok"]


@pytest.mark.parametrize("text,end,expected", [
    ("08:30", False, (8, 30, 0)),
    ("08:30", True, (8, 30, 59)),
    ("8", False, (8, 0, 0)),
    ("8", True, (8, 59, 59)),
    ("23:59:59", False, (23, 59, 59)),
    (" 07:05:09 ", True, (7, 5, 9)),
])
def test_parse_time_text_valid(text, end, expected):
    t = LogEngine.parse_time_text(text, end=end)
    assert (t.hour, t.minute, t.second) == expected


@pytest.mark.parametrize("text", ["", "24:00", "12:60", "12:00:60", "ab:cd", "12-30", "1:2:3:4", None])
def test_parse_time_text_invalid(text):
    assert LogEngine.parse_time_text(text) is None


def test_compute_time_range():
    logs = [
        {"_dt": datetime(2024, 1, 2, 10, 0, 0)},
        {"_dt": None},
        {},
        {"_dt": datetime(2024, 1, 1, 8, 0, 0)},
        {"_dt": datetime(2024, 1, 3, 9, 30, 0)},
    ]
    assert LogEngine.compute_time_range(logs) == (
        datetime(2024, 1, 1, 8, 0, 0), datetime(2024, 1, 3, 9, 30, 0)
    )
    assert LogEngine.compute_time_range([{}, {"_dt": None}]) is None


def test_preset_range_relative_to_last_log():
    engine = LogEngine()
    engine.time_range = (datetime(2024, 1, 1, 8, 0, 0), datetime(2024, 1, 3, 9, 30, 0))
    last = datetime(2024, 1, 3, 9, 30, 0)
    assert engine.preset_range("last_1h") == (datetime(2024, 1, 3, 8, 30, 0), last)
    assert engine.preset_range("last_6h") == (datetime(2024, 1, 3, 3, 30, 0), last)
    assert engine.preset_range("last_24h") == (datetime(2024, 1, 2, 9, 30, 0), last)
    assert engine.preset_range("last_day") == (
        datetime(2024, 1, 3, 0, 0, 0), datetime(2024, 1, 3, 23, 59, 59)
    )
    assert engine.preset_range("unknown") is None


def test_preset_range_without_dates():
    engine = LogEngine()
    assert engine.preset_range("last_1h") is None


def test_load_file_sets_time_range(tmp_path):
    f = tmp_path / "x.log"
    f.write_text(
        "date=2024-01-02 time=10:00:00 level=info\n"
        "date=2024-01-01 time=08:00:00 level=info\n",
        encoding="utf-8",
    )
    engine = LogEngine()
    engine.load_file(str(f))
    assert engine.time_range == (datetime(2024, 1, 1, 8, 0, 0), datetime(2024, 1, 2, 10, 0, 0))


def test_day_hour_matrix_fills_missing_days():
    from datetime import date
    engine = LogEngine()
    engine.filtered_logs = [
        {"_dt": datetime(2024, 1, 1, 8, 15, 0)},
        {"_dt": datetime(2024, 1, 1, 8, 45, 0)},
        {"_dt": datetime(2024, 1, 3, 23, 0, 0)},
        {"_dt": None},
    ]
    days, matrix = engine.get_day_hour_matrix()
    assert days == [date(2024, 1, 1), date(2024, 1, 2), date(2024, 1, 3)]
    assert all(len(row) == 24 for row in matrix)
    assert matrix[0][8] == 2
    assert sum(matrix[1]) == 0
    assert matrix[2][23] == 1


def test_day_hour_matrix_empty():
    engine = LogEngine()
    engine.filtered_logs = [{"level": "info"}]
    assert engine.get_day_hour_matrix() == ([], [])


def test_interval_counts_30min_buckets():
    engine = LogEngine()
    engine.filtered_logs = [
        {"_dt": datetime(2024, 1, 1, 8, 0, 0), "level": "info"},
        {"_dt": datetime(2024, 1, 1, 8, 29, 59), "level": "info"},
        {"_dt": datetime(2024, 1, 1, 8, 30, 0), "level": "error"},
        {"_dt": datetime(2024, 1, 1, 9, 59, 0), "level": "info"},
        {"_dt": None, "level": "info"},
    ]
    assert engine.get_interval_counts(minutes=30) == {
        datetime(2024, 1, 1, 8, 0): 2,
        datetime(2024, 1, 1, 8, 30): 1,
        datetime(2024, 1, 1, 9, 30): 1,
    }
    assert engine.get_interval_counts(minutes=60) == {
        datetime(2024, 1, 1, 8, 0): 3,
        datetime(2024, 1, 1, 9, 0): 1,
    }


def test_interval_counts_errors_only():
    engine = LogEngine()
    engine.filtered_logs = [
        {"_dt": datetime(2024, 1, 1, 8, 10, 0), "level": "ERROR"},
        {"_dt": datetime(2024, 1, 1, 8, 20, 0), "level": "critical"},
        {"_dt": datetime(2024, 1, 1, 8, 40, 0), "level": "alert"},
        {"_dt": datetime(2024, 1, 1, 8, 50, 0), "level": "warning"},
    ]
    assert engine.get_interval_counts(minutes=60, errors_only=True) == {
        datetime(2024, 1, 1, 8, 0): 3,
    }


def test_interval_counts_errors_only_uses_all_critical_levels():
    engine = LogEngine()
    engine.filtered_logs = [
        {"_dt": datetime(2024, 1, 1, 8, 0, 0), "level": lv}
        for lv in ("emerg", "crit", "high", "error", "notice", "information")
    ]
    assert engine.get_interval_counts(minutes=60, errors_only=True) == {
        datetime(2024, 1, 1, 8, 0): 4,
    }


def test_export_json_keeps_accents_readable(tmp_path):
    import json
    engine = LogEngine()
    engine.filtered_logs = [{"msg": "conexão negada", "_dt": None}]
    out = tmp_path / "out.json"
    engine.export_json(str(out))
    text = out.read_text(encoding="utf-8")
    assert "conexão negada" in text and "_dt" not in text
    assert json.loads(text) == [{"msg": "conexão negada"}]
