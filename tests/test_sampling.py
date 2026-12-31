"""Check bounds against known trajectories, counterexamples and a second implementation."""

from __future__ import annotations

import json
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from leviathan import sampling as sp
from leviathan.evidence import CHECKS
from leviathan.records import read
from leviathan.sampling_trial import spline
from leviathan.spline_query import select

ROOT = Path(__file__).resolve().parents[1]
S = sp.SCALE


def fixture():
    return sp.example(read(CHECKS / "sampling-trace.json"))


def test_hidden_wave_and_one_extra_reading():
    data = sp.parse(fixture())
    piece = dict(threshold=8, curvature="4.2", stride=64)
    proof = read(CHECKS / "between-receipt.json")
    blind = sp.check(data, **piece)
    assert blind["result"]["status"] == "unresolved" and blind["initial"] == 289
    assert blind["next_index"] == proof["extra_index"]
    assert blind["next_time_s"] == proof["extra_time_s"]
    assert sp.check(data, **piece, budget=1)["result"]["lower_m"] == sp.decimal(
        proof["original_lower_nm"]
    )
    assert sp.check(data, **piece, budget=30, strategy="bisect")["used"] == 297
    for stride in [64, 32, 16]:
        assert (
            sp.check(data, threshold=8, curvature="4.2", stride=stride)["result"]["status"]
            == "unresolved"
        )
    assert (
        sp.check(data, threshold=8, curvature="4.2", stride=8)["result"]["status"] == "reached"
    )


@pytest.mark.parametrize("strategy", ["turning", "bisect", "spline", "uniform"])
def test_queries_cannot_read_hidden_values(strategy):
    data = sp.parse(fixture())
    options = dict(threshold=8, curvature="4.2", stride=64, strategy=strategy)
    expected = sp.check(data, **options)
    altered = [
        v if i % 64 == 0 else sp.Sample(v.t, -13 * S, 11 * S) for i, v in enumerate(data)
    ]
    assert expected["next_index"] is not None and sp.check(altered, **options) == expected
    altered[expected["next_index"]] = data[expected["next_index"]]
    assert sp.check(altered, **options, budget=1) == sp.check(data, **options, budget=1)


def test_monotone_segments_and_missing_crossings():
    line = [sp.Sample(i * S, i * S) for i in range(-4, 6)]
    assert sp.check(line, threshold=1, curvature=0)["result"]["upper_m"] == "0"
    # The zero knots do not hide a second crossing because of the slope bounds.
    data = [sp.Sample(i * S, round(math.sin(i / 4 * math.pi) * S), 2) for i in range(-2, 12)]
    match = sp.check(data, threshold="1.9", curvature=".62")
    assert match["result"]["status"] == "reached"
    assert match["result"]["complete_intervals"] == 1
    assert sp.check(data, threshold=2, curvature=0)["result"]["status"] == "inconsistent"
    sparse = [data[0], data[-1]]
    r = sp.check(sparse, threshold=2, curvature=1)
    assert r["result"]["status"] == "unresolved"
    assert r["next_index"] is None and r["next_interval_s"] == ["-2", "11"]


def test_enclosures_contain_exact_waves_on_irregular_grids():
    rng = random.Random(35804)
    decisions = set()
    for n in range(160):
        period = rng.uniform(1.7, 4.6)
        a = rng.uniform(0.2, 4)
        phase = rng.uniform(0, 2 * math.pi)
        omega = 2 * math.pi / period
        offset = a * rng.uniform(-0.85, 0.85)
        curve = sp.decimal(math.ceil(a * omega**2 * S) + 2)
        target = 2 * a
        ts = [0, *sorted(rng.sample(range(1, 12 * S), rng.randrange(6, 260))), 12 * S]
        data = []
        for t in ts:
            known = offset + a * math.sin(omega * (t / S) + phase)
            radius = rng.randint(1, 1000 if n % 2 == 0 else 100000000)
            measured = round(known * S) + rng.randint(-radius + 1, radius - 1)
            data.append(sp.Sample(t, measured, radius))
        result = sp.check(
            data,
            threshold=sp.decimal(round(S * a * (1.91 if n % 3 else 2.15))),
            curvature=curve,
        )["result"]
        decisions.add(result["status"])
        assert result["status"] != "inconsistent"
        assert float(result["lower_m"]) <= target <= float(result["upper_m"])
    assert {"below", "unresolved", "reached"} <= decisions


def test_peak_on_concave_arc_and_flat_segment():
    for a, b, k in [(5, 5, 0), (5, -8, 7), (-1, 2, 17), (15, -10, 100), (-10, -10, 99)]:
        answer = sp.cap(a, b, k)
        assert answer >= max(a, b)
        assert all(
            (a * (1000 - u) + b * u) * 1000 + k * u * (1000 - u) <= answer * 10**6
            for u in range(1001)
        )


