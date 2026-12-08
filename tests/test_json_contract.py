import json

from sysguard.cli import run
from sysguard.report import Report


class WarningReader:
    def meminfo(self):
        return "MemTotal: 1000 kB\nMemAvailable: 500 kB\n"

    def loadavg(self):
        return "1.00 1.00 1.00 1/10 1\n"

    def ssh_config(self):
        return "PermitRootLogin yes\n"

    def disk_usage(self, path):
        return 10.0

    def cpu_count(self):
        return 4


def test_json_has_schema_version(capsys):
    run(["--format", "json", "--fail-on", "none"], reader=WarningReader())
    data = json.loads(capsys.readouterr().out)
    assert data["schema_version"] == 1
    assert "findings" in data and "summary" in data


def test_quiet_mode_suppresses_output_but_keeps_exit_code(capsys):
    code = run(["--format", "json", "--quiet", "--fail-on", "warning"], reader=WarningReader())
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""
    assert code == 1


def test_report_dict_is_stable_across_instances():
    first = Report([]).to_dict()
    second = Report([]).to_dict()
    assert first == second


def test_json_serializes_load_trends(capsys):
    run(["--format", "json", "--fail-on", "none"], reader=WarningReader())
    data = json.loads(capsys.readouterr().out)
    load = next(finding for finding in data["findings"] if finding["check"] == "load")
    assert data["schema_version"] == 1
    assert load["detail"]["load5_per_cpu"] == 0.25
    assert load["detail"]["load15_per_cpu"] == 0.25
