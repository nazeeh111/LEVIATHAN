"""Independent experiment stages and checked local restart records."""

from __future__ import annotations

import hashlib
import importlib.metadata
import platform
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from . import __version__
from .archive import FIELD, SOURCES, source
from .records import digest, read, save, serialize

ROOT = Path(__file__).parent
JOBS = {
    "primary": (2, 2, None),
    "three": (6, 2, None),
    "six": (12, 2, None),
    "strict": (2, 2.2, None),
    "absolute": (2, 2, 4),
}
GROUPS = {
    "twins": (),
    "euler": (),
    "control": (),
    "challenge": (),
    "discovery": (),
    "arrays": ("yura", "ewdm"),
    "swift": ("swift",),
    "latency": ("swift",),
    "orbital": ("orbital",),
    "overlap": ("k14",),
    "tables": FIELD,
    **dict.fromkeys(JOBS, FIELD),
    "followup": (*FIELD, "future"),
    "onsets": FIELD,
    "catalogue": (),
    "resolution": (),
}
DEPS = {
    **{k: ("tables",) for k in JOBS},
    "followup": ("tables", "primary"),
    "onsets": ("tables",),
    "challenge": ("control",),
    "resolution": ("catalogue",),
}
SETS = {
    "bench": ("twins", "discovery"),
    "simulation": ("twins", "discovery", "euler", "control", "challenge"),
    "field": ("arrays", "orbital", "swift", "latency", "overlap", *JOBS, "followup", "onsets"),
    "core": ("simulation", "field"),
    "all": tuple(GROUPS),
}
# Include every file that contributes to each numerical result in its resume key.
MODULES = {
    "twins": "twins bounds",
    "euler": "euler twins",
    "control": "retime euler twins",
    "challenge": "challenge retime euler twins",
    "discovery": "envelope scientist interrogate",
    "arrays": "gauges metrics observations response",
    "swift": "arraytrial clocks transport metrics observations",
    "latency": "latency arraytrial clocks transport metrics observations",
    "orbital": "orbital events twins gauges metrics observations",
    "overlap": "dependence field grammar metrics observations",
    "tables": "observations",
    "followup": "followup field observations grammar metrics",
    "onsets": "onsets field observations grammar metrics",
    "catalogue": "catalogue census euler twins layout observability",
    "resolution": "resolution catalogue census euler twins layout observability",
}
MODULES.update(dict.fromkeys(JOBS, "field observations grammar metrics"))


# Explicit inventories prevent a shortened receipt from silently dropping results.
OUTPUTS = {
    "twins": ("physics/twins.json", "physics/bounds.json"),
    "euler": ("physics/euler.json",),
    "control": ("physics/control.json",),
    "challenge": ("physics/challenge.json",),
    "discovery": ("scientist/law.json", "scientist/contrast.json"),
    "arrays": (
        "physics/yura.json",
        "physics/ewdm.json",
        "physics/yura_response.json",
        "physics/ewdm_response.json",
    ),
    "swift": ("physics/timing.json", "physics/swift.json", "physics/swift.npz"),
    "latency": ("physics/latency.json", "physics/latency.npz"),
    "orbital": ("physics/orbital.json", "physics/cases.json"),
    "overlap": ("field/overlap.json",),
    "tables": ("field/audit.json", "field/tables.npz"),
    "followup": ("field/followup.json", "field/followup.npz"),
    "onsets": ("field/onsets.json", "field/onsets.npz"),
    "catalogue": ("physics/catalogue.json", "physics/catalogue.npz"),
    "resolution": ("physics/resolution.json", "physics/resolution.npz"),
    **{
        k: tuple(
            f"field/{k}/{name}" for name in ("report.json", "model.json", "predictions.npz")
        )
        for k in JOBS
    },
}


def environment():
    return dict(
        python=platform.python_version(),
        machine=platform.machine(),
        leviathan=__version__,
        **{
            p: importlib.metadata.version(p)
            for p in ["numpy", "scipy", "scikit-learn", "threadpoolctl"]
        },
    )


