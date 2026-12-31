"""Minimum worst-case query cost with interval observations and missing replies.

A reply must fit one row throughout the experiment. Each column can be
requested once, with independent measurement errors in the supplied box.
"""

from __future__ import annotations

from collections.abc import Mapping

from .planner import MAX_TIME, count, decimal, number, positions

SCHEMA = "leviathan.adaptive/1"
MAX_STATES = 160000
MAX_COMPARISONS = 50_000_000


def right_ends(table, sensor, mask, error):
    """Maximal cliques of a closed interval graph, including singleton contacts."""
    events = []
    for i, row in enumerate(table.rows):
        if mask & (1 << i):
            lo, hi = row.readings[sensor]
            events.extend(((lo - error, 0, i), (hi + error, 1, i)))
    active = 0
    grew = False
    for x, end, i in sorted(events):
        if end:
            if grew:
                yield active, x
            active ^= 1 << i
            grew = False
        else:
            grew = True
            active |= 1 << i


def prepare(t, threshold, error, by, missing, known, side):
    """Keep all physically compatible rows for the outside-support check."""
    indices = {s.name: j for j, s in enumerate(t.sensors) if s.ready <= by}
    left = missing
    compatible = (1 << len(t.rows)) - 1
    cost = 0
    for name, reply in known.items():
        if name not in indices:
            raise ValueError("Use a distinct available sensor for every previous reply")
        j = indices.pop(name)
        cost += t.sensors[j].cost
        if reply is None:
            left -= 1
            if left < 0:
                raise ValueError("More lost replies than the stated allowance")
        else:
            x = number(reply, measured=True)
            compatible &= sum(
                1 << i
                for i, r in enumerate(t.rows)
                if r.readings[j][0] - error <= x <= r.readings[j][1] + error
            )
    blocked = []
    relevant = 0
    for j in range(len(t.actions)):
        mask = sum(1 << i for i, r in enumerate(t.rows) if r.losses[j][side] >= threshold)
        blocked.append(mask)
        relevant |= mask
    return (
        compatible,
        cost,
        (compatible & relevant, sum(1 << i for i in indices.values()), left),
        blocked,
    )


class Search:
    """The value of a smaller compatible set cannot exceed that of a larger one."""

    def __init__(self, t, root, blocked, error):
        self.t = t
        self.root = root
        self.blocked = blocked
        self.hopeless = root[0]
        for mask in blocked:
            self.hopeless &= mask
        self.cost = [s.cost for s in t.sensors]
        self.replies = {
            j: list(right_ends(t, j, root[0], error))
            for j in positions(root[1], len(t.sensors))
        }
        self.memo = {}
        self.cycles = 0

    def solved(self, mask):
        return any(not mask & b for b in self.blocked)

    def branches(self, mask, j):
        """Keep only inclusion-maximal replies still requiring a decision."""
        states = {}
        for group, x in self.replies[j]:
            reduced = mask & group
            if not self.solved(reduced):
                states[reduced] = x
        self.cycles += len(self.replies[j]) + len(states) ** 2
        if self.cycles > MAX_COMPARISONS:
            raise ValueError("Adaptive search limit reached. Reduce the table. No conclusion.")
        kept = []
        for m in sorted(states, key=int.bit_count, reverse=True):
            if all(m & other != m for other, _ in kept):
                kept.append((m, states[m]))
        return kept

    def feasible(self, mask, avail, lost, budget):
        key = (mask, avail, lost, budget)
        if self.solved(mask):
            return True
        if key in self.memo:
            return self.memo[key][0]
        if len(self.memo) >= MAX_STATES:
            raise ValueError("Adaptive state limit reached. Reduce the table. No conclusion.")
        failed = []
        if doomed := mask & self.hopeless:
            # A single world rejects every action. Keep this same world
            # possible on every path, regardless of the order of requests.
            bit = doomed & -doomed
            for j in positions(avail, len(self.cost)):
                if self.cost[j] > budget:
                    continue
                support, reply = next((s, x) for s, x in self.replies[j] if s & bit)
                child = (mask & support, avail ^ (1 << j), lost, budget - self.cost[j])
                if self.feasible(*child):
                    raise ArithmeticError("Lost the blocking world")
                failed.append((j, reply, child))
            self.memo[key] = (False, failed)
            return False
        todo = []
        for j in positions(avail, len(self.cost)):
            if self.cost[j] > budget:
                continue
            branches = self.branches(mask, j)
            hardest = branches[0][0].bit_count() if branches else 0
            todo.append((hardest, len(branches), self.cost[j], j, branches))
        for _, _, cost, j, branches in sorted(todo):
            replies = []
            if lost:
                branches.insert(0, (mask, None))
            for subset, reply in branches:
                child = (subset, avail ^ (1 << j), lost - int(reply is None), budget - cost)
                if not self.feasible(*child):
                    failed.append((j, reply, child))
                    break
                replies.append((reply, child))
            else:
                self.memo[key] = (True, (j, replies))
                return True
        self.memo[key] = (False, failed)
        return False

    def certificate(self, budget):
        """Emit just the winning strategy or the adversary that defeats every move."""
        nodes = []
        ids = {}

        def emit(key):
            if self.solved(key[0]):
                return None
            if key in ids:
                return ids[key]
            i = len(nodes)
            ids[key] = i
            nodes.append(None)
            result, data = self.memo[key]
            if result:
                j, replies = data
                nodes[i] = [j, [[v, emit(child)] for v, child in replies]]
            else:
                nodes[i] = [[j, v, emit(child)] for j, v, child in data]
            return i

        emit((*self.root, budget))
        return nodes

    def optimum(self):
        options = {0}
        for j in self.replies:
            options.update([v + self.cost[j] for v in options])
        levels = sorted(options)
        lo = -1
        hi = len(levels)
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if self.feasible(*self.root, levels[mid]):
                hi = mid
            else:
                lo = mid
        if hi == len(levels):
            return dict(cost=None, lower=self.certificate(levels[-1]), upper=None)
        cost = levels[hi]
        if cost:
            # Costs are integer. Certify the adjacent budget, including gaps in subset sums.
            if self.feasible(*self.root, cost - 1):
                raise ArithmeticError("Cost search failed")
        return dict(
            cost=cost,
            lower=self.certificate(cost - 1) if cost else [],
            upper=self.certificate(cost),
        )


