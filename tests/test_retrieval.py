"""Test clock diagnostics, numerical acquisition and portable replays."""

from __future__ import annotations

import copy
import itertools
import json
import math
import random
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from leviathan import acquisition as ac
from leviathan import diagnose, laser, retrieve
from leviathan.evidence import CHECKS, RECEIPTS
from leviathan.records import read
from leviathan.sampling import SCALE
from leviathan.sampling_trial import INITIAL
from leviathan.survey_audit import archive_checks
from verification.clock_pattern import inspect

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "work/raw"


def browser(source, args):
    if not shutil.which("node"):
        pytest.skip("The portable check needs Node")
    res = subprocess.run(
        ["node", "-e", source],
        input=json.dumps(args),
        text=True,
        capture_output=True,
        cwd=ROOT,
        check=True,
    )
    return json.loads(res.stdout)


def test_reproduce_model_and_empty_outcome():
    data = read(CHECKS / "selection.json")
    assert data["sources"] == ac.sources() and data["chosen"] == "both"
    np.linalg.cholesky(ac.model(data["correlation"]))
    assert ac.evaluate([], {}) == dict(
        groups=0, positive=0, scores={}, reason="No initially observed complete wave"
    )
    for z in (np.zeros(101), np.full(101, np.nan), np.arange(100)):
        with pytest.raises(ValueError):
            ac.correlation(z)
    for matrix in ([1, 2], [np.inf] * 101):
        with pytest.raises(ValueError):
            ac.model(matrix)
    vector = np.random.default_rng(21).normal(size=207)
    raw = vector - vector.mean()
    expected = np.correlate(raw, raw, "full")[206:307]
    np.testing.assert_allclose(ac.correlation(vector), expected / expected[0], atol=1e-12)


@pytest.mark.parametrize("policy", ["learned", "spline"])
@pytest.mark.parametrize("center", [False, True])
def test_only_answers_to_previous_requests_can_change_the_next_one(policy, center):
    text = retrieve.example()
    rows = text.strip().splitlines()
    selected = set(INITIAL)
    for budget in range(5):

        def masked(fill):
            return "\n".join(
                [rows[0]]
                + [
                    s if j in selected else s.split(",")[0] + "," + fill
                    for j, s in enumerate(rows[1:])
                ]
            )

        expected = retrieve.retrieve(text, policy=policy, budget=budget, center=center)
        for fill in ("", "-125.123456789", "NaN", "987654321.23"):
            assert (
                retrieve.retrieve(masked(fill), policy=policy, budget=budget, center=center)
                == expected
            )
        if budget < 4:
            assert expected["status"] == "request"
            pending = retrieve.retrieve(masked(""), policy=policy, budget=4, center=center)
            assert pending["next"] == expected["next"] and pending["used"] == budget + 26
            assert expected["next"]["index"] not in selected
            selected.add(expected["next"]["index"])
    assert len(selected) == 30 and expected["status"] == "complete"


def test_reference_frozen_and_schedule():
    lines = retrieve.example().splitlines()
    text = "\n".join(
        [lines[0], "-4,", "-1,"]
        + [f"{row.split(',')[0]},{float(row.split(',')[1]) + 10:.7f}" for row in lines[1:]]
    )
    assert retrieve.retrieve(text, start=2)["status"] == "ineligible"
    a = retrieve.retrieve(text, start=2, center=True, budget=4, score=True)
    b = retrieve.retrieve(retrieve.example(), center=True, budget=4, score=True)
    assert a["initial_m"] == b["initial_m"] and a["height_m"] == b["height_m"]
    assert all(
        s["index"] == r["index"] + 2 for s, r in zip(a["requests"], b["requests"], strict=True)
    )
    assert a["reference_m"] == retrieve.retrieve(text, start=2, center=True)["reference_m"]
    assert a["all_rows_m"] == "1.9576728"


