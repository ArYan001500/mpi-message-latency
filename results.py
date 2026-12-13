"""Recompute the reported statistics from the archived trials."""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import median
import sys


def main():
    groups = defaultdict(list)
    data = Path(__file__).with_name("data") / "trials.csv"
    trials = Path(sys.argv[1]) if len(sys.argv) > 1 else data
    with trials.open() as fp:
        for row in csv.DictReader(fp):
            p, size = int(row["ranks"]), int(row["bytes"])
            assert int(row["count"]) == 64 and float(row["seconds"]) > 0
            groups[p, size].append((int(row["trial"]), 1e6 * float(row["seconds"]) / 64))
    sizes = [1, 256, 512] + [2**k for k in range(10, 19)]
    assert len(groups) == 4 * len(sizes)
    print("bytes ping_pong_one_way_us ring4_us ring8_us ring16_us")
    for size in sizes:
        medians = []
        for p in (2, 4, 8, 16):
            samples = groups[p, size]
            assert sorted(i for i, _ in samples) == [1, 2, 3]
            cycle = median(value for _, value in samples)
            medians.append(cycle / 2 if p == 2 else cycle)
        print(size, *(f"{value:.3f}" for value in medians))


if __name__ == "__main__":
    main()
