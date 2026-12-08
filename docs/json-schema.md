# JSON contract (schema version 1)

`python3 -m sysguard --format json` emits one object with three top-level keys. `schema_version` is `1`; it changes only on a breaking contract change. New checks may add new `check` values without a version bump, but existing field names and severity strings are stable.

Example, generated on a healthy host (the disk percentage and messages vary by host):

```json
{
  "schema_version": 1,
  "summary": {
    "worst": "warning",
    "counts": { "ok": 3, "unknown": 0, "warning": 2, "critical": 0 }
  },
  "findings": [
    {
      "check": "ssh.root_login",
      "severity": "warning",
      "message": "PermitRootLogin allows direct root login",
      "detail": { "scope": "global" }
    },
    {
      "check": "load",
      "severity": "ok",
      "message": "1m load per CPU: 0.14",
      "detail": { "load1_per_cpu": 0.14, "cpu_source": "host", "load5_per_cpu": 0.18, "load15_per_cpu": 0.21 }
    }
  ]
}
```

## Fields

- `summary.worst`: highest severity present, one of `ok`, `unknown`, `warning`, `critical`.
- `summary.counts`: number of findings per severity; all four keys are always present.
- `findings[]`: sorted by severity (`critical` first), then by `check` name.
- `findings[].check`: stable identifier such as `memory`, `load`, `disk`, `ssh.root_login`, `ssh.kbd_interactive_auth`, `systemd.failed`.
- `findings[].severity`: one of the four values above. `unknown` means the check could not obtain trustworthy data — it is never a pass and never a failure.
- `findings[].detail`: check-specific numbers and context. `cpu_source` is `host`, `cgroup-v1`, or `cgroup-v2`; `scope` is `global` or a `Match ...` block from `sshd_config`. SSH findings carry `detail.source` (the file that supplied the winning directive), and an unreadable main config yields `check="ssh"`, `severity="unknown"`, and `detail.path` when the reader exposes the path. Disk findings always carry `path`; when the reader can supply byte totals they also carry `total_bytes`, `used_bytes`, and `available_bytes` alongside the stable `used_percent` field. `systemd.failed` findings carry `unit` and `description`, plus `load`, `active`, and `sub` when the reader supplies the LOAD/ACTIVE/SUB columns from `systemctl --failed` (readers that omit them simply lack the extra keys). These fields were added under schema version 1 because nothing was removed or renamed.

- Load findings include `load1_per_cpu` and, when available, `load5_per_cpu` and `load15_per_cpu`. Each ratio uses the effective CPU count and is rounded to two decimal places. Missing trend averages are omitted individually. Severity uses the unrounded one-minute ratio.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | No finding reached the `--fail-on` threshold. |
| `1` | At least one finding reached the `--fail-on` threshold. |
| `2` | Usage error (invalid flag or value), emitted by `argparse`. |

`--fail-on` accepts `none` (never exit 1), `warning` (default), and `critical`. `--quiet` suppresses all stdout while preserving the exit code, for CI jobs that only need the status.
