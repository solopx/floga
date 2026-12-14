import csv
from datetime import datetime

import pytest

from log_engine import EMPTY_VALUE, FilterCriteria, LogEngine, natural_key


def _engine(logs, columns=None):
    engine = LogEngine()
    engine.all_logs = logs
    engine.filtered_logs = list(logs)
    engine.columns = columns or sorted({k for log in logs for k in log if k != "_dt"})
    return engine


LOGS = [
    {"srcip": "10.0.0.1", "dstport": "443", "sentbyte": "100", "rcvdbyte": "50",
     "_dt": datetime(2025, 1, 1, 8, 0)},
    {"srcip": "10.0.0.1", "dstport": "443", "sentbyte": "300", "rcvdbyte": "x",
     "_dt": datetime(2025, 1, 1, 9, 30)},
    {"srcip": "10.0.0.1", "dstport": "22", "sentbyte": "10", "rcvdbyte": "5",
     "_dt": datetime(2025, 1, 1, 7, 0)},
    {"srcip": "10.0.0.2", "dstport": "443", "sentbyte": "5000", "rcvdbyte": "1",
     "_dt": None},
    {"dstport": "53", "sentbyte": "1", "rcvdbyte": "1", "_dt": datetime(2025, 1, 2, 0, 0)},
]


def test_aggregate_single_field_counts_and_empty_group():
    rows = _engine(LOGS).aggregate(["srcip"])
    assert [(r.key, r.count, r.total) for r in rows] == [
        (("10.0.0.1",), 3, 3),
        (("10.0.0.2",), 1, 1),
        ((EMPTY_VALUE,), 1, 1),
    ]
    assert sum(r.count for r in rows) == len(LOGS)


def test_aggregate_first_last_seen():
    first = _engine(LOGS).aggregate(["srcip"])[0]
    assert first.first == datetime(2025, 1, 1, 7, 0)
    assert first.last == datetime(2025, 1, 1, 9, 30)
    no_dates = [r for r in _engine(LOGS).aggregate(["srcip"]) if r.key == ("10.0.0.2",)][0]
    assert no_dates.first is None and no_dates.last is None


def test_aggregate_two_fields():
    rows = _engine(LOGS).aggregate(["srcip", "dstport"])
    assert (rows[0].key, rows[0].count) == (("10.0.0.1", "443"), 2)
    keys = {r.key: r.count for r in rows}
    assert keys[("10.0.0.1", "22")] == 1
    assert keys[("10.0.0.2", "443")] == 1


@pytest.mark.parametrize("metric,expected_top,expected_total", [
    ("sentbyte", ("10.0.0.2",), 5000),
    ("rcvdbyte", ("10.0.0.1",), 55),
    ("bytes", ("10.0.0.2",), 5001),
])
def test_aggregate_byte_metrics(metric, expected_top, expected_total):
    rows = _engine(LOGS).aggregate(["srcip"], metric)
    assert rows[0].key == expected_top
    assert rows[0].total == expected_total


def test_available_metrics_depend_on_columns():
    assert _engine(LOGS).available_metrics() == ["count", "sentbyte", "rcvdbyte", "bytes"]
    assert _engine([{"srcip": "1"}]).available_metrics() == ["count"]


@pytest.mark.parametrize("value,expected", [
    ("10.0.0.1", "srcip==10.0.0.1"),
    ("Virus detected and blocked", 'srcip=="Virus detected and blocked"'),
    ("a OR b", 'srcip=="a OR b"'),
    (" padded", 'srcip==" padded"'),
    ("has \"quote\" and AND", None),
    ("", None),
    (EMPTY_VALUE, None),
])
def test_make_condition(value, expected):
    assert LogEngine.make_condition("srcip", "==", value) == expected


def test_append_condition():
    assert LogEngine.append_condition("", "a==1") == "a==1"
    assert LogEngine.append_condition("  x:y ", "a==1") == "x:y AND a==1"


def test_quoted_value_with_and_round_trip():
    logs = [{"msg": "Virus detected and blocked"}, {"msg": "Virus detected"}]
    engine = _engine(logs)
    cond = LogEngine.make_condition("msg", "==", "Virus detected and blocked")
    engine.apply_filter(FilterCriteria(conditions=engine.parse_query(cond), date_start=None, date_end=None))
    assert engine.filtered_logs == [logs[0]]


def test_quoted_query_still_splits_outside_quotes():
    engine = LogEngine()
    conds = engine.parse_query('msg=="a and b" AND action==deny')
    assert [(c.field, c.operator, c.value, c.connector) for c in conds] == [
        ("msg", "eq", "a and b", "AND"),
        ("action", "eq", "deny", "AND"),
    ]


def test_export_groups_csv(tmp_path):
    engine = _engine(LOGS)
    rows = engine.aggregate(["srcip"], "sentbyte")
    out = tmp_path / "g.csv"
    engine.export_groups_csv(str(out), ["srcip"], rows, "sentbyte")
    with open(out, newline="", encoding="utf-8-sig") as f:
        data = list(csv.reader(f, delimiter=";"))
    assert data[0] == ["srcip", "registros", "sentbyte", "percentual", "primeiro", "ultimo"]
    assert data[1][:3] == ["10.0.0.2", "1", "5000"]
    assert "," in data[1][3] and "." not in data[1][3]
    assert data[2][4] == "2025-01-01 07:00:00"


def test_natural_key_orders_ips_numbers_and_text():
    values = ["10.0.0.100", "10.0.0.9", "port10", "8080", "10.0.0.10", "port2", "22", "1,5", "10.0.0.2"]
    assert sorted(values, key=natural_key) == [
        "1,5", "22", "8080", "10.0.0.2", "10.0.0.9", "10.0.0.10", "10.0.0.100", "port2", "port10",
    ]


def test_aggregate_ties_use_natural_order_and_empty_last():
    logs = [{"srcip": ip} for ip in ("10.0.0.10", "", "10.0.0.9", "10.0.0.100", "10.0.0.2")]
    rows = _engine(logs).aggregate(["srcip"])
    assert [r.key[0] for r in rows] == ["10.0.0.2", "10.0.0.9", "10.0.0.10", "10.0.0.100", EMPTY_VALUE]


@pytest.mark.parametrize("ascending,expected", [
    (True,  ["10.0.0.2", "10.0.0.9", "10.0.0.10", "", ""]),
    (False, ["10.0.0.10", "10.0.0.9", "10.0.0.2", "", ""]),
])
def test_sort_logs_natural_with_blanks_last(ascending, expected):
    logs = [{"srcip": "10.0.0.10"}, {"srcip": ""}, {"srcip": "10.0.0.2"}, {}, {"srcip": "10.0.0.9"}]
    engine = _engine(logs, ["srcip"])
    before = engine.filtered_logs
    engine.sort_logs("srcip", ascending)
    assert engine.filtered_logs is before
    assert [log.get("srcip", "") for log in engine.filtered_logs] == expected


def test_sort_logs_numeric_values():
    logs = [{"sentbyte": v} for v in ("100", "9", "1000", "25")]
    engine = _engine(logs, ["sentbyte"])
    engine.sort_logs("sentbyte", False)
    assert [log["sentbyte"] for log in engine.filtered_logs] == ["1000", "100", "25", "9"]
