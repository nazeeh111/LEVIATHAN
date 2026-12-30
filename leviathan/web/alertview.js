'use strict'
const onsetNames = {
  paired_cdf: 'Paired distributions',
  trees: 'Boosted trees',
  height: 'Present height',
  logistic: 'Direct logistic',
  rayleigh: 'Rayleigh',
}
const holdoutNames = {
  early: 'Earlier years · 2001–04',
  later: 'Later years · 2017–18',
  transfer: 'New sites · 2017–18',
  ireland: 'Ireland · 2021–22',
}

function alertTabs(s) {
  return tabs(
    'alertMode',
    [
      ['windows', 'Future records'],
      ['onsets', 'First exceedance'],
      ['coast', 'Queensland'],
      ['ireland', 'Irish timing'],
    ],
    s.section,
  )
}
function setupAlertTabs() {
  pick('alertMode', (v) => {
    location.hash = v === 'windows' ? 'forecasts' : 'forecasts/' + v
  })
}
function episodePanel(s, test) {
  const methods = Object.entries(test.episodes)
  const recent = s.job === 'absolute' && s.fold === 'transfer'
  const countTimes = Study.checks.alerts.first
  const note = recent
    ? '<p>The trees hit no first target exactly. Of the successful alerts for later targets, ' +
      count(countTimes.before) +
      ' went out before the cluster began, ' +
      count(countTimes.concurrent) +
      ' at its first report and ' +
      count(countTimes.later) +
      ' later.</p>'
    : '<p>A warning can hit a later report after a storm is already underway. The separate onset trial requires six hours below 4 m before the first exceeding report.</p>'
  return box(
    header('Was it the first high report?', link('forecasts/onsets', 'Test first warnings')) +
      table(
        ['Weekly rule', 'Positive windows hit', 'Clusters hit', 'First slots hit'],
        methods.map(([key, r]) => {
          const m = test.methods[key]
          return [
            methodNames[key],
            count(m.alerts['7'].hits) + ' / ' + count(m.events),
            count(r.hit_episodes) + ' / ' + count(r.episodes),
            count(r.onset_hits) + ' / ' + count(r.episodes),
          ]
        }),
      ) +
      note +
      '<small>Fixed weekly rules for the equation and the selected comparator. Positive eligible reports at one station belong to a cluster until the gap exceeds six hours.</small>',
  )
}
function leadBars(offsets) {
  const top = Math.max(1, ...offsets)
  return (
    '<div class="lead-bars" role="img" aria-label="Correct warnings by report offset">' +
    offsets
      .map(
        (n, i) =>
          '<div><span>' +
          count(n) +
          '</span><i style="height:' +
          Math.round((n * 104) / top) +
          'px"></i><small>' +
          fmt((i + 2) / 2, i % 2) +
          ' h</small></div>',
      )
      .join('') +
    '</div>'
  )
}
function onsetPage(s) {
  const source = D.onsets,
    result = source.results[s.onsetFold],
    model = s.onsetModel
  const method = result.methods[model],
    selected = result.methods[source.reference]
  const interval = result.intervals[0]
  const body = box(
    header('Correct warnings by lead', unit('First report ≥ 4 m')) +
      '<div class="figures">' +
      metric(
        'Onsets caught',
        count(method.hits) + ' / ' + count(result.onsets),
        pct(method.recall) + ' recall',
        true,
      ) +
      metric('Precision', pct(method.precision), count(method.alerts) + ' alerts') +
      metric(
        'False alerts',
        count(method.false),
        fmt(method.false_per_week, 2) + ' per eligible week',
      ) +
      '</div>' +
      leadBars(method.offsets) +
      '<p>Each bar counts unique onsets. Lead is measured to the report timestamp. An individual wave may arrive earlier.</p>' +
      explain(
        'How is a warning scored?',
        '<p>The previous twelve reports must each be below the absolute threshold. A warning promises the first 4 m report in one to three hours. Each alert starts a six-hour cooldown. A first exceedance after half an hour is too soon to count. An unresolved gap also costs a false alert.</p><p>Every onset counts toward recall, including those that had no eligible warning opportunity. Probability scores require a complete follow-up.</p>',
      ),
  )
  const costs = box(
    header('Misses and cost', unit('2016 cutoff')) +
      metric(
        'Onsets missed',
        count(result.onsets - method.hits),
        count(result.onsets - result.addressable) + ' with no eligible issue',
        true,
      ) +
      '<div class="line-top">' +
      line('Too late', count(method.too_late)) +
      line('Unresolved gap', count(method.unscored)) +
      line('Other false calls', count(method.false - method.too_late - method.unscored)) +
      line('Eligible issues', count(result.opportunities)) +
      line('Complete follow-up', count(result.complete)) +
      line('Alert above', pct(method.threshold, 3)) +
      '</div>' +
      notice(
        'The budget was one false call per 336 eligible reports. These data ' +
          (method.false_per_week > 1 ? 'exceeded' : 'met') +
          ' the example budget.',
      ),
  )
  const rank = box(
    header('Which rule helped?', unit('Whole test period')) +
      table(
        ['Method', 'Hits', 'False', 'Log loss', 'Average precision'],
        Object.entries(result.methods)
          .sort((a, b) => a[1].loss - b[1].loss)
          .map(([k, r]) => [
            k === model ? '<b>' + onsetNames[k] + '</b>' : onsetNames[k],
            count(r.hits),
            count(r.false),
            fmt(r.loss, 5),
            pct(r.average_precision, 2),
          ]),
      ) +
      '<p>The paired model’s gain over ' +
      onsetNames[source.reference].toLowerCase() +
      ' is ' +
      signed(selected.loss - result.methods.paired_cdf.loss, 6) +
      ' in log loss. Its 95% weekly block interval runs from ' +
      signed(interval.lower, 6) +
      ' to ' +
      signed(interval.upper, 6) +
      '.</p>',
  )
  const plan = box(
    header('A test in an earlier archive') +
      '<p>A model trained on 2005–2014 was recalibrated in 2015. Costs were selected on 2016. Every distinct alert threshold was checked independently.</p>' +
      '<p>We then tested the method on 2001–2004. It could not have operated then. The other test periods had been used for the record-level study.</p>' +
      '<p><strong>The candidate failed its test.</strong> A few more detected starts did not establish an advantage over boosted trees in probability loss.</p>' +
      explain(
        'How do paired distributions work?',
        '<p>Estimate how likely the next report is to stay below 4 m. Subtract the probability that all six future reports remain below 4 m. The difference targets a first exceedance one to three hours away. The model learns related distributions in separate groups of training years.</p>',
      ),
  )
  $('content').innerHTML =
    intro(
      'Forecast trials',
      'Can a warning arrive before the first 4 m report after six quiet hours?',
      alertTabs(s),
    ) +
    '<div class="filters filterline">' +
    select('onsetFold', 'Test period', Object.entries(holdoutNames), s.onsetFold) +
    select('onsetModel', 'Method', Object.entries(onsetNames), model) +
    '</div>' +
    split(body, costs) +
    pair(rank, plan)
  setupAlertTabs()
  choose('onsetFold', s, 'onsetFold')
  choose('onsetModel', s, 'onsetModel')
}
function gaugePanel() {
  const a = D.yura,
    b = a.models,
    j = a.horizons.indexOf(5)
  const original = b.local_selected.test_rmse[j],
    extra = b.array_selected.test_rmse[j]
  const chart = box(
    header('Three gauges at Yura', unit('Archived · 1 Hz')) +
      '<div class="key">' +
      smallLegend('Three gauges') +
      smallLegend('Local only', 1, true) +
      smallLegend('Delayed neighbors', 2) +
      '</div>' +
      plotBox('yuraError') +
      '<div class="hint"><span>Seconds ahead</span><span>Root mean square error in metres</span></div>' +
      '<p>One day of three synchronized records. The last quarter was held out after a gap. At 30 s the added gauges no longer reduce error.</p>',
  )
  const test = box(
    header('What did distance buy?', unit('5 s lead')) +
      '<div class="metric-pair">' +
      metric('One gauge', num(original, 'm', 3), 'Forecast error') +
      metric('Three gauges', num(extra, 'm', 3), pct(1 - extra / original) + ' lower', true) +
      '</div>' +
      line('Test times', count(a.counts[2])) +
      line('Water depth', num(a.depth, 'm', 0)) +
      '<p>Slowing the neighboring signals by ten minutes tests whether the timing matters. This calculation uses the archived signal as delivered to the model.</p>' +
      link('sensors', 'Check the clocks on four buoys'),
  )
  return pair(chart, test)
}
function gaugeChart() {
  const d = D.yura,
    m = d.models
  graph(
    'yuraError',
    ['array_selected', 'local_selected', 'delayed'].map((k, i) => ({
      points: zipSeries(d.horizons, m[k].test_rmse),
      dashed: i === 1,
      dots: true,
    })),
    { title: 'Yura forecast error versus time ahead', positive: true, x: [0, 60], dx: 10 },
  )
}
