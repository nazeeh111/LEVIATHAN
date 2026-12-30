from fractions import Fraction as F

import pytest

from leviathan.planner import Sensor, World
from leviathan.refinement import refine


def enclose(key, box):
    # y=x and losses x and 1-x. Every point admits a loss < 0.61.
    ((lo, hi),) = box
    a, b = int(lo * 10**6), int(hi * 10**6)
    return World(key, ((a, b),), ((a, b), (10**6 - b, 10**6 - a)))


def test_counterexample_guided_refinement():
    start = {"entire": ((F(0), F(1)),)}
    menu = (Sensor("position", 1, 0),)
    _, result = refine(start, enclose, menu, ("left", "right"), "0.61", max_splits=0)
    assert result["status"] == "unresolved"
    final, proof = refine(start, enclose, menu, ("left", "right"), "0.61", "0.05")
    assert proof["status"] == "guaranteed" and proof["splits"]
    assert len(final.rows) == len(proof["splits"]) + 1
    _, again = refine(start, enclose, menu, ("left", "right"), "0.61", "0.5", max_splits=6)
    assert again["status"] == "unresolved"


def test_model_must_supply_nested_intervals():
    def inconsistent(name, cell):
        row = enclose(name, cell)
        return row if name == "entire" else World(name, ((-1, 1000000),), row.losses)

    with pytest.raises(ValueError, match="nest"):
        refine(
            {"entire": ((F(0), F(1)),)}, inconsistent, (Sensor("X", 1, 0),), ("L", "R"), ".61"
        )
