'use strict'

// Playback always snaps to an actual solver sample. The two integrations
// at 144 are compared both at a common observation rate and at full rate.
function failureScreen(s) {
  const c = Study.checks
  const waves = c.outside_wave
  const modes = {
    linear: ['Linear', 0],
    quadratic: ['Quadratic · 144', 1],
    coarse: ['Cubic · 96', 2],
    cubic: ['Cubic · 144', 3],
    step: ['Cubic · 144 · half step', 4],
    dense: ['Cubic · 144 · 16 Hz', 4],
  }
  const fields = c.forced.fine.filter((r) => r.word === waves.word)
  const wave = box(
    header('Beyond the protected square', unit('Elevation (m) · time from focus (s)')) +
      '<div class="filters">' +
      select(
        'outsideSite',
        'East',
        waves.sites.map(([x], j) => [j, x + ' m']),
        s.site,
      ) +
      select(
        'outsideLaw',
        'Physics',
        Object.entries(modes).map(([id, [name]]) => [id, name]),
        s.law,
      ) +
      '</div>' +
      plotBox('wavePair', 'tall') +
      '<div class="key">' +
      smallLegend('Program A1') +
      smallLegend('Unchanged', 1, true) +
      '<span>Shading marks the largest complete A1 wave</span></div>' +
      '<input id="waveTime" aria-label="Seconds from focus" type="range" min="-18" max="18">' +
      '<div class="filters">' +
      labelButton('waveCrest', 'Crest') +
      labelButton('waveTrough', 'Trough') +
      '<output id="waveSample" for="waveTime"></output></div>',
  )
  const measure = box(
    header('Did the command work?') +
      '<p>Five readings admit states 26, 114 and 312. Only program A1 is allowed in all three. In state 114 it reduces the inner range while creating three new 8 m waves outside.</p>' +
      line('Inner range · cubic 144', fields.map((r) => fmt(r.inner, 2)).join(' → ') + ' m') +
      '<div id="waveVerdict" aria-live="polite"></div>' +
      '<p>All three sites lie at north coordinate −72 m. The rule tests crest to trough within a complete wave between two upward zero crossings.</p>' +
      link('design/revised-five', 'Open Decide and select A1'),
  )
  const evidence = box(
    header('Which physics matters?', unit('Largest wave at the selected site')) +
      '<div id="waveLaws"></div>' +
      explain(
        'Read the numerical test',
        '<p>Each row uses the same phases and launch times. The 144 grid holds the spectral cutoff fixed across model orders. The 96 grid checks sensitivity to spatial resolution. Compare the 8 Hz cubic result with half the integration step while keeping alternate samples, then compare with all 16 Hz samples.</p>' +
          '<p>The linear comparison already predicts an increase. The additional change is the difference between two height changes. This includes shifts in sample extrema. It cannot identify a particular resonance. This comparison was chosen after observing the failure.</p>',
      ),
  )
  const relocate = box(
    header('Move one gauge', unit('Reading error ±0.55 m')) +
      '<p>Exclude A1 in state 114. The old layout now permits a report shared by 114 and 312 with no common action. G1 is the only gauge that can repair the decision in one move.</p>' +
      select(
        'movePath',
        'Destination',
        [
          ['demonstration', 'Repeat test · 6.182 m'],
          ['near', 'Near the limit · 5.683 m'],
        ],
        s.path,
      ) +
      plotBox('moveTrace') +
      '<div class="key">' +
      smallLegend('Weakest G1 spread (m)') +
      smallLegend('Required · 1.10 m', 2, true) +
      '<span>Distance moved (m)</span></div>' +
      '<input id="moveG1" aria-label="Move G1 along the selected path" type="range" min="0" max="1000" step="1">' +
      '<div class="filters">' +
      labelButton('moveBack', 'Start') +
      labelButton('moveTrap', 'Try 3 m') +
      labelButton('moveEnd', 'Reach destination') +
      '<output id="distanceG1" for="moveG1"></output></div>' +
      '<div id="moveResult" aria-live="polite"></div>' +
      explain(
        'What the curve can prove',
        '<p>G2 through G5 leave 434 conflicting groups. For each position, take the largest minus smallest G1 reading in each group and display the minimum. A value strictly above 1.10 m separates all of them. The plot samples 101 points. The slider calculates the selected position directly.</p>' +
          '<p>Separate interval calculations certify the endpoints and rule out every move of 5.682 m or less, including off these lines. The closest example clears the required spread by only four micrometres. These are model coordinates with no allowance for placement error.</p>',
      ),
  )
  $('content').innerHTML =
    intro(
      'When control fails',
      'A launch that helps at the target can make a wave worse elsewhere. Replay state 114, switch the physics and try moving the sensor that forced the decision.',
      link('sensors/place', 'Place gauges'),
    ) +
    split(wave, measure) +
    evidence +
    pair(relocate, replayOutcome(c)) +
    '<div class="stack" id="patchExperiment"></div>' +
    box(
      header('Where the claim ends') +
        '<p>These are repeat launches in a mathematical tank with a linear pilot. The design test uses all 1,024 modeled states. The later cubic simulations test selected reports, sampled times and 628 sites. They omit breaking waves and cannot establish safe control at sea.</p>' +
        '<div class="filters">' +
        link('control/repair', 'Compare the programs') +
        link('control/samples', 'Test the sampling rate') +
        link('design/fault-five', 'Inspect the conflicting report') +
        '</div>',
    )
  let showSample
  function redrawWave() {
    const [label, j] = modes[s.law]
    const thin = s.law === 'step'
    const rows = waves.records.slice(j * 2, j * 2 + 2)
    const hz = thin ? 8 : rows[0].hz
    const seconds = (k) => k / hz - 18
    const levels = rows.map((r) =>
      thin ? r.levels[s.site].filter((_, k) => k % 2 === 0) : r.levels[s.site],
    )
    const peaks = rows.map((r) => (thin ? r.thinned : r.waves)[s.site])
    const peak = peaks[1]
    const unitTime = (t) => fmt(t, hz === 16 ? 4 : 3)
    const points = (i) => levels[i].map((z, k) => [seconds(k), z])
    const mark = Plot.draw(
      'wavePair',
      [{ points: points(1) }, { points: points(0), dashed: true }],
      {
        title:
          label + ' surface elevation at ' + waves.sites[s.site][0] + ' m east, 72 m south',
        zone: [seconds(peak.start), seconds(peak.stop)],
        dx: 9,
        y: [-5, 5],
        dy: 2,
        seek: (t) => showSample(t),
      },
    )
    const control = $('waveTime')
    control.step = String(1 / hz)
    showSample = (t) => {
      const k = Math.max(0, Math.min(36 * hz, Math.round((t + 18) * hz)))
      s.time = seconds(k)
      mark(s.time)
      control.value = String(s.time)
      control.setAttribute('aria-valuetext', unitTime(s.time) + ' seconds from focus')
      $('waveSample').textContent =
        unitTime(s.time) +
        ' s  ·  A1 ' +
        signed(levels[1][k], 3) +
        ' m  ·  Unchanged ' +
        signed(levels[0][k], 3) +
        ' m'
    }
    $('waveCrest').onclick = () => showSample(seconds(peak.crest))
    $('waveTrough').onclick = () => showSample(seconds(peak.trough))
    showSample(s.time)
    $('waveVerdict').innerHTML =
      line('Outside · selected model', peaks.map((p) => fmt(p.height, 4)).join(' → ') + ' m') +
      line('A1 relative to 8 m', signed(peak.height - 8, 4) + ' m') +
      '<strong class="repair-choice">' +
      (peak.height >= 8 ? 'New exceedance' : 'Below threshold') +
      '</strong>' +
      line(
        'A1 crest · trough (s)',
        [peak.crest, peak.trough].map((k) => unitTime(seconds(k))).join(' · '),
      ) +
      line(
        'A1 sampled interval (s)',
        [peak.start, peak.stop].map((k) => unitTime(seconds(k))).join(' to '),
      )
    const h = c.outside_check.heights
    const delta = (k) => h[k][s.site][1] - h[k][s.site][0]
    const baseline = h.cubic[s.site][0] - h.linear[s.site][0]
    const change = delta('cubic') - delta('linear')
    $('waveLaws').innerHTML =
      table(
        [
          'Model · ' + waves.sites[s.site][0] + ' m east',
          'Unchanged (m)',
          'A1 (m)',
          'Change (m)',
          'New ≥8 m',
        ],
        Object.entries(modes).map(([key, [name]]) => {
          const [a, b] = h[key][s.site]
          return [
            key === s.law ? '<strong>' + name + '</strong>' : name,
            fmt(a, 5),
            fmt(b, 5),
            signed(b - a, 5),
            a < 8 && b >= 8 ? 'Yes' : 'No',
          ]
        }),
      ) +
      '<p>At this site, linear propagation predicts a rise of ' +
      fmt(delta('linear'), 3) +
      ' m. The cubic model at 144 and 8 Hz changes the untreated height by ' +
      signed(baseline, 3) +
      ' m and the response to A1 by ' +
      signed(change, 3) +
      ' m. ' +
      (h.quadratic[s.site][1] >= 8
        ? 'Quadratic propagation already crosses the threshold.'
        : 'Here only the cubic models cross the threshold.') +
      '</p>' +
      explain(
        'Compare the two complete waves',
        table(
          [
            'Launch',
            'Start (s)',
            'Crest (s)',
            'Trough (s)',
            'End (s)',
            'Crest (m)',
            'Trough (m)',
          ],
          peaks.map((p, i) => [
            i ? 'A1' : 'Unchanged',
            ...[p.start, p.crest, p.trough, p.stop].map((k) => unitTime(seconds(k))),
            signed(levels[i][p.crest], 4),
            signed(levels[i][p.trough], 4),
          ]),
        ) +
          '<p>Start and end are the first positive samples after upward crossings. The sample at the end belongs to the next interval.</p>',
      )
  }
  $('waveTime').oninput = (e) => showSample(Number(e.target.value))
  $('outsideSite').onchange = (e) => {
    s.site = Number(e.target.value)
    redrawWave()
    $('waveCrest').click()
  }
  $('outsideLaw').onchange = (e) => {
    s.law = e.target.value
    redrawWave()
  }
  watch(redrawWave)
  relocationTrial(s, c)
  patchMap(c, state.control.patch)
}

