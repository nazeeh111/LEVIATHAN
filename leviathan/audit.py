"""Cross-check display records, published proofs and raw model outputs."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys

import numpy as np

from . import extended
from .evidence import ARTIFACTS, CHECKS, RECEIPTS
from .publication import check_public
from .records import digest, read, serialize
from .workflow import DEPS, GROUPS, JOBS, OUTPUTS, ROOT, fingerprint, specification
from .workflow import stages as expand_stages


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(a, b, name, atol=1e-8):
    require(
        np.shape(a) == np.shape(b) and np.allclose(a, b, rtol=1e-8, atol=atol),
        f"{name} failed",
    )


def provenance(bundle):
    manifests = bundle["provenance"]
    require(set(manifests) == set(GROUPS) | set(extended.EXPERIMENTS), "Missing stage evidence")
    files = {}
    for name, record in manifests.items():
        if name in extended.EXPERIMENTS:
            extended.verify_record(name, bundle["results"][name], record)
            files.update(record["files"])
            continue
        parents = {d: manifests[d]["files"] for d in DEPS.get(name, ())}
        spec = specification(name, parents, record["env"])
        require(fingerprint(spec) == record["id"], f"Stage identity changed for {name}")
        require(record["code"] == spec["code"], "Inconsistent code inventory")
        require(record["inputs"] == spec["inputs"], "Inconsistent source inventory")
        require(set(record["files"]) == set(OUTPUTS[name]), f"Missing output for {name}")
        files.update(record["files"])
    check_public(bundle["results"])
    views = bundle["projections"]
    require(set(views) == set(JOBS) | {"cases"}, "Public projections changed")
    for name, path in ARTIFACTS.items():
        raw = (serialize(bundle["results"][name]) + "\n").encode("utf8")
        require(
            hashlib.sha256(raw).hexdigest() == views.get(name, files[path]),
            f"Report changed for {name}",
        )
    for name, path in RECEIPTS.items():
        require(read(CHECKS / path) == bundle["checks"][name], f"Receipt changed for {name}")


def proofs(out=None, raw=None, stages=(), extensions=()):
    """Run the independent readers. Scripts and receipt names come from this package."""
    jobs = {"range": ["certify.py"], "probe": ["probe.py"], "launch": ["retiming.py"]}
    jobs["response"] = ["response.py"]
    jobs["decision"] = ["decision.py"]
    jobs.update(
        menus=["menus.py"],
        sign=["sign.py"],
        secondary=["secondary.py"],
        cover=["cover.py"],
        precision=["precision.py"],
        redeploy=["redeploy.py"],
        structure=["structure.py"],
        oscillator=["resonance.py"],
        continuum=["continuum.py"],
    )
    jobs["mask_check"] = ["masks.py"]
    jobs["repair"] = ["repair.py"]
    jobs["continuous"] = ["continuous_waves.py"]
    jobs["array_limit"] = ["array_limit.py"]
    jobs["margin"] = ["refined_menu.py"]
    jobs["sites"] = ["sites.py"]
    jobs["authority"] = ["authority.py"]
    jobs["perfect_pair"] = ["perfect_pair.py"]
    jobs["position"] = ["position.py"]
    jobs["co_design"] = ["co_design.py"]
    jobs["single_pair"] = ["single_pair.py"]
    jobs["joint"] = ["joint.py"]
    jobs["trace"] = ["sampling_trace.py"]
    jobs["between"] = ["between.py"]
    jobs["control_check"] = ["transfer.py"]
    jobs["ambiguity_check"] = ["ambiguity.py"]
    jobs["common"] = ["common_packing.py"]
    jobs["strategy_check"] = ["strategies.py"]
    jobs["strategy_floor"] = ["strategy_floor.py"]
    jobs["five"] = ["five_gauges.py"]
    jobs["placement"] = ["placement.py"]
    jobs["objectives"] = ["site_objectives.py"]
    jobs["obligations"] = ["obligations.py"]
    jobs["relocation"] = ["relocation.py"]
    jobs["repair_groups"] = ["repair_groups.py"]
    jobs["outside_check"] = ["outside_check.py"]
    jobs["after_check"] = ["after_check.py"]
    jobs["setup"] = ["setup_error.py"]
    jobs["calibration"] = ["calibration.py"]
    jobs["spatial"] = ["spatial.py"]
    jobs["followup"] = ["followup_check.py"]
    jobs["retest_check"] = ["retest_check.py"]
    if raw is not None and (out is None or {"arrays", "orbital"} <= set(stages)):
        jobs["input_dates"] = ["input_dates.py", str(raw.resolve())]
    if raw is not None and (out is None or set(expand_stages(["all"])).issubset(stages)):
        jobs["clock_raw"] = ["clock_pattern.py", str(raw.resolve())]
        jobs["field_replay"] = ["field_augmentation.py", str(raw.resolve())]
    if out is not None and {"absolute", "onsets"}.issubset(stages):
        jobs["alerts"] = ["alerts.py", str((out / "field").resolve())]
    if raw is not None:
        if out is None or {"swift", "latency"}.intersection(stages):
            jobs["clock"] = ["clocks.py", str(raw.resolve())]
        if out is not None:
            for name in ("coast", "amets"):
                if name in extensions:
                    jobs[name] = [
                        name + ".py",
                        str((out / "extended" / name).resolve()),
                        str(raw.resolve()),
                    ]
        if "amets" in jobs:
            jobs["waiting"] = ["waiting.py", *jobs["amets"][1:]]
    for name, (file, *args) in jobs.items():
        result = subprocess.run(
            [sys.executable, "-B", str(CHECKS / file), *args],
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode:
            raise ValueError(f"{name} verifier failed: {result.stderr[-600:]}")
        data = json.loads(result.stdout)
        expected = read(CHECKS / RECEIPTS[name])
        if name == "alerts":
            # A refit on other numerical libraries may choose another cutoff.
            # The checker recomputes exact choices against the provided run.
            require(data["first"] == expected["first"], "First-slot outcomes changed")
            require(set(data["calibration"]) == set(expected["calibration"]), "Missing model")
        else:
            require(data == expected, f"Independent {name} certificate changed")
    return list(jobs)


def witnesses(bundle):
    r, checks = bundle["results"], bundle["checks"]
    from .decision_audit import controlled, study

    study(checks)
    controlled(r, checks)
    from .response_graph import reconstruct

    require(
        checks["waiting"]["source"] == digest(ROOT / "deadline.py"), "Timing assumption changed"
    )
    for name in ("delivery", "ablate"):
        require(
            checks[name]["source"] == digest(ROOT / (name + ".py")),
            "Timing sensitivity changed",
        )
    masks = checks["masks"]
    require(
        checks["mask_check"]["sha256"] == digest(CHECKS / "mask-study.json"),
        "Phase-mask study changed",
    )
    for name in ("phase_masks", "constitutive", "response_graph"):
        require(
            masks["source"][name] == digest(ROOT / (name + ".py")),
            "Phase-mask simulator changed",
        )
    for site, delay in checks["waiting"]["results"].items():
        comparison = r["amets"]["models"][site]
        strategy = comparison["config"]["paired"]
        scenarios = checks["delivery"]["sites"][site]
        require(
            sum(item["scored"] for item in scenarios["contributions"].values())
            == comparison["scored"],
            "Late histories lost",
        )
        five = comparison["deadlines"]["5"]["models"][strategy]["rmse"]
        close(
            five, scenarios["variants"][0]["delayed"]["rmse"], "Transmission control", atol=1e-6
        )
        close(
            five,
            checks["ablate"]["sites"][site]["comparisons"]["selected"]["after"],
            "Matched ablation",
            atol=1e-6,
        )
        require(
            delay["same_as_fixed"] == delay["issues"] == comparison["eligible"],
            "Early release lost a decision",
        )
        require(
            delay["same_as_immediate"] + comparison["deadlines"]["5"]["changed"]
            == delay["issues"],
            "New histories disagree",
        )
    medium = checks["medium"]
    require(
        checks["response"]["sha256"] == digest(CHECKS / "response-study.json"),
        "Response study changed",
    )
    for module in ("response_graph", "constitutive"):
        require(
            medium["source"][module] == digest(ROOT / (module + ".py")),
            "Changed response model",
        )
    for law in medium["laws"].values():
        for row in law["scores"].values():
            replay = reconstruct(
                dict(
                    intensities=medium["intensities"],
                    edges=medium["edges"],
                    anchor=law["anchor"],
                    anchor_tolerance=medium["tolerance"],
                    changes=row["contrasts"],
                    tolerance=medium["tolerance"],
                    failures=1,
                )
            )
            require(replay["status"] == "bounded", "Unbounded response study")
            close([p["high"] for p in replay["intervals"]], row["upper"], "Power-grid upper")
            close([p["low"] for p in replay["intervals"]], row["lower"], "Power-grid lower")
    cap = checks["launch"]
    from fractions import Fraction

    require(
        cap["witness_sha256"] == digest(CHECKS / "launch.json")
        and cap["source_sha256"] == digest(CHECKS / "modes.json")
        and 0
        < Fraction(cap["timing_upper_s"]) - Fraction(cap["timing_lower_s"])
        <= Fraction(1, 10**9)
        and min(map(float, cap["floor_m_by_branch"])) > 8
        and float(cap["floor_m_with_at_most_27"]) > 8
        and float(cap["sparse"]["upper_m"]) < 8
        and float(cap["dense"]["upper_m"]) < 8,
        "Optimal launch receipt inconsistent",
    )
    plans = r["launch"]["commands"]
    truth = read(CHECKS / "launch.json")
    close(plans["sparse"], list(map(float, truth["switches"])), "Sparse schedule")
    close(plans["dense"], list(map(float, truth["dense"])), "Dense schedule")
    require(
        np.count_nonzero(plans["sparse"]) == cap["min_changed_pairs_at_250ms"],
        "Wrong number of moved pairs",
    )
    ref = checks["range"]
    sensor = checks["probe"]
    require(
        digest(CHECKS / "modes.json") == ref["sha256"] == sensor["source_sha256"]
        and digest(CHECKS / "projections.json") == sensor["proof_sha256"],
        "Changed mathematical inputs",
    )
    for estimate, key in [
        (r["twins"]["a"]["height"], "wave_A_m"),
        (r["twins"]["b"]["height"], "wave_B_m"),
        (r["bounds"]["ordered"]["upper"], "largest_wave_m"),
    ]:
        lo, hi = map(float, ref[key])
        require(lo <= estimate <= hi, f"Outside integer enclosure {key}")
    require(float(ref["upper_with_28ms_jitter_m"]) < 8, "Timing robustness failed")
    require(
        float(sensor["robust_radius_m"]) * 2 <= float(sensor["strict_separation_m"])
        and sensor["opposed_alternatives"] == 0,
        "Separation receipt inconsistent",
    )
    for observed, test in zip(checks["clock"], r["timing"]["examples"], strict=True):
        for key, leaf in [
            ("targets", "rows"),
            ("later_input", "negative"),
            ("stabilized", "warm_rows"),
            ("stabilized_later_input", "warm_negative"),
        ]:
            require(observed[key] == test["lead"]["5"][leaf], "Inconsistent time accounting")


def arrays(data, latency=None):
    for j, b in enumerate(data["examples"]):
        y = np.array(b["series"]["observed"])
        require(y.size == b["n"] and b["min_headroom"] >= 0, "Noncausal array replay")
        for k, method in b["methods"].items():
            err = (np.array(b["series"][k]) - y) ** 2
            pos = data["primary_index"]
            close(np.sqrt(err.mean()), method["rmse"][pos], "UTC comparison")
            close(np.sqrt(err.mean(axis=0)), method["by_device"][pos], "Per-device error")
        if latency:
            r = latency["examples"][j]
            require(r["date"] == b["date"], "Latency trials changed order")
            for device in r["matched"].values():
                for kind, val in device["all"]["rmse"].items():
                    a = np.array(device["self"]["rmse"][kind])
                    c = np.array(device["neighbors"]["rmse"][kind])
                    close(
                        (a * a + 3 * c * c) / 4, np.array(val) ** 2, "Latency group arithmetic"
                    )


def onsets(report):
    for result in report["results"].values():
        require(0 < result["complete"] <= result["opportunities"], "Issue counts invalid")
        require(result["addressable"] <= result["onsets"], "Impossible onset coverage")
        for name, row in result["methods"].items():
            require(
                sum(row["offsets"]) == row["hits"] <= result["addressable"], "Invalid hit count"
            )
            require(row["hits"] + row["false"] == row["alerts"], "Inconsistent onsets")
            require(row["threshold"] == report["rules"][name]["threshold"], "Unfrozen cutoff")
            close(
                row["false_per_week"],
                row["false"] * 336 / result["opportunities"],
                "Alert rate",
            )


def sensing(heights, library):
    from .catalogue import reflection
    from .observability import confusion

    for name, key in [("catalogue", "nonlinear"), ("resolution", "height")]:
        case = library[name]
        y = np.asarray(case[key]) >= 8
        match = np.asarray(case["matched"])
        require(len(y) == len(match) == case["words"] == 1024, "Incomplete census")
        require(np.all((0 <= match) & (match < len(y))), "Unknown phase word")
        require(case["exact"] == int((match == np.arange(len(y))).sum()), "Word match count")
        require(
            confusion(y, heights[match] >= 8) == case["confusion"], "Changed transport score"
        )
        require(reflection(y) == case["line"], "Changed reflected pairs")
        for g in case["geometry"].values():
            budget = g["budget"]
            for layout in budget["layouts"].values():
                curve = layout["curve"]
                require(len(curve) == len(budget["times"]), "Incomplete observation times")
                require(
                    curve[-1] == layout["radius"] and min(np.diff(curve)) >= 0, "Margin curve"
                )
                for q, first in zip(budget["radii"], layout["first"], strict=True):
                    at = next(
                        (t for t, v in zip(budget["times"], curve, strict=True) if v > q), None
                    )
                    require(first == at, "Inconsistent information arrival")
            close(
                g["max_margin"], budget["layouts"]["single"]["radius"], "Single-sensor design"
            )
            require(len(g["locations"]) == 25, "Missing test locations")
            for loc in g["locations"]:
                for row in loc["curve"]:
                    require(
                        0 <= row["zero_false"] <= row["one_false"] <= loc["positive"],
                        "Unattainable detections",
                    )
                    require(
                        0 <= row["min_errors"] <= loc["positive"] - row["zero_false"],
                        "Impossible error bound",
                    )
    a = np.asarray(library["catalogue"]["nonlinear"])
    b = np.asarray(library["resolution"]["height"])
    close(np.sqrt(np.mean((a - b) ** 2)), library["resolution"]["rmse"], "Census refinement")
    require(
        list(np.flatnonzero((a >= 8) != (b >= 8))) == library["resolution"]["changed_indices"],
        "Wrong refinement labels",
    )


def audit_physics(path, name):
    from .catalogue import basis, nearest, ordered_runs
    from .census import OFFSETS
    from .twins import catalogue, highest, packet

    report = read(path / f"{name}.json")
    with np.load(path / f"{name}.npz", allow_pickle=False) as f:
        data = ordered_runs(f)
        close(abs(f["drift"]).max(), report["max_abs_energy_drift"], "Energy drift")
    values = np.array([highest(row)[2] for row in data["trace"]])
    close(values, data["height"], "Wave heights")
    close(values, report["height" if name == "resolution" else "nonlinear"], "Reported heights")
    sea = packet()
    signs, _ = catalogue(sea, np.arange(-18.0, 18.01, 0.125))
    p = list(OFFSETS).index(138)
    ids, residual = nearest(basis(sea, signs)[:, p], data["history"][:, p])
    require(ids.tolist() == report["matched"], "Incorrect phase recovery")
    close(residual, report["residual"], "Sensor errors")
    return len(values)


def audit_signals(path, names):
    swift = None
    if "swift" in names:
        swift = read(path / "swift.json")
        arrays(swift)
        with np.load(path / "swift.npz", allow_pickle=False) as f:
            for j, example in enumerate(swift["examples"], 1):
                key = f"example{j}_"
                truth = f[key + "observed"]
                require(np.min(f[key + "timing"][:, :, :, 0]) >= 0, "Input after issue")
                for m, record in example["methods"].items():
                    p = f[key + m]
                    close(
                        np.sqrt(((p - truth) ** 2).mean(axis=(0, 2))),
                        record["rmse"],
                        "Replay RMSE",
                    )
                    close(p[:, swift["primary_index"]], example["series"][m], "Replay estimate")
    if "latency" in names:
        latency = read(path / "latency.json")
        if swift is not None:
            arrays(swift, latency)
        with np.load(path / "latency.npz", allow_pickle=False) as f:
            for j, example in enumerate(latency["examples"], 1):
                cut = len(f["common"])
                key = f"example{j}_"
                y = f[key + "observed"][-cut:]
                for device, s in example["matched"].items():
                    for mode, expected in s["all"]["rmse"].items():
                        field = "current" if mode == "current" else device + "_" + mode
                        p = f[key + field][-cut:]
                        close(
                            np.sqrt(((p - y) ** 2).mean(axis=(0, 2))), expected, "Delay replay"
                        )
