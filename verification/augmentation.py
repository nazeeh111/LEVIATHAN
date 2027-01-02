"""Independently check a one-sensor repair using closed Decimal intervals."""

from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

if __package__:
    from . import panel
else:
    import panel


def decimal(value):
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


@panel.exact_decimals
def verify(text, result):
    check = panel.check
    sensors, actions, rows = panel.parse(text)
    opts = result["options"]
    limit = panel.numeric(opts["limit"])
    error, extra = map(panel.numeric, (opts["error"], opts["extra_error"]))
    by, lost = opts["by"], opts["missing"]
    check(
        type(by) is type(lost) is int
        and 0 <= by <= 1_000_000
        and 0 <= lost <= 12
        and min(extra, error) >= 0,
        "Bad time, error or loss budget",
    )
    names = opts["candidates"]
    check(type(names) is list and names and all(type(v) is str for v in names), "Candidates")
    spare = [i for i, item in enumerate(sensors) if item[0] in names]
    check(names == [sensors[i][0] for i in spare], "Unknown, repeated or reordered sensor")
    old = [i for i, item in enumerate(sensors) if item[0] not in names and item[2] <= by]

    def independent(side):
        blocks = {}
        for i, (_, _, losses) in enumerate(rows):
            denied = frozenset(k for k, pair in enumerate(losses) if pair[side] >= limit)
            if denied:
                blocks.setdefault(denied, []).append(i)
        histogram = [0] * len(actions)
        pending = [0] * len(actions)
        closest = dict.fromkeys(spare)
        deficit = None
        for family in panel.minimal_covers(blocks, len(actions)):
            for ids in itertools.product(*(blocks[b] for b in family)):
                size = len(ids)
                histogram[size - 1] += 1
                check(
                    sum(histogram) <= (4194304 if len(actions) <= 2 else 1000000),
                    "Stopped at the decision-table size limit",
                )

                # Ask how many sensors would have to disappear for the
                # enlarged closed intervals to share one report.
                incompatible = 0
                for j in old:
                    low = max(rows[i][1][j][0] for i in ids) - error
                    high = min(rows[i][1][j][1] for i in ids) + error
                    incompatible += low > high
                    if incompatible > lost:
                        break
                if incompatible > lost:
                    continue
                pending[size - 1] += 1
                key = (size, sorted(ids))
                if incompatible < lost:
                    if deficit is None or key < deficit:
                        deficit = key
                    continue
                for j in spare:
                    low = max(rows[i][1][j][0] for i in ids)
                    high = min(rows[i][1][j][1] for i in ids)
                    entry = (low - high, *key)
                    if closest[j] is None or entry < closest[j]:
                        closest[j] = entry
        candidates = []
        eligible = []
        for j in spare:
            name, price, ready = sensors[j]
            value, witness = None, []
            if ready > by:
                tag = "late"
            elif not any(pending):
                tag = "unneeded"
            elif deficit is not None:
                tag = "outage"
                witness = deficit[1]
            else:
                gap, _, witness = closest[j]
                if gap <= 0:
                    tag = "overlap"
                else:
                    value = decimal(gap)
                    tag = "works" if gap / 2 > extra else "too_noisy"
                    if tag == "works":
                        eligible.append((price, ready, j))
            candidates.append(
                dict(
                    sensor=name,
                    cost=price,
                    ready=ready,
                    status=tag,
                    twice_open_radius=value,
                    worlds=[rows[i][0] for i in witness],
                )
            )
        return dict(
            sufficient_now=not any(pending),
            conflicts_by_size=histogram,
            residual_by_size=pending,
            candidates=candidates,
            recommended=sensors[min(eligible)[2]][0] if eligible else None,
        )

    conservative = independent(1)
    optimistic = None
    state = "guaranteed"
    if not conservative["sufficient_now"] and not conservative["recommended"]:
        optimistic = independent(0)
        state = (
            "unresolved"
            if optimistic["sufficient_now"] or optimistic["recommended"]
            else "impossible"
        )
    rebuilt = dict(
        schema="leviathan.augment/1",
        worlds=len(rows),
        status=state,
        installed=[sensors[i][0] for i in old],
        options=dict(
            candidates=names,
            limit=opts["limit"],
            error=opts["error"],
            extra_error=opts["extra_error"],
            by=by,
            missing=lost,
        ),
        conservative=conservative,
        optimistic=optimistic,
    )
    check(
        json.dumps(result, sort_keys=True) == json.dumps(rebuilt, sort_keys=True),
        "Changed augmentation calculation",
    )
    return dict(
        status="verified",
        conclusion=state,
        recommended=conservative["recommended"],
        worlds=len(rows),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            verify(
                args.csv.read_text(encoding="utf-8-sig"),
                json.loads(args.result.read_text(encoding="utf-8")),
            )
        )
    )
