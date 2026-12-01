"""Replay stricter validation policies from the same first-generation GUI harness."""
import argparse
import json
from pathlib import Path

from .desktop import episodes
from .experiment import SEEDS, calibrate, evaluate, improve, metrics


FLOORS = (1, 4, 8, 12)
OUTPUT = Path(__file__).resolve().parents[1] / "docs/data/promotion-floor.json"


def replay(seed):
    train, valid = episodes("diagnosis", seed), episodes("validation", seed)
    start, priorities, _ = calibrate(train, valid)
    # Hold the entire test split until all four policies have finished development.
    branches = {floor: improve(start, priorities, train, valid, min_repairs=floor) for floor in FLOORS}
    test = episodes("test", seed)
    outputs = {floor: evaluate(test, rules) for floor, (rules, _) in branches.items()}
    reference = outputs[FLOORS[0]]
    arms = {}
    for floor, (rules, log) in branches.items():
        rows = outputs[floor]
        added = sum(r["success"] and not b["success"] for r, b in zip(rows, reference))
        lost = sum(b["success"] and not r["success"] for r, b in zip(rows, reference))
        arms[str(floor)] = dict(rules=rules, trials=log["trials"], cost=log["cost"], start_id=log["start_id"],
                                heldout=metrics(rows), added=added, lost=lost)
    return dict(seed=seed, validation_size=len(valid), first_rules=start, priorities=priorities, arms=arms)


def make_report():
    return dict(floors=list(FLOORS), runs=[replay(seed) for seed in SEEDS])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report = make_report()
    payload = (json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if args.check:
        if OUTPUT.read_bytes() != payload:
            raise SystemExit("Published gate replay differs from recomputation")
    else:
        OUTPUT.write_bytes(payload)
    for floor in FLOORS:
        arms = [r["arms"][str(floor)] for r in report["runs"]]
        print(f"floor {floor:2d}: {sum(a['heldout']['successes'] for a in arms)}/"
              f"{sum(a['heldout']['episodes'] for a in arms)}; "
              f"+{sum(a['added'] for a in arms)} / -{sum(a['lost'] for a in arms)} vs floor 1")


if __name__ == "__main__":
    main()