def stages(names):
    seen = []

    def visit(name):
        if name in seen:
            return
        if name in SETS:
            for member in SETS[name]:
                visit(member)
            return
        if name not in GROUPS:
            raise ValueError(f"Unknown stage {name}")
        for dep in DEPS.get(name, ()):
            visit(dep)
        seen.append(name)

    for name in names:
        visit(name)
    return seen


def cache_tables(tables, path):
    np.savez_compressed(
        path,
        **{
            name + suffix: values[i]
            for name, values in tables.items()
            for i, suffix in enumerate(["_t", "_x"])
        },
    )


def open_tables(path):
    from .observations import STATIONS

    with np.load(path, allow_pickle=False) as a:
        return {s: (a[s + "_t"], a[s + "_x"]) for s in STATIONS}


def run_one(stage, raw, out, progress, orbits):
    files = []
    physics = out / "physics"
    field = out / "field"

    def record(path, value):
        save(path, value)
        files.append(path)

    if stage == "twins":
        from .bounds import evaluate
        from .twins import run

        record(physics / "twins.json", run())
        record(physics / "bounds.json", evaluate())
    elif stage == "euler":
        from .euler import verify_evolution

        record(physics / "euler.json", verify_evolution(progress=progress))
    elif stage == "control":
        from .retime import control

        record(physics / "control.json", control(progress=progress))
    elif stage == "challenge":
        from .challenge import challenge

        record(physics / "challenge.json", challenge(read(physics / "control.json"), progress))
    elif stage == "discovery":
        from .interrogate import robustness
        from .scientist import investigate

        record(out / "scientist/law.json", investigate(progress=progress))
        record(out / "scientist/contrast.json", robustness())
    elif stage == "arrays":
        from .gauges import evaluate, load_window
        from .response import replay

        for site, rate in [("yura", 1.0), ("ewdm", 2.5)]:
            report, frames, pred = evaluate(load_window(raw, site), progress, rate)
            record(physics / f"{site}.json", report)
            record(physics / f"{site}_response.json", replay(frames, pred, rate))
    elif stage == "swift":
        from .arraytrial import trial
        from .clocks import timing

        record(physics / "timing.json", timing(raw))
        record(physics / "swift.json", trial(raw, physics / "swift.npz", progress))
        files.append(physics / "swift.npz")
    elif stage == "latency":
        from .latency import trial

        record(physics / "latency.json", trial(raw, physics / "latency.npz", progress))
        files.append(physics / "latency.npz")
    elif stage == "orbital":
        from .events import replays
        from .orbital import study

        record(physics / "orbital.json", study(raw, progress))
        record(physics / "cases.json", replays(raw, progress))
    elif stage == "overlap":
        from .dependence import run

        record(field / "overlap.json", run(raw))
    elif stage == "tables":
        from .observations import load_tables

        data, audit = load_tables(raw)
        record(field / "audit.json", audit)
        files.append(field / "tables.npz")
        cache_tables(data, files[-1])
    elif stage in JOBS:
        from .field import benchmark

        benchmark(
            open_tables(field / "tables.npz"), field / stage, *JOBS[stage], progress=progress
        )
        files.extend(
            field / stage / f for f in ("report.json", "predictions.npz", "model.json")
        )
    elif stage == "followup":
        from .followup import trial

        trial(raw, open_tables(field / "tables.npz"), field, progress)
        files.extend([field / "followup.json", field / "followup.npz"])
    elif stage == "onsets":
        from .onsets import study

        study(open_tables(field / "tables.npz"), raw, field, progress)
        files.extend([field / "onsets.json", field / "onsets.npz"])
    elif stage == "catalogue":
        from .catalogue import evaluate
        from .census import compute

        physics.mkdir(parents=True, exist_ok=True)
        compute(orbits, progress=progress)
        report = evaluate(orbits, progress=progress, archive=physics / "catalogue.npz")
        record(physics / "catalogue.json", report)
        files.append(physics / "catalogue.npz")
    elif stage == "resolution":
        from .resolution import evaluate

        report = evaluate(
            orbits, physics / "catalogue.npz", physics / "resolution.npz", progress
        )
        record(physics / "resolution.json", report)
        files.append(physics / "resolution.npz")
    else:
        raise ValueError("Unknown stage")
    return {str(f.relative_to(out)): digest(f) for f in files}


