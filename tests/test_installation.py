"""Checks using the physical pilot, including simultaneous installation errors."""

import itertools

import numpy as np
import pytest

from leviathan import planner, remedy, twins
from leviathan.evidence import CHECKS
from leviathan.placement_audit import check_branches, check_traces
from leviathan.records import read

RECORD = read(CHECKS / "setup-error.json")


def test_enclosures_contain_independent_direct_observations():
    sea = twins.packet()
    signs = twins.sign_table(sea.groups)[:, sea.group]
    rng = np.random.default_rng(394)
    for name, data in RECORD["layouts"].items():
        sites = np.asarray(data["sites_mm"]) / 1000
        intervals = np.asarray(data["levels_um"]) / 1e6
        assert len(sites) == (7 if name == "extended" else 5)
        offsets = np.r_[
            list(itertools.product([-1, 1], repeat=3)), rng.uniform(-1, 1, size=(12, 3))
        ]
        for u, v, t in offsets:
            east, north = (sites + np.array([u, v]) * data["mm"] / 1000).T
            even, odd = sea.components(east, north, -75 + t * data["us"] / 1e6)
            values = even[:, None] + odd @ signs.T
            assert np.all(intervals[:, :, 0] <= values)
            assert np.all(values <= intervals[:, :, 1])
        assert data["minimum_um"] > 2 * data["error_um"]
        for j, branch in enumerate(read(CHECKS / "after-move.json")["branches"]):
            assert set(data["compatible"][j]) <= set(branch["worlds"])


def test_actual_calibration_fault_does_not_need_uncertain_losses():
    sea = twins.packet()
    table = planner.parse(remedy.example("moved-five"))
    actions = [
        {k for k, (lo, _) in enumerate(table.rows[w].losses) if lo < 8_000_000}
        for w in (48, 824)
    ]
    assert actions[0].isdisjoint(actions[1])
    for key in ("west", "late"):
        sites = np.array(RECORD["layouts"]["precise"]["sites_mm"]) / 1000
        if key == "west":
            sites[1, 0] -= 0.004
        pilot = -75 + (0.00025 if key == "late" else 0)
        report = np.asarray(RECORD["attacks"][key]) / 1e6
        for w in (48, 824):
            eta = sea.surface(*sites.T, pilot, twins.sign_table(10)[w, sea.group])
            assert np.max(abs(eta - report)) <= 0.55


def test_traces_and_selection_detect_tampered_results():
    data = read(CHECKS / "outside-wave.json")
    trace = read(CHECKS / "outside-check.json")
    check_traces(data, trace)
    peak = data["records"][0]["waves"][0]["crest"]
    data["records"][0]["levels"][0][peak] += 0.001
    with pytest.raises(ValueError, match="complete wave"):
        check_traces(data, trace)
    result = read(CHECKS / "after-check.json")
    result["fine"][1]["failed"].append(112)
    with pytest.raises(ValueError, match="post-move"):
        check_branches(read(CHECKS / "after-move.json"), result)
