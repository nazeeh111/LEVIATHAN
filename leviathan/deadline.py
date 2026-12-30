"""Causal release of the newest timestamp by a fixed remote deadline.

Times are in any common integer ticks. Each stream is assumed ordered,
delivered immediately and separated by at least minimum_gap ticks.
"""

from __future__ import annotations

from bisect import bisect_right
from numbers import Integral


def ready(now, last, deadline, minimum_gap):
    """Can a decision freeze its latest available report yet?

    'now' includes all reports up to and including this tick. None means no
    report has been delivered. Never apply a gap assumption to a live stream
    without a separate source guarantee.
    """
    if (
        any(not isinstance(k, Integral) for k in (now, deadline, minimum_gap))
        or minimum_gap <= 0
        or now > deadline
        or (last is not None and (not isinstance(last, Integral) or last > now))
    ):
        raise ValueError("Check the decision clock, last observation and minimum spacing")
    return now == deadline or (last is not None and int(last) + int(minimum_gap) > deadline)


def replay(times, issues, wait=5, minimum_gap=20):
    """Replay release and verify every latest index against the full deadline.

    Returns the common-clock release times and selected indices. The global
    spacing check tests the assumption retrospectively. It does not determine
    the next release. No predictive model or target is read here.
    """
    if (
        any(not isinstance(v, Integral) for v in (wait, minimum_gap))
        or wait < 0
        or minimum_gap < 1
    ):
        raise ValueError("Require non-negative wait and a positive minimum spacing")
    if any(not isinstance(t, Integral) for t in times) or any(
        int(y) - int(x) < minimum_gap for x, y in zip(times[:-1], times[1:], strict=True)
    ):
        raise ValueError("Remote spacing assumption violated")
    answer = []
    for tick in issues:
        if not isinstance(tick, Integral):
            raise ValueError("Use integer ticks")
        now = int(tick)
        deadline = now + int(wait)
        i = bisect_right(times, now) - 1
        while not ready(now, times[i] if i >= 0 else None, deadline, minimum_gap):
            # The event loop wakes only at the next arrival or the fixed deadline.
            if i + 1 == len(times) or times[i + 1] > deadline:
                now = deadline
            else:
                i += 1
                now = int(times[i])
        if i != bisect_right(times, deadline) - 1:
            raise ArithmeticError("Selected report differs from full deadline")
        answer.append((now, i))
    return answer
