"""Check query certificates against tiny exhaustive games and the laboratory."""

from __future__ import annotations

import copy
import functools
import itertools
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from leviathan import adaptive, planner, survey_menu
from leviathan.evidence import CHECKS
from leviathan.records import read
from leviathan.replies import walk
from verification.adaptive import verify

ROOT = Path(__file__).resolve().parents[1]
FORK = """world,read:Zone,read:West:3,read:East:2,loss:Open,loss:Close
W1,0,0,0..4,0,2
W2,0,4,0..4,2,0
E1,4,0..4,0,0,2
E2,4,0..4,4,2,0
"""


def tiny_game(t, limit, error, by, missing, side):
    """Exhaust integer replies. Every endpoint in these examples is an integer."""
    inf = 10000

    @functools.cache
    def cost(worlds, enabled, left):
        if any(
            all(t.rows[i].losses[j][side] < limit * 10**6 for i in worlds)
            for j in range(len(t.actions))
        ):
            return 0
        optimum = inf
        for j in enabled:
            remaining = tuple(s for s in enabled if s != j)
            values = []
            for value in range(-5, 9):
                members = tuple(
                    i
                    for i in worlds
                    if t.rows[i].readings[j][0] - error * 10**6
                    <= value * 10**6
                    <= t.rows[i].readings[j][1] + error * 10**6
                )
                if members:
                    values.append(cost(members, remaining, left))
            if left:
                values.append(cost(worlds, remaining, left - 1))
            optimum = min(optimum, t.sensors[j].cost + max(values))
        return optimum

    price = cost(
        tuple(range(len(t.rows))),
        tuple(j for j, s in enumerate(t.sensors) if s.ready <= by),
        missing,
    )
    return None if price >= inf else price


def cases():
    rng = random.Random(18891)
    for _ in range(128):
        header = [
            "world",
            *(f"read:S{j}:{rng.randint(1, 7)}:{rng.randrange(3)}" for j in range(4)),
            "loss:L",
            "loss:R",
            "loss:M",
        ]
        lines = [",".join(header)]
        for w in range(rng.randint(2, 6)):
            readings = []
            for _i in range(4):
                v = rng.randint(-2, 4)
                readings.append(f"{v}..{v + rng.choice([0, 0, 1, 2])}")
            losses = rng.choices(["0", "1", "2", "0..1"], weights=[4, 3, 2, 1], k=3)
            lines.append(",".join([str(w), *readings, *losses]))
        yield (
            "\n".join(lines),
            dict(
                limit="1",
                error=str(rng.randrange(2)),
                by=rng.randint(1, 2),
                missing=rng.randrange(2),
            ),
        )


def test_exact_cost_using_all_responses():
    classes = set()
    for text, options in cases():
        t = planner.parse(text)
        record = adaptive.plan(t, **options)
        prices = [
            tiny_game(t, 1, int(options["error"]), options["by"], options["missing"], side)
            for side in [1, 0]
        ]
        assert verify(text, record)["additional_cost"] == prices[0]
        classes.add(record["status"])
        if prices[0] is None:
            assert record["optimistic"]["cost"] == prices[1]
            assert record["status"] == ("impossible" if prices[1] is None else "unresolved")
        else:
            assert record["status"] == "guaranteed"
            attempt = walk(t, record, adversary=True)
            assert attempt["additional_cost"] == prices[0]
            assert attempt == walk(t, record, [x["value"] for x in attempt["history"]])
    assert classes == {"guaranteed", "unresolved", "impossible"}


def test_changed_order_retains_closed_ties():
    t = planner.parse(FORK)
    fixed = planner.plan(t, 1, "1")
    assert fixed["conservative"]["frontier"][0]["cost"] == 6
    policy = adaptive.plan(t, 1, 1)
    assert verify(FORK, policy)["additional_cost"] == 4
    assert walk(t, policy)["next"] == "Zone"
    assert walk(t, policy, [-1])["next"] == "West"
    assert walk(t, policy, [5])["next"] == "East"
    assert walk(t, policy, [2])["status"] == "outside"
    assert walk(t, policy, [0, 1])["actions"] == ["Open"]
    assert walk(t, policy, [4, 3])["actions"] == ["Close"]
    assert adaptive.plan(t, 1, 2)["status"] == "impossible"
    assert adaptive.plan(t, 1, 1, missing=1)["status"] == "impossible"
    for known, price in [
        ({"Zone": "0"}, 3),
        ({"Zone": "5"}, 2),
        ({"Zone": "5", "East": "3"}, 0),
    ]:
        r = adaptive.plan(t, 1, 1, known=known)
        assert verify(FORK, r)["additional_cost"] == price
        assert walk(t, r, adversary=True)["additional_cost"] == price
    assert verify(FORK, adaptive.plan(t, 1, 1, known={"Zone": "7"}))["conclusion"] == "outside"
    with pytest.raises(ValueError):
        adaptive.plan(t, 1, 1, known={"Zone": None})


