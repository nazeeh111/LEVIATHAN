"""Check proposed sensor changes, their adjacent failures and browser parity."""

import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from leviathan.alternatives import alternatives
from leviathan.planner import parse, plan
from leviathan.scenarios import example
from verification.panel import verify

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "key,limit,error,deadline,missing",
    [
        ("mixed", 8, ".39", 45, 0),
        ("resonance", 1, ".25", 1, 0),
        ("drift", 1, ".25", 6, 1),
        ("mixed250", 8, ".05", 35, 1),
        ("sign", 8, ".6", 0, 0),
        ("sign", 8, ".5", 0, 0),
        ("refined", 1, ".25", 3, 1),
    ],
)
def test_nearest_workable_change(key, limit, error, deadline, missing):
    text = example(key)
    t = parse(text)
    report = plan(t, limit, error, deadline, missing)
    proposed = alternatives(t, report)
    report["alternatives"] = proposed
    assert verify(text, report)["status"] == "verified"
    if key == "sign" and error == ".6":
        assert proposed[0]["revised"]["options"]["error"] == "0.571758"
        corrupt = copy.deepcopy(report)
        corrupt["alternatives"][0]["revised"]["options"]["error"] = "0.57175"
        with pytest.raises(ValueError):
            verify(text, corrupt)
    if key == "resonance":
        assert proposed[1]["revised"]["options"]["by"] == 2
        assert proposed[0]["revised"] is None
    if shutil.which("node"):
        js = """
const p=require('./leviathan/web/planner.js'), assert=require('node:assert/strict')
const [table,record]=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
assert.deepEqual(p.alternatives(p.parse(table),record),record.alternatives)
"""
        subprocess.run(
            ["node", "-e", js],
            cwd=ROOT,
            text=True,
            input=json.dumps([text, report]),
            check=True,
            timeout=240,
        )


def test_no_measurement_can_make_an_unsafe_action_work():
    text = "world,read:A,loss:X\nW,1,8"
    data = parse(text)
    record = plan(data, 8)
    record["alternatives"] = alternatives(data, record)
    assert not any(r["revised"] for r in record["alternatives"])
    assert verify(text, record)["conclusion"] == "impossible"
