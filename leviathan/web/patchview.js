'use strict'

// A row-major map of 625 point measurements. Cells do not interpolate.
function patchMap(c, state) {
  const study = c.followup.patch
  const host = $('patchExperiment')
  const options = {
    coarse: ['96 · 8 Hz', 0],
    fine: ['144 · 8 Hz', 3],
    refined: ['192 · 8 Hz', 6],
    step: ['192 · 16 Hz, alternate samples', 9],
    dense: ['192 · full 16 Hz', 9],
  }
  const command = (key) => (key === 'A1' ? 1 : 2)
  const site = (i) => [156 + (i % 25), Math.floor(i / 25) - 84]
  const where = (i) => site(i).join(', ') + ' m'
  const focus = labelButton('patchHigh', 'Largest wave', 'target')
  host.innerHTML =
    box(
      header('A failure between survey points', unit('State 112 · model tank')) +
        '<p>The closest call for A2 was in state 112. The original survey point stayed below 8 m, even on the finest grid. Choose Largest wave to see what happened metres away.</p>' +
        '<div class="filters">' +
        select(
          'patchGrid',
          'Grid and sampling',
          Object.entries(options).map(([v, [label]]) => [v, label]),
          state.view,
        ) +
        select(
          'patchKey',
          'Command',
          [
            ['A2', 'A2 · selected'],
            ['A1', 'A1 · alternative'],
          ],
          state.key,
        ) +
        '</div>' +
        '<div class="patch-columns"><div><div id="patchSurface" tabindex="0" role="group" aria-label="One-metre survey. Use arrow keys to move the cursor."></div>' +
        '<div class="filters">' +
        labelButton('patchOrigin', 'Original site') +
        focus +
        '</div>' +
        '<p>Click a point or use the arrow keys. The square marks the original site. The ring marks your selection.</p></div>' +
        '<div><div id="patchPoint" aria-live="polite"></div><div id="patchCompare"></div></div></div>' +
        '<p>All measurements are points. Colour fills each sample square for readability. The most exposed sampled location can lie on the boundary. The search says nothing about the maximum beyond it.</p>' +
        explain(
          'Why the failure was hard to see',
          '<p>At 8 Hz the linear A2 model stays below 8 m everywhere on this patch. The cubic model on grid 192 stays below 8 m at the original site. The dense cubic survey reveals the crossing.</p>' +
            table(
              ['A2 · grid 192 at 8 Hz', 'Original (m)', 'At cubic peak (m)'],
              [
                [
                  'Linear',
                  fmt(c.spatial.comparisons.A2.center, 5),
                  fmt(c.spatial.comparisons.A2.at_cubic_peak, 5),
                ],
                [
                  'Cubic',
                  fmt(study.views.refined.A2.center, 5),
                  fmt(study.views.refined.A2.maximum, 5),
                ],
              ],
            ) +
            '<p>The increased model order changes the height much more than moving the sample. The spatial change still decides which side of 8 m the wave reaches.</p>',
        ) +
        explain(
          'How the location was chosen',
          '<p>On the 144 grid the margin at the closest A2 site was smaller than the change from the 96 grid. After seeing that result we searched a 24 m square around it. Each measurement comes directly from the Fourier series, with no interpolation of earlier wave heights. The finest simulation uses 16 steps per second. Reading alternate steps gives an 8 Hz comparison on the same integration.</p>' +
            '<p>The two programs were both available under the old rule. A pilot report can fit states 112 and 312 alone. The patch rejects A2 at that report. The remaining tests below cover the earlier 628 locations only.</p>',
        ),
    ) +
    pair(actionReview(c), setupComparison(c)) +
    '<div id="clockTrade"></div>'
  calibrationPanel(c, state)
  function renderPatch() {
    const [label, base] = options[state.view]
    const field = state.view === 'step' ? 'thinned' : 'height'
    const level = (j) => c.patch.records[base + j][field]
    const original = level(0),
      changed = level(command(state.key))
    const comparison = study.views[state.view][state.key]
    const z = state.index
    const x = (i) => 42 + 15 * (i % 25),
      y = (i) => 20 + 15 * (24 - Math.floor(i / 25))
    const color = (a, b) => {
      if (a < 8 && b >= 8) return '#f6aa72'
      const v = Math.min(1, Math.max(0, (b - 7.3) / 0.7))
      return 'rgb(' + [27 + 78 * v, 43 + 161 * v, 60 + 133 * v].map(Math.round).join(',') + ')'
    }
    let map =
      '<svg viewBox="0 0 451 456" width="100%" role="img" aria-label="' +
      state.key +
      ' wave heights, ' +
      label +
      '. ' +
      comparison.added.length +
      ' new exceedances. North is up."><g shape-rendering="crispEdges">'
    changed.forEach((h, i) => {
      map +=
        '<rect x="' +
        x(i) +
        '" y="' +
        y(i) +
        '" width="15" height="15" fill="' +
        color(original[i], h) +
        '"/>'
    })
    map +=
      '</g><g fill="none" stroke="#fff" stroke-width="1.7"><rect x="' +
      x(312) +
      '" y="' +
      y(312) +
      '" width="15" height="15"/>'
    for (const [r, ink, width] of [
      [7, '#11161d', 5],
      [7, '#fff', 2],
    ])
      map +=
        '<circle cx="' +
        (x(z) + 7.5) +
        '" cy="' +
        (y(z) + 7.5) +
        '" r="' +
        r +
        '" stroke="' +
        ink +
        '" stroke-width="' +
        width +
        '"/>'
    map += '</g><g fill="#c8d1d5" font-size="13">'
    for (const i of [0, 6, 12, 18, 24]) {
      map +=
        '<text x="' +
        (x(i) + 7.5) +
        '" y="415" text-anchor="middle">' +
        (156 + i) +
        '</text><text x="35" y="' +
        (y(25 * i) + 12) +
        '" text-anchor="end">' +
        (i - 84) +
        '</text>'
    }
    map +=
      '<text x="42" y="13">North (m)</text><text x="417" text-anchor="end" y="435">East (m)</text>'
    for (let i = 0; i < 80; i++)
      map +=
        '<rect x="' +
        (42 + 1.6 * i) +
        '" y="443" width="2" height="8" fill="' +
        color(0, 7.3 + (0.7 * i) / 80) +
        '"/>'
    map +=
      '<text x="42" y="438">≤7.3 m</text><text x="170" text-anchor="end" y="438">8 m</text><rect x="198" y="442" width="12" height="9" fill="#f6aa72"/><text x="217" y="451">New wave ≥8 m</text></g></svg>'
    $('patchSurface').innerHTML = map
    $('patchPoint').innerHTML =
      header(where(z), unit('East, north')) +
      line('Unchanged', fmt(original[z], 5) + ' m') +
      line(state.key, fmt(changed[z], 5) + ' m') +
      line('Relative to 8 m', signed(changed[z] - 8, 5) + ' m') +
      line('Newly high sites', comparison.added.length + ' of 625') +
      line('New in all five comparisons', study.persistent[state.key].length + ' sites')
    $('patchCompare').innerHTML =
      table(
        ['At this site', 'Unchanged', 'A1', 'A2'],
        Object.entries(options).map(([k, [, offset]]) => [
          {
            coarse: '96',
            fine: '144',
            refined: '192',
            step: '192 · half rate',
            dense: '192 · 16 Hz',
          }[k],
          ...[0, 1, 2].map((j) =>
            fmt(c.patch.records[offset + j][k === 'step' ? 'thinned' : 'height'][z], 4),
          ),
        ]),
      ) +
      '<p>Largest complete wave in metres. Orange marks a crossing from below 8 m to at least 8 m.</p>'
  }
  $('patchKey').onchange = (e) => {
    state.key = e.target.value
    renderPatch()
  }
  $('patchGrid').onchange = (e) => {
    state.view = e.target.value
    renderPatch()
  }
  const choosePoint = (i) => {
    state.index = i
    renderPatch()
  }
  $('patchOrigin').onclick = () => choosePoint(312)
  $('patchHigh').onclick = () => choosePoint(study.views[state.view][state.key].peak)
  $('patchSurface').onkeydown = (e) => {
    const step = { ArrowUp: 25, ArrowDown: -25, ArrowLeft: -1, ArrowRight: 1 }[e.key]
    if (!step) return
    e.preventDefault()
    const i = state.index + step
    if (
      i < 0 ||
      i >= 625 ||
      (Math.abs(step) === 1 && Math.floor(i / 25) !== Math.floor(state.index / 25))
    )
      return
    choosePoint(i)
  }
  $('patchSurface').onclick = (e) => {
    const rect = $('patchSurface').querySelector('svg').getBoundingClientRect()
    const a = Math.floor((((e.clientX - rect.left) * 451) / rect.width - 42) / 15)
    const b = Math.floor((((e.clientY - rect.top) * 456) / rect.height - 20) / 15)
    if (a >= 0 && a < 25 && b >= 0 && b < 25) choosePoint(a + 25 * (24 - b))
  }
  renderPatch()
}

