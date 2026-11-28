"""Compare nearest-first and A* for multi-item warehouse picking."""

from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from heapq import heappop, heappush
from itertools import count
from time import perf_counter

Cell = tuple[int, int]
State = tuple[str, frozenset[str]]

LAYOUT = (
    ".............",
    "..##..##..##.",
    "..##..##..##.",
    ".............",
    "..##..##..##.",
    "..##..##..##.",
    ".............",
    "..##..##..##.",
    ".............",
)
DEPOT = "Depot"
LOCATIONS = {
    DEPOT: (8, 0),
    "A": (0, 1),
    "B": (1, 4),
    "C": (3, 9),
    "D": (5, 12),
    "E": (7, 8),
    "F": (6, 1),
}
CLOSURES = ((6, 4), (3, 8), (6, 12), (8, 1), (7, 0))


@dataclass(frozen=True)
class Warehouse:
    layout: tuple[str, ...]
    locations: dict[str, Cell]
    closures: tuple[Cell, ...]


DEFAULT_WAREHOUSE = Warehouse(LAYOUT, LOCATIONS, CLOSURES)


@dataclass(frozen=True)
class Route:
    order: tuple[str, ...]
    path: tuple[Cell, ...]
    planning_ms: float
    expanded_states: int | None = None

    @property
    def steps(self) -> int:
        return len(self.path) - 1


def find_paths(start: Cell, blocked: frozenset[Cell], layout=LAYOUT) -> dict[Cell, Cell | None]:
    """Record predecessors for shortest paths from one grid cell."""
    parents: dict[Cell, Cell | None] = {start: None}
    queue = deque([start])
    while queue:
        row, col = queue.popleft()
        for cell in ((row - 1, col), (row, col - 1), (row, col + 1), (row + 1, col)):
            next_row, next_col = cell
            if (
                0 <= next_row < len(layout)
                and 0 <= next_col < len(layout[next_row])
                and layout[next_row][next_col] == "."
                and cell not in blocked
                and cell not in parents
            ):
                parents[cell] = (row, col)
                queue.append(cell)
    return parents


def shortest_paths(stops: tuple[str, ...], blocked: frozenset[Cell], warehouse=DEFAULT_WAREHOUSE):
    paths = {}
    for source in stops:
        parents = find_paths(warehouse.locations[source], blocked, warehouse.layout)
        for destination in stops:
            end = warehouse.locations[destination]
            if end not in parents:
                raise ValueError(f"Cannot reach {destination} from {source}.")
            reverse_path = []
            while end is not None:
                reverse_path.append(end)
                end = parents[end]
            paths[source, destination] = tuple(reversed(reverse_path))
    return paths


def nearest_first(items: tuple[str, ...], distances):
    order = [DEPOT]
    remaining = set(items)
    while remaining:
        current = order[-1]
        next_stop = min(remaining, key=lambda stop: (distances[current, stop], stop))
        order.append(next_stop)
        remaining.remove(next_stop)
    return tuple([*order, DEPOT])


def a_star(items: tuple[str, ...], distances, *, use_heuristic=True) -> tuple[tuple[str, ...], int]:
    @lru_cache(maxsize=None)
    def lower_bound(nodes: frozenset[str]) -> int:
        """Minimum spanning tree over the current, outstanding and depot stops."""
        if not use_heuristic:
            return 0
        root = min(nodes)
        frontier = {node: distances[root, node] for node in nodes - {root}}
        total = 0
        while frontier:
            node = min(frontier, key=frontier.get)
            total += frontier.pop(node)
            for other in frontier:
                frontier[other] = min(frontier[other], distances[node, other])
        return total

    initial: State = (DEPOT, frozenset(items))
    parents: dict[State, State] = {}
    best_cost = {initial: 0}
    sequence = count()
    heap = [(lower_bound(initial[1] | {DEPOT}), 0, next(sequence), initial)]
    expanded = 0

    while heap:
        _, cost, _, state = heappop(heap)
        if cost != best_cost[state]:
            continue
        current, remaining = state
        if current == DEPOT and not remaining:
            order = [DEPOT]
            while state != initial:
                state = parents[state]
                order.append(state[0])
            return tuple(reversed(order)), expanded

        expanded += 1
        for next_stop in sorted(remaining) if remaining else (DEPOT,):
            next_remaining = remaining - {next_stop}
            next_state = (next_stop, next_remaining)
            next_cost = cost + distances[current, next_stop]
            if next_state not in best_cost or next_cost < best_cost[next_state]:
                best_cost[next_state] = next_cost
                parents[next_state] = state
                estimate = next_cost + lower_bound(next_remaining | {next_stop, DEPOT})
                heappush(heap, (estimate, next_cost, next(sequence), next_state))

    raise RuntimeError("A route should exist after connectivity checks.")


def expand_route(order, paths):
    cells = [paths[DEPOT, DEPOT][0]]
    for source, destination in zip(order, order[1:]):
        cells.extend(paths[source, destination][1:])
    return tuple(cells)


def plan_routes(items, blocked=(), *, warehouse=DEFAULT_WAREHOUSE):
    """Return nearest-first and A* routes and shared grid preprocessing time."""
    items = tuple(sorted(set(items)))
    blocked = frozenset(blocked)
    if not items or any(item not in warehouse.locations or item == DEPOT for item in items):
        raise ValueError("Select at least one available inventory item.")
    if blocked & {warehouse.locations[stop] for stop in (*items, DEPOT)}:
        raise ValueError("A selected pickup point or the depot is closed.")

    start = perf_counter()
    paths = shortest_paths((DEPOT, *items), blocked, warehouse)
    distances = {pair: len(path) - 1 for pair, path in paths.items()}
    preparation_ms = 1000 * (perf_counter() - start)

    start = perf_counter()
    greedy_order = nearest_first(items, distances)
    greedy_ms = 1000 * (perf_counter() - start)

    start = perf_counter()
    optimal_order, expanded = a_star(items, distances)
    optimal_ms = 1000 * (perf_counter() - start)

    return (
        Route(greedy_order, expand_route(greedy_order, paths), greedy_ms),
        Route(optimal_order, expand_route(optimal_order, paths), optimal_ms, expanded),
        preparation_ms,
    )


if __name__ == "__main__":
    greedy, optimal, _ = plan_routes(("A", "D", "E"))
    for name, route in (("Nearest-first", greedy), ("A*", optimal)):
        print(f"{name}: {route.steps} steps | {' → '.join(route.order)}")
