"""Regression and discrimination tests for the linear and nonlinear comparisons."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from leviathan import adjustment, guard_study, sampling_trial, survey_menu
from leviathan.evidence import CHECKS, load_bundle
from leviathan.planner import parse, plan
from leviathan.records import read
from leviathan.survey_audit import verify_survey
from verification.panel import verify

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("name", "conclusion", "count"),
    [
        ("perfect", "impossible", None),
        ("oracle", "impossible", None),
        ("unavailable", "impossible", None),
        ("between", "impossible", None),
        ("sampled", "guaranteed", 6),
        ("adjusted", "guaranteed", 6),
        ("dual", "guaranteed", 6),
        ("veto1", "impossible", None),
        ("veto2", "guaranteed", 6),
        ("single", "guaranteed", 6),
        ("ceiling", "guaranteed", None),
    ],
)
def test_matched_design(name, conclusion, count):
    csv = survey_menu.example(name)
    t = parse(csv)
    error = ".645939" if name == "ceiling" else ".55"
    r = plan(t, 8, error, 0)
    assert r["status"] == conclusion
    if count:
        assert r["conservative"]["frontier"][0]["cost"] == count
    if name in ("single", "dual"):
        expected = read(CHECKS / "joint-receipt.json")[name]
        assert r["conservative"]["conflicts_by_size"] == [0, *expected["conflicts"]]
        assert set(r["conservative"]["limiting"]["worlds"]) == {
            str(i) for i in expected["limiting"]
        }
        assert verify(csv, r)["status"] == "verified"
    if name in ("veto1", "veto2"):
        assert verify(csv, r)["status"] == "verified"
        if name == "veto1":
            assert r["optimistic"]["witness"]["worlds"] == ["5"]
    if name in ("perfect", "oracle"):
        assert not set(
            t.actions[j] for j, b in enumerate(t.rows[128].losses) if b[0] < 8000000
        ) & set(t.actions[j] for j, b in enumerate(t.rows[384].losses) if b[0] < 8000000)
    if name == "between":
        assert r["optimistic"]["witness"]["worlds"] == ["296"]
    if name == "ceiling":
        assert plan(t, 8, ".645941")["status"] == "impossible"


def test_planned_displacement_challenge():
    earlier = read(CHECKS / "adjustment.json")
    assert earlier["sources"] == adjustment.identity()
    assert earlier["comparison"] == adjustment.summary(earlier["fields"])
    assert len(earlier["fields"]) == 36
    pressure, extra, jobs = guard_study.selection()
    assert len(jobs) == 272 and len(extra) == 16 and not set(pressure) & set(extra)
    assert len({i for i, k in jobs}) == 98
    for name in ("A", "B"):
        original = adjustment.command(name)
        for choice, edited in [("1", [16]), ("2", [16, 35])]:
            shift = guard_study.delays(name + choice)
            assert np.flatnonzero(original != shift).tolist() == edited
            assert np.max(np.abs(shift)) <= 0.26
    with pytest.raises(ValueError):
        guard_study.delays("A0")


def test_displaced_control_and_corruption():
    checks = load_bundle()["checks"]
    verify_survey(checks)
    assert checks["continuous"]["blocked"] == {"original": [5, 296], "67": [296], "68": []}
    assert checks["sites"]["extra"]["A68"][0]["height_um"][0] == 8000172
    assert checks["sites"]["extra"]["untreated"][0]["height_um"][1] < 8000000
    checks["retrieval"]["files"]["spotter-2021-flt.csv"]["methods"]["spline"]["false_calls"] = (
        100000
    )
    with pytest.raises(ValueError, match="retrieval"):
        verify_survey(checks)


def test_spotter_ingestion_and_reported_quality():
    data = ["1234,123.4,0,0,300,", "1567,123.8,0,0,-800,"]
    v, _ = sampling_trial.decode(data, True)
    assert v[1].t == 400000000 and v[0].z == 300000000
    assert sampling_trial.decode([data[0], data[1] + "V"], True)[1] == "marked"
    assert sampling_trial.decode([data[0], data[0]], True)[1] == "timing"
    assert sampling_trial.decode(["bad"], True)[1] == "malformed"
    for f in sampling_trial.INPUTS:
        assert f in read(CHECKS / "input-dates.json")["recordings"]


@pytest.mark.skipif(not shutil.which("node"), reason="Node is needed for interface tests")
def test_browser_tables_match_for_every_survey():
    program = """
const fs=require('node:fs')
global.Planner=require('./leviathan/web/planner.js')
const repair=require('./leviathan/web/repairview.js')
const checks=JSON.parse(fs.readFileSync('leviathan/web/evidence.js','utf8').slice('const Study = '.length,-2)).checks
const record=Object.fromEntries(Object.keys(repair.cases).map(k=>[k,{
 digest:require('node:crypto').createHash('sha256').update(repair.csv(k,checks)).digest('hex'),
 blocked:repair.list(k,checks).blocked
}]))
console.log(JSON.stringify(record))
"""
    r = json.loads(subprocess.check_output(["node", "-e", program], text=True, cwd=ROOT))
    assert set(r) == set(survey_menu.SCENARIOS)
    for k, v in r.items():
        assert v["digest"] == hashlib.sha256(survey_menu.example(k).encode()).hexdigest()
        assert v["blocked"] == {"between": [296], "unavailable": [5, 296], "veto1": [5]}.get(
            k, []
        )


def test_previously_unseen_measurement_schedule():
    # The quadratic experiment and the spline see only the same four
    # values. No choice may depend on the other two measurements.
    from leviathan.sampling import Sample
    from leviathan.sampling_trial import query

    times = [0, 321000000, 719000000, 1050000000, 1510000000, 1990000000]
    samples = [Sample(t, v) for t, v in zip(times, (-700, 1000, 5, -5, -500, 400), strict=True)]
    seen = {i: samples[i] for i in [0, 1, 4, 5]}
    for k in sampling_trial.RULES:
        assert query(times, seen, 1000, k) in (2, 3)


def test_full_control_comparison():
    from verification import transfer

    r = read(CHECKS / "guarded.json")
    proof = transfer.verify()
    assert proof == read(CHECKS / "control-check.json")
    assert len(r["coarse"]) == 272 and len(r["fine"]) == 34
    assert proof["coarse"]["2"]["added"] == 2
    assert proof["coarse"]["1"]["added"] == 2
    assert (4, "B2") in {tuple(v) for v in proof["vetoes"]}
    worlds = {w for w, _ in r["jobs"]}
    t = parse(survey_menu.example("veto2"))
    for word in worlds:
        for action, interval in zip(
            ("A2", "B2", "untreated"), t.rows[word].losses, strict=True
        ):
            if interval[1] < 8000000:
                assert [word, action] in r["jobs"]
                assert [word, action] not in proof["vetoes"]
    # Neither a shifted control site nor a duplicate can substitute for
    # the pre-specified paired comparison.
    failed = next(x for x in r["coarse"] if x["added"])
    failed["added"] = []
    with pytest.raises(ValueError, match="matched"):
        transfer.audit_rows(r["coarse"], r["jobs"])