@pytest.mark.parametrize(
    "text",
    [
        "",
        "time_s,elevation_m\n0,1\n0,1",
        "time_s,elevation_m\n0,1\n1,NaN",
        "time_s,elevation_m,error_m\n1,3,-2\n2,1,0",
        "time_s,elevation_m\n0,1\n0.0000000001,1",
        "a,b\n0,1\n1,2",
    ],
)
def test_malformed_data(text):
    with pytest.raises(ValueError):
        sp.parse(text)


def examine_inputs():
    rng = random.Random(402)
    for n in range(48):
        times = sorted(rng.sample(range(-120 * 10**6, 30 * 10**6), rng.randrange(8, 60)))
        text = (
            sp.HEADER
            + ",error_m\n"
            + "".join(
                f"{sp.decimal(t * 1000)},{sp.decimal(rng.randrange(-S, S))},{sp.decimal(rng.randrange(S // 100))}\n"
                for t in times
            )
        )
        yield (
            text,
            dict(
                threshold="1.5",
                curvature="4.2",
                stride=n % 5 + 2,
                budget=n % 7,
                strategy=("uniform", "turning", "bisect", "spline")[n % 4],
            ),
        )
    for strategy in ("turning", "spline", "bisect", "uniform"):
        yield (
            fixture(),
            dict(threshold="8", curvature="4.2", stride=64, budget=9, strategy=strategy),
        )


def test_spline_policy_agrees_on_irregular_knots():
    for text, opts in examine_inputs():
        if opts["strategy"] != "spline":
            continue
        row = sp.parse(text)
        seen = {i: v for i, v in enumerate(row) if i % opts["stride"] == 0}
        seen[len(row) - 1] = row[-1]
        times = [s.t for s in row]
        for _ in range(3):
            a = select(times, seen)
            if a is None:
                break
            assert a == spline(times, seen)
            seen[a] = row[a]


@pytest.mark.skipif(
    not shutil.which("node"), reason="Node is needed for the browser calculations"
)
def test_javascript_interval_and_acquisition_parity():
    cases = list(examine_inputs())
    code = """const s=require('./leviathan/web/sampling.js')
const inputs=JSON.parse(require('fs').readFileSync(0,'utf8'))
console.log(JSON.stringify(inputs.map(([text,options])=>s.check(s.parse(text),options))))"""
    results = json.loads(
        subprocess.check_output(
            ["node", "-e", code], input=json.dumps(cases), text=True, cwd=ROOT
        )
    )
    for (text, options), result in zip(cases, results, strict=True):
        assert sp.check(sp.parse(text), **options) == result


def test_command_rechecks_results_and_rejects_tampering(tmp_path):
    csv = tmp_path / "trace.csv"
    csv.write_text(fixture())
    proof = tmp_path / "decision.json"
    cmd = [sys.executable, "-B", "-m", "leviathan", "inspect", str(csv)]
    subprocess.run(
        [
            *cmd,
            "--threshold",
            "8",
            "--curvature",
            "4.2",
            "--budget",
            "1",
            "--stride",
            "64",
            "--out",
            str(proof),
        ],
        cwd=ROOT,
        check=True,
    )
    view = json.loads(
        subprocess.check_output([*cmd, "--check", str(proof)], cwd=ROOT, text=True)
    )
    assert view["status"] == "verified"
    obj = read(proof)
    obj["history"][1]["added"] += 1
    proof.write_text(json.dumps(obj))
    assert (
        subprocess.run([*cmd, "--check", str(proof)], cwd=ROOT, capture_output=True).returncode
        != 0
    )


def test_disjoint_slope_ranges_beyond_adjacent_segments():
    data = [sp.Sample(i * S, i * i, 1) for i in range(6)]
    assert sp.audit(data, 1000, 0, 0)[0]["status"] == "below"
    report = sp.check(data, threshold=".000001", curvature="0")["result"]
    assert report["status"] == "inconsistent"
    assert len(report["conflict_s"]) == 3
    assert (
        sp.check(data, threshold=1, curvature=".000000002")["result"]["status"]
        != "inconsistent"
    )


def test_linear_time_hull_matches_every_triple():
    from itertools import combinations

    rng = random.Random(38194)
    seen = set()
    for m in range(220):
        xs = sorted(rng.sample(range(-30, 30), rng.randrange(3, 13)))
        y = [rng.randrange(-400, 400) for x in xs]
        z = [sp.Sample(x * S, v, rng.randrange(6)) for x, v in zip(xs, y, strict=True)]
        a = m % 40
        error = m % 21
        violated = False
        for p, q, r in combinations(z, 3):
            left = (q.t - p.t) // S
            right = (r.t - q.t) // S
            for sign in (1, -1):
                chord = (sign * p.z + p.error + error) * right + (
                    sign * r.z + r.error + error
                ) * left
                middle = (sign * q.z - q.error - error) * (left + right)
                if 2 * (middle - chord) > a * left * right * (left + right):
                    violated = True
        assert bool(sp.inconsistent(z, a, error)) == violated
        seen.add(violated)
    assert seen == {True, False}
