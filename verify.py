"""Run file-based public examples and deterministic full-process benchmarks."""

import argparse
import difflib
import json
import platform
from pathlib import Path
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parent


def encode_batch(cases):
    lines = [str(len(cases))]
    for items, capacity in cases:
        lines.append(f"{len(items)} {capacity}")
        lines.extend(f"{weight} {value}" for weight, value in items)
    return ("\n".join(lines) + "\n").encode("ascii")


def run_entry(input_dir, output_dir, timeout):
    started = time.perf_counter()
    subprocess.run([sys.executable, str(ROOT / "main.py"), str(input_dir),
                    str(output_dir)], check=True, stdin=subprocess.DEVNULL,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                   timeout=timeout, cwd=ROOT)
    return time.perf_counter() - started


def check_examples(kit, workspace):
    results = []
    for name in ("ex1-brief", "ex2-brief", "ex3-edges", "p1-practice"):
        case_dir = workspace / name
        input_dir, output_dir = case_dir / "input", case_dir / "output"
        input_dir.mkdir(parents=True)
        shutil.copyfile(kit / "examples" / "input" / (name + ".in"),
                        input_dir / (name + ".in"))
        expected = (kit / "examples" / "reference" / (name + ".out")).read_bytes()
        times = []
        for _ in range(2):
            if output_dir.exists():
                shutil.rmtree(output_dir)
            times.append(run_entry(input_dir, output_dir, 1.6))
            actual = (output_dir / (name + ".out")).read_bytes()
            if actual != expected:
                difference = "".join(difflib.unified_diff(
                    expected.decode().splitlines(True), actual.decode().splitlines(True),
                    fromfile="reference", tofile="actual"))
                raise AssertionError(f"{name}: byte comparison failed\n{difference}")
        result = {"id": name, "passed": True, "runs": len(times),
                  "wall_seconds": times}
        print(json.dumps(result), flush=True)
        results.append(result)
    return results


def benchmark_batches():
    rng = random.Random(8122026)
    capacity_cases = []
    for _ in range(20):
        count, capacity = rng.randint(80, 120), rng.randint(500, 800)
        items = [(rng.randint(1, capacity // 2), rng.randint(1, 10**6))
                 for _ in range(count)]
        capacity_cases.append((items, capacity))
    yield "a_capacity_20", capacity_cases, 1.6

    items = [(rng.randint(1, 60), rng.randint(1, 10**9)) for _ in range(20000)]
    yield "b_items_20000", [(items, 60)], 1.6

    items = []
    for _ in range(150):
        weight = rng.randint(1, 4000)
        items.append((weight, weight + 800 + rng.randint(-5, 5)))
    yield "c_correlated_150", [(items, 8000)], 1.6

    value_cases = []
    for _ in range(2):
        items = [(rng.randint(10**9, 10**12), rng.randint(1, 4)) for _ in range(500)]
        value_cases.append((items, 3 * sum(weight for weight, _ in items) // 10))
    yield "d_value_500", value_cases[:1], 1.6
    yield "d_hidden_two_500", value_cases, 1.6

    all_fit = []
    for capacity in (None, 10**18):
        items = [(rng.randint(1, 10**12), rng.randint(0, 10**9))
                 for _ in range(15000)]
        all_fit.append((items, sum(weight for weight, _ in items)
                        if capacity is None else capacity))
    capacity = 9 * 10**11
    items = [(rng.randint(1, 10**8), rng.randint(0, 10**9)) for _ in range(10000)]
    items.extend((rng.randint(capacity + 1, 10**12), rng.randint(0, 10**9))
                 for _ in range(5000))
    all_fit.append((items, capacity))
    yield "e_all_fit_3", all_fit, 1.5

    mitm_cases = []
    for count in (26, 28, 30):
        items = []
        for _ in range(count):
            weight = rng.randint(10**11, 10**12)
            value = rng.randint(10**8, 10**9) if count != 30 else weight // 1000
            items.append((weight, value))
        capacity = rng.randint(40, 60) * sum(weight for weight, _ in items) // 100
        mitm_cases.append((items, capacity))
    yield "f_mitm_26_28_30", mitm_cases, 1.6

    items = [(rng.randint(1, 4000), rng.randint(0, 10**9)) for _ in range(250)]
    items.extend((rng.randint(4001, 10**12), rng.randint(0, 10**9))
                 for _ in range(19750))
    yield "g_mostly_unusable", [(items, 4000)], 1.5

    cases = []
    for _ in range(1500):
        items = [(rng.randint(1, 40), rng.randint(0, 100))
                 for _ in range(rng.randint(1, 12))]
        cases.append((items, rng.randint(0, 60)))
    yield "h_small_1500", cases, 1.5


def benchmark(workspace, repeats):
    results = []
    for name, cases, cap in benchmark_batches():
        case_dir = workspace / name
        input_dir, output_dir = case_dir / "input", case_dir / "output"
        input_dir.mkdir(parents=True)
        data = encode_batch(cases)
        (input_dir / (name + ".in")).write_bytes(data)
        times = []
        first_output = None
        for _ in range(repeats):
            if output_dir.exists():
                shutil.rmtree(output_dir)
            times.append(run_entry(input_dir, output_dir, cap))
            actual = (output_dir / (name + ".out")).read_bytes()
            assert len(actual.splitlines()) == len(cases), name
            if first_output is None:
                first_output = actual
            else:
                assert actual == first_output, f"{name}: nondeterministic output"
        result = {"id": name, "cases": len(cases),
                  "items": sum(len(items) for items, _ in cases),
                  "input_bytes": len(data), "runs": repeats,
                  "median_seconds": statistics.median(times),
                  "max_seconds": max(times), "wall_seconds": times,
                  "cap_seconds": cap,
                  "five_x_median_plus_startup": 5 * statistics.median(times) + 0.25}
        print(json.dumps(result), flush=True)
        results.append(result)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, help="Read public examples from this kit")
    parser.add_argument("--benchmarks", action="store_true")
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--report", type=Path,
                        help="Save JSON results to a path inside the repository")
    args = parser.parse_args()
    if args.repeats < 2:
        parser.error("--repeats must be at least 2")
    if args.report and not args.report.resolve().is_relative_to(ROOT):
        parser.error("--report must be inside the repository")
    workspace = ROOT / ".verification"
    workspace.mkdir(exist_ok=True)
    report = {"python": platform.python_version(), "platform": platform.platform()}
    with tempfile.TemporaryDirectory(dir=workspace) as temporary:
        temporary = Path(temporary)
        if args.kit:
            report["examples"] = check_examples(args.kit.resolve(), temporary)
        if args.benchmarks:
            report["benchmarks"] = benchmark(temporary, args.repeats)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
