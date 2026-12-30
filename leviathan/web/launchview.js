'use strict'
const scheduleLabels = {
  original: 'Original',
  sparse: 'Fewest pairs',
  dense: 'Smallest cap¹',
  margin: 'Wide margin',
}
function launchScreen(s) {
  const d = D.launch,
    cap = Study.checks.launch,
    name = s.program,
    plan = d.commands[name],
    grid = s.grid
  const before = d.runs['original-' + grid],
    result = d.runs[name + '-' + grid]
  const delays = s.timing ? [...s.timing] : [...plan]
  const sample = LaunchModel.prepare(sea, d.patch_m, Ocean)
  const ref = sample(d.commands.original)
  const setup = box(
    header('Edit a launch', unit('Linear calculation')) +
      '<div class="filters">' +
      select('program', 'Starting schedule', Object.entries(scheduleLabels), name) +
      labelButton('restoreTiming', 'Restore', null, 'text-action') +
      '</div>' +
      '<div id="commands" class="commands" aria-label="Timing adjustments for the 48 mode pairs">' +
      plan.map((_, i) => '<button data-mode="' + i + '"><i></i></button>').join('') +
      '</div>' +
      '<div class="hint"><span>Advance −250 ms</span><span>Click a pair</span><span>Delay +250 ms</span></div>' +
      '<div class="filters">' +
      select(
        'modeNumber',
        'Pair',
        plan.map((_, i) => [i, i + 1 + ' · (' + sea.nx[i] + ', ±' + sea.ny[i] + ')']),
        s.pair,
      ) +
      labelButton('zeroPair', 'Zero this pair', null, 'text-action') +
      '</div>' +
      '<label class="control-label" for="editTime">Shift both components<output id="editValue"></output></label>' +
      '<input id="editTime" type="range" min="-250" max="250" step="0.001" value="0">' +
      line('Pairs changed', '<span id="usedCount"></span>') +
      line('Largest shift', '<span id="usedShift"></span>') +
      '<p>Each pair has the same longitudinal index and opposite transverse indices. The bars point up for delays and down for advances. Editing a shift leaves both incident amplitudes fixed.</p>' +
      labelButton('downloadTiming', 'Save commands', null),
  )
  const response = box(
    header('At the target', unit('Linear · 36 seconds')) +
      '<div class="key">' +
      smallLegend('Your schedule') +
      smallLegend('Original', 1, true) +
      '</div>' +
      plotBox('launchTarget') +
      '<div class="hint"><span>Seconds from focus</span><span>Elevation (m)</span></div>' +
      '<div class="metric-pair">' +
      metric('Target wave', '<span id="localWave"></span> ' + unit('m'), 'Complete wave', true) +
      metric(
        'Square range',
        '<span id="sampledRange"></span> ' + unit('m'),
        'Largest sampled swing',
      ) +
      '</div>' +
      '<div id="certStatus" aria-live="polite"></div>' +
      '<p>A 13 × 13 grid covers the 24 m square at 2 m intervals. The range compares the highest and lowest levels at a single location across all 289 times. These may come from different waves.</p>',
  )
  const math = box(
    header('How little can change?', unit('Exact model bounds')) +
      '<div class="figures">' +
      metric(
        'When capped at 250 ms',
        count(cap.min_changed_pairs_at_250ms) + ' / 48',
        'Minimum pairs changed',
        true,
      ) +
      metric(
        'With all 48 available',
        fmt(Number(cap.timing_upper_s) * 1000, 6) + ' ' + unit('ms'),
        'Feasible cap',
      ) +
      '</div>' +
      line('Range floor with 27 pairs', num(Number(cap.floor_m_with_at_most_27), 'm', 6)) +
      line('Infeasible cap for all 48', num(Number(cap.timing_lower_s) * 1000, 'ms', 6)) +
      '<p>¹ The smallest feasible cap is approached from above. Its infimum lies strictly between the two values, a gap of one nanosecond in the equations. This precision has no physical interpretation.</p>' +
      explain(
        'How can an impossibility be checked?',
        '<p>A maximum must exceed or equal any weighted average of particular differences. For a well-chosen average, each pair contributes independently. Even taking the 27 best improvements in that average leaves too much range. The cap proof splits the commands into two cases according to the sign of pair 22.</p><p>For the upper bounds, the checker subdivides spatial cells and time intervals until interpolation and rounding allowances also fit below 8 m.</p>',
      ),
  )
  const trials = box(
    header(
      'Change the physics',
      select(
        'launchGrid',
        'Cubic grid',
        [
          [144, '144 × 144'],
          [96, '96 × 96'],
        ],
        grid,
      ),
    ) +
      '<p>The simulation starts 75 seconds before focus. All four rows use saved schedules, unchanged. Each column reports a maximum in metres.</p>' +
      table(
        ['Launch', 'Target wave', 'Square range', 'Wide wave'],
        Object.entries(scheduleLabels).map(([k, label]) => {
          const row = d.runs[k + '-' + grid]
          return [
            k === name ? '<b>' + label + '</b>' : label,
            fmt(row.target.wave, 3),
            fmt(row.patch.range.max, 3),
            fmt(row.wide.wave.max, 3),
          ]
        }),
      ) +
      '<p>The fewest-pairs launch leaves waves over 8 m at two survey points outside the square. Both points already exceeded 8 m in the original simulation. No nonlinear guarantee follows from these samples.</p>',
  )
  const wide = box(
    header('Beyond the square', unit('Cubic · ' + grid + '²')) +
      (name === 'original'
        ? '<p>Select a different starting schedule to see its effect on the 625 survey points.</p>'
        : riskMap(d.wide_m, { before: before.wide.wave.values }, result.wide.wave.values)) +
      line(
        'At least 8 m after launch',
        result.wide.wave.exceeding + ' / ' + result.wide.wave.count,
      ) +
      '<p>Complete waves on a grid sampled every 24 m and 0.125 s during the same 36 seconds. Smaller or later features can escape detection.</p>',
  )
  const target = box(
    header('What changes at the center?', unit('Cubic · ' + grid + '²')) +
      '<div class="key">' +
      smallLegend(scheduleLabels[name]) +
      smallLegend('Original', 1, true) +
      '</div>' +
      plotBox('cubicTarget') +
      '<div class="hint"><span>Seconds from focus</span><span>Elevation (m)</span></div>' +
      line('Target wave', num(result.target.wave, 'm', 3)) +
      line(
        'Square points with range ≥ 8 m',
        result.patch.range.exceeding + ' / ' + result.patch.range.count,
      ) +
      line(
        'Square points with wave ≥ 8 m',
        result.patch.wave.exceeding + ' / ' + result.patch.wave.count,
      ) +
      '<p>Norms, sensor spacing and the launch time are fixed for this comparison. Breaking, wind and real paddle constraints are absent.</p>',
  )
  $('content').innerHTML =
    intro(
      'Launch limits',
      'How many pairs have to move to keep the entire square below a range of 8 m?',
      link('control', 'Back to tank'),
    ) +
    pair(setup, response) +
    math +
    '<div id="certifiedRuns">' +
    trials +
    pair(wide, target) +
    '</div>'
  const buttons = [...$('commands').querySelectorAll('button')]
  function selectPair(v) {
    s.pair = v
    document.querySelectorAll('#modeNumber option').forEach((opt, i) => {
      opt.selected = i === v
    })
    buttons.forEach((btn, i) => btn.setAttribute('aria-pressed', String(i === v)))
    $('editTime').value = String(1000 * delays[v])
    put('editValue', signed(1000 * delays[v], 6) + ' ms')
  }
  let test
  function plot() {
    Plot.draw('launchTarget', [{ points: test.trace }, { points: ref.trace, dashed: true }], {
      title: 'Linear elevation at the target in metres',
      dx: 9,
      x: [-18, 18],
    })
  }
  function update() {
    const edited = plan.some((v, i) => v !== delays[i])
    s.timing = edited ? delays.slice() : null
    buttons.forEach((btn, i) => {
      const value = delays[i] * 1000,
        b = btn.firstChild
      const msg = 'Pair ' + (i + 1) + ', ' + signed(value, 6) + ' ms'
      btn.setAttribute('aria-label', msg)
      btn.title = msg
      b.style.height = Math.max(0.6, Math.abs(value) * 0.18) + '%'
      b.style.top = 50 - Math.max(0, value) * 0.18 + '%'
    })
    selectPair(s.pair)
    test = sample(delays)
    put('usedCount', delays.filter((x) => x !== 0).length + ' / ' + delays.length)
    put('usedShift', fmt(1000 * Math.max(...delays.map(Math.abs)), 6) + ' ms')
    put('localWave', fmt(test.wave, 4))
    put('sampledRange', fmt(test.worst, 4))
    $('certifiedRuns').hidden = edited
    const exact =
      name === 'margin' ? Study.checks.range.continuous_upper_m_at_250ms : cap[name]?.upper_m
    $('certStatus').innerHTML = edited
      ? notice(
          'Edited schedule. Only linear samples are available. Restore the saved launch to see its bounds and nonlinear results.',
        )
      : name === 'original'
        ? notice('The unmodified launch exceeds 8 m even at the target.')
        : notice(
            'Saved launch. Checked continuous range below ' +
              fmt(Number(exact), name === 'dense' ? 9 : name === 'margin' ? 8 : 6) +
              ' m in this linear model.',
          )
    plot()
    drawCubic()
  }
  buttons.forEach((b, i) => (b.onclick = () => selectPair(i)))
  $('modeNumber').onchange = (e) => selectPair(+e.target.value)
  $('program').onchange = (e) => {
    s.program = e.target.value
    s.timing = null
    refresh()
  }
  choose('launchGrid', s, 'grid', true)
  $('editTime').oninput = (e) => {
    delays[s.pair] = Number(e.target.value) / 1000
    update()
  }
  $('zeroPair').onclick = () => {
    delays[s.pair] = 0
    update()
  }
  $('restoreTiming').onclick = () => {
    s.timing = null
    refresh()
  }
  $('downloadTiming').onclick = () =>
    saveText(
      'leviathan-launch.json',
      JSON.stringify(
        {
          source: Study.checks.launch.source_sha256,
          base: name,
          seconds: delays,
          edited: !!s.timing,
          model: 'linear',
          usage: 'Numerical experiment only',
        },
        null,
        2,
      ),
    )
  const traces = [result, before].map((row, i) => ({
    points: row.target.trace.map((z, k) => [-18 + k * d.step, z]),
    dashed: i === 1,
  }))
  function drawCubic() {
    if (!$('certifiedRuns').hidden)
      Plot.draw('cubicTarget', traces, {
        title: 'Nonlinear target elevation',
        dx: 9,
        x: [-18, 18],
      })
  }
  update()
  afterResize.push(plot, drawCubic)
}
