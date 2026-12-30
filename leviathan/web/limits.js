'use strict'
const lawNames = {
  linear: 'Linear',
  nonlinear: 'Third order · 64²',
  mixed: 'Linear + 64²',
  fine: 'Third order · 96²',
  mixed_fine: 'Linear + 96²',
  all: 'All three libraries',
}
const arrangement = {
  probe: 'Fixed probe at 138 m',
  single: 'Best single probe',
  pair: 'Best pair',
  all: 'All 25 probes',
}
const cm = (x) => fmt(100 * x, 2) + ' cm'
const thresholdCm = (x) =>
  x > 0 ? 'Below ' + fmt(Math.floor(10000 * x) / 100, 2) + ' cm' : 'No positive margin'
const costRule = (x) => (x === null ? 'Impossible' : x.length + ' at ' + x.join(', ') + ' m')
function geometryData() {
  return { ...D.catalogue?.geometry, ...D.resolution?.geometry }
}
function limitScreen(s) {
  const libraries = geometryData()
  if (!libraries[s.law]) s.law = Object.keys(libraries)[0]
  const g = libraries[s.law]
  const row = g.locations[s.position],
    b = g.budget
  const r = row.curve[s.allowance],
    choice = b.layouts[s.network]
  const first = choice.first[s.allowance]
  const rMax = 100 * Math.max(0.01, r.radius, ...g.locations.map((v) => v.radius))
  const grid = box(
    header('Which location separates the outcomes?', unit('Single instrument')) +
      '<div class="key">' +
      smallLegend('Open error radius') +
      smallLegend('Selected error', 1, true) +
      '</div>' +
      plotBox('marginPlot') +
      '<div class="hint"><span>Position from line in m</span><span>Maximum error in cm</span></div>' +
      '<label for="sensorPos" class="control-label">Selected offset<output id="sensorPosText">' +
      row.offset +
      ' m</output></label>' +
      '<input id="sensorPos" aria-label="Sensor offset in metres" type="range" value="' +
      row.offset +
      '" min="0" max="144" step="6">' +
      '<div class="row"><small>0 m</small>' +
      labelButton(
        'bestSensor',
        'Best single · ' + g.max_margin_offset + ' m',
        null,
        'text-action',
      ) +
      '<small>144 m</small></div>' +
      '<p>Each position provides 46 one-second readings. The curve shows half the smallest separation between a dangerous and a quieter history. The selected error must stay strictly below the curve for full separation.</p>',
  )
  const risk = box(
    header('What is knowable?', unit('Selected offset')) +
      '<div id="decisionStats" aria-live="polite"></div>' +
      explain(
        'What do these limits mean?',
        '<p>A world is a simulated phase assignment under a specified equation. Two worlds with different outcomes conflict when their readings can be made identical by errors of the selected size. At least one world in each such pair must lose its guarantee.</p><p>Disjoint conflicting pairs give a lower bound. An equally small set of worlds meeting every conflict makes that bound attainable. A world without a guarantee can still be classified correctly on a particular reading. False calls count vulnerable quiet worlds, regardless of how many readings within their uncertainty boxes would cause an alarm.</p>',
      ),
  )
  const start = first === null ? 'Inconclusive' : -18 - first + ' s'
  const lead = box(
    header('How early could we know?', unit('Selected network')) +
      select('network', 'Layout', Object.entries(arrangement), s.network) +
      '<div class="figures">' +
      metric('Lead to verification window', start, 'All listed worlds', true) +
      metric('Open error radius', cm(choice.radius), 'All readings') +
      '</div>' +
      plotBox('arrivalPlot') +
      '<div class="hint"><span>Seconds from designed focus</span><span>Open error radius in cm</span></div>' +
      '<p>The first reading is at −75 s. Verification begins at −18 s. ' +
      (first == null
        ? 'This network never resolves all possible outcomes at the selected error.'
        : 'The prefix ending at ' + first + ' s separates all listed outcomes.') +
      '</p>' +
      line(
        'Network offsets',
        choice.sensors.length === 25 ? '0 to 144 m' : choice.sensors.join(', ') + ' m',
      ),
  )
  const prices = box(
    header('What is the smallest network?') +
      metric(
        'At ' + cm(r.radius) + ' error per reading',
        costRule(b.minimum[s.allowance]),
        'Every listed outcome · known datum',
      ) +
      '<div class="line-top">' +
      line('Best single location', g.max_margin_offset + ' m') +
      line('Best single radius', cm(g.max_margin)) +
      line('Best pair radius', cm(b.layouts.pair.radius)) +
      line('All probes together', cm(b.layouts.all.radius)) +
      line('138 m · unknown level', cm(g.unknown_bias_138.radius)) +
      '</div>' +
      '<p>With an unknown level, each history may contain an arbitrary constant height offset. Subtracting it can hide an otherwise useful difference.</p>' +
      explain(
        'Why a finite minimum exists',
        '<p>Every opposite pair needs at least one sensor whose histories differ by more than twice the error bound. A search over those requirements finds a smallest set. If even one pair cannot be separated at any station, the answer is impossible.</p>' +
          table(
            ['Error', 'Minimum instrument set'],
            b.radii.map((v, i) => [cm(v), costRule(b.minimum[i])]),
          ),
      ) +
      notice(
        'All results depend on the listed worlds, known mode amplitudes and exact clocks. This is a model experiment.',
      ),
  )
  $('content').innerHTML =
    intro(
      'Sensor laboratory',
      'How much information is missing, even for the best possible rule?',
      sensorNav(s),
    ) +
    '<div class="filters filterline">' +
    select(
      'library',
      'Possible dynamics',
      Object.keys(lawNames)
        .filter((k) => libraries[k])
        .map((k) => [k, lawNames[k]]),
      s.law,
    ) +
    select(
      'uncertainty',
      'Bounded error',
      b.radii.map((d, i) => [i, cm(d)]),
      s.allowance,
    ) +
    '</div>' +
    split(grid, risk) +
    pair(lead, prices) +
    box(
      header(
        'Where these limits come from',
        link('sensors/stress', 'Test the linear prediction'),
      ) +
        '<p>The 1,024 phase assignments use identical directional amplitudes. The outcome is a complete 8 m wave within 18 seconds of the focus. Combining models stacks one library for each possible evolution. Locations vary in 6 m steps at 96 m upstream. The pair and single-probe choices maximize the full-history separation. Ties use the first grid choice.</p>' +
        '<p>When the governing law changes, identical initial fields may have different futures. Estimating the law can take longer than identifying the initial phases.</p>',
    )
  choose('library', s, 'law')
  choose('uncertainty', s, 'allowance', true)
  choose('network', s, 'network')
  const scan = graph(
    'marginPlot',
    [
      { points: g.locations.map((v) => [v.offset, v.radius * 100]), dots: true },
      {
        points: [
          [0, 100 * r.radius],
          [144, 100 * r.radius],
        ],
        dashed: true,
      },
    ],
    {
      x: [0, 144],
      y: [0, rMax * 1.17],
      positive: true,
      dx: $('marginPlot').clientWidth < 470 ? 36 : 24,
      title: 'Error radius in centimetres at each candidate single probe',
      seek: (v) => setProbe(Math.round(v / 6)),
    },
  )
  function setProbe(j) {
    s.position = j
    const pos = g.locations[j],
      trial = pos.curve[s.allowance]
    scan.move(pos.offset)
    $('sensorPos').value = pos.offset
    put('sensorPosText', pos.offset + ' m')
    $('decisionStats').innerHTML =
      metric(
        'Guaranteed hits without false calls',
        count(trial.zero_false) + ' / ' + count(pos.positive),
        'Of all qualifying worlds',
        true,
      ) +
      '<div class="line-top">' +
      line('With one exposed quiet world', count(trial.one_false)) +
      line(
        'Worlds without a guarantee',
        count(trial.min_errors) + ' of ' + count(pos.positive + pos.negative),
      ) +
      line('Conflicting pairs', count(trial.conflicts)) +
      line('Full separation', thresholdCm(pos.radius)) +
      '</div>' +
      '<p>' +
      (trial.min_errors
        ? 'No decision rule can guarantee every outcome. The counts describe a worst case for each world.'
        : 'All opposite histories remain disjoint under this bound.') +
      '</p>'
  }
  $('sensorPos').oninput = (e) => setProbe(+e.target.value / 6)
  $('bestSensor').onclick = () => setProbe(g.max_margin_offset / 6)
  watch(() => setProbe(s.position))
  graph(
    'arrivalPlot',
    [
      {
        points: zipSeries(
          b.times,
          choice.curve.map((x) => 100 * x),
        ),
      },
      {
        points: [
          [-75, 100 * r.radius],
          [-30, 100 * r.radius],
        ],
        dashed: true,
      },
    ],
    {
      title: 'Error tolerance as each new measurement arrives',
      positive: true,
      x: [-75, -30],
      xTicks: [-75, -60, -45, -30],
    },
  )
}
function scatter(lin, values) {
  const width = Math.max(240, $('censusPlot').clientWidth || 600),
    height = 275
  const end = Math.max(10, Math.ceil(Math.max(...lin, ...values))),
    x = (t) => 28 + ((width - 47) * t) / end,
    y = (t) => height - 30 - ((height - 42) * t) / end
  const label = [0, 2, 4, 6, 8, end]
  let drawing = ''
  for (const t of label) {
    const clr = t === 8 ? '#888a90' : '#303139'
    drawing +=
      '<path stroke="' +
      clr +
      '" fill="none" d="M' +
      x(t) +
      ' 12V' +
      y(0) +
      ' M28 ' +
      y(t) +
      'H' +
      x(end) +
      '"/>' +
      '<text x="' +
      x(t) +
      '" y="' +
      (height - 10) +
      '" text-anchor="middle">' +
      t +
      '</text>' +
      '<text x="17" y="' +
      (y(t) + 4) +
      '" text-anchor="end">' +
      t +
      '</text>'
  }
  drawing +=
    '<path d="M28 ' + y(0) + 'L' + x(end) + ' 12" stroke="#f8f9f9" stroke-dasharray="3 5"/>'
  const cases = lin.map((v, i) => [v, values[i], i, v >= 8 !== values[i] >= 8])
  for (const [a, b, i, flip] of cases.sort((a, b) => Number(a[3]) - Number(b[3]))) {
    drawing +=
      '<circle fill="' +
      (flip ? '#ffae9d' : '#7ce6d7') +
      '" opacity="' +
      (flip ? 1 : 0.48) +
      '" r="' +
      (flip ? 3.3 : 2.1) +
      '" cx="' +
      x(a) +
      '" cy="' +
      y(b) +
      '"><title>Case ' +
      i +
      ' · ' +
      fmt(a, 3) +
      ' → ' +
      fmt(b, 3) +
      ' m</title></circle>'
  }
  $('censusPlot').innerHTML =
    '<svg width="100%" height="' +
    height +
    '" viewBox="0 0 ' +
    width +
    ' ' +
    height +
    '" role="img" aria-label="Wave height in the linear model against height in the nonlinear solver. Changed event labels are larger dots."><g font-size="11.5" fill="#b4b5bc">' +
    drawing +
    '</g></svg>'
}
function pilot() {
  return box(
    header('The probe when the physics changes', link('ocean', 'Return to the sea')) +
      table(
        ['Reference sea', 'Largest change', 'RMS change', 'Nearest linear case'],
        D.challenge.tests.map((r, j) => [
          'Sea ' + (j ? 'B' : 'A'),
          cm(r.max_error),
          cm(r.rms_error),
          '#' + r.nearest,
        ]),
      ) +
      '<p>The two original examples still find their nearest grouped histories. Both exceed the 1.5 cm error in the exact discrete proof. This third-order evolution starts at −75 s. The separate comparison in the wave lab starts at −48 s.</p>',
  )
}
function stressScreen(s) {
  const title = intro(
    'Sensor laboratory',
    'Can a linear wave library recognize a sea evolving under nonlinear dynamics?',
    sensorNav(s),
  )
  if (!D.catalogue?.words) {
    $('content').innerHTML = title + pilot()
    return
  }
  const grids = [
    ['catalogue', '64² · 0.25 s'],
    ['resolution', '96² · 0.125 s'],
  ].filter(([key]) => D[key])
  if (!D[s.grid]) s.grid = 'catalogue'
  const lib = D[s.grid],
    cases = lib.examples
  s.example = Math.min(s.example, cases.length - 1)
  const lin = D.catalogue.linear,
    values = lib.height ?? lib.nonlinear,
    m = lib.confusion
  const mismatch = s.grid === 'catalogue' ? lib.changed : lib.changed_from_linear.length
  const chart = box(
    header('Highest complete wave in metres', unit('All 1,024 configurations')) +
      '<div class="key">' +
      smallLegend('Same outcome') +
      '<span class="legend"><i style="border-color:#ffae9d"></i>Changed outcome</span>' +
      smallLegend('Equal heights', 1, true) +
      '</div>' +
      '<div id="censusPlot"></div><div class="hint"><span>Horizontal · linear</span><span>Vertical · third order</span></div>' +
      '<p>The grid lines at 8 m separate the two outcomes. ' +
      count(mismatch) +
      ' configurations change sides under the different model. A dot represents one assignment of the ten phase signs.</p>',
  )
  const result = box(
    header('Predicting the changed sea') +
      metric(
        'Detected',
        count(m.hits) + ' / ' + count(m.positive),
        'Finite catalogue · 138 m probe',
        true,
      ) +
      line('False positives', count(m.false)) +
      line('Missed', count(m.misses)) +
      line('Exact assignment', count(lib.exact) + ' / ' + count(lib.words)) +
      line('Ambiguous reflected pairs', count(lib.line.discordant)) +
      '<p>Match the nearest linear history before inspecting the outcome. Even identifying the right phase may give the wrong label.</p>' +
      notice(
        'The library was designed to include a focus. Its proportions cannot estimate the real-world rate.',
      ),
  )
  const chosen = cases[s.example],
    i = chosen.word,
    matched = chosen.matched ?? lib.matched[i]
  const example = box(
    header(
      'Inspect an assignment',
      select(
        'word',
        'Case',
        cases.map((v, j) => [j, '#' + v.word]),
        s.example,
      ),
    ) +
      '<div class="key">' +
      smallLegend('Observed in simulation') +
      smallLegend('Linear · true signs', 1, true) +
      '</div>' +
      plotBox('matchPlot') +
      '<div class="hint"><span>Probe elevation in metres</span><span>Seconds before focus</span></div>' +
      line('Nearest linear history', '#' + matched) +
      line('Largest pointwise residual', cm(lib.residual[i])) +
      line('Predicted wave', num(lin[matched], 'm', 3)) +
      line('Simulated wave', num(values[i], 'm', 3)) +
      '<p>The selector includes the reference pair and selected diagnostic cases. All cases enter the comparison above.</p>',
  )
  const ref = D.resolution
  const repeat = box(
    header('Is the grid fine enough?') +
      line('Largest energy drift', pct(lib.max_abs_energy_drift, 5)) +
      line('Largest sampled slope', fmt(lib.max_sampled_slope, 3)) +
      line('Within 10 cm of threshold', count(lib.near_threshold)) +
      line('Sampling-only changes', count(lib.sampling_changes)) +
      (ref
        ? '<div class="line-top">' +
          line('64² to 96² · label changes', count(ref.changed_indices.length)) +
          line('Root mean square height change', num(ref.rmse, 'm', 3)) +
          line('Largest height change', num(ref.max_difference, 'm', 3)) +
          line(
            '96² to 144² · selected changes',
            ref.third_grid.changed + ' / ' + ref.third_grid.words.flat().length,
          ) +
          '</div>'
        : '') +
      '<p>The full comparison changes both step and grid. The third resolution checks a targeted subset. None estimates error from missing wave breaking, wind or higher orders.</p>' +
      link('sensors/limits', 'Measure separation'),
  )
  $('content').innerHTML =
    title +
    '<div class="filters filterline">' +
    select('resolution', 'Grid and time step', grids, s.grid) +
    '</div>' +
    split(chart, result) +
    pair(example, repeat) +
    pilot()
  choose('resolution', s, 'grid', false, () => {
    s.example = 0
    refresh()
  })
  choose('word', s, 'example', true)
  watch(() => scatter(lin, values))
  graph(
    'matchPlot',
    [
      { points: zipSeries(D.challenge.readings, chosen.probe ?? chosen.nonlinear_probe) },
      { points: zipSeries(D.challenge.readings, chosen.linear_probe), dashed: true },
    ],
    {
      title: 'Probe histories, metres vs seconds relative to focus',
      x: [-75, -30],
      xTicks: [-75, -60, -45, -30],
    },
  )
}
