"""Compare behavior across Chromium runs while allowing renderer-dependent pixels."""
import argparse
import json
from pathlib import Path

PUBLISHED = Path(__file__).resolve().parents[1] / "docs/browser-exhibit/frames/evidence.json"


def behavior(report):
    fields = ("upstream_commit", "suite_sha256", "evidence_tasks", "utility_gate",
              "behavior_gate", "promoted", "summary")
    result = {key: report[key] for key in fields}
    fields = ("split", "harness", "record", "repeat", "fixture", "steps", "passed")
    result["trials"] = [{key: trial[key] for key in fields} for trial in report["trials"]]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    expected = behavior(json.loads(PUBLISHED.read_text(encoding="utf-8")))
    observed = behavior(json.loads(args.evidence.read_text(encoding="utf-8")))
    for field in expected:
        if expected[field] != observed[field]:
            raise SystemExit(f"Browser replay differs from published evidence in {field}.")
    print(f"Verified {len(observed['trials'])} browser trials. Held-out scores: {observed['summary']['test']}")
