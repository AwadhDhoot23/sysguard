import json

from sysguard.cli import run


class BrokenDiskReader:
    def meminfo(self):
        return "MemTotal: 1000 kB\nMemAvailable: 800 kB\n"

    def loadavg(self):
        return "1.00 1.00 1.00 1/10 1\n"

    def ssh_config(self):
        return ""

    def cpu_count(self):
        return 4

    def disk_usage(self, path):
        raise OSError(f"cannot stat {path}")


def test_unmountable_disk_path_degrades_to_unknown(capsys):
    code = run(["--format", "json", "--fail-on", "critical"], reader=BrokenDiskReader())
    data = json.loads(capsys.readouterr().out)
    disk = next(f for f in data["findings"] if f["check"] == "disk")
    assert disk["severity"] == "unknown"
    assert "cannot stat" in disk["message"]
    assert code == 0
