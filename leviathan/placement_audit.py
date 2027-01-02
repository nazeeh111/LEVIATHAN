"""Link placement, wave replays and field decisions to the inputs they used.

The standard check detects stale dependencies and mismatched summaries.
The independent readers under verification rebuild the numerical evidence.
"""

from __future__ import annotations

from . import after_move, field_addition, forced, outside_wave, paneltrial
from .audit import require
from .evidence import CHECKS, RECEIPTS, ROOT
from .records import digest, serialize


def audit_placement(checks):
    def parent(source, field, dependency):
        require(
            checks[source][field] == digest(CHECKS / RECEIPTS[dependency]),
            f"Stale link from {source} to {dependency}",
        )

    for name, key, dependency in (
        ("placement", "construction", "five"),
        ("calibration", "source", "setup"),
        ("site_choices", "five", "five"),
        ("objectives", "sha256", "site_choices"),
        ("obligations", "sha256", "forced"),
        ("repair_groups", "source", "relocation"),
        ("outside_check", "sha256", "outside_wave"),
        ("after_check", "sha256", "after_move"),
        ("field_replay", "sha256", "field_addition"),
        ("retest_check", "sha256", "retest"),
        ("retest_check", "alternate", "alternate"),
        ("spatial", "sha256", "patch"),
    ):
        parent(name, key, dependency)

    for name, keys in (
        (
            "five",
            (
                "co-design",
                "continuous-receipt",
                "guarded",
                "menus",
                "modes",
                "placement-witness",
                "single-pair",
                "sites-receipt",
            ),
        ),
        ("relocation", ("five-gauges", "forced", "move-witness", "obligations", "placement")),
        ("setup", ("relocation", "after-move", "five-gauges")),
    ):
        require(
            checks[name]["sources"] == {k: digest(CHECKS / (k + ".json")) for k in keys},
            f"Recompute {name} with the current inputs",
        )
    require(
        checks["placement"]["witness"] == digest(CHECKS / "placement-witness.json"),
        "Changed placement witness",
    )
    search = checks["site_choices"]
    require(
        search["source"] == digest(ROOT / "site_comparison.py")
        and search["pilot"] == digest(ROOT / "twins.py")
        and checks["objectives"]["points"] == search["points"]
        and checks["objectives"]["selected"]
        == [
            [k, trial["choices"][k]["index"], trial["choices"][k]["remaining"]]
            for trial in search["trials"]
            for k in ("variance", "logdet", "trace", "separation")
        ],
        "Changed site comparison",
    )
    addition = checks["field_addition"]
    require(
        addition["methods"] == field_addition.methods()
        and addition["sources"] == {k: v["sha256"] for k, v in paneltrial.FILES.items()},
        "Changed field trial",
    )
    for name, group in addition["sites"].items():
        audit = checks["field_replay"]["sites"][name]
        require(
            audit["training"] == group["design"]["worlds"]
            and audit["candidates"] == len(group["design"]["candidates"])
            and all(
                v["rule"]["scored"] == audit["scored"]
                and v["rule"]["issued"] == v["matched"]["scored"]
                for v in group["scores"].values()
            ),
            "Unmatched field comparison",
        )

    for name, plan in (
        ("forced", forced.design()),
        ("after_move", after_move.plan()),
        ("outside_wave", outside_wave.inputs()),
    ):
        require(
            serialize({k: checks[name][k] for k in plan}) == serialize(plan),
            f"Different protocol for {name}",
        )
    check_traces(checks["outside_wave"], checks["outside_check"])
    check_branches(checks["after_move"], checks["after_check"])
    check_followups(checks)
    require(
        any(
            920 in checks["retest_check"][tag]["balanced-five"]["failed"]
            for tag in ("coarse", "fine")
        ),
        "No basis for the last calibration exclusion",
    )


def check_followups(checks):
    from . import alternate, patch_trial, retest

    for name, plan in (
        ("patch", patch_trial.protocol()),
        ("alternate", alternate.design()),
        ("retest", retest.design()),
    ):
        require(
            serialize({k: checks[name][k] for k in plan}) == serialize(plan),
            f"Changed {name} study",
        )
    for name in ("patch", "alternate"):
        require(
            checks["followup"][name]["sha256"] == digest(CHECKS / RECEIPTS[name]),
            f"Recheck {name} study",
        )
    study = checks["followup"]["patch"]
    rows = checks["patch"]["records"]
    for tag, start in (("coarse", 0), ("fine", 3), ("refined", 6), ("step", 9), ("dense", 9)):
        field = "thinned" if tag == "step" else "height"
        base = rows[start][field]
        for i, key in enumerate(patch_trial.KEYS):
            series = rows[start + i][field]
            r = study["views"][tag][key]
            require(
                len(series) == 625
                and r["peak"] == series.index(max(series))
                and r["maximum"] == max(series)
                and r["center"] == series[312]
                and r["added"]
                == [j for j, (x, y) in enumerate(zip(base, series, strict=True)) if x < 8 <= y],
                "Changed patch wave",
            )
    for key in ("A1", "A2"):
        common = set.intersection(*(set(v[key]["added"]) for v in study["views"].values()))
        require(study["persistent"][key] == sorted(common), "Changed persistent cases")


def check_traces(study, audit):
    rows = study["records"]
    require(
        study["sites"] == audit["sites"]
        and [[r["order"], r["grid"], r["hz"], r["command"]] for r in rows] == study["jobs"],
        "Different wave series",
    )
    for row in rows:
        require(
            len(row["levels"]) == 3
            and all(len(z) == row["hz"] * 36 + 1 for z in row["levels"])
            and row["waves"] == [outside_wave.peak(z) for z in row["levels"]],
            "Inconsistent complete wave",
        )
        if row["hz"] == 16:
            require(
                row["thinned"] == [outside_wave.peak(z[::2]) for z in row["levels"]],
                "Different sampling phase",
            )
    for key, index in [
        ("linear", 0),
        ("quadratic", 2),
        ("coarse", 4),
        ("cubic", 6),
        ("step", 8),
        ("dense", 8),
    ]:
        field = "thinned" if key == "step" else "waves"
        require(
            audit["heights"][key]
            == [[r[field][j]["height"] for r in rows[index : index + 2]] for j in range(3)],
            "Wave comparison does not match the traces",
        )


def check_branches(study, audit):
    for grid in ("coarse", "fine"):
        lookup = {(r["word"], r["command"]): r for r in study[grid]}
        for arm, summary in zip(study["branches"], audit[grid], strict=True):
            rows = [lookup[w, arm["command"]] for w in arm["worlds"]]
            require(
                arm["trigger"] == summary["trigger"]
                and arm["command"] == summary["command"]
                and len(rows) == summary["count"]
                and summary["failed"]
                == [r["word"] for r in rows if r["added"] or r["inner"] >= 8]
                and summary["added"] == sum(len(r["added"]) for r in rows)
                and summary["inner"] == max(r["inner"] for r in rows)
                and summary["outer"] == max(r["wide_max"] for r in rows)
                and summary["existing"] == sum(len(r["high"]) - len(r["added"]) for r in rows),
                "Changed post-move result",
            )
