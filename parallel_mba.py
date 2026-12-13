"""Stage 3: count pairs in complete, prepared Stage 1 shopping baskets."""

import argparse
import csv
import heapq
import json
import multiprocessing
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from mba import count_pairs, fingerprint, frequent_pairs, sha256


def partition_baskets(baskets, workers):
    """Assign each basket to the partition with the least estimated work."""
    if workers < 1:
        raise ValueError("workers must be positive")

    size = min(workers, len(baskets))
    partitions = [[] for _ in range(size)]
    # Ties go to the partition with fewer baskets, then to the smaller index.
    loads = [(0, 0, index) for index in range(size)]
    for basket in sorted(baskets, key=len, reverse=True):
        work, quantity, index = heapq.heappop(loads)
        partitions[index].append(basket)
        k = len(basket)
        work += k * (k - 1) // 2
        heapq.heappush(loads, (work, quantity + 1, index))
    return partitions


def count_pairs_parallel(baskets, workers):
    """Return the same Counter as mba.count_pairs for sorted, distinct baskets."""
    partitions = partition_baskets(baskets, workers)
    counts = Counter()
    if not partitions:
        return counts

    # One task per partition. Only the parent updates the global Counter.
    with ProcessPoolExecutor(max_workers=len(partitions)) as pool:
        pending = {pool.submit(count_pairs, part) for part in partitions}
        for future in as_completed(pending):
            pending.remove(future)
            counts.update(future.result())
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--out", type=Path, default=Path("parallel_results"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--fraction", type=float, choices=(0.25, 0.5, 0.75, 1.0), default=1.0)
    parser.add_argument("--min-support", type=float, default=0.01)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    if not 0 < args.min_support <= 1:
        parser.error("--min-support must be in (0, 1]")
    if args.out.exists():
        parser.error("choose a new --out folder to preserve existing results")

    source = args.data / "baskets.json"
    audit = json.loads((args.data / "audit.json").read_text(encoding="utf-8"))
    if sha256(source) != audit["baskets_sha256"]:
        raise ValueError("Stage 1 basket hash mismatch")
    baskets = json.loads(source.read_text(encoding="utf-8"))
    subset = baskets[:int(len(baskets) * args.fraction)]

    start = time.perf_counter()
    counts = count_pairs_parallel(subset, args.workers)
    elapsed = time.perf_counter() - start
    # Verification, global filtering and file output stay outside the kernel timer.
    digest = fingerprint(counts)
    rows = frequent_pairs(counts, len(subset), args.min_support)
    info = {
        "workers": args.workers,
        "fraction": args.fraction,
        "baskets": len(subset),
        "pair_occurrences": counts.total(),
        "distinct_observed_pairs": len(counts),
        "frequent_pairs": len(rows),
        "min_support": args.min_support,
        "result_sha256": digest,
        "count_seconds": elapsed,
    }
    args.out.mkdir(parents=True, exist_ok=False)
    with (args.out / "frequent_pairs.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["product_a", "product_b", "basket_count", "support"])
        writer.writerows(rows)
    summary = json.dumps(info, indent=2)
    (args.out / "analysis.json").write_text(summary, encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
