# Warehouse Route Planner

An interactive AI planning project inspired by a Java warehouse coursework
assignment. This Python implementation adds multi-item route planning,
algorithm comparison and an interactive map.

## Try the live demo
[Open Warehouse Route Planner](https://warehouse-route-planner.streamlit.app)

Generate a warehouse map from a seed, choose which items to pick, and compare the routes planned by Nearest-first and A*.

**Quick demo:** Select **Generated from seed**, enter `95`, select all six items (**A–F**), and leave all aisles open. Click **Plan route** to see Nearest-first take **48 steps** and A* take **34 steps** — a reduction of **14 steps (29%)**.

Try closing an aisle or changing the order to see how the routes change.

## Try it locally

Use Python 3.12. From the project folder:

```bash
python3.12 -m venv .venv312
.venv312/bin/python -m pip install -r requirements.txt
.venv312/bin/python -m streamlit run app.py
```

Select one or more pickup points, optionally close an aisle cell, and click
**Plan route**. Compare the highlighted route cells, pickup order and step
count. The **Initial map** shows every pickup and the current aisle closure,
including when no items are selected. Both routes start and finish at the same
depot and highlight the pickups in the current order.

On the default order (A, D and E), nearest-first takes 44 steps and A* takes
40. With row 7, column 13 closed, the same order takes 52 and 44 steps,
respectively. Map coordinates are shown starting at 1.

## Generate a map

Select **Generated from seed** and enter an integer in **Map seed**. The same
seed recreates the same shelves, pickup locations and aisle closure options.
The generator varies shelf positions and widths in three bands, preserves
cross aisles and places six pickups on walkable cells next to shelves.
Each offered closure keeps all pickups reachable from the depot.

With A, D and E selected and no closures, seed 42 gives 34 steps for
nearest-first and 32 for A*. Seed 43 gives 34 steps for both.

## Algorithms

- **Grid search** computes shortest walkable paths between stops using
  breadth-first search. Each horizontal or vertical move costs one step.
- **Nearest-first** visits the closest remaining stop and repeats until all
  pickups are complete, then returns to the depot.
- **A\*** searches over the current stop and the set of remaining pickups.
  A minimum spanning tree connecting the current stop, remaining pickups and
  depot gives a lower bound on the distance still required.
- The web app reports shared grid preprocessing separately from each
  algorithm's planning time. A* state expansions exclude the final goal.

The prototype assumes one picker per run. Pickup points are walkable
cells beside shelves. The map highlights visited cells, while the pickup order
lists the sequence of stops.

Run the default comparison from the terminal with `python3 planner.py`.

## Prototype evaluation

An independent breadth-first search over individual grid cells and collected
items verified the shortest round-trip length for all 63 non-empty item
subsets under six aisle configurations. A* matched the exhaustive search in
all 378 scenarios. It produced a shorter route than nearest-first in 50
scenarios and tied it in the other 328. These results describe the single
sample map and its five optional closures.

For generated maps, checks on seeds 0 through 199 and 2147483647 covered
1,206 combinations of map and aisle configuration for the default order.
All produced valid routes. An independent grid search also matched the
A* distance for the first 90 of those scenarios.

## Reproducible benchmark

Run `python3 benchmark.py` to compare three planners on 100 generated maps
(seeds 0–99), using every order of 2, 4 and 6 items. Each order runs twice:
once with all aisles open and once with the first closure offered for that seed.
Nearest-first is the route-quality baseline. Uniform-cost search (UCS) uses
the same state space as A* with the heuristic set to zero, which makes state
expansions directly comparable. All three share the same grid distances.

| Items | Aisle | Orders | A* shorter than nearest-first | Mean steps saved | Mean A* states | Mean UCS states |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 2 | Open | 1,500 | 0.0% | 0.00 | 5.0 | 5.0 |
| 2 | One closed | 1,500 | 0.0% | 0.00 | 5.0 | 5.0 |
| 4 | Open | 1,500 | 41.6% | 1.46 | 16.0 | 33.0 |
| 4 | One closed | 1,500 | 40.1% | 1.41 | 16.3 | 33.0 |
| 6 | Open | 100 | 55.0% | 2.48 | 36.7 | 193.0 |
| 6 | One closed | 100 | 57.0% | 2.66 | 37.4 | 192.9 |

A* and UCS found the same shortest distance in all 6,200 scenarios. For six
items with all aisles open, A* expanded about 81% fewer states than UCS on
average. State counts exclude the final goal. The experiment covers this
generator's fixed grid size and its single-cell closures.

To replay the largest observed improvement in the web app, use **seed 95**,
select all six items and leave all aisles open. Nearest-first takes 48 steps
and A* takes 34.
