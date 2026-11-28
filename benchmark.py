"""Compare route quality and state expansions across reproducible maps."""

from collections import defaultdict
from itertools import combinations, pairwise
from statistics import mean

from map_generator import ITEMS, generate_warehouse
from planner import DEPOT, a_star, nearest_first, shortest_paths

SEEDS = range(100)
ORDER_SIZES = (2, 4, 6)


def route_length(order, distances):
    return sum(distances[pair] for pair in pairwise(order))


def main():
    results = defaultdict(list)
    best_example = (0, None)

    for seed in SEEDS:
        warehouse = generate_warehouse(seed)
        closure = warehouse.closures[0]
        for aisle, blocked in (("Open", frozenset()), ("One closed", frozenset({closure}))):
            paths = shortest_paths((DEPOT, *ITEMS), blocked, warehouse)
            distances = {pair: len(path) - 1 for pair, path in paths.items()}
            for size in ORDER_SIZES:
                for items in combinations(ITEMS, size):
                    greedy = nearest_first(items, distances)
                    informed, a_states = a_star(items, distances)
                    uninformed, ucs_states = a_star(items, distances, use_heuristic=False)
                    greedy_steps = route_length(greedy, distances)
                    a_steps = route_length(informed, distances)
                    if a_steps != route_length(uninformed, distances) or a_steps > greedy_steps:
                        raise AssertionError(
                            f"Inconsistent route lengths at seed {seed}, {items}, {aisle}"
                        )
                    savings = greedy_steps - a_steps
                    results[size, aisle].append((savings, a_states, ucs_states))
                    if savings > best_example[0]:
                        best_example = savings, (seed, blocked, items, greedy_steps, a_steps)

    print(f"{sum(map(len, results.values())):,} scenarios across {len(SEEDS)} generated maps")
    print("| Items | Aisle | Orders | A* shorter | Mean steps saved | Mean A* states | Mean UCS states |")
    print("| ---: | --- | ---: | ---: | ---: | ---: | ---: |")
    for size in ORDER_SIZES:
        for aisle in ("Open", "One closed"):
            savings, a_states, ucs_states = zip(*results[size, aisle])
            improved = sum(saved > 0 for saved in savings) / len(savings)
            print(
                f"| {size} | {aisle} | {len(savings):,} | {improved:.1%} | "
                f"{mean(savings):.2f} | {mean(a_states):.1f} | {mean(ucs_states):.1f} |"
            )

    saved, example = best_example
    if example is not None:
        seed, blocked, items, greedy_steps, a_steps = example
        closure_label = "open"
        if blocked:
            row, col = next(iter(blocked))
            closure_label = f"close row {row + 1}, column {col + 1}"
        print(
            f"Best example: seed {seed}, {', '.join(items)}, {closure_label}: "
            f"{greedy_steps} → {a_steps} steps ({saved} saved)."
        )


if __name__ == "__main__":
    main()
