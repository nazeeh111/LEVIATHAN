"""Counterexamples found during independent checks of the second release."""

from __future__ import annotations

import copy
import json
from decimal import localcontext

import pytest

from leviathan import adaptive, planner, survey_menu
from leviathan.evidence import CHECKS
from leviathan.neighborhood import cover
from leviathan.records import read
from verification import adaptive as game
from verification import ambiguity, neighborhood, panel, strategy_floor, transfer

STRONG = "world,read:X,loss:A,loss:B\nFirst,1.000001,0,1\nSecond,1.000002,1,0"
TIED = "world,read:X,loss:A,loss:B\nFirst,1,0,1\nSecond,1,1,0"


def test_duplicate_and_contradictory_sensor_reports():
    t = planner.parse(STRONG)
    with pytest.raises(ValueError, match="mapping"):
        adaptive.plan(t, 1, known=[("X", "1.000001"), ("X", "1.000002")])


def test_callers_decimal_context_cannot_reverse_a_conclusion():
    t = planner.parse(STRONG)
    bad = planner.parse(TIED)
    with localcontext() as ctx:
        ctx.prec = 6
        assert game.verify(STRONG, adaptive.plan(t, 1))["additional_cost"] == 1
        assert panel.verify(STRONG, planner.plan(t, 1))["conclusion"] == "guaranteed"
        assert neighborhood.verify(STRONG, cover(t, ["First"], 1))["worlds"] == 1
        for fn, args in [
            (game.verify, adaptive.plan(bad, 1)),
            (panel.verify, planner.plan(bad, 1)),
            (neighborhood.verify, cover(bad, ["First"], 1)),
        ]:
            with pytest.raises(ValueError):
                fn(STRONG, args)
        with pytest.raises(ValueError):
            panel.numeric("1000000.000001")
        assert ctx.prec == 6


def test_untrusted_summary_cannot_invent_a_peak_or_exceed_the_baseline():
    data = read(CHECKS / "guarded.json")
    a = copy.deepcopy(data["coarse"])
    fabricated = next(row for row in a if row["word"] == 846 and row["command"] == "B2")
    fabricated["worst"][1] = 7.99
    with pytest.raises(ValueError, match="paired heights"):
        transfer.audit_rows(a, data["jobs"])
    b = data["fine"]
    second = next(row for row in b if row["word"] == 5 and row["command"] == "B1")
    second["worst"][0] = 627
    with pytest.raises(ValueError, match="new maximum"):
        transfer.audit_rows(b, transfer.refine(data["coarse"]))


def test_supplement_covers_both_sites_and_reader_checks_field_values(tmp_path):
    data = read(CHECKS / "guarded.json")
    entries = read(CHECKS / "added-waves.json")
    assert len(entries) == 9
    assert {q["site"] for q in entries if q["grid"] == 144 and q["word"] == 5} == {385, 627}
    for q in entries:
        if q["grid"] != 144:
            continue
        for role, value in [("untreated", q["before"]), (q["command"], q["after"])]:
            path = tmp_path / f"144-{q['word']}-{role}.json"
            series = read(path) if path.exists() else {"value": {"height": [0.0] * 628}}
            series["value"]["height"][q["site"]] = value
            path.write_text(json.dumps(series))
    transfer.details(data["fine"], 144, tmp_path)
    f = tmp_path / "144-5-B1.json"
    changed = read(f)
    changed["value"]["height"][627] = 7.999
    f.write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="paired measurement"):
        transfer.details(data["fine"], 144, tmp_path)


def test_independent_union_and_reconstructed_sensor_tables():
    assert ambiguity.verify() == read(CHECKS / "ambiguity-check.json")
    base = read(CHECKS / "guarded.json")
    for name, code, option in [
        ("single", "1", "none"),
        ("dual", "2", "none"),
        ("veto1", "1", "both"),
        ("veto2", "2", "both"),
    ]:
        assert ambiguity.table(base, code, option) == survey_menu.example(name)


def test_tighter_adversary_even_at_favorable_losses():
    assert strategy_floor.verify() == read(CHECKS / "strategy-floor.json")
    entry = read(CHECKS / "lower-strategies.json")["veto2"]
    entry["lower"][0].pop()
    with pytest.raises(ValueError, match="Incomplete adversary"):
        strategy_floor.verify_case(survey_menu.example("veto2"), entry)
