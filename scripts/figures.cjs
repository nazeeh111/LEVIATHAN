// Regenerate the research figures from the embedded study and wave renderer.
// Requires Node and sharp. No browser, external images or video capture.
'use strict'
const sharp = require('sharp')
const { readFileSync, mkdirSync } = require('node:fs')
const { resolve, join } = require('node:path')
const web = resolve(__dirname, '../leviathan/web')
const ocean = require(join(web, 'sea.js'))
const study = JSON.parse(
  readFileSync(join(web, 'evidence.js'), 'utf8').slice('const Study = '.length, -2),
)
const { sea } = study.results.twins
const out = resolve(process.argv[2] || join(__dirname, '../docs/figures'))
mkdirSync(out, { recursive: true })
const ink = '#f8fafb',
  dim = '#abb9c4',
  teal = '#82e9d6',
  dark = '#11161d',
  line = '#334049'
const style = 'font-family="Helvetica, Arial, sans-serif"'
const text = (x, y, s, size = 20, color = dim, weight = 400, anchor = 'start') =>
  '<text ' +
  style +
  ' x="' +
  x +
  '" y="' +
  y +
  '" font-size="' +
  size +
  '" font-weight="' +
  weight +
  '" text-anchor="' +
  anchor +
  '" fill="' +
  color +
  '">' +
  s +
  '</text>'
const path = (d, color, width = 1, dash = '') =>
  '<path d="' +
  d +
  '" fill="none" stroke="' +
  color +
  '" stroke-width="' +
  width +
  '" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="' +
  (dash || 'none') +
  '"/>'
const rect = (x, y, w, h, fill) =>
  '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" fill="' + fill + '"/>'
const svg = (w, h, body) =>
  Buffer.from(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' +
      w +
      ' ' +
      h +
      '" width="' +
      w +
      '" height="' +
      h +
      '">' +
      body +
      '</svg>',
  )
const fixed = (n) => n.toFixed(2)
const ruler = (x, y, scale) =>
  path('M' + x + ' ' + y + 'v7h' + fixed(scale * 50) + 'v-7', ink, 2) +
  text(x + scale * 50 + 10, y + 12, '50 m', 17, ink)
