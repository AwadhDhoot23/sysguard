from sysguard.checks import evaluate_memory


def test_evaluate_memory_flags_critical_when_available_below_critical_threshold():
    finding = evaluate_memory({"MemTotal": 1000, "MemAvailable": 50})
    assert finding.check == "memory"
    assert finding.severity == "critical"
    assert "5.0%" in finding.message


def test_evaluate_memory_flags_warning_and_ok():
    warn = evaluate_memory({"MemTotal": 1000, "MemAvailable": 150})
    ok = evaluate_memory({"MemTotal": 1000, "MemAvailable": 500})
    assert warn.severity == "warning"
    assert ok.severity == "ok"