function calibrationPanel(c, s) {
  $('clockTrade').innerHTML = box(
    header('Can a millimetre change the decision?', unit('State 920 · the third failure')) +
      '<p>At site 394 (168 m east, 72 m north) in state 920, A1 raises the wave from 7.996 to 8.210 m on grid 96 and from 8.042 to 8.241 m on grid 144. Only the first crosses from below. The test excludes A1 if either grid rejects it. Now state 144 requires a change and 920 requires no change. Only G2 can tell them apart in this layout. Adjust its installation tolerance.</p>' +
      '<div class="filters">' +
      select(
        'setupPrecision',
        'Reading error and clock',
        [
          ['balanced', '±54 cm · ±5 ms'],
          ['precise', '±53 cm · ±10 ms'],
        ],
        s.setup,
      ) +
      labelButton('setupPass', 'Last passing mm') +
      labelButton('setupFail', 'First failing mm') +
      '</div>' +
      '<input id="setupTravel" type="range" min="0" step="1" aria-label="G2 position allowance per axis in millimetres">' +
      '<div id="setupVerdict" aria-live="polite"></div>' +
      explain(
        'Why the same report defeats every action',
        '<p>One possibility in state 144 shifts G2 east and south and measures early. In 920 it shifts west and north and measures late. These are alternative unknown installations. All other positions and clocks can be exact. The proof bounds the signs of three derivatives over the entire box of possible offsets.</p>',
      ) +
      '<div class="filters">' +
      link('design/loose-54', 'See the conflict') +
      link('design/tight-54', 'Use 80 mm') +
      link('design/tight-53', 'Use 159 mm') +
      link('design/checked-seven', 'Keep seven') +
      '</div>',
  )
  function show(mm) {
    const data = c.setup.layouts[s.setup]
    const result = c.calibration.layouts[s.setup]
    const [x, y] = data.sites_mm[1]
    const values = c.calibration.pair.map((w, i) => {
      const direction = i ? -1 : 1
      return Ocean.elevation(
        sea,
        Ocean.signsFor(sea, w),
        (x + direction * mm) / 1000,
        (y - direction * mm) / 1000,
        -75 - (direction * data.us) / 1e6,
      )
    })
    const gap = values[1] - values[0] - (2 * data.error_um) / 1e6
    const works = mm <= result.pass_mm
    const slider = $('setupTravel')
    slider.max = String(data.mm)
    slider.value = String(mm)
    s.mm = mm
    slider.setAttribute('aria-valuetext', mm + ' mm position allowance per axis')
    $('setupVerdict').innerHTML =
      pair(
        '<div>' +
          line('G2 position allowance', '±' + mm + ' mm per axis') +
          line('Other positions', '±' + data.mm + ' mm per axis') +
          line('Last passing whole millimetre', result.pass_mm + ' mm') +
          '</div>',
        '<div>' +
          line('Remaining gap · estimate', signed(gap * 1000, 4) + ' mm') +
          '<strong class="repair-choice">' +
          (works ? 'Every report has an action' : 'One report defeats every action') +
          '</strong>' +
          (works
            ? '<p>The interval proof covers the whole table at this tolerance.</p>'
            : '<p>A shared G1 to G5 report in metres is ' +
              result.report_um.map((v) => Planner.dec(v)).join(', ') +
              '. The failure at ' +
              result.fail_mm +
              ' mm remains possible at larger allowances.</p>') +
          '</div>',
      ) +
      '<p>The guarantee covers a linear pilot and a decision table with observed exclusions. Other nonlinear possibilities remain untested.</p>'
  }
  const jump = (field) => show(c.calibration.layouts[s.setup][field])
  $('setupPrecision').onchange = (e) => {
    s.setup = e.target.value
    jump('pass_mm')
  }
  $('setupTravel').oninput = (e) => show(Number(e.target.value))
  $('setupFail').onclick = () => jump('fail_mm')
  $('setupPass').onclick = () => jump('pass_mm')
  show(s.mm)
}

