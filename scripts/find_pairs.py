"""Optional exploratory search for short, robust launch comparison paths.

The committed witness is checked exhaustively without this optimizer.
The wall-time-limited search can return different feasible designs.
"""

import argparse
from collections import defaultdict
from itertools import combinations

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from leviathan.records import serialize
from leviathan.response_graph import worst_distance


def find(seconds):
    size = 21
    # Only pairs whose intensity ratio is at most four are available.
    edges = [(i, j) for i, j in combinations(range(size), 2) if j - i <= 10]
    index = {e: i for i, e in enumerate(edges)}
    columns = len(edges)
    values, rows, cols, rhs = [], [], [], []

    def add(terms, limit):
        for a, weight in terms:
            rows.append(len(rhs))
            cols.append(a)
            values.append(weight)
        rhs.append(limit)

    # Send three units of flow separately to each vertex. Each unit uses
    # a simple path of at most three steps. An installed edge carries at
    # most one unit for each destination. Even fractional flows suffice,
    # because deleting two edges can destroy at most two units.
    for destination in range(1, size):
        route_rows = defaultdict(list)
        routes = []
        for count in range(3):
            other = [k for k in range(1, size) if k != destination]
            if count == 0:
                paths = [()]
            elif count == 1:
                paths = [(i,) for i in other]
            else:
                paths = [(i, j) for i in other for j in other if i != j]
            for path in paths:
                chain = (0, *path, destination)
                arcs = [
                    tuple(sorted((i, j))) for i, j in zip(chain[:-1], chain[1:], strict=True)
                ]
                if not all(e in index for e in arcs):
                    continue
                routes.append((columns, -1))
                for edge in arcs:
                    route_rows[index[edge]].append((columns, 1))
                columns += 1
        add(routes, -3)
        for arc, indices in route_rows.items():
            add([*indices, (arc, -1)], 0)
    for v in range(size):
        add([(a, -1) for a, e in enumerate(edges) if v in e], -3)
    matrix = coo_matrix((values, (rows, cols)), shape=(len(rhs), columns)).tocsc()
    lower = np.zeros(columns)
    for (i, j), a in index.items():
        if j - i == 5:
            lower[a] = 1
    objective = np.zeros(columns)
    objective[: len(edges)] = 1
    solution = milp(
        objective,
        integrality=objective,
        bounds=Bounds(lower, 1),
        constraints=LinearConstraint(matrix, ub=rhs),
        options={"time_limit": seconds},
    )
    if solution.x is None:
        raise ArithmeticError(solution.message)
    selected = [e for e, col in index.items() if solution.x[col] > 0.5]
    radius = worst_distance(size, selected)
    if radius != 3:
        raise ArithmeticError("No verified three-step arrangement returned")
    return dict(edges=selected, distance=radius, count=len(selected), solver=solution.message)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=180)
    print(serialize(find(parser.parse_args().seconds)))
