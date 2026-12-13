# Shopping Pattern Explorer — Stage 3, Member 1

Use Python 3.12 in the extracted folder. The only additional package needed for the two analysis scripts is pandas, which the original Stage 1 module imports.

    python -m pip install pandas==2.2.3
    python parallel_mba.py --workers 4 --out parallel_four
    python analyze.py --out sequential

Use a new output folder for each run. Both commands use the supplied Stage 1 data and export analysis.json and frequent_pairs.csv. The first command also records count_seconds for one parallel run. Use the team benchmark for repeated performance comparisons.

## How to integrate

The new file is parallel_mba.py. Add it alongside the original mba.py in the Stage 1 folder. The enclosed mba.py, analyze.py, data/baskets.json and data/audit.json are copies from the Stage 1 archive. If the team already has them, only parallel_mba.py is needed.

The parallel function accepts the same prepared baskets as mba.count_pairs. In a benchmark script, call it inside main() and guard the entry point on macOS and Windows.

    import json
    from pathlib import Path
    from parallel_mba import count_pairs_parallel

    def main():
        baskets = json.loads(Path("data/baskets.json").read_text())
        subset = baskets[:int(len(baskets) * 0.25)]
        counts = count_pairs_parallel(subset, workers=4)
        print(len(counts))

    if __name__ == "__main__":
        main()

Choose --fraction 0.25, 0.5, 0.75 or 1.0 for the same ordered prefixes as Stage 1. For example:

    python parallel_mba.py --workers 2 --fraction 0.25 --out quarter_two

The standalone analyze.py always uses the full input. For smaller inputs, use mba.count_pairs on the identical subset inside the benchmark. A pool with one worker still includes process overhead. Use the direct sequential call for the baseline.

## Full-input verification

With 40,343 baskets and 1% support, a four-worker run and the original sequential run produced 5,310,437 distinct pairs, 551 frequent pairs and identical CSV contents. The result_sha256 over the complete counts was:

    f76504a1bd0627ef5af5fcf24335b27f4e9d9d79bd6f0b273ce3823b54ad10e6

Each process builds a separate Counter. The full run can use several GB of memory. For a smaller first run, use the quarter-input example above.

## Data credit

D. Chen, Online Retail II, UCI Machine Learning Repository, 2012. https://doi.org/10.24432/C5CG6D
Licensed under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/. The team cleaned the original transactions, grouped them by worksheet and invoice, and retained sorted distinct product codes per basket. The supplied audit records the transformations.
