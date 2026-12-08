# Knapsack Blitz Solver

[![make.fun bounty](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![Entry rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/didinska21/knapsack-blitz-solver/rank.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![Entry reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/didinska21/knapsack-blitz-solver/reward.svg)](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An exact 0/1 knapsack entry for the [make.fun competition](https://make.fun/c/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313), targeting Python 3.13 with the standard library only.

`main.py` lists `/input`, reads its single `.in` file in one operation, parses with `map(int, data.split())`, and writes one optimal integer per case to the matching filename in `/output`. It creates the output directory when needed.

The solver removes items that are too heavy or have zero value, then dispatches in this order:

1. Sum the values if every remaining item fits together.
2. For at most 30 items, enumerate subsets of two halves, sort and prune the right half, then binary search for the best partner. Equal weights retain their maximum value, and `bisect_right` includes exact fills.
3. Compare `n * W` with `n * total_value`. When the smaller cost is at most 2,000,000, use the corresponding capacity or minimum-weight-by-value DP. Updates evaluate a whole list comprehension before replacing the destination slice, preserving 0/1 semantics.
4. Otherwise, merge and prune a sorted Pareto frontier after each item.

The DPs grow only their active ranges. In the capacity DP, when there are many more items than capacities, each weight retains only its best `W // weight` values: no feasible solution can use more items of that weight.

Local verification with Python 3.12.3 on Linux x86_64 passed all four public examples byte for byte, each in two fresh processes: `ex1-brief`, `ex2-brief`, `ex3-edges`, and `p1-practice`. The seeded stress test enumerated every subset for 3,200 cases with up to 20 items and found **0 mismatches**. It also checked capacity DP, value DP, meet-in-the-middle, and Pareto directly against the brute-force results, plus five larger cases with known optima to exercise dispatch boundaries.

Measured local wall times below include interpreter startup, input parsing, solving, output creation, and process exit. Each benchmark used seven fresh processes; full samples and seeds are recorded in `benchmark_results.json` and `verify.py`.

| Batch | Median | Slowest run |
| --- | ---: | ---: |
| 20 cases, N = 80–120, W = 500–800 | 0.102283 s | 0.114914 s |
| N = 20,000, W = 60 | 0.051841 s | 0.075705 s |
| N = 150, W = 8,000, values = weight + 800 ± 5 | 0.093270 s | 0.112366 s |
| N = 500, values = 1–4, weights = 10^9–10^12 | 0.056732 s | 0.057438 s |
| Two N = 500 cases of the value-DP kind | 0.088264 s | 0.089306 s |
| Three N = 15,000 cases, all usable items fit | 0.063008 s | 0.075586 s |
| Three meet-in-the-middle cases, N = 26, 28, 30 | 0.126460 s | 0.154840 s |
| N = 20,000, W = 4,000, only 250 usable items | 0.082844 s | 0.124827 s |
| 1,500 small random cases | 0.042549 s | 0.059726 s |

The competition grader runs Python 3.13. Local timings are wall measurements, not the competition's `cpu_us` score. Multiplying each median by five and adding 0.25 s gives at most 0.883 s across these batches; their published caps are 1.5–1.6 s. This is a margin estimate, not a grader measurement.

Run the solver with its competition paths:

```sh
python3 main.py
```

For local staging, optional directory arguments use the same entrypoint:

```sh
python3 main.py ./input ./output
python3 -B test_stress.py
python3 -B benchmark_dp.py
python3 -B verify.py --kit /absolute/path/to/unpacked-kit --benchmarks --repeats 7
```

`verify.py` copies each example input into a temporary input directory under `.verification/`, runs `main.py`, and compares output bytes with the kit reference. Its benchmark batches use seed 8122026; the brute-force stress test uses seed 20261208. All temporary staging stays inside this repository. The solver needs no packages or installation step.

Licensed under MIT; see `LICENSE`.
