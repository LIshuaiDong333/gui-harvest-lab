import argparse
import json
from pathlib import Path

from .experiment import SEEDS, run


def main():
    parser = argparse.ArgumentParser(description="Run the paired GUI harness experiment")
    parser.add_argument("--output", type=Path, default=Path("docs/data/report.json"))
    parser.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    parser.add_argument("--check", action="store_true",
                        help="Recompute and compare bytes with --output without writing it")
    args = parser.parse_args()
    report = run(args.seeds)
    payload = (json.dumps(report, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")) + "\n").encode("utf-8")
    if args.check:
        if not args.output.is_file() or args.output.read_bytes() != payload:
            parser.exit(1, "Report differs from the recomputed experiment.\n")
        print("Verified report byte-for-byte.")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(payload)
    for row in report["summary"]:
        print(f'{row["arm"]:18} {row["successes"]}/{row["episodes"]}  {row["success_rate"]:.1%}')


if __name__ == "__main__":
    main()