function relocationTrial(s, c) {
  const groups = c.repair_groups.groups
  const from = c.five.layouts.revised.sites_mm[0]
  const traces = {}
  let slide
  function draw() {
    const target = c.relocation.sites_mm[s.path][0]
    const distance = Math.sqrt(c.relocation.distance_squared_mm[s.path]) / 1000
    const position = (t) => from.map((v, j) => (v + (target[j] - v) * t) / 1000)
    const spreads = (t) => Placement.spreads(sea, groups, ...position(t))
    traces[s.path] ??= Array.from({ length: 101 }, (_, i) => [
      (i * distance) / 100,
      Math.min(...spreads(i / 100)),
    ])
    const mark = Plot.draw('moveTrace', [{ points: traces[s.path] }], {
      title: 'Minimum spread among groups unresolved by gauges 2 through 5',
      refs: [1.1],
      y: [1.03, 1.13],
      dy: 0.02,
      dx: 1,
      seek: (d) => slide(Math.round((d * 1000) / distance)),
    })
    slide = (p) => {
      s.progress = Math.max(0, Math.min(1000, p))
      const t = s.progress / 1000
      const [pairGap, tripleGap] = Placement.spreads(
        sea,
        [
          [114, 312],
          [129, 261, 518],
        ],
        ...position(t),
      )
      const xy = position(t),
        values = spreads(t),
        low = Math.min(...values)
      const misses = values.filter((d) => d <= 1.1).length
      const locus = groups[values.indexOf(low)]
      mark(t * distance)
      $('moveG1').value = String(s.progress)
      const text = fmt(t * distance, 5) + ' m moved'
      $('moveG1').setAttribute('aria-valuetext', text)
      $('distanceG1').textContent = text
      const end = t === 0 ? 'original' : t === 1 ? s.path : null
      const record = c.relocation.evaluations.conservative[end]
      $('moveResult').innerHTML =
        line('G1 east, north (m)', xy.map((v) => fmt(v, 6)).join(', ')) +
        line('Pair 114 · 312', fmt(pairGap, 6) + ' m') +
        line('Triple 129 · 261 · 518', fmt(tripleGap, 6) + ' m') +
        (pairGap > 1.1 && tripleGap <= 1.1
          ? '<p>The pair now separates. But three other states can share a report that defeats every action.</p>'
          : '') +
        line('Weakest group at G1', locus.join(' · ')) +
        line('G1 spread · estimate', fmt(low, 7) + ' m') +
        '<strong class="repair-choice">' +
        (misses
          ? count(misses) + ' of ' + count(groups.length) + ' unresolved'
          : 'All ' + count(groups.length) + ' separated') +
        '</strong>' +
        (end
          ? line(
              'Whole panel · certified lower bound',
              fmt(record.minimum_um / 1e6, 6) + ' m',
            ) +
            link(
              'design/' +
                (end === 'original'
                  ? 'fault-five'
                  : end === 'near'
                    ? 'near-five'
                    : 'moved-five'),
              'Check this layout in Decide',
            )
          : '<p>Live numerical preview. Select an endpoint for its interval check.</p>')
    }
    $('moveTrap').onclick = () => slide(3000 / distance)
    slide(s.progress)
  }
  $('movePath').onchange = (e) => {
    s.path = e.target.value
    draw()
  }
  $('moveG1').oninput = (e) => slide(Number(e.target.value))
  $('moveBack').onclick = () => slide(0)
  $('moveEnd').onclick = () => slide(1000)
  watch(draw)
}

