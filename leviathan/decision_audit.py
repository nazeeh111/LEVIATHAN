"""Check evidence for the decision designer, including cross-study consistency."""

from __future__ import annotations

import numpy as np

from . import policy, startup
from .audit import close, require
from .census import identity
from .evidence import CHECKS
from .holdout import challenge
from .planner import parse, plan
from .records import digest, serialize
from .scenarios import resonance
from .workflow import ROOT


def selections(data, words, previous):
    keys = [(r["word"], r["command"]) for r in data["runs"]]
    require(
        keys == [tuple(j) for j in data["jobs"]] and len(keys) == len(set(keys)),
        "Selection mismatch",
    )
    if previous is None:
        positions = sorted(data["runs"], key=lambda v: -v["inner"])[:4]
        rerun = [(x["word"], x["command"]) for x in positions]
    else:
        rerun = startup.refine(data["runs"])
        seen = {(r["word"], r["command"]): r for r in previous["runs"]}
        require(
            all(seen[k] == r for k, r in zip(keys, data["runs"], strict=True) if k in seen),
            "Inconsistent shared launches",
        )
    require(rerun == [(x["word"], x["command"]) for x in data["refined"]], "Refinement drift")
    for stage, n in [("runs", 96), ("refined", 144)]:
        for row in data[stage]:
            require(
                0 <= row["word"] < words and row["command"] in ("A", "B"), "Unexpected launch"
            )
            startup.audit(row, row["word"], row["command"], n)


def controlled(results, checks):
    """Rebuild pilot bins and the adverse case selection without refitting commands."""
    data = checks["policy"]
    words = 1024
    require(data["identity"] == policy.identity(), "Changed policy implementation")
    menu = checks["menus"]
    height = np.asarray(results["catalogue"]["linear"])
    close(height, 4 * np.asarray(results["twins"]["catalogue"]["ratios"]), "Grouped labels")
    near = np.flatnonzero(abs(height - 8) <= 0.30).tolist()
    require(near == data["near"], "Selection near threshold")
    selected = {0, 778, 24, 517, 40, *near}
    for name, v in data["sampled"].items():
        values = np.asarray(v)
        span = np.array(menu["loss"][name]) / menu["unit"]
        require(
            values.shape == (words,)
            and np.all((values >= span[:, 0] - 1e-10) & (values <= span[:, 0] + 0.000021)),
            "Numerical and integer launch ranges disagree",
        )
    for cap, rule in checks["schedules"]["rules"].items():
        pilots = data["pilots"][cap]
        exact = pilots["linear"]["readings"]
        key = str(rule["pilot"][1])
        boxes = np.asarray(menu["pilots"][key]["values"]) / menu["unit"]
        require(
            len(exact) == words and np.all((boxes[:, 0] <= exact) & (boxes[:, 1] >= exact)),
            "Unmatched pilot",
        )
        base = policy.choices(exact, rule)
        require(
            sum(int(m.sum()) for m in base.values())
            == checks["decision"]["rules"][cap]["checks"],
            "Eligibility",
        )
        for mode, item in pilots.items():
            readings = item["readings"]
            outer = np.asarray(checks["boxes"]["envelopes"][key]) / menu["unit"]
            require(
                np.all((outer[:, 0] <= readings) & (outer[:, 1] >= readings)),
                "Missing pilot from interval",
            )
            choices = policy.choices(readings, rule)
            new = np.logical_or.reduce([choices[k] & ~base[k] for k in choices])
            changed = np.logical_or.reduce([choices[k] != base[k] for k in choices])
            require(
                np.flatnonzero(new).tolist() == item["outside"]
                and new.sum() == item["new"]
                and changed.sum() == item["changed"],
                "Pilot switches",
            )
            require(
                (np.sum(list(choices.values()), axis=0) > 1).sum() == item["ambiguous"],
                "Pilot uncertainty",
            )
            if cap == "260" and mode in ("linear", "fine"):
                for name, valid in choices.items():
                    ids = np.flatnonzero(valid)
                    extreme = ids[
                        np.argsort(-np.asarray(data["sampled"][name])[ids], kind="stable")[:4]
                    ]
                    require(
                        data["largest"][mode + "-" + name] == extreme.tolist(),
                        "Priority worlds",
                    )
                    selected.update(extreme.tolist())
    eligible = policy.choices(
        data["pilots"]["260"]["fine"]["readings"], checks["schedules"]["rules"]["260"]
    )
    jobs = [[w, k] for w in sorted(selected) for k in sorted(eligible) if eligible[k][w]]
    require(data["jobs"] == jobs and data["selected"] == sorted(selected), "Missing test cases")
    selections(data, words, None)
    late = checks["startup"]
    for k, value in startup.plan(data).items():
        require(serialize(late[k]) == serialize(value), "Changed start challenge")
    selections(late, words, data)
    effects(checks["survey"], data, late)
    protected(checks)


