import json

from sysguard.cli import run


class _Base:
    def meminfo(self):
        return "MemTotal: 1000 kB\nMemAvailable: 800 kB\n"

    def loadavg(self):
        return "1.00 1.00 1.00 1/10 1\n"

    def ssh_config(self):
        return ""

    def cpu_count(self):
        return 4


class DetailedDiskReader(_Base):
    def disk_usage(self, path):
        return 50.0

    def disk_usage_bytes(self, path):
        assert path == "/data"
        return 1000, 500, 500


class BrokenDiskReader(_Base):
    def disk_usage(self, path):
        raise OSError("no such mount")


def test_disk_detail_includes_path_and_byte_totals(capsys):
    code = run(["--format", "json", "--fail-on", "none", "--disk-path", "/data"],
               reader=DetailedDiskReader())
    data = json.loads(capsys.readouterr().out)
    disk = next(f for f in data["findings"] if f["check"] == "disk")
    assert disk["detail"] == {
        "used_percent": 50.0,
        "path": "/data",
        "total_bytes": 1000,
        "used_bytes": 500,
        "available_bytes": 500,
    }
    assert code == 0


def test_unknown_disk_finding_still_names_the_path(capsys):
    run(["--format", "json", "--fail-on", "none", "--disk-path", "/data"],
        reader=BrokenDiskReader())
    data = json.loads(capsys.readouterr().out)
    disk = next(f for f in data["findings"] if f["check"] == "disk")
    assert disk["severity"] == "unknown"
    assert disk["detail"] == {"path": "/data"}
