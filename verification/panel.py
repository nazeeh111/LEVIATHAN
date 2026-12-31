"""Independent checker for a LEVIATHAN measurement design. Standard library.

Rebuild the minimal action conflicts by dynamic programming on *denied*
actions. Exhaust all subsets of on-time sensors and audit any attached
measurement. No imports from the instrument. Run with TABLE.csv PLAN.json.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import re
from decimal import Context, Decimal, localcontext
from functools import cache, wraps
from pathlib import Path

D = Decimal


def exact_decimals(fn):
    """Isolate bounded fixed-point calculations from the caller's precision."""

    @wraps(fn)
    def wrapped(*args, **kwargs):
        with localcontext(Context(prec=40)):
            return fn(*args, **kwargs)

    return wrapped


def check(ok, message):
    if not ok:
        raise ValueError(message)


def numeric(s, measured=False):
    check(
        isinstance(s, str)
        and re.fullmatch(r"[+-]?(?:[0-9]{1,7}(?:\.[0-9]{1,6})?|\.[0-9]{1,6})", s),
        "bad decimal",
    )
    value = D(s)
    check(value.copy_abs() <= (2_000_000 if measured else 1_000_000), "decimal out of range")
    return value


def interval(s, measured=False):
    pair = [numeric(v.strip(), measured) for v in s.split("..")]
    check(len(pair) <= 2 and pair[0] <= pair[-1], "bad interval")
    return pair[0], pair[-1]


def parse(text, test=False):
    rows = []
    for line in text.removeprefix("\ufeff").splitlines():
        if line.strip():
            check(
                all('"' not in s or re.fullmatch(r'"[^"]*"', s) for s in line.split(",")),
                "malformed cell",
            )
            rows.append([s.strip() for s in next(csv.reader([line], strict=True))])
    check(1 < len(rows) <= 4097 and rows[0][0].lower() == "world", "bad table")
    sensors, actions = [], []
    for col in rows[0][1:]:
        kind, name, *extra = (v.strip() for v in col.split(":"))
        if kind.lower() == "read":
            check(
                not actions
                and len(extra) <= 2
                and all(re.fullmatch("[0-9]{1,7}", v) for v in extra),
                "sensor column",
            )
            cost = int(extra[0]) if extra else 1
            ready = int(extra[1]) if len(extra) > 1 else 0
            check(0 < cost <= 10**6 and 0 <= ready <= 10**6, "time or cost")
            sensors.append((name, cost, ready))
        else:
            check(kind.lower() == "loss" and not extra, "action column")
            actions.append(name)
    n = len(sensors)
    check(n <= 12 and 1 <= len(actions) <= 8, "column count")
    for names in ([s[0] for s in sensors] + actions, [row[0] for row in rows[1:]]):
        check(
            len(set(v.lower() for v in names)) == len(names)
            and all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_. /-]{0,47}", name) for name in names),
            "names",
        )
    check(all(len(line) == len(rows[0]) for line in rows), "width changed")
    return (
        sensors,
        actions,
        [
            (r[0], [interval(x, test) for x in r[1 : n + 1]], list(map(interval, r[n + 1 :])))
            for r in rows[1:]
        ],
    )


def minimal_covers(blocks, action_count):
    """Choose a blocker of one required action, then cover the remainder."""
    operations = 0

    @cache
    def covers(wanted):
        nonlocal operations
        if not wanted:
            return {frozenset()}
        action = min(wanted, key=lambda j: sum(j in s for s in blocks))
        result = set()
        for block in blocks:
            if action not in block:
                continue
            for rest in covers(wanted - block):
                operations += 1
                check(operations <= 2_000_000, "cover search too large to verify")
                option = rest | {block}
                if all(
                    not wanted.issubset(frozenset().union(*(option - {entry})))
                    for entry in option
                ):
                    result.add(option)
        return result

    return covers(frozenset(range(action_count)))


def panels(sensors, available, needed, missing):
    """Cost, time, cardinality, then header order as a binary number."""
    possible = []
    for size in range(len(available) + 1):
        for selected in itertools.combinations(available, size):
            if any(len(set(selected) & group) <= missing for group in needed):
                continue
            cost = sum(sensors[i][1] for i in selected)
            ready = max((sensors[i][2] for i in selected), default=0)
            possible.append((cost, ready, size, sum(2**i for i in selected), selected))
    frontier = []
    for cost, ready, _, _, idx in sorted(possible):
        if not frontier or ready < frontier[-1]["ready"]:
            frontier.append(dict(cost=cost, ready=ready, sensors=[sensors[j][0] for j in idx]))
    return frontier


