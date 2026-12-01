"""Recompute published Full scores from Appendix B.1, Table 4 (arXiv v1)."""
import csv
from decimal import Decimal
from pathlib import Path


SIZES = {"search": 80, "validation": 80, "test": 201}
INPUT = Path(__file__).with_name("appendix_b.csv")


def weighted_full(row, harness):
    total = sum(size * Decimal(row[f"{harness}_{name}"]) for name, size in SIZES.items())
    return total / sum(SIZES.values())


def main():
    maximum_error = Decimal(0)
    with INPUT.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            for harness in ("seed", "selected"):
                full = weighted_full(row, harness)
                published = Decimal(row[f"{harness}_full"])
                error = abs(full - published)
                maximum_error = max(maximum_error, error)
                print(f"{row['backbone']:23s} {harness:8s}  weighted {full:.4f}  published {published:.2f}")
    print(f"Maximum absolute difference: {maximum_error:.5f} percentage points")
    # Rounded inputs and rounded outputs can each contribute half a hundredth.
    if maximum_error > Decimal("0.01"):
        raise SystemExit("At least one Full score falls outside two-decimal rounding tolerance.")


if __name__ == "__main__":
    main()
