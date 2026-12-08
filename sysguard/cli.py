"""Command line entry point for sysguard."""

import argparse
import json

from .checks import Finding, check_ssh_config, evaluate_disk, evaluate_load, evaluate_memory
from .host import HostReader
from .proc import parse_loadavg, parse_meminfo
from .report import Report

_FAIL_SEVERITIES = {
    "none": set(),
    "warning": {"warning", "critical"},
    "critical": {"critical"},
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sysguard", description="Read-only Linux health and security checks")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--fail-on", choices=tuple(_FAIL_SEVERITIES), default="warning")
    parser.add_argument("--disk-path", default="/")
    parser.add_argument("--quiet", action="store_true", help="suppress stdout, keep the exit code")
    return parser


def run(argv=None, reader=None) -> int:
    args = build_parser().parse_args(argv)
    reader = reader or HostReader()
    if hasattr(reader, "effective_cpu_count"):
        cpu_count, cpu_source = reader.effective_cpu_count()
    else:
        cpu_count, cpu_source = reader.cpu_count(), "host"
    try:
        if hasattr(reader, "disk_usage_bytes"):
            total, used, free = reader.disk_usage_bytes(args.disk_path)
            percent = 100.0 * used / total if total else 0.0
            disk_finding = evaluate_disk(
                percent, path=args.disk_path, total_bytes=total,
                used_bytes=used, available_bytes=free,
            )
        else:
            disk_finding = evaluate_disk(reader.disk_usage(args.disk_path), path=args.disk_path)
    except OSError as exc:
        disk_finding = Finding("disk", "unknown", f"disk usage unavailable: {exc}",
                               {"path": args.disk_path})
    findings = [
        evaluate_memory(parse_meminfo(reader.meminfo())),
        evaluate_load(parse_loadavg(reader.loadavg()), cpu_count, cpu_source=cpu_source),
        disk_finding,
        *check_ssh_config(reader.ssh_config()),
    ]
    report = Report(findings)
    if not args.quiet:
        if args.format == "json":
            print(json.dumps(report.to_dict(), indent=2))
        else:
            for finding in report.findings:
                print(f"[{finding.severity:>8}] {finding.check}: {finding.message}")
            print(f"worst: {report.worst_severity()}")
    return 1 if report.worst_severity() in _FAIL_SEVERITIES[args.fail_on] else 0
