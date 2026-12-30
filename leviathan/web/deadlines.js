'use strict'
function deadlineChart(last, cut) {
  const x = (minutes) => 45 + (minutes + 60) * 4.3
  const axis = [-60, -30, 0, 30, 60]
    .map(
      (t) =>
        '<path d="M' +
        x(t) +
        ' 13v133" stroke="#45464b"/><text x="' +
        x(t) +
        '" y="167">' +
        signed(t, 0) +
        '</text>',
    )
    .join('')
  const marker = (at, y, label, color) => {
    const anchor = at < -25 ? 'start' : at > 25 ? 'end' : 'middle'
    return (
      '<circle cx="' +
      x(at) +
      '" cy="' +
      y +
      '" r="5" fill="' +
      color +
      '"/><text fill="' +
      color +
      '" text-anchor="' +
      anchor +
      '" x="' +
      x(at) +
      '" y="' +
      (y - 12) +
      '">' +
      label +
      '</text>'
    )
  }
  const release = Math.max(0, cut)
  return (
    '<svg viewBox="0 0 600 179" role="img" aria-label="Typical chronology of local and remote reports, forecast release and target">' +
    '<g fill="#b4b5bc" font-size="14" text-anchor="middle">' +
    axis +
    '<rect x="' +
    x(release) +
    '" y="13" width="' +
    (x(60) - x(release)) +
    '" height="133" fill="#7ce6d7" opacity=".06"/>' +
    '<path d="M45 46H561M45 92H561M45 137H561" stroke="#60616a"/>' +
    marker(last, 46, 'Remote ' + signed(last, 0) + ' min', '#7ce6d7') +
    marker(0, 92, 'Local report', '#eee') +
    marker(release, 137, 'Issue ' + signed(release, 0) + ' min', '#eee') +
    marker(60, 137, 'Target', '#7ce6d7') +
    '</g></svg>'
  )
}
function deadlineScreen(s) {
  const site = D.amets.models[s.berth],
    wait = Study.checks.waiting.results[s.berth]
  const cuts = [-30, -5, 0, 5, 10],
    reference = site.config.paired
  const names = {
    ...coastLabels,
    autoregression: 'Local autoregression',
    physical_ridge: 'Directional ridge',
    physical_trees: 'Directional trees',
    physical_blend: 'Directional blend',
  }
  const view = site.deadlines[s.cut],
    earlier = site.deadlines[0],
    key = s.irishModel
  const a = view.models[key],
    b = earlier.models[key],
    events = a.onsets
  const methodLabels = Object.keys(view.models).map((k) => [
    k,
    names[k] + (k === reference ? ' · selected' : ''),
  ])
  const scene = box(
    header('Which report can be used?', unit('Minutes relative to local report')) +
      deadlineChart(-view.ages[1], s.cut) +
      '<div class="figures">' +
      metric(
        'Nominal lead',
        num(60 - Math.max(0, s.cut), 'min', 0),
        'To the target report',
        true,
      ) +
      metric('Changed histories', count(view.changed), 'Compared with issuing now') +
      metric('Local fallback', count(view.fallback), 'Out of ' + count(site.eligible)) +
      '</div>' +
      '<p>The remote mark shows the median newest usable report. A negative cutoff makes the remote input older. A positive cutoff delays the forecast. Every setting predicts the same one-hour report.</p>' +
      explain(
        'Which clocks are known?',
        '<p>The two Irish stations are about ' +
          fmt(site.config.distance_m / 1000) +
          ' km apart. A’s reports shifted from around minute 22 or 52 to 05 or 35 during March. B usually reported at 02 or 32. Waiting five minutes can make a reading available in one direction only.</p><p>The replay assumes immediate delivery at the recorded UTC timestamp. The averaging window, reporting delay and link reliability at sea are unresolved. These lead times do not locate individual waves.</p>',
      ),
  )
  const score = box(
    header('Forecast error', unit('Significant wave height')) +
      '<div class="figures">' +
      metric('Selected cutoff', num(a.rmse * 100, 'cm', 3), 'Root mean squared error', true) +
      metric('Issue now', num(b.rmse * 100, 'cm', 3), 'Same trained model') +
      '</div>' +
      line('Change in RMSE', signed((a.rmse / b.rmse - 1) * 100, 2) + '%') +
      line('Mean absolute error', num(a.mae * 100, 'cm', 3)) +
      line('Scored reports', count(site.scored)) +
      line('Missing target', count(site.eligible - site.scored)) +
      line('March', num(a.march * 100, 'cm', 3)) +
      line('April to August', num(a.later * 100, 'cm', 3)) +
      '<p>Fit on September–December 2021. Choose on January and February 2022. Test on March–August 2022. Timing and season changed together.</p>',
  )
  const chart = box(
    header('The price of waiting', unit('RMSE · cm')) +
      table(
        ['Remote cutoff', 'Nominal lead', 'Error', 'New histories'],
        cuts.map((c) => {
          const row = site.deadlines[c]
          return [
            (c === s.cut ? '<b>' : '') + signed(c, 0) + ' min' + (c === s.cut ? '</b>' : ''),
            60 - Math.max(c, 0) + ' min',
            fmt(row.models[key].rmse * 100, 3),
            count(row.changed),
          ]
        }),
      ) +
      '<p>The local feed is held fixed. Every paired method reuses the same coefficients at every cutoff. Missing remote histories fall back to the local three-report mean.</p>' +
      header('First 3 m sea after a quiet period') +
      '<div class="metric-pair">' +
      metric(
        'First reports hit',
        events.hits + ' / ' + events.starts,
        count(events.misses) + ' missed',
      ) +
      metric(
        'False per 336',
        fmt(events.false_per_336, 3),
        count(events.false) + ' false · ' + count(events.unresolved) + ' unresolved',
      ) +
      '</div>' +
      '<p>Test only after twelve subthreshold reports. An exceedance 30 minutes after the local report is too early for this rule. The calibration budget allowed one false alert per 336 eligible issues. The selected test ' +
      (events.false_per_336 > 1 ? 'exceeds' : 'meets') +
      ' that budget.</p>' +
      notice(
        'This threshold concerns significant sea height. Neither file contains usable individual maximum wave heights.',
      ),
  )
  const bench = box(
    header('Competing forecasts', unit('Matched times · cm')) +
      table(
        ['Method', 'RMSE', 'Absolute error'],
        Object.entries({ ...site.local, ...view.models })
          .sort((a, b) => a[1].rmse - b[1].rmse)
          .map(([k, q]) => [
            k === key ? '<b>' + names[k] + '</b>' : names[k],
            fmt(100 * q.rmse, 3),
            fmt(100 * q.mae, 3),
          ]),
      ) +
      '<p>The calibration period selected ' +
      names[site.config.local].toLowerCase() +
      ' and ' +
      names[reference].toLowerCase() +
      '. The immediate directional blend at B caught six starts with 17 false alerts. The delayed directional ridge caught six with 20.</p>',
  )
  const proof = box(
    header('Was the improvement consistent?', unit('Fixed · directional ridge at +5 min')) +
      table(
        ['Reference', '7-day blocks', '28-day blocks'],
        ['immediate', 'stale', 'mean3', 'blend'].map((k) => [
          { immediate: 'Issue now', stale: 'Remote −30 min' }[k] || names[k],
          ...site.comparisons[k].map(
            (v) => signed(10000 * v.lower) + ' to ' + signed(10000 * v.upper),
          ),
        ]),
      ) +
      '<p>Each interval covers the reduction in mean squared error in cm² under 2,500 paired resamples. Positive values favor waiting. Only seven 28-day blocks contribute.</p>' +
      line('Wait versus issue now', site.wait_supported ? 'Supported' : 'Unresolved') +
      line(
        'Versus all local and stale controls',
        site.sensor_supported ? 'Supported' : 'Unresolved',
      ) +
      '<p>The planned primary comparison was the five-minute wait at B. These intervals hold the preselected model and deadline fixed as you change the controls.</p>',
  )
  const late = Study.checks.delivery.sites[s.berth].variants
  const variant = late[s.latency]
  const held = variant.delayed,
    refit = Study.checks.ablate.sites[s.berth].comparisons
  const timing = box(
    header('How long can transmission take?', unit('Fixed strategy · five-minute wait')) +
      '<label class="control-label" for="txLag">Assumed remote delay<output>' +
      s.latency +
      ' min</output></label>' +
      '<input type="range" min="0" max="5" step="1" id="txLag" value="' +
      s.latency +
      '">' +
      '<div class="metric-pair">' +
      metric('Changed histories', count(variant.changed), 'Versus immediate, zero delay') +
      metric('After waiting', num(held.rmse * 100, 'cm', 3), 'Root mean squared error') +
      '</div>' +
      line('Issue now with same delay', num(variant.immediate.rmse * 100, 'cm', 3)) +
      line('First reports hit', held.hits + ' / ' + events.starts) +
      line('False or unresolved alerts', count(held.false + held.unresolved)) +
      table(
        ['Gain in cm²', '95% paired interval'],
        variant.vs_matched.map((v) => [
          v.days + ' days',
          signed(10000 * v.lower) + ' to ' + signed(10000 * v.upper),
        ]),
      ) +
      '<p>Assume a constant delivery delay on the remote feed only. The local feed stays timely. Positive values favor waiting over issuing immediately with the same delay. This is a follow-up on the same observations.</p>' +
      notice(
        'At B, 6,095 changed histories ended exactly three minutes after the local reference. Even a three-minute delivery lag pushes those readings past the five-minute deadline.',
      ),
  )
  const alternate = box(
    header('Could a simpler model match it?', unit('Follow-up · errors in cm')) +
      table(
        ['Method', 'Now', 'Wait 5 min'],
        [
          ...Object.entries({
            selected: 'Directional ridge',
            direct: 'Fit height directly',
            without_direction: 'No remote direction',
            latest: 'Latest remote height',
          }).map(([k, label]) => [
            label,
            fmt(100 * refit[k].immediate, 4),
            fmt(100 * refit[k].after, 4),
          ]),
          [
            'Two-buoy blend',
            fmt(100 * earlier.models.raw_blend.rmse, 4),
            fmt(100 * site.deadlines[5].models.raw_blend.rmse, 4),
          ],
        ],
      ) +
      '<p>All rows assume immediate transmission. The first, third and fourth predict a change from the current height. Fitting the future height directly changes the regularization.</p>' +
      '<p>At B, the immediate two-buoy blend almost matches the delayed directional ridge. The propagation estimate uses the newest remote height in 7,310 of 7,313 available delayed histories. The experiment cannot establish that the signal traveled from one instrument to the other.</p>' +
      '<p>The original comparison only asked whether waiting helped the same chosen model. These tests revisit the same months after that decision.</p>',
  )
  const fast = box(
    header('Can we release earlier?', unit('Follow-up · fixed +5 min forecast')) +
      '<div class="figures">' +
      metric(
        'Average wait',
        num(wait.total_wait / wait.issues, 'min', 2),
        'Instead of five minutes',
        true,
      ) +
      metric(
        'Same histories',
        count(wait.same_as_fixed) + ' / ' + count(wait.issues),
        'Matched on every issue',
      ) +
      '</div>' +
      table(
        ['Release delay', 'Issues'],
        Object.entries(wait.wait_minutes).map(([d, n]) => [d + ' min', count(n)]),
      ) +
      '<p>Assume ordered, immediate delivery and gaps of at least 20 minutes. Issue as soon as the last report plus 20 minutes falls after the cutoff. Otherwise wait for a report or the cutoff itself.</p>' +
      line('Smallest observed remote gap', wait.min_gap + ' min') +
      notice(
        'This rule uses a spacing assumption checked on the archive. A live feed would have to guarantee it.',
      ),
  )
  $('content').innerHTML =
    intro(
      'Forecast trials',
      'Is a fresher report worth five minutes of warning time?',
      alertTabs(s),
    ) +
    '<div class="filters filterline">' +
    select(
      'berth',
      'Forecast at',
      [
        ['amets_b', 'AMETS Berth B'],
        ['amets_a', 'AMETS Berth A'],
      ],
      s.berth,
    ) +
    select(
      'cut',
      'Remote cutoff',
      cuts.map((v) => [v, signed(v, 0) + ' min']),
      s.cut,
    ) +
    select('irishModel', 'Two-buoy model', methodLabels, key) +
    '</div>' +
    split(scene, score) +
    pair(chart, bench) +
    pair(timing, alternate) +
    pair(proof, fast)
  setupAlertTabs()
  choose('berth', s, 'berth')
  $('txLag').oninput = (e) => {
    s.latency = Number(e.target.value)
    $('txLag').previousElementSibling.querySelector('output').textContent = s.latency + ' min'
  }
  $('txLag').onchange = () => refresh()
  choose('cut', s, 'cut', true)
  choose('irishModel', s, 'irishModel')
}
