# Parallel Shopping Pattern Explorer — Stage 3

ARTI503 | Group 3 | Sequential and parallel market basket analysis

The program counts unordered pairs of distinct products within complete, prepared shopping baskets and returns pairs with at least 1% global support. The original Stage 1 sequential implementation and Member 1's parallel implementation are unchanged. Member 2 adds reproducible correctness checks and documentation.

## Files

| Path | Purpose |
|---|---|
| `mba.py` | Original sequential counting, fingerprint, support filtering, and data utilities |
| `analyze.py` | Full-input sequential CLI |
| `parallel_mba.py` | Parallel partitioning, worker-local counters, parent-side merge, CLI |
| `verify_correctness.py` | Independent exact-count, basket coverage, edge-case and repeatability checks |
| `verify_prefix.py` | Quick real-input test (first 1,000 baskets, 1/2/4/8 workers) |
| `verify_full.py` | Full-input exact map comparison with optimized verification overhead |
| `data/baskets.json` | Prepared Stage 1 baskets (40,343) |
| `data/audit.json` | Data cleaning audit and input checksum |
| `evidence/` | Actual verification logs and machine-readable results |
| `RUN.md` | Original Member 1 usage and integration notes |

## Setup

Run from the repository root with Python 3.12 recommended by Member 1. Python 3.13.5 was used for the Member 2 verification environment. A full run can require several GB of RAM; start with the small suite on a memory-limited computer.

```bash
python -m pip install -r requirements.txt
```

## Run the programs

```bash
python analyze.py --out sequential
python parallel_mba.py --workers 4 --out parallel_four
python parallel_mba.py --workers 2 --fraction 0.25 --out quarter_two
```

Both full-input commands write `analysis.json` and `frequent_pairs.csv`. Compare `result_sha256` in the JSON files (complete counts before support filtering). The sequential CLI always uses the full input; do not compare its full result to a parallel subset. Use a fresh output path for every run. The one-worker pool is not the direct sequential baseline.

## Verify correctness (Member 2)

```bash
python verify_prefix.py verification_prefix.json
python verify_full.py --workers 4 --out verification_full_exact.json
# Optional extended suite (more time and memory):
python verify_correctness.py --suite small --out verification_small.json
```

The prefix and full scripts provide focused checks. The optional small suite checks five synthetic cases with requested worker counts 1, 2, 4 and 8; rejects zero workers; and checks the first 25% of the same canonical dataset twice at each worker count. The optional original full suite (`--suite full`) compares both full fingerprints. The optimized `verify_full.py` compares both complete maps directly and computes a single canonical fingerprint after equality; it filters each map independently. Every successful trial requires exact equality of the complete Counters (not just equal totals), matching frequent-pair rows, correct combinatorial totals, and no missing or extra basket occurrences in the partition audit. Empty input and worker counts larger than basket counts are handled by the original partitioner. Requested workers may exceed actual workers for small cases.

The script exits nonzero if any condition fails. It validates the prepared data hash, basket count, sorted unique item codes and pair occurrence total before testing. Use the JSON and logs as reproducibility evidence, not as performance benchmark results. `verification_partial.json` records only completed trials from the interrupted extended sweep; the incomplete sweep is not treated as a pass. Windows/macOS callers must use an `if __name__ == '__main__':` guard for multiprocessing.

## Data and attribution

D. Chen, *Online Retail II*, UCI Machine Learning Repository (2012). https://doi.org/10.24432/C5CG6D. Data licensed under CC BY 4.0: https://creativecommons.org/licenses/by/4.0/. The prepared baskets are a cleaned and grouped derivative of that dataset. The supplied audit records the changes. The raw workbook is not included in the Member 1 handoff. Project code is the team's work; no new open-source code license is assumed.

## Publishing

Create a GitHub repository named `parallel-shopping-pattern-explorer` (private until the team approves public sharing). Upload the contents of this folder, including `data/` and `evidence/`. Do not upload generated temporary analysis folders or credentials. Share the resulting URL with Member 6 and grant team access as appropriate. The repository is not yet published by this package.
