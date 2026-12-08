"""Seeded differential checks against enumeration of every original subset."""

import json
import random

import main


def brute_force(items, capacity):
    """Walk every subset in Gray-code order, independently of solver methods."""
    weight = value = answer = previous = 0
    for mask in range(1, 1 << len(items)):
        gray = mask ^ (mask >> 1)
        changed = gray ^ previous
        item_weight, item_value = items[changed.bit_length() - 1]
        if gray & changed:
            weight += item_weight
            value += item_value
        else:
            weight -= item_weight
            value -= item_value
        if weight <= capacity and value > answer:
            answer = value
        previous = gray
    return answer


def random_case(rng, index, count):
    mode = index % 10
    items = [(rng.randint(1, 40), rng.randint(0, 100))
             for _ in range(count)]
    capacity = rng.randint(0, 100)
    if mode == 0:
        capacity = 0
    elif mode == 1:
        capacity = rng.randint(0, 20)
        items = [(capacity + rng.randint(1, 40), value) for _, value in items]
    elif mode == 2:
        capacity = sum(weight for weight, _ in items[::2])
    elif mode == 3:
        items = [(weight, 0 if rng.randrange(2) else value)
                 for weight, value in items]
    elif mode == 4:
        capacity = sum(weight for weight, _ in items)
    elif mode == 5:
        item = (rng.randint(1, 10), rng.randint(0, 100))
        items = [item] * count
    elif mode == 6:
        items = [(weight * 10**10, value * 10**7) for weight, value in items]
        capacity *= 10**10
    elif mode == 7:
        capacity = 10**18
    elif mode == 8:
        items = [(rng.choice((1, 2, 3)), rng.randint(0, 4))
                 for _ in range(count)]
        capacity = rng.randint(0, max(1, count))
    return items, capacity


def run_stress():
    rng = random.Random(20261208)
    cases = [
        ([], 0),
        ([], 9),
        ([(1, 9)], 0),
        ([(5, 11), (6, 99)], 4),
        ([(3, 5), (4, 6)], 7),
        ([(2, 0), (3, 0), (1, 0)], 4),
        ([(2, 7)] * 4, 5),
        ([(5, 50), (3, 27), (3, 27)], 6),
        ([(3, 4)], 9),
        ([(3, 10), (4, 1)], 6),
        ([(10**12, 10**9)] * 4, 10**18),
        ([(10**12, 10**9)] * 4, 2 * 10**12),
        ([(2, 5), (2, 8), (2, 8), (3, 11), (3, 7)], 5),
        ([(4, 5), (4, 9), (4, 7), (4, 9)], 8),
        ([(1, 0)] * 20, 9),
        ([(1, 1)] * 20, 10),
    ]
    for index in range(3112):
        count = rng.randint(0, 12) if index < 3040 else rng.randint(13, 16)
        cases.append(random_case(rng, index, count))
    for index in range(72):
        cases.append(random_case(rng, index, rng.randint(17, 20)))

    checks = {name: 0 for name in ("dispatch", "mitm", "capacity", "value", "pareto")}
    mismatches = []
    for index, (items, capacity) in enumerate(cases):
        expected = brute_force(items, capacity)
        usable = [(weight, value) for weight, value in items
                  if weight <= capacity and value]
        total_weight = sum(weight for weight, _ in usable)
        total_value = sum(value for _, value in usable)
        results = {
            "dispatch": main.solve_case(items, capacity),
            "mitm": main.meet_in_middle(usable, capacity),
            "pareto": main.pareto_frontier(usable, capacity),
        }
        if capacity <= 1000:
            results["capacity"] = main.capacity_dp(usable, capacity)
        if total_value <= 10000:
            results["value"] = main.value_dp(
                usable, capacity, total_weight, total_value)
        for method, actual in results.items():
            checks[method] += 1
            if actual != expected:
                mismatches.append({"case": index, "method": method,
                                   "expected": expected, "actual": actual})

    # Known optima exercise dispatches beyond the brute-force item bound.
    dispatch_cases = [
        ([(2, 3)] * 31, 31, 45),
        ([(10**10, 1)] * 31, 15 * 10**10, 15),
        ([(10**9, 10**8)] * 31, 15 * 10**9, 15 * 10**8),
        ([(2, 3)] * 30, 30, 45),
        ([(1 << bit, 1 << bit) for bit in range(30)], (1 << 29) - 1,
         (1 << 29) - 1),
    ]
    for index, (items, capacity, expected) in enumerate(dispatch_cases):
        actual = main.solve_case(items, capacity)
        if actual != expected:
            mismatches.append({"dispatch_case": index,
                               "expected": expected, "actual": actual})

    report = {"seed": 20261208, "brute_force_cases": len(cases),
              "method_checks": checks, "extra_dispatch_cases": len(dispatch_cases),
              "mismatches": len(mismatches), "failures": mismatches[:10]}
    print(json.dumps(report, indent=2))
    if mismatches:
        raise SystemExit(1)
    return report


if __name__ == "__main__":
    run_stress()
