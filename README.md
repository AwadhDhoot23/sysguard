# sysguard

Read-only Linux health and security checks. No writes, no shell calls, no third-party runtime dependencies, and tests written before implementation.

## Checks

| Check | Source | Warns when |
|---|---|---|
| `memory` | `/proc/meminfo` | available memory below 20% (critical below 10%) |
| `load` | `/proc/loadavg` + CPU count | 1m load per CPU at/above 2 (critical at 4) |
| `disk` | `shutil.disk_usage` | filesystem at/above 85% (critical at 95%) |
| `ssh.*` | `/etc/ssh/sshd_config` | `PermitRootLogin yes`, `PasswordAuthentication yes`, `X11Forwarding yes` |

## Usage

```sh
git clone https://github.com/lumen482/sysguard.git
cd sysguard
python3 -m pytest -q
python3 -m sysguard --format json --fail-on none
```

`--fail-on` accepts `none`, `warning`, or `critical`. Exit code is `1` only when a finding meets the chosen threshold, so sysguard is safe in CI.

| Flag | Meaning |
|---|---|
| `--format text` / `--format json` | Human-readable output or a machine-readable report. |
| `--fail-on none` / `warning` / `critical` | Minimum severity that produces exit code `1`. |
| `--disk-path PATH` | Filesystem to measure (default `/`). |

## Development

Every behavior is added with RED → GREEN → REFACTOR: the failing test is run and observed before the implementation exists.

```sh
python3 -m pytest -q
```

The CLI accepts an injected reader, so no test touches the real host:

```python
from sysguard.cli import run
run(["--format", "json"], reader=my_fake_reader)
```

## Security notes

Config reads are bounded (1 MiB per file), regular-file-only, and use `O_NOFOLLOW`, so symlink plants and oversized files cannot turn the audit into an information leak or an OOM. Unreadable files degrade to `severity="unknown"` instead of fabricating a verdict.

The `ssh.*` checks report the effective value per scope (`global` or `Match User ...`) using last-assignment-wins semantics. They are a lint, not a replacement for `sshd -T`.

## Roadmap and known gaps

The [issue tracker](https://github.com/lumen482/sysguard/issues) documents current limitations in detail: malformed meminfo values, cgroup CPU quotas, optional systemd checks, `sshd_config` parsing, bounded symlink-safe reads, a versioned JSON contract, CLI thresholds, and a CI matrix. Issues labelled `good first issue` and `help wanted` are open to outside contributors.

Licensed under [MIT](LICENSE).
