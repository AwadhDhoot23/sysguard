from sysguard.checks import evaluate_memory
from sysguard.proc import parse_meminfo


def test_negative_meminfo_values_are_discarded():
    data = parse_meminfo("MemTotal: 1000 kB\nMemAvailable: -5 kB\n")
    assert "MemAvailable" not in data
    assert data["MemTotal"] == 1000


def test_negative_mem_total_is_discarded():
    assert parse_meminfo("MemTotal: -1000 kB\n") == {}


def test_available_greater_than_total_is_unknown_not_ok():
    finding = evaluate_memory({"MemTotal": 1000, "MemAvailable": 5000})
    assert finding.severity == "unknown"
    assert "invalid" in finding.message.lower()


def test_percentage_is_clamped_to_one_hundred():
    finding = evaluate_memory({"MemTotal": 1000, "MemAvailable": 1000})
    assert finding.detail["available_percent"] == 100.0
