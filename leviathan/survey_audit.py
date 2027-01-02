"""Replay the cross-checks behind the observation and correction screens."""

from __future__ import annotations

import hashlib

from . import acquisition as ac
from . import adjustment, clock_study, laser, sampling, sampling_trial
from .audit import require
from .evidence import CHECKS, RECEIPTS
from .records import digest, serialize
from .workflow import ROOT


def retrieval(checks):
    data = checks["retrieval"]
    sources = {**sampling_trial.INPUTS, **sampling_trial.TRANSFER}
    require(
        data["sources"] == {name: meta["sha256"] for name, meta in sources.items()},
        "Different retrieval inputs",
    )
    require(
        data["sampling"] == digest(ROOT / "sampling.py")
        and data["trial"] == digest(ROOT / "sampling_trial.py"),
        "Changed retrieval implementation",
    )
    require(
        data["initial_count"] == 26 and data["requests"] == 4 and data["block_size"] == 101,
        "Retrieval protocol changed",
    )
    require(set(data["files"]) == set(sources), "Missing retrieval dataset")
    for item in data["files"].values():
        n = item["eligible"]
        require(
            n > 0
            and n + sum(item["skipped"].values()) == item["blocks"]
            and sum(item["initial"].values()) == n
            and 0 <= item["tail"] < 101,
            "Discarded blocks",
        )
        methods = item["methods"]
        require(set(methods) == set(sampling_trial.RULES), "Missing comparator")
        for scores in methods.values():
            require(
                scores["hits"] + scores["misses"] == item["events"]
                and scores["hits"] + scores["misses"] + scores["false_calls"] <= n
                and sum(scores["certificates"].values()) == n
                and scores["turning_wins"] + scores["ties"] <= scores["groups"]
                and abs(
                    scores["turning_minus_m"] - methods["turning"]["mae_m"] + scores["mae_m"]
                )
                <= 1.01e-9,
                "Inconsistent retrieval scores",
            )
        require(
            methods["spline"]["mae_m"] == min(m["mae_m"] for m in methods.values()),
            "Comparator ranking changed",
        )
    require(sum(f["eligible"] for f in data["files"].values()) == 8700, "Different trial size")
    times = checks["input_dates"]["recordings"]
    require(
        set(times) == set(sampling_trial.INPUTS) | {"spot.csv"}, "Missing timestamp comparison"
    )
    ranges = sorted((x["first_ms"], x["last_ms"]) for x in times.values())
    require(
        all(v["undated_rows"] == 0 for v in times.values())
        and all(
            a <= b < c <= d for (a, b), (c, d) in zip(ranges[:-1], ranges[1:], strict=True)
        ),
        "Overlapping Spotter records",
    )


def verify_survey(checks):
    from .placement_audit import audit_placement

    audit_placement(checks)

    def match(name, key, target):
        require(
            checks[name][key] == digest(CHECKS / RECEIPTS[target]),
            f"Recheck {name} against {target}",
        )

    for title, key, other in [
        ("repair", "menu", "menus"),
        ("continuous", "previous", "repair"),
        ("array_limit", "continuous", "continuous"),
        ("sites", "continuous", "continuous"),
        ("margin", "previous", "continuous"),
        ("co_design", "previous", "sites"),
        ("single_pair", "previous", "sites"),
        ("perfect_pair", "previous", "sites"),
        ("between", "reference", "trace"),
    ]:
        match(title, key, other)
    for field, name in (("perfect", "sites"), ("single", "single_pair"), ("dual", "co_design")):
        require(
            checks["joint"][field]["sha256"] == digest(CHECKS / RECEIPTS[name]),
            "Sensor table changed",
        )
    r = checks["adjustment"]
    require(
        r["sources"] == adjustment.identity()
        and r["comparison"] == adjustment.summary(r["fields"]),
        "Changed cubic comparison",
    )
    series = sampling.example(checks["trace"])
    visible = sampling.parse(series)
    start = sampling.check(visible, threshold=8, curvature="4.2", stride=64)
    measured = sampling.check(visible, threshold=8, curvature="4.2", stride=64, budget=1)
    reference = checks["between"]
    require(
        start["result"]["status"] == "unresolved"
        and start["next_index"] == reference["extra_index"]
        and measured["result"]["status"] == "reached"
        and measured["result"]["lower_m"] == sampling.decimal(reference["original_lower_nm"]),
        "Hidden crest check changed",
    )
    retrieval(checks)
    archive_checks(checks)
    check_transfer(checks)
    check_ambiguity(checks)
    check_strategies(checks)