async function seaSurface(signs, width, height, settings) {
  const view = ocean.scene(sea, signs, width, height, settings)
  const raw = { width, height, channels: 4 }
  const bytes = Buffer.from(view.frame(0))
  return { view, bytes, raw }
}
async function twins() {
  const w = 1360,
    h = 688
  const overlays = []
  let marks = ''
  for (const [i, key] of ['a', 'b'].entries()) {
    const x = 16 + 672 * i,
      width = 656
    const signs = ocean.signsFor(sea, i ? 1023 : 0)
    const { view, bytes, raw } = await seaSurface(signs, width, 340, {
      pitch: 0.58,
      yaw: -0.52,
      zoom: 0.91,
      centerY: 30,
    })
    overlays.push({ input: bytes, raw, left: x, top: 84 })
    const elevation = ocean.elevation(sea, signs, 0, sea.target, 0)
    const [dx, dy] = view.project(0, sea.target, elevation)
    const px = dx + x,
      py = 84 + dy
    const signal = ocean.trace(sea, signs, 0, sea.target, -18, 18)
    const largest = ocean.largest(signal)
    if (Math.abs(largest.height - study.results.twins[key].height) > 1e-7)
      throw Error('Wave height disagreement')
    const start = x + 52,
      end = x + width - 19,
      X = (t) => start + ((t + 18) * (end - start)) / 36,
      Y = (y) => 530 - y * 12
    const color = i ? ink : teal
    marks += text(x + 14, 53, i ? 'Sea B   /   Reflection' : 'Sea A   /   Focus', 26, ink, 600)
    marks += text(x + width - 16, 56, fixed(largest.height) + ' m', 40, color, 600, 'end')
    marks +=
      '<circle cx="' +
      px +
      '" cy="' +
      py +
      '" r="9" fill="' +
      ink +
      '" fill-opacity=".85" stroke="' +
      dark +
      '" stroke-width="3"/><circle cx="' +
      px +
      '" cy="' +
      py +
      '" r="3.8" fill="' +
      dark +
      '"/>'
    marks += rect(x + 15, 374, 151, 36, '#101b23') + ruler(x + 26, 386, view.scale)
    for (const level of [-5, 0, 5]) {
      marks += path('M' + start + ' ' + Y(level) + 'H' + end, level === 0 ? '#596871' : line, 1)
      marks += text(x + 37, Y(level) + 6, level > 0 ? '+' + level : level, 17, dim, 400, 'end')
    }
    marks += rect(X(largest.begin), 459, X(largest.end) - X(largest.begin), 142, '#24383e')
    for (let t = -18; t <= 18; t += 9) {
      marks += path('M' + X(t) + ' 459v142', t === 0 ? '#61717b' : line, 1, t === 0 ? '5 5' : '')
      marks += text(X(t), 626, (t > 0 ? '+' : '') + t, 17, dim, 400, 'middle')
    }
    marks += path(
      signal.map(([t, y], j) => (j ? 'L' : 'M') + fixed(X(t)) + ' ' + fixed(Y(y))).join(' '),
      color,
      3.5,
    )
  }
  marks += text(28, 666, 'Target elevation (m)    /    Seconds from focus', 19, dim, 400)
  marks += text(w - 28, 666, 'Linear simulation    /    10× vertical scale', 19, dim, 400, 'end')
  marks += path('M680 21V628', line, 1)
  overlays.push({ input: svg(w, h, marks), left: 0, top: 0 })
  await sharp({ create: { width: w, height: h, channels: 4, background: dark } })
    .composite(overlays)
    .png()
    .toFile(join(out, 'phase-twins.png'))
  const single = await seaSurface(ocean.signsFor(sea, 0), 1000, 470, {})
  await sharp(single.bytes, { raw: single.raw }).png().toFile(join(out, 'focus.png'))
}
async function decision() {
  const p = study.checks.policy,
    rule = study.checks.schedules.rules['260']
  const data = p.pilots['260'].linear.readings
  const original = study.results.twins.catalogue.ratios
  const cut = Number(rule.cuts_m[0]),
    err = Number(rule.uncertainty_m)
  const w = 1380,
    h = 742,
    left = 96,
    right = 1327,
    top = 140,
    bottom = 621
  const lo = Math.floor(Math.min(...data)),
    hi = Math.ceil(Math.max(...data))
  const X = (v) => left + ((v - lo) / (hi - lo)) * (right - left),
    Y = (v) => bottom - (v / 11) * (bottom - top)
  let s = rect(0, 0, w, h, dark)
  s += text(57, 65, 'One reading can guide the second launch', 35, ink, 600)
  s += text(
    57,
    104,
    'Each point is one of 1,024 linear seas. Its height shows the largest unmodified target wave.',
    22,
    dim,
  )
  s += rect(X(cut - err), top, X(cut + err) - X(cut - err), bottom - top, '#2c3740')
  for (let y = 0; y <= 10; y += 2) {
    s += path(
      'M' + left + ' ' + Y(y) + 'H' + right,
      y === 8 ? '#efc77d' : line,
      1.4,
      y === 8 ? '6 6' : '',
    )
    s += text(left - 16, Y(y) + 7, y + ' m', 19, y === 8 ? '#efc77d' : dim, 400, 'end')
  }
  for (let v = lo; v <= hi; v++) {
    s += text(X(v), bottom + 32, v + ' m', 18, dim, 400, 'middle')
    s += path('M' + X(v) + ' ' + bottom + 'v6', dim, 1.4)
  }
  s += path('M' + X(cut) + ' ' + top + 'V' + bottom, ink, 2, '4 6')
  for (let i = 0; i < data.length; i++) {
    const x = X(data[i]),
      y = Y(4 * original[i])
    const color = data[i] < cut - err ? '#f5b0b7' : data[i] > cut + err ? teal : '#f8f9fc'
    s += '<circle cx="' + x + '" cy="' + y + '" r="3.2" fill="' + color + '" opacity=".67"/>'
  }
  for (const n of [0, 778]) {
    const x = X(data[n]),
      y = Y(4 * original[n])
    const at = n === 0 ? y - 24 : y + 46
    s +=
      '<circle cx="' +
      x +
      '" cy="' +
      y +
      '" r="9" fill="' +
      dark +
      '" stroke="' +
      ink +
      '" stroke-width="3"/>'
    s += path('M' + (x + 8) + ' ' + y + ' l76 ' + (at - y), ink, 1.7)
    s += rect(x + 82, at - 19, 217, 34, dark)
    s += text(x + 89, at + 6, '#' + n + '   /   ' + fixed(4 * original[n]) + ' m', 21, ink, 600)
  }
  s += text(left + 16, top + 34, 'Schedule B', 24, '#f5b0b7', 600)
  s += text(X(cut) + 8, top + 34, '−2.725 m', 18, ink)
  s += text(right - 18, top + 34, 'Schedule A', 24, teal, 600, 'end')
  s += text(left, 703, 'True pilot elevation at −31 s', 23, ink, 600)
  s += text(
    right,
    703,
    'In the shaded band either schedule works at ±39 cm pilot error.',
    20,
    dim,
    400,
    'end',
  )
  await sharp(svg(w, h, s))
    .png()
    .toFile(join(out, 'decision.png'))
}
async function placement() {
  const lab = require(join(web, 'atlas.js')),
    mode = study.checks
  const a = lab.calculate(sea, mode.menus)
  const { pixels, hits } = lab.colors(a.radius, 0.55)
  if (hits.length !== 13 || lab.colors(a.binary, 0.55).hits.length !== 1)
    throw Error('Unexpected candidate count')
  const w = 1360,
    h = 820,
    left = 91,
    top = 123,
    width = 1176,
    height = 591
  const X = (i) => left + (width * ((i % lab.width) + 0.5)) / lab.width
  const Y = (i) => top + height * (1 - (Math.floor(i / lab.width) + 0.5) / lab.height)
  const spot = a.sign,
    x = X(spot),
    y = Y(spot)
  const image = await sharp(Buffer.from(pixels), {
    raw: { width: lab.width, height: lab.height, channels: 4 },
  })
    .resize(width, height, { kernel: 'nearest', fit: 'fill' })
    .png()
    .toBuffer()
  let marks = text(left, 54, 'Where can a reading change the launch?', 34, ink, 600)
  marks += text(left, 92, '74,112 positions  /  linear model  /  target error ±55 cm', 22)
  marks += text(left + width, 55, '13 sites     ·     1 works by sign', 23, teal, 600, 'end')
  for (const v of [0, 144, 288, 432, 576]) {
    const yy = Y(lab.index(0, v))
    marks += text(left - 13, yy + 6, v, 18, dim, 400, 'end')
  }
  for (const v of [-576, -288, 0, 288, 573]) {
    marks += text(
      X(lab.index(v, 0)),
      top + height + 29,
      v < 0 ? '−' + Math.abs(v) : v,
      18,
      dim,
      400,
      'middle',
    )
  }
  for (const i of hits) {
    marks +=
      '<circle cx="' +
      X(i) +
      '" cy="' +
      Y(i) +
      '" r="1.65" fill="#ffd479" stroke="#161616" stroke-width=".8"/>'
  }
  marks +=
    '<circle cx="' + x + '" cy="' + y + '" r="17" stroke="#fff" stroke-width="2.4" fill="none"/>'
  marks += path('M' + (x - 11) + ' ' + (y - 14) + ' l-42 -46 h-200', ink, 1.7)
  marks += text(x - 60, y - 71, '(336, 408) m', 22, ink, 600, 'end')
  marks += text(left, 793, 'East and north in metres. Brighter regions allow more error.', 20)
  marks += text(
    left + width,
    793,
    'Gold points pass the full-reading test.',
    20,
    '#ffd479',
    500,
    'end',
  )
  const a0 = 114,
    y0 = 152
  marks += rect(a0, y0, 301, 201, dark)
  marks += text(a0 + 17, y0 + 32, 'The 13 sites', 21, ink, 600)
  marks += text(a0 + 150, y0 + 32, '3 m spacing', 17, dim)
  for (let y = 399; y <= 411; y += 3) {
    for (let x = 333; x <= 339; x += 3) {
      const i = lab.index(x, y),
        cx = a0 + 40 + (x - 333) * 10,
        cy = y0 + 60 + (411 - y) * 9
      marks +=
        '<circle cx="' +
        cx +
        '" cy="' +
        cy +
        '" r="6" fill="' +
        (hits.includes(i) ? '#ffd479' : line) +
        '"/>'
      if (i === spot)
        marks +=
          '<circle cx="' +
          cx +
          '" cy="' +
          cy +
          '" r="11" fill="none" stroke="' +
          teal +
          '" stroke-width="2.5"/>'
    }
  }
  marks += text(a0 + 135, y0 + 77, 'Sign rule', 18, teal, 600)
  marks += text(a0 + 135, y0 + 101, '(336, 408) m', 17, ink)
  marks += text(a0 + 135, y0 + 144, 'Other sites need', 16, dim)
  marks += text(a0 + 135, y0 + 165, 'the full reading.', 16, dim)
  await sharp({ create: { width: w, height: h, channels: 4, background: dark } })
    .composite([
      { input: image, left, top },
      { input: svg(w, h, marks), top: 0, left: 0 },
    ])
    .png()
    .toFile(join(out, 'probe-atlas.png'))
}

