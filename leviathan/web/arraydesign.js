'use strict'
const rowsTitle = {
  spectral: 'Best spectral placement',
  refined: 'Refined design',
  difference_set: 'Original spectral reference',
  shifted: 'Shifted uniform',
  uniform: 'Uniform',
  nearby: 'Close rows',
  design_180: 'Designed at 180 s',
  design_600: 'Designed at 600 s',
}
function rowPlot(lines, position) {
  const w = 570,
    h = 280,
    y = (v) => h - 28 - ((v + 576) / 1152) * (h - 42)
  const dots = (py) =>
    Array.from(
      { length: 25 },
      (_, j) => '<circle cx="' + (56 + j * 20) + '" cy="' + py + '" r="2.65" fill="#f5f6f8"/>',
    ).join('')
  const grid = [-576, -288, 0, 288, 576]
    .map(
      (v) =>
        '<path d="M43 ' +
        y(v) +
        'H554" stroke="#34363c"/><text x="36" y="' +
        (y(v) + 4) +
        '" text-anchor="end">' +
        v +
        '</text>',
    )
    .join('')
  const marks = lines
    .map((offset) => {
      const at = y(((offset + 1728) % 1152) - 576)
      return '<path d="M45 ' + at + 'H549" stroke="#666b74"/>' + dots(at)
    })
    .join('')
  const target = y(position)
  return (
    '<svg viewBox="0 0 570 280" width="100%" role="img" aria-label="Four periodic rows of 25 gauges and a movable forecast target in metres"><g font-size="13" fill="#b4b5bc">' +
    grid +
    marks +
    '<text x="44" y="275">−576</text><text x="296" y="275" text-anchor="middle">0</text><text x="553" y="275" text-anchor="end">576</text>' +
    '<g id="arrayAim" transform="translate(296 ' +
    target +
    ')"><circle r="8" fill="#131217" stroke="#7ce6d7" stroke-width="2"/><path stroke="#7ce6d7" d="M-13 0h26M0-13v26"/></g></g></svg>'
  )
}
function designScreen(s) {
  const r = D.recovery,
    key = s.rows,
    n = s.duration,
    study = D.spectral.by_duration[n]
  const d = {
    ...D.design,
    predictions: {
      ...D.design.predictions,
      spectral: { [n]: study.best },
      refined: { [n]: study.released },
    },
    locations: { ...D.design.locations, spectral: study.rows, refined: study.proposal.rows },
  }
  const loc = d.locations[key]
  const current = d.predictions[key][n],
    ref = study.best
  const labels = Object.entries(rowsTitle)
  const display = box(
    header('Where should the gauges go?', unit('Metres · periodic domain')) +
      '<div class="filters">' +
      select('rowLayout', 'Layout', labels, key) +
      select(
        'recordLength',
        'History',
        [
          [180, '180 s'],
          [600, '600 s'],
        ],
        n,
      ) +
      '</div>' +
      '<div class="row-plot">' +
      rowPlot(loc, d.targets[s.at]) +
      '</div>' +
      '<div class="key">' +
      smallLegend('Forecast target') +
      smallLegend('25 sensors per row', 1) +
      '</div>' +
      '<p>Four parallel rows observe the surface every second, ending 30 seconds before the forecast begins. The model allows any amplitudes inside an energy budget.</p>',
  )
  const bounds = box(
    header('Worst error', unit('1 cm RMS noise')) +
      metric(
        'At the selected position',
        '<span id="targetError"></span> ' + unit('m'),
        'Absolute error bound',
        true,
      ) +
      '<label class="control-label" for="targetPlace">Target position<output id="placeText"></output></label>' +
      '<input id="targetPlace" aria-label="Transverse target position in metres" type="range" min="60" max="84" step=".25" value="' +
      d.targets[s.at] +
      '">' +
      '<div class="row"><small>60 m</small>' +
      labelButton('centerAim', 'Center · 72 m', null, 'text-action') +
      '<small>84 m</small></div>' +
      '<div class="line-top">' +
      line('Whole 24 m interval', num(current.continuous, 'm', 3)) +
      line('Best spectral placement', num(ref.continuous, 'm', 3)) +
      line(
        'Change in upper bound',
        signed(100 * (current.continuous / ref.continuous - 1), 1) + '%',
      ) +
      '</div>' +
      notice(
        'A bound protects against the worst combination of model amplitudes and errors. It is not a typical forecast error.',
      ),
  )
  const graphPanel = box(
    header('Moving away from the center', unit('Error bound in m')) +
      '<div class="key">' +
      smallLegend(rowsTitle[key]) +
      smallLegend(key === 'spectral' ? 'Refined design' : 'Best spectral placement', 1, true) +
      '</div>' +
      plotBox('aimPlot') +
      '<div class="hint"><span>Transverse position (m)</span><span>More error ↑</span></div>' +
      '<p>Subtract elevation five seconds after the forecast start from elevation at the start. Perfectly resolving every wave direction and accurately predicting one change can favor different geometries.</p>' +
      explain(
        'Why can a shift matter?',
        '<p>Both uniform arrays miss certain directions. The shifted array places a zero of each invisible component exactly at 72 m. Just one metre away, the hidden part alone can change the forecast by 1.39 m even with a perfect, unlimited record.</p>',
      ),
  )
  const rank = box(
    header('Which design covers the interval?', unit('Absolute error · m')) +
      table(
        ['Layout', 'At 72 m', 'Interval upper'],
        labels
          .sort(([a], [b]) => d.predictions[a][n].continuous - d.predictions[b][n].continuous)
          .map(([k, title]) => [
            k === key ? '<b>' + title + '</b>' : title,
            fmt(d.predictions[k][n].center, 3),
            fmt(d.predictions[k][n].continuous, 3),
          ]),
      ) +
      '<p>Rows at ' +
      loc.map((v) => signed(v, 1)).join(', ') +
      ' m. The best spectral and refined layouts move with the recording length. Upper bounds cover 97 positions with an allowance for curvature between them.</p>',
  )
  const comparison = box(
    header('A harder comparison', unit(count(n) + ' readings per gauge')) +
      '<div class="figures">' +
      metric(
        'Original reference',
        num(d.predictions.difference_set[n].continuous, 'm', 4),
        'One placement',
      ) +
      metric(
        'Best spectral',
        num(study.best.continuous, 'm', 4),
        count(D.spectral.combinations) + ' tied sets plus translations',
      ) +
      metric('Refined', num(study.released.continuous, 'm', 4), 'Free to move each row', true) +
      '</div>' +
      '<p>All ' +
      D.spectral.geometries +
      ' distinct shapes tie when frequencies can be separated perfectly. In a short record, moving the array can matter more than relaxing that constraint.</p>' +
      line(
        'Best spectral error',
        fmt(study.lower, 5) + ' to ' + fmt(study.best.continuous, 5) + ' m',
      ) +
      line(
        'Refined error',
        fmt(study.released.lower_max, 5) + ' to ' + fmt(study.released.continuous, 5) + ' m',
      ) +
      '<p>The improvement lies between ' +
      fmt(1000 * (study.lower - study.released.continuous), 1) +
      ' and ' +
      fmt(1000 * (study.best.continuous - study.released.lower_max), 1) +
      ' mm. These are numerical bounds within the ideal model. The unconstrained search may have missed a better design.</p>',
  )
  const length = box(
    header(
      'What does a longer record buy?',
      select(
        'aggregateNoise',
        'RMS error',
        r.errors.map((v, i) => [i, fmt(v * 100, 1) + ' cm']),
        s.aggregate,
      ),
    ) +
      table(
        ['Array', ...r.times.map((v) => count(v) + ' readings')],
        Object.entries(r.layout).map(([k, l]) => [
          rowsTitle[k] ?? (k === 'single' ? 'One line' : 'Two lines'),
          ...l.tests.map((v) => fmt(v[s.aggregate].upper, 3)),
        ]),
      ) +
      '<p>Worst-case error in metres at 72 m. The energy budget alone permits ' +
      fmt(r.prior_only, 2) +
      ' m of error. The largest bounds permit highly concentrated seas outside the linear model’s realistic range.</p>' +
      explain(
        'How the bound is checked',
        '<p>The allowed waves occupy a periodic, 1,152 m square. Both horizontal spatial indices have magnitudes between 1 and 12. Long-time surface root mean square is at most 1 m. Amplitudes and phases can vary continuously. Noise is bounded by a single root-mean-square budget across the array.</p><p>An adversarial pair produces the same readings after allowed noise. A weighted predictor bounds the error from above. Their numerical agreement measures the remaining uncertainty about the bound. The number of samples still matters even if two spectral directions are separable in principle.</p>',
      ),
  )
  $('content').innerHTML =
    intro('Sensor laboratory', 'Design for the quantity you need to predict.', sensorNav(s)) +
    split(display, bounds) +
    pair(graphPanel, rank) +
    pair(comparison, length)
  choose('rowLayout', s, 'rows')
  choose('recordLength', s, 'duration', true)
  choose('aggregateNoise', s, 'aggregate', true)
  const alternative = key === 'spectral' ? study.released : ref
  const tracer = graph(
    'aimPlot',
    [
      { points: zipSeries(d.targets, current.upper) },
      { points: zipSeries(d.targets, alternative.upper), dashed: true },
    ],
    {
      positive: true,
      title: 'Worst signed-drop error bound as the target moves',
      x: [60, 84],
      xTicks: [60, 66, 72, 78, 84],
      seek: (v) => move(v),
    },
  )
  function move(v) {
    const index = Ocean.clamp(Math.round((v - 60) * 4), 0, d.targets.length - 1)
    s.at = index
    const aim = d.targets[index]
    $('targetPlace').value = aim
    put('placeText', fmt(aim, 2) + ' m')
    put('targetError', fmt(current.upper[index], 3))
    $('arrayAim').setAttribute(
      'transform',
      'translate(296 ' + (252 - ((aim + 576) * 238) / 1152) + ')',
    )
    tracer.move(aim)
  }
  $('targetPlace').oninput = (e) => move(+e.target.value)
  $('centerAim').onclick = () => move(72)
  watch(() => move(d.targets[s.at]))
}

