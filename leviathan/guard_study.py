"""Numerically challenge the joint sensor and control designs, with restart checks."""

from __future__ import annotations

import argparse
import hashlib
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import numpy as np
from scipy.fft import irfft2
from threadpoolctl import threadpool_limits

from . import launch, policy
from .euler import FreeSurface
from .evidence import CHECKS
from .records import digest, read, save, serialize
from .retime import change
from .twins import highest, sign_table

ANCHORS = (5, 8, 16, 128, 296, 384, 515)
EXTRA = ((288, -240.02), (288, -246), (-69, 75))
MENUS = ("single-pair.json", "co-design.json")
HOLD = "untreated"


def identity():
    return {
        **launch.specification(),
        "programs": digest(policy.SOURCE),
        "experiment": digest(Path(__file__)),
        **{
            k: digest(CHECKS / k)
            for k in (
                *MENUS,
                "sites-receipt.json",
                "continuous-receipt.json",
                "menus.json",
                "policy.json",
                "startup.json",
                "adjustment.json",
            )
        },
    }


def selection():
    old = read(CHECKS / "continuous-receipt.json")["hits"][HOLD]
    for j, item in enumerate(read(CHECKS / "sites-receipt.json")["extra"][HOLD]):
        for i in item["exposed"]:
            old.setdefault(str(i), []).append(625 + j)
    losses = read(CHECKS / "menus.json")["loss"][HOLD]
    pressure = [i for i, v in enumerate(losses) if v[1] >= 8000000]
    seen = set(ANCHORS) | {152, 176, 271, 399, 778}
    for name in ("policy", "startup"):
        seen.update(r["word"] for r in read(CHECKS / (name + ".json"))["runs"])
    seen.update(r["word"] for r in read(CHECKS / "adjustment.json")["fields"])
    unused = set(range(1024)) - seen - set(pressure)
    extra = sorted(
        unused, key=lambda i: hashlib.sha256(f"leviathan/outside/1:{i}".encode()).digest()
    )[:16]
    design = [read(CHECKS / k) for k in MENUS]
    jobs = []
    for i in sorted(set(pressure + extra) | set(ANCHORS)):
        jobs.append((i, HOLD))
        for n in (1, 2) if i in ANCHORS else (2,):
            study = design[n - 1]
            for k in ("A" + str(n), "B" + str(n)):
                if study["inner_um"][k][i][1] >= 8000000:
                    continue
                if set(study["hits"][k].get(str(i), [])) <= set(old.get(str(i), [])):
                    jobs.append((i, k))
    if len(pressure) != 81 or len(extra) != 16 or len(jobs) != len(set(jobs)):
        raise ValueError("Population changed")
    return pressure, extra, jobs


def delays(key):
    if key == HOLD:
        return np.zeros(48)
    if key not in ("A1", "B1", "A2", "B2"):
        raise ValueError("Unknown adjusted program")
    change_ms = read(CHECKS / MENUS[int(key[1]) - 1])["corrections_ms"]
    row = list(map(Decimal, read(policy.SOURCE)["commands"][key[0]]))
    for index, offset in change_ms.items():
        row[int(index)] += Decimal(offset) / 1000
    if max(map(abs, row)) > Decimal("0.260"):
        raise ValueError("Command exceeds timing cap")
    return np.array(row, float)


def locations(engine, sites):
    axis = np.array(sites, float)
    east = np.exp(axis[:, 0, None] * engine.dx[0]) / engine.size
    east[:, 1:-1] *= 2
    north = np.exp(axis[:, 1, None] * engine.dy[:, 0]) / engine.size
    return lambda eta: np.sum((north @ eta) * east, axis=1).real


def run(word, key, n):
    base, _ = launch.programs()
    signs = sign_table(base.groups)[word, base.group]
    sea = change(replace(base, split=base.split * signs), delays(key))
    engine = FreeSurface(n, sea.box, 3)
    z = engine.initial(sea, launch.START)
    initial = engine.energy(z)
    project = launch.local_projection(engine, sea.target)
    new = locations(engine, (*EXTRA, (0, 72), (288, -240)))
    wide = np.rint(launch.WIDE * n / sea.box).astype(int)
    if not np.allclose(wide * sea.box / n, launch.WIDE):
        raise ValueError("Misaligned grid")
    local = []
    rows = []
    discrepancy = 0.0
    final = round((launch.WINDOW[1] - launch.START) / launch.STEP)
    for i in range(final + 1):
        if launch.START + i * launch.STEP >= launch.WINDOW[0]:
            small = project(z[0])
            measured = irfft2(z[0])[np.ix_(wide, wide)]
            u = new(z[0])
            discrepancy = max(
                discrepancy,
                abs(u[3] - small[6, 6]),
                abs(u[3] - measured[15, 12]),
                abs(u[4] - measured[2, 24]),
            )
            rows.append(np.r_[measured.ravel(), u[:3]])
            local.append(small)
        if i < final:
            z = engine.step(z, launch.STEP)
    readings = np.asarray(rows)
    if readings.shape != (289, 628) or not np.isfinite(readings).all():
        raise ArithmeticError("Invalid propagated field")
    height = np.array([highest(z)[2] for z in readings.T])
    return dict(
        grid=n,
        word=word,
        command=key,
        inner=np.ptp(np.asarray(local), axis=0).max(),
        height=height,
        drift=engine.energy(z) / initial - 1,
        discrepancy=discrepancy,
    )


