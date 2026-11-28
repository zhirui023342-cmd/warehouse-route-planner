"""Generate reproducible warehouse layouts with connected aisles."""

from random import Random

from planner import DEPOT, Warehouse, find_paths

ROWS, COLUMNS = 9, 13
ITEMS = ("A", "B", "C", "D", "E", "F")


def generate_warehouse(seed: int) -> Warehouse:
    random = Random(seed)
    grid = [["."] * COLUMNS for _ in range(ROWS)]

    # Cross aisles on rows 0, 3, 6 and 8 connect the gaps between shelf blocks.
    for band in ((1, 2), (4, 5), (7,)):
        for bay in (1, 5, 9):
            width = random.randint(1, 3)
            start = random.randint(bay, bay + 3 - width)
            for row in band:
                grid[row][start : start + width] = ["#"] * width

    layout = tuple("".join(row) for row in grid)
    depot = (ROWS - 1, 0)
    pickup_cells = [
        (row, col)
        for row, line in enumerate(layout)
        for col, terrain in enumerate(line)
        if terrain == "." and (row, col) != depot
        and any(
            0 <= r < ROWS and 0 <= c < COLUMNS and layout[r][c] == "#"
            for r, c in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1))
        )
    ]
    pickups = random.sample(pickup_cells, len(ITEMS))
    locations = {DEPOT: depot, **dict(zip(ITEMS, pickups))}

    # Offer only closures that leave all pickup points reachable.
    candidates = [
        (row, col)
        for row in (3, 6)
        for col in range(1, COLUMNS - 1)
        if (row, col) not in pickups
    ]
    random.shuffle(candidates)
    closures = []
    for cell in candidates:
        reachable = find_paths(depot, frozenset({cell}), layout)
        if all(pickup in reachable for pickup in pickups):
            closures.append(cell)
            if len(closures) == 5:
                break
    return Warehouse(layout, locations, tuple(closures))