def test_outage_can_be_observed_and_a_bad_reply_is_rejected():
    text = "world,read:X:2,read:Y:3,loss:A,loss:B\nFirst,1,1,0,1\nOther,2,2,1,0"
    t = planner.parse(text)
    r = adaptive.plan(t, 1, missing=1)
    assert verify(text, r)["additional_cost"] == 5
    assert walk(t, r, [None, "1"])["actions"] == ["A"]
    assert walk(t, r, ["0"])["status"] == "outside"
    with pytest.raises(ValueError):
        walk(t, r, [None, None])
    prefix = adaptive.plan(t, 1, missing=1, known={"X": None})
    assert verify(text, prefix)["additional_cost"] == 3
    assert prefix["next"] == "Y" and prefix["spent"] == 2


def test_forged_response_and_deleted_strategy_branch():
    t = planner.parse(FORK)
    r = adaptive.plan(t, 1, 1)
    updates = [
        lambda q: q["conservative"]["upper"][0][1].pop(),
        lambda q: q["conservative"]["lower"][0].pop(),
        lambda q: q["conservative"]["lower"][0][0].__setitem__(1, 100000000),
        lambda q: q.__setitem__("next", "East"),
        lambda q: q["conservative"].__setitem__("cost", 3),
        lambda q: q["conservative"]["upper"][0][1][0].__setitem__(1, 0),
    ]
    for update in updates:
        q = copy.deepcopy(r)
        update(q)
        with pytest.raises(ValueError):
            verify(FORK, q)


@pytest.mark.skipif(not shutil.which("node"), reason="Portable search needs Node")
def test_ports_agree_on_unknown_cases():
    trials = [(FORK, dict(limit="1", error="1", by=0, missing=0)), *cases()]
    js = """const p=require('./leviathan/web/planner.js'),a=require('./leviathan/web/adaptive.js')
    const entries=JSON.parse(require('fs').readFileSync(0,'utf8'))
    Promise.all(entries.map(async ([csv,settings])=>{
       const t=p.parse(csv),r=await a.plan(t,settings)
       return [r,r.status==='guaranteed'?a.follow(t,r,[],true):null]
    })).then(result=>console.log(JSON.stringify(result)))"""
    actual = json.loads(
        subprocess.run(
            ["node", "-e", js],
            input=json.dumps(trials),
            text=True,
            cwd=ROOT,
            capture_output=True,
            check=True,
        ).stdout
    )
    for (csv, options), (answer, trace) in zip(trials, actual, strict=True):
        t = planner.parse(csv)
        record = adaptive.plan(t, **options)
        assert answer == record
        assert verify(csv, answer)["status"] == "verified"
        if trace:
            assert walk(t, record, adversary=True) == trace


@pytest.mark.parametrize("name", ["dual", "single", "veto1", "veto2"])
def test_independent_strategy_certificate(name):
    text = survey_menu.example(name)
    record = read(CHECKS / ("adaptive-" + name + ".json"))
    result = verify(text, record)
    if name == "veto1":
        assert result["conclusion"] == "impossible"
    else:
        assert result["additional_cost"] == 5
        t = planner.parse(text)
        assert walk(t, record, adversary=True)["additional_cost"] == 5
        # Challenge the tree with measurements on both closed boundaries.
        for w, offset in itertools.product(range(0, len(t.rows), 31), (-550000, 550000)):
            state = t.rows[w]
            chosen = []
            while (r := walk(t, record, chosen))["status"] == "request":
                j = next(j for j, s in enumerate(t.sensors) if s.name == r["next"])
                chosen.append(planner.decimal(state.readings[j][int(offset > 0)] + offset))
            assert r["status"] == "decided" and r["additional_cost"] <= 5
            assert all(state.losses[t.actions.index(k)][1] < 8000000 for k in r["actions"])
