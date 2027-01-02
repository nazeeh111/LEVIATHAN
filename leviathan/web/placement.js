'use strict'
// The integer certificates cover the continuous domain. The live map samples
// a separable trigonometric series, never used to accept a formal certificate.
const Placement = ((O, P) => {
  const cases = {
    'first-five': ['Five gauges · original', '8', '0.55', 0],
    'screened-five': ['Five gauges · after exclusions', '8', '0.55', 0],
    'revised-five': ['Five gauges · redesigned', '8', '0.55', 0],
    'add-sixth': ['Five gauges · one addition', '8', '0.55', 0],
    'fault-five': ['New failure · state 114', '8', '0.55', 0],
    'near-five': ['Move G1 · distance test', '8', '0.55', 0],
    'moved-five': ['Move G1 · repeat test', '8', '0.55', 0],
    'patch-five': ['After the 1 m survey · five', '8', '0.55', 0],
    'precise-five': ['Installation · five at ±53 cm', '8', '0.53', 0],
    'balanced-five': ['Installation · five at ±54 cm', '8', '0.54', 0],
    'extended-seven': ['Installation · seven at ±55 cm', '8', '0.55', 0],
    'loose-54': ['New failure · G2 at 100 mm', '8', '0.54', 0],
    'tight-54': ['Calibration · G2 at 80 mm', '8', '0.54', 0],
    'tight-53': ['Calibration · G2 at 159 mm', '8', '0.53', 0],
    'checked-seven': ['Calibration · seven at ±55 cm', '8', '0.55', 0],
  }
  const supports = (k) => Object.hasOwn(cases, k)
  const updated = (k) => ['fault-five', 'near-five', 'moved-five', 'patch-five'].includes(k)
  const setups = {
    'precise-five': 'precise',
    'balanced-five': 'balanced',
    'extended-seven': 'extended',
    'loose-54': 'balanced',
    'tight-54': 'balanced',
    'tight-53': 'precise',
    'checked-seven': 'extended',
  }
  function sites(c, k) {
    if (Object.hasOwn(setups, k)) {
      const code = setups[k],
        base = c.setup.layouts[code]
      if (!k.startsWith('tight-')) return base
      const levels_um = base.levels_um.slice()
      levels_um[1] = levels_um[1].slice()
      c.calibration.pair.forEach((w, j) => {
        levels_um[1][w] = c.calibration.layouts[code].levels_um[j]
      })
      return { ...base, levels_um }
    }
    const base = c.five.layouts[k === 'revised-five' || updated(k) ? 'revised' : 'initial']
    if (k !== 'near-five' && k !== 'moved-five' && k !== 'patch-five') return base
    const tag = k === 'near-five' ? 'near' : 'demonstration'
    return {
      sites_mm: c.relocation.sites_mm[tag],
      levels_um: [c.relocation.first_levels_um[tag], ...base.levels_um.slice(1)],
    }
  }
  function choices(c, k) {
    if (!supports(k)) throw Error('Unknown panel')
    const scores = { ...c.menus.loss, ...c.single_pair.inner_um, ...c.co_design.inner_um }
    const hits = { ...c.single_pair.hits, ...c.co_design.hits }
    const veto = new Set(
      k === 'first-five' ? [] : c.control_check.vetoes.map(([w, a]) => w + '/' + a),
    )
    if (updated(k) || Object.hasOwn(setups, k)) veto.add('114/A1')
    if (Object.hasOwn(setups, k) || k === 'patch-five') veto.add('112/A2')
    if (['loose-54', 'tight-53', 'tight-54', 'checked-seven'].includes(k)) veto.add('920/A1')
    return Array.from({ length: 1024 }, (_, w) => {
      const old = new Set(c.continuous.hits.untreated[w] ?? [])
      c.sites.extra.untreated.forEach((s, i) => {
        if (s.exposed.includes(w)) old.add(625 + i)
      })
      return c.five.columns.map((a) => {
        const interval = scores[a][w]
        return veto.has(w + '/' + a) ||
          (a !== 'untreated' && (hits[a][w] ?? []).some((i) => !old.has(i)))
          ? interval.map((x) => Math.max(8000000, x))
          : interval
      })
    })
  }
  function csv(k, c) {
    const loss = choices(c, k)
    const readings = sites(c, k).levels_um.slice()
    if (k === 'add-sixth') readings.push(c.placement.extra.levels_um)
    const field = ([lo, hi]) => P.dec(lo) + (lo === hi ? '' : '..' + P.dec(hi))
    const lines = [
      [
        'world',
        ...readings.map((_, i) => 'read:G' + (i + 1)),
        'loss:A1',
        'loss:B1',
        'loss:A2',
        'loss:B2',
        'loss:Unchanged',
      ].join(','),
    ]
    loss.forEach((row, i) =>
      lines.push([i, ...readings.map((s) => field(s[i])), ...row.map(field)].join(',')),
    )
    return lines.join('\n') + '\n'
  }
  function description(k) {
    const note = {
      'tight-54':
        'Disallow A1 in 920. Restrict G2 to 80 mm per axis while keeping the others at 100 mm, clocks at 5 ms and readings at ±54 cm.',
      'tight-53':
        'Disallow A1 in 920. Restrict G2 to 159 mm per axis while keeping the others at 200 mm, clocks at 10 ms and readings at ±53 cm.',
      'loose-54':
        'Disallow A1 in 920 without improving G2. States 144 and 920 can share a report at ±54 cm.',
      'checked-seven':
        'Disallow A1 in 920 and use seven sites with 50 mm per axis, 5 ms per clock and ±55 cm readings.',
      'precise-five':
        'Allow 20 cm per coordinate and 10 ms per pilot clock, plus ±53 cm readings.',
      'balanced-five':
        'Allow 10 cm per coordinate and 5 ms per pilot clock, plus ±54 cm readings.',
      'extended-seven':
        'Keep the first five sites and add two. Allow 5 cm per coordinate and 5 ms per pilot clock, plus ±55 cm readings.',
      'patch-five':
        'After moving G1, exclude A1 in 114 and A2 in 112. The latter exclusion raises the number of states that can force A1 from 4 to 16.',
      'fault-five':
        'After the compulsory A1 failure in state 114, the former revised layout can confuse states 114 and 312.',
      'near-five':
        'Move only G1 by just over 5.683 m. The new worst separation clears 1.10 m by four micrometres.',
      'moved-five':
        'A 6.18 m relocation clears the updated linear table. Inspect the separate sampled test in Control.',
      'first-five': 'Original sites, linear comparison only.',
      'screened-five':
        'With the observed exclusions, seven triples of states can still share a report at ±0.55 m.',
      'revised-five':
        'The revised sites cover all 1,024 states with the earlier exclusions at ±0.55 m. The next test exposed a failure in state 114.',
      'add-sixth':
        'The extra gauge is G6. Set its own error under “Which extra measurement would help?”',
    }
    return (
      'Choose A1, B1, A2, B2 or no adjustment after observing the same pilot. Each option must clear the 8 m inner test and add no new 8 m wave at 628 sites. ' +
      note[k] +
      (Object.hasOwn(setups, k)
        ? ' Pilot intervals already include installation and time uncertainty. A1 in 114 and A2 in 112 are also excluded. The table alone cannot guarantee nonlinear performance.'
        : '')
    )
  }
  function groups(c, removed = -1) {
    return removed < 0
      ? c.five.surveys.excluded.conservative.initial.blocked
      : c.placement.moves[removed].groups
  }
  function spreads(sea, conflicts, x, y) {
    const level = new Map()
    function gauge(w) {
      if (!level.has(w)) level.set(w, O.elevation(sea, O.signsFor(sea, w), x, y, -75))
      return level.get(w)
    }
    return conflicts.map((g) => {
      const v = g.map(gauge)
      return Math.max(...v) - Math.min(...v)
    })
  }
  const width = 384,
    height = 192
  // Pixel centres lie at half a grid step. One colour value is the smallest
  // spread over the specified groups. Y increases to the north.
  function field(sea, conflicts, focus = null) {
    const step = focus ? 1 / 16 : 3
    const left = focus ? Math.min(552, Math.max(-576, focus[0] - 12)) : -576
    const north = focus ? Math.min(576, Math.max(12, focus[1] + 6)) : 576
    const words = [...new Set(conflicts.flat())],
      n = sea.group.length
    const source = conflicts.map((g) => g.map((w) => words.indexOf(w)))
    const present = Array.from({ length: 10 }, (_, j) =>
      words.some((w) => ((w ^ words[0]) >> j) & 1),
    )
    const parts = sea.group.flatMap((g, i) => (present[g] ? [i] : []))
    const coefficients = words.map((w) =>
      present.flatMap((v, j) => (v && (w >> j) & 1 ? [j] : [])),
    )
    const xpart = new Float64Array(n * width)
    const ypart = new Float64Array(n * height)
    for (const i of parts) {
      const a = 4 * sea.amplitude[i] * Math.sin(sea.split[i])
      for (let j = 0; j < width; j++)
        xpart[n * j + i] =
          a * Math.cos(sea.kx[i] * (left + (j + 0.5) * step) + sea.phase[i] + 75 * sea.omega[i])
      for (let j = 0; j < height; j++)
        ypart[n * j + i] = Math.sin(sea.ky[i] * (north - (j + 0.5) * step))
    }
    const radii = new Float64Array(width * height),
      u = new Float64Array(10),
      z = new Float64Array(words.length)
    let best = 0
    for (let row = 0; row < height; row++)
      for (let col = 0; col < width; col++) {
        u.fill(0)
        for (const k of parts) u[sea.group[k]] += xpart[col * n + k] * ypart[row * n + k]
        for (let k = 0; k < words.length; k++) {
          let value = 0
          for (const g of coefficients[k]) value += u[g]
          z[k] = value
        }
        let minimum = Infinity
        for (const ids of source) {
          let lo = z[ids[0]],
            hi = lo
          for (let i = 1; i < ids.length; i++) {
            const v = z[ids[i]]
            if (v < lo) lo = v
            if (v > hi) hi = v
          }
          if (hi - lo < minimum) minimum = hi - lo
        }
        const j = row * width + col
        radii[j] = minimum / 2
        if (radii[j] > radii[best]) best = j
      }
    return { width, height, radii, best, step, left, north }
  }
  function color(data, error) {
    const { width: w, radii: a } = data
    const output = new Uint8ClampedArray(a.length * 4)
    let clear = 0
    for (let j = 0; j < a.length; j++) {
      const v = a[j],
        good = v > error
      const edge = (j % w && a[j - 1] > error !== good) || (j >= w && a[j - w] > error !== good)
      const f = Math.min(v / 1.5, 1),
        cold = Math.min(v / Math.max(0.3, error), 1)
      const shade = good
        ? [9 + 48 * f, 60 + 146 * f, 66 + 128 * f]
        : [16 + 54 * cold, 24 + 70 * cold, 35 + 81 * cold]
      if (good) clear++
      const contour = j >= w && Math.trunc(v * 5) !== Math.trunc(a[j - w] * 5)
      for (let i = 0; i < 3; i++)
        output[j * 4 + i] = edge ? [164, 238, 225][i] : shade[i] + (contour ? 10 : 0)
      output[j * 4 + 3] = 255
    }
    return { pixels: output, clear }
  }
  function shared(z, ids) {
    return z.map((values) => {
      const left = Math.max(...ids.map((w) => values[w][1])) - 550000
      const right = Math.min(...ids.map((w) => values[w][0])) + 550000
      return left <= right ? Math.floor((left + right) / 2) : null
    })
  }
  return {
    cases,
    supports,
    sites,
    choices,
    csv,
    description,
    groups,
    spreads,
    field,
    color,
    shared,
  }
})(
  typeof module === 'undefined' ? Ocean : require('./sea.js'),
  typeof module === 'undefined' ? Planner : require('./planner.js'),
)
if (typeof module !== 'undefined') module.exports = Placement
