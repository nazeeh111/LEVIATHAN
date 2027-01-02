'use strict'
// The designer only compares integers. Bounds use millionths of the table unit,
// including ties. The Python checker in verification/panel.py uses Decimal.
const Planner = (() => {
  const scale = 1e6
  const guard = (ok, message) => {
    if (!ok) throw Error(message)
  }
  const dec = (n) =>
    (n < 0 ? '-' : '') +
    Math.floor(Math.abs(n) / scale) +
    (n % scale
      ? '.' +
        String(Math.abs(n) % scale)
          .padStart(6, '0')
          .replace(/0+$/, '')
      : '')
  function number(s, measured = false) {
    const v = String(s).trim()
    guard(
      /^[+-]?(?:[0-9]{1,7}(?:\.[0-9]{1,6})?|\.[0-9]{1,6})$/.test(v),
      'Use a decimal with at most six places.',
    )
    const [a, b = ''] = v.replace(/^[+-]/, '').split('.')
    const amount = Number(a) * scale + Number(b.padEnd(6, '0'))
    const max = measured ? 2e6 : 1e6
    guard(amount <= max * scale, 'Absolute values must be at most ' + max + '.')
    return v.startsWith('-') ? -amount : amount
  }
  function integer(v, min = 0) {
    guard(
      /^[0-9]{1,7}$/.test(String(v).trim()) && +v >= min && +v <= 1e6,
      'Enter a whole number between ' + min + ' and 1000000.',
    )
    return +v
  }
  function interval(s, measured = false) {
    const r = s.split('..').map((v) => number(v, measured))
    guard(
      r.length <= 2 && r[0] <= r.at(-1),
      'Enter a single value or an interval from low to high.',
    )
    return [r[0], r.at(-1)]
  }
  function label(s) {
    guard(
      /^[A-Za-z0-9][A-Za-z0-9_. /-]{0,47}$/.test(s),
      'Names start with letters or digits. Use up to 48 plain characters.',
    )
    return s
  }
  function parse(text, test = false) {
    guard(text.length <= 2e6, 'This table is over two million characters.')
    const names = new Set(),
      sensors = [],
      actions = [],
      rows = []
    let header
    for (const [lineNo, line] of text
      .replace(/^\uFEFF/, '')
      .split(/\r\n?|\n/)
      .entries()) {
      if (!line.trim()) continue
      try {
        const cells = line.split(',').map((c) => {
          if (!c.includes('"')) return c.trim()
          guard(/^"[^"]*"$/.test(c), 'Use plain fields or one quoted field per cell.')
          return c.slice(1, -1).trim()
        })
        if (!header) {
          header = cells
          guard(header[0].toLowerCase() === 'world', 'Begin with world,read:Gauge,loss:Action.')
          for (const col of cells.slice(1)) {
            const [kind, name, ...extras] = col.split(':').map((x) => x.trim())
            if (kind.toLowerCase() === 'read' && name && extras.length <= 2 && !actions.length) {
              sensors.push({
                name: label(name),
                cost: integer(extras[0] ?? 1, 1),
                ready: integer(extras[1] ?? 0),
              })
            } else if (kind.toLowerCase() === 'loss' && name && !extras.length)
              actions.push(label(name))
            else throw Error('Put read:name[:cost[:time]] before loss:name columns.')
          }
          guard(
            sensors.length <= 12 && actions.length > 0 && actions.length <= 8,
            'Use up to 12 sensors and 1 to 8 actions.',
          )
          guard(
            new Set([...sensors.map((s) => s.name), ...actions].map((x) => x.toLowerCase()))
              .size ===
              cells.length - 1,
            'Use distinct sensor and action names.',
          )
          continue
        }
        guard(
          cells.length === header.length,
          'Expected ' + header.length + ' columns. Found ' + cells.length + '.',
        )
        const name = label(cells[0])
        guard(!names.has(name.toLowerCase()), 'Each world needs a different name.')
        names.add(name.toLowerCase())
        rows.push({
          name,
          readings: cells.slice(1, 1 + sensors.length).map((v) => interval(v, test)),
          losses: cells.slice(1 + sensors.length).map((v) => interval(v)),
        })
        guard(rows.length <= 4096, 'Use up to 4096 worlds.')
      } catch (err) {
        throw Error('Row ' + (lineNo + 1) + '. ' + err.message)
      }
    }
    guard(rows.length > 0, 'Include a header and at least one world.')
    return { sensors, actions, rows }
  }
  function groups({ actions, rows }, limit, side) {
    const full = (1 << actions.length) - 1,
      sets = new Map()
    rows.forEach(({ losses }, i) => {
      const m = losses.reduce((b, r, j) => b | (r[side] < limit ? 1 << j : 0), 0)
      if (m === full) return
      if (!sets.has(m)) sets.set(m, [])
      sets.get(m).push(i)
    })
    const p = [...sets.keys()].sort((a, b) => a - b)
    const suffix = [...p, full]
    for (let i = p.length - 1; i >= 0; i--) suffix[i] &= suffix[i + 1]
    const families = []
    let work = 0
    function visit(start, open, active, unique) {
      if (!open) {
        families.push(active)
        return
      }
      if (open & suffix[start]) return
      for (let j = start; j < p.length; j++) {
        guard(++work <= 400000, 'Search limit reached. Reduce the action menu. No conclusion.')
        const s = p[j]
        if (!(open & ~s) || unique.some((x) => !(s & x))) continue
        visit(j + 1, open & s, [...active, sets.get(s)], [...unique.map((x) => x & s), open & ~s])
      }
    }
    visit(0, full, [], [])
    return families.sort((a, b) => a.length - b.length)
  }
  const bits = (n) => {
    let c = 0
    for (; n; n &= n - 1) c++
    return c
  }
  const positions = (m, t) => t.sensors.flatMap((s, j) => (m & (1 << j) ? [j] : []))
  function conflicts(t, groups, visit) {
    // Reuse buffers across potentially millions of two-action conflicts.
    const span = new Float64Array(t.sensors.length)
    const ids = []
    let count = 0
    const cap = t.actions.length <= 2 ? 4194304 : 1000000
    function walk(list, k) {
      if (k < list.length) {
        for (const i of list[k]) {
          ids[k] = i
          if (!walk(list, k + 1)) return false
        }
        return true
      }
      guard(++count <= cap, 'Search exceeds ' + cap + ' conflicts. No conclusion.')
      for (let j = 0; j < span.length; j++) {
        let lo = -Infinity,
          hi = Infinity
        for (let i = 0; i < list.length; i++) {
          const r = t.rows[ids[i]].readings[j]
          if (lo < r[0]) lo = r[0]
          if (hi > r[1]) hi = r[1]
        }
        span[j] = lo - hi
      }
      return visit(ids, span)
    }
    for (const group of groups) {
      ids.length = group.length
      if (!walk(group, 0)) break
    }
  }
  function witness(t, ids, available, error, side) {
    const rows = ids.map((i) => t.rows[i]),
      lost = [],
      shared = []
    for (const j of available) {
      const l = Math.max(...rows.map((r) => r.readings[j][0])) - error
      const h = Math.min(...rows.map((r) => r.readings[j][1])) + error
      if (l > h) lost.push(t.sensors[j].name)
      else shared.push([t.sensors[j].name, dec(l + Math.floor((h - l) / 2))])
    }
    const blocked = t.actions.map((act, j) => {
      const row = rows.reduce((a, b) => (b.losses[j][side] > a.losses[j][side] ? b : a))
      return [act, { world: row.name, loss: dec(row.losses[j][side]) }]
    })
    return {
      worlds: rows.map((r) => r.name),
      lost,
      shared: Object.fromEntries(shared),
      blocked: Object.fromEntries(blocked),
    }
  }
  function design(t, limit, error, by, missing, side) {
    const enabled = t.sensors.reduce((v, s, j) => (s.ready <= by ? v | (1 << j) : v), 0)
    const available = positions(enabled, t)
    const patterns = groups(t, limit, side)
    const counts = t.actions.map(() => 0)
    const constraints = new Map()
    let failed = null
    conflicts(t, patterns, (ids, gaps) => {
      counts[ids.length - 1]++
      let block = 0
      for (const j of available) if (gaps[j] > error * 2) block |= 1 << j
      if (bits(block) <= missing) {
        failed = witness(t, ids, available, error, side)
        return false
      }
      if (!constraints.has(block)) constraints.set(block, [...ids])
      return true
    })
    if (failed) return { possible: false, witness: failed }
    const kept = []
    for (const b of [...constraints.keys()].sort((a, b) => bits(a) - bits(b) || a - b)) {
      if (!kept.some((x) => (b & x) === x)) kept.push(b)
    }
    const panels = []
    for (let m = 0; m < 1 << t.sensors.length; m++) {
      if (m & ~enabled || kept.some((x) => bits(x & m) <= missing)) continue
      const ids = positions(m, t)
      const cost = ids.reduce((s, i) => s + t.sensors[i].cost, 0)
      const ready = Math.max(0, ...ids.map((i) => t.sensors[i].ready))
      panels.push({ m, ids, cost, ready })
    }
    panels.sort(
      (a, b) => a.cost - b.cost || a.ready - b.ready || a.ids.length - b.ids.length || a.m - b.m,
    )
    const frontier = []
    for (const p of panels) {
      if (!frontier.length || p.ready < frontier.at(-1).ready)
        frontier.push({
          sensors: p.ids.map((i) => t.sensors[i].name),
          cost: p.cost,
          ready: p.ready,
        })
    }
    const chosen = panels[0].ids,
      buffer = chosen.map(() => 0)
    let radius = Infinity,
      limiting = null
    conflicts(t, patterns, (ids, gaps) => {
      for (let j = 0; j < chosen.length; j++) buffer[j] = gaps[chosen[j]]
      const gap = buffer.length === 1 ? buffer[0] : buffer.sort((a, b) => b - a)[missing]
      if (gap < radius) {
        radius = gap
        limiting = { twice_open_radius: dec(gap), worlds: ids.map((i) => t.rows[i].name) }
      }
      return true
    })
    guard(radius > 2 * error, 'Internal margin mismatch.')
    return {
      possible: true,
      frontier,
      conflicts_by_size: counts,
      limiting,
      cuts: kept.map((b) => ({ separators: positions(b, t), rows: constraints.get(b) })),
    }
  }
  function plan(t, limit, error = '0', by = 1e6, missing = 0) {
    const threshold = number(limit),
      allowance = number(error)
    by = integer(by)
    missing = integer(missing)
    guard(allowance >= 0 && missing <= 12, 'Use non-negative error and 0 to 12 lost sensors.')
    const conservative = design(t, threshold, allowance, by, missing, 1)
    const optimistic = conservative.possible
      ? null
      : design(t, threshold, allowance, by, missing, 0)
    const status = conservative.possible
      ? 'guaranteed'
      : optimistic.possible
        ? 'unresolved'
        : 'impossible'
    return {
      schema: 'leviathan.design/1',
      status,
      options: { limit: dec(threshold), error: dec(allowance), by, missing },
      worlds: t.rows.length,
      conservative,
      optimistic,
    }
  }
  function decide(t, obs, limit, error = '0', by = 1e6) {
    const threshold = number(limit),
      allowance = number(error),
      last = integer(by)
    guard(allowance >= 0, 'The extra error must be non-negative.')
    const readings = Object.entries(obs).map(([name, text]) => {
      const j = t.sensors.findIndex((s) => s.name === name && s.ready <= last)
      guard(j >= 0, 'Unknown or unavailable measurement.')
      return [j, number(text, true)]
    })
    const matches = []
    let nearest,
      dist = Infinity
    for (const row of t.rows) {
      let miss = 0
      for (const [j, v] of readings) {
        const range = row.readings[j]
        miss = Math.max(miss, range[0] - v - allowance, v - range[1] - allowance)
      }
      if (!miss) matches.push(row)
      else if (miss < dist) {
        dist = miss
        nearest = row.name
      }
    }
    if (!matches.length)
      return { status: 'outside', actions: [], compatible: [], nearest, excess: dec(dist) }
    return assess(t, matches, threshold)
  }
  function assess(t, matches, threshold) {
    const scores = t.actions
      .map((action, j) => {
        const worst = matches.reduce((a, b) => (b.losses[j][1] > a.losses[j][1] ? b : a))
        return {
          action,
          upper: dec(worst.losses[j][1]),
          lower: dec(Math.max(...matches.map((w) => w.losses[j][0]))),
          worst: worst.name,
        }
      })
      .sort((a, b) => number(a.upper) - number(b.upper))
    const actions = scores.filter((s) => number(s.upper) < threshold).map((s) => s.action)
    return {
      status: actions.length
        ? 'guaranteed'
        : scores.some((s) => number(s.lower) < threshold)
          ? 'unresolved'
          : 'impossible',
      compatible: matches.map((r) => r.name),
      actions,
      scores,
    }
  }
  function cover(t, cases, limit, error = '0', by = 1000000, missing = 0) {
    const threshold = number(limit)
    const allowance = number(error)
    by = integer(by)
    missing = integer(missing)
    guard(allowance >= 0 && missing <= 12, 'Use nonnegative error and up to 12 outages.')
    cases = [...new Set(cases)]
    const index = new Map(t.rows.map((r) => [r.name, r]))
    guard(
      cases.length && cases.every((w) => index.has(w)),
      'Enter a world from the table. Use its exact name.',
    )
    const available = t.sensors.flatMap((s, i) => (s.ready <= by ? [i] : []))
    guard(
      cases.length * t.rows.length * Math.max(1, available.length) <= 20000000,
      'Reduce the number of triggers.',
    )
    const members = new Set()
    const neighborhoods = Object.fromEntries(
      cases.map((w) => {
        const target = index.get(w)
        const near = []
        for (const row of t.rows) {
          let lost = 0
          for (const j of available) {
            const [a, b] = target.readings[j],
              [u, v] = row.readings[j]
            if (Math.max(a, u) - Math.min(b, v) > 2 * allowance && ++lost > missing) break
          }
          if (lost <= missing) {
            near.push(row.name)
            members.add(row)
          }
        }
        return [w, near]
      }),
    )
    const group = t.rows.filter((r) => members.has(r))
    const { status, compatible, actions, scores } = assess(t, group, threshold)
    return {
      schema: 'leviathan.neighborhood/1',
      options: { cases, limit: dec(threshold), error: dec(allowance), by, missing },
      neighborhoods,
      worlds: compatible,
      actions,
      scores,
      status: status === 'impossible' ? 'no_fixed_action' : status,
    }
  }
  function tank(menu, cap = '260', envelope = null) {
    const keys = ['60', '66', '42', '126', '138', '72']
    const commands = cap === '260' ? ['A', 'B'] : ['B', 'C', 'D']
    const cell = ([a, b]) => (a === b ? dec(a) : dec(a) + '..' + dec(b))
    const header = [
      'world',
      ...keys.map((k) => 'read:Y' + k + ':1:' + (75 + menu.pilots[k].time)),
      ...commands.map((a) => 'loss:' + a),
    ]
    const rows = [header.join(',')]
    for (let i = 0; i < menu.worlds; i++)
      rows.push(
        [
          i,
          ...keys.map((k) => cell((envelope ? envelope.envelopes[k] : menu.pilots[k].values)[i])),
          ...commands.map((a) => cell(menu.loss[a][i])),
        ].join(','),
      )
    return rows.join('\n') + '\n'
  }
  function startup(menu, sign) {
    const cell = ([a, b]) => (a === b ? dec(a) : dec(a) + '..' + dec(b))
    return (
      [
        'world,read:Start,loss:A,loss:B',
        ...sign.levels_um.map((r, i) =>
          [i, cell(r), cell(menu.loss.A[i]), cell(menu.loss.B[i])].join(','),
        ),
      ].join('\n') + '\n'
    )
  }
  function challenge(t, record, test) {
    guard(
      JSON.stringify(t.sensors) === JSON.stringify(test.sensors) &&
        JSON.stringify(t.actions) === JSON.stringify(test.actions),
      'Use the same sensor and action headers, costs and clocks.',
    )
    const existing = new Set(t.rows.map((r) => r.name.toLowerCase()))
    guard(
      test.rows.every((r) => !existing.has(r.name.toLowerCase())),
      'Give test worlds different names from design worlds.',
    )
    guard(record.status === 'guaranteed', 'A test needs a feasible design.')
    const { limit, error, by } = record.options
    const selected = record.conservative.frontier[0].sensors
    const use = t.sensors.flatMap((s, j) => (selected.includes(s.name) ? [[s.name, j]] : []))
    const totals = { passed: 0, failed: 0, unresolved: 0, outside: 0, refused: 0 }
    const actions = Object.fromEntries(t.actions.map((a) => [a, 0]))
    let worst = null,
      escaped = 0
    for (const row of test.rows) {
      guard(
        row.readings.every(([a, b]) => a === b),
        'Supply one actual value per sensor in the test file.',
      )
      const readings = Object.fromEntries(use.map(([name, j]) => [name, dec(row.readings[j][0])]))
      const result = decide(t, readings, limit, error, by)
      if (!result.actions.length) {
        totals[result.status === 'outside' ? 'outside' : 'refused']++
        continue
      }
      const action = result.actions[0]
      actions[action]++
      const [lo, hi] = row.losses[t.actions.indexOf(action)]
      const status = lo >= number(limit) ? 'failed' : hi < number(limit) ? 'passed' : 'unresolved'
      totals[status]++
      if (lo > number(result.scores[0].upper)) escaped++
      if (!worst || hi > number(worst.upper))
        worst = {
          world: row.name,
          action,
          lower: dec(lo),
          upper: dec(hi),
          predicted_upper: result.scores[0].upper,
          readings,
          status,
        }
    }
    return { rows: test.rows.length, sensors: selected, totals, actions, worst, escaped }
  }
  function alternatives(t, record) {
    if (record.status === 'guaranteed') return []
    const { limit, error, by, missing } = record.options
    const err = number(error),
      times = t.sensors.map((s) => s.ready)
    let tolerance = err,
      deadline = by,
      losses = missing
    conflicts(t, groups(t, number(limit), 1), (ids, gaps) => {
      const now = [],
        enough = []
      let n = 0
      for (let j = 0; j < gaps.length; j++) {
        if (times[j] <= by) now.push(gaps[j])
        if (gaps[j] > 2 * err) {
          enough.push(times[j])
          if (times[j] <= by) n++
        }
      }
      now.sort((a, b) => b - a)
      enough.sort((a, b) => a - b)
      tolerance = Math.min(
        tolerance,
        now.length > missing ? Math.floor((now[missing] - 1) / 2) : -1,
      )
      deadline = Math.max(deadline, enough[missing] ?? 1000001)
      losses = Math.min(losses, n - 1)
      return !(tolerance < 0 && deadline > 1000000 && losses < 0)
    })
    return [
      ['error', tolerance < 0 ? null : dec(tolerance), dec(Math.max(0, tolerance + 1))],
      ['by', deadline > 1000000 ? null : deadline, Math.min(1000000, deadline - 1)],
      ['missing', losses < 0 ? null : losses, Math.max(0, losses + 1)],
    ].map(([key, value, edge]) => {
      const calculate = (v) => {
        const opts = { ...record.options, [key]: v }
        return plan(t, opts.limit, opts.error, opts.by, opts.missing)
      }
      const revised = value === null ? null : calculate(value),
        blocked = calculate(edge)
      guard(
        blocked.status !== 'guaranteed' && (!revised || revised.status === 'guaranteed'),
        'Unverified proposal.',
      )
      return { key, revised, blocked }
    })
  }
  return { plan, parse, decide, cover, number, dec, tank, startup, challenge, alternatives, groups, conflicts, integer }
})()
if (typeof module !== 'undefined') module.exports = Planner
