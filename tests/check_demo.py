"""End-to-end acceptance of the CLI against recorded Qwen observations."""

import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBSERVATIONS = ROOT / "examples/real-observations.jsonl"


def run(arguments, expected_code):
    process = subprocess.run([sys.executable, *arguments], cwd=ROOT, text=True, capture_output=True)
    print(f"$ python {' '.join(map(str, arguments))} → {process.returncode}", flush=True)
    print((process.stdout + process.stderr).strip(), flush=True)
    if process.returncode != expected_code:
        raise RuntimeError(f"Expected exit {expected_code}, got {process.returncode}")
    return process


def verify_reports(folder, outcome):
    result = json.loads((folder / "report.json").read_text())
    observed = result["overall"]
    expected = {"pairs": 192, "baseline_correct": 81, "candidate_correct": 131,
                "improvements": 70, "regressions": 20}
    for key, value in expected.items():
        if observed[key] != value:
            raise ValueError(f"{key}: expected {value}, got {observed[key]}")
    if result["gate"]["status"] != outcome:
        raise ValueError(f"Expected gate status {outcome}")
    if sum(group["pairs"] for group in result["categories"].values()) != 192:
        raise ValueError("Categories must cover all 192 pairs")
    changes = [json.loads(line) for line in (folder / "changes.jsonl").read_text().splitlines()]
    if len(changes) != 90 or len({row["case_id"] for row in changes}) != 90:
        raise ValueError("Expected 90 distinct changed cases")
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, filename = line.split("  ", 1)
        if sha256((folder / filename).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch: {filename}")
    if result["provenance"]["source"]["raw_sha256"] != sha256(OBSERVATIONS.read_bytes()).hexdigest():
        raise ValueError("Source provenance hash mismatch")


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        run(["examples/prepare.py", OBSERVATIONS, root], 0)
        base = ["-m", "evalgate", "--baseline", root / "baseline.jsonl",
                "--candidate", root / "candidate.jsonl", "--source", root / "source.json"]
        for limit, status, code in [(15, "PASS", 0), (5, "BLOCK", 1)]:
            folder = root / status
            run([*base, "--output", folder, "--max-regression-pp", str(limit)], code)
            verify_reports(folder, status)
        invalid_path = root / "invalid.jsonl"
        invalid_path.write_text('{"case_id":"kv-001","category":"demo","correct":1}\n')
        failure = run(["-m", "evalgate", "--baseline", invalid_path,
                       "--candidate", root / "candidate.jsonl", "--output", root / "invalid"], 2)
        if "invalid.jsonl:1: correct must be a JSON boolean" not in failure.stderr:
            raise ValueError("Expected a file-and-line diagnostic on malformed data")
        if (root / "invalid").exists():
            raise ValueError("Malformed input must not produce an apparently valid report")
    print("[CONTRACT] Verified counts, all file hashes, provenance, and exit codes 0/1/2.")


if __name__ == "__main__":
    main()