def validate(row, n, word, key):
    if (row["grid"], row["word"], row["command"]) != (n, word, key):
        raise ValueError("Wrong trial")
    values = np.asarray(row["height"])
    if (
        values.shape != (628,)
        or not np.isfinite(values).all()
        or values.min() < 0
        or not np.isfinite([row[f] for f in ("inner", "discrepancy", "drift")]).all()
        or not 0 <= row["discrepancy"] <= 1e-10
        or row["inner"] + 1e-10 < values[387]
    ):
        raise ValueError("Invalid spatial comparison")


def lookup(out, source, n, w, key, compute):
    path = out / f"{n}-{w}-{key}.json"
    if path.is_symlink():
        raise ValueError("Linked output")
    if not path.exists():
        if not compute:
            raise ValueError(f"Missing {path.name}. Finish all partitions first.")
        row = run(w, key, n)
        validate(row, n, w, key)
        if identity() != source:
            raise ValueError("Solver changed during replay")
        token = hashlib.sha256(serialize([source, row]).encode()).hexdigest()
        save(path, dict(source=source, value=row, sha256=token))
    result = read(path)
    row = result["value"]
    validate(row, n, w, key)
    digest0 = hashlib.sha256(serialize([source, row]).encode()).hexdigest()
    if result["source"] != source or result["sha256"] != digest0:
        raise ValueError(f"Stale record {path.name}")
    return row


def compare(rows):
    before = {}
    result = []
    for row in rows:
        key = row["command"]
        w = row["word"]
        if key == HOLD:
            before[w] = row
        x = np.asarray(before[w]["height"])
        y = np.asarray(row["height"])
        new = np.flatnonzero((x < 8) & (y >= 8))
        peak = int(new[y[new].argmax()]) if new.size else None
        result.append(
            dict(
                word=w,
                command=key,
                inner=row["inner"],
                wide_max=float(y.max()),
                peak=int(y.argmax()),
                drift=row["drift"],
                discrepancy=row["discrepancy"],
                high=np.flatnonzero(y >= 8).tolist(),
                added=new.tolist(),
                worst=None if peak is None else [peak, float(x[peak]), float(y[peak])],
            )
        )
    return result


def refined(rows):
    result = {(r["word"], r["command"]) for r in rows if r["word"] in ANCHORS}
    candidates = [r for r in rows if r["word"] not in ANCHORS and r["command"] != HOLD]
    for selection, score in [
        (candidates, lambda r: r["inner"]),
        ([r for r in candidates if r["worst"]], lambda r: r["worst"][2]),
    ]:
        for r in sorted(selection, key=lambda r: (-score(r), r["word"], r["command"]))[:3]:
            result.add((r["word"], r["command"]))
            result.add((r["word"], HOLD))
    return [(r["word"], r["command"]) for r in rows if (r["word"], r["command"]) in result]


def process(out, part=0, parts=1, finish=False, progress=print):
    if not 0 <= part < parts <= 512 or out.is_symlink():
        raise ValueError("Invalid partition or output")
    out.mkdir(exist_ok=True, parents=True)
    source = identity()
    pressure, extra, jobs = selection()
    plan = dict(source=source, pressure=pressure, outside=extra, jobs=jobs)
    if any(out.iterdir()) and not (out / "plan.json").is_file():
        raise ValueError("Choose an empty replay directory")
    policy.record(out / "plan.json", plan)

    def series(grid, todo):
        for i, (w, k) in enumerate(todo[part::parts]):
            row = lookup(out, source, grid, w, k, True)
            progress(
                f"{grid} {i + 1}/{len(todo[part::parts])} world {w} {k} inner {row['inner']:.5f} m"
            )

    with threadpool_limits(limits=1):
        if not finish:
            series(96, jobs)
        if finish or parts == 1:
            a = compare([lookup(out, source, 96, w, k, False) for w, k in jobs])
            todo = refined(a)
            series(144, todo)
            if parts == 1:
                b = compare([lookup(out, source, 144, w, k, False) for w, k in todo])
                policy.record(out / "guarded.json", dict(**plan, coarse=a, fine=b))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("runs/local/guarded"))
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--finish", action="store_true")
    args = p.parse_args()
    process(args.out, args.part, args.parts, args.finish, lambda r: print(r, flush=True))
