'use strict'

// Imported values live in this closure. The general experiment export
// receives no trace, file name, bounds, requests or edited form values.
const sampleScreen = (() => {
  let mode = 'crest',
    budget = 0,
    imported = null,
    cache = null,
    importedOptions = null
  const defaults = () => ({
    threshold: '8',
    curvature: '4.2',
    error: '0',
    stride: 64,
    strategy: 'turning',
  })
  let options = defaults()
  const sec = (t) => Number(t) / 1e9
  const outcome = {
    below: 'Below the limit',
    reached: 'Limit reached',
    unresolved: 'Still open',
    inconsistent: 'Inputs conflict',
  }
  const chip = (id, label) => labelButton(id, label, null, 'outline')
  const input = (id, name, value) =>
    '<label class="sample-input">' +
    name +
    '<input inputmode="decimal" type="text" id="' +
    id +
    '" value="' +
    value +
    '"></label>'
  function examples() {
    if (cache) return cache
    const crest = Sampling.example(Study.checks.trace)
    const other = crest.map((p, i) => {
      const u = sec(p.t) - 6.75
      const delta =
        i % 64 === 0
          ? 0
          : Math.round(500000 * Math.sin(8 * Math.PI * u) * Math.cos((4 * Math.PI * u) / 19))
      return { t: p.t, z: p.z - BigInt(delta), error: i % 64 === 0 ? 1n : 2n }
    })
    cache = { crest, other }
    return cache
  }
  function current() {
    return mode === 'custom' ? imported : examples()[mode]
  }
  function numberInput(id, positive = false) {
    const v = Sampling.integer($(id).value)
    if (v < 0n || (positive && v === 0n))
      throw Error(
        positive
          ? 'Use a positive height limit.'
          : 'The error and curvature must be nonnegative.',
      )
    return Sampling.decimal(v)
  }
  function fromForm() {
    const stride = Number($('sampleStride').value)
    if (!Number.isInteger(stride) || stride < 1 || stride > current().length)
      throw Error('Stride must be a whole number from 1 to the number of rows.')
    return {
      threshold: numberInput('sampleLimit', true),
      curvature: numberInput('sampleCurve'),
      error: numberInput('sampleError'),
      stride,
      strategy: $('sampleStrategy').value,
    }
  }
  function openTrace() {
    openSheet(
      'Check your own wave record',
      '<p>Use increasing timestamps in seconds and elevations in metres. A third column can give a separate error for each reading. Missing times stay missing.</p>' +
        '<label class="design-upload">Choose a local CSV<input type="file" id="sampleFile" accept=".csv,text/csv,text/plain"></label>' +
        '<label for="sampleText">Or paste readings</label><textarea id="sampleText" class="design-editor" placeholder="time_s,elevation_m,error_m" spellcheck="false" wrap="off"></textarea>' +
        '<div class="sampling-options">' +
        input('fileLimit', 'Wave limit (m)', '') +
        input('fileCurve', 'Acceleration bound (m/s²)', '') +
        '</div>' +
        '<p>Supply an independently justified upper bound on the magnitude of the second time derivative. A sampled maximum cannot establish one. If you are exploring a guess, treat every conclusion as conditional.</p>' +
        '<p class="design-error" id="sampleErrorNote" role="alert"></p><div class="filters">' +
        labelButton('readTrace', 'Check readings', null, 'solid') +
        chip('fileExample', 'Try an example') +
        '</div>' +
        '<p>Up to 65,537 rows and 5 MB. Use plain decimal numbers with at most nine decimal places. Your CSV stays in this window. Only the separate Save CSV and Save check buttons export your inputs or results.</p>',
    )
    const area = $('sampleText')
    if (imported) area.value = Sampling.csv(imported)
    $('sampleFile').onchange = async (e) => {
      const f = e.target.files[0]
      if (!f) return
      try {
        if (f.size > 5000000) throw Error('Use a file no larger than 5 MB.')
        area.value = await f.text()
        put('sampleErrorNote', '')
      } catch (err) {
        put('sampleErrorNote', err.message)
      }
    }
    $('fileExample').onclick = () => {
      area.value =
        'time_s,elevation_m,error_m\n' +
        Array.from({ length: 19 }, (_, i) =>
          [i * 0.5, Math.sin(((i - 1) * Math.PI) / 4).toFixed(7), 0.001].join(','),
        ).join('\n')
      $('fileLimit').value = '1.9'
      $('fileCurve').value = '2.5'
    }
    $('readTrace').onclick = () => {
      try {
        const data = Sampling.parse(area.value)
        const opts = {
          threshold: numberInput('fileLimit', true),
          curvature: numberInput('fileCurve'),
          error: '0',
          strategy: 'spline',
          stride: 1,
        }
        imported = data
        importedOptions = { ...opts }
        options = opts
        budget = 0
        mode = 'custom'
        $('sheet').close()
        render(true)
      } catch (err) {
        put('sampleErrorNote', err.message)
      }
    }
  }
  function dataLabel(v) {
    return v == null ? '—' : v + ' m'
  }
  function verdict(r) {
    const p = r.result
    const c = Study.checks.between
    const has = r.next_index != null
    let body =
      '<div role="status" aria-live="polite" class="sample-verdict ' +
      p.status +
      '"><h2>' +
      outcome[p.status] +
      '</h2>'
    if (p.status === 'inconsistent') {
      body +=
        '<p>The stated error and acceleration cannot explain the readings near ' +
        p.at_s +
        ' s. Check units and timestamps before drawing a conclusion.</p>'
      if (p.conflict_s) body += line('Conflicting times (s)', p.conflict_s.join(' · '))
    } else {
      body +=
        '<p>Bounds on the largest complete wave, assuming the error and acceleration limits hold.</p>' +
        '<div class="sample-bounds">' +
        line('At least', dataLabel(p.lower_m)) +
        line('At most', dataLabel(p.upper_m)) +
        '</div>'
      if (p.status === 'unresolved') {
        body +=
          '<p>' +
          (has
            ? 'One more reading may decide whether this wave reaches ' +
              r.options.threshold +
              ' m.'
            : 'The supplied readings do not decide whether the wave reaches ' +
              r.options.threshold +
              ' m.') +
          '</p>'
      } else if (
        p.status === 'reached' &&
        mode === 'crest' &&
        r.options.threshold === '8' &&
        r.history[1]?.added === c.extra_index
      ) {
        body +=
          '<p>The extra crest reading and the trough at 11.5 s now prove an exceedance. No fitted height entered that comparison.</p>'
      } else
        body +=
          '<p>The threshold is ' +
          r.options.threshold +
          ' m. These bounds use the measured intervals, including uncertainty between samples.</p>'
    }
    body += '</div>'
    if (r.next_time_s != null)
      body +=
        '<div class="sample-next">' +
        unit(has ? 'Next available reading' : 'Suggested time to measure') +
        '<strong>' +
        r.next_time_s +
        ' s</strong></div>'
    if (has && budget < 256)
      body +=
        '<div class="filters">' +
        labelButton('sampleAsk', 'Take this reading', null, 'solid') +
        chip('sampleMore', 'Up to 8 more') +
        '</div>'
    if (!has && r.next_interval_s && p.status === 'unresolved')
      body +=
        '<p>No additional row is available in the selected gap. A recording or a simulator with a finer schedule could help.</p>'
    body += line('Readings used', count(r.used) + ' / ' + count(r.source_rows))
    if (p.status !== 'inconsistent')
      body +=
        line('Isolated complete waves', count(p.complete_intervals)) +
        line('Gaps with uncertain crossings', count(p.uncertain_gaps))
    if (r.history.length > 1)
      body += explain(
        'Inspect the requests',
        table(
          ['Time (s)', 'Lower (m)', 'Upper (m)'],
          r.history.map((z) => [
            z.added == null ? 'Start' : Sampling.decimal(current()[z.added].t),
            z.lower_m ?? '—',
            z.upper_m ?? '—',
          ]),
        ),
      )
    body +=
      '<div class="filters">' +
      chip('sampleReset', 'Start over') +
      chip('sampleCheck', 'Save check') +
      chip('sampleCSV', 'Save CSV') +
      '</div>'
    return box(body, 'sample-answer')
  }

  function compact(points) {
    if (points.length < 1500) return points
    const result = [points[0]],
      step = Math.ceil(points.length / 650)
    for (let j = 1; j < points.length - 1; j += step) {
      let lo = j,
        hi = j
      for (let k = j + 1; k < Math.min(j + step, points.length - 1); k++) {
        if (points[k][1] < points[lo][1]) lo = k
        if (points[k][1] > points[hi][1]) hi = k
      }
      result.push(points[Math.min(lo, hi)])
      if (lo !== hi) result.push(points[Math.max(lo, hi)])
    }
    result.push(points.at(-1))
    return result
  }

  function wavePlot(data, r) {
    const ids = Sampling.visible(data.length, r.options.stride, r.history)
    const start = data[0].t
    const time = (i) => sec(data[i].t - start)
    const values = ids.map((i) => [time(i), sec(data[i].z)])
    const added = r.history.slice(1).map((u) => [time(u.added), sec(data[u.added].z)])
    const window = r.next_interval_s?.map((v) => sec(Sampling.integer(v) - start))
    const shown = compact(values)
    const el = $('sampleGraph')
    const width = Math.max(215, el.clientWidth || 540)
    const series = [{ points: shown, dots: shown.length < 75, weight: 1.7 }]
    if (added.length) series.push({ points: added, dots: true, color: '#f6bf69', weight: 0 })
    const view = Plot.frame(width, mode === 'custom' ? 287 : 142, series, {
      title: 'Viewed elevations in metres, time from first sample',
      zone: window,
      x: [0, time(data.length - 1)],
      time: (v) => fmt(v, 2),
    })
    el.innerHTML = view.drawing
    if (mode === 'custom') return
    const target = $('sampleInset')
    const trueData = examples()
    const baseline = trueData.crest[236 * 64].z + 8000000000n
    const from = 198 * 64 - 4,
      to = 198 * 64 + 12
    const pt = (source, i) => [
      1000 * (sec(source[i].t) - 6.75),
      Number(source[i].z - baseline) / 1000,
    ]
    const curve = (name) =>
      Array.from({ length: to - from + 1 }, (_, i) => pt(trueData[name], i + from))
    const mark = ids.filter((j) => j >= from && j <= to).map((j) => pt(data, j))
    const curves = [curve('crest'), curve('other')]
    const min = Math.floor(Math.min(...curves.flat().map((p) => p[1])) / 100) * 100
    const graphic = Plot.frame(
      Math.max(215, target.clientWidth || 540),
      206,
      [
        { points: curves[0], weight: 2.4 },
        { points: curves[1], dashed: true, color: '#f0a6b0', weight: 2.1 },
        { points: mark, dots: true, weight: 0, color: '#f8f9f9' },
      ],
      {
        title: 'Two candidate wave histories, relative to 8 m above the trough at 11.5 seconds',
        y: [min, 100],
        dy: 100,
        refs: [0],
        time: (v) => fmt(v, 0),
      },
    )
    const query = r.next_index
    const pointer =
      query != null && query >= from && query <= to
        ? graphic.x(pt(data, query)[0]).toFixed(2)
        : null
    const cue =
      pointer == null
        ? ''
        : '<path stroke="#f6bf69" stroke-dasharray="3 4" d="M' +
          pointer +
          ' 16 V176"/><circle cx="' +
          pointer +
          '" cy="12" r="4" fill="#f6bf69"/>'
    target.innerHTML = graphic.drawing.replace('</svg>', cue + '</svg>')
  }

  function form() {
    return box(
      header(
        'Measurement assumptions',
        mode === 'custom'
          ? chip('forgetTrace', 'Clear local file')
          : link('control/repair', 'Test the intervention'),
      ) +
        '<div class="sampling-options">' +
        input('sampleLimit', 'Wave limit (m)', options.threshold) +
        input('sampleCurve', 'Acceleration bound (m/s²)', options.curvature) +
        input('sampleError', 'Extra error ± (m)', options.error) +
        input('sampleStride', 'Read every nth row', options.stride) +
        select(
          'sampleStrategy',
          'Choose next reading',
          [
            ['turning', 'Turning points'],
            ['spline', 'Cubic spline'],
            ['bisect', 'Bisect a gap'],
            ['uniform', 'Uniform spacing'],
          ],
          options.strategy,
        ) +
        labelButton('sampleApply', 'Apply and restart', null, 'outline') +
        '</div>' +
        '<p id="sampleWarning" class="design-error" role="alert"></p>' +
        '<p>Use every row with a stride of 1. A larger stride hides intermediate readings for a retrieval experiment. The endpoints stay visible. Changing the strategy only changes where we look.</p>' +
        explain(
          'When are the bounds valid?',
          '<p>The clock must be accurate and the elevation twice differentiable, with absolute acceleration no larger than the stated bound. Measurement errors are added to any per-row intervals. Every conclusion is conditional on a compatible trajectory. The checks can refute these assumptions but cannot always confirm them.</p><p>The calculator tests all triples for incompatible curvature, isolates upward zero crossings with derivative bounds and bounds the height of a full wave between them. Ambiguous gaps can leave the result open. This is an archive experiment, with no advance warning time.</p>',
        ),
    )
  }
  function comparison() {
    const trial = Study.checks.retrieval
    const files = [
      'spotter-2021-flt.csv',
      'spotter-2024-flt.csv',
      'brisbane_4183_2020-06-01.csv',
      'tweed_2487_2020-06-01.csv',
      'tweedheads_4225_2020-06-01.csv',
    ]
    const titles = ['Spotter 2021', 'Spotter 2024', 'Brisbane', 'Tweed', 'Tweed Heads']
    return box(
      header('Which rule worked on recorded waves?', unit('Mean absolute error · cm')) +
        '<p>Start with 26 of 101 recorded points. Recover four more. How close is the measured maximum to the maximum using every recorded point?</p>' +
        table(
          ['Record', 'Blocks', 'Turning', 'Bisect', 'Uniform', 'Spline'],
          files.map((name, i) => {
            const item = trial.files[name]
            return [
              titles[i],
              count(item.eligible),
              ...['turning', 'bisect', 'uniform', 'spline'].map((k) =>
                fmt(100 * item.methods[k].mae_m, 2),
              ),
            ]
          }),
        ) +
        '<p>The cubic spline chose the best readings on average in all five records. This comparison used the original recorded grid as the target. Continuous wave heights remain unknown.</p>' +
        explain(
          'False calls and exclusions',
          table(
            ['Record', 'Excluded', 'Hits', 'Misses', 'False calls'],
            files.map((name, i) => {
              const r = trial.files[name],
                s = r.methods.spline
              return [
                titles[i],
                count(r.blocks - r.eligible),
                count(s.hits),
                count(s.misses),
                count(s.false_calls),
              ]
            }),
          ) +
            '<p>Here a positive case is a recorded maximum at least 5% above the initial estimate. The counts use the spline rule. Each file was divided into complete blocks of 101 rows. Exclusions cover marked blocks, invalid times and blocks without an initial complete wave. No record provides a verified acceleration limit.</p>',
        ) +
        link('control/records', 'Challenge the winning method'),
    )
  }
  return function () {
    const data = current()
    const r = Sampling.check(data, { ...options, budget })
    const custom = mode === 'custom'
    const kind = custom
      ? 'Your recording'
      : mode === 'crest'
        ? 'Hidden crest'
        : 'Smooth alternative'
    const rate = 512 / options.stride
    const panel = box(
      header(
        kind,
        unit(
          custom
            ? count(r.initial) + ' starting samples'
            : fmt(rate, Number.isInteger(rate) ? 0 : 2) + ' Hz initially',
        ),
      ) +
        (custom
          ? ''
          : tabs(
              'sampleRate',
              [
                [8, '8 Hz'],
                [16, '16 Hz'],
                [32, '32 Hz'],
                [64, '64 Hz'],
                [512, 'All'],
              ],
              rate,
            )) +
        '<div id="sampleGraph" class="sample-chart"></div><div class="hint"><span>Elevation (m)</span><span>Seconds from first sample</span></div>' +
        (custom
          ? '<p>Only selected measurements are plotted. The connecting line helps locate samples. The bounds include possible curvature between them.</p>'
          : '<div class="line-top">' +
            header('Inside one gap', unit('Near 6.75 s')) +
            '<div class="key">' +
            smallLegend('Candidate crest') +
            '<span class="legend"><i style="border-color:#f0a6b0;border-top-style:dashed"></i>Alternative</span><span class="sample-dot">Seen</span></div>' +
            '<div id="sampleInset" class="sample-chart"></div><div class="hint"><span>Difference from 8 m (µm)</span><span>Milliseconds after 6.75 s</span></div>' +
            '<p>Both profiles give the same 289 readings at 8 Hz. Compare their crests with the same trough reading at 11.5 s. The amber marker points to a request inside this view. The selection algorithm cannot see the two curves.</p></div>'),
    )
    $('content').innerHTML =
      intro(
        'Between samples',
        'Can one extra measurement settle a wave that three sampling rates miss?',
        '<div class="filters">' +
          select(
            'sampleMode',
            'Record',
            [
              ['crest', 'Hidden crest'],
              ['other', 'Smooth alternative'],
              ...(imported ? [['custom', 'Local CSV']] : []),
            ],
            mode,
          ) +
          chip('openTrace', 'Use your CSV') +
          '</div>',
      ) +
      split(panel, verdict(r)) +
      form() +
      pair(
        box(
          header('What one reading buys', unit('Prepared signal')) +
            '<p>At 8, 16 and 32 Hz the sampled maximum is 7.999935 m. At 64 Hz a complete wave exceeds the limit. From the 8 Hz grid the turning-point rule chooses 6.76171875 s, then uses the measurement to prove a height of at least 8.000040 m.</p>' +
            line('Starting points', '289') +
            line('Turning-point request', '+1') +
            line('Bisection requests', '+8') +
            line('Full 64 Hz grid', '+2,016') +
            '<p>The smooth alternative never reaches 8 m. It is a mathematical test of the acceleration assumption. It need not follow the tank equations. This example was used in designing the query rule.</p>' +
            link('control/repair', 'See where the missed wave came from'),
        ),
        comparison(),
      )
    watch(() => wavePlot(data, r))
    $('openTrace').onclick = openTrace
    if (!custom)
      pick('sampleRate', (v) => {
        options.stride = 512 / Number(v)
        budget = 0
        refresh()
      })
    $('sampleMode').onchange = (e) => {
      mode = e.target.value
      options = mode === 'custom' ? { ...importedOptions } : defaults()
      budget = 0
      refresh()
    }
    $('sampleApply').onclick = () => {
      try {
        options = fromForm()
        if (custom) importedOptions = { ...options }
        budget = 0
        refresh()
      } catch (err) {
        put('sampleWarning', err.message)
      }
    }
    for (const id of [
      'sampleLimit',
      'sampleCurve',
      'sampleError',
      'sampleStride',
      'sampleStrategy',
    ]) {
      const dirty = () => {
        put(
          'sampleWarning',
          'Apply the new settings to recalculate. The current result uses the previous settings.',
        )
        for (const key of ['sampleAsk', 'sampleMore', 'sampleCheck'])
          if ($(key)) $(key).disabled = true
      }
      $(id).oninput = dirty
      $(id).onchange = dirty
    }
    const ask = (n) => {
      budget = Math.min(256, r.used - r.initial + n)
      refresh()
    }
    if ($('sampleAsk')) $('sampleAsk').onclick = () => ask(1)
    if ($('sampleMore')) $('sampleMore').onclick = () => ask(8)
    $('sampleReset').onclick = () => {
      budget = 0
      refresh()
    }
    if ($('forgetTrace'))
      $('forgetTrace').onclick = () => {
        imported = null
        importedOptions = null
        options = defaults()
        mode = 'crest'
        budget = 0
        refresh()
      }
    $('sampleCSV').onclick = () => saveText('leviathan-trace.csv', Sampling.csv(data), 'text/csv')
    $('sampleCheck').onclick = () =>
      saveText('leviathan-trace-check.json', JSON.stringify(r, null, 2) + '\n')
  }
})()