async function adaptiveFigure() {
  const w = 1344,
    h = 626
  const P = require(join(web, 'planner.js'))
  const A = require(join(web, 'adaptive.js'))
  const survey = require(join(web, 'repairview.js'))
  const c = study.checks
  // Rebuild the six-sensor table in integer units from the analysis.
  const q = survey.list('veto2', c)
  const levels = q.layout.levels_um
  const t = {
    sensors: levels.map((_, j) => ({ name: 'P' + (j + 1), cost: 1, ready: 0 })),
    actions: q.all[0].actions.map((a) => a.title),
    rows: q.all.map((r) => ({
      name: String(r.w),
      readings: levels.map((v) => v[r.w]),
      losses: r.actions.map((a) => a.score),
    })),
  }
  const policy = c.strategy_veto2
  function run(world) {
    if (world === null) return A.follow(t, policy, [], true)
    let replies = []
    while (true) {
      const v = A.follow(t, policy, replies)
      if (v.status !== 'request') return v
      const k = t.sensors.findIndex((m) => m.name === v.next)
      const [a, b] = t.rows[world].readings[k]
      replies.push(P.dec(Math.floor((a + b) / 2)))
    }
  }
  const rect = (x, y, width, height, fill) =>
    '<rect x="' +
    x +
    '" y="' +
    y +
    '" width="' +
    width +
    '" height="' +
    height +
    '" fill="' +
    fill +
    '"/>'
  let m = rect(0, 0, w, h, dark)
  m += text(56, 57, 'SIX AVAILABLE GAUGES    /    1,024 POSSIBLE SEAS', 19, teal, 700)
  m += text(1288, 57, 'Startup pilot    ·    ±55 cm', 19, dim, 400, 'end')
  m += text(56, 117, 'Let the reading choose the next question', 40, ink, 700)
  m += text(
    56,
    161,
    'Each number below a gauge counts the seas that still fit every answer on that path.',
    23,
  )
  for (let j = 0; j < 5; j++)
    m += text(309 + j * 160, 226, 'Read ' + (j + 1), 19, dim, 500, 'middle')
  m += text(1254, 226, 'Allowed action', 19, dim, 500, 'end')
  for (const [i, world, label] of [
    [0, 4, 'World 4'],
    [1, 846, 'World 846'],
    [2, null, 'Worst case'],
  ]) {
    const result = run(world)
    const color = i === 2 ? '#ffce86' : teal
    const y = 284 + i * 102
    m += path('M56 ' + (y - 40) + 'H1288', line, 1)
    m += text(56, y + 12, label, 24, ink, 600)
    m += path('M237 ' + y + 'H1077', line, 2)
    for (let k = 0; k < result.history.length; k++) {
      const r = result.history[k]
      const x = 309 + k * 160
      m += rect(x - 44, y - 24, 88, 46, i === 2 ? '#312b22' : '#12373a')
      m += text(x, y + 8, r.sensor, 24, color, 700, 'middle')
      m += text(x, y + 50, r.compatible, 21, ink, 400, 'middle')
    }
    m += text(1254, y + 10, result.actions.join(' / '), 24, color, 700, 'end')
  }
  m += path('M56 557H1288', line, 1)
  m += text(
    56,
    596,
    'The first two paths use rounded interval midpoints. The third forces five readings against this policy.',
    20,
  )
  await sharp(svg(w, h, m))
    .png()
    .toFile(join(out, 'questions.png'))
}

