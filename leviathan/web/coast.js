'use strict'
const coastLabels = {
  persistence: 'Last report',
  mean3: 'Three-report mean',
  ridge: 'Local ridge',
  trees: 'Local trees',
  blend: 'Local blend',
  raw_ridge: 'Two-buoy ridge',
  raw_trees: 'Two-buoy trees',
  raw_blend: 'Two-buoy blend',
  transport: 'Directional discrepancy',
  half_hour: 'Remote 30 min old',
  six_hours: 'Remote 6 h old',
  direct_logit: 'Local event logit',
  direct_trees: 'Local event trees',
  raw_direct_logit: 'Paired event logit',
  raw_direct_trees: 'Paired event trees',
}
const beaches = { caloundra: 'Caloundra', northmoretonbay: 'North Moreton Bay' }
function coastScreen(s) {
  const results = D.coast.models
  const site = s.receive,
    source = Object.keys(beaches).find((k) => k !== site)
  const row = results[site + '-' + s.hours],
    ref = row.config.reference
  const board = row.methods,
    a = board.transport.rmse,
    b = board[ref].rmse
  const leads = [1, 2, 4, 6]
  const response = box(
    header('Significant wave height', unit('Test years · 2015 and 2016')) +
      '<div class="figures">' +
      metric('Paired model', num(100 * a, 'cm', 2), 'Root mean square error', true) +
      metric('Local reference', num(100 * b, 'cm', 2), coastLabels[ref]) +
      metric('Error change', signed(100 * (a / b - 1), 2) + '%', count(row.scored) + ' reports') +
      '</div>' +
      '<div class="key">' +
      smallLegend('Directional discrepancy') +
      smallLegend('Local reference', 1, true) +
      smallLegend('Two-buoy ridge', 2) +
      '</div>' +
      plotBox('coastLine') +
      '<div class="hint"><span>Hours between reports</span><span>Forecast error (cm)</span></div>' +
      '<p>Local reference selection uses the second half of 2014 and is repeated by horizon. Every method is scored at the same times within each comparison.</p>',
  )
  const intervals = row.gains_m2[s.reference]
  const uncertainty = box(
    header('What changed?', unit('Paired test')) +
      select(
        'pairedMethod',
        'Compare with',
        Object.entries(coastLabels).filter(([k]) => k in row.gains_m2),
        s.reference,
      ) +
      '<div class="line-top">' +
      metric(
        'Reduction in squared error',
        signed(intervals[0].point * 10000, 2) + ' ' + unit('cm²'),
        'Positive favors the directional model',
        true,
      ) +
      '</div>' +
      table(
        ['Time block', '95% interval (cm²)'],
        intervals.map((q) => [
          q.days + ' days',
          signed(q.lower * 10000, 2) + ' to ' + signed(q.upper * 10000, 2),
        ]),
      ) +
      '<p>The interval ' +
      (intervals.some((v) => v.lower <= 0 && v.upper >= 0)
        ? 'includes zero at one or both block lengths.'
        : 'excludes zero at both block lengths.') +
      ' The same storm can affect many reports.</p>' +
      notice(
        'Only Caloundra at one hour was the primary comparison. The periods and sensor characteristics limit transfer.',
      ),
  )
  const challenge = box(
    header('Did timing matter?', unit('Errors in cm')) +
      table(
        ['Model', 'Both years', '2015', '2016'],
        Object.entries(board)
          .sort((x, y) => x[1].rmse - y[1].rmse)
          .map(([k, v]) => [
            k === 'transport' ? '<b>' + coastLabels[k] + '</b>' : coastLabels[k],
            fmt(v.rmse * 100, 3),
            ...v.by_year.map((n) => fmt(n * 100, 3)),
          ]),
      ) +
      '<p>The model estimates a travel time from peak period, direction and depth. A history from ' +
      beaches[source] +
      ' contributes a discrepancy with the local height. A separate fit tests the same calculation with delayed observations.</p>' +
      explain(
        'Reading the test',
        '<p>Each report supplies height, maximum, peak and zero-crossing periods and, when available, the peak direction. Estimated buoy separation is ' +
          fmt(D.coast.distance_m / 1000, 2) +
          ' km. Current weather can affect both locations. The results cannot identify a particular travelling wave.</p>' +
          '<p>Models fit up to June 2014. The following six months fix comparator choice and probability thresholds. The test includes ' +
          count(row.eligible) +
          ' eligible reports, ' +
          count(row.missing) +
          ' without a valid target. The primary signal improved on local methods and stale controls. Its advantage over direct use of two histories was inconclusive.</p>',
      ),
  )
  const one = results[site + '-2'],
    cost = one.hazard[s.eventRule],
    signal = cost.decision,
    clusters = cost.episodes
  const warnings = box(
    header('Does the gain buy a warning?', unit('Fixed · 4 m at 1 h')) +
      select(
        'eventRule',
        'Rule',
        Object.keys(one.hazard).map((k) => [k, coastLabels[k]]),
        s.eventRule,
      ) +
      '<div class="figures">' +
      metric('Hits', signal.hits + ' / ' + one.events, pct(signal.recall) + ' recall') +
      metric(
        'False per week',
        fmt(cost.false_per_week_with_unresolved, 2),
        'Including unresolved',
      ) +
      '</div>' +
      line('False alerts', count(signal.false)) +
      line('Unresolved', count(cost.unresolved)) +
      line('First cluster reports hit', clusters.onset_hits + ' / ' + clusters.episodes) +
      line('Precision on scored alerts', pct(signal.precision, 1)) +
      line('Positive calibration reports', count(one.config.calibration_events)) +
      '<p>Each threshold was set for at most one false alert per 336 eligible reports. This rule ' +
      (cost.false_per_week_with_unresolved > 1 ? 'exceeded' : 'met') +
      ' the example budget in the test period.</p>' +
      notice(
        'A 4 m maximum can occur in an ordinary high sea. This test concerns an absolute threshold, regardless of the surrounding height.',
      ),
  )
  $('content').innerHTML =
    intro(
      'Forecast trials',
      'Can one buoy warn another? Test a neighboring signal against its own delay.',
      alertTabs(s),
    ) +
    '<div class="filters filterline">' +
    select('receive', 'Forecast at', Object.entries(beaches), s.receive) +
    select(
      'hours',
      'Report offset',
      leads.map((v) => [v, fmt(v / 2, v === 1 ? 1 : 0) + ' h']),
      s.hours,
    ) +
    unit(beaches[source] + ' → ' + beaches[site]) +
    '</div>' +
    split(response, uncertainty) +
    pair(challenge, warnings)
  setupAlertTabs()
  choose('receive', s, 'receive')
  choose('hours', s, 'hours', true)
  choose('pairedMethod', s, 'reference')
  choose('eventRule', s, 'eventRule')
  const curve = (type) =>
    leads.map((h) => {
      const value = results[site + '-' + h]
      return [
        h / 2,
        100 * value.methods[type === 'reference' ? value.config.reference : type].rmse,
      ]
    })
  const plot = graph(
    'coastLine',
    ['transport', 'reference', 'raw_ridge'].map((k, i) => ({
      points: curve(k),
      dots: true,
      dashed: i === 1,
    })),
    {
      title: 'Height forecast RMSE versus report offset',
      x: [0, 3],
      xTicks: [0.5, 1, 2, 3],
      positive: true,
      seek: (v) => {
        s.hours = leads.reduce((x, y) => (Math.abs(x - 2 * v) < Math.abs(y - 2 * v) ? x : y))
        refresh()
      },
    },
  )
  watch(() => plot.move(s.hours / 2))
}
