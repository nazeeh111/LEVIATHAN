"""Independent finite report-space enumeration on unfamiliar inputs."""

import itertools
import random

import pytest

from leviathan.planner import UNIT, decide, number, parse, plan

TRIAD = """world,read:Beacon:4:0,read:Phase:2:3,read:Slow:1:5,loss:Low,loss:Mid,loss:High
long,1,0,0,25,0.34,0.13
middle,1,1,1,0.34,6.25,0.2
short,1,0,2,0.13,0.2,2.78
"""


def brute(table, limit, error, deadline, missing, side):
    """Visit every potential worst report, independently of the conflict search."""
    n = len(table.sensors)
    rows = table.rows

    def guarantees(kept):
        # Every intersection of closed boxes includes a lower endpoint in
        # each coordinate. Enumerate the corresponding point grid.
        axes = [{r.readings[j][0] - error for r in rows} for j in kept]
        for report in itertools.product(*axes):
            possible = [
                r
                for r in rows
                if all(
                    r.readings[j][0] - error <= v <= r.readings[j][1] + error
                    for j, v in zip(kept, report, strict=True)
                )
            ]
            if all(
                any(row.losses[a][side] >= limit for row in possible)
                for a in range(len(table.actions))
            ):
                return False
        return True

    panels = []
    for mask in range(1 << n):
        use = [j for j in range(n) if mask & (1 << j)]
        when = max((table.sensors[j].ready for j in use), default=0)
        if when > deadline:
            continue
        if all(guarantees(k) for k in itertools.combinations(use, max(0, len(use) - missing))):
            cost = sum(table.sensors[j].cost for j in use)
            panels.append((cost, when, len(use), mask))
    frontier = []
    for cost, ready, _, mask in sorted(panels):
        if not frontier or ready < frontier[-1]["ready"]:
            use = [s.name for j, s in enumerate(table.sensors) if mask & (1 << j)]
            frontier.append(dict(sensors=use, cost=cost, ready=ready))
    return frontier


def random_table(rng):
    def cell():
        value = rng.randrange(-2, 4)
        return f"{value}..{value + rng.randrange(3)}"

    n, m = rng.randrange(4), rng.randrange(1, 6)
    columns = [
        "world",
        *(f"read:s{i}:{rng.randint(1, 4)}:{rng.randint(0, 3)}" for i in range(n)),
    ]
    columns += [f"loss:a{i}" for i in range(m)]
    lines = [",".join(columns)]
    for i in range(rng.randint(1, 7)):
        lines.append(",".join([f"w{i}", *(cell() for _ in range(n + m))]))
    return "\n".join(lines)


def test_three_world_conflict():
    t = parse(TRIAD)
    fail = plan(t, "1", ".5", by=2)
    assert fail["status"] == "impossible"
    witness = fail["optimistic"]["witness"]
    assert set(witness["worlds"]) == {"long", "middle", "short"}
    assert len({row["world"] for row in witness["blocked"].values()}) == 3
    result = plan(t, "1", 0)
    assert result["conservative"]["frontier"] == [
        dict(cost=1, ready=5, sensors=["Slow"]),
        dict(cost=2, ready=3, sensors=["Phase"]),
    ]
    assert plan(t, 1, missing=1)["conservative"]["frontier"][0]["cost"] == 3
    assert plan(t, 1, ".5", missing=1)["status"] == "impossible"
    assert plan(t, 1, "0.499999", missing=1)["status"] == "guaranteed"
    assert plan(t, 1, "1")["status"] == "impossible"
    assert decide(t, {"Phase": "0"}, 1)["actions"] == ["Mid"]
    assert decide(t, {"Phase": ".5"}, 1)["status"] == "outside"
    assert decide(t, {}, 1)["status"] == "impossible"
    with pytest.raises(ValueError):
        decide(t, {"Slow": 1}, 1, by=3)


def test_limits_and_unresolved_bounds():
    # The failure to certify a cell does not demonstrate a violation.
    t = parse('world,"loss:Fixed"\na,7.9..8')
    assert plan(t, "8")["status"] == "unresolved"
    assert plan(t, "8.000001")["conservative"]["frontier"][0]["cost"] == 0
    assert decide(t, {}, 8)["status"] == "unresolved"
    assert plan(t, "7.9")["status"] == "impossible"
    t = parse("world,read:X,loss:A,loss:B\na,0,1,0\nb,.000001,0,1")
    assert plan(t, 1)["conservative"]["limiting"]["twice_open_radius"] == "0.000001"
    assert number("-0.000001") == -1


def test_generated_tables_and_dropouts():
    rng = random.Random(893)
    for _ in range(450):
        text = random_table(rng)
        t = parse(text)
        limit, error, by, missing = (
            rng.randrange(-1, 5),
            rng.randrange(2),
            rng.randrange(4),
            rng.randrange(3),
        )
        result = plan(t, limit, error, by, missing)
        for side, part in ((1, "conservative"), (0, "optimistic")):
            report = result[part]
            if report is None:
                continue
            expected = brute(t, limit * UNIT, error * UNIT, by, missing, side)
            assert bool(expected) == report["possible"], (text, result)
            if expected:
                assert report["frontier"] == expected
            else:
                witness = report["witness"]
                assert len(witness["lost"]) <= missing
                assert all(
                    number(x["loss"]) >= limit * UNIT for x in witness["blocked"].values()
                )
                checked = decide(t, witness["shared"], limit, error, by)
                assert set(witness["worlds"]) <= set(checked["compatible"])
                assert checked["status"] in ("impossible", "unresolved")


@pytest.mark.parametrize(
    "bad",
    [
        "world,loss:a\nA,NaN",
        "world,loss:bad\nA,1..-1",
        "world,loss:y\nx,0.0000001",
        "world,loss:a\nA,1\nA,0",
        "world,read:a,loss:A\nx,1,0",
        "world,read:a:0,loss:b\nx,1,0",
        "world,loss:a\nA,<script>",
        "world,loss:a\n1,1e-2",
        "world,loss:a\n+formula,1",
        "world,loss:a\nx,1000001",
        "world,loss:a\nx,1,1",
        'world,loss:a\n""x,0',
        "world,read:a\nx,2",
    ],
)
def test_malformed(bad):
    with pytest.raises(ValueError):
        parse(bad)