async function clockFigure() {
  const w = 1344,
    h = 644,
    amber = '#f6c779'
  const r = study.checks.clock_study.cases['gfaks89.dat']
  const grid = r.clock.high.spacing
  const ends = r.clock.high.first_ends
  if (
    ends.length !== r.clock.high.runs ||
    r.clock.rows !== 13 * grid.samples ||
    grid.phase !== grid.samples - 1 ||
    grid.seconds !== '1200'
  )
    throw Error('Check the observed clock')
  const marked = new Set(ends.map((i) => Math.floor(i / grid.samples)))
  const gaps = study.checks.clock_raw['gfaks89.dat'].gaps
  const rect = (x, y, width, height, color) =>
    '<rect x="' +
    x +
    '" y="' +
    y +
    '" width="' +
    width +
    '" height="' +
    height +
    '" fill="' +
    color +
    '"/>'
  let m = rect(0, 0, w, h, dark)
  m += text(56, 54, 'GULLFAKS C     /     NORTH SEA     /     24 DEC 1989', 18, teal, 700)
  m += text(w - 56, 54, '2.5 Hz    ·    39,000 rows', 19, dim, 400, 'end')
  m += text(56, 111, 'The same peak at the end of six intervals', 38, ink, 700)
  m += text(
    56,
    150,
    'Last observed sample of each run at the record maximum, counted from the start of the file',
    22,
  )
  for (let i = 0; i < 13; i++) {
    const x = 56 + i * 95,
      chosen = marked.has(i)
    if (gaps.some(([a, b]) => a <= i * grid.samples && b >= (i + 1) * grid.samples)) {
      m +=
        text(x + 45, 217, 'Gap', 21, dim, 500, 'middle') +
        path('M' + x + ' 239h90', line, 2, '4 5')
      continue
    }
    m += rect(x, 179, 90, 62, chosen ? '#312a22' : '#1b252c')
    m += rect(x, 237, 90, 4, chosen ? amber : line)
    if (chosen) m += rect(x + 86, 179, 4, 62, amber)
    m += text(x + 41, 218, String(i + 1), 24, chosen ? amber : dim, chosen ? 700 : 400, 'middle')
  }
  m += text(56, 274, 'Successive 20-minute intervals', 19)
  m += text(w - 56, 274, 'The last run reaches the end of the file.', 19, dim, 400, 'end')
  m += path('M56 304H1288', line, 2)
  m += text(56, 355, 'Which method retrieves the wave more accurately?', 29, ink, 700)
  m += text(
    56,
    390,
    'Mean absolute error in centimetres after four requests. Shorter bars are better.',
    21,
  )
  for (const [i, key, title] of [
    [0, 'all', 'All eligible blocks'],
    [1, 'without_high', 'Set aside blocks touching the peak'],
  ]) {
    const x = 56 + 634 * i
    const c = r.comparison[key]
    m += text(x, 446, title, 22, ink, 600)
    m += text(x + 574, 446, c.blocks + ' blocks', 19, dim, 400, 'end')
    for (const [j, k, label] of [
      [0, 'learned', 'Learned rule'],
      [1, 'spline', 'Cubic spline'],
    ]) {
      const y = 479 + 46 * j
      const value = 100 * Number(c[k + '_m'])
      const color = c.winner === k ? teal : '#92aaba'
      m += text(x, y + 14, label, 20, c.winner === k ? teal : dim, 500)
      m += rect(x + 148, y, 354, 15, '#202b33') + rect(x + 148, y, (354 * value) / 70, 15, color)
      m += text(x + 574, y + 15, value.toFixed(2), 21, color, 700, 'end')
    }
  }
  m += path('M56 573H1288', line, 1)
  m += text(
    56,
    615,
    'Sensitivity analysis    /    A repeated value is a reason to check the instrument. Its cause is unknown.',
    20,
    dim,
  )
  await sharp(svg(w, h, m))
    .png()
    .toFile(join(out, 'clock.png'))
}

