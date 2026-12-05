"""Read paired scorecards and compute transparent, case-level changes."""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path


class InputError(ValueError):
    """The input cannot be compared safely."""


@dataclass(frozen=True)
class Result:
    case_id: str
    category: str
    correct: bool
    answer: str | None = None
    expected: str | None = None


def load(path: Path):
    try:
        raw = path.read_bytes()
        lines = raw.decode("utf-8").split("\n")
    except (OSError, UnicodeError) as error:
        raise InputError(f"{path}: {error}") from error
    records = {}
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        location = f"{path}:{number}"
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise InputError(f"{location}: invalid JSON ({error.msg})") from error
        if not isinstance(row, dict):
            raise InputError(f"{location}: expected a JSON object")
        for field in ("case_id", "category"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise InputError(f"{location}: {field} must be a non-empty string")
        if type(row.get("correct")) is not bool:
            raise InputError(f"{location}: correct must be a JSON boolean")
        for field in ("answer", "expected"):
            if field in row and not isinstance(row[field], str):
                raise InputError(f"{location}: optional {field} must be a string")
        result = Result(row["case_id"], row["category"], row["correct"],
                        row.get("answer"), row.get("expected"))
        if result.case_id in records:
            raise InputError(f"{location}: duplicate case_id {result.case_id!r}")
        records[result.case_id] = result
    if not records:
        raise InputError(f"{path}: no scored cases")
    return records, sha256(raw).hexdigest()


def exact_p(improvements: int, regressions: int) -> float:
    """Two-sided exact McNemar p-value on discordant pairs."""
    discordant = improvements + regressions
    tail = term = 1
    for k in range(1, min(improvements, regressions) + 1):
        term = term * (discordant - k + 1) // k
        tail += term
    return float(min(Fraction(1), Fraction(2 * tail, 2 ** discordant)))


def summarize(pairs):
    size = len(pairs)
    baseline = sum(left.correct for left, _ in pairs)
    candidate = sum(right.correct for _, right in pairs)
    improvements = sum(not left.correct and right.correct for left, right in pairs)
    regressions = sum(left.correct and not right.correct for left, right in pairs)
    return {
        "pairs": size,
        "baseline_correct": baseline,
        "candidate_correct": candidate,
        "improvements": improvements,
        "regressions": regressions,
        "stable_passes": baseline - regressions,
        "stable_failures": size - baseline - improvements,
        "delta_pp": float(Fraction((candidate - baseline) * 100, size)),
        "regression_rate_pp": float(Fraction(regressions * 100, size)),
        "mcnemar_exact_p": exact_p(improvements, regressions),
    }


def compare(baseline, candidate, max_drop_pp: Fraction, max_regression_pp: Fraction):
    if missing := baseline.keys() - candidate.keys():
        raise InputError(f"candidate is missing {len(missing)} cases: {', '.join(sorted(missing)[:5])}")
    if extra := candidate.keys() - baseline.keys():
        raise InputError(f"candidate has {len(extra)} unexpected cases: {', '.join(sorted(extra)[:5])}")
    if not baseline:
        raise InputError("no paired cases")
    pairs = []
    categories = defaultdict(list)
    changes = []
    for case_id in sorted(baseline):
        left, right = baseline[case_id], candidate[case_id]
        if left.category != right.category:
            raise InputError(f"{case_id}: categories differ")
        if left.expected != right.expected:
            raise InputError(f"{case_id}: expected answers differ")
        pair = (left, right)
        pairs.append(pair)
        categories[left.category].append(pair)
        if left.correct != right.correct:
            changes.append({
                "case_id": case_id, "category": left.category,
                "change": "improvement" if right.correct else "regression",
                "baseline_answer": left.answer, "candidate_answer": right.answer,
                "expected": left.expected,
            })
    total = summarize(pairs)
    size = total["pairs"]
    drop = Fraction((total["baseline_correct"] - total["candidate_correct"]) * 100, size)
    regression_rate = Fraction(total["regressions"] * 100, size)
    violations = []
    if drop > max_drop_pp:
        violations.append(f"accuracy drop {float(drop):.3f} pp exceeds {float(max_drop_pp):.3f} pp")
    if regression_rate > max_regression_pp:
        violations.append(
            f"regression rate {float(regression_rate):.3f} pp exceeds {float(max_regression_pp):.3f} pp"
        )
    return {
        "overall": total,
        "categories": {name: summarize(group) for name, group in sorted(categories.items())},
        "gate": {
            "status": "BLOCK" if violations else "PASS",
            "max_drop_pp": float(max_drop_pp),
            "max_regression_pp": float(max_regression_pp),
            "violations": violations,
        },
        "changes": changes,
    }
