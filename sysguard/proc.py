"""Parsers for read-only Linux proc files."""


def parse_meminfo(text: str) -> dict[str, int]:
    """Return integer-valued /proc/meminfo fields, skipping malformed lines."""
    fields: dict[str, int] = {}
    for line in text.splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            continue
        parts = value.split()
        if not parts:
            continue
        try:
            number = int(parts[0])
        except ValueError:
            continue
        if number < 0:
            continue
        fields[key.strip()] = number
    return fields


def parse_loadavg(text: str) -> dict[str, float | int]:
    """Parse /proc/loadavg into 1/5/15 minute averages and process counts."""
    parts = text.split()
    if len(parts) < 5:
        return {}
    try:
        runnable, total = (int(p) for p in parts[3].split("/"))
        return {
            "one": float(parts[0]), "five": float(parts[1]), "fifteen": float(parts[2]),
            "runnable": runnable, "total": total, "last_pid": int(parts[4]),
        }
    except (ValueError, TypeError):
        return {}
