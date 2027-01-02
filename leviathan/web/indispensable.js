'use strict'

// Intersections of boxes reduce exactly to pairwise interval intersection on every axis.
// World sets use big integers. Report endpoints and losses use integer millionths.
const Indispensable = ((P) => {
  function cardinality(bits) {
    const binary = bits.toString(2)
    let total = 0
    for (let i = 0; i < binary.length; i++) total += binary.charCodeAt(i) - 48
    return total
  }

  function* search({ rows, actions, sensors }, settings) {
    const limit = P.number(settings.limit)
    const error = P.number(settings.error ?? '0')
    const by = P.integer(settings.by ?? 1000000)
    if (error < 0) throw Error('Use nonnegative extra error.')
    if (P.integer(settings.missing ?? 0))
      throw Error('Set lost sensors to zero and solve again.')
    const active = sensors.flatMap((s, j) => (s.ready <= by ? [j] : []))
    const all = (1n << BigInt(rows.length)) - 1n
    const bits = rows.map((_, i) => 1n << BigInt(i))
    const index = new Map(bits.map((bit, i) => [bit, i]))
    const adjacent = rows.map(() => all)
    // Sweep sorted endpoints twice. At an exact tie the reports can coincide.
    for (const j of active) {
      const lo = rows.map((r) => r.readings[j][0] - error)
      const hi = rows.map((r) => r.readings[j][1] + error)
      const order = (levels) => rows.map((_, i) => i).sort((a, b) => levels[a] - levels[b])
      const starts = order(lo),
        ends = order(hi)
      let p = 0,
        seen = 0n
      for (const i of ends) {
        while (p < rows.length && lo[starts[p]] <= hi[i]) seen |= bits[starts[p++]]
        adjacent[i] &= seen
      }
      p = 0
      seen = 0n
      for (const i of starts) {
        while (p < rows.length && hi[ends[p]] < lo[i]) seen |= bits[ends[p++]]
        adjacent[i] &= ~seen
      }
      if (rows.length > 2000) yield
    }

    const full = (1 << actions.length) - 1
    const forbidden = actions.map(() => 0n)
    const allowed = rows.map((row, i) => {
      let mask = 0
      row.losses.forEach(([, upper], j) => {
        if (upper < limit) mask |= 1 << j
        else forbidden[j] |= bits[i]
      })
      return mask
    })
    const found = actions.map(() => 0n)
    const cells = new Map()
    let nodes = 0
    function witness(chosen, common, extra) {
      // Remove redundant blockers in reverse row order, preserving deterministic ties.
      const core = chosen.slice().sort((a, b) => a - b)
      for (let j = core.length - 1; j >= 0; j--) {
        let remaining = full
        for (let k = 0; k < core.length; k++) if (k !== j) remaining &= allowed[core[k]]
        if (remaining === common) core.splice(j, 1)
      }
      const worlds = extra === undefined ? core : [...core, extra]
      const report = Object.fromEntries(
        active.map((j) => {
          const lo = Math.max(...worlds.map((i) => rows[i].readings[j][0])) - error
          const hi = Math.min(...worlds.map((i) => rows[i].readings[j][1])) + error
          if (lo > hi) throw Error('The report could not be reconstructed.')
          return [sensors[j].name, P.dec(Math.floor((lo + hi) / 2))]
        }),
      )
      return { report, core: core.map((i) => rows[i].name) }
    }

    function* visit(chosen, candidates, common) {
      if (++nodes > 400000)
        throw Error('Search limit reached. Reduce the action menu. No conclusion.')
      if (nodes % 512 === 0) yield
      if (!common) return witness(chosen, 0)
      if (!(common & (common - 1))) {
        const j = 31 - Math.clz32(common)
        const bad = candidates & forbidden[j]
        if (bad) return witness([...chosen, index.get(bad & -bad)], 0)
        // Every remaining candidate may separately join the group forcing this action.
        let fresh = chosen.reduce((set, i) => set | bits[i], candidates) & ~found[j]
        found[j] |= fresh
        while (fresh) {
          const bit = fresh & -fresh
          const i = index.get(bit)
          fresh ^= bit
          cells.set(j * rows.length + i, {
            world: rows[i].name,
            action: actions[j],
            ...witness(chosen, common, i),
          })
          if (cells.size % 512 === 0) yield
        }
        return null
      }
      // Any group forcing a single action must rule out one of any two choices.
      const rare = []
      for (let j = 0; j < actions.length; j++) {
        if (!(common & (1 << j))) continue
        const set = forbidden[j] & candidates
        rare.push({ set, size: cardinality(set) })
      }
      rare.sort((a, b) => a.size - b.size)
      let pool = rare[0].set | rare[1].set
      while (pool) {
        const bit = pool & -pool
        const i = index.get(bit)
        pool ^= bit
        candidates ^= bit
        const failure = yield* visit(
          [...chosen, i],
          candidates & adjacent[i],
          common & allowed[i],
        )
        if (failure) return failure
      }
      return null
    }
    const failure = yield* visit([], all, full)
    return {
      schema: 'leviathan.indispensable/1',
      options: { limit: P.dec(limit), error: P.dec(error), by },
      worlds: rows.length,
      sensors: active.map((j) => sensors[j].name),
      status: failure ? 'insufficient' : 'sufficient',
      counts: failure
        ? null
        : Object.fromEntries(actions.map((name, j) => [name, cardinality(found[j])])),
      cells: failure ? [] : [...cells.keys()].sort((a, b) => a - b).map((id) => cells.get(id)),
      witness: failure,
    }
  }
  function analyze(t, settings) {
    const job = search(t, settings)
    let step
    do {
      step = job.next()
    } while (!step.done)
    return step.value
  }
  return { analyze, search }
})(typeof module === 'undefined' ? Planner : require('./planner.js'))
if (typeof module !== 'undefined') module.exports = Indispensable

