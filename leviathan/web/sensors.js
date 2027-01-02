'use strict'
const signalNames = {
  hybrid: 'Hybrid array',
  physical: 'Array physics',
  local_physical: 'Local physics',
  empirical: 'Direct array',
  local: 'Local heave',
  heave_array: 'Array heave',
  local_motion: 'Local motion',
  persistence: 'Last grid sample',
  zero: 'Zero',
  delayed: 'Delayed 25 · uncorrected',
}
const sensorNav = (s) =>
  tabs(
    'sensorMode',
    [
      ['clocks', 'Clocks'],
      ['place', 'Place gauges'],
      ['cross', 'Crossed lines'],
      ['design', 'Array design'],
      ['limits', 'Limits'],
      ['stress', 'Model test'],
    ],
    s.section,
  )
const clockDigits = (n) => String(n).padStart(2, '0') // taste-skill-ignore UTC clock fields are always two digits
const secondsUTC = (hour, t) => [hour, Math.floor(t / 60), t % 60].map(clockDigits).join(':')
function utcTracks(burst, dt) {
  const box = $('tracks')
  const width = Math.max(235, box.clientWidth || 620)
  const small = width < 430
  const offset = burst.median_from_first
  const head = Math.max(...offset)
  const lead = burst.lead[dt].per_device_median_s
  const min = -10,
    max = dt <= 5 ? 6 : 16
  const x = (t) => 46 + ((width - 99) * (t - min)) / (max - min)
  const line = (a, b, c, d, color, more = '') =>
    '<path d="M' + a + ' ' + b + ' L' + c + ' ' + d + '" stroke="' + color + '" ' + more + ' />'
  const note = (q, r, text, align = 'middle', fill = '#b4b5bc') =>
    '<text x="' +
    q +
    '" y="' +
    r +
    '" fill="' +
    fill +
    '" text-anchor="' +
    align +
    '">' +
    text +
    '</text>'
  const ticks = small
    ? max === 6
      ? [-8, -4, 0, 4]
      : [-8, 0, 8, 16]
    : max === 6
      ? [-8, -6, -4, -2, 0, 2, 4, 6]
      : [-8, -4, 0, 4, 8, 12, 16]
  let drawing = note(x(0), 14, 'Last input', 'middle', '#f8f9f9')
  for (const t of ticks) {
    drawing += line(
      x(t),
      23,
      x(t),
      204,
      t === 0 ? '#939399' : '#303139',
      t === 0 ? 'stroke-dasharray="3 4"' : '',
    )
    drawing += note(x(t), 222, (t > 0 ? '+' : '') + t)
  }
  for (let i = 0; i < 4; i++) {
    const y = 44 + 46 * i,
      a = x(offset[i] - head),
      end = x(lead[i])
    const color = lead[i] < 0 ? '#ffb1ad' : '#7ce6d7'
    drawing += note(0, y + 4, '#' + burst.devices[i], 'start')
    drawing += line(a, y, end, y, color, 'stroke-width="2"')
    drawing +=
      '<rect x="' + (a - 3.5) + '" y="' + (y - 3.5) + '" width="7" height="7" fill="#f8f9f9"/>'
    drawing += '<circle cx="' + end + '" cy="' + y + '" r="4.5" fill="' + color + '"/>'
    drawing += note(width - 1, y + 4, signed(lead[i], 2) + ' s', 'end', '#f8f9f9')
  }
  box.innerHTML =
    '<svg width="100%" height="232" viewBox="0 0 ' +
    width +
    ' 232" role="img" aria-label="End of input and verification time for each buoy, relative to last heave across devices"><g font-size="11.5">' +
    drawing +
    '</g></svg>'
}
function arrivalPanel(s, burst) {
  const chosen = burst.lead[String(s.seconds)]
  const tracks = box(
    header('Which samples are in the future?', unit('Median time by buoy')) +
      '<div class="key"><span>■ End of this input</span><span>● Target</span><span>Seconds from last array input</span></div>' +
      '<div id="tracks"></div>' +
      '<p>The records share row numbers. Their device clocks started at different times. A negative lead means that another buoy already supplied a later sample.</p>' +
      explain(
        'Check the two clocks',
        '<p>Absolute times come from the UTC messages associated with each device’s elapsed counter. A separate checker uses GPS positions to bound the offsets. It also finds the windows from raw heave values. The two approaches agree on every five-second sign.</p>' +
          table(
            ['Device', 'Time from buoy 22', 'Actual lead'],
            burst.devices.map((j, i) => [
              'SWIFT ' + j,
              signed(burst.median_from_first[i], 3) + ' s',
              signed(chosen.per_device_median_s[i], 3) + ' s',
            ]),
          ),
      ),
  )
  const result = box(
    header('Timing audit', unit(burst.windows + ' windows')) +
      metric(
        'Targets before the last input',
        count(chosen.negative) + ' / ' + count(chosen.rows),
        pct(chosen.negative / chosen.rows) + ' of device-window pairs',
        true,
      ) +
      '<div class="line-top">' +
      line('Shortest lead', signed(chosen.min_s, 2) + ' s') +
      line('Longest lead', signed(chosen.max_s, 2) + ' s') +
      line('After warm-up', chosen.warm_negative + ' / ' + chosen.warm_rows) +
      line(
        'With ±0.25 s clock error',
        count(chosen.negative_at_quarter_second_error) + ' still early',
      ) +
      '</div>' +
      notice(
        'Only the two public SWIFT examples are tested. The audit cannot establish how other data or publications were scored.',
      ),
  )
  return split(tracks, result)
}
function sitePlan(burst, index) {
  const marker = burst.coordinates
    .map(([e, n], i) => {
      const x = 34 + e,
        y = 228 - n
      return (
        '<circle cx="' +
        x +
        '" cy="' +
        y +
        '" r="' +
        (i === index ? 8 : 5) +
        '" fill="' +
        (i === index ? '#7ce6d7' : '#aaaeb7') +
        '"/>' +
        '<text fill="#f8f9f9" x="' +
        x +
        '" y="' +
        (y - 15) +
        '" text-anchor="middle">' +
        D.swift.devices[i] +
        '</text>'
      )
    })
    .join('')
  const mesh = [0, 50, 100, 150, 200, 250]
    .map((k) => {
      const x = k + 34,
        y = 228 - k
      return (
        '<path d="M' +
        x +
        ' 28V228" stroke="#343439"/><text x="' +
        x +
        '" y="246" text-anchor="middle">' +
        k +
        '</text>' +
        (k > 200
          ? ''
          : '<path d="M34 ' +
            y +
            'H284" stroke="#343439"/><text x="26" y="' +
            (y + 4) +
            '" text-anchor="end">' +
            k +
            '</text>')
      )
    })
    .join('')
  return (
    '<div class="plan"><svg viewBox="0 0 300 272" role="img" aria-label="Mean relative coordinates in metres east and north for the four SWIFT instruments"><g font-size="11.5" fill="#b4b5bc">' +
    mesh +
    marker +
    '<text x="34" y="14">North (m)</text><text x="284" y="267" text-anchor="end">East (m)</text></g></svg></div>'
  )
}
function arrayHistory(s, b) {
  const model = b.methods[s.method],
    j = s.target
  const trace = box(
    header('Five seconds ahead', unit('Heave in metres')) +
      '<div class="filters">' +
      select(
        'pickDevice',
        'Buoy',
        D.swift.devices.map((v, i) => [i, 'SWIFT ' + v]),
        j,
      ) +
      select('signalMethod', 'Predictor', Object.entries(signalNames), s.method) +
      '</div>' +
      '<div class="key line-top">' +
      smallLegend('Recorded') +
      smallLegend(signalNames[s.method], 1, true) +
      '</div>' +
      plotBox('swiftTrace', 'tall') +
      '<div class="hint"><span>Time of measurement · UTC</span><span>2 s between estimates</span></div>' +
      '<label for="historyStep" class="control-label"><span>Inspect target</span><output id="targetUTC"></output></label>' +
      '<input type="range" id="historyStep" value="' +
      s.cursor +
      '" min="0" max="' +
      (D.swift.issues.length - 1) +
      '" step="1">' +
      '<div class="figures">' +
      metric('Observed', '<span id="sampleZ"></span> ' + unit('m')) +
      metric('Estimated', '<span id="sampleP"></span> ' + unit('m')) +
      metric('Absolute error', '<span id="sampleError"></span> ' + unit('m')) +
      '</div>' +
      '<p>Each estimate uses two minutes of preceding history. Interpolation uses only measurements through issue time. Delivery and processing time remain unknown.</p>',
  )
  const station = box(
    header('Array geometry', unit('SWIFT ' + D.swift.devices[j])) +
      sitePlan(b, j) +
      line('This buoy’s error', num(model.by_device[1][j], 'm', 3)) +
      line('Four-buoy error', num(model.rmse[1], 'm', 3)) +
      '<p>Average positions off Portugal. Errors are root mean square over ' +
      count(D.swift.issues.length) +
      ' issues per device.</p>',
  )
  return split(trace, station)
}
function compareMotion(s, b) {
  const pairs = D.latency.examples[s.burst].matched
  const target = D.swift.devices[s.late]
  const trial = pairs[target][s.group]
  const detail = trial.correction_m2[0]
  const tableBody = box(
    header('Did learning help?', unit('Five-second test')) +
      table(
        ['Model', 'Error (m)', 'Samples'],
        Object.keys(b.methods)
          .sort((a, c) => b.methods[a].rmse[1] - b.methods[c].rmse[1])
          .map((k) => [
            k === s.method ? '<b>' + signalNames[k] + '</b>' : signalNames[k],
            fmt(b.methods[k].rmse[1], 3),
            count(b.n),
          ]),
      ) +
      '<p>Combining a physics model and recent observations failed to improve on array physics consistently. This is a test of archived heave, with too few events to assess rare-wave warning skill.</p>' +
      explain(
        'What does hybrid mean?',
        '<p>Estimate a directional spectrum from vertical motion and two horizontal velocities. Propagate it with linear wave dispersion in 95 m of water. The hybrid blends 75% of this covariance with 25% from recent histories, then solves for the future heave. The local model sees only the target buoy.</p><p>Persistence holds the last interpolated grid value from half a second before the common issue. The uncorrected delay uses eight-second-old data from buoy 25 as current. Nearby estimates and buoy errors overlap.</p>',
      ),
  )
  const delay = box(
    header('What if a message is late?', unit('Exploratory · 8 s delay')) +
      '<div class="filters">' +
      select(
        'lateDevice',
        'Delay buoy',
        D.swift.devices.map((v, i) => [i, String(v)]),
        s.late,
      ) +
      select(
        'lateGroup',
        'Score',
        [
          ['all', 'Whole array'],
          ['self', 'Delayed buoy'],
          ['neighbors', 'Other three'],
        ],
        s.group,
      ) +
      '</div>' +
      '<div class="key line-top">' +
      smallLegend('Age known') +
      smallLegend('Age ignored', 1, true) +
      smallLegend('No delay', 2) +
      '</div>' +
      plotBox('delayPlot') +
      '<div class="hint"><span>Seconds ahead</span><span>Root mean square error in m</span></div>' +
      line('At 5 s · age ignored', num(trial.rmse.uncorrected[1], 'm', 3)) +
      line('At 5 s · age known', num(trial.rmse.known_age[1], 'm', 3)) +
      line('At 5 s · no delay', num(trial.rmse.current[1], 'm', 3)) +
      '<p>The five-second reduction in squared error from knowing the age is ' +
      signed(detail.point, 4) +
      ' m². The 30 s block interval runs from ' +
      signed(detail.lower, 4) +
      ' to ' +
      signed(detail.upper, 4) +
      ' m².</p>' +
      explain(
        'Why are the numbers different?',
        '<p>The delay experiment uses ' +
          count(D.latency.common.length) +
          ' common origins and ' +
          D.latency.training_pairs +
          ' paired histories per fit, so it can compare each device fairly after warm-up. Knowing the delay shifts both the physical phase and the time of each training label. It cannot restore missing observations.</p>',
      ),
  )
  return pair(tableBody, delay)
}
function clockScreen(s) {
  const burst = D.timing.examples[s.burst],
    record = D.swift.examples[s.burst]
  $('content').innerHTML =
    intro(
      'Sensor laboratory',
      'Can a five-second forecast use a sample from the future?',
      sensorNav(s),
    ) +
    '<div class="filters filterline">' +
    select(
      'burst',
      'Recording',
      [
        [0, '12 Sep 2022'],
        [1, '8 Sep 2022'],
      ],
      s.burst,
    ) +
    select(
      'rowLead',
      'Row offset',
      Object.keys(burst.lead).map((k) => [k, +k * 5 + ' rows · ' + k + ' s']),
      s.seconds,
    ) +
    '</div>' +
    arrivalPanel(s, burst) +
    arrayHistory(s, record) +
    compareMotion(s, record)
  watch(() => utcTracks(burst, s.seconds))
  for (const [id, key] of [
    ['burst', 'burst'],
    ['rowLead', 'seconds'],
    ['pickDevice', 'target'],
    ['lateDevice', 'late'],
  ])
    choose(id, s, key, true)
  choose('lateGroup', s, 'group')
  choose('signalMethod', s, 'method')
  const times = D.swift.issues.map((t) => t + 5),
    values = (k) => record.series[k].map((a) => a[s.target])
  const observed = values('observed'),
    estimate = values(s.method)
  const update = (i) => {
    s.cursor = Ocean.clamp(i, 0, times.length - 1)
    const j = s.cursor
    $('historyStep').value = String(j)
    put('targetUTC', secondsUTC(record.hour_utc, times[j]))
    put('sampleZ', signed(observed[j], 3))
    put('sampleP', signed(estimate[j], 3))
    put('sampleError', fmt(Math.abs(observed[j] - estimate[j]), 3))
    trace.move(times[j])
  }
  const trace = graph(
    'swiftTrace',
    [
      { points: zipSeries(times, observed) },
      { points: zipSeries(times, estimate), dashed: true },
    ],
    {
      title: 'Aligned prediction and observed heave in metres',
      dx: 60,
      time: (t) => secondsUTC(record.hour_utc, t).slice(3),
      seek: (t) => update(Math.round((t - times[0]) / 2)),
    },
  )
  $('historyStep').oninput = (e) => update(Number(e.target.value))
  watch(() => update(s.cursor))
  const compared = D.latency.examples[s.burst].matched[D.swift.devices[s.late]][s.group]
  graph(
    'delayPlot',
    ['known_age', 'uncorrected', 'current'].map((k, i) => ({
      points: zipSeries(D.latency.leads, compared.rmse[k]),
      dashed: i === 1,
      dots: true,
    })),
    {
      title: 'Effect of eight seconds of simulated delay on forecast error',
      positive: true,
      x: [0, 16],
      xTicks: [2, 5, 10, 15],
    },
  )
}
pages.sensors = (s) => {
  if (s.section === 'clocks') clockScreen(s)
  else if (s.section === 'place') placementScreen(s)
  else if (s.section === 'design') designScreen(s)
  else if (s.section === 'cross') crossingScreen(s)
  else if (s.section === 'limits') limitScreen(s)
  else stressScreen(s)
  pick('sensorMode', (v) => {
    location.hash = 'sensors/' + v
  })
}