const CrossField = (() => {
  function surface(x, y, t, sign, omega) {
    const a = (2 * Math.PI * x) / 1152,
      b = (2 * Math.PI * y) / 1152
    const even =
      (Math.cos(4 * a) * Math.cos(6 * b) + Math.cos(6 * a) * Math.cos(4 * b)) *
      Math.cos(omega[0] * t)
    const odd =
      (Math.sin(7 * a) * Math.sin(b) + Math.sin(a) * Math.sin(7 * b)) * Math.cos(omega[2] * t)
    return -Math.SQRT2 * (even + sign * odd)
  }
  function draw(canvas, omega) {
    const ctx = canvas.getContext('2d', { alpha: false })
    if (!ctx) return () => {}
    const n = 336
    canvas.width = n
    canvas.height = n
    const values = new Float32Array(n * n),
      phase = new Float32Array(n * n)
    for (let i = 0; i < n; i++)
      for (let j = 0; j < n; j++) {
        const x = (j / n - 0.5) * 1152,
          y = (0.5 - i / n) * 1152
        const a = surface(x, y, 0, 1, omega),
          b = surface(x, y, 0, -1, omega)
        values[i * n + j] = 0.5 * (a + b)
        phase[i * n + j] = 0.5 * (a - b)
      }
    const pixels = new Uint8ClampedArray(n * n * 4)
    return (t, sign) => {
      const a = Math.cos(t * omega[0]),
        b = sign * Math.cos(t * omega[2])
      for (let j = 0; j < n * n; j++) {
        const v = values[j] * a + phase[j] * b
        const f = Ocean.clamp(0.5 + v / 11.4, 0, 1)
        const contour = Math.abs(v - Math.round(v)) < 0.022 ? 18 : 0
        pixels[4 * j] = 7 + 235 * f ** 3 + contour
        pixels[4 * j + 1] = 16 + 224 * f ** 1.4 + contour
        pixels[4 * j + 2] = 32 + 207 * f ** 1.15 + contour
        pixels[4 * j + 3] = 255
      }
      ctx.putImageData(new ImageData(pixels, n, n), 0, 0)
    }
  }
  return { surface, draw }
})()
function crossingScreen(s) {
  const d = D.crossing,
    l = d.linear,
    r = d.runs[s.crossGrid]
  function map(sign) {
    const id = sign === 1 ? 'a' : 'b'
    return (
      '<figure><figcaption>Sea ' +
      id.toUpperCase() +
      '<strong id="crossRead' +
      id +
      '"></strong></figcaption><div class="crossbox">' +
      '<canvas id="cross' +
      id +
      '" aria-label="Calculated standing sea ' +
      id.toUpperCase() +
      ' seen from above"></canvas>' +
      '<svg aria-hidden="true" viewBox="0 0 336 336"><path stroke="#fff" stroke-width="1" d="M168 0V336M0 168H336"/><circle cx="252" cy="84" r="7.5" fill="#111516" stroke="#fff" stroke-width="2"/>' +
      '<rect id="crossPin' +
      id +
      '" x="247" y="121" width="10" height="10" fill="#fff" stroke="#131217" stroke-width="1.7"/></svg></div></figure>'
    )
  }
  const top = box(
    header('Two lines of identical measurements', unit('Simulated · linear')) +
      '<div class="cross-seas">' +
      map(1) +
      map(-1) +
      '</div>' +
      '<div class="hint"><span>Left to right · −576 to +576 m</span><span>North is up</span></div>' +
      '<div class="key"><span>○ Target</span><span>■ Probe</span><span>White lines · measured axes</span></div>' +
      transport(-18, 18, s.t, 0.125, s.speed) +
      '<p>Height shading spans −5.7 to +5.7 m. The target circle is 288 m from each axis. Both axes agree at every time. The fields are mirror images across the vertical line.</p>',
  )
  const experiment = box(
    header('Move off the axes') +
      '<label class="control-label" for="newY">Probe position north<output id="probeHeight"></output></label>' +
      '<input id="newY" type="range" min="0" max="288" step="6" value="' +
      s.crossY +
      '">' +
      '<div class="row">' +
      labelButton('toAxis', 'On the line', null, 'text-action') +
      labelButton('toMid', 'Halfway', null, 'text-action') +
      '</div>' +
      line('Probe split now', '<span id="probeSplit"></span>') +
      line('Axis split now', '0.00 m') +
      '<div class="line-top">' +
      header('Largest target wave') +
      '<div class="metric-pair">' +
      metric('Sea A', num(l.a, 'm'), fmt(l.a / 4) + ' × Hs', true) +
      metric('Sea B', num(l.b, 'm'), fmt(l.b / 4) + ' × Hs') +
      '</div></div>' +
      notice(
        'A different example from the wave lab. Four standing products give a fixed reference Hs of 4 m from the long-time spatial mean square.',
      ),
  )
  const analysis = box(
    header(
      'Does nonlinear motion give it away?',
      select(
        'crossGrid',
        'Solver',
        [
          [2, 'Cubic · 144²'],
          [1, 'Cubic · 96²'],
          [0, 'Linear · 96²'],
        ],
        s.crossGrid,
      ),
    ) +
      '<div class="key">' +
      smallLegend('Sea A') +
      smallLegend('Sea B', 1, true) +
      '</div>' +
      plotBox('crossTraces') +
      '<div class="hint"><span>Seconds from focus</span><span>Target elevation (m)</span></div>' +
      line('Sea A · wave height', num(r.a.height, 'm', 3)) +
      line('Sea B · wave height', num(r.b.height, 'm', 3)) +
      line('Largest line disagreement', '&lt; 0.000001 mm') +
      '<p>The solver evolves the two initial states independently from −75 s. The moving maps use the exact linear equations. The plot uses the selected simulation.</p>',
  )
  const insight = box(
    header('Why both lines agree') +
      '<p>One part of the field is unchanged by reflection across either axis. The other changes sign across each. Adding or subtracting them leaves exactly the same water level on both lines.</p>' +
      '<p>A half-turn restores the whole field. In a symmetric domain the equations preserve the half-turn and the reflection, even when the waves interact. Wind or a changing seabed can break those symmetries.</p>' +
      line('Same directional amplitudes', 'At launch') +
      line('A separate probe at (288, 144) m', num(r.max_probe_split, 'm', 3)) +
      '<p>The separate reading shows the maximum split in 46 samples ending 30 s before focus. It distinguishes this pair only.</p>' +
      link('sensors/design', 'Try a different array'),
  )
  $('content').innerHTML =
    intro('Sensor laboratory', 'What can two intersecting lines of gauges miss?', sensorNav(s)) +
    split(top, experiment) +
    pair(analysis, insight)
  const paints = [CrossField.draw($('crossa'), d.omega), CrossField.draw($('crossb'), d.omega)]
  choose('crossGrid', s, 'crossGrid', true)
  const traces = graph(
    'crossTraces',
    [
      { points: zipSeries(l.times, r.a.target) },
      { points: zipSeries(l.times, r.b.target), dashed: true },
    ],
    {
      title: 'Simulated target elevations on opposite sides of the reflection',
      x: [-18, 18],
      dx: 9,
      seek: (v) => playback?.jump(v),
    },
  )
  function updatePin() {
    const at = (sign) => CrossField.surface(288, s.crossY, s.t, sign, d.omega)
    put('probeHeight', s.crossY + ' m')
    put('probeSplit', fmt(Math.abs(at(1) - at(-1)), 3) + ' m')
    for (const id of ['a', 'b'])
      $('crossPin' + id).setAttribute('y', String(163 - (s.crossY * 336) / 1152))
  }
  function setY(v) {
    s.crossY = v
    $('newY').value = v
    updatePin()
  }
  $('newY').oninput = (e) => setY(+e.target.value)
  $('toAxis').onclick = () => setY(0)
  $('toMid').onclick = () => setY(144)
  attachPlayer(s, -18, 18, 0.125, (t) => {
    paints[0](t, 1)
    paints[1](t, -1)
    put('crossReada', signed(CrossField.surface(288, 288, t, 1, d.omega), 2) + ' m')
    put('crossReadb', signed(CrossField.surface(288, 288, t, -1, d.omega), 2) + ' m')
    traces.move(t)
    updatePin()
  })
}
