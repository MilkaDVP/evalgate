"""Command-line entry point for EvalGate."""

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

from .core import InputError, compare, load
from .render import publish


def percent(value):
    try:
        threshold = Fraction(value)
        if not 0 <= threshold <= 100:
            raise ValueError
        return threshold
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("expected a number from 0 to 100") from error


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare two binary scorecards on matching case IDs.")
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--max-drop-pp", type=percent, default=Fraction(2))
    parser.add_argument("--max-regression-pp", type=percent, default=Fraction(15))
    parser.add_argument("--source", type=Path, help="Optional JSON object describing data provenance")
    parser.add_argument("--commit", help="Source code commit for this run")
    parser.add_argument("--run-url", help="URL of the workflow run that generated the report")
    args = parser.parse_args(argv)
    try:
        baseline, base_hash = load(args.baseline)
        candidate, candidate_hash = load(args.candidate)
        result = compare(baseline, candidate, args.max_drop_pp, args.max_regression_pp)
        source = json.loads(args.source.read_text(encoding="utf-8")) if args.source else {}
        if not isinstance(source, dict):
            raise InputError("--source must contain a JSON object")
        result["provenance"] = {
            "baseline": {"file": args.baseline.name, "sha256": base_hash},
            "candidate": {"file": args.candidate.name, "sha256": candidate_hash},
            "source": source, "commit": args.commit, "run_url": args.run_url,
        }
        publish(args.output, result)
    except (InputError, OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"[INPUT/OUTPUT ERROR] {error}", file=sys.stderr)
        return 2
    total = result["overall"]
    print(f"[PAIRS] {total['pairs']} · delta {total['delta_pp']:+.3f} pp · "
          f"{total['improvements']} improved · {total['regressions']} regressed")
    print(f"[GATE] {result['gate']['status']} · report: {args.output / 'index.html'}")
    for violation in result["gate"]["violations"]:
        print(f"[GATE] {violation}", file=sys.stderr)
    return int(result["gate"]["status"] == "BLOCK")


if __name__ == "__main__":
    sys.exit(main())
