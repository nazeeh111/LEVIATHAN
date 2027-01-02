'use strict'
const metric = (title, value, sub = '', lead = false) =>
  '<div class="metric' +
  (lead ? ' lead' : '') +
  '"><span>' +
  title +
  '</span><strong>' +
  value +
  '</strong>' +
  (sub ? '<small>' + sub + '</small>' : '') +
  '</div>'
const notice = (text) =>
  '<div class="note">' + icon('help', 14) + '<span>' + text + '</span></div>'
function surfaceBox(s, control = false) {
  return box(
    '<div class="ocean-tools"><h2>Simulated sea</h2><div class="grow"></div><small id="vertical" class="hint">10× vertical scale</small>' +
      tabs(
        'angle',
        [
          ['surface', 'Surface'],
          ['plan', 'Contours'],
        ],
        s.view ?? 'surface',
      ) +
      '</div>' +
      '<div class="seascape"><canvas id="water" aria-label="Directional surface. Drag to rotate, or use the arrow keys." tabindex="0"></canvas>' +
      '<div id="targetPin" class="pin"><span>Target<strong id="targetRead"></strong></span></div>' +
      '<div id="gaugePin" class="pin end"><span>' +
      (control ? 'Reference' : 'Probe') +
      '<strong id="gaugeRead"></strong></span></div>' +
      '<div class="scale"><span></span>50 m</div><div class="bearing"><button id="resetView" aria-label="Reset view" title="Reset view">' +
      icon('reset', 15) +
      '</button><button id="expand" aria-label="Enlarge wave field" title="Enlarge wave field">' +
      icon('zoom', 15) +
      '</button></div></div>' +
      transport(-48, 18, s.t, 0.125, s.speed),
    'ocean',
  )
}
function surfaceDriver(s, signs, delays = null) {
  let renderer,
    cam = '',
    active = false,
    drag,
    scheduled = 0
  const canvas = $('water'),
    area = canvas.parentElement
  const ctx = canvas.getContext('2d', { alpha: false })
  if (!ctx) {
    area.innerHTML =
      '<p class="unavailable">Canvas is unavailable. Use the numerical traces and export for this experiment.</p>'
    return () => {}
  }
  function draw(t, fast) {
    const width = area.clientWidth || 900,
      height = area.clientHeight || 430
    const ratio = Math.min(
      window.devicePixelRatio || 1.25,
      (fast ? 620 : 1340) / width,
      (fast ? 370 : 820) / height,
    )
    const w = Math.max(160, Math.round(width * ratio)),
      h = Math.max(115, Math.round(height * ratio))
    const plan = s.view === 'plan'
    const signature = [s.yaw, s.pitch, plan, w, h, fast].join(',')
    if (signature !== cam) {
      renderer = Ocean.scene(sea, signs, w, h, {
        yaw: s.yaw,
        pitch: s.pitch,
        plan,
        fast,
        delays,
        zoom: width < 480 ? 0.88 : 1,
      })
      canvas.width = w
      canvas.height = h
      cam = signature
    }
    const image = new ImageData(renderer.frame(t), w, h)
    ctx.putImageData(image, 0, 0)
    area.querySelector('.scale span').style.width = (50 * renderer.scale * width) / w + 'px'
    put('vertical', plan ? '0.5 m contours' : '10× vertical scale')
    let positions = []
    function pin(name, x, y) {
      const elevation = Ocean.elevation(sea, signs, x, y, t, delays)
      const [px, py] = renderer.project(x, y, elevation)
      const left = (px * width) / w,
        top = (py * height) / h
      const node = $(name + 'Pin')
      node.style.display =
        left < 4 || left > width - 4 || top < 4 || top > height - 4 ? 'none' : ''
      node.style.transform = 'translate(' + left + 'px,' + top + 'px)'
      node.classList.toggle('end', left > width - 134 || (name === 'gauge' && left > 122))
      node.classList.toggle('lower', top < 74)
      put(name + 'Read', signed(elevation, 1) + ' m')
      positions.push([left, top])
    }
    pin('target', 0, sea.target)
    pin('gauge', -96, s.offset ?? 0)
    if (
      Math.abs(positions[0][0] - positions[1][0]) < 128 &&
      Math.abs(positions[0][1] - positions[1][1]) < 64
    ) {
      $('gaugePin').classList.toggle('lower', !$('targetPin').classList.contains('lower'))
    }
  }
  function rotate(yaw, pitch, fast = true) {
    s.yaw = yaw
    s.pitch = Ocean.clamp(pitch, 0.32, 1.1)
    if (scheduled) cancelAnimationFrame(scheduled)
    scheduled = requestAnimationFrame(() => {
      scheduled = 0
      draw(s.t, fast)
    })
  }
  canvas.onpointerdown = (e) => {
    canvas.setPointerCapture(e.pointerId)
    active = true
    drag = [e.clientX, e.clientY, s.yaw, s.pitch]
  }
  canvas.onpointermove = (e) => {
    if (active)
      rotate(drag[2] + 0.007 * (e.clientX - drag[0]), drag[3] + 0.005 * (e.clientY - drag[1]))
  }
  canvas.onpointerup = canvas.onpointercancel = () => {
    active = false
    rotate(s.yaw, s.pitch, false)
  }
  canvas.onkeydown = (e) => {
    if (!e.key.startsWith('Arrow')) return
    e.stopPropagation()
    e.preventDefault()
    rotate(
      s.yaw + (e.key === 'ArrowLeft' ? -0.15 : e.key === 'ArrowRight' ? 0.15 : 0),
      s.pitch + (e.key === 'ArrowUp' ? 0.08 : e.key === 'ArrowDown' ? -0.08 : 0),
      false,
    )
  }
  $('resetView').onclick = () => rotate(-0.52, 0.53, false)
  $('expand').onclick = () => {
    const enlarged = area.parentElement.classList.toggle('enlarged')
    $('expand').setAttribute('aria-label', enlarged ? 'Restore wave field' : 'Enlarge wave field')
    $('expand').title = enlarged ? 'Restore wave field' : 'Enlarge wave field'
    document.body.classList.toggle('fixed', enlarged)
    redraw()
  }
  pick('angle', (value) => {
    s.view = value
    draw(s.t, false)
  })
  stopRender = () => {
    if (scheduled) cancelAnimationFrame(scheduled)
    document.body.classList.remove('fixed')
  }
  return draw
}
const probeLayouts = [
  'Line only',
  'One offset probe',
  'Two probes',
  'Four probes',
  'Twelve probes',
]
function boundsPanel(s) {
  const group = D.bounds.layouts[s.layout],
    row = group.results[s.noise]
  function result(n) {
    if (n.excludes) return 'Excluded'
    if (n.confirms) return 'Required'
    return 'Unresolved'
  }
  return box(
    header('What can a sensor rule out?', unit('Independent phase signs')) +
      '<div class="filters">' +
      select(
        'layout',
        'Geometry',
        probeLayouts.map((v, i) => [i, v]),
        s.layout,
      ) +
      select(
        'noise',
        'Error bound',
        group.results.map((r, i) => [
          i,
          fmt(r.error_m * 100, r.error_m === 0.001 ? 1 : 0) + ' cm',
        ]),
        s.noise,
      ) +
      '</div>' +
      table(
        ['World', 'Lower bound', 'Upper bound', '8 m wave'],
        ['A', 'B'].map((k) => [
          'Sea ' + k,
          num(row[k].lower_wave, 'm', 3),
          num(row[k].upper_drop, 'm', 3),
          result(row[k]),
        ]),
      ) +
      '<p>Intervals use readings ending 30 s before focus. They allow every phase sign to vary and every measurement to be wrong by the selected amount.</p>' +
      explain(
        'Why one probe can still work',
        '<p>The interval method allows continuous values between the two signs. A separate integer check uses only discrete flips. At the probe (−96, 138) m, the two original seas are each distinguishable from every physically different assignment even with a 1.5 cm error per sample. This is a guarantee for those references under linear propagation.</p><p>In the nonlinear replay, the two probe histories move by up to ' +
          fmt(D.challenge.tests[0].max_error * 100, 1) +
          ' and ' +
          fmt(D.challenge.tests[1].max_error * 100, 1) +
          ' cm. The linear guarantee no longer applies.</p>' +
          link('sensors/stress', 'Challenge the observation model'),
      ) +
      explain(
        'How to read these bounds',
        '<p>The 48 paired modes, their amplitudes and their phase centres are assumed known. The intervals enclose the largest sampled wave between successive upward crossings. A zero lower bound is inconclusive.</p><p>For this layout, the added probe positions in metres are ' +
          group.positions.map(([x, y]) => '(' + x + ', ' + y + ')').join(', ') +
          '. These are noiseless readings interpreted with a bounded error allowance. A different sea, timing error or wrong spectrum can invalidate the bounds.</p>',
      ),
  )
}
function challengePanel(s) {
  const study = D.twins.catalogue
  return box(
    header('Change the hidden phases', unit('Fixed energy')) +
      '<p>Each switch exchanges the phases of a group of wave pairs. The original line keeps exactly the same elevation history.</p>' +
      '<div class="phase-keys" id="groups">' +
      Array.from(
        { length: study.groups },
        (_, j) =>
          '<button data-bit="' +
          j +
          '" aria-pressed="' +
          (s.mask >= 0 && !!(s.mask & (1 << j))) +
          '" aria-label="Reverse group ' +
          (j + 1) +
          '">' +
          (j + 1) +
          '</button>',
      ).join('') +
      '</div>' +
      line('Qualifying configurations', count(study.events) + ' of ' + count(study.total)) +
      line('Largest in the grouped set', num(study.max_ratio * sea.hs, 'm')) +
      line('Largest with 48 free signs', num(D.bounds.ordered.upper, 'm')) +
      '<div class="row">' +
      labelButton('worst', 'Show maximum', null, 'text-action') +
      labelButton('shuffle', 'Randomize', null, 'outline') +
      '</div>' +
      notice(
        'These are constructed alternatives. Their frequency in the catalogue is not an ocean probability.',
      ),
  )
}
pages.ocean = (s) => {
  const sign = s.mask === -1 ? D.bounds.ordered.assignment : Ocean.signsFor(sea, s.mask)
  const letter =
    s.mask === 0 ? 'Sea A' : s.mask === 1023 ? 'Sea B' : s.mask === -1 ? 'Maximum' : 'Custom sea'
  const series = Ocean.trace(sea, sign, 0, sea.target, -48, 18)
  const outcome = Ocean.largest(series.filter(([t]) => t >= -18))
  const other = s.mask === 0 ? 1023 : 0
  const altSigns = Ocean.signsFor(sea, other)
  const alternative = Ocean.trace(sea, altSigns, 0, sea.target, -48, 18)
  const ref = Ocean.largest(alternative.filter(([t]) => t >= -18))
  const twin = s.mask === 0 ? 'Sea B' : 'Sea A'
  const sensor = D.twins.catalogue.design
  const summary = box(
    header('Wave at the target', unit('36 s window')) +
      '<div class="metric-pair">' +
      metric(letter, num(outcome.height, 'm'), fmt(outcome.height / sea.hs) + ' × Hs', true) +
      metric(twin, num(ref.height, 'm'), fmt(ref.height / sea.hs) + ' × Hs') +
      '</div>' +
      plotBox('targetPlot', 'mini') +
      '<div class="key">' +
      smallLegend(letter) +
      smallLegend(twin, 1, true) +
      '</div>' +
      '<p>The largest complete wave ' +
      (outcome.height >= 8 ? 'exceeds' : 'stays below') +
      ' the 8 m threshold. The reference height Hs is 4 m.</p>',
  )
  const probe = box(
    header('Move the probe', unit('x = −96 m')) +
      '<label class="control-label" for="offset">Distance from line<output id="offsetText">' +
      s.offset +
      ' m</output></label>' +
      '<input id="offset" type="range" min="0" max="144" step="6" value="' +
      s.offset +
      '">' +
      '<div class="row"><small>0 m</small>' +
      labelButton('best', 'Best in catalogue · ' + sensor.best.y + ' m', null, 'text-action') +
      '<small>144 m</small></div>' +
      '<div class="line-top">' +
      line('Two traces differ by', '<span id="difference"></span>') +
      line('Tolerable error', '<span id="margin"></span>') +
      '</div>' +
      '<p id="probeState"></p><div class="hint">' +
      link('design', 'Decide from one reading') +
      link('design/veto2', 'Ask a sequence of questions') +
      '</div>',
  )
  const trial = D.euler.runs[D.euler.runs.length - 1]
  $('content').innerHTML =
    intro(
      'Rogue wave laboratory',
      'The same gauge history fits two different seas. Compare their waves 72 m away.',
      tabs(
        'seaChoice',
        [
          [0, 'Sea A · Focus'],
          [1023, 'Sea B · Reflection'],
        ],
        s.mask,
      ),
    ) +
    split(surfaceBox(s), '<div class="stack">' + summary + probe + '</div>') +
    box(
      header(
        'Probe elevation',
        '<div class="key">' +
          smallLegend(letter) +
          smallLegend(twin, 1, true) +
          unit('Metres · seconds from focus') +
          '</div>',
      ) +
        plotBox('probePlot', 'trace') +
        '<div class="hint"><span>Drag the plot to move through time.</span>' +
        link('control/failure', 'Replay a failure') +
        link('control/samples', 'Find a missed wave') +
        link('field', 'Replay a real buoy') +
        '</div>',
    ) +
    pair(challengePanel(s), boundsPanel(s)) +
    box(
      header('Does nonlinear evolution break the tie?') +
        '<p>In a separate third-order deep-water calculation, the original twins still agree along the gauge line to numerical precision. The largest target waves measure ' +
        fmt(trial.a.height) +
        ' m and ' +
        fmt(trial.b.height) +
        ' m. The interactive surface above uses linear dispersion.</p>' +
        '<div class="filters">' +
        link('sensors/cross', 'Add a perpendicular line') +
        link('sensors/limits', 'Compare layouts') +
        '</div>' +
        explain(
          'Geometry, time and uncertainty',
          '<p>Each wave pair has the same along-line direction and opposite cross-line directions. A phase exchange leaves the sum at every point on the line unchanged. Move the probe off the line to expose the hidden difference. Zero seconds is the designed focus. The plotted height at any instant is elevation relative to mean water. Individual wave height is crest minus trough between consecutive upward crossings.</p><p>The moveable probe tests a catalogue with ten groups. Its tolerable error is half the minimum maximum separation of opposing histories from −75 s to −30 s. A uniform error strictly smaller than this separates all opposite outcomes in that finite set. The integer test above explains why the answer can change when signs must be discrete.</p>',
        ),
    )
  pick('seaChoice', (k) => {
    s.mask = Number(k)
    refresh()
  })
  $('groups')
    .querySelectorAll('button')
    .forEach(
      (button) =>
        (button.onclick = () => {
          const bit = Number(button.dataset.bit)
          s.mask = (s.mask < 0 ? 0 : s.mask) ^ (1 << bit)
          refresh()
          $('groups').querySelectorAll('button')[bit].focus({ preventScroll: true })
        }),
    )
  $('worst').onclick = () => {
    s.mask = -1
    s.t = 0
    refresh()
  }
  $('shuffle').onclick = () => {
    s.mask = (s.mask + 1 + Math.floor(Math.random() * 1023)) % 1024
    refresh()
  }
  choose('layout', s, 'layout', true)
  choose('noise', s, 'noise', true)
  const surface = surfaceDriver(s, sign)
  const seek = (t) => playback?.jump(t, true)
  const target = graph(
    'targetPlot',
    [
      { points: alternative.filter(([t]) => t >= -18), color: Plot.palette[1], dashed: true },
      { points: series.filter(([t]) => t >= -18), color: Plot.palette[0] },
    ],
    { dx: 9, title: 'Target elevations in metres, time relative to focus', seek },
  )
  let marker = () => {}
  const updateProbe = () => {
    const a = Ocean.trace(sea, sign, -96, s.offset, -75, 18)
    const b = Ocean.trace(sea, altSigns, -96, s.offset, -75, 18)
    const margin = sensor.locations[s.offset / 6].radius
    const delta = Math.max(
      ...a.map(([t, v], i) => (t <= -30 && Number.isInteger(t) ? Math.abs(v - b[i][1]) : 0)),
    )
    put('offsetText', s.offset + ' m')
    put('difference', fmt(delta, 2) + ' m')
    put(
      'margin',
      margin > 0 ? 'Below ' + fmt(Math.floor(10000 * margin) / 100, 2) + ' cm' : 'None',
    )
    put(
      'probeState',
      s.offset === 0
        ? 'On the line, no elevation reading distinguishes these seas.'
        : 'Maximum split and margin use 46 readings at 1 Hz ending 30 s before focus. The margin covers only the grouped catalogue.',
    )
    marker = Plot.draw(
      'probePlot',
      [{ points: a }, { points: b, color: Plot.palette[1], dashed: true, weight: 1.2 }],
      { x: [-48, 18], dx: 12, seek, title: 'Elevation comparison at the movable probe' },
    )
    marker(s.t)
  }
  watch(updateProbe)
  $('offset').oninput = (e) => {
    s.offset = Number(e.target.value)
    updateProbe()
    surface(s.t, true)
  }
  $('offset').onchange = () => surface(s.t, false)
  $('best').onclick = () => {
    s.offset = sensor.best.y
    $('offset').value = s.offset
    updateProbe()
    surface(s.t, false)
  }
  attachPlayer(s, -48, 18, 0.125, (t, fast) => {
    surface(t, fast)
    target.move(t)
    marker(t)
  })
}