function actionReview(c) {
  const trial = c.followup.alternate
  const rows = [
    ['revised', 'Before moving G1'],
    ['moved', 'After moving G1'],
    ['alternative', 'Alternative for 312'],
  ]
  const outcome = (r) => (r.failed.length ? 'Failed in ' + r.failed.join(', ') : 'All passed')
  return box(
    header('Would A1 do better?') +
      '<p>Moving G1 changes every state in which a complete report can force A1. Check all of them and all eleven states that could share a report with 312.</p>' +
      table(
        ['A1 at 628 sites', 'Cases', '96 grid', '144 grid'],
        rows.map(([k, name]) => [
          name,
          trial.fine[k].count,
          outcome(trial.coarse[k]),
          outcome(trial.fine[k]),
        ]),
      ) +
      explain(
        'Which cases matter?',
        rows.map(([k, label]) => line(label, c.alternate.cases[k].join(', '))).join('') +
          '<p>Cases can overlap. The search uses the strict upper losses in each original table. Any cell it selects can break the design on its own. Several losses of permission can still defeat a design together.</p>',
      ) +
      '<p>Open Decide and choose Find essential tests. Each test has a report you can try. The same tool works with your own decision CSV.</p>' +
      link('design/moved-five', 'Before the survey') +
      header('What the new failure changes') +
      '<p>Disallow A2 in state 112. The moved panel still works in the updated table, but A1 is now compulsory in 16 states instead of four. Retest every such case, including those created by the installation allowances.</p>' +
      table(
        ['A1 after survey', 'Cases', '96 grid', '144 grid'],
        [
          ['patch-five', 'Nominal five'],
          ['balanced-five', 'Five · ±54 cm'],
          ['precise-five', 'Five · ±53 cm'],
          ['extended-seven', 'Seven · ±55 cm'],
        ].map(([key, title]) => [
          '<a class="link" href="#design/' + key + '">' + title + '</a>',
          c.retest_check.fine[key].count,
          outcome(c.retest_check.coarse[key]),
          outcome(c.retest_check.fine[key]),
        ]),
      ) +
      '<p>Each row covers the old 628 survey sites. The one-metre patch was checked in state 112 only.</p>' +
      link('design/patch-five', 'Load the updated decision'),
  )
}

