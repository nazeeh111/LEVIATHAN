"""Regression tests for the post-patch compulsory comparisons."""

import pytest

from leviathan import retest
from verification import retest_check as study


def test_post_patch_states_and_selection():
    cases = study.selection()
    assert all(112 in ids and 312 in ids for ids in cases.values())
    assert len(cases["patch-five"]) == 16
    assert len(cases["balanced-five"]) == 22
    assert len(cases["precise-five"]) == 21
    assert len(cases["extended-seven"]) == 13
    plan = study.design(cases, study.followup_check.selection()[0])
    assert plan == retest.design()
    assert len(plan["jobs"]) == 52
    assert sorted({w for _, w, _ in plan["jobs"]}) == [
        16,
        24,
        120,
        144,
        280,
        328,
        329,
        342,
        344,
        376,
        409,
        464,
        920,
    ]


def test_aggregate_counts_only_forced_states():
    def row(w, inner, added):
        return dict(command="A1", word=w, inner=inner, added=added, wide_max=8.5)

    prior = [row(3, 8, []), row(8, 9, [22])]
    later = [row(1, 7, [1, 2]), row(2, 6, [])]
    cases = {"panel": [1, 2, 3]}
    stats = study.summarize(later, prior, cases)["panel"]
    assert stats == dict(count=3, failed=[1, 3], added=2, inner=8, outer=8.5)
    with pytest.raises(ValueError, match="Duplicate"):
        study.summarize(later, [*prior, later[0]], cases)


def test_retest_evidence_and_altered_prior(monkeypatch):
    score = study.verify()
    assert score["fields"] == 52 and score["overlap"] == 9
    result = study.transfer.read("retest.json")
    source = study.transfer.read
    row = next(r for r in result["coarse"] if r["word"] == 16 and r["command"] == "A1")
    row["inner"] += 0.01
    monkeypatch.setattr(
        study.transfer, "read", lambda name: result if name == "retest.json" else source(name)
    )
    with pytest.raises(ValueError, match="Different earlier field"):
        study.verify()
