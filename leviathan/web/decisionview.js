'use strict'
const Pilot = (() => {
  function command(reading, rule) {
    const index = rule.cuts_m.findIndex((q) => reading <= Number(q))
    return rule.choose[index < 0 ? rule.choose.length - 1 : index]
  }
  function attainable(value, error, rule) {
    const ends = [-Infinity, ...rule.cuts_m.map(Number), Infinity]
    return rule.choose.filter(
      (name, i) => ends[i] <= value + error && ends[i + 1] >= value - error,
    )
  }
  return { command, attainable }
})()
if (typeof module !== 'undefined') module.exports = Pilot
function policyScreen(s) {
  const certificate = Study.checks.decision,
    plan = Study.checks.schedules,
    data = Study.checks.policy
  const rule = plan.rules[s.capMs],
    proof = certificate.rules[s.capMs]
  const actions = plan.commands
  const tr = data.pilots[s.capMs].linear,
    caseId = s.world
  const signs = Ocean.signsFor(sea, caseId)
  const err = Number(rule.uncertainty_m),
    observed = tr.readings[caseId]
  const original = Ocean.trace(sea, signs, 0, sea.target, -18, 18)
  const size = Ocean.largest(original).height
  const display = box(
    header('A measurement from the first launch', unit('Linear model')) +
      '<div class="filters">' +
      select(
        'programBudget',
        'Timing cap',
        [
          [260, '260 ms · two choices'],
          [250, '250 ms · three choices'],
        ],
        s.capMs,
      ) +
      select(
        'pilotCase',
        'Example',
        [
          [0, '#0 · focus'],
          [778, '#778 · similar reading'],
          [24, '#24 · conflict'],
          [517, '#517 · conflict'],
          [40, '#40 · near limit'],
          [1023, '#1023 · reflection'],
        ],
        caseId,
      ) +
      '</div>' +
      '<div class="figures">' +
      metric(
        'Pilot reading',
        '<span id="measured"></span> ' + unit('m'),
        'At (' + rule.pilot.slice(0, 2).join(', ') + ') m and ' + rule.pilot[2] + ' s',
        true,
      ) +
      metric('Use schedule', '<span id="commandName"></span>', 'For a repeated launch') +
      '</div>' +
      '<label class="control-label" for="readError">Measurement error<output id="errorAmount"></output></label>' +
      '<input id="readError" type="range" min="' +
      -err * 1000 +
      '" max="' +
      err * 1000 +
      '" value="0" step="0.1">' +
      '<div class="hint"><span>−' +
      count(err * 100) +
      ' cm</span><span>+' +
      count(err * 100) +
      ' cm</span></div>' +
      '<div class="row">' +
      labelButton('truthful', 'Zero error', null, 'text-action') +
      (s.capMs === 260 && [0, 778].includes(caseId)
        ? labelButton('sharedPilot', 'Use shared reading', null)
        : '') +
      '</div>' +
      '<div class="line-top">' +
      line(
        'Selection rule',
        s.capMs === 260 ? 'B up to −2.725 m, then A' : 'D up to 1.475 m, C to 2.296 m, then B',
      ) +
      line('Compatible seas', '<span id="compatible"></span>') +
      line('With an unmodified 8 m wave', '<span id="likely"></span>') +
      '</div>' +
      '<p>Counts include every catalogue member within the instrument error tolerance. They are possibilities, without probability weights.</p>',
  )
  const after = box(
    header('At the target on the second launch', unit('Linear · sampled')) +
      '<div class="key">' +
      smallLegend('Chosen schedule') +
      smallLegend('Unmodified', 1, true) +
      '</div>' +
      plotBox('outcomeCurve') +
      '<div class="hint"><span>Seconds from focus</span><span>Elevation (m)</span></div>' +
      '<div class="figures">' +
      metric('Unmodified wave', num(size, 'm', 3), 'Target · before') +
      metric('Changed wave', '<span id="changedHeight"></span> ' + unit('m'), 'Target · after') +
      '</div>' +
      line('Largest sampled range in square', '<span id="sampleRange"></span>') +
      line('Bound over all compatible launches', num(Number(proof.upper_m), 'm', 6)) +
      '<p>Every reading within the selected tolerance leads to a checked schedule. The range is the full swing between any two times at the same location.</p>' +
      notice(
        'A pilot launch is measured first. The second launch repeats the same hidden phases with selected delays. The model cannot alter an incoming ocean wave.',
      ),
  )
  const statement = box(
    header('A decision without a reliable forecast', unit('260 ms design')) +
      table(
        ['Unmodified sea', 'Pilot (m)', 'Wave (m)'],
        certificate.ambiguous.map((r) => [
          '#' + r.word,
          fmt((+r.pilot_m[0] + +r.pilot_m[1]) / 2, 5),
          fmt((+r.height_m[0] + +r.height_m[1]) / 2, 3),
        ]),
      ) +
      '<p>With just 5 mm of possible error these two readings can both be −2.335 m. The target wave exceeds 8 m in one sea and stays below 5 m in the other. No classifier using this reading alone can always be correct.</p>' +
      '<p>The same reading selects schedule A for both. In this model a single threshold allows two schedules to cover all grouped seas, even at 39 cm of pilot error.</p>' +
      '<div class="filters">' +
      labelButton('firstConflict', 'Try #0', null, 'outline') +
      labelButton('secondConflict', 'Try #778', null, 'outline') +
      '</div>',
  )
  const math = box(
    header('Why the reading matters') +
      metric(
        'One schedule for every sea',
        '≥ ' + num(Number(certificate.floor_m_at_260ms), 'm', 6),
        'Unavoidable range at a 260 ms cap',
      ) +
      '<p>No fixed set of delays can keep the full range below 8 m in both #24 and #517. The certificate lower-bounds a weighted average of two particular differences for every allowed launch.</p>' +
      table(
        ['Cap', 'Schedules', 'Pilot error', 'Range bound'],
        [260, 250].map((cap) => [
          cap + ' ms',
          plan.rules[cap].choose.length,
          fmt(Number(plan.rules[cap].uncertainty_m) * 100, 0) + ' cm',
          fmt(+certificate.rules[cap].upper_m, 6) + ' m',
        ]),
      ) +
      '<p>The two schedules suffice at 260 ms. The three at 250 ms may not be minimal. The guarantee covers 24 m × 24 m and 36 seconds in the linear model. All 48 phases are tied in ten groups.</p>' +
      explain(
        'When the grouping is removed',
        '<p>With 48 independent signs one explicit sea leaves at least ' +
          fmt(Number(certificate.independent_floor_m), 4) +
          ' m of range even if its signs are fully known. The actuator cap itself then prevents universal control.</p>',
      ),
  )
  const originalRule = data.pilots['260']
  const stressed = box(
    header('Change the dynamics of the pilot', unit('260 ms · third order')) +
      table(
        ['Pilot model', 'Changed choices', 'New choices', 'Either action'],
        [
          ['coarse', '64 × 64'],
          ['fine', '96 × 96'],
        ].map(([k, label]) => {
          const run = originalRule[k]
          return [label, run.changed, run.new, run.ambiguous]
        }),
      ) +
      '<p>Each count is over 1,024 worlds with the same 39 cm observation tolerance. The fine pilot brings in a previously unreachable choice for ' +
      originalRule.fine.new +
      ' worlds. A nonlinear change in the reading can invalidate a linear rule before the second launch even starts.</p>' +
      link('sensors/stress', 'Compare the untreated seas'),
  )
  const trials = data.runs
  const fine = data.refined
  const best = trials
    .slice()
    .sort((a, b) => b.inner - a.inner)
    .slice(0, 4)
  const opposing = box(
    header('Repeat both launches', unit('Selected cubic runs')) +
      table(
        ['World · command', '96² range', '144² check'],
        best.map((row) => {
          const test = fine.find((r) => r.word === row.word && r.command === row.command)
          return [
            '#' + row.word + ' · ' + row.command,
            fmt(row.inner, 3) + ' m',
            test ? fmt(test.inner, 3) + ' m' : '—',
          ]
        }),
      ) +
      line(
        'Square ranges reaching 8 m',
        trials.filter((r) => r.inner >= 8).length + ' / ' + trials.length,
      ) +
      line(
        'Wider surveys reaching an 8 m wave',
        trials.filter((r) => r.wider >= 8).length + ' / ' + trials.length,
      ) +
      '<p>The table shows the four highest sampled ranges in a targeted challenge. All reachable schedules were tested for ' +
      data.selected.length +
      ' chosen worlds. No frequency estimate for real seas follows.</p>',
  )
  $('content').innerHTML =
    intro(
      'One reading, two launches',
      'Can an instrument tell us what to do while leaving the outcome uncertain?',
      link('design', 'Design a better measurement'),
    ) +
    pair(display, after) +
    pair(statement, math) +
    pair(stressed, opposing)
  choose('programBudget', s, 'capMs', true, () => {
    s.readError = 0
    refresh()
  })
  choose('pilotCase', s, 'world', true, () => {
    s.readError = 0
    refresh()
  })
  let previous = '',
    series = []
  function draw() {
    Plot.draw('outcomeCurve', [{ points: series }, { points: original, dashed: true }], {
      title: 'Unchanged and controlled target elevation',
      x: [-18, 18],
      dx: 9,
    })
  }
  function update() {
    const reading = observed + s.readError / 1000
    const action = Pilot.command(reading, rule)
    const plausible = tr.readings.flatMap((v, i) =>
      Math.abs(v - reading) <= err + 1e-12 ? [i] : [],
    )
    put('errorAmount', signed(s.readError, 3) + ' mm')
    put('measured', signed(reading, 4))
    put('commandName', action)
    put('compatible', count(plausible.length))
    put('likely', count(plausible.filter((i) => D.twins.catalogue.ratios[i] >= 2).length))
    if (previous !== action) {
      series = Ocean.trace(sea, signs, 0, sea.target, -18, 18, 0.125, actions[action].map(Number))
      put('changedHeight', fmt(Ocean.largest(series).height, 3))
      put('sampleRange', fmt(data.sampled[action][caseId], 4) + ' m')
      previous = action
      draw()
    }
  }
  function useShared(i) {
    s.capMs = 260
    s.world = i
    s.readError = 1000 * (-2.335 - originalRule.linear.readings[i])
    refresh()
  }
  $('firstConflict').onclick = () => useShared(0)
  $('secondConflict').onclick = () => useShared(778)
  $('readError').oninput = (e) => {
    s.readError = Number(e.target.value)
    update()
  }
  $('readError').value = s.readError
  $('truthful').onclick = () => {
    s.readError = 0
    $('readError').value = 0
    update()
  }
  if ($('sharedPilot')) $('sharedPilot').onclick = () => useShared(caseId)
  update()
  afterResize.push(draw)
}
