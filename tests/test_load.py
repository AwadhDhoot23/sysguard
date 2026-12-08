from sysguard.proc import parse_loadavg
from sysguard.checks import evaluate_load


def test_parse_loadavg_reads_averages_and_process_counts():
    assert parse_loadavg("2.50 1.20 0.80 3/250 12345\n") == {
        "one": 2.5, "five": 1.2, "fifteen": 0.8,
        "runnable": 3, "total": 250, "last_pid": 12345,
    }


def test_evaluate_load_flags_critical_above_four_times_cpu_count():
    finding = evaluate_load({"one": 9.0}, cpu_count=2)
    assert finding.check == "load"
    assert finding.severity == "critical"


def test_evaluate_load_is_ok_for_normal_load():
    assert evaluate_load({"one": 1.0}, cpu_count=4).severity == "ok"


def test_evaluate_load_reports_rounded_trends_per_effective_cpu():
    finding = evaluate_load({"one": 1.0, "five": 9.87, "fifteen": 12.34},
                            cpu_count=4, cpu_source="cgroup-v2")
    assert finding.detail == {
        "load1_per_cpu": 0.25,
        "cpu_source": "cgroup-v2",
        "load5_per_cpu": 2.47,
        "load15_per_cpu": 3.08,
    }


def test_evaluate_load_uses_only_one_minute_average_for_severity():
    for one, trend, expected in [(1.0, 40.0, "ok"), (8.0, 0.0, "warning"),
                                 (16.0, 0.0, "critical")]:
        finding = evaluate_load({"one": one, "five": trend, "fifteen": trend}, cpu_count=4)
        assert finding.severity == expected


def test_evaluate_load_omits_unavailable_trends():
    for averages, expected_trends in [
        ({"one": 1.0}, {}),
        ({"one": 1.0, "five": 0.0}, {"load5_per_cpu": 0.0}),
        ({"one": 1.0, "fifteen": 3.0}, {"load15_per_cpu": 0.75}),
    ]:
        finding = evaluate_load(averages, cpu_count=4)
        assert finding.detail == {
            "load1_per_cpu": 0.25, "cpu_source": "host", **expected_trends,
        }
