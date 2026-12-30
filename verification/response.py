"""Check the power-grid result using the standard library alone.

No learner, solver output or simulator is trusted for the graph distances.
Use explicit graph traversal and independent single-source path relaxations
for the response intervals. Verification of the synthetic trajectories belongs
to the refinement study, not to this finite graph calculation.
"""

import hashlib
import json
import math
from decimal import Decimal
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent
N = 21


def need(condition):
    if not condition:
        raise ArithmeticError("Power-contrast verification failed")


def distance(edges):
    neighbors = [[] for _ in range(N)]
    for n, (i, j) in enumerate(edges):
        need(0 <= i < j < N and j - i <= 10)
        neighbors[i].append((j, n))
        neighbors[j].append((i, n))
    need(len(set(edges)) == len(edges))
    worst = 0
    for failed in combinations(range(len(edges)), 2):
        queue = [0]
        depth = [None] * N
        depth[0] = 0
        for node in queue:
            for adj, i in neighbors[node]:
                if depth[adj] is None and i not in failed:
                    depth[adj] = depth[node] + 1
                    queue.append(adj)
        if len(queue) != N:
            return None
        worst = max(worst, max(depth))
    return worst


def distances(links, start):
    # Settle shortest directed paths by relaxing all inequalities up to
    # n−1 times. An additional decrease would imply a negative cycle.
    costs = [Decimal("Infinity")] * N
    costs[start] = Decimal(0)
    for _ in range(N):
        changed = False
        for i, j, value in links:
            c = costs[i] + value
            if costs[j] > c:
                costs[j] = c
                changed = True
        if not changed:
            return costs
    return None


def intervals(edges, data, eps):
    alternatives = []
    for drop in range(len(edges)):
        links = []
        for i, ((u, v), estimate) in enumerate(zip(edges, data, strict=True)):
            if i != drop:
                z = Decimal(str(estimate))
                links.extend([(u, v, z + eps), (v, u, eps - z)])
        forward = distances(links, 0)
        if forward is None:
            continue
        reverse = distances([(v, u, c) for u, v, c in links], 0)
        need(reverse is not None)
        alternatives.append((drop, forward, reverse))
    return alternatives


def check_law(name, row, edges, levels, eps):
    truth = [v / (1 + 0.8 * v) ** 2 for v in levels]
    if name == "ripple":
        truth = [h + 0.35 * math.sin(2 * math.pi * i / 5) for i, h in enumerate(truth)]
    need(all(abs(v - w) < 1e-12 for v, w in zip(row["exact"], truth, strict=True)))
    anchor = row["anchor"]
    need(abs(truth[0] - anchor) <= float(eps))
    need(len(row["first"]) == 16 and row["first"] == row["observed"][:16])
    need(row["withheld"] == 167)
    need(set(row["scores"]) == {"bounded", "fault"})
    held = [(i, j) for i, j in combinations(range(N), 2) if (i, j) not in edges]
    measured = row["withheld_readout"]

    def discrepancy(ids, readings):
        return max(
            abs(z - (truth[j] - truth[i])) for (i, j), z in zip(ids, readings, strict=True)
        )

    for title, ids, series in [
        ("contrast", edges, row["observed"]),
        ("refined", edges, row["refined"]),
        ("withheld", held, measured),
    ]:
        need(abs(discrepancy(ids, series) - row["error"][title]) < 1e-12)
    need(abs(discrepancy(edges, row["mismatched"]) - row["mismatch"]["maximum"]) < 1e-12)
    need((len(intervals(edges, row["mismatched"], eps)) > 0) == row["mismatch"]["consistent"])
    need(abs(row["fine_anchor"] - truth[0]) < 1e-6)
    isolated = None
    for status, score in row["scores"].items():
        need(
            set(score["predictions"])
            == set(score["errors"])
            == {"least_squares", "interval", "absolute", "polynomial"}
        )
        for method, pred in score["predictions"].items():
            residuals = [abs(guess - true) for guess, true in zip(pred, measured, strict=True)]
            need(
                abs(
                    math.sqrt(math.fsum(x * x for x in residuals) / len(held))
                    - score["errors"][method]["rmse"]
                )
                < 1e-12
            )
            need(abs(max(residuals) - score["errors"][method]["maximum"]) < 1e-12)
        errors = [
            abs(z - (truth[v] - truth[u]))
            for (u, v), z in zip(edges, score["contrasts"], strict=True)
        ]
        outliers = [edges[i] for i, e in enumerate(errors) if e > float(eps)]
        need(outliers == ([(0, 5)] if status == "fault" else []))
        cases = intervals(edges, score["contrasts"], eps)
        omissions = [edges[k] for k, _, _ in cases]
        need(omissions == list(map(tuple, score["feasible_omissions"])))
        need(omissions == ([(0, 5)] if status == "fault" else edges))
        if status == "fault":
            isolated = omissions[0]
        # A single feasible physical assignment covering the 21 intensities
        # witnesses coverage of every true difference between those levels.
        need(all(pair in omissions for pair in outliers))
        need(score["held_truth_covered"] == N * (N - 1) // 2 - len(edges))
        for j, h in enumerate(truth):
            hi = anchor + float(eps + max(d[j] for _, d, _ in cases))
            lo = anchor - float(eps + max(d[j] for _, _, d in cases))
            need(lo <= h <= hi and (hi - lo) / 2 <= 0.0150000001)
            need(abs(score["upper"][j] - hi) < 1e-12 and abs(score["lower"][j] - lo) < 1e-12)

    return isolated


def check(file=ROOT / "response-study.json"):
    report = json.loads(file.read_text())
    rows = []
    for count in range(1, 4):
        for steps in combinations(range(1, 11), count):
            edges = [(i, i + s) for s in steps for i in range(N - s)]
            if len(edges) <= 48:
                rows.append(dict(steps=list(steps), pairs=len(edges), distance=distance(edges)))
    rows.sort(key=lambda r: (r["distance"] or 100, r["pairs"], r["steps"]))
    need(len(rows) == 135 and rows == report["alternatives"])
    need(rows[0] == dict(steps=[6, 7, 9], pairs=41, distance=4))
    selected = next(item for item in rows if 5 in item["steps"])
    need(selected == report["design"] == dict(steps=[5, 6, 9], pairs=43, distance=4))
    edges = [(i, i + s) for s in selected["steps"] for i in range(N - s)]
    need(edges == list(map(tuple, report["edges"])))
    irregular = list(map(tuple, report["irregular"]["edges"]))
    need(set(edges[:16]) <= set(irregular) and len(irregular) <= 48)
    need(distance(irregular) == report["irregular"]["distance"] == 3)
    need(set(report["laws"]) == {"ripple", "saturating"} and report["tolerance"] == 0.003)
    grid = [2 ** (i / 5) / 4 for i in range(N)]
    need(all(abs(v - w) < 1e-12 for v, w in zip(grid, report["intensities"], strict=True)))
    isolated = {
        check_law(name, row, edges, grid, Decimal("0.003"))
        for name, row in report["laws"].items()
    }
    need(len(isolated) == 1 and None not in isolated)
    return dict(
        status="passed",
        sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
        designs=len(rows),
        selected=selected,
        irregular_pairs=len(irregular),
        irregular_distance=3,
        check_pairs=len(edges),
        held_out_per_law=167,
        unique_fault=list(isolated.pop()),
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
