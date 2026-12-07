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