def plan(table, limit, error="0", by=MAX_TIME, missing=0, known=None):
    """Prove the minimum remaining cost for the listed cases, with a lower witness."""
    threshold, allowance = number(limit), number(error)
    by, missing = count(by), count(missing)
    if missing > 12 or allowance < 0:
        raise ValueError("Use nonnegative error and up to 12 missing responses")
    if known is not None and not isinstance(known, Mapping):
        raise ValueError("Previous replies must be a mapping with distinct sensor names")
    known = {} if known is None else dict(known)
    known = {
        k: None if v is None else decimal(number(v, measured=True)) for k, v in known.items()
    }
    options = dict(
        limit=decimal(threshold), error=decimal(allowance), by=by, missing=missing, known=known
    )
    compatible, spent, root, blocked = prepare(
        table, threshold, allowance, by, missing, known, 1
    )
    out = dict(
        schema=SCHEMA,
        options=options,
        compatible=compatible.bit_count(),
        spent=spent,
        next=None,
        actions=[],
        conservative=None,
        optimistic=None,
    )
    if not compatible:
        return dict(**out, status="outside")
    different = any(
        (r.losses[j][0] < threshold) != (r.losses[j][1] < threshold)
        for r in table.rows
        for j in range(len(table.actions))
    )
    candidate = Search(table, root, blocked, allowance).optimum()
    out["conservative"] = candidate
    if candidate["cost"] is not None:
        if candidate["upper"]:
            out["next"] = table.sensors[candidate["upper"][0][0]].name
        else:
            out["actions"] = [
                a
                for a, mask in zip(table.actions, blocked, strict=True)
                if not compatible & mask
            ]
        return dict(**out, status="guaranteed")
    if different:
        _, _, start, optimistic = prepare(table, threshold, allowance, by, missing, known, 0)
        opposite = Search(table, start, optimistic, allowance).optimum()
    else:
        opposite = candidate
    out["optimistic"] = opposite
    return dict(**out, status="impossible" if opposite["cost"] is None else "unresolved")


def brief(record):
    report = {k: v for k, v in record.items() if k not in ("conservative", "optimistic")}
    for key in ("conservative", "optimistic"):
        result = record[key]
        if result is not None:
            report[key] = dict(
                remaining_cost=result["cost"],
                strategy_nodes=len(result["upper"] or []),
                adversary_nodes=len(result["lower"]),
            )
    return report
