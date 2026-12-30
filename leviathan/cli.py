"""Local command line interface for the LEVIATHAN research instrument."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import subprocess
import sys
from pathlib import Path

from . import __version__, extended
from .archive import fetch
from .evidence import WEB, fingerprint, load_bundle, package, single_file
from .records import builtin
from .safeguard import OPTIONS
from .scenarios import EXAMPLES
from .workflow import GROUPS, JOBS, SETS, run_stages, stages


def show(data):
    print(json.dumps(data, default=builtin, indent=2, allow_nan=False))


def write_new(path, text):
    with path.open("x", encoding="utf-8") as f:
        f.write(text)
    print(path)


def options():
    parser = argparse.ArgumentParser(
        prog="leviathan", description="Research only. No live alerts."
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, summary in (
        ("fetch", "Verify or download pinned public study inputs"),
        ("run", "Run experiments offline, reusing verified completed stages"),
        ("verify", "Check the shipped evidence or a local run"),
    ):
        p = commands.add_parser(name, help=summary)
        p.add_argument(
            "stages",
            nargs="*",
            metavar="STAGE",
            help=", ".join(
                list(SETS) + list(GROUPS) + ["extended"] + list(extended.EXPERIMENTS)
            ),
        )
        if name != "verify":
            p.add_argument("--raw", type=Path, default=Path("work/raw"))
        else:
            p.add_argument(
                "--proofs",
                action="store_true",
                help="Also run the independent numerical checkers",
            )
            p.add_argument(
                "--raw",
                type=Path,
                help="Also verify raw files for a run or GPS records with --proofs",
            )
        if name == "run":
            p.add_argument(
                "--orbits",
                type=Path,
                help="Reuse checked spectral runs. Default is the run folder's orbits directory.",
            )
        if name != "fetch":
            p.add_argument(
                "--out", type=Path, default=Path("runs/local") if name == "run" else None
            )
    p = commands.add_parser(
        "export", help="Write a self-contained HTML instrument or JSON study"
    )
    p.add_argument("path", type=Path)
    p.add_argument("--from-run", type=Path)
    p = commands.add_parser(
        "forecast", help="Evaluate one research equation with a local 12-report history"
    )
    p.add_argument("csv", type=Path)
    p.add_argument("--trial", choices=JOBS, default="primary")
    p = commands.add_parser(
        "recover", help="Infer nonlinear response intervals from measured changes"
    )
    p.add_argument("pairs", type=Path)
    p = commands.add_parser("learn", help="Infer a power-contrast law from intensity frames")
    p.add_argument("trials", nargs="+", type=Path)
    p.add_argument("--levels", action="append", nargs=2, type=float, metavar=("LOW", "HIGH"))
    p = commands.add_parser(
        "example", help="Create an intensity trial, height history or decision table"
    )
    p.add_argument("path", type=Path)
    p.add_argument(
        "--scenario", choices=(*EXAMPLES, *OPTIONS), help="Write a design example as a CSV"
    )
    p = commands.add_parser(
        "decide", help="Find a minimum-cost measurement plan, or explain why none suffices"
    )
    p.add_argument("csv", type=Path, help="A table of worlds, sensor intervals and losses")
    p.add_argument("--limit", required=True, help="Require loss strictly below this number")
    p.add_argument("--error", default="0", help="Extra absolute error per reading")
    p.add_argument("--by", type=int, default=1000000, help="Latest allowed availability tick")
    p.add_argument("--missing", type=int, default=0, help="Whole sensors allowed to be lost")
    p.add_argument(
        "--read", action="append", metavar="SENSOR=VALUE", help="Evaluate a partial report"
    )
    p.add_argument(
        "--test",
        type=Path,
        help="Challenge the chosen panel on a separate table of measured reports",
    )
    p.add_argument(
        "--alternatives",
        action="store_true",
        help="Check the smallest change to each measurement constraint if the design fails",
    )
    p.add_argument("--out", type=Path, help="Save the design for independent checking")
    p = commands.add_parser("serve", help="Serve the offline app only on this computer")
    p.add_argument("--port", type=int, default=8174)
    return parser


def execute(args):
    if args.command == "fetch":
        if not args.stages:
            raise ValueError(
                "Name the desired study. 'all' and 'field' include non-commercial Yura data."
            )
        primary, extra = extended.split(args.stages)
        groups = {s for k in stages(primary) for s in GROUPS[k]}
        if "yura" in groups:
            print("The Yura archive is for non-commercial use only.", file=sys.stderr)
        names = fetch(args.raw, groups)
        if "coast" in extra:
            from .coast import fetch as fetch_coast

            fetch_coast(args.raw)
            names.extend(extended.COAST)
        if "amets" in extra:
            from .amets import fetch as fetch_amets

            fetch_amets(args.raw)
            names.extend(extended.AMETS)
        show(dict(verified=names))
    elif args.command == "run":
        primary, extra = extended.split(args.stages or ["bench"])
        run_stages(
            primary,
            args.raw,
            args.out,
            lambda m: print(m, flush=True),
            args.orbits,
        )
        extended.run(extra, args.raw, args.out, lambda msg: print(msg, flush=True))
    elif args.command == "verify":
        from .validation import audit_run, validate_study

        if args.out:
            primary, extra = extended.split(args.stages or ["all"])
            result = audit_run(args.out, primary)
            for name in extra:
                extended.checked(name, args.out)
            result["extensions"] = extra
            if args.raw:
                from .archive import source
                from .workflow import stage_inputs

                inputs = {f for k in result["stages"] for f in stage_inputs(k)}
                for file in inputs:
                    source(args.raw, file)
                result["verified_inputs"] = len(inputs) + extended.verify_inputs(
                    args.raw, extra
                )
        elif args.stages:
            raise ValueError("Use --out FOLDER to check individual local stages")
        else:
            data = load_bundle()
            if args.raw and not args.proofs:
                raise ValueError("Use --raw with --out or --proofs")
            result = dict(**validate_study(data), study_sha256=fingerprint(data))
        if args.proofs:
            from .audit import proofs

            result["independent"] = proofs(
                args.out, args.raw, result.get("stages", []), result.get("extensions", [])
            )
        show(result)
    elif args.command == "recover":
        from decimal import Decimal

        from .response_graph import reconstruct

        try:
            result = reconstruct(
                json.loads(args.pairs.read_text(encoding="utf8"), parse_float=Decimal)
            )
        except (TypeError, KeyError, OverflowError) as error:
            raise ValueError("Invalid power-contrast study. See docs/response.md") from error
        show(result)
    elif args.command == "learn":
        from .experiment import POWER_MENU, learn

        show(learn(args.trials, args.levels or POWER_MENU))
    elif args.command == "forecast":
        from .field import issue
        from .observations import custom_history

        data = load_bundle()["results"][args.trial]
        history, slot = custom_history(args.csv)
        result = issue(history, data["model"])
        show(
            dict(
                trial=args.trial,
                offset_hours=data["offset"] / 2,
                issue_slot=slot,
                usage="Retrospective research only. Not validated for live use.",
                **result,
            )
        )
    elif args.command == "decide":
        from .planner import MAX_SIZE, decide, parse, plan

        with args.csv.open(encoding="utf-8-sig") as stream:
            table = parse(stream.read(MAX_SIZE + 1))
        record = plan(table, args.limit, args.error, args.by, args.missing)
        if args.alternatives:
            from .alternatives import alternatives

            record["alternatives"] = alternatives(table, record)
        if args.test:
            from .holdout import challenge

            with args.test.open(encoding="utf-8-sig") as stream:
                test = parse(stream.read(MAX_SIZE + 1), test=True)
            record["test"] = challenge(table, record, test)
        if args.read:
            observed = {}
            for item in args.read:
                key, equal, value = item.partition("=")
                if not equal or key in observed:
                    raise ValueError("Use --read SENSOR=VALUE once per distinct sensor")
                observed[key] = value
            record["report"] = dict(
                readings=observed,
                result=decide(table, observed, args.limit, args.error, args.by),
            )
        if args.out:
            write_new(args.out, json.dumps(record, indent=2, allow_nan=False) + "\n")
        else:
            show(record)
    elif args.command == "example":
        if args.scenario:
            from .scenarios import example as decision_example

            if args.path.suffix != ".csv":
                raise ValueError("Design examples require a .csv file")
            from .safeguard import example as protected

            write_new(
                args.path,
                protected(args.scenario)
                if args.scenario in OPTIONS
                else decision_example(args.scenario),
            )
        elif args.path.suffix == ".npz":
            from .experiment import example

            example(args.path)
            print(args.path)
        elif args.path.suffix == ".csv":
            from datetime import datetime, timedelta

            record = load_bundle()["results"]["primary"]["tests"]["transfer"]["replay"]
            base = datetime(1970, 1, 1) + timedelta(minutes=30 * (record["slot"] - 11))
            rows = ["time,hs_m,hmax_m,tz_s,tp_s"]
            for i, row in enumerate(record["past"]):
                stamp = (base + timedelta(minutes=30 * i)).isoformat(timespec="minutes")
                rows.append(",".join([stamp, *map(str, row)]))
            write_new(args.path, "\n".join(rows) + "\n")
        else:
            raise ValueError(
                "Choose .npz for laboratory intensities or .csv for a buoy history"
            )
    elif args.command == "export":
        from .evidence import PREFIX

        bundle = package(args.from_run) if args.from_run else (WEB / "evidence.js").read_text()
        if args.path.suffix.lower() == ".html":
            write_new(args.path, single_file(bundle))
        elif args.path.suffix.lower() == ".json":
            write_new(args.path, bundle[len(PREFIX) : -2] + "\n")
        else:
            raise ValueError("Expected an .html or .json file")
    elif args.command == "serve":
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(WEB))
        with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
            print(f"LEVIATHAN at http://127.0.0.1:{server.server_port}/", flush=True)
            server.serve_forever()


def main():
    parser = options()
    try:
        execute(parser.parse_args())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    except (
        OSError,
        ValueError,
        KeyError,
        ArithmeticError,
        subprocess.CalledProcessError,
    ) as error:
        parser.error(str(error))
