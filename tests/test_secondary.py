"""Reconstruct the limited wider objective and the placement search."""

import itertools

import numpy as np
import pytest

from leviathan.evidence import CHECKS
from leviathan.planner import decide, parse, plan
from leviathan.rechecks import check
from leviathan.records import read
from leviathan.safeguard import example
from scripts.reposition import locate
from verification.panel import verify


def test_relocated_design():
    cases = {"fixed": None, "retain": 3, "relocate": 2}
    for key, expected in cases.items():
        csv = example(key)
        table = parse(csv)
        result = plan(table, 8, "0.55")
        verified = verify(csv, result)
        if expected is None:
            assert verified["conclusion"] == "impossible"
        else:
            assert verified["conclusion"] == "guaranteed"
            assert result["conservative"]["frontier"][0]["cost"] == expected
            assert result["conservative"]["conflicts_by_size"] == [0, 249, 171]
            assert plan(table, 8, ".55", missing=1)["status"] == "impossible"
            q = table.rows[399]
            observed = {
                s.name: f"{pair[0] / 1e6:.6f}"
                for s, pair in zip(table.sensors, q.readings, strict=True)
            }
            assert decide(table, observed, 8, "0.55")["actions"] == ["Unchanged"]


def test_replay_safeguards_and_mutated_heights():
    records = read(CHECKS / "replays.json")
    survey = read(CHECKS / "survey.json")
    focus = read(CHECKS / "grid-152.json")
    expected = read(CHECKS / "redeploy-receipt.json")["veto"]
    assert check(records, survey, focus) == expected
    locations = {}
    for row in records["entries"]:
        data = row["fields"]
        for name in ("A", "B"):
            mask = (np.array(data[name]["height"]) >= 8) & (
                np.array(data["untreated"]["height"]) < 8
            )
            idx = (row["word"], name)
            points = np.flatnonzero(mask).tolist()
            assert points == locations.setdefault(idx, points)
    records["entries"][0]["fields"]["A"]["height"][15][12] = 0
    with pytest.raises(ValueError):
        check(records, survey, focus)


def test_pair_search_matches_exhaustive_small_grids():
    rng = np.random.default_rng(140)
    for n in range(2, 20):
        scores = rng.integers(0, 12, size=(int(rng.integers(1, 12)), n))
        for cutoff in (0, 5, 10, 12):

            def eligible(i, j, scores=scores, cutoff=cutoff):
                return np.all(scores[:, [i, j]].max(1) > cutoff)

            possible = any(eligible(i, j) for i, j in itertools.combinations(range(n), 2))
            proposed = locate(scores, cutoff)
            assert possible == (proposed is not None)
            if possible:
                assert proposed[0] != proposed[1] and eligible(*proposed)
