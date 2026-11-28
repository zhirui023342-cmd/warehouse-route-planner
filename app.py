"""Interactive comparison of two warehouse picking routes."""

from html import escape

import streamlit as st

from map_generator import generate_warehouse
from planner import DEFAULT_WAREHOUSE, DEPOT, Route, Warehouse, plan_routes

DEFAULT_ITEMS = ("A", "D", "E")


def render_map(warehouse: Warehouse, blocked, items, route: Route | None = None):
    stops = {warehouse.locations[item]: item for item in items}
    stops[warehouse.locations[DEPOT]] = "S"
    traversed = set(route.path) if route is not None else set()
    map_label = "Initial warehouse map" if route is None else "Planned warehouse route"
    tiles = []
    for row, line in enumerate(warehouse.layout):
        for col, terrain in enumerate(line):
            cell = (row, col)
            name = stops.get(cell, "")
            if cell in blocked:
                tile_class, label, marker = "closed", "closed aisle", "×"
            elif terrain == "#":
                tile_class, label, marker = "shelf", "shelf", ""
            elif name:
                tile_class, label, marker = "stop", "depot" if name == "S" else f"item {name}", name
            elif cell in traversed:
                tile_class, label, marker = "path", "route", "•"
            else:
                tile_class, label, marker = "floor", "open aisle", ""
            description = escape(f"Row {row + 1}, column {col + 1}: {label}")
            tiles.append(
                f'<span class="{tile_class}" title="{description}">{marker}</span>'
            )
    return (
        f'<div class="route-map" style="--columns:{len(warehouse.layout[0])}" role="img" '
        f'aria-label="{map_label}">'
        + "".join(tiles)
        + "</div>"
    )


def show_route(title, route, blocked, items, warehouse):
    st.subheader(title)
    st.markdown(render_map(warehouse, blocked, items, route), unsafe_allow_html=True)
    st.metric("Route length", f"{route.steps} steps")
    st.markdown("**Pickup order**  " + " → ".join(route.order))
    st.caption(f"Planning time {route.planning_ms:.3f} ms")


def main():
    st.set_page_config(page_title="Warehouse Route Planner", layout="wide")
    st.markdown(
        """
        <style>
        .route-map { display: grid; grid-template-columns: repeat(var(--columns), minmax(0, 1fr));
                     gap: 3px; max-width: 520px; margin-bottom: 1rem; }
        .route-map span { display: grid; place-items: center; aspect-ratio: 1;
                          border-radius: 3px; background: #e9eef2; color: #162f39;
                          font-size: clamp(0.66rem, 1.2vw, 0.9rem); font-weight: 700; }
        .route-map .shelf { background: #8796a5; }
        .route-map .path { background: #bde7dc; color: #124f42; }
        .route-map .stop { background: #125a50; color: #fff; }
        .route-map .closed { background: #f7c9bd; color: #722815; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title("Warehouse Route Planner")
    st.write("Choose pickups and compare two round trips from the depot.")

    mode = st.radio("Map", ("Original demo", "Generated from seed"), horizontal=True)
    warehouse = DEFAULT_WAREHOUSE
    map_key = "original"
    if mode == "Generated from seed":
        seed = st.number_input(
            "Map seed", min_value=0, max_value=2_147_483_647, value=42, step=1,
            help="Change the seed to generate different shelves and pickup locations.",
        )
        warehouse = generate_warehouse(seed)
        map_key = str(seed)

    aisle_options = {None: "All aisles open"}
    aisle_options.update({
        cell: f"Close row {cell[0] + 1}, column {cell[1] + 1}"
        for cell in warehouse.closures
    })
    with st.form(f"plan-{map_key}"):
        items = st.multiselect(
            "Items to pick", [item for item in warehouse.locations if item != DEPOT],
            default=DEFAULT_ITEMS, key=f"items-{map_key}",
        )
        closure = st.selectbox(
            "Aisle closure", tuple(aisle_options), format_func=aisle_options.get,
            key=f"closure-{map_key}",
        )
        st.form_submit_button("Plan route", type="primary")

    blocked = frozenset() if closure is None else frozenset({closure})
    status = st.empty()
    st.caption("S = depot · Letters = pickups · Dots = travelled cells · × = closed aisle")
    initial, left, right = st.columns(3)
    with initial:
        st.subheader("Initial map")
        all_items = [item for item in warehouse.locations if item != DEPOT]
        st.markdown(render_map(warehouse, blocked, all_items), unsafe_allow_html=True)

    try:
        greedy, optimal, preparation_ms = plan_routes(items, blocked, warehouse=warehouse)
    except ValueError as error:
        status.warning(str(error))
        return

    saved = greedy.steps - optimal.steps
    if saved:
        status.success(f"A* saves {saved} steps ({saved / greedy.steps:.1%}) on this order.")
    else:
        status.info("Both algorithms found routes of the same length.")

    with left:
        show_route("Nearest-first", greedy, blocked, items, warehouse)
    with right:
        show_route("A* search", optimal, blocked, items, warehouse)

    st.caption(
        f"Shared grid search {preparation_ms:.3f} ms · A* expanded "
        f"{optimal.expanded_states} states. Pickup order shows travel sequence."
    )


if __name__ == "__main__":
    main()