function criticalPanel(t, settings, showReadings) {
  const root = $('criticalPanel')
  root.innerHTML =
    header('Which tests could overturn the design?', unit('All on-time sensors')) +
    '<p>Find every world where a possible report leaves just one action. If that action fails in that world, no rule using these readings can always succeed.</p>'
  if (Number(settings.missing)) {
    root.insertAdjacentHTML(
      'beforeend',
      '<p>This test needs a complete report. Set lost sensors to zero and solve again.</p>',
    )
    return
  }
  root.insertAdjacentHTML(
    'beforeend',
    '<div class="filters add-candidates">' +
      labelButton('criticalRun', 'Find essential tests', null, 'solid') +
      labelButton('criticalStop', 'Stop search') +
      labelButton('criticalSave', 'Save tests', 'download') +
      '</div>' +
      '<div id="criticalResult" role="status"></div>' +
      '<div id="criticalExplore"></div>' +
      explain(
        'Scope and independent check',
        '<p>Every on-time sensor is included, even if the cheapest panel uses fewer. Upper loss must stay strictly below the limit. Conservative bounds and rounding can rule out a choice. These counts prioritize follow-up tests. They give no probabilities or physical validation. Several failures together can defeat a decision even if each is harmless alone.</p>' +
          '<p>Save tests only if you want a local file containing world names and reports from your input. Verify it with the table CSV using <code>python3 verification/indispensable.py table.csv indispensable.json</code>.</p>',
      ),
  )
  const run = $('criticalRun'),
    stop = $('criticalStop'),
    save = $('criticalSave'),
    status = $('criticalResult'),
    explore = $('criticalExplore')
  save.disabled = true
  stop.hidden = true
  const rows = new Map(t.rows.map((r) => [r.name, r]))
  const limit = Planner.number(settings.limit)
  function display(item) {
    const denied = t.actions.flatMap((a, j) => {
      if (a === item.action) return []
      const name = item.core.find((w) => rows.get(w).losses[j][1] >= limit)
      return [[a, name, Planner.dec(rows.get(name).losses[j][1])]]
    })
    const report = Object.entries(item.report)
    $('criticalDetails').innerHTML =
      (item.action
        ? '<p>World <strong>' +
          item.world +
          '</strong> can give this report. Only <strong>' +
          item.action +
          '</strong> survives every compatible world.</p>'
        : '<p>This report defeats every action under the upper loss bounds.</p>') +
      (report.length
        ? table(
            ['Report', ...report.map(([name]) => name)],
            [['Reading', ...report.map(([, value]) => value)]],
          )
        : '<p>No readings are available by the deadline.</p>') +
      (denied.length
        ? table(['Ruled out', 'Blocking world', 'Upper loss'], denied)
        : '<p>Only one action was supplied.</p>') +
      '<div class="filters add-candidates">' +
      labelButton('criticalLoad', 'Try report in tester', null) +
      unit('Tester uses its displayed sensors') +
      '</div>'
    $('criticalLoad').onclick = () => {
      showReadings(item.report)
      $('readResult')?.scrollIntoView?.({ block: 'center' })
    }
  }
  function renderTests(result) {
    if (result.witness) {
      status.textContent = 'The full panel already fails the conservative test.'
      explore.innerHTML = '<div id="criticalDetails"></div>'
      display(result.witness)
    } else if (!result.cells.length) {
      status.textContent =
        'Every possible report allows at least two actions. No single failed permission can defeat the full panel.'
    } else {
      const active = t.actions.filter((a) => result.counts[a])
      const worlds = new Set(result.cells.map((d) => d.world))
      status.textContent =
        count(result.cells.length) +
        (result.cells.length === 1 ? ' essential test across ' : ' essential tests across ') +
        count(worlds.size) +
        ' of ' +
        count(t.rows.length) +
        (t.rows.length === 1 ? ' world.' : ' worlds.')
      explore.innerHTML =
        '<div class="filters add-candidates">' +
        select(
          'criticalAction',
          'Required action',
          active.map((a) => [a, a + ' · ' + count(result.counts[a])]),
          active[0],
        ) +
        '<div id="criticalChoices"></div></div><div id="criticalDetails" aria-live="polite"></div>'
      const choose = (action) => {
        const items = result.cells.filter((d) => d.action === action)
        $('criticalChoices').innerHTML = select(
          'criticalWorld',
          'World',
          items.map((d) => [d.world, d.world]),
          items[0].world,
        )
        $('criticalWorld').onchange = (e) =>
          display(items.find((d) => d.world === e.target.value))
        display(items[0])
      }
      $('criticalAction').onchange = (e) => choose(e.target.value)
      choose(active[0])
    }
    save.disabled = false
    save.onclick = () => saveText('indispensable.json', JSON.stringify(result) + '\n')
  }

  run.onclick = async () => {
    const job = Indispensable.search(t, settings)
    run.disabled = true
    let cancelled = false
    stop.hidden = false
    stop.onclick = () => {
      cancelled = true
    }
    save.disabled = true
    save.onclick = null
    explore.innerHTML = ''
    status.textContent = 'Checking report overlaps…'
    try {
      for (let step = job.next(); ; step = job.next()) {
        if (step.done) {
          renderTests(step.value)
          return
        }
        // Yield to input and abandon a stale result if the table or options changed.
        await new Promise((resolve) => setTimeout(resolve, 0))
        if ($('criticalRun') !== run || $('designOutput')?.hidden) return
        if (cancelled) {
          status.textContent = 'Search stopped. No conclusion.'
          return
        }
      }
    } catch (err) {
      status.textContent = err.message
    } finally {
      stop.hidden = true
      stop.onclick = null
      run.disabled = false
    }
  }
}