def archive_checks(checks):
    frozen = checks["selection"]
    result = checks["acquisition"]
    require(
        frozen["sources"] == ac.sources()
        and frozen["sha256"] == ac.SOURCES[ac.FIT]["sha256"]
        and frozen["training_file"] == ac.FIT
        and frozen["training_rows"] + 18432 < frozen["validation_start"]
        and set(frozen["scores_m"]) == set(ac.STRATEGIES)
        and frozen["chosen"] == min(ac.STRATEGIES, key=frozen["scores_m"].get) == "both"
        and result["chosen"] == frozen["chosen"]
        and result["frozen"] == hashlib.sha256(serialize(frozen).encode()).hexdigest(),
        "Sampling rule, training data or validation choice changed",
    )
    ac.model(frozen["correlation"])
    require(
        set(result["reports"]) == {"ewdm", "yura", "yura_centered"}, "Missing transfer cases"
    )
    for key, field in result["reports"].items():
        name = ac.EXTERNAL[key.split("_")[0]][0]
        require(
            field["source_sha256"] == ac.SOURCES[name]["sha256"]
            and 0 <= field["eligible"] <= field["blocks"],
            "Different transfer input",
        )
        if key == "yura":
            require(
                not field["scores"] and not field["eligible"] and field["blocks"] == 847,
                "Raw Yura is ineligible",
            )
        else:
            check_scores(
                field, field["eligible"], {"initial", "spline", "variance", "mean", "both"}
            )

    raw = checks["clock_raw"]
    study = checks["clock_study"]
    trial = checks["laser"]
    require(
        trial["program"] == digest(ROOT / "laser.py")
        and trial["selection"] == digest(CHECKS / RECEIPTS["selection"])
        and trial["sources"] == {k: v["sha256"] for k, v in laser.INPUTS.items()}
        and set(trial["results"]) == set(raw) == set(study["cases"]) == set(laser.INPUTS)
        and study["sources"] == clock_study.specification()
        and study["original"] == digest(CHECKS / RECEIPTS["laser"]),
        "New sources require repeating the laser comparison",
    )
    for name, field in trial["results"].items():
        case = study["cases"][name]
        t = case["clock"]
        gaps = raw[name]["gaps"]
        require(
            all(0 <= a < b <= t["rows"] for a, b in gaps)
            and all(x[1] < y[0] for x, y in zip(gaps[:-1], gaps[1:], strict=True))
            and sum(b - a for a, b in gaps) == t["missing"],
            "Incorrect gap count",
        )
        require(
            raw[name]["rows"] == 101 * field["blocks"] + field["tail"]
            and field["eligible"] + sum(field["skipped"].values()) == field["blocks"],
            "Lost laser rows",
        )
        for key in ("rows", "missing", "waves", "hits"):
            require(raw[name][key] == t[key], "Clock totals disagree")
        for end in ("high", "low"):
            for key, value in raw[name][end].items():
                actual = t[end][key]
                if value is not None and key in ("spacing", "closed_spacing"):
                    require(
                        actual
                        and sampling.integer(actual["seconds"])
                        == value["samples"] * laser.CADENCE[name],
                        "Clock duration changed",
                    )
                    actual = {k: actual[k] for k in ("samples", "phase")}
                require(actual == value, "Clock phases disagree")
        for title, stats, methods in [
            ("all", field, {"initial", *laser.RULES}),
            ("without_high", case["without_high"], {"initial", "spline", "both"}),
        ]:
            report = case["comparison"][title]
            n = report["blocks"]
            require(
                n
                == field["eligible"]
                - (case["maximum_blocks"] if title == "without_high" else 0),
                "Unexpected clock exclusions",
            )
            check_scores(stats, n, methods)
            for label, rule in [("learned_m", "both"), ("spline_m", "spline")]:
                require(
                    abs(float(report[label]) - stats["scores"][rule]["mae_m"]) <= 1.01e-9,
                    "Paired errors disagree",
                )
            for level in laser.THRESHOLDS:

                def counts(key, limit=level, source=stats):
                    return source["controls"][key]["calls"][limit]

                m = counts("initial")["hits"] + counts("initial")["misses"]
                for key in methods:
                    calls = counts(key)
                    require(
                        calls["hits"] + calls["misses"] == m and m + calls["false_calls"] <= n,
                        "Absolute comparison totals changed",
                    )


def check_scores(field, n, methods):
    require(
        n > 0 and 0 < field["groups"] <= n and set(field["scores"]) == methods,
        "Missing acquisition method",
    )
    for score in field["scores"].values():
        require(
            score["hits"] + score["misses"] == field["positive"]
            and 0 <= score["false_calls"] <= n - field["positive"]
            and score["wins"] + score["losses"] + score["ties"] == n
            and 0 <= score["p95_m"] <= score["worst_m"]
            and abs(score["bias_m"]) <= score["mae_m"] + 1e-9
            and score["interval_m"][0] <= score["interval_m"][1]
            and abs(
                score["mean_difference_m"] - score["mae_m"] + field["scores"]["spline"]["mae_m"]
            )
            <= 1.01e-9,
            "Inconsistent paired scores",
        )