def study(checks):
    inp = digest(CHECKS / "modes.json")
    commands = digest(CHECKS / "decision.json")
    require(
        checks["decision"]["sha256"] == commands and checks["decision"]["modes_sha256"] == inp,
        "Stale decision proof",
    )
    menu = checks["menus"]
    m = digest(CHECKS / "menus.json")
    require(
        menu["schedules"] == commands
        and menu["modes"] == inp
        and menu["unit"] == 1000000
        and menu["worlds"] == 1024,
        "Changed decision table",
    )
    require(
        checks["sign"]["menu_sha256"]
        == checks["boxes"]["menus"]
        == checks["pilot_search"]["menu"]
        == m,
        "Stale range table",
    )
    for n, h in [(64, 0.25), (96, 0.125)]:
        require(
            checks["boxes"]["sources"][str(n)]
            == checks["pilot_search"]["sources"][str(n)]
            == identity(n, h),
            "Changed pilot solver",
        )
    for key in ("pilot_search", "panel"):
        for name, code in checks[key]["source"].items():
            require(
                name.isidentifier() and digest(ROOT / (name + ".py")) == code,
                "Changed analysis code",
            )
    for key in ("amets_a", "amets_b"):
        s = checks["panel"]["sites"][key]
        for name, row in s["scores"].items():
            require(
                row["scored"] == row["issued"] + row["outside"] + row["ambiguous"]
                and row["issued"] == row["normal"] + row["precaution"]
                and row["high"] == row["missed"] + row["correct_high"] + row["abstained_high"]
                and row["low"]
                == row["unnecessary"] + row["correct_low"] + row["abstained_low"],
                "Inconsistent decision accounting",
            )
            if "matched" not in name:
                require(
                    row["scored"] + s["test_no_label"] == s["test_both"],
                    "Test population changed",
                )
                if name != "persistence":
                    require(
                        row["issued"] == s["scores"][name + "_matched_persistence"]["scored"],
                        "Wrong persistence subset",
                    )
    example = checks["transfer"]
    require(example["resonance"] == resonance(), "Three-frequency model changed")
    tests = parse(example["test"], test=True)
    for key, src in dict(resonance=example["resonance"], **checks["structure"]).items():
        table = parse(src)
        row = example["results"][key]
        for missing, expected in enumerate(row["plans"]):
            require(
                plan(table, 1, ".25", missing=missing) == expected, "Structure design changed"
            )
        require(
            challenge(table, row["plans"][0], tests) == row["test"], "Structure trial changed"
        )
        early = plan(table, 1, ".25", 3)
        require(early == row["early"], "First deadline changed")
        if early["status"] == "guaranteed":
            require(challenge(table, early, tests) == row["early_test"], "Early trial changed")
        else:
            require(row["early_test"] is None, "Impossible panel was used")
    refined = checks["refinement"]
    t = parse(refined["table"])
    require(
        len(t.rows) == checks["continuum"]["cells"] == 100 + len(refined["search"]["splits"]),
        "Missing physical cells",
    )
    require(
        [plan(t, 1, ".25", 3), plan(t, 1, ".25", 6, 1)] == refined["designs"],
        "Refinement result changed",
    )
    require(
        challenge(t, refined["designs"][0], tests) == refined["transfer"],
        "Refined transfer changed",
    )
    for name in ("structure.py", "continuum.py", "certify.py"):
        require(
            digest(CHECKS / name) == refined["sources"][name], "Changed interval implementation"
        )