function replayOutcome(c) {
  const summary = c.after_check
  const cases = c.after_move.branches
  function result(r) {
    return [
      r.trigger,
      r.command === 'untreated' ? 'Unchanged' : r.command,
      r.count,
      r.failed.length,
      r.added,
      fmt(r.inner, 4),
    ]
  }
  return box(
    header('Did the move fix the failure?', unit('6.182 m layout only')) +
      '<p>If the report could come from 114, leave the launch unchanged. If it could come from 312, use A2. The two states can no longer share a report. Run both rules on every compatible state.</p>' +
      '<div id="branchOutcomes">' +
      ['coarse', 'fine']
        .map(
          (key, i) =>
            table(
              [
                (i ? '144' : '96') + ' grid · trigger',
                'Action',
                'Cases',
                'Failed',
                'New sites',
                'Max. inner (m)',
              ],
              summary[key].map(result),
            ) +
            summary[key]
              .map((r) =>
                r.failed.length
                  ? '<p>Trigger ' + r.trigger + ' failed in ' + r.failed.join(', ') + '.</p>'
                  : '',
              )
              .join(''),
        )
        .join('') +
      '</div>' +
      '<p>' +
      count(summary.distinct) +
      ' distinct states. Four can yield different reports that activate different rules. The counts include both decisions. Existing outside exceedances can remain.</p>' +
      explain(
        'Audit the test sets',
        cases
          .map(
            (b, i) =>
              line('Trigger ' + b.trigger, b.worlds.join(', ')) +
              line(
                'Existing exceedances · 96 / 144',
                summary.coarse[i].existing + ' / ' + summary.fine[i].existing,
              ),
          )
          .join('') +
          '<p>The ' +
          summary.fields +
          ' fields include matched unchanged runs. ' +
          summary.overlap +
          ' repeat previous calculations. A failed case has an inner range of at least 8 m or introduces an outside wave of at least 8 m at a surveyed point. Counts of new sites sum over trials.</p>',
      ) +
      '<p>The failure suggested this move. Both branches passed at the 628 sites. A finer survey later exposed another failure between them.</p>' +
      link('design/moved-five', 'Check the new panel'),
  )
}
