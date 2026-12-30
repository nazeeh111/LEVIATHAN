"""Targeted third-order challenge of the one-sign launch policy.

Use --part I --parts K from disjoint workers if desired, and then --finish.
The earlier pilot run supplies the simulations that both designs require.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from . import policy
from .evidence import CHECKS
from .records import digest, read, save, serialize


def identity():
    return dict(
        **policy.identity(),
        startup=digest(Path(__file__)),
        sign=digest(CHECKS / "sign-receipt.json"),
        menu=digest(CHECKS / "menus.json"),
    )


def plan(previous):
    ident = identity()
    if previous["identity"] != policy.identity():
        raise ValueError("A different simulator produced the earlier study")
    record = read(CHECKS / "sign-receipt.json")
    menu = read(CHECKS / "menus.json")
    if record["menu_sha256"] != ident["menu"] or menu["schedules"] != ident["commands"]:
        raise ValueError("Commands and proof inputs differ")
    if len(previous["selected"]) != 38 or record["zero"]["error_um"] != 550000:
        raise ValueError("Challenge definition changed")
    extra = np.random.default_rng(87213).choice(1024, 16, replace=False).tolist()
    priority = set(previous["selected"]) | {0, 30, 532, 271, 1, 16} | set(extra)
    jobs, count = [], 0
    for w, (lo, hi) in enumerate(record["levels_um"]):
        for command, enabled in [("A", hi >= -550000), ("B", lo <= 550000)]:
            if enabled:
                upper = menu["loss"][command][w][1]
                if upper >= 8000000:
                    raise ValueError("Linear bound failed")
                count += 1
                if w in priority or upper >= 7000000:
                    jobs.append([w, command])
    if count != record["zero"]["checked"]:
        raise ValueError("Eligibility changed")
    jobs.sort(key=lambda pair: (-menu["loss"][pair[1]][pair[0]][1], pair[0], pair[1]))
    return dict(
        identity=ident,
        random=extra,
        eligible=count,
        jobs=jobs,
        reused=[j for j in jobs if j in previous["jobs"]],
    )


def audit(value, word, command, grid):
    vals = [
        value[k] for k in ("inner", "target", "wider", "local_wave", "drift", "disagreement")
    ]
    if (value["word"], value["command"], value["grid"]) != (word, command, grid) or not all(
        np.isfinite(vals)
    ):
        raise ValueError("Unmatched challenge result")
    if (
        value["disagreement"] > 1e-10
        or not 0 <= value["target"] <= value["local_wave"] + 1e-10 <= value["inner"] + 2e-10
        or (value["count"] > 0) != (value["inner"] >= 8)
        or (value["wide_count"] > 0) != (value["wider"] >= 8)
    ):
        raise ValueError("Invalid sampled measurements")


def get(folder, ident, job, n, run):
    word, key = job
    path = folder / f"{n}-{word}-{key}.json"
    if path.is_symlink():
        raise ValueError("Unsafe run target")
    if not path.exists():
        if not run:
            raise ValueError(f"Missing {path.name}. Complete every partition first.")
        row = policy.launch(word, key, n)
        audit(row, word, key, n)
        if identity() != ident:
            raise ValueError("Simulation code changed")
        proof = hashlib.sha256(serialize([ident, row]).encode()).hexdigest()
        save(path, dict(identity=ident, value=row, sha256=proof))
    packet = read(path)
    row = packet["value"]
    if (
        packet["identity"] != ident
        or packet["sha256"] != hashlib.sha256(serialize([ident, row]).encode()).hexdigest()
    ):
        raise ValueError("Changed startup replay")
    audit(row, word, key, n)
    return row


def refine(rows):
    ranked = (
        sorted(rows, key=lambda v: -v["inner"])[:4]
        + sorted(rows, key=lambda v: -v["wider"])[:2]
    )
    return list(dict.fromkeys((v["word"], v["command"]) for v in ranked))


def finish(folder, data, reference):
    if reference["identity"] != policy.identity() or serialize(plan(reference)) != serialize(
        data
    ):
        raise ValueError("Changed first study")
    old = {
        (v["word"], v["command"], v["grid"]): v
        for v in [*reference["runs"], *reference["refined"]]
    }

    def lookup(job, n, run):
        item = old.get((*job, n))
        if item is not None:
            audit(item, *job, n)
            return item
        return get(folder, data["identity"], job, n, run)

    rows = [lookup(job, 96, False) for job in data["jobs"]]
    refined = []
    for job in refine(rows):
        print(f"Refining {job}", flush=True)
        refined.append(lookup(job, 144, True))
    result = dict(**data, runs=rows, refined=refined)
    policy.record(folder / "startup.json", result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy", type=Path, default=Path("runs/local/policy"))
    p.add_argument("--out", type=Path, default=Path("runs/local/startup"))
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--finish", action="store_true")
    args = p.parse_args()
    if not 0 <= args.part < args.parts <= 1024:
        p.error("Require zero-based part index below the number of parts")
    folder = args.out
    if folder.is_symlink() or (
        folder.exists() and any(folder.iterdir()) and not (folder / "design.json").is_file()
    ):
        raise ValueError("Use a dedicated result directory")
    folder.mkdir(exist_ok=True, parents=True)
    with threadpool_limits(1):
        data = plan(read(args.policy / "design.json"))
        policy.record(folder / "design.json", data)
        jobs = [q for q in data["jobs"] if q not in data["reused"]]
        if not args.finish:
            part = jobs[args.part :: args.parts]
            print(
                f"{len(data['jobs'])} selected, {len(data['reused'])} shared, {len(part)} in this partition",
                flush=True,
            )
            for i, job in enumerate(part, 1):
                row = get(folder, data["identity"], job, 96, True)
                print(f"{i}/{len(part)} · {job} · {row['inner']:.6f} m", flush=True)
        if args.finish or args.parts == 1:
            result = finish(folder, data, read(args.policy / "policy.json"))
            print(
                f"Checked {len(result['runs'])} runs plus {len(result['refined'])} refinements"
            )


if __name__ == "__main__":
    main()