def check_transfer(checks):
    from . import guard_study

    data = checks["guarded"]
    receipt = checks["control_check"]
    pressure, other, jobs = guard_study.selection()
    require(
        data["source"] == guard_study.identity()
        and receipt["sha256"] == digest(CHECKS / RECEIPTS["guarded"])
        and pressure == data["pressure"]
        and other == data["outside"]
        and jobs == [tuple(q) for q in data["jobs"]],
        "Control study changed",
    )
    changed = [
        (n, r["word"], r["command"], i)
        for key, n in (("coarse", 96), ("fine", 144))
        for r in data[key]
        for i in r["added"]
    ]
    pairs = checks["added_waves"]
    require(
        changed == [(r["grid"], r["word"], r["command"], r["site"]) for r in pairs]
        and all(0 <= p["before"] < 8 <= p["after"] for p in pairs),
        "Wrong matched site pairs",
    )
    failed = set()
    for key, expected in [("coarse", jobs), ("fine", guard_study.refined(data["coarse"]))]:
        rows = data[key]
        require(
            [(r["word"], r["command"]) for r in rows] == expected, "Missing propagation cases"
        )
        baseline = {r["word"]: set(r["high"]) for r in rows if r["command"] == guard_study.HOLD}
        for row in rows:
            word = row["word"]
            added = set(row["high"]) - baseline[word]
            require(
                row["added"] == sorted(added) and (row["wide_max"] >= 8) == bool(row["high"]),
                "Wrong site comparison",
            )
            if row["inner"] >= 8 or added:
                failed.add((word, row["command"]))
    require(receipt["vetoes"] == [list(x) for x in sorted(failed)], "Wrong numerical vetoes")


def check_strategies(checks):
    from .planner import parse
    from .replies import walk
    from .survey_menu import survey_csv

    common = checks["common"]
    floor = checks["strategy_floor"]
    require(
        floor["witness"] == digest(CHECKS / "lower-strategies.json")
        and set(floor["results"]) == {"single", "dual", "veto2"}
        and all(
            row["optimistic_lower_cost"] == 5 and row["fixed_exclusions"] == 6
            for row in floor["results"].values()
        ),
        "Alternate lower bound changed",
    )
    require(
        common["mass"] > 3 * common["capacity"]
        and common["weights"] == digest(CHECKS / "common-weights.json")
        and all(
            digest(CHECKS / (key + ".json")) == value
            for key, value in common["sources"].items()
        ),
        "Changed fixed sensor bound",
    )
    expected = {"single", "dual", "veto1", "veto2"}
    require(set(checks["strategy_check"]) == expected, "Missing measurement game")
    for key, summary in checks["strategy_check"].items():
        name = "strategy_" + key
        report = checks[name]
        csv = survey_csv(key, checks)
        require(
            summary["table"] == hashlib.sha256(csv.encode()).hexdigest()
            and summary["certificate"] == digest(CHECKS / RECEIPTS[name])
            and summary["conclusion"] == report["status"]
            and summary["additional_cost"] == report["conservative"]["cost"]
            and summary["next"] == report["next"],
            "Wrong interrogation strategy",
        )
        if key != "veto1":
            path = walk(parse(csv), report, adversary=True)
            require(
                path["status"] == "decided" and path["additional_cost"] == 5,
                "Adversary path changed",
            )
        else:
            require(report["status"] == "impossible", "Missing physical impossibility")


def check_ambiguity(checks):
    from . import ambiguity

    data = checks["ambiguity"]
    proof = checks["ambiguity_check"]
    require(
        proof["sha256"] == digest(CHECKS / RECEIPTS["ambiguity"])
        and proof["reference"] == digest(CHECKS / RECEIPTS["guarded"])
        and data["source"] == checks["guarded"]["source"]
        and data["design"] == ambiguity.design(checks["guarded"]["coarse"])
        and all(
            digest(ROOT / (name + ".py")) == data["methods"][name]
            for name in ("ambiguity", "neighborhood", "planner", "survey_menu")
        ),
        "Different report challenge",
    )
    for key in ("coarse", "fine"):
        controls = [r for r in data[key] if r["command"] == "A2"]
        require(
            [str(r["word"]) for r in controls] == data["design"]["worlds"]
            and sum(r["inner"] < 8 and not r["added"] for r in controls)
            == proof[key]["all"]["2"]["passed"],
            "Check the tested alternatives",
        )
