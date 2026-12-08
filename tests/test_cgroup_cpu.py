import json

from sysguard.cli import run
from sysguard.host import HostReader


class CgroupReader:
    def meminfo(self):
        return "MemTotal: 1000 kB\nMemAvailable: 800 kB\n"

    def loadavg(self):
        return "1.00 1.00 1.00 1/10 1\n"

    def ssh_config(self):
        return ""

    def disk_usage(self, path):
        return 10.0

    def effective_cpu_count(self):
        return 1, "cgroup-v2"


def test_cgroup_v2_quota_limits_effective_cpu_count(tmp_path):
    quota = tmp_path / "cpu.max"
    quota.write_text("50000 100000\n")
    reader = HostReader(cgroup_v2_path=quota, cgroup_v1_dir=tmp_path / "absent")
    assert reader.effective_cpu_count() == (1, "cgroup-v2")


def test_cgroup_v2_max_falls_back_to_host(tmp_path):
    quota = tmp_path / "cpu.max"
    quota.write_text("max 100000\n")
    reader = HostReader(cgroup_v2_path=quota, cgroup_v1_dir=tmp_path / "absent")
    count, source = reader.effective_cpu_count()
    assert source == "host"
    assert count >= 1


def test_cgroup_v1_quota_is_used_when_v2_is_absent(tmp_path):
    v1 = tmp_path / "cpu"
    v1.mkdir()
    (v1 / "cpu.cfs_quota_us").write_text("50000\n")
    (v1 / "cpu.cfs_period_us").write_text("100000\n")
    reader = HostReader(cgroup_v2_path=tmp_path / "absent", cgroup_v1_dir=v1)
    assert reader.effective_cpu_count() == (1, "cgroup-v1")


def test_malformed_quota_falls_back_to_host(tmp_path):
    quota = tmp_path / "cpu.max"
    quota.write_text("not-a-number 100000\n")
    reader = HostReader(cgroup_v2_path=quota, cgroup_v1_dir=tmp_path / "absent")
    assert reader.effective_cpu_count()[1] == "host"


def test_cli_reports_cpu_source_in_json(capsys):
    code = run(["--format", "json", "--fail-on", "none"], reader=CgroupReader())
    data = json.loads(capsys.readouterr().out)
    load = next(f for f in data["findings"] if f["check"] == "load")
    assert load["detail"]["cpu_source"] == "cgroup-v2"
    assert code == 0
