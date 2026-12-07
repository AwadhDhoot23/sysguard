"""Read-only access to the host. No writes, no shell execution."""

import os
import shutil
import stat
from pathlib import Path

MAX_FILE_BYTES = 1024 * 1024


class HostReader:
    def __init__(self, meminfo_path="/proc/meminfo", loadavg_path="/proc/loadavg",
                 ssh_path="/etc/ssh/sshd_config"):
        self.meminfo_path = Path(meminfo_path)
        self.loadavg_path = Path(loadavg_path)
        self.ssh_path = Path(ssh_path)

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

    def ssh_config(self) -> str:
        return self._read(self.ssh_path)

    def cpu_count(self) -> int:
        return os.cpu_count() or 1

    def disk_usage(self, path: str) -> float:
        usage = shutil.disk_usage(path)
        if not usage.total:
            return 0.0
        return 100.0 * usage.used / usage.total
