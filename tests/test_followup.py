"""Independent follow-up checks, including closed boundaries and altered inputs."""

import pytest

from leviathan import planner, remedy
from verification import followup_check as study


def test_selection_and_joint_report():
    cases, pilot, critical = study.selection()
    assert critical["revised"]["total"] == 612
    assert critical["moved"]["total"] == 590
    assert critical["lost"] == 50 and critical["gained"] == 28
    assert critical["retained"] == 562
    assert cases["revised"] == [18, 26, 114, 312, 360]
    assert cases["moved"] == [72, 348, 372, 664]
    assert len(cases["alternative"]) == 11
    assert len(set().union(*cases.values())) == 16
    assert pilot["worlds"] == [112, 312]
    assert pilot["optimistic"] == pilot["conservative"] == ["A1", "A2"]
    table = planner.parse(remedy.example("moved-five"))
    report = {f"G{i + 1}": planner.decimal(v) for i, v in enumerate(pilot["report_um"])}
    decision = planner.decide(table, report, 8, "0.55", 0)
    assert decision["compatible"] == ["112", "312"]
    assert set(decision["actions"]) == {"A1", "A2"}
    for w in pilot["worlds"]:
        for bounds, r in zip(table.rows[w].readings, pilot["report_um"], strict=True):
            assert max(abs(v - r) for v in bounds) <= 550000


def test_complete_waves_and_changed_fields(tmp_path):
    # Partial waves to either side are deliberately larger.
    assert study.wave([30, 0, 4, 1, -4, 0, 2, -1, 3, -20]) == 8
    assert study.wave([-2, 0, 1, 3, -3]) == 0
    (tmp_path / "96-8-A2.json").write_text('{"data":{},"sha256":"changed"}')
    with pytest.raises(ValueError, match="fingerprint"):
        study.measure(tmp_path, {}, 96, 8, "A2")


def test_shared_site_threshold_and_tie_rule():
    def view():
        return {key: [7.0] * 625 for key in study.COMMANDS}

    views = {k: view() for k in study.VIEWS}
    for v in views.values():
        v["untreated"][6] = 8
        v["A1"][6] = v["A2"][6] = 10
        v["A1"][1] = v["A2"][1] = 9
        for i in [2, 8, 25]:
            v["A1"][i] = v["A2"][i] = 8
    views["dense"]["A1"][1] = 7.9
    result = study.challenge(views)
    assert result["persistent"] == {"A1": [2, 8, 25], "A2": [1, 2, 8, 25]}
    assert result["joint"] == {"index": 2, "site": [158, -84], "minimum": 8.0}
    assert result["views"]["dense"]["A1"]["maximum"] == 10
    assert result["views"]["dense"]["A1"]["worst"] == [2, 7.0, 8]


def test_followup_evidence():
    score = study.verify()
    assert score["alternate"]["fields"] == 64
    assert score["alternate"]["overlap"] == 31
    coarse = score["patch"]["views"]["coarse"]
    assert len(coarse["A2"]["added"]) == 24
    assert coarse["A2"]["center"] < 8 < coarse["A2"]["maximum"]
    assert coarse["A2"]["peak"] == 375
    assert not coarse["A1"]["added"]
    assert "A2" not in score["pilot"]["remaining"]
    for key in ("coarse", "fine"):
        assert 114 in score["alternate"][key]["revised"]["failed"]


def test_reject_tampered_selection_or_summary():
    alternate = study.transfer.read("alternate.json")
    cases = alternate["cases"]
    broken = {**cases, "moved": cases["moved"][1:]}
    with pytest.raises(ValueError, match="selection"):
        study.alternate(alternate, broken, None)
    patch = study.transfer.read("patch.json")
    # On the 96 grid the earlier 628-site peak is exactly at patch centre.
    patch["records"][2]["height"][312] -= 0.1
    with pytest.raises(ValueError, match="survey peak"):
        study.patch(patch, alternate, None, None)
    row = next(r for r in alternate["coarse"] if r["command"] == "A1" and r["word"] == 114)
    row["inner"] += 0.01
    with pytest.raises(ValueError, match="Prior result"):
        study.alternate(alternate, cases, None)
