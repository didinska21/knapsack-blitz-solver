"""Exact adaptive 0/1 knapsack, using only the Python standard library."""

from bisect import bisect_right
import os
import sys


DP_LIMIT = 2_000_000


def capacity_dp(items, capacity):
    """Best value at each capacity, using a snapshot for every 0/1 update."""
    if len(items) > 2 * capacity:
        groups = [[] for _ in range(capacity + 1)]
        for weight, value in items:
            groups[weight].append(value)
        items = []
        for weight in range(1, capacity + 1):
            values = groups[weight]
            values.sort(reverse=True)
            # At most capacity // weight items of this weight can be selected.
            items.extend((weight, value) for value in values[:capacity // weight])

    best = [0]
    for weight, value in items:
        growth = min(capacity + 1 - len(best), weight)
        best.extend([best[-1]] * growth)
        # The entire right-hand side is evaluated before the slice is replaced.
        best[weight:] = [old if old >= previous + value else previous + value
                         for old, previous in zip(best[weight:], best)]
    return best[-1]


def value_dp(items, capacity, total_weight, total_value):
    """Minimum weight for each exact value, growing only the active prefix."""
    infinity = total_weight + 1
    best = [0]
    for weight, value in items:
        best.extend([infinity] * value)
        best[value:] = [old if old <= previous + weight else previous + weight
                        for old, previous in zip(best[value:], best)]
    for target in range(total_value, -1, -1):
        if best[target] <= capacity:
            return target
    return 0


def subset_pairs(items, capacity):
    pairs = [(0, 0)]
    for weight, value in items:
        pairs += [(used + weight, score + value)
                  for used, score in pairs if used + weight <= capacity]
    return pairs


def meet_in_middle(items, capacity):
    midpoint = len(items) // 2
    left = subset_pairs(items[:midpoint], capacity)
    right = subset_pairs(items[midpoint:], capacity)
    right.sort()

    weights = []
    values = []
    highest = -1
    for weight, value in right:
        if value > highest:
            # Equal weights represent the same capacity: retain their best value.
            if weights and weights[-1] == weight:
                values[-1] = value
            else:
                weights.append(weight)
                values.append(value)
            highest = value

    answer = 0
    search = bisect_right
    for weight, value in left:
        # bisect_right includes a partner whose weight fills the room exactly.
        candidate = value + values[search(weights, capacity - weight) - 1]
        if candidate > answer:
            answer = candidate
    return answer


def pareto_frontier(items, capacity):
    """Merge the old and shifted sorted frontiers, removing dominated states."""
    frontier = [(0, 0)]
    for weight, value in items:
        shifted = [(used + weight, score + value)
                   for used, score in frontier if used + weight <= capacity]
        merged = []
        append = merged.append
        old_index = new_index = 0
        old_count, new_count = len(frontier), len(shifted)
        highest = -1
        while old_index < old_count or new_index < new_count:
            if new_index == new_count:
                used, score = frontier[old_index]
                old_index += 1
            elif old_index == old_count:
                used, score = shifted[new_index]
                new_index += 1
            else:
                old_weight, old_value = frontier[old_index]
                new_weight, new_value = shifted[new_index]
                if old_weight < new_weight:
                    used, score = old_weight, old_value
                    old_index += 1
                elif new_weight < old_weight:
                    used, score = new_weight, new_value
                    new_index += 1
                else:
                    used = old_weight
                    score = max(old_value, new_value)
                    old_index += 1
                    new_index += 1
            if score > highest:
                append((used, score))
                highest = score
        frontier = merged
    return frontier[-1][1]


def solve_case(items, capacity):
    # Zero-value items cannot improve an optimum and need no state space.
    items = [(weight, value) for weight, value in items
             if weight <= capacity and value]
    total_weight = sum(weight for weight, _ in items)
    total_value = sum(value for _, value in items)
    if total_weight <= capacity:
        return total_value

    count = len(items)
    if count <= 30:
        return meet_in_middle(items, capacity)
    if count * min(capacity, total_value) <= DP_LIMIT:
        if capacity <= total_value:
            return capacity_dp(items, capacity)
        return value_dp(items, capacity, total_weight, total_value)
    return pareto_frontier(items, capacity)


def main(input_dir="/input", output_dir="/output"):
    filename = next(name for name in os.listdir(input_dir) if name.endswith(".in"))
    with open(os.path.join(input_dir, filename), "rb") as source:
        data = source.read()
    numbers = iter(map(int, data.split()))
    answers = []
    for _ in range(next(numbers)):
        count, capacity = next(numbers), next(numbers)
        items = [(next(numbers), next(numbers)) for _ in range(count)]
        answers.append(str(solve_case(items, capacity)))

    os.makedirs(output_dir, exist_ok=True)
    destination = os.path.join(output_dir, filename[:-3] + ".out")
    with open(destination, "w", encoding="ascii", newline="\n") as output:
        output.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    # Optional directory arguments let local checks stage files inside the repo.
    main(*sys.argv[1:])
