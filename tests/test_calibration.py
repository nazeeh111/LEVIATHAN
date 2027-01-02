"""Check the critical corner at each millimetre boundary by direct propagation."""

import numpy as np
import pytest

from leviathan import calibrated, indispensable, planner, twins
from leviathan.evidence import CHECKS
from leviathan.records import read


@pytest.mark.parametrize(
    "key,name,radius",
    [
        ("balanced", "tight-54", ".54"),
        ("precise", "tight-53", ".53"),
        ("extended", "checked-seven", ".55"),
    ],
)
def test_essential_actions_after_calibration(key, name, radius):
    check = read(CHECKS / "calibration.json")
    table = planner.parse(calibrated.example(name))
    result = indispensable.analyze(table, 8, radius, 0)
    forced = [int(row["world"]) for row in result["cells"] if row["action"] == "A1"]
    assert result["status"] == "sufficient" and forced == check["remaining"][key]
    for tag in ("coarse", "fine"):
        available = {
            r["word"]: r
            for stem in ("alternate", "retest")
            for r in read(CHECKS / (stem + ".json"))[tag]
            if r["command"] == "A1"
        }
        for w in forced:
            assert available[w]["inner"] < 8 and not available[w]["added"]
    assert 920 not in forced


def test_failure_at_first_excluded_millimetre_has_real_measurements():
    model = twins.packet()
    check = read(CHECKS / "calibration.json")
    for key, expected in (("balanced", 80), ("precise", 159)):
        setup = read(CHECKS / "setup-error.json")["layouts"][key]
        proof = check["layouts"][key]
        assert proof["pass_mm"] == expected and proof["fail_mm"] == expected + 1
        for j, w in enumerate((144, 920)):
            sign = 1 if not j else -1
            phase = twins.sign_table(model.groups)[w, model.group]
            xy = np.asarray(setup["sites_mm"]) / 1000
            targets = np.array(proof["report_um"]) / 1e6
            for i, (x, y) in enumerate(xy):
                t = -75
                if i == 1:
                    t -= sign * setup["us"] / 1e6
                    x += sign * proof["fail_mm"] / 1000
                    y -= sign * proof["fail_mm"] / 1000
                level = model.surface(x, y, t, phase)
                assert abs(level - targets[i]) <= setup["error_um"] / 1e6
    loose = planner.parse(calibrated.example("loose-54"))
    bad = indispensable.analyze(loose, 8, ".54", 0)
    assert bad["status"] == "insufficient" and bad["witness"]["core"] == ["144", "920"]
    with pytest.raises(ValueError):
        calibrated.example("unlisted")
