"""A failed sshd_config read must be unknown, never an all-clear (issue #16)."""

import json
from pathlib import Path

from sysguard.cli import run
from sysguard.host import HostReader


class _BaseReader:
    def ssh_config(self):
        return ""


class FailedReadReader(_BaseReader):
    """An injected reader that explicitly reports a failed config read."""

    ssh_path = "/etc/ssh/sshd_config"

    def ssh_config_read(self):
        return "", False


def _ssh_findings(capsys, reader):
    code = run(["--format", "json", "--fail-on", "none", "--only", "ssh"], reader=reader)
    assert code == 0
    return json.loads(capsys.readouterr().out)["findings"]


def test_reader_reporting_failed_read_yields_unknown_with_path(capsys):
    findings = _ssh_findings(capsys, FailedReadReader())

    assert len(findings) == 1
    finding = findings[0]
    assert finding["check"] == "ssh"
    assert finding["severity"] == "unknown"
    assert "sshd_config" in finding["message"]
    assert finding["detail"]["path"] == FailedReadReader.ssh_path


def test_missing_config_file_yields_unknown(tmp_path, capsys):
    reader = HostReader(ssh_path=tmp_path / "missing")

    findings = _ssh_findings(capsys, reader)

    assert [f["severity"] for f in findings] == ["unknown"]
    assert findings[0]["check"] == "ssh"
    assert findings[0]["detail"]["path"] == str(tmp_path / "missing")


def test_symlinked_config_file_yields_unknown(tmp_path, capsys):
    target = tmp_path / "real.conf"
    target.write_text("PermitRootLogin no\n", encoding="utf-8")
    linked = tmp_path / "sshd_config"
    linked.symlink_to(target)

    findings = _ssh_findings(capsys, HostReader(ssh_path=linked))

    assert [f["severity"] for f in findings] == ["unknown"]


def test_config_directory_yields_unknown(tmp_path, capsys):
    findings = _ssh_findings(capsys, HostReader(ssh_path=tmp_path))

    assert [f["severity"] for f in findings] == ["unknown"]


def test_readable_empty_config_yields_no_findings(tmp_path, capsys):
    config = tmp_path / "sshd_config"
    config.write_text("", encoding="utf-8")

    assert _ssh_findings(capsys, HostReader(ssh_path=config)) == []


def test_injected_reader_without_status_keeps_old_behavior(capsys):
    """Third-party readers that only implement ssh_config() are not broken."""
    assert _ssh_findings(capsys, _BaseReader()) == []