def test_invalid_inputs_have_no_implicit_repair():
    lines = retrieve.example().splitlines()
    for index, value in [
        (1, "0,"),
        (2, "1,1"),
        (0, "time_s,elevation_m,error_m"),
        (3, "0.8,inf"),
        (3, "0.91,1"),
    ]:
        rows = lines.copy()
        rows[index] = value
        with pytest.raises(ValueError):
            retrieve.retrieve("\n".join(rows))
    for options in (dict(budget=-1), dict(start=2), dict(policy="unsafe"), dict(budget=5)):
        with pytest.raises(ValueError):
            retrieve.retrieve(retrieve.example(), **options)
    with pytest.raises(ValueError, match="Scoring"):
        retrieve.retrieve(retrieve.example().replace(lines[2], "0.4,"), score=True)
    for text in ("time_s,elevation_m\n0,1\n1,", "time_s,elevation_m\n0,1\n1,NaN\n2,1"):
        with pytest.raises(ValueError):
            diagnose.diagnose(text, 1)


def test_reversal_matches_all_deletion_sets_and_preserves_groups():
    rng = random.Random(720)
    for n in range(1, 10):
        for _ in range(48):
            z = [rng.randint(-3, 3) for _ in range(n)]
            total = sum(z)
            actual = next(
                (
                    k
                    for k in range(1, n)
                    if any(total * (total - sum(c)) < 0 for c in itertools.combinations(z, k))
                ),
                None,
            )
            assert diagnose.reversal(z) == actual
    result = diagnose.summarize([(0, 0, 10), (1, 9, 0), (25, 0, 2)])
    assert result["reverse_blocks"] == 1 and result["reverse_groups"] is None
    assert diagnose.reversal([2, -1, 1]) == 2
    assert diagnose.reversal([2, -2]) is None


def test_episodes_are_clocked_on_the_original_grid():
    s = SCALE
    x = [-s, 5 * s, -s, 5 * s, None, 5 * s, -s, 5 * s, -s, 5 * s]
    a = diagnose.audit(x, 2 * s, threshold=4 * s)
    assert a["high"]["spacing"] == dict(samples=2, seconds="4", phase=1)
    assert a["high"]["runs"] == 5 and a["high"]["censored"] == 2
    assert a["high"]["closed_spacing"] == a["high"]["spacing"]
    assert a["hits"] == 2 and a["high"]["touching_hits"] == 2
    assert a["high"]["required_acceleration_m_s2"] == "3"
    assert (
        diagnose.audit(x, 2 * s, threshold=4 * s, error=s)["high"]["required_acceleration_m_s2"]
        == "2"
    )
    y = [None, 5 * s, 5 * s, None, 0, None, 5 * s, 5 * s]
    b = diagnose.audit(y, s, threshold=s)["high"]
    assert b["runs"] == 2 and b["samples"] == 4 and b["required_acceleration_m_s2"] is None
    assert b["spacing"] is None


def test_yura_centering_is_invariant_to_hidden_values():
    x = np.array([math.sin(i / 2.9) + 12 for i in range(101)])
    y = x.copy()
    y[[i for i in range(101) if i not in INITIAL]] = 5
    assert not ac.population(x, SCALE)[0]
    a, b = (ac.population(z, SCALE, center=True)[0][0] for z in (x, y))
    assert [a.values[i] for i in INITIAL] == [b.values[i] for i in INITIAL]


def test_diagnostic_uses_every_row_and_reports_clocked_reversal():
    text = diagnose.example()
    a = diagnose.diagnose(text, 8, compare=True)
    assert (a["missing"], a["rows"], a["hits"]) == (11, 1010, 6)
    assert a["high"]["spacing"] == dict(samples=160, phase=159, seconds="64")
    assert a["comparison"]["all"]["winner"] == "spline"
    assert a["comparison"]["without_high"]["winner"] == "learned"
    assert a["comparison"]["skipped"]["missing"] == 1


def test_acquisition_and_diagnostic_match_js():
    rng = random.Random(7123)
    cases = [diagnose.example()]
    for k in [5, 17, 19, 23]:
        cases.append(
            "time_s,elevation_m\n"
            + "\n".join(
                f"{i - 113},{math.sin(i * math.tau / k) + 0.3 * math.cos(i / 3) + rng.random() * 0.25:.8f}"
                for i in range(202)
            )
        )
    js = browser(
        """
const fs=require('fs'),a=require('./leviathan/web/archive.js'),c=require('./leviathan/web/recordcheck.js')
const selection=require('./verification/selection.json')
const cases=JSON.parse(fs.readFileSync(0,'utf8'))
Promise.all(cases.map(async text=>({
  clock:await c.diagnose(text,{threshold:'8',selection}),
  reads:[true,false].map(center=>a.replay(a.parse(text),selection,{budget:4,policy:'learned',score:true,center})),
}))).then(out=>console.log(JSON.stringify(out)))
""",
        cases,
    )
    for data, text in zip(js, cases, strict=True):
        assert data["clock"] == diagnose.diagnose(text, 8, compare=True)
        for center, out in zip([True, False], data["reads"], strict=True):
            py = retrieve.retrieve(text, budget=4, center=center, score=True)
            assert out == {k: py[k] for k in out}