def effects(survey, original, signed):
    from . import spillover

    require(survey["identity"] == spillover.identity(), "Stale paired survey")
    axis = np.arange(-288, 289, 24)
    close(survey["axis"], axis, "Survey coordinates")
    jobs = spillover.selected(original["runs"], signed["runs"])
    require(
        survey["jobs"] == jobs and len(survey["pairs"]) == len(jobs), "Adverse cases dropped"
    )
    earlier = {
        (r["word"], r["command"], r["grid"]): r
        for study in (original, signed)
        for stage in ("runs", "refined")
        for r in study[stage]
    }
    references = {}
    for (w, k, n), result in zip(jobs, survey["pairs"], strict=True):
        a, b = result["before"], result["after"]
        if (w, n) in references:
            require(references[w, n] == a, "Different uncontrolled reference")
        references[w, n] = a
        heights = []
        for name, field in (("untreated", a), (k, b)):
            require(
                [field["word"], field["command"], field["grid"]] == [w, name, n]
                and field["discrepancy"] <= 1e-10,
                "Wrong paired run",
            )
            z = np.asarray(field["height"])
            require(
                z.shape == (25, 25) and np.all(z >= 0) and np.all(np.isfinite(z)),
                "Invalid heights",
            )
            i, j = np.unravel_index(z.argmax(), z.shape)
            close(field["location"], [axis[j], axis[i]], "Peak coordinates")
            close(field["target"], z[15, 12], "Target wave")
            close(field["maximum"], z[i, j], "Peak survey height")
            heights.append(z)
        a0, b0 = heights
        tally = result["summary"]
        first, second = a0 >= 8, b0 >= 8
        require(
            tally["before"] == int(first.sum())
            and tally["after"] == int(second.sum())
            and tally["added"] == int(np.sum(~first & second))
            and tally["removed"] == int(np.sum(first & ~second))
            and tally["retained"] == int(np.sum(first & second)),
            "Threshold accounting",
        )
        close(tally["largest_increase"], np.max(b0 - a0), "Largest increase")
        close(tally["largest_decrease"], np.max(a0 - b0), "Largest decrease")
        ref = earlier[w, k, n]
        close(
            [ref["wider"], ref["inner"], ref["target"]],
            [b["maximum"], b["range"], b["target"]],
            "Recomputed intervention",
        )


def protected(checks):
    from .rechecks import check
    from .safeguard import render

    veto = check(checks["replays"], checks["survey"], checks["focus_grid"])
    primary = checks["sign"]
    secondary = checks["cover"]
    found = checks["redeploy"]
    require(veto == found["veto"] and veto["152"] == "B", "Changed adverse trials")
    require(
        secondary["sign"] == digest(CHECKS / "sign-receipt.json")
        and found["cover_sha256"] == digest(CHECKS / "cover-receipt.json"),
        "Placement identity changed",
    )
    require(found["sites"][5:] == checks["grid_search"]["strongest"], "Search site changed")
    for k, cost in [("fixed", None), ("retain", 3), ("relocate", 2)]:
        table = parse(render(k, checks["menus"], primary, secondary, found))
        solved = plan(table, 8, "0.55")
        if cost is None:
            require(solved["status"] == "impossible", "Original single measurement")
        else:
            q = solved["conservative"]
            require(
                q["possible"] and q["frontier"][0]["cost"] == cost, "Required instrument count"
            )
            target = found["relocated" if k == "relocate" else "retained"]
            close(
                float(q["limiting"]["twice_open_radius"]),
                target["twice_radius_um"] / 1e6,
                "Pair margin",
            )
