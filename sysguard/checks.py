"""Pure, side-effect-free health and security checks."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Finding:
    check: str
    severity: str
    message: str
    detail: dict = field(default_factory=dict)


def evaluate_memory(meminfo: dict[str, int], warn_below: float = 20.0,
                    critical_below: float = 10.0) -> Finding:
    total = meminfo.get("MemTotal")
    available = meminfo.get("MemAvailable")
    if not total or available is None:
        return Finding("memory", "unknown", "MemTotal/MemAvailable missing or invalid")
    percent = 100.0 * available / total
    if percent < critical_below:
        severity = "critical"
    elif percent < warn_below:
        severity = "warning"
    else:
        severity = "ok"
    return Finding("memory", severity, f"available memory: {percent:.1f}%",
                   {"available_percent": round(percent, 2)})


def evaluate_load(loadavg: dict, cpu_count: int, warn_factor: float = 2.0,
                  critical_factor: float = 4.0) -> Finding:
    one = loadavg.get("one")
    if one is None or not cpu_count or cpu_count <= 0:
        return Finding("load", "unknown", "load average or CPU count unavailable")
    ratio = one / cpu_count
    if ratio >= critical_factor:
        severity = "critical"
    elif ratio >= warn_factor:
        severity = "warning"
    else:
        severity = "ok"
    return Finding("load", severity, f"1m load per CPU: {ratio:.2f}",
                   {"load1_per_cpu": round(ratio, 2)})


_INSECURE_SSH = {
    "permitrootlogin": ("ssh.root_login", "yes", "PermitRootLogin allows direct root login"),
    "passwordauthentication": ("ssh.password_auth", "yes", "PasswordAuthentication allows brute-force logins"),
    "x11forwarding": ("ssh.x11_forwarding", "yes", "X11Forwarding is enabled"),
}


def check_ssh_config(text: str) -> list[Finding]:
    """Flag known-risky sshd_config directives; comments and safe values are ignored."""
    findings: list[Finding] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        key, sep, value = stripped.partition(" ")
        if not sep:
            key, _, value = stripped.partition("=")
        rule = _INSECURE_SSH.get(key.lower())
        if rule and value.strip().lower() == rule[1]:
            findings.append(Finding(rule[0], "warning", rule[2]))
    return findings


def evaluate_disk(used_percent: float, warn_at: float = 85.0,
                  critical_at: float = 95.0) -> Finding:
    if used_percent >= critical_at:
        severity = "critical"
    elif used_percent >= warn_at:
        severity = "warning"
    else:
        severity = "ok"
    return Finding("disk", severity, f"disk usage: {used_percent:.1f}%",
                   {"used_percent": round(used_percent, 2)})