def test_gaussian_gain_matches_scipy():
    args = [-10, -7, -4, -3, -2.99, -2, -1, -0.1, 0, 0.5, 1.7, 2.99, 3, 7, 10]
    js = browser(
        """const a=require('./leviathan/web/archive.js')
    console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0)).map(t=>a.gain(t,1))))""",
        args,
    )
    np.testing.assert_allclose(
        js, ac.expected_positive(np.array(args), np.ones(len(args))), rtol=1e-11, atol=1e-15
    )


def test_archive_receipts_challenge_relabeling():
    keys = ["selection", "acquisition", "clock_raw", "clock_study", "laser"]
    d = {k: read(CHECKS / RECEIPTS[k]) for k in keys}
    archive_checks(d)
    for path in [
        ["selection", "chosen"],
        ["clock_raw", "gfaks89.dat", "hits"],
        ["laser", "results", "sea.dat", "scores", "both", "misses"],
        ["clock_study", "cases", "gfaks89.dat", "comparison", "all", "blocks"],
        ["acquisition", "reports", "ewdm", "scores", "spline", "wins"],
    ]:
        altered = copy.deepcopy(d)
        y = altered
        for k in path[:-1]:
            y = y[k]
        y[path[-1]] = 12345
        with pytest.raises(ValueError):
            archive_checks(altered)


@pytest.mark.skipif(
    not all((RAW / n).exists() for n in laser.INPUTS), reason="Local WAFO inputs absent"
)
def test_raw_clock_study_and_browser_on_untouched_records():
    assert inspect(RAW) == read(CHECKS / "clock-raw.json")
    paired = read(CHECKS / "clock-study.json")["cases"]
    for name, item in paired.items():
        # Convert source units, retaining all measured values and time slots.
        points = np.loadtxt(RAW / name)
        text = "time_s,elevation_m\n" + "\n".join(f"{t:.9f},{z:.9f}" for t, z in points)
        assert diagnose.diagnose(text, "13.6") == item["clock"]
        b = browser(
            """
const c=require('./leviathan/web/recordcheck.js'),fs=require('fs')
const selection=require('./verification/selection.json')
c.diagnose(JSON.parse(fs.readFileSync(0)),{threshold:'13.6',selection}).then(x=>console.log(JSON.stringify(x)))
""",
            text,
        )
        comparison = b.pop("comparison")
        assert b == item["clock"]
        assert all(comparison[k] == v for k, v in item["comparison"].items())
        # Compare every individual request. Agreement of totals could hide cancellations.
        blocks, _, _ = laser.blocks(points, laser.CADENCE[name])
        selection = read(CHECKS / "selection.json")
        kernel = ac.model(selection["correlation"])
        actual = browser(
            """
const archive=require('./leviathan/web/archive.js')
const selection=require('./verification/selection.json')
const [dt,rows]=JSON.parse(require('fs').readFileSync(0))
console.log(JSON.stringify(rows.map(z=>['learned','spline'].map(policy=>{
  const grid=z.map((v,i)=>({t:BigInt(i)*BigInt(dt),z:BigInt(v)}))
  const r=archive.replay(grid,selection,{policy,budget:4})
  return [r.requests.map(q=>q.index),r.height_m]
}))))
""",
            [laser.CADENCE[name], [x.values for x in blocks]],
        )
        from leviathan.sampling import decimal

        for block, out in zip(blocks, actual, strict=True):
            for rule, result in zip(("both", "spline"), out, strict=True):
                height, indices = ac.recover(block, rule, kernel)
                assert result == [indices, decimal(height)]


def test_trivial_common_period_is_suppressed():
    z = [1, 0, 1, 0, 0, 1, 0]
    high = diagnose.recurrence(z, 1, SCALE, 0)
    assert high["runs"] == 3 and high["spacing"] is None and high["closed_spacing"] is None
