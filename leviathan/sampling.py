"""Audit complete waves between irregular samples under a curvature bound.

Integer nanoseconds and nanometres keep the decisions reproducible. A result
is conditional on the supplied physical model. The consistency test can
refute a bound but cannot establish existence of a compatible field.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

SCALE = 10**9
SCHEMA = "leviathan.sampling/1"
HEADER = "time_s,elevation_m"
LIMIT = 65537


@dataclass(frozen=True)
class Sample:
    t: int
    z: int
    error: int = 0


def integer(text):
    s = str(text).strip()
    if not re.fullmatch(r"[+-]?(?:[0-9]{1,10}(?:\.[0-9]{1,9})?|\.[0-9]{1,9})", s):
        raise ValueError("Use a plain number with at most nine decimal places")
    whole, _, part = s.lstrip("+-").partition(".")
    return (-1 if s.startswith("-") else 1) * (
        int(whole or 0) * SCALE + int(part.ljust(9, "0"))
    )


def decimal(n):
    return ("-" if n < 0 else "") + f"{abs(n) // SCALE}.{abs(n) % SCALE:09d}".rstrip(
        "0"
    ).rstrip(".")


def parse(text):
    if len(text) > 5000000:
        raise ValueError("Use a CSV smaller than five million characters")
    raw = text.removeprefix("\ufeff").split("\n")
    header = raw[0].strip().lower().split(",")
    if ",".join(s.strip() for s in header) not in (HEADER, HEADER + ",error_m"):
        raise ValueError("Use time_s,elevation_m with optional error_m")
    values = []
    for line_no, line in enumerate(raw[1:], 2):
        if not line.strip():
            continue
        cells = line.split(",")
        try:
            if len(cells) != len(header):
                raise ValueError("Wrong number of columns")
            sample = Sample(*map(integer, cells))
            if sample.error < 0:
                raise ValueError("Uncertainty must be nonnegative")
            if values and sample.t <= values[-1].t:
                raise ValueError("Times must increase strictly")
            if len(values) >= LIMIT:
                raise ValueError(f"Use at most {LIMIT} samples")
            values.append(sample)
        except ValueError as exc:
            raise ValueError(f"Line {line_no}. {exc}") from exc
    if len(values) < 2:
        raise ValueError("At least two samples are required")
    return values


def example(record):
    return (
        HEADER
        + ",error_m\n"
        + "".join(
            f"{decimal((i - 18 * record['hz']) * SCALE // record['hz'])},{decimal(z)},{decimal(record['error_nm'])}\n"
            for i, z in enumerate(record["elevation_nm"])
        )
    )


def cap(a, b, k):
    """Maximum of the line from a to b plus k*u*(1-u), rounded up."""
    gap = max(0, k - abs(a - b))
    return max(a, b) + (-(-(gap * gap) // (4 * k)) if k else 0)


def chord(width, acceleration):
    return -(-(width * width * acceleration) // (2 * SCALE * SCALE))


def audit(data, threshold, acceleration, error):
    """Return a classification and ranked opportunities to refine this trace."""
    low = [s.z - s.error - error for s in data]
    high = [s.z + s.error + error for s in data]
    times = [s.t for s in data]
    n = len(data)
    widths = [b - a for a, b in zip(times[:-1], times[1:], strict=True)]
    floor = []
    roof = []
    slope = []
    previous = None
    for j, h in enumerate(widths):
        k = chord(h, acceleration)
        a = low[j + 1] - high[j] - k
        b = high[j + 1] - low[j] + k
        # At a common endpoint the derivative belongs to both secant boxes.
        if previous is not None:
            c, d, r = previous
            if a * r > d * h or b * r < c * h:
                return dict(status="inconsistent", at_s=decimal(times[j])), []
        previous = (a, b, h)
        floor.append(-cap(-low[j], -low[j + 1], k))
        roof.append(cap(high[j], high[j + 1], k))
        slope.append(1 if a > 0 else -1 if b < 0 else 0)
    certain = [i for i in range(n) if low[i] > 0 or high[i] < 0]
    unknown = [True] * (n - 1)
    ups = []
    for i, j in zip(certain[:-1], certain[1:], strict=True):
        rising = all(v == 1 for v in slope[i:j])
        falling = all(v == -1 for v in slope[i:j])
        away = j == i + 1 and (floor[i] > 0 or roof[i] < 0)
        if rising or falling or away:
            unknown[i:j] = [False] * (j - i)
            if rising and high[i] < 0 < low[j]:
                ups.append((i, j))

    # A complete wave cannot pass through a proven upward crossing.
    # The two monotone fragments contribute only zero and the adjacent
    # endpoints. In an unresolved region use its full possible range.
    lower = upper = resolved = 0
    choices = []
    for zone in range(len(ups) + 1):
        start = ups[zone - 1][1] if zone else 0
        stop = ups[zone][0] if zone < len(ups) else n - 1
        unsure = any(unknown[start:stop])
        if not unsure and zone in (0, len(ups)):
            continue
        a = max(0, max(high[start : stop + 1]))
        b = min(0, min(low[start : stop + 1]))
        top = max(a, max(roof[start:stop], default=a))
        base = min(b, min(floor[start:stop], default=b))
        upper = max(upper, top - base)
        if not unsure:
            resolved += 1
            lower = max(lower, max(low[start : stop + 1]) - min(high[start : stop + 1]))
        if top - base < threshold:
            continue
        for j in range(start, stop):
            gain = max(0, roof[j] - a, b - floor[j])
            if unknown[j] or gain > 0:
                choices.append((int(unknown[j]), gain, widths[j], -j))
    status = "reached" if lower >= threshold else "below" if upper < threshold else "unresolved"
    order = [-v[-1] for v in sorted(choices, reverse=True)] if status == "unresolved" else []
    return dict(
        status=status,
        lower_m=decimal(lower),
        upper_m=decimal(upper),
        proved_upcrossings=len(ups),
        complete_intervals=resolved,
        uncertain_gaps=sum(unknown),
    ), order


def propose(data, order, strategy):
    """A quadratic guides the query only. Its value never enters a bound."""
    if strategy == "uniform" and order:
        order = sorted(range(len(data) - 1), key=lambda i: data[i].t - data[i + 1].t)
    targets = {i: (data[i].t + data[i + 1].t) // 2 for i in order}
    if strategy == "turning" and order:
        gain = {}
        for i in range(1, len(data) - 1):
            p, q, r = data[i - 1 : i + 2]
            up, down = q.z - p.z, r.z - q.z
            if up * down >= 0:
                continue
            left, right = q.t - p.t, r.t - q.t
            num = right * right * up + left * left * down
            den = 2 * (right * up - left * down)
            vertex = q.t + num // den
            edge = i - 1 if vertex < q.t else i
            if edge not in targets or not p.t < vertex < r.t or vertex == q.t:
                continue
            benefit = num * num // (2 * abs(den) * left * right * (left + right))
            if benefit > gain.get(edge, 0):
                gain[edge] = benefit
                targets[edge] = vertex
        order = sorted(order, key=lambda i: -gain.get(i, 0))
    return [(i, targets[i]) for i in order]


def inconsistent(data, acceleration, error):
    """Find any three samples that contradict a bounded acceleration.

    Both M*t²/2 + z and M*t²/2 - z must be convex. Their lower bounds
    must lie below the lower convex hull of their upper bounds. Integer
    cross products test all triples in linear time after time ordering.
    """
    for sign in (1, -1):
        points = []
        for r in data:
            offset = acceleration * r.t * r.t
            top = (sign * r.z + r.error + error) * 2 * SCALE * SCALE + offset
            base = (sign * r.z - r.error - error) * 2 * SCALE * SCALE + offset
            points.append((r.t, base, top))
        hull = []
        for j, (x, _, y) in enumerate(points):
            while len(hull) > 1:
                a, _, b = points[hull[-2]]
                p, _, q = points[hull[-1]]
                if (q - b) * (x - p) < (y - q) * (p - a):
                    break
                hull.pop()
            hull.append(j)
        for left, right in zip(hull[:-1], hull[1:], strict=True):
            a, _, b = points[left]
            x, _, y = points[right]
            for j in range(left + 1, right):
                p, q, _ = points[j]
                if q * (x - a) > b * (x - p) + y * (p - a):
                    return [decimal(v) for v in (a, p, x)]
    return None


def inspect_visible(visible, threshold, acceleration, error):
    triple = inconsistent(visible, acceleration, error)
    if triple is not None:
        return dict(status="inconsistent", at_s=triple[1], conflict_s=triple), []
    report, order = audit(visible, threshold, acceleration, error)
    if acceleration == 0 and report["status"] != "inconsistent":
        # A line has no complete wave between successive upcrossings.
        report.update(status="below", lower_m="0", upper_m="0")
        order = []
    return report, order


def check(data, *, threshold, curvature, error="0", stride=1, budget=0, strategy="turning"):
    """Hide all but every stride-th reading and the endpoints, then reveal selectively.

    Only visible values and the full time schedule take part in choosing
    the next sample. Held-out values may be incompatible with the hypothesis.
    """
    if strategy not in ("turning", "bisect", "uniform", "spline"):
        raise ValueError("Choose turning, bisect, uniform or spline")
    threshold, curvature, error = map(integer, (threshold, curvature, error))
    if threshold <= 0 or min(curvature, error) < 0:
        raise ValueError("Require a positive threshold and nonnegative curvature and error")
    if (
        type(stride) is not int
        or type(budget) is not int
        or not 1 <= stride <= len(data)
        or not 0 <= budget <= 256
    ):
        raise ValueError(
            "Use an integer stride from one to the sample count and a budget from 0 to 256"
        )
    if not 2 <= len(data) <= LIMIT or any(
        not isinstance(v, Sample)
        or any(type(k) is not int for k in (v.t, v.z, v.error))
        or v.error < 0
        or (i and v.t <= data[i - 1].t)
        for i, v in enumerate(data)
    ):
        raise ValueError("Invalid samples or time order")
    ids = list(range(0, len(data), stride))
    if ids[-1] != len(data) - 1:
        ids.append(len(data) - 1)
    initial = len(ids)
    history = []
    chosen = None
    while True:
        visible = [data[i] for i in ids]
        report, order = inspect_visible(visible, threshold, curvature, error)
        history.append(dict(added=chosen, **report))
        gap = None
        request = None
        position = None
        proposed = None
        if strategy == "spline" and report["status"] == "unresolved" and len(ids) < len(data):
            from bisect import bisect_left

            from .spline_query import select

            request = select([p.t for p in data], dict(zip(ids, visible, strict=True)))
            position = bisect_left(ids, request)
            gap = position - 1
            proposed = data[request].t
        else:
            for i, target in propose(visible, order, strategy):
                start, end = ids[i : i + 2]
                if gap is None:
                    gap = i
                    proposed = target
                if start + 1 < end:
                    gap = i
                    position = i + 1
                    request = min(range(start + 1, end), key=lambda j: abs(data[j].t - target))
                    proposed = data[request].t
                    break
        if request is None or len(ids) - initial >= budget:
            break
        chosen = request
        ids.insert(position, chosen)
    span = None if gap is None else [decimal(visible[j].t) for j in (gap, gap + 1)]
    return dict(
        schema=SCHEMA,
        options=dict(
            threshold=decimal(threshold),
            curvature=decimal(curvature),
            error=decimal(error),
            stride=stride,
            budget=budget,
            strategy=strategy,
        ),
        source_rows=len(data),
        initial=initial,
        used=len(ids),
        result=report,
        next_interval_s=span,
        next_time_s=decimal(proposed)
        if proposed is not None and visible[gap].t < proposed < visible[gap + 1].t
        else None,
        next_index=request,
        history=history,
    )
