"""Compare exact capacity-DP update styles on the required batch shapes."""

import json
import statistics
import time

from verify import benchmark_batches


def descending_dp(items, capacity):
    best = [0] * (capacity + 1)
    for weight, value in items:
        for room in range(capacity, weight - 1, -1):
            candidate = best[room - weight] + value
            if candidate > best[room]:
                best[room] = candidate
    return best[-1]


def slice_dp(items, capacity):
    best = [0] * (capacity + 1)
    for weight, value in items:
        best[weight:] = [old if old >= previous + value else previous + value
                         for old, previous in zip(best[weight:], best)]
    return best[-1]


def active_slice_dp(items, capacity):
    best = [0]
    for weight, value in items:
        growth = min(capacity + 1 - len(best), weight)
        best.extend([best[-1]] * growth)
        best[weight:] = [old if old >= previous + value else previous + value
                         for old, previous in zip(best[weight:], best)]
    return best[-1]


def bound_equal_weights(items, capacity):
    if len(items) <= 2 * capacity:
        return items
    groups = [[] for _ in range(capacity + 1)]
    for weight, value in items:
        groups[weight].append(value)
    reduced = []
    for weight in range(1, capacity + 1):
        values = groups[weight]
        values.sort(reverse=True)
        reduced.extend((weight, value) for value in values[:capacity // weight])
    return reduced


def grouped_active_dp(items, capacity):
    return active_slice_dp(bound_equal_weights(items, capacity), capacity)


def compare():
    methods = (descending_dp, slice_dp, active_slice_dp, grouped_active_dp)
    for name, cases, _ in benchmark_batches():
        if name not in ("a_capacity_20", "b_items_20000", "c_correlated_150",
                        "g_mostly_unusable"):
            continue
        prepared = [([(weight, value) for weight, value in items
                      if weight <= capacity and value], capacity)
                    for items, capacity in cases]
        expected = [descending_dp(items, capacity) for items, capacity in prepared]
        times = {}
        for method in methods:
            elapsed = []
            for _ in range(5):
                started = time.perf_counter()
                actual = [method(items, capacity) for items, capacity in prepared]
                elapsed.append(time.perf_counter() - started)
                assert actual == expected, (name, method.__name__)
            times[method.__name__] = statistics.median(elapsed)
        print(json.dumps({"batch": name, "median_solver_seconds": times}), flush=True)


if __name__ == "__main__":
    compare()