def stage_inputs(stage):
    return {k: v["sha256"] for k, v in SOURCES.items() if v["source"] in GROUPS[stage]}


def specification(stage, parents, env):
    inputs = stage_inputs(stage)
    return dict(
        inputs=inputs,
        sources={name: SOURCES[name] for name in inputs},
        code={
            s: digest(ROOT / (s + ".py"))
            for s in (*MODULES[stage].split(), "__init__", "records", "archive", "workflow")
        },
        env=env,
        parents=parents,
    )


def fingerprint(data):
    return hashlib.sha256(serialize(data).encode()).hexdigest()


def checked(stage, out, identity=None):
    receipt = read(out / ".stages" / f"{stage}.json")
    if identity is not None and identity != receipt.get("identity"):
        raise ValueError(
            f"Inputs or code have changed for {stage}. Use a fresh output directory."
        )
    if set(receipt.get("files", {})) != set(OUTPUTS[stage]) or receipt["stage"] != stage:
        raise ValueError("Incomplete or mismatched result manifest")
    parents = {
        dep: read(out / ".stages" / f"{dep}.json")["files"] for dep in DEPS.get(stage, ())
    }
    expected_spec = specification(stage, parents, receipt["env"])
    if receipt["identity"] != fingerprint(expected_spec) or any(
        receipt.get(key) != value for key, value in expected_spec.items()
    ):
        raise ValueError(f"Changed code, inputs or dependency record for {stage}")
    for name, expected in receipt["files"].items():
        dest = out / name
        if (
            not dest.resolve().is_relative_to(out.resolve())
            or not dest.is_file()
            or digest(dest) != expected
        ):
            raise ValueError(
                f"Corrupt or missing result: {name}. Rebuild in a fresh directory."
            )
    return receipt


def run_stages(names, raw, out, progress=print, orbits=None):
    """Resume complete stages from checked receipts, without overwriting old studies."""
    completed = {}
    todo = stages(names)
    orbits = orbits or out / "orbits"
    if out.exists() and any(out.iterdir()) and not (out / ".stages").is_dir():
        raise ValueError("This output folder is occupied. Choose a new run folder.")
    if (out / ".stages").is_symlink():
        raise ValueError("The stage directory cannot be a symlink")
    (out / ".stages").mkdir(parents=True, exist_ok=True)
    verified = set()
    with threadpool_limits(limits=1):
        for stage in todo:
            for file in stage_inputs(stage):
                if file not in verified:
                    source(raw, file)
                    verified.add(file)
            parents = {dep: completed[dep]["files"] for dep in DEPS.get(stage, ())}
            data = specification(stage, parents, environment())
            identity = fingerprint(data)
            receipt = out / ".stages" / f"{stage}.json"
            pending = receipt.with_suffix(".pending")
            if receipt.is_symlink() or pending.is_symlink():
                raise ValueError("Stage records cannot be symlinks")
            if receipt.exists():
                completed[stage] = checked(stage, out, identity)
                progress(f"Verified {stage}, reusing its outputs")
                continue
            if pending.exists() and pending.read_text().strip() != identity:
                raise ValueError(
                    f"Unfinished {stage} had different inputs. Choose a fresh directory."
                )
            for name in OUTPUTS[stage]:
                destination = out / name
                if (
                    not destination.resolve().is_relative_to(out.resolve())
                    or destination.is_symlink()
                    or (destination.exists() and not pending.exists())
                ):
                    raise ValueError(f"Refusing to replace an unowned result: {name}")
            # A pending receipt identifies an interrupted deterministic local computation.
            # All raw material has been checked above before recomputing the stage.
            pending.write_text(identity)
            progress(f"Running {stage}")
            files = run_one(stage, raw, out, progress, orbits)
            if specification(stage, parents, data["env"]) != data:
                raise ValueError(f"Code changed during {stage}. Use a fresh run folder.")
            save(receipt, dict(stage=stage, identity=identity, files=files, **data))
            completed[stage] = checked(stage, out, identity)
            pending.unlink(missing_ok=True)
    return completed
