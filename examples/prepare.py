"""Derive two binary scorecards from the recorded Qwen retrieval experiment."""

import argparse
import json
import re
import unicodedata
from hashlib import sha256
from pathlib import Path

SOURCE = "https://gitverse.ru/MilkaDVP/small-llm-research-lab/commit/16322eff87939033c9b1b5b3d513d6d127837928"
CONDITIONS = {"distinct_middle": "baseline.jsonl", "shared_middle": "candidate.jsonl"}


def normalize(answer):
    return unicodedata.normalize("NFKC", answer).strip().strip(" \t\r\n\"`'«»“”‘’.,:!?")


def prepare(raw_path, output):
    raw = raw_path.read_bytes()
    groups = {name: {} for name in CONDITIONS}
    for line in raw.decode("utf-8").splitlines():
        row = json.loads(line)
        group = groups[row["condition"]]
        key = row["case_id"]
        if key in group:
            raise ValueError(f"Duplicate observation for {key} in {row['condition']}")
        code = normalize(row["answer"])
        target = row["target_key"]
        group[key] = {
            "case_id": key,
            "category": "Есть повторяющиеся цифры" if len(set(target)) < len(target) else "Все цифры разные",
            "correct": bool(re.fullmatch(r"[0-9]{5}", code) and code == row["expected"]),
            "expected": row["expected"],
            "answer": row["answer"],
        }
    output.mkdir(parents=True, exist_ok=True)
    for condition, name in CONDITIONS.items():
        rows = groups[condition]
        with (output / name).open("w", encoding="utf-8") as destination:
            for key in sorted(rows):
                destination.write(json.dumps(rows[key], ensure_ascii=False) + "\n")
    provenance = {
        "study_commit": SOURCE,
        "raw_filename": raw_path.name,
        "raw_sha256": sha256(raw).hexdigest(),
        "baseline_condition": "distinct_middle",
        "candidate_condition": "shared_middle",
        "scoring": "exact five-digit code after NFKC and wrapper trimming",
    }
    (output / "source.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.observations, args.output)
