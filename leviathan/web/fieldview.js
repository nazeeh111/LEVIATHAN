'use strict'
const coasts = ['Brisbane 4183', 'Tweed 2487', 'Tweed Heads 4225']
function located(caseData) {
  const stat = caseData.stats
  return { stat, slice: caseData.start_s, end: caseData.end_s }
}
pages.field = (s) => {
  const c = D.cases.cases[s.case],
    { stat, slice, end } = located(c)
  const times = c.heave_mean.map((v, i) => (i + c.offset) / c.display_rate)
  const lead = c.leads[s.lead] / c.rate
  const prediction = c.predictions_mean[s.model][s.lead]
  const summary = D.orbital.test[c.source]
  const modelName = s.model === 'raw_vector' ? 'Three directions' : 'Vertical only'
  const atPeak = c.crest_predictions[s.model][s.lead]
  const high = stat.relative >= 2
  const outcome = high ? 'above' : 'below'
  const sourceTime = c.utc.slice(0, 19).replace('T', ' ') + ' UTC'
  const trace = box(
    header('Vertical displacement', unit('Metres · seconds from crest')) +
      '<div class="key">' +
      smallLegend('Measured mean') +
      smallLegend('Forecast issued ' + fmt(lead) + ' s earlier', 1, true) +
      '</div>' +
      plotBox('observed', 'tall') +
      transport(times[0], times.at(-1), s.t, 1 / c.display_rate, s.speed) +
      '<div class="figures">' +
      metric('Measured mean', '<span id="observedAt"></span> ' + unit('m')) +
      metric('Forecast mean', '<span id="estimatedAt"></span> ' + unit('m')) +
      metric('Error', '<span id="errorAt"></span> ' + unit('m')) +
      '</div>' +
      '<p>The trace averages each pair of readings and each pair of forecasts, labeled at the later sample. The selected wave statistics use the original sampling rate. Shading marks the interval between upward crossings.</p>',
  )
  const inspect = box(
    header('Selected wave', unit('Measured')) +
      '<div class="metric-pair">' +
      metric('Height', num(stat.height, 'm'), fmt(stat.relative, 3) + ' × Hs', true) +
      metric('Prior Hs', num(stat.preceding_hs['30'], 'm'), '30 min reference') +
      '</div>' +
      '<div class="line-top">' +
      line('Crest elevation', num(stat.peak, 'm')) +
      line('Trough elevation', num(stat.trough, 'm')) +
      line('Forecast at crest', num(atPeak, 'm')) +
      line('Issue time before crest', num(lead, 's')) +
      '</div>' +
      '<div class="callout">This wave falls ' +
      outcome +
      ' twice the preceding reference height. The forecast missed the crest by <strong>' +
      fmt(Math.abs(stat.peak - atPeak)) +
      ' m</strong>.</div>' +
      '<p>' +
      count(summary.events.complete) +
      ' complete waves were scored in this record. ' +
      count(summary.events.large.length) +
      ' reached the relative threshold.</p>' +
      '<div class="line-top">' +
      labelButton('csv', 'Export this trace', 'download', 'outline') +
      '</div>',
  )
  const test = box(
    header('Does the extra motion help?', unit('Whole test period')) +
      '<div class="key">' +
      smallLegend('Three directions') +
      smallLegend('Vertical only', 1) +
      '</div>' +
      plotBox('orbitalSkill') +
      '<div class="hint"><span>Prediction lead in seconds</span><span>Root mean square error in m</span></div>' +
      '<p>Filters are refitted every half hour using the preceding hour, with a gap for targets. The fixed direction projection failed to beat both simpler filters at the new sites.</p>',
  )
  const sensitivity = box(
    header('Change the reference') +
      table(
        ['Prior window', 'Height scale', 'Wave ratio'],
        [20, 30, 60]
          .map((k) => [
            k + ' minutes',
            num(stat.preceding_hs[k], 'm'),
            fmt(stat.height / stat.preceding_hs[k], 3) + ' ×',
          ])
          .concat([['Highest third', num(stat.h13, 'm'), fmt(stat.height / stat.h13, 3) + ' ×']]),
      ) +
      '<p>Reference Hs is four times the preceding standard deviation. The last row uses the largest third of prior waves instead. Changing this definition can change a label.</p>' +
      line('Largest overlapping downcrossing wave', num(stat.max_overlapping_downcrossing, 'm')),
  )
  $('content').innerHTML =
    intro(
      'Buoy replay',
      coasts[s.case] + ' · ' + sourceTime + ' · 2.56 Hz source',
      '<div class="filters">' +
        select(
          'station',
          'Record',
          coasts.map((v, i) => [i, v]),
          s.case,
        ) +
        select(
          'model',
          'Inputs',
          [
            ['raw_vector', 'Three directions'],
            ['local', 'Vertical only'],
          ],
          s.model,
        ) +
        select(
          'lead',
          'Lead',
          c.leads.map((v, i) => [i, fmt(v / c.rate) + ' s']),
          s.lead,
        ) +
        '</div>',
    ) +
    split(trace, inspect) +
    pair(test, sensitivity) +
    gaugePanel() +
    box(
      header('What the record can tell us', link('forecasts', 'Test warning costs')) +
        '<p>These are the largest relative waves in three June 2020 records, selected after scoring. All other waves still count in the error curves. The files share a day and cannot establish performance in independent storms. Recorded displacement can contain instrument filtering or delay.</p>' +
        explain(
          'Trace and model provenance',
          '<p>Derived means from Datawell displacement files in <a class="text-action" href="' +
            Study.sources[c.source].url +
            '" target="_blank" rel="noopener">waveTools · ' +
            c.source +
            '</a>. Copyright 2020 Leo, MIT. The selected model is ' +
            modelName.toLowerCase() +
            '. Each plotted value uses earlier samples only. The zero level is the archived heave datum. The clock label interprets the source seconds as Unix time.</p><p>The site names follow the source filenames. The three inputs are vertical, north and west displacements. A time-series filter was tuned with a February Brisbane record, then updated using only available pairs in June. No waveform here was reconstructed from a simulation.</p>',
        ),
    )
  $('station').onchange = (e) => {
    s.case = Number(e.target.value)
    s.t = 0
    refresh()
  }
  choose('model', s, 'model')
  choose('lead', s, 'lead', true)
  const obs = graph(
    'observed',
    [
      { points: zipSeries(times, c.heave_mean) },
      { points: zipSeries(times, prediction), dashed: true },
    ],
    {
      zone: [slice, end],
      title: 'Recorded and predicted displacement over time in metres',
      seek: (t) => playback?.jump(t),
      dx: $('observed').clientWidth < 470 ? 50 : 25,
    },
  )
  gaugeChart()
  const rm = summary.rmse
  graph(
    'orbitalSkill',
    [
      { points: zipSeries(D.orbital.leads_s, rm.raw_vector_rolling) },
      { points: zipSeries(D.orbital.leads_s, rm.local_rolling) },
    ],
    { title: 'Error in metres by lead time', positive: true, x: [0, 31], dx: 5 },
  )
  attachPlayer(s, times[0], times.at(-1), 1 / c.display_rate, (t) => {
    const j = Ocean.clamp(Math.round(t * c.display_rate) - c.offset, 0, times.length - 1)
    obs.move(times[j])
    put('observedAt', signed(c.heave_mean[j], 3))
    put('estimatedAt', signed(prediction[j], 3))
    put('errorAt', signed(prediction[j] - c.heave_mean[j], 3))
  })
  $('peak').title = 'Jump to crest'
  $('peak').setAttribute('aria-label', 'Jump to crest')
  $('peak').querySelector('span').textContent = 'Crest'
  $('scrub').setAttribute('aria-label', 'Seconds from crest')
  $('csv').onclick = () => {
    const rows = times.map((t, j) => [t, c.heave_mean[j], t - lead, prediction[j]])
    const meta = 'pair_end_s_from_crest,mean_heave_m,latest_issue_s_from_crest,mean_forecast_m'
    saveText(
      'Leviathan-' +
        c.source.replace('.csv', '') +
        '-' +
        s.model +
        '-' +
        c.leads[s.lead] +
        '.csv',
      [meta, ...rows.map((v) => v.join(','))].join('\n') + '\n',
      'text/csv',
    )
  }
}
const methodNames = {
  equation: 'Discovered equation',
  climate: 'Constant rate',
  logistic: 'Logistic regression',
  boosted: 'Boosted trees',
  rayleigh: 'Calibrated Rayleigh',
  rayleigh_raw: 'Raw Rayleigh',
  persistence: 'Persistence',
}
const stations = {
  brisbane: 'Brisbane',
  goldcoast: 'Gold Coast',
  mooloolaba: 'Mooloolaba',
  northmoretonbay: 'North Moreton Bay',
  townsville: 'Townsville',
  caloundra: 'Caloundra',
  bantry_bay: 'Bantry Bay',
  brandon_bay: 'Brandon Bay',
  smartbay_wave_buoy: 'SmartBay',
}
const trialTitle = {
  primary: '2 × Hs · 1 h',
  three: '2 × Hs · 3 h',
  six: '2 × Hs · 6 h',
  strict: '2.2 × Hs · 1 h',
  absolute: '4 m · 1 h',
}
const splitTitle = {
  transfer: 'New Queensland sites',
  later: 'Later Queensland years',
  ireland: 'Ireland',
}
function csvHistory(record) {
  const lines = record.past.map((row, i) =>
    [new Date((record.slot - 11 + i) * 1800000).toISOString().slice(0, 16), ...row].join(','),
  )
  return 'time,hs_m,hmax_m,tz_s,tp_s\n' + lines.join('\n')
}
function forecastPanel(s) {
  const data = D[s.job],
    test = data.tests[s.fold],
    m = test.methods[s.model],
    a = m.alerts[s.budget]
  const ref = data.model.reference
  const message =
    'Of ' +
    count(m.events) +
    ' qualifying windows, this rule caught ' +
    count(a.hits) +
    ' and missed ' +
    count(a.misses) +
    '.'
  const report = box(
    header('Held-out warnings', unit(count(m.n) + ' eligible reports')) +
      '<div class="figures">' +
      metric('Detected', pct(a.recall, 2), count(a.hits) + ' of ' + count(m.events), true) +
      metric('Precision', pct(a.precision, 2), count(a.alerts) + ' alerts') +
      metric('False alerts', count(a.false), fmt(7 * a.false_per_day, 2) + ' per eligible week') +
      metric('Base rate', pct(m.rate, 2), 'All windows') +
      '</div>' +
      '<p>' +
      message +
      ' The budget was set in 2016 and can be exceeded at new sites.</p>' +
      '<div class="line-top">' +
      header('Was risk calibrated?', unit('Percent of reports')) +
      '<div class="key">' +
      smallLegend('Observed event rate') +
      smallLegend('Perfect calibration', 1, true) +
      '</div>' +
      plotBox('reliability') +
      '<div class="hint"><span>Reported probability (%)</span><span>Higher than diagonal = underestimated</span></div></div>' +
      explain(
        'Read the calibration bins',
        table(
          ['Forecast range', 'Reports', 'Predicted', 'Observed'],
          m.reliability.map((b) => [
            pct(b.low, 2) + '–' + pct(b.high, 2),
            count(b.n),
            pct(b.reported, 2),
            pct(b.observed, 2),
          ]),
        ),
      ),
  )
  const required = box(
    header('What would it take?') +
      '<label for="wanted" class="control-label">Desired recall<output id="wantedOut"></output></label><input id="wanted" type="range" min="5" max="95" step="5" value="' +
      s.recall +
      '">' +
      '<div class="metric lead"><span>Minimum precision</span><strong id="needed"></strong></div>' +
      '<p>Required to achieve that recall at the selected false alert budget and the observed event rate.</p>' +
      '<div class="line-top">' +
      line('Minimum information', '<span id="bits"></span>') +
      line('Model log loss', fmt(m.log_loss, 5)) +
      line('Average precision', pct(m.average_precision, 2)) +
      '</div>' +
      notice('This is a requirement for a warning rule, not a measured limit of the ocean.') +
      explain(
        'Why bits?',
        '<p>Bits measure how much observing a warning tells us about the event. A detector that reaches the requested recall and false-positive budget must carry at least this much information about the binary outcome. The calculation uses the observed base rate and treats each eligible report as an opportunity.</p>',
      ),
  )
  const benchmark = box(
    header('Compare predictors', unit('Lower loss is better')) +
      table(
        ['Method', 'Log loss', 'Brier', 'Avg. precision'],
        Object.entries(test.methods)
          .sort((a, b) => a[1].log_loss - b[1].log_loss)
          .map(([name, v]) => [
            name === s.model ? '<b>' + methodNames[name] + '</b>' : methodNames[name],
            fmt(v.log_loss, 5),
            fmt(v.brier, 5),
            pct(v.average_precision, 2),
          ]),
      ) +
      '<p>Relative to ' +
      methodNames[ref].toLowerCase() +
      ', the equation’s reduction in log loss is ' +
      signed(test.intervals[0].point, 5) +
      ' with a 95% weekly block interval of ' +
      signed(test.intervals[0].lower, 5) +
      ' to ' +
      signed(test.intervals[0].upper, 5) +
      '.</p>',
  )
  const geographic = box(
    header('Where did risk change?') +
      table(
        ['Station', 'Reports', 'Observed', 'Equation'],
        Object.entries(test.by_site).map(([st, v]) => [
          stations[st],
          count(v.n),
          pct(v.rate, 2),
          pct(v.equation, 2),
        ]),
      ) +
      '<p>Measured rates and average probabilities can differ across instruments, sites and seasons. Each equation was selected before scoring these records.</p>' +
      explain(
        'Selection and test',
        '<p>The model generator screened ' +
          count(data.model.search.candidates) +
          ' expressions, then used 2015 to choose a compact formula. The comparison method also came from 2015. The 2016 record fixed probabilities and alert thresholds. The new sites and Irish records were excluded from training, selection and calibration.</p><p>Histories contain twelve uninterrupted half-hourly reports. The target is the maximum in the report ' +
          fmt(data.offset / 2, 0) +
          ' hours later. The actual wave can occur within that reporting window. Processing latency would reduce warning time.</p>',
      ) +
      explain(
        'Fitted equation',
        '<p class="formula">' +
          data.model.formula +
          '</p><p>Each z is standardized on the fit period and clipped to five standard deviations. The equation gives log odds, which convert to probability by applying the logistic function.</p>' +
          Object.entries(data.model.search.symbols)
            .map(([k, v]) => '<p><b>' + k + '</b> · ' + v + '</p>')
            .join(''),
      ),
  )
  const demo = box(
    header('Can a good score be misleading?', unit('North Sea · K14')) +
      '<div class="metric-pair">' +
      metric(
        'Adjacent rows allowed',
        pct(D.overlap.islands.methods.adjacent.metrics.average_precision, 2),
        'Average precision',
      ) +
      metric(
        'Neighborhood removed',
        pct(D.overlap.islands.methods.blocked.metrics.average_precision, 2),
        'Same queries',
      ) +
      '</div>' +
      '<p>Nearby rows share a ten-minute target. A nearest-neighbor method can recover nearly the same event. Removing adjacent donors from each of ' +
      D.overlap.islands.strata +
      ' blocks exposes how little of that score transfers.</p>' +
      line('Rows above threshold', count(D.overlap.positive_rows)) +
      line('Contiguous positive runs', count(D.overlap.positive_runs)) +
      notice('A run is a sequence of rows, not necessarily a single physical wave.'),
  )
  const extension = D.followup
  const fresh = box(
    header('Did more thresholds help?', unit('Queensland · 2019')) +
      '<p>A second experiment shared information between ordinary and rare maxima. It was evaluated on ' +
      count(extension.counts[2]) +
      ' later windows from known sites.</p>' +
      table(
        ['Model', 'Log loss', 'Average precision'],
        [
          ['single', 'Single threshold'],
          ['pooled', 'Seven thresholds'],
          ['trees', 'Boosted trees'],
          ['frozen', 'First equation'],
        ].map(([k, name]) => [
          name,
          fmt(extension.tests[k].log_loss, 5),
          pct(extension.tests[k].average_precision, 2),
        ]),
      ) +
      '<p>The seven-level model improved on the frozen equation. The single-threshold refit did better still.</p>',
  )
  const preview = box(
    header('Try a six-hour history', unit('Local calculation')) +
      '<p>Paste the last twelve consecutive half-hourly reports. The example is synthetic. Only the generated equation is run here. Inputs stay on this device.</p>' +
      '<div class="import-form"><textarea id="history" aria-label="Six-hour report history" rows="6" spellcheck="false"></textarea><div><div id="probability" role="status"></div><div class="filters">' +
      labelButton('calculate', 'Evaluate history', null, 'outline') +
      labelButton('restore', 'Restore example', null, 'text-action') +
      '</div></div></div>',
  )
  return (
    split(report, required) +
    episodePanel(s, test) +
    pair(benchmark, geographic) +
    pair(demo, fresh) +
    preview
  )
}
pages.forecasts = (s) => {
  if (s.section === 'coast') {
    coastScreen(s)
    return
  }
  if (s.section === 'ireland') {
    deadlineScreen(s)
    return
  }
  if (s.section === 'onsets') {
    onsetPage(s)
    return
  }
  const data = D[s.job],
    test = data.tests[s.fold],
    m = test.methods[s.model]
  const statement =
    s.job === 'absolute'
      ? 'The absolute test asks whether a 4 m wave occurs, whatever the sea state.'
      : 'The relative test compares the maximum with the significant height in the same future record.'
  $('content').innerHTML =
    intro('Forecast trials', statement, alertTabs(s)) +
    '<div class="filters filterline">' +
    select('job', 'Event and offset', Object.entries(trialTitle), s.job) +
    select('fold', 'Test set', Object.entries(splitTitle), s.fold) +
    select('method', 'Model', Object.entries(methodNames), s.model) +
    select(
      'budget',
      'False alert budget',
      [
        ['1', '1 per day'],
        ['7', '1 per week'],
        ['30', '1 per 30 days'],
      ],
      s.budget,
    ) +
    '</div>' +
    forecastPanel(s)
  setupAlertTabs()
  for (const [id, key] of [
    ['fold', 'fold'],
    ['job', 'job'],
    ['method', 'model'],
    ['budget', 'budget'],
  ])
    choose(id, s, key)
  const xy = m.reliability.map((b) => [b.reported * 100, b.observed * 100])
  const top = Math.max(5, Math.ceil(Math.max(...xy.flat()) / 5) * 5)
  graph(
    'reliability',
    [
      {
        points: [
          [0, 0],
          [top, top],
        ],
        color: Plot.palette[1],
        dashed: true,
      },
      { points: xy, color: Plot.palette[0], dots: true },
    ],
    {
      title: 'Observed event rate vs forecast probability in percent',
      x: [0, top],
      y: [0, top],
      dx: top / 4,
    },
  )
  function need() {
    const limits = Instrument.necessary(m.rate, s.recall / 100, +s.budget)
    put('wantedOut', s.recall + '%')
    put('needed', pct(limits.precision, 2))
    put('bits', fmt(limits.bits, 4) + ' bits')
  }
  $('wanted').oninput = (e) => {
    s.recall = Number(e.target.value)
    need()
  }
  need()
  function evaluateHistory() {
    try {
      const result = Instrument.issue(Instrument.parseTable($('history').value), data.model)
      $('probability').innerHTML = metric(
        'Estimated probability',
        pct(result.probability, 3),
        'Research model · no live warning',
        true,
      )
    } catch (e) {
      put('probability', e.message)
    }
  }
  function restore() {
    delete s.custom
    $('history').value = csvHistory(test.replay)
    evaluateHistory()
  }
  $('restore').onclick = restore
  $('calculate').onclick = evaluateHistory
  $('history').oninput = () => {
    s.custom = $('history').value
    put('probability', 'Evaluate to update the estimate.')
  }
  if (s.custom !== undefined) {
    $('history').value = s.custom
    evaluateHistory()
  } else restore()
}
