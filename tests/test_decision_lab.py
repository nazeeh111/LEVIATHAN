"""Cross-implementation exams using saved physical examples and fresh inputs."""

import copy
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest
from test_planner import random_table

from leviathan import planner, scenarios
from leviathan.holdout import challenge
from verification.panel import verify

ROOT = Path(__file__).resolve().parents[1]


def recipe(name):
    if name == "refined":
        return "1", "0.25", 3
    if name == "sign":
        return "8", "0.55", 0
    if name in ("drift", "bands", "resonance"):
        return "1", "0.25", 6
    return "8", ("0.05" if name.endswith("250") else "0.39"), 45


@pytest.mark.parametrize("name", [k for k in scenarios.EXAMPLES if k != "trials"])
def test_public_cases(name):
    text = scenarios.example(name)
    table = planner.parse(text)
    limit, error, by = recipe(name)
    for lost in [0, 1]:
        result = planner.plan(table, limit, error, by, lost)
        assert verify(text, result)["status"] == "verified"
        if result["status"] == "guaranteed":
            # Exact, reported lower and upper boundaries, including ties.
            sensors = result["conservative"]["frontier"][0]["sensors"]
            sample = {
                s.name: planner.decimal(table.rows[0].readings[i][0] - planner.number(error))
                for i, s in enumerate(table.sensors)
                if s.name in sensors
            }
            out = planner.decide(table, sample, limit, error, by)
            assert out["actions"] and table.rows[0].name in out["compatible"]
            result["report"] = dict(readings=sample, result=out)
            assert verify(text, result)["status"] == "verified"


def test_measurement_at_expanded_endpoint():
    text = "world,read:X,loss:A,loss:B\na,0,0,1\nb,1000000,1,0"
    data = planner.parse(text)
    result = planner.plan(data, 1, 1)
    answer = planner.decide(data, {"X": "1000001"}, 1, 1)
    assert answer["actions"] == ["B"]
    result["report"] = dict(readings={"X": "1000001"}, result=answer)
    verify(text, result)


def test_reject_incorrect_success_or_impossibility():
    t = scenarios.example("resonance")
    data = planner.parse(t)
    result = planner.plan(data, 1, "0.25", 3)
    verify(t, result)
    for field in ["limiting", "cuts", "frontier", "conflicts_by_size"]:
        bad = copy.deepcopy(result)
        bad["conservative"][field] = []
        with pytest.raises((ValueError, TypeError)):
            verify(t, bad)
    result = planner.plan(data, 1, "0.25", 1)
    assert verify(t, result)["conclusion"] == "impossible"
    result["optimistic"]["witness"]["shared"]["Start"] = "3"
    with pytest.raises(ValueError):
        verify(t, result)


def test_held_out_transfer_and_deceptive_pass():
    trial = scenarios.example("trials")
    cases = planner.parse(trial)
    for key, passed, outside, escaped in [
        ("resonance", 479, 521, 166),
        ("bands", 1000, 0, 19),
        ("drift", 1000, 0, 0),
    ]:
        src = scenarios.example(key)
        table = planner.parse(src)
        result = planner.plan(table, 1, "0.25", 6)
        scores = challenge(table, result, cases)
        result["test"] = scores
        assert scores["totals"] == dict(
            passed=passed, failed=0, outside=outside, refused=0, unresolved=0
        )
        assert scores["escaped"] == escaped
        assert verify(src, result, trial)["status"] == "verified"
        result["test"]["escaped"] += 1
        with pytest.raises(ValueError, match="test outcomes"):
            verify(src, result, trial)
        with pytest.raises(ValueError, match="disjoint"):
            challenge(table, result, table)


def test_arbitrary_new_input_abstention_and_loss():
    source = planner.parse("world,read:X,loss:A,loss:B\nx1,1,7,8\nx2,2,8,4")
    cases = planner.parse("world,read:X,loss:A,loss:B\ny1,1,9,6\ny2,3,6,7")
    record = planner.plan(source, 8, ".1")
    result = challenge(source, record, cases)
    assert result["totals"]["failed"] == result["totals"]["outside"] == 1
    assert result["worst"]["world"] == "y1"


def test_javascript_decision_parity():
    if not shutil.which("node"):
        pytest.skip("Node needed for JavaScript comparison")
    rows = []
    rng = random.Random(22903)
    for _ in range(260):
        text = random_table(rng)
        args = [
            str(rng.randrange(-1, 5)),
            str(rng.random())[:7],
            rng.randrange(4),
            rng.randrange(3),
        ]
        t = planner.parse(text)
        result = planner.plan(t, *args)
        q = {s.name: "0.01" for s in t.sensors if s.ready <= args[2]}
        response = planner.decide(t, q, *args[:3])
        rows.append(dict(text=text, args=args, expected=result, q=q, response=response))
    for key in scenarios.EXAMPLES:
        if key == "trials":
            continue
        text = scenarios.example(key)
        args = list(recipe(key)) + [0]
        t = planner.parse(text)
        result = planner.plan(t, *args)
        rows.append(
            dict(
                text=text,
                args=args,
                expected=result,
                q={},
                response=planner.decide(t, {}, *args[:3]),
            )
        )
    javascript = """
const planner=require('./leviathan/web/planner.js'),assert=require('node:assert/strict')
for(const row of JSON.parse(require('node:fs').readFileSync(0,'utf8'))){
 const t=planner.parse(row.text)
 assert.deepEqual(planner.plan(t,...row.args),row.expected)
 assert.deepEqual(planner.decide(t,row.q,...row.args),row.response)
}
"""
    subprocess.run(
        ["node", "-e", javascript],
        input=json.dumps(rows),
        text=True,
        cwd=ROOT,
        check=True,
        timeout=240,
    )
