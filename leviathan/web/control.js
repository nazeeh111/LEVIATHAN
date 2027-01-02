'use strict'
const Spatial = (() => {
  function heights(sea, delays, grid) {
    const result = grid.map(() => grid.map(() => 0))
    const k = sea.nx.length,
      times = Array.from({ length: 137 }, (_, i) => i * 0.5 - 34)
    const along = grid.map((x) =>
      times.map((t) =>
        sea.kx.map(
          (kx, j) =>
            2 *
            sea.amplitude[j] *
            Math.cos(kx * x + sea.phase[j] + sea.omega[j] * (delays[j] - t)),
        ),
      ),
    )
    grid.forEach((y, i) => {
      const cross = sea.ky.map((v, j) => Math.cos(v * y - sea.split[j]))
      grid.forEach((_, ix) => {
        const points = along[ix].map((m, step) => {
          let z = 0
          for (let j = 0; j < k; j++) z += m[j] * cross[j]
          return [times[step], z]
        })
        result[i][ix] = Ocean.largest(points).height
      })
    })
    return result
  }
  function comparisons(before, after) {
    let increased = 0,
      up = 0,
      down = 0,
      highest = -Infinity,
      where,
      maximum = 0
    const deltas = after.map((row, y) =>
      row.map((h, x) => {
        const b = before[y][x],
          change = h - b
        if (change > 0) increased++
        if (change > highest) {
          highest = change
          where = [x, y]
        }
        if (h > maximum) maximum = h
        if (h >= 8 && b < 8) up++
        if (h < 8 && b >= 8) down++
        return change
      }),
    )
    return { deltas, where, highest, maximum, increased, up, down }
  }
  return { heights, comparisons }
})()
function riskMap(grid, study, after) {
  const r = Spatial.comparisons(study.before, after)
  const max = Math.max(0.1, ...r.deltas.flat().map(Math.abs))
  const cell = 12,
    scale = cell * grid.length
  const rect = r.deltas
    .map((row, i) =>
      row
        .map((change, j) => {
          const x = j * cell,
            y = (grid.length - 1 - i) * cell
          const level = Math.round(100 * (0.15 + 0.85 * Math.sqrt(Math.abs(change) / max)))
          const fill = change < 0 ? '#7ce6d7' : '#ff8492'
          return (
            '<rect x="' +
            x +
            '" y="' +
            y +
            '" width="11.5" height="11.5" fill="' +
            fill +
            '" opacity="' +
            level / 100 +
            '"><title>(' +
            grid[j] +
            ', ' +
            grid[i] +
            ') m · ' +
            signed(change, 3) +
            ' m</title></rect>'
          )
        })
        .join(''),
    )
    .join('')
  const note = grid[r.where[0]] + ', ' + grid[r.where[1]]
  return (
    '<div class="map"><svg role="img" aria-label="Change in sampled wave heights over a 576 metre square" viewBox="-39 -6 361 344">' +
    rect +
    '<rect x="' +
    r.where[0] * cell +
    '" y="' +
    (24 - r.where[1]) * cell +
    '" width="12" height="12" fill="none" stroke="white" stroke-width="1.5"/>' +
    '<circle cx="150" cy="114" r="5.5" fill="none" stroke="white" stroke-width="1.4"/>' +
    '<g font-size="12" fill="#b4b5bc"><text x="-5" y="11" text-anchor="end">288</text><text x="-5" y="154" text-anchor="end">0</text><text x="-5" y="299" text-anchor="end">−288</text><text y="318">−288</text><text x="150" y="318" text-anchor="middle">0</text><text x="300" y="318" text-anchor="end">288</text></g></svg></div>' +
    '<div class="key">' +
    smallLegend('Lower waves') +
    '<span class="legend"><i style="border-color:#ff8492"></i>Higher waves</span></div>' +
    '<p>Changes span ±' +
    fmt(max) +
    ' m on a common scale. The circle marks the target. The square marks the largest increase at (' +
    note +
    ') m.</p>' +
    line('Points with an increase', r.increased + ' of 625') +
    line('Largest increase', '+' + num(r.highest, 'm')) +
    line('New 8 m crossings', count(r.up)) +
    line('Fewer 8 m crossings', count(r.down)) +
    line('Highest remaining wave', num(r.maximum, 'm'))
  )
}
function device(s) {
  const report = D[s.site + '_response']
  const trial = report.trials[s.delay],
    methods = trial.metrics
  const names = {
    passive: 'Passive',
    velocity: 'Velocity feedback',
    zero_future: 'No preview',
    persistence: 'Held forcing',
    local: 'Local forecast',
    array: 'All channels',
  }
  const ratio = 1 - methods.array.rms_m / methods.passive.rms_m
  return box(
    header('Can a device use a short warning?') +
      '<div class="filters">' +
      select(
        'forcing',
        'Forcing',
        [
          ['yura', 'Yura gauges'],
          ['ewdm', 'Spotter buoy'],
        ],
        s.site,
      ) +
      select(
        'delay',
        'Delay',
        report.trials.map((v, i) => [i, fmt(v.delay_s, 1) + ' s']),
        s.delay,
      ) +
      '</div>' +
      '<div class="figures">' +
      metric('Motion reduction', pct(ratio, 2), 'All channels vs passive', true) +
      metric('Positive work', num(methods.array.positive_kj, 'kJ', 1), 'During replay') +
      '</div>' +
      table(
        ['Controller', 'RMS (m)', 'Peak (m)', 'Work (kJ)'],
        Object.entries(names).map(([k, label]) => [
          label,
          fmt(methods[k].rms_m, 3),
          fmt(methods[k].peak_m, 3),
          fmt(methods[k].positive_kj, 1),
        ]),
      ) +
      '<p>RMS measures typical motion. Work counts positive mechanical input only. The force is capped at 60 N and can change by at most 40 N per second.</p>' +
      explain(
        'Which inputs are real?',
        '<p>The forcing comes from measured displacement. The one-tonne oscillator, ten-second natural period and damping ratio of 0.1 are design assumptions. The actuator applies a linear ramp after the indicated delay. The controller sees only the present state and a forecast of six future samples.</p><p>Velocity feedback can perform worse than passive motion under delay. These comparisons are for this linear model alone. The device has no travel stops or hydrodynamic loading model.</p>',
      ),
  )
}
pages.control = (s) => {
  if (s.section === 'failure') return failureScreen(s.replay)
  if (s.section === 'records') return recordScreen()
  if (s.section === 'samples') return sampleScreen()
  if (s.section === 'repair') return repairScreen(s)
  if (s.section === 'survey') {
    surveyScreen(s)
    return
  }
  if (s.section === 'limits') {
    launchScreen(s)
    return
  }
  if (s.section === 'decision') {
    policyScreen(s)
    return
  }
  const study = D.control,
    scenario = study.attempts[s.cap],
    design = study.attempts[study.selected]
  const delays =
    s.mode === 'retimed'
      ? scenario.delays
      : s.mode === 'uniform'
        ? sea.omega.map(() => scenario.budget)
        : sea.omega.map(() => 0)
  const signs = Ocean.signsFor(sea, 0)
  const outcome =
    s.mode === 'retimed'
      ? scenario.outcome
      : s.mode === 'uniform'
        ? scenario.uniform
        : study.before
  const change = 1 - outcome.target / study.before.target
  const field = surfaceBox(s, true)
  const readout = box(
    header('Launch timing', unit('Tank simulation')) +
      select(
        'cap',
        'Maximum shift',
        study.attempts.map((r, i) => [i, fmt(r.budget) + ' s']),
        s.cap,
      ) +
      '<div class="figures">' +
      metric(
        'Target wave',
        num(outcome.target, 'm'),
        change > 1e-7
          ? pct(change, 1) + ' lower'
          : change < -1e-7
            ? pct(-change, 1) + ' higher'
            : 'No change',
        true,
      ) +
      metric('Before', num(study.before.target, 'm'), 'Original') +
      '</div>' +
      '<div class="key">' +
      smallLegend('Selected launch') +
      smallLegend('Original', 1, true) +
      '</div>' +
      plotBox('timing', 'mini') +
      '<small>Elevation in metres · seconds from focus</small>' +
      '<p>Changing the relative timing moves the focus. A common delay moves the clock. Both leave the energy of the incident spectrum unchanged.</p>' +
      line('Nine-point range bound', num(outcome.upper, 'm')),
  )
  const after =
    s.cap === study.selected
      ? study.survey.after
      : Spatial.heights(sea, scenario.delays, study.survey.grid)
  const survey = box(
    header('Where does the risk move?', unit('Retimed · ' + fmt(scenario.budget) + ' s cap')) +
      riskMap(study.survey.grid, study.survey, after) +
      notice(
        'The map compares the optimized launch with the original, whatever is playing above. Sample spacing is 24 m and 0.5 s. It cannot rule out extremes between points.',
      ),
  )
  const proof = box(
    header(
      'A bound for the whole protected square',
      link('control/limits', 'Edit the 48 pairs'),
    ) +
      '<div class="figures">' +
      metric(
        'Continuous range bound',
        num(study.rectangle.upper, 'm', 3),
        '24 m × 24 m over 36 s',
        true,
      ) +
      metric(
        'Nonlinear target wave',
        num(study.nonlinear.height, 'm', 3),
        'Single simulated point',
      ) +
      metric('Tested timing error', num(28, 'ms', 0), 'Per pair · linear model') +
      '</div>' +
      '<p>For the fixed ' +
      fmt(design.budget) +
      ' s design, with up to 28 ms of additional timing error per pair, the checked bound including interpolation rises to ' +
      fmt(Number(Study.checks.range.upper_with_28ms_jitter_m), 4) +
      ' m. The nonlinear calculation checks a single point and cannot extend the guarantee to a real wave tank or the ocean.</p>' +
      explain(
        'What would a physical test require?',
        '<p>At one-hundredth length scale, a 0.25 s timing shift becomes 25 ms under gravity-wave scaling. A calibrated directional wavemaker must reproduce the phase differences. Reflections, directional limits and timing jitter need independent measurement before applying the bound.</p><p>A necessary delay budget for the stronger range constraint exceeds ' +
          fmt(study.minimum_budget_lower, 4) +
          ' s at the reference scale. A separate calculation narrows the limiting cap to within a nanosecond. Open the pair editor to compare the designs. In 96 permutations of its delay settings, the best sampled protected range was ' +
          fmt(Math.min(...study.shuffle)) +
          ' m.</p>',
      ),
  )
  $('content').innerHTML =
    intro(
      'Intervention tests',
      'Can a small timing change prevent a large wave at the target without moving it elsewhere?',
      tabs(
        'retime',
        [
          ['original', 'Original'],
          ['uniform', 'Common delay'],
          ['retimed', 'Retimed'],
        ],
        s.mode,
      ),
    ) +
    split(field, readout) +
    '<div class="filters survey-nav">' +
    link('control/failure', 'Replay a failed intervention') +
    link('control/repair', 'Compare control designs') +
    link('control/samples', 'Check for missed waves') +
    '</div>' +
    box(
      header(
        'What changed outside the square?',
        link('control/survey', 'Compare matched launches'),
      ) +
        '<p>Inspect the same 625 points before and after a command. Check where waves newly exceed a threshold and where they fall below it.</p>',
    ) +
    box(
      header(
        'Can one reading select an intervention?',
        link('control/decision', 'Test the one-bit decision'),
      ) +
        '<p>Measuring a sea once can leave its largest wave uncertain and still tell you how to launch it again. Try the noisy pilot, then switch to nonlinear dynamics to see where the rule fails.</p>',
    ) +
    proof +
    pair(survey, device(s))
  pick('retime', (val) => {
    s.mode = val
    refresh()
  })
  $('cap').onchange = (e) => {
    s.cap = Number(e.target.value)
    s.mode = 'retimed'
    refresh()
  }
  choose('forcing', s, 'site')
  choose('delay', s, 'delay', true)
  const surface = surfaceDriver(s, signs, delays)
  const graphTime = graph(
    'timing',
    [
      { points: Ocean.trace(sea, signs, 0, sea.target, -18, 18, 0.125, delays) },
      { points: Ocean.trace(sea, signs, 0, sea.target, -18, 18), dashed: true },
    ],
    {
      title: 'Selected and original elevations in metres',
      dx: 9,
      seek: (t) => playback?.jump(t, true),
    },
  )
  attachPlayer(s, -48, 18, 0.125, (t, fast) => {
    surface(t, fast)
    graphTime.move(t)
  })
}
