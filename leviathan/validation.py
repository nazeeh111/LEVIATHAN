"""Fail closed on inconsistent displayed and archived results."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from . import audit
from .audit import close, require
from .evidence import JOBS, SOURCES, load_bundle
from .field import issue
from .observations import SPLITS
from .records import read
from .twins import highest, packet
from .workflow import checked, stages


def validate_study(study=None):
    bundle = load_bundle() if study is None else study
    require(SOURCES == bundle["sources"], "Input catalogue is inconsistent")
    audit.provenance(bundle)
    audit.witnesses(bundle)
    from .survey_audit import verify_survey

    verify_survey(bundle["checks"])
    r = bundle["results"]
    audit.arrays(r["swift"], r["latency"])
    audit.onsets(r["onsets"])
    audit.sensing(np.asarray(r["catalogue"]["linear"]), r)
    t = r["twins"]
    p = packet()
    times = np.arange(-18.0, 18.001, 0.125)

    # Independently sum travelling modes, without using the even/odd factorization.
    def wave(sign, y):
        return sum(
            (
                p.amplitude
                * np.cos(
                    -times[:, None] * p.omega
                    + p.phase
                    + side * (p.ky * y - np.asarray(sign) * p.split)
                )
            ).sum(1)
            for side in (-1, 1)
        )

    close(wave(1, 0), wave(-1, 0), "reflection")
    close(4 * np.linalg.norm(p.amplitude), p.hs, "spatial reference")
    for sign, name in [(1, "a"), (-1, "b")]:
        close(highest(wave(sign, p.target))[2], t[name]["height"], "twin")
    ordered = r["bounds"]["ordered"]
    close(highest(wave(ordered["assignment"], p.target))[2], ordered["upper"], "attained bound")
    require(t["a"]["ratio"] >= 2 > t["b"]["ratio"], "The twins do not disagree")
    require(
        len(t["catalogue"]["ratios"]) == t["catalogue"]["total"], "Incomplete phase catalogue"
    )
    for trial in r["euler"]["runs"]:
        require(trial["line_error"] < 1.0e-8, "Loss of numerical reflection symmetry")
        for name in ("a", "b"):
            result = trial[name]
            heights = highest(np.asarray(result["trace"])[np.asarray(result["times"]) >= -18])
            close(heights[2], result["height"], "numerical gauge height")
    c = r["control"]
    require(c["rectangle"]["upper"] < 2 * p.hs and c["lag_tolerance"] > 0, "Range bound failed")
    require(c["minimum_budget_lower"] < c["minimum_budget_upper"], "Invalid timing bracket")
    for row in c["attempts"]:
        require(max(map(abs, row["delays"])) <= row["budget"] + 1e-8, "Out-of-budget launch")
    for site in ("yura", "ewdm"):
        for trial in r[site + "_response"]["trials"]:
            for result in trial["metrics"].values():
                require(result["max_force_n"] <= 60 + 1e-8, "Force limit exceeded")
                require(result["max_rate_n_s"] <= 40 + 1e-8, "Rate limit exceeded")
    for record in r["cases"]["cases"]:
        z = np.asarray(record["heave_mean"])
        summary = record["stats"]
        close(summary["peak"] - summary["trough"], summary["height"], "Native wave statistics")
        close(
            summary["height"] / summary["preceding_hs"]["30"], summary["relative"], "Wave scale"
        )
        require(np.all(np.isfinite(z)) and len(z) == 192, "Invalid display trace")
        for traces in record["predictions_mean"].values():
            require(
                np.asarray(traces).shape == (len(record["leads"]), len(z)), "Incorrect lead set"
            )
    for name in JOBS:
        report = r[name]
        for key, test in report["tests"].items():
            sample = test["replay"]
            n = report["counts"][key]
            fresh = issue(np.asarray([sample["past"]]), report["model"])
            close(fresh["probability"], sample["p"]["equation"], "history forecast")
            for m in test["methods"].values():
                require(m["n"] == n["rows"] and m["events"] == n["events"], "Cohort mismatch")
                require(sum(b["n"] for b in m["reliability"]) == m["n"], "Missing bins")
                for a in m["alerts"].values():
                    require(a["hits"] + a["misses"] == m["events"], "Missing positive events")
                    require(a["hits"] + a["false"] == a["alerts"], "Alert totals disagree")
    require(r["law"]["revision"] is not None, "No recorded mechanism revision")
    return dict(
        status="passed",
        inputs=len(SOURCES),
        cases=len(r["cases"]["cases"]),
        experiments=len(r),
        tests=len(JOBS) * 3,
    )


def audit_predictions(out: Path, tasks=JOBS):
    """Re-score the saved probabilities directly, using log and threshold arithmetic."""
    rows = 0
    for job in tasks:
        path = out / "field" / job
        report = read(path / "report.json")
        with np.load(path / "predictions.npz", allow_pickle=False) as data_file:
            data = {k: data_file[k] for k in data_file.files}
            ratio = report["relative_threshold"]
            future = data["future"]
            truth = (
                future[:, 1] >= ratio * future[:, 0]
                if ratio is not None
                else future[:, 1] >= report["absolute_m"]
            )
            require(np.array_equal(truth, data["event"]), "Saved outcomes are inconsistent")
            pairs = data["station"].astype(np.int64) * 100000000 + data["slot"]
            require(len(np.unique(pairs)) == len(pairs), "Duplicated station-time pair")
            rows += len(truth)
            for name, test in report["tests"].items():
                mask = data["fold"] == SPLITS.index(name)
                y = truth[mask]
                for method, score in test["methods"].items():
                    p = data[method][mask]
                    require(len(p) == score["n"], "Trial population mismatch")
                    require(np.all((p > 0) & (p < 1)), "Invalid probabilities")
                    close(
                        np.mean(-np.log(np.where(y, p, 1 - p))), score["log_loss"], "log loss"
                    )
                    close(np.mean((p - y) ** 2), score["brier"], "Brier score")
                    for a in score["alerts"].values():
                        called = p > a["threshold"]
                        require(int(np.sum(y & called)) == a["hits"], "Incorrect hit count")
                        require(
                            int(np.sum(called & ~y)) == a["false"],
                            "Incorrect false alert count",
                        )
    return rows


def audit_run(out, groups=("all",)):
    names = stages(groups)
    for stage in names:
        checked(stage, out)
    report = dict(status="passed", stages=names)
    if jobs := [k for k in JOBS if k in names]:
        report["held_out_rows_over_tasks"] = audit_predictions(out, jobs)
    if "onsets" in names:
        audit.onsets(read(out / "field/onsets.json"))
    if "swift" in names or "latency" in names:
        audit.audit_signals(out / "physics", names)
    for name in ("catalogue", "resolution"):
        if name in names:
            report[name + "_worlds"] = audit.audit_physics(out / "physics", name)
    if "followup" in names:
        result = read(out / "field/followup.json")
        with np.load(out / "field/followup.npz", allow_pickle=False) as f:
            y = f["event"]
            for key, stats in result["tests"].items():
                p = f[key]
                close(
                    -np.log(np.where(y, p, 1 - p)).mean(),
                    stats["log_loss"],
                    "Follow-up log loss",
                )
                close(np.mean((p - y) ** 2), stats["brier"], "Follow-up Brier score")
            report["followup_rows"] = len(y)
    return report
