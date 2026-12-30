"""Local orchestration for the separately planned observation and launch studies."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from .archive import verify
from .records import digest, read, save, serialize
from .workflow import ROOT, environment, fingerprint, stages

COAST = read(ROOT / "coast-sources.json")
AMETS = read(ROOT / "amets-sources.json")
FIELD_INPUTS = {"coast": COAST, "amets": AMETS}
EXPERIMENTS = {
    "launch": ("launch/replay.json", "launch euler retime twins"),
    "crossing": ("crossing/crossing.json", "crossing euler twins"),
    "recovery": ("recovery.json", "recovery"),
    "design": ("design.json", "design recovery"),
    "spectral": ("spectral.json", "spectral design recovery"),
    "coast": ("coast/coast.json", "coast observations metrics archive workflow"),
    "amets": ("amets/amets.json", "amets coast observations metrics archive workflow"),
}


def split(names):
    """The core set stays small enough for a workstation. All includes each extension."""
    extra = [
        key for key in EXPERIMENTS if key in names or "all" in names or "extended" in names
    ]
    core = [n for n in names if n not in EXPERIMENTS and n != "extended"]
    stages(core)
    return core, extra


def report_path(name):
    return "extended/" + EXPERIMENTS[name][0]


def spec(name, env):
    modules = EXPERIMENTS[name][1].split()
    sources = FIELD_INPUTS.get(name, {})
    files = {
        s: digest(ROOT / (s + ".py")) for s in (*modules, "records", "__init__", "extended")
    }
    if name == "launch":
        for doc in ("launch.json", "modes.json"):
            from .evidence import CHECKS

            files[doc] = digest(CHECKS / doc)
    return dict(
        code=files,
        env=env,
        inputs={k: v["sha256"] for k, v in sources.items()},
        parents={},
        sources=sources,
    )


def verify_record(name, value, meta):
    """Check the reduced manifest against the installed numerical source and reported values."""
    description = spec(name, meta["env"])
    expected = fingerprint(description)
    if (
        meta["id"] != expected
        or meta["inputs"] != description["inputs"]
        or meta["code"] != description["code"]
    ):
        raise ValueError(f"Changed extension identity: {name}")
    checksum = hashlib.sha256((serialize(value) + "\n").encode()).hexdigest()
    if meta["files"] != {report_path(name): checksum}:
        raise ValueError(f"Changed numerical report: {name}")
    if name == "crossing":
        from .twins import highest

        for trial in value["runs"]:
            if max(trial["line_errors"]) > 1e-9:
                raise ValueError("Broken rotation symmetry")
            for key in ("a", "b"):
                x = trial[key]
                if not np.isclose(highest(np.asarray(x["target"]))[2], x["height"]):
                    raise ValueError("Crossed-line result mismatch")
    if name == "recovery":
        if len(value["layout"]) != 6:
            raise ValueError("Unexpected recovery design count")
        for item in value["layout"].values():
            for row in item["tests"]:
                if any(abs(e["upper"] - e["lower"]) > 1e-5 for e in row):
                    raise ValueError("Recovery bounds disagree")
    if name == "spectral":
        if value["combinations"] != 832 or value["geometries"] != 16:
            raise ValueError("Incomplete spectral comparison")
        for n, item in value["by_duration"].items():
            if (
                n not in ("180", "600")
                or len(item["shapes"]) != 16
                or sum(k["translations_and_reflections"] for k in item["shapes"]) != 832
                or item["lower"] > item["best"]["continuous"]
                or item["lower"] != min(k["floor"] for k in item["shapes"])
            ):
                raise ValueError("Inconsistent placement bound")
    if name == "design":
        for rows in value["predictions"].values():
            for row in rows.values():
                if not np.isclose(max(row["upper"]) + row["remainder"], row["continuous"]):
                    raise ValueError("Inconsistent continuous bound")
    if name == "amets":
        if value["sources"] != AMETS or set(value["models"]) != {"amets_a", "amets_b"}:
            raise ValueError("Incomplete Irish study")
        for site, model in value["models"].items():
            if model["config"]["site"] != site or not 0 < model["scored"] <= model["eligible"]:
                raise ValueError("Incorrect Irish population")
            for rule in model["deadlines"].values():
                for measurement in rule["models"].values():
                    a = measurement["onsets"]
                    if (
                        a["hits"] + a["false"] + a["unresolved"] != a["alerts"]
                        or a["misses"] + a["hits"] != a["starts"]
                    ):
                        raise ValueError("Changed Irish warning counts")
            if len(model["local"]) != 6 or len(model["deadlines"]) != 5:
                raise ValueError("Incomplete deadline comparison")
    if name == "coast":
        if value["sources"] != COAST or len(value["models"]) != 8:
            raise ValueError("Incomplete regional experiment")
        for key, model in value["models"].items():
            if model["scored"] + model["missing"] != model["eligible"]:
                raise ValueError(f"Exposure count changed for {key}")
            for trial in model["hazard"].values():
                a = trial["decision"]
                if (
                    a["hits"] + a["misses"] != model["events"]
                    or a["hits"] + a["false"] != a["alerts"]
                ):
                    raise ValueError(f"Inconsistent regional decisions for {key}")
    if name == "launch":
        for trial in value["runs"].values():
            if trial["maximum_grid_discrepancy"] > 1e-10:
                raise ValueError("Grid misalignment")
            for site in ["patch", "wide"]:
                for key in ["range", "wave"]:
                    result = trial[site][key]
                    matrix = np.asarray(result["values"])
                    if (
                        np.max(matrix) != result["max"]
                        or (matrix >= 8).sum() != result["exceeding"]
                    ):
                        raise ValueError("Nonlinear survey mismatch")
    return True


def checked(name, out):
    record = read(out / ".stages" / f"{name}.json")
    path = out / report_path(name)
    if path.is_symlink() or not path.resolve().is_relative_to(out.resolve()):
        raise ValueError("Invalid extension location")
    value = read(path)
    verify_record(name, value, record)
    if digest(path) != record["files"][report_path(name)]:
        raise ValueError("Changed extension bytes")
    if name in FIELD_INPUTS:
        seal = path.parent / "sealed.json"
        if seal.is_symlink() or digest(seal) != value["sha256"]:
            raise ValueError("Modified sealed forecast index")
        for job, info in value["models"].items():
            expected = info["sha256"] if name == "coast" else value["files"][job]
            predictions = path.parent / (job + ".npz")
            if predictions.is_symlink() or digest(predictions) != expected:
                raise ValueError(f"Modified paired-buoy predictions: {job}")
    return record


def verify_inputs(raw, studies):
    count = 0
    for study in studies:
        for name, entry in FIELD_INPUTS.get(study, {}).items():
            verify(raw / name, entry)
            count += 1
    return count


def run(names, raw, out, progress=print):
    raw, out = Path(raw), Path(out)
    for name in names:
        folder = out / "extended"
        path = out / report_path(name)
        stage = out / ".stages" / (name + ".json")
        if any(v.is_symlink() for v in (folder, path, path.parent, stage)):
            raise ValueError("Linked extension destination")
        if name in FIELD_INPUTS:
            verify_inputs(raw, [name])
        if stage.exists():
            receipt = checked(name, out)
            if receipt["env"] != environment():
                raise ValueError("Runtime changed. Choose a fresh run directory.")
            progress(f"Reusing verified {name}")
            continue
        desc = spec(name, environment())
        progress(f"Running {name}")
        if name == "launch":
            from .launch import replay

            replay(path.parent, progress)
        elif name == "crossing":
            from .crossing import study

            study(path.parent)
        elif name in FIELD_INPUTS:
            if name == "amets":
                from .amets import assess, seal
            else:
                from .coast import assess, seal

            seal(raw, path.parent, progress)
            assess(raw, path.parent)
        elif name in ("recovery", "design", "spectral"):
            if name == "spectral":
                from .spectral import study
            elif name == "design":
                from .design import study
            else:
                from .recovery import study
            value = study(progress)
            if path.exists() and serialize(value) != serialize(read(path)):
                raise ValueError("Result exists with different content")
            if not path.exists():
                save(path, value)
        if desc != spec(name, environment()):
            raise ValueError("Extension source changed during run")
        record = dict(
            id=fingerprint(desc),
            files={report_path(name): digest(path)},
            inputs=desc["inputs"],
            code=desc["code"],
            env=desc["env"],
        )
        verify_record(name, read(path), record)
        save(stage, record)
        checked(name, out)