@exact_decimals
def verify(table, record, test=None):
    sensors, actions, worlds = parse(table)
    check(
        record["schema"] == "leviathan.design/1" and record["worlds"] == len(worlds),
        "schema or row count",
    )
    opts = record["options"]
    error, limit = numeric(opts["error"]), numeric(opts["limit"])
    missing, by = opts["missing"], opts["by"]
    check(
        type(missing) is int
        and 0 <= missing <= 12
        and type(by) is int
        and 0 <= by <= 1_000_000
        and error >= 0,
        "invalid allowances",
    )
    available = [i for i, s in enumerate(sensors) if s[2] <= by]
    ids = {s[0]: i for i, s in enumerate(sensors) if i in available}
    lookup = {w[0]: i for i, w in enumerate(worlds)}

    def fits(reads):
        points = {ids[k]: numeric(v, True) for k, v in reads.items()}
        return [
            w
            for w in worlds
            if all(w[1][j][0] - error <= x <= w[1][j][1] + error for j, x in points.items())
        ]

    def examine(part, side):
        blocks = {}
        for i, (_, _, loss) in enumerate(worlds):
            denied = frozenset(j for j, val in enumerate(loss) if val[side] >= limit)
            if denied:
                blocks.setdefault(denied, []).append(i)

        def valid(core):
            check(
                1 <= len(core) <= len(actions)
                and all(type(i) is int and 0 <= i < len(worlds) for i in core),
                "bad witness size",
            )
            for j in range(len(actions)):
                check(max(worlds[i][2][j][side] for i in core) >= limit, "unblocked action")

        def gaps(core, cols):
            return {
                j: max(worlds[i][1][j][0] for i in core) - min(worlds[i][1][j][1] for i in core)
                for j in cols
            }

        if part["possible"] is False:
            x = part["witness"]
            group = [lookup[name] for name in x["worlds"]]
            valid(group)
            check(
                len(x["lost"]) <= missing and set(x["lost"]) == ids.keys() - x["shared"].keys(),
                "wrong sensor outage",
            )
            check(
                set(x["worlds"]) <= {w[0] for w in fits(x["shared"])},
                "inconsistent observation",
            )
            check(set(x["blocked"]) == set(actions), "actions missing")
            for j, name in enumerate(actions):
                q = x["blocked"][name]
                worst = max(worlds[i][2][j][side] for i in group)
                check(
                    lookup[q["world"]] in group
                    and numeric(q["loss"]) == worlds[lookup[q["world"]]][2][j][side] == worst,
                    "bad loss witness",
                )
            return False
        check(part["possible"] is True, "invalid flag")
        # A small dual certificate proves no omitted cheaper design can work.
        cuts = set()
        for row in part["cuts"]:
            core = row["rows"]
            valid(core)
            needed = frozenset(j for j, g in gaps(core, available).items() if g > 2 * error)
            check(row["separators"] == sorted(needed), "incorrect separation cut")
            cuts.add(needed)
        frontier = panels(sensors, available, cuts, missing)
        check(frontier and frontier == part["frontier"], "incorrect price or deadline frontier")
        chosen = [ids[k] for k in frontier[0]["sensors"]]
        counts = [0] * len(actions)
        tight = None
        for family in minimal_covers(blocks, len(actions)):
            for core in itertools.product(*(blocks[b] for b in family)):
                counts[len(core) - 1] += 1
                check(
                    sum(counts) <= (4194304 if len(actions) <= 2 else 1000000),
                    "proof search too large",
                )
                spread = gaps(core, available)
                sep = {j for j in spread if spread[j] > 2 * error}
                check(any(group <= sep for group in cuts), "panel omits a necessary conflict")
                check(len(chosen) > missing, "not enough surviving sensors")
                r = sorted((spread[j] for j in chosen), reverse=True)[missing]
                tight = min(tight, r) if tight is not None else r
        check(part["conflicts_by_size"] == counts, "wrong conflict counts")
        witness = part["limiting"]
        if tight is None:
            check(witness is None, "unneeded margin")
        else:
            core = [lookup[k] for k in witness["worlds"]]
            valid(core)
            r = sorted(gaps(core, chosen).values(), reverse=True)[missing]
            check(
                r == tight == D(witness["twice_open_radius"]) and r > 2 * error,
                "incorrect noise margin",
            )
        return True

    if examine(record["conservative"], 1):
        status = "guaranteed"
        check(record["optimistic"] is None, "unexpected relaxation")
    else:
        status = "unresolved" if examine(record["optimistic"], 0) else "impossible"
    check(record["status"] == status, "wrong design conclusion")
    if "report" in record:
        readings = record["report"]["readings"]
        row = record["report"]["result"]
        matches = fits(readings)
        check(row["compatible"] == [x[0] for x in matches], "wrong compatible set")
        if matches:
            scores = []
            for j, action in enumerate(actions):
                worst = max(matches, key=lambda x: x[2][j][1])
                scores.append(
                    (action, worst[0], worst[2][j][1], max(x[2][j][0] for x in matches))
                )
            scores.sort(key=lambda x: x[2])
            check(
                scores
                == [
                    (r["action"], r["worst"], numeric(r["upper"]), numeric(r["lower"]))
                    for r in row["scores"]
                ],
                "bad report bounds",
            )
            safe = [a for a, _, v, _ in scores if v < limit]
            optional = any(r[3] < limit for r in scores)
            check(
                row["actions"] == safe
                and row["status"]
                == ("guaranteed" if safe else "unresolved" if optional else "impossible"),
                "incorrect decision",
            )
        else:
            dist = {}
            for w, x, _ in worlds:
                dist[w] = max(
                    max(x[ids[k]][0] - numeric(v, True), numeric(v, True) - x[ids[k]][1])
                    - error
                    for k, v in readings.items()
                )
            check(
                row["status"] == "outside"
                and row["actions"] == []
                and D(row["excess"]) == dist[row["nearest"]] == min(dist.values()),
                "wrong abstention",
            )
    check(
        ("test" in record) == (test is not None), "provide the matching test table with --test"
    )
    if test is not None:
        devices, tasks, specimens = parse(test, True)
        check(
            status == "guaranteed" and devices == sensors and tasks == actions,
            "test schema or design",
        )
        check(
            not {r[0].lower() for r in specimens}.intersection(name.lower() for name in lookup),
            "test names overlap",
        )
        selected = record["conservative"]["frontier"][0]["sensors"]
        totals = dict(passed=0, failed=0, unresolved=0, outside=0, refused=0)
        frequencies = dict.fromkeys(actions, 0)
        worst = None
        escaped = 0
        for name, measured, outcomes in specimens:
            check(all(lo == hi for lo, hi in measured), "test needs actual point readings")
            report = {k: str(measured[ids[k]][0]) for k in selected}
            matches = fits(report)
            if not matches:
                totals["outside"] += 1
                continue
            value, j = min((max(w[2][a][1] for w in matches), a) for a in range(len(actions)))
            if value >= limit:
                totals["refused"] += 1
                continue
            lo, hi = outcomes[j]
            escaped += int(lo > value)
            frequencies[actions[j]] += 1
            tag = "failed" if lo >= limit else "passed" if hi < limit else "unresolved"
            totals[tag] += 1
            if worst is None or worst["upper"] < hi:
                worst = dict(
                    world=name,
                    action=actions[j],
                    lower=lo,
                    upper=hi,
                    predicted_upper=value,
                    readings={k: numeric(v, True) for k, v in report.items()},
                    status=tag,
                )
        claimed = record["test"].copy()
        if claimed["worst"] is not None:
            claim = claimed["worst"].copy()
            for key in ("lower", "upper", "predicted_upper"):
                claim[key] = numeric(claim[key])
            claim["readings"] = {k: numeric(v, True) for k, v in claim["readings"].items()}
            claimed["worst"] = claim
        check(
            claimed
            == dict(
                rows=len(specimens),
                escaped=escaped,
                sensors=selected,
                totals=totals,
                actions=frequencies,
                worst=worst,
            ),
            "test outcomes changed",
        )
    if "alternatives" in record:
        proposals = record["alternatives"]
        check(
            [a["key"] for a in proposals]
            == ([] if status == "guaranteed" else ["error", "by", "missing"]),
            "alternative list",
        )
        for item in proposals:
            key = item["key"]
            denied = item["blocked"]
            valid = item["revised"]
            for other in [denied] + ([valid] if valid is not None else []):
                check(
                    not {"alternatives", "test", "report"}.intersection(other), "nested claim"
                )
                check(
                    set(other["options"]) == set(opts)
                    and all(other["options"][k] == v for k, v in opts.items() if k != key),
                    "design inputs changed",
                )
                verify(table, other)
            check(denied["status"] != "guaranteed", "unexpected feasible boundary")
            extreme = {"error": "0", "by": 1000000, "missing": 0}[key]
            step = {"error": D("0.000001"), "by": -1, "missing": 1}[key]
            if valid is None:
                check(denied["options"][key] == extreme, "untested extreme")
            else:
                check(
                    valid["status"] == "guaranteed"
                    and D(valid["options"][key]) + step == D(denied["options"][key]),
                    "changes are not adjacent",
                )
                check(
                    (D(opts[key]) - D(valid["options"][key])) * step > 0,
                    "change has wrong direction",
                )
    return dict(status="verified", conclusion=status, worlds=len(worlds))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("table", type=Path)
    p.add_argument("plan", type=Path)
    p.add_argument("--test", type=Path)
    args = p.parse_args()
    raw = args.table.read_bytes()
    report = args.plan.read_bytes()
    try:
        test = args.test.read_bytes() if args.test else None
        result = verify(
            raw.decode("utf8"),
            json.loads(report),
            test.decode("utf8") if test is not None else None,
        )
        if test is not None:
            result["test_sha256"] = hashlib.sha256(test).hexdigest()
    except (ValueError, KeyError, IndexError, TypeError, ArithmeticError) as exc:
        p.error(f"Verification failed. {exc}")
    print(
        json.dumps(
            dict(
                **result,
                table_sha256=hashlib.sha256(raw).hexdigest(),
                report_sha256=hashlib.sha256(report).hexdigest(),
            ),
            indent=2,
        )
    )
