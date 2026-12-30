"""Cross-check power-contrast identification, ambiguity and failure cases."""

from itertools import combinations

import numpy as np
import pytest
from scipy.optimize import linprog

from leviathan.constitutive import LEVELS, measure, rate, truth
from leviathan.evidence import CHECKS
from leviathan.records import read
from leviathan.response_graph import families, infer, reconstruct, worst_distance


def test_susceptibility_and_clock():
    pairs = [(0, 5), (2, 7), (11, 16), (3, 9), (18, 20), (5, 10)]
    indices = np.array(pairs)
    u, v = indices.T
    for ripple in (False, True):
        reference = truth(LEVELS, ripple)
        delta = 1e-6
        derivative = (
            rate(LEVELS * (1 + delta), ripple) - rate(LEVELS * (1 - delta), ripple)
        ) / (2 * delta)
        np.testing.assert_allclose(derivative, reference, atol=1e-8)
        response, anchor = measure(pairs, ripple, True)
        assert abs(anchor - reference[0]) < 1e-6
        np.testing.assert_allclose(response, reference[v] - reference[u], atol=3e-5)
    pure, other = truth(LEVELS, False), truth(LEVELS, True)
    np.testing.assert_allclose(pure[5:] - pure[:-5], other[5:] - other[:-5], atol=1e-13)
    assert np.count_nonzero(other < 0) == 4


def test_two_period_obstruction():
    assert worst_distance(21, families(21, [5]), failures=0) is None
    for m, n in [(2, 3), (3, 5), (5, 6), (5, 9)]:
        for length in range(m + n - 2, m + n + 2):
            d = worst_distance(
                length, families(length, [step for step in (m, n) if step < length]), failures=0
            )
            assert (d is not None) == (length >= m + n - 1)
    d = read(CHECKS / "response-study.json")
    for graph in (d, d["irregular"]):
        assert worst_distance(21, graph["edges"]) == (4 if graph is d else 3)


def test_constraint_cycles_and_partial_records():
    edges = [(0, 1), (1, 2), (0, 2)]
    # Contradiction too small for a relative tolerance, but exact in the inputs.
    assert infer(3, edges, [0.1, 0.2, 0.3], 0, 0) is not None
    assert infer(3, edges, [0.1, 0.2, 0.300000000001], 0, 0) is None
    with pytest.raises(ValueError):
        infer(3, [(0, 1), (0, 1)], [1, 2], 0.1)
    raw = dict(
        intensities=[0.1, 0.2, 0.3, 0.4],
        edges=edges,
        changes=[1, 2, 3],
        tolerance=0.001,
        anchor=1,
        anchor_tolerance=0,
        failures=0,
    )
    part = reconstruct(raw)
    assert part["status"] == "partial"
    assert part["intervals"][3]["estimate"] is None
    raw["changes"][1] += 1
    assert reconstruct(raw)["status"] == "inconsistent"
    with pytest.raises(ValueError):
        reconstruct(dict(raw, intensities=[0.2, 0.1, 0.3, 0.4]))


def test_extreme_outlier_does_not_hide_false_cycle():
    graph = list(combinations(range(5), 2))
    readings = np.zeros(len(graph))
    readings[0] = 1e25
    fit = infer(5, graph, readings, 0.0001)
    np.testing.assert_array_equal(fit["possible"], [0])
    readings[-1] = 0.01
    assert infer(5, graph, readings, 0.0001) is None


def test_radius_attainable_on_complete_graph():
    # Remove edges 01 and 02 in K4. The alternate worlds reach ±2 for
    # vertices 1 and 2 while their measurements can be exactly the same.
    pairs = list(combinations(range(4), 2))
    assert worst_distance(4, pairs) == 2
    fit = infer(4, pairs, [2, -2, 0, 0, 0, 0], 1)
    assert fit["upper"][0, 1] == 2 and fit["lower"][0, 1] == -2


def test_compare_bounds_to_linear_program():
    rng = np.random.default_rng(234)
    pairs = list(combinations(range(5), 2))
    mat = np.array([np.eye(5)[j] - np.eye(5)[i] for i, j in pairs])
    readings = mat @ rng.normal(size=5) + rng.uniform(-0.015, 0.015, size=len(pairs))
    result = infer(5, pairs, readings, 0.025)
    low, high = [], []
    for omit in range(len(pairs)):
        keep = np.arange(len(pairs)) != omit

        def optimize(direction, active=keep):
            sub = mat[active]
            y = readings[active]
            fit = linprog(
                direction,
                A_ub=np.vstack([sub, -sub]),
                b_ub=np.r_[y, -y] + 0.025,
                bounds=(None, None),
                method="highs-ds",
            )
            assert fit.success
            return fit.fun

        low.append(optimize(mat[-1]))
        high.append(-optimize(-mat[-1]))
    assert min(low) == pytest.approx(result["lower"][3, 4])
    assert max(high) == pytest.approx(result["upper"][3, 4])


def test_anchor_cancellation_and_outward_rounding():
    from decimal import Decimal
    from fractions import Fraction

    graph = list(combinations(range(4), 2))
    data = dict(
        intensities=[1, 2, 3, 4],
        anchor=-(10**17),
        anchor_tolerance=0.003,
        failures=1,
        tolerance=0.003,
        edges=graph,
        changes=[10**17, 10**17, 0, 0, 1, 1],
    )
    fit = reconstruct(data)
    assert fit["feasible_omissions"] == [(0, 3)]
    last = fit["intervals"][3]
    assert last["low"] <= 1 <= last["high"]
    assert last["estimate"] == 1.0
    a = fit["intervals"][0]
    assert a["low"] < data["anchor"] < a["high"]
    data.update(
        intensities=[1, 2],
        edges=[(0, 1)],
        changes=[Decimal("100000000000000000.1")],
        anchor_tolerance=0,
        failures=0,
        tolerance=0,
    )
    row = reconstruct(data)["intervals"][1]
    assert Fraction(row["low"]) <= Fraction(1, 10) <= Fraction(row["high"])
    assert row["estimate"] == 0.1


def test_missing_fault_trial_blocks_independent_verification():
    from decimal import Decimal

    from verification.response import check_law

    data = read(CHECKS / "response-study.json")
    row = data["laws"]["ripple"]
    del row["scores"]["fault"]
    with pytest.raises(ArithmeticError):
        check_law(
            "ripple",
            row,
            list(map(tuple, data["edges"])),
            data["intensities"],
            Decimal("0.003"),
        )
