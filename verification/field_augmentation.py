"""Independent raw replay of the extra-channel test on both AMETS records."""

import argparse
import bisect
import csv
import json
import math
from collections import Counter
from pathlib import Path

if __package__:
    from . import amets, transfer
else:
    import amets
    import transfer

check = transfer.require
NAMES = ("Local", "Mean", "Remote", "Wait")


def station(path, first, last):
    data = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        units = next(rows)
        check(units["SignificantWaveHeight"] == "cm" and units["time"] == "UTC", "Wrong units")
        for row in rows:
            when = amets.minute(row["time"])
            if first <= when < last:
                check(when not in data, "Repeated time")
                h = float(row["SignificantWaveHeight"]) / 100
                valid = (
                    0 < h < math.inf
                    and 1 <= float(row["UpcrossPeriod"]) <= 30
                    and 1 <= float(row["PeakPeriod"]) <= 40
                )
                data[when] = (h, valid)
    valid = amets.recent(data)
    return data, sorted(data), valid


def histories(local, other, stop):
    site, times, good = local
    partner, clock, usable = other
    result = []
    for index, t in enumerate(times):
        level = site[t][0]
        if t not in good or level < 0.5 or t + 62 >= stop:
            continue
        mean = sum(site[j][0] for j in times[index - 2 : index + 1]) / 3
        row = [level, mean]
        for deadline in (t, t + 5):
            j = bisect.bisect_right(clock, deadline) - 1
            if j < 0 or clock[j] not in usable or deadline - clock[j] > 45:
                break
            row.append(partner[clock[j]][0])
        if len(row) < 4:
            continue
        y = amets.find(site, t + 60)
        if not math.isfinite(y):
            continue
        mm = tuple(round(x * 1000) for x in row)
        result.append((t, mm, int(y >= 4) - int(y <= 3)))
    return result


def decisions(data):
    high = sorted([r for _, r, code in data if code == 1])
    low = sorted([r for _, r, code in data if code == -1])
    overlaps = []
    lookup = [r[0] for r in low]
    for a in high:
        for b in low[
            bisect.bisect_left(lookup, a[0] - 100) : bisect.bisect_right(lookup, a[0] + 100)
        ]:
            overlaps.append([abs(x - y) for x, y in zip(a, b, strict=True)])
    check(overlaps, "Expected ambiguous training pairs")
    candidates = []
    for j, name in enumerate(NAMES[1:], 1):
        gap = min(v[j] for v in overlaps)
        status = "works" if gap > 100 else "too_noisy" if gap else "overlap"
        candidates.append(
            dict(
                sensor=name,
                cost=j,
                ready=5 if j == 3 else 0,
                status=status,
                twice_open_radius=str(gap // 1000)
                + ("." + f"{gap % 1000:03d}".rstrip("0") if gap % 1000 else "")
                if gap
                else None,
            )
        )
    viable = [row["sensor"] for row in candidates if row["status"] == "works"]
    return dict(
        worlds=len(data),
        pairs=len(high) * len(low),
        residual=len(overlaps),
        sufficient=False,
        candidates=candidates,
        status="guaranteed" if viable else "impossible",
        recommended=viable[0] if viable else None,
    )


def score(data):
    counts = Counter()
    weeks = set()
    issued = set()
    failed = set()
    for t, truth, choice in data:
        week = (t - amets.START) // 10080
        weeks.add(week)
        if truth:
            counts["high" if truth == 1 else "low"] += 1
        counts[choice] += 1
        if choice in ("normal", "precaution"):
            issued.add(week)
            if truth == 1:
                counts["missed" if choice == "normal" else "correct_high"] += 1
            if truth == -1:
                counts["unnecessary" if choice == "precaution" else "correct_low"] += 1
            if (choice == "normal" and truth == 1) or (choice == "precaution" and truth == -1):
                failed.add(week)
        elif truth:
            counts["abstained_high" if truth == 1 else "abstained_low"] += 1
    keys = "precaution normal high low missed correct_high unnecessary correct_low abstained_high abstained_low outside ambiguous"
    return dict(
        scored=len(data),
        issued=counts["normal"] + counts["precaution"],
        blocks=len(weeks),
        issued_blocks=len(issued),
        violation_blocks=len(failed),
        **{k: counts[k] for k in keys.split()},
    )


def classify(training, later):
    local = sorted((v, code) for _, v, code in training)
    lookup = [v[0] for v, _ in local]
    issued = {key: [] for key in NAMES}
    matched = {key: [] for key in NAMES}
    for t, row, truth in later:
        window = local[
            bisect.bisect_left(lookup, row[0] - 50) : bisect.bisect_right(lookup, row[0] + 50)
        ]
        for j, name in enumerate(NAMES):
            compatible = {result for v, result in window if abs(row[j] - v[j]) <= 50}
            if not compatible:
                choice = "outside"
            elif {1, -1} <= compatible:
                choice = "ambiguous"
            else:
                choice = "precaution" if 1 in compatible else "normal"
                matched[name].append((t, truth, "precaution" if row[0] >= 3500 else "normal"))
            issued[name].append((t, truth, choice))
    return {
        name: dict(rule=score(issued[name]), matched=score(matched[name])) for name in NAMES
    }


def verify(raw):
    manifest = json.loads(amets.MANIFEST.read_text())
    source = transfer.read("field-addition.json")
    check(
        source["sources"] == {name: spec["sha256"] for name, spec in manifest.items()},
        "Different stations",
    )
    check(
        source["methods"]
        == {
            k: transfer.digest(transfer.SOURCE / (k + ".py"))
            for k in (
                "field_addition",
                "paneltrial",
                "amets",
                "coast",
                "observations",
                "planner",
                "augment",
            )
        },
        "Changed analysis",
    )
    periods = []
    start = amets.minute("2022-01-01T00:00Z")
    for first, last in [(start, amets.START), (amets.START, amets.END)]:
        tables = {}
        for name, spec in manifest.items():
            f = raw / name
            check(not f.is_symlink() and transfer.digest(f) == spec["sha256"], "Changed input")
            tables[spec["station"]] = station(f, first, last)
        periods.append(
            {
                name: histories(
                    tables[name], tables[next(k for k in tables if k != name)], last
                )
                for name in tables
            }
        )
    rows = {}
    for name in ("amets_a", "amets_b"):
        training, later = [part[name] for part in periods]
        choice = decisions(training)
        outcomes = classify(training, later)
        entry = source["sites"][name]
        check(choice == entry["design"], "Disagreement on extra measurement precision")
        check(outcomes == entry["scores"], "Disagreement on later measurements")
        rows[name] = dict(
            training=len(training), scored=len(later), candidates=len(choice["candidates"])
        )
    return dict(sha256=transfer.digest(transfer.HERE / "field-addition.json"), sites=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.raw), sort_keys=True, separators=(",", ":")))
