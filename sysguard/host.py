"""Read-only access to the host. No writes, no shell execution."""

import glob
import math
import os
import shutil
import stat
import subprocess
from pathlib import Path
from typing import Callable, Any

MAX_FILE_BYTES = 1024 * 1024


class SystemdUnavailable(Exception):
    """Raised when failed units cannot be read (no systemd, timeout, permission)."""


def parse_failed_units(text: str) -> list[dict[str, str]]:
    """Turn `systemctl --failed --no-legend --plain` output into unit records."""
    units: list[dict[str, str]] = []
    for line in text.splitlines():
        tokens = line.split()
        if tokens and tokens[0] in ("●", "*"):
            tokens = tokens[1:]
        if len(tokens) < 4:
            continue
        failed_positions = [i for i in range(1, min(4, len(tokens))) if tokens[i] == "failed"]
        if not failed_positions:
            continue
        failed_at = max(failed_positions)
        units.append({
            "unit": tokens[0],
            "description": " ".join(tokens[failed_at + 1:]),
        })
    return units


def run_systemctl_failed(runner: Callable[[list[str]], Any] | None = None) -> list[dict[str, str]]:
    """Read failed units with a bounded, shell-free subprocess. Never mutates services."""
    if runner is None:
        def runner(cmd):
            return subprocess.run(cmd, shell=False, timeout=5, capture_output=True, text=True)
    try:
        result = runner(["systemctl", "--failed", "--no-legend", "--plain"])
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemdUnavailable(str(exc)) from exc
    if result.returncode != 0 and not result.stdout:
        raise SystemdUnavailable((result.stderr or "systemctl failed").strip())
    return parse_failed_units(result.stdout)


class HostReader:
    def __init__(self, meminfo_path="/proc/meminfo", loadavg_path="/proc/loadavg",
                 ssh_path="/etc/ssh/sshd_config", cgroup_v2_path="/sys/fs/cgroup/cpu.max",
                 cgroup_v1_dir="/sys/fs/cgroup/cpu"):
        self.meminfo_path = Path(meminfo_path)
        self.loadavg_path = Path(loadavg_path)
        self.ssh_path = Path(ssh_path)
        self.cgroup_v2_path = Path(cgroup_v2_path)
        self.cgroup_v1_dir = Path(cgroup_v1_dir)

    def _read(self, path: Path) -> str:
        """Read a bounded, regular file without following symlinks. Fail closed."""
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
        try:
            fd = os.open(path, flags)
        except OSError:
            return ""
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                return ""
            chunks: list[bytes] = []
            remaining = MAX_FILE_BYTES
            while remaining > 0:
                chunk = os.read(fd, min(65536, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            return b"".join(chunks).decode("utf-8", errors="replace")
        except OSError:
            return ""
        finally:
            os.close(fd)

    def meminfo(self) -> str:
        return self._read(self.meminfo_path)

    def loadavg(self) -> str:
        return self._read(self.loadavg_path)

    def ssh_config_sourced(self) -> str:
        """Return config lines tagged with `# source: PATH`, in sshd processing order."""
        main = self._read(self.ssh_path)
        if not main:
            return ""
        pieces = [f"# source: {self.ssh_path}"]
        for line in main.splitlines():
            stripped = line.strip()
            parts = stripped.split(None, 1)
            if not stripped.startswith("#") and len(parts) == 2 and parts[0].lower() == "include":
                pattern = parts[1].split("#", 1)[0].strip()
                if pattern:
                    path = Path(pattern)
                    if not path.is_absolute():
                        path = self.ssh_path.parent / path
                    for candidate in sorted(glob.glob(str(path))):
                        content = self._read(Path(candidate))
                        if content:
                            pieces.append(f"# source: {candidate}")
                            pieces.append(content.rstrip("\n"))
                continue
            pieces.append(line)
        return "\n".join(pieces)

    def ssh_config(self) -> str:
        return self.ssh_config_sourced()

    def failed_units(self, runner=None) -> list[dict[str, str]]:
        return run_systemctl_failed(runner)

    def cpu_count(self) -> int:
        return os.cpu_count() or 1

    def effective_cpu_count(self) -> tuple[int, str]:
        """Return (effective CPUs, source), honouring cgroup v2/v1 CPU quotas."""
        host = self.cpu_count()
        v2 = self._read(self.cgroup_v2_path).split()
        if len(v2) == 2:
            quota = self._quota_to_cpus(v2[0], v2[1])
            if quota is not None:
                return max(1, min(host, quota)), "cgroup-v2"
        quota_text = self._read(self.cgroup_v1_dir / "cpu.cfs_quota_us").strip()
        period_text = self._read(self.cgroup_v1_dir / "cpu.cfs_period_us").strip()
        if quota_text and period_text:
            quota = self._quota_to_cpus(quota_text, period_text)
            if quota is not None:
                return max(1, min(host, quota)), "cgroup-v1"
        return host, "host"

    @staticmethod
    def _quota_to_cpus(quota_text: str, period_text: str) -> int | None:
        if quota_text == "max":
            return None
        try:
            quota, period = int(quota_text), int(period_text)
        except ValueError:
            return None
        if quota <= 0 or period <= 0:
            return None
        return math.ceil(quota / period)

    def disk_usage(self, path: str) -> float:
        usage = shutil.disk_usage(path)
        if not usage.total:
            return 0.0
        return 100.0 * usage.used / usage.total

    def disk_usage_bytes(self, path: str) -> tuple[int, int, int]:
        usage = shutil.disk_usage(path)
        return usage.total, usage.used, usage.free