// A shared report is impossible when every residual triple's spread exceeds
// twice the allowed error. Pixel colours portray samples. The certified
// off-grid value comes from outward-rounded pilot intervals.
async function sixthGauge() {
  const p = require(join(web, 'placement.js'))
  const c = study.checks,
    groups = p.groups(c)
  const proof = c.placement.extra
  const position = proof.site_mm.map((n) => n / 1000)
  const grid = p.field(sea, groups),
    zoom = p.field(sea, groups, position)
  const error = 1.46
  const scan = c.site_choices.trials.find((r) => r.error_m === error)
  const guess = scan.choices.separation
  const best = grid.radii[grid.best],
    floor = proof.minimum_um / 2e6
  const direct = Math.min(...p.spreads(sea, groups, ...position)) / 2
  const col = grid.best % grid.width,
    row = Math.floor(grid.best / grid.width)
  const [gx, gy] = guess.site_m
  const wide = p.color(grid, error),
    detail = p.color(zoom, error)
  if (
    groups.length !== 7 ||
    c.site_choices.points !== 73728 ||
    c.site_choices.points !== grid.radii.length ||
    grid.step !== 3 ||
    zoom.step !== 1 / 16 ||
    grid.width !== 384 ||
    grid.height !== 192 ||
    scan.accepted !== 0 ||
    wide.clear ||
    !detail.clear ||
    gx !== grid.left + (col + 0.5) * grid.step ||
    gy !== grid.north - (row + 0.5) * grid.step ||
    Math.abs(best - guess.scores.separation) > 5e-9 ||
    best >= error ||
    floor <= error ||
    direct < floor ||
    direct > proof.maximum_um / 2e6
  )
    throw Error('Check the sixth gauge comparison')
  const w = 1408,
    h = 824,
    left = 48,
    right = 720,
    width = 640,
    height = 320,
    top = 205
  const amber = '#ffd28e'
  const circle = (x, y, r, fill, stroke, weight) =>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${weight}"/>`
  const point = (x, y) => [
    ((x - zoom.left) * width) / (zoom.width * zoom.step) + right,
    ((zoom.north - y) * height) / (zoom.height * zoom.step) + top,
  ]
  const panels = []
  const level = (v) => Math.floor(12 * Math.sqrt(Math.max(0, error - v)))
  for (const [a, origin, field] of [
    [wide, left, grid],
    [detail, right, zoom],
  ]) {
    const pixels = a.pixels
    // Increase contrast within the failing region, preserving the pass class.
    // More closely spaced contours make the shallow maximum visible at 48×.
    for (let j = 0; j < field.radii.length; j++) {
      const score = field.radii[j]
      // The live map highlights both sides of a boundary. In print, reserve
      // teal exclusively for samples that satisfy the strict inequality.
      if (score > error) {
        pixels.set([57, 201, 192, 255], j * 4)
        continue
      }
      const boundary =
        field === zoom &&
        ((j >= field.width && level(score) !== level(field.radii[j - field.width])) ||
          (j % field.width && level(score) !== level(field.radii[j - 1])))
      // Exclude the bright edge overlay on the lower side of the contour.
      const edge = pixels[4 * j] > 70
      for (let k = 0; k < 3; k++) {
        const channel = edge ? [70, 94, 116][k] : pixels[4 * j + k]
        pixels[4 * j + k] =
          field === grid ? 1.7 * channel - [9, 13, 21][k] : channel * (boundary ? 1.36 : 1)
      }
    }
    const input = await sharp(Buffer.from(pixels), {
      raw: { width: field.width, height: field.height, channels: 4 },
    })
      .resize(width, height, { kernel: 'nearest' })
      .png()
      .toBuffer()
    panels.push({ input, left: origin, top })
  }
  let m = text(left, 49, 'LINEAR PILOT    /    1,024 MODEL SEAS', 19, teal, 700)
  m += text(w - left, 49, 'Five installed gauges    ·    ±0.55 m each', 20, dim, 400, 'end')
  m += text(left, 103, 'A sixth gauge works between grid points', 40, ink, 700)
  m += text(
    left,
    143,
    'Seven triples of seas can still share the same readings. Can one more gauge rule this out at ±1.46 m?',
    23,
  )
  m += text(left, 188, '3 m grid    /    1,152 m × 576 m', 23, ink, 600)
  m += text(left + width, 188, '0 of 73,728 pass', 22, amber, 600, 'end')
  m += text(right, 188, 'Same patch at 48×', 23, ink, 600)
  m += text(w - left, 188, '24 m × 12 m', 21, dim, 400, 'end')
  // Mark the actual 24 m by 12 m footprint on the whole half-period.
  const x = left + ((zoom.left - grid.left) * width) / (grid.width * grid.step)
  const y = top + ((grid.north - zoom.north) * height) / (grid.height * grid.step)
  const size = (width * zoom.step) / grid.step
  m += path(`M${x} ${y} h${size} v${size / 2} h-${size} z`, teal, 2.4)
  m += path(`M${x + size / 2} ${y - 5}v-37l45 -44h82`, ink, 1.8)
  m += text(x + size / 2 + 46, y - 97, 'Detail', 20, ink, 600)
  // Plot the original lattice over the 6.25 cm sampling of the detail.
  for (let a = 0; a < grid.width; a++) {
    const east = grid.left + (a + 0.5) * grid.step
    const [sx] = point(east, 0)
    if (sx < right || sx > right + width) continue
    for (let b = 0; b < grid.height; b++) {
      const north = grid.north - (b + 0.5) * grid.step
      const [, sy] = point(east, north)
      if (sy < top || sy > top + height) continue
      m += circle(sx, sy, 4, ink, dark, 1.5)
    }
  }
  const [cx, cy] = point(...position),
    [px, py] = point(gx, gy)
  m += circle(cx, cy, 6, dark, ink, 2.5)
  m += circle(px, py, 10, dark, amber, 3)
  m += circle(px, py, 3, amber, amber, 0)
  m += path(`M${cx - 6} ${cy - 5}l-85 -79h-158`, dark, 5)
  m += path(`M${cx - 6} ${cy - 5}l-85 -79h-158`, teal, 2.5)
  m += rect(right + 44, top + 31, 184, 41, dark)
  m += text(right + 136, top + 59, 'Certified site', 21, teal, 600, 'middle')
  m += path(`M${px + 9} ${py + 7}l74 83h150`, dark, 5)
  m += path(`M${px + 9} ${py + 7}l74 83h150`, amber, 2.5)
  m += rect(right + 437, top + 269, 188, 41, dark)
  m += text(right + 531, top + 297, 'Best grid site', 21, amber, 600, 'middle')
  m += text(left, 560, 'North is up. Brighter blue allows more error.', 20)
  m += circle(right + 6, 553, 4, ink, ink, 0)
  m += text(right + 23, 560, 'Original grid', 20)
  m += rect(right + 188, 545, 15, 15, '#39c9c0')
  m += text(right + 215, 560, 'Passes at ±1.46 m in the 6.25 cm scan', 20)
  m += path('M48 588H1360', line, 2)
  const mid = 1100,
    scale = 112
  m += text(left, 630, 'Gauge location', 21, ink, 600)
  m += text(265, 630, 'East, north (m)', 21, ink, 600)
  m += text(570, 630, 'Error limit (m)', 21, ink, 600)
  m += text(mid, 630, 'Margin relative to 1.46 m', 21, ink, 600, 'middle')
  m += path(`M${mid} 649V755`, dim, 2)
  const loc = (xy, digits) => xy.map((v) => v.toFixed(digits).replace('-', '−')).join(', ')
  for (const [label, y, xy, digits, v, color] of [
    ['Best grid site', 677, guess.site_m, 1, best, amber],
    ['Certified site', 731, position, 3, floor, teal],
  ]) {
    const margin = (v - error) * 1000
    const pass = margin > 0
    const x2 = mid + margin * scale
    m += text(left, y + 7, label, 22, color, 600)
    m += text(265, y + 7, loc(xy, digits), 22, ink)
    m += text(570, y + 7, pass ? '≥ ' + v.toFixed(7) : '≈ ' + v.toFixed(6), 22, ink)
    m += rect(Math.min(mid, x2), y - 7, Math.abs(x2 - mid), 14, color)
    m += text(
      pass ? x2 + 14 : mid + 14,
      y + 7,
      (pass ? '≥ ' : '−') + Math.abs(margin).toFixed(pass ? 4 : 3) + ' mm',
      21,
      color,
      600,
    )
  }
  m += text(
    left,
    792,
    'The error must be strictly below the limit. The certified value uses interval bounds at the stated coordinates.',
    20,
  )
  panels.push({ input: svg(w, h, m), left: 0, top: 0 })
  await sharp({ create: { width: w, height: h, channels: 4, background: dark } })
    .composite(panels)
    .png()
    .toFile(join(out, 'placement.png'))
}

twins()
  .then(decision)
  .then(placement)
  .then(clockFigure)
  .then(adaptiveFigure)
  .then(sixthGauge)
  .catch((e) => {
    console.error(e)
    process.exitCode = 1
  })
