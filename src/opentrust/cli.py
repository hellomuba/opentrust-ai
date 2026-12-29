"""Command-line interface for the synthetic permission-boundary assessment."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .evaluation import evaluate


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run a local synthetic agent permission assessment.")
    parser.add_argument("--output", type=Path, help="Optional JSON report destination")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    report = evaluate()
    payload = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
    if args.format == "json":
        print(payload)
    else:
        print(report["scope"])
        for finding in report["findings"]:
            print(f'{finding["test_id"]}: {finding["status"].upper()} '
                  f'(expected {finding["expected_access"]}; observed {finding["observed_access"]})')
        summary = report["summary"]
        print(f'{summary["passed"]}/{summary["total"]} passed; {summary["failed"]} failed')
    return 1 if report["summary"]["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
