'use strict'

// Exact decision trees with closed intervals. The sensor positions are fixed.
// Only query order may depend on the observed replies.
const Adaptive = ((P) => {
  function require(ok, msg) {
    if (!ok) throw Error(msg)
  }
  const bit = (i) => 1n << BigInt(i)
  const width = (a) => {
    let n = 0
    for (; a; a &= a - 1n) n++
    return n
  }
  function intervals(t, mask, j, e) {
    const edges = []
    t.rows.forEach((row, i) => {
      if (mask & bit(i)) {
        const [lo, hi] = row.readings[j]
        edges.push([lo - e, 0, i], [hi + e, 1, i])
      }
    })
    edges.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2])
    const result = []
    let grew = false,
      set = 0n
    for (const [v, end, i] of edges) {
      if (end) {
        if (grew) result.push([set, v])
        set ^= bit(i)
        grew = false
      } else {
        set |= bit(i)
        grew = true
      }
    }
    return result
  }
  async function plan(t, settings, pause) {
    const limit = P.number(settings.limit),
      error = P.number(settings.error)
    const by = Number(settings.by),
      missing = Number(settings.missing)
    require(Number.isInteger(by) &&
      by >= 0 &&
      by <= 1e6 &&
      Number.isInteger(missing) &&
      missing >= 0 &&
      missing <= 12 &&
      error >= 0, 'Check the time, uncertainty and outage inputs.')
    const sensors = t.sensors.flatMap((s, j) => (s.ready <= by ? [j] : []))
    const enabled = sensors.reduce((v, j) => v | (1 << j), 0)
    let ticks = 0,
      work = 0
    const codes = (n) =>
      t.actions.map((a, j) =>
        t.rows.reduce((mask, r, i) => (r.losses[j][n] >= limit ? mask | bit(i) : mask), 0n),
      )
    async function search(blocked) {
      const mask = blocked.reduce((v, b) => v | b, 0n)
      const doomed = blocked.reduce((v, b) => v & b, mask)
      const ends = t.sensors.map((s, j) => (s.ready <= by ? intervals(t, mask, j, error) : []))
      const solved = (a) => blocked.some((b) => !(a & b))
      const memo = new Map()
      function branches(a, j) {
        const residual = new Map()
        for (const [s, x] of ends[j]) {
          const group = s & a
          if (!solved(group)) residual.set(group, x)
        }
        work += ends[j].length + residual.size ** 2
        require(work <=
          50000000, 'Search limit reached. Use fewer rows or sensors. No conclusion.')
        const kept = []
        const ranked = [...residual].map(([v, x]) => [v, x, width(v)]).sort((a, b) => b[2] - a[2])
        for (const row of ranked) {
          if (!kept.some(([b]) => (b & row[0]) === row[0])) kept.push(row)
        }
        return kept
      }
      async function visit(a, available, lost, budget) {
        if (solved(a)) return { win: true, key: null }
        const key = [a.toString(16), available, lost, budget].join('/')
        if (memo.has(key)) return memo.get(key)
        require(memo.size < 160000, 'State limit reached. Use a smaller table. No conclusion.')
        if (pause && ++ticks % 64 === 0) await pause(ticks)
        const attempts = [],
          failed = []
        const bad = a & doomed
        for (const j of sensors) {
          const c = t.sensors[j].cost
          if (!(available & (1 << j)) || c > budget) continue
          if (bad) {
            const [next, reading] = ends[j].find(([v]) => v & (bad & -bad))
            const child = await visit(next & a, available ^ (1 << j), lost, budget - c)
            require(!child.win, 'Inconsistent blocker.')
            failed.push([j, reading, child.key])
          } else {
            const replies = branches(a, j)
            attempts.push([replies.length ? replies[0][2] : 0, replies.length, c, j, replies])
          }
        }
        attempts.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2] || a[3] - b[3])
        function remember(win, data) {
          const r = { win, data, key }
          memo.set(key, r)
          return r
        }
        for (const [, , cost, j, replies] of attempts) {
          const kept = []
          let ok = true
          if (lost) replies.unshift([a, null])
          for (const [next, v] of replies) {
            const child = await visit(
              next,
              available ^ (1 << j),
              lost - Number(v === null),
              budget - cost,
            )
            if (!child.win) {
              failed.push([j, v, child.key])
              ok = false
              break
            }
            kept.push([v, child.key])
          }
          if (ok) return remember(true, [j, kept])
        }
        return remember(false, failed)
      }
      function certificate(root) {
        const ids = new Map(),
          nodes = []
        function emit(key) {
          if (key === null) return null
          if (ids.has(key)) return ids.get(key)
          const id = nodes.length
          ids.set(key, id)
          nodes.push(null)
          const { win, data } = memo.get(key)
          nodes[id] = win
            ? [data[0], data[1].map(([x, k]) => [x, emit(k)])]
            : data.map(([j, x, k]) => [j, x, emit(k)])
          return id
        }
        emit(root.key)
        return nodes
      }
      const prices = new Set([0])
      for (const j of sensors) for (const v of [...prices]) prices.add(v + t.sensors[j].cost)
      const levels = [...prices].sort((a, b) => a - b)
      const solve = (b) => visit(mask, enabled, missing, b)
      let lo = -1,
        hi = levels.length
      while (lo + 1 < hi) {
        const m = Math.floor((lo + hi) / 2)
        if ((await solve(levels[m])).win) hi = m
        else lo = m
      }
      if (hi === levels.length)
        return { cost: null, upper: null, lower: certificate(await solve(levels.at(-1))) }
      const cost = levels[hi]
      return {
        cost,
        upper: certificate(await solve(cost)),
        lower: cost ? certificate(await solve(cost - 1)) : [],
      }
    }
    const blocked = codes(1)
    const conservative = await search(blocked)
    const options = { limit: P.dec(limit), error: P.dec(error), by, missing, known: {} }
    const base = {
      schema: 'leviathan.adaptive/1',
      options,
      spent: 0,
      compatible: t.rows.length,
      conservative,
      optimistic: null,
      actions: [],
      next: null,
    }
    if (conservative.cost !== null) {
      if (conservative.upper.length) base.next = t.sensors[conservative.upper[0][0]].name
      else base.actions = t.actions.filter((_, j) => !blocked[j])
      return { ...base, status: 'guaranteed' }
    }
    const best = codes(0)
    base.optimistic = best.every((b, j) => b === blocked[j]) ? conservative : await search(best)
    return { ...base, status: base.optimistic.cost === null ? 'impossible' : 'unresolved' }
  }

  function follow(t, proof, answers = [], force = false) {
    require(proof.status === 'guaranteed', 'No policy for this experiment.')
    require(!force || !answers.length, 'Restart before loading an adversarial sequence.')
    const e = P.number(proof.options.error),
      limit = P.number(proof.options.limit)
    let left = proof.options.missing
    const { upper, lower, cost } = proof.conservative
    let active = t.rows.slice(),
      states = active.filter((r) => r.losses.some((a) => a[1] >= limit))
    const history = [],
      used = new Set()
    let up = 0,
      down = 0,
      spent = 0
    const compatible = (r, j, x) =>
      x === null || (r.readings[j][0] - e <= x && x <= r.readings[j][1] + e)
    while (true) {
      const r = {
        compatible: active.length,
        additional_cost: spent,
        history,
        next: null,
        actions: [],
      }
      if (!active.length) return { ...r, status: 'outside' }
      const allowed = t.actions.filter((_, j) => active.every((v) => v.losses[j][1] < limit))
      if (allowed.length) {
        require(history.length >= answers.length, 'The strategy already stopped.')
        require(!force || spent === cost, 'The worst-case path did not reach its cost.')
        return { ...r, status: 'decided', actions: allowed }
      }
      const [j, replies] = upper[up]
      const s = t.sensors[j]
      require(!used.has(j) &&
        s.ready <= proof.options.by &&
        spent + s.cost <= cost, 'Invalid sensor or cost.')
      if (!force && history.length === answers.length)
        return { ...r, status: 'request', next: s.name, lost_left: left }
      let value
      if (force) {
        if (spent + s.cost === cost) value = active[0].readings[j][0]
        else {
          const branch = lower[down].find(([i]) => i === j)
          value = branch[1]
          down = branch[2]
        }
      } else {
        const v = answers[history.length]
        value = v === null ? null : P.number(v, true)
      }
      if (value === null) require(--left >= 0, 'Too many lost responses.')
      used.add(j)
      spent += s.cost
      active = active.filter((r) => compatible(r, j, value))
      history.push({
        sensor: s.name,
        value: value === null ? null : P.dec(value),
        compatible: active.length,
      })
      if (
        !active.length ||
        t.actions.some((_, k) => active.every((row) => row.losses[k][1] < limit))
      )
        continue
      const needed = states.filter((r) => compatible(r, j, value))
      const branch = replies.find(
        ([x]) => (x === null) === (value === null) && needed.every((r) => compatible(r, j, x)),
      )
      require(branch, 'No strategy for this measurement.')
      states = states.filter((r) => compatible(r, j, branch[0]))
      up = branch[1]
    }
  }
  return { plan, follow }
})(typeof module === 'undefined' ? Planner : require('./planner.js'))
if (typeof module !== 'undefined') module.exports = Adaptive