function setupComparison(c) {
  const scenarios = [
    ['precise', 'precise-five'],
    ['balanced', 'balanced-five'],
    ['extended', 'extended-seven'],
  ]
  return box(
    header('Can the gauges really be installed that precisely?') +
      '<p>At ±55 cm reading error, placing G2 just 4 mm west can defeat the five-gauge decision. A common clock offset of +0.25 ms can do the same. Both make 48 and 824 indistinguishable.</p>' +
      table(
        ['Reading error', 'Per axis', 'Clock', 'Gauges'],
        scenarios.map(([name, k]) => {
          const q = c.setup.layouts[name]
          return [
            '<a class="link" href="#design/' + k + '">±' + q.error_um / 10000 + ' cm</a>',
            '±' + q.mm / 10 + ' cm',
            '±' + q.us / 1000 + ' ms',
            q.sites_mm.length,
          ]
        }),
      ) +
      '<p>Choose a reading error to load a design before the 920 failure. The two five-gauge examples need tighter G2 calibration after that test. The seven-gauge example still works in the updated table.</p>' +
      explain(
        'Scope and assumptions',
        '<p>Unknown offsets affect the pilot only. A single rule must work for every permitted setup. These three tables exclude A1 in 114 and A2 in 112 in addition to the earlier exclusions. They certify the linear decision with those exclusions. They do not validate other nonlinear trials or field deployments.</p>',
      ),
  )
}
