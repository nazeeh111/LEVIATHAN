'use strict'
// All 74,112 readings are evaluated from the actual directional modes.
// Only mutually incompatible requirements enter the scalar margin.
const ProbeAtlas = (() => {
  const width = 384,
    height = 193
  const point = (i) => [(i % width) * 3 - 576, Math.floor(i / width) * 3]
  const index = (x, y) => (y / 3) * width + (x + 576) / 3
  const limit = 8000000,
    guard = 0.00001
  function calculate(sea, menu) {
    const A = [],
      B = []
    for (let w = 0; w < menu.worlds; w++) {
      const a = menu.loss.A[w][1] < limit,
        b = menu.loss.B[w][1] < limit
      if (!a && !b) throw Error('A world has no certified response')
      if (!a) B.push(w)
      if (!b) A.push(w)
    }
    const ids = [...A, ...B]
    const n = width * height,
      m = sea.kx.length
    const radius = new Float64Array(n),
      binary = new Float64Array(n)
    const conflicts = new Uint16Array(2 * n),
      edge = new Uint16Array(n)
    const X = new Float64Array(width * m),
      E = new Float64Array(m),
      O = new Float64Array(m)
    const groups = new Float64Array(10),
      levels = new Float64Array(ids.length)
    for (let i = 0; i < width; i++) {
      const x = i * 3 - 576
      for (let j = 0; j < m; j++)
        X[i * m + j] =
          2 * sea.amplitude[j] * Math.cos(sea.kx[j] * x + sea.phase[j] + 75 * sea.omega[j])
    }
    let best = 0,
      sign = 0
    for (let r = 0; r < height; r++) {
      for (let j = 0; j < m; j++) {
        E[j] = Math.cos(sea.ky[j] * r * 3) * Math.cos(sea.split[j])
        O[j] = Math.sin(sea.ky[j] * r * 3) * Math.sin(sea.split[j])
      }
      for (let i = 0; i < width; i++) {
        const k = r * width + i
        groups.fill(0)
        let base = 0
        for (let j = 0; j < m; j++) {
          const v = X[i * m + j]
          base += v * E[j]
          groups[sea.group[j]] += v * O[j]
        }
        let margin = Infinity,
          gap = Infinity
        for (let w = 0; w < ids.length; w++) {
          let v = base
          for (let j = 0; j < 10; j++) v += ids[w] & (1 << j) ? -groups[j] : groups[j]
          levels[w] = v
          const h = w < A.length ? v : -v
          if (h < margin) {
            margin = h
            edge[k] = ids[w]
          }
          if (w < A.length) continue
          for (let a = 0; a < A.length; a++) {
            const d = v - levels[a],
              sep = (d > 0 ? d : -d) * 0.5
            if (sep < gap) {
              gap = sep
              conflicts[2 * k] = ids[a]
              conflicts[2 * k + 1] = ids[w]
            }
          }
        }
        radius[k] = gap
        binary[k] = margin
        if (gap > radius[best]) best = k
        if (margin > binary[sign]) sign = k
      }
    }
    return { radius, binary, best, sign, edge, conflicts, onlyA: A, onlyB: B }
  }
  function colors(values, noise) {
    const pixels = new Uint8ClampedArray(4 * width * height),
      hits = []
    for (let i = 0; i < values.length; i++) {
      const score = values[i]
      const j = ((height - 1 - Math.floor(i / width)) * width + (i % width)) * 4
      const a = Math.pow(Math.min(1, Math.max(0, score) / 0.58), 0.54)
      pixels[j] = 11 + 86 * a * a
      pixels[j + 1] = 28 + 198 * a
      pixels[j + 2] = 43 + 164 * a
      pixels[j + 3] = 255
      if (score > noise + guard) {
        pixels[j] = 255
        pixels[j + 1] = 214
        pixels[j + 2] = 114
        hits.push(i)
      }
    }
    return { pixels, hits }
  }
  return { width, height, index, point, calculate, colors, guard }
})()
if (typeof module !== 'undefined') module.exports = ProbeAtlas
let probeData
function probeScreen(acceptTable) {
  const lib = ProbeAtlas,
    menu = Study.checks.menus
  if (!probeData) probeData = lib.calculate(sea, menu)
  const q = probeData
  let method = 'binary',
    n = q.sign,
    noise = 0.55,
    good = []
  const screen = box(
    header('Where could one measurement work?', unit('Linear · startup')) +
      '<div class="filters">' +
      tabs(
        'scoreMode',
        [
          ['binary', 'Positive or negative'],
          ['radius', 'Full reading'],
        ],
        method,
      ) +
      '<span class="grow"></span><span id="passing" class="hint"></span></div>' +
      '<div class="scan-plane"><canvas id="scanGrid" aria-label="Probe search on a three metre grid. Use the arrow keys to move the probe." tabindex="0"></canvas><i id="scanPoint"></i></div>' +
      '<div class="scan-ends"><span>−576 m</span><span>East coordinate</span><span>573 m</span></div>' +
      '<div class="scan-key"><i></i><span>Low to high margin</span><b></b><span>Clears the error</span></div>' +
      '<p>North runs from 0 m at the bottom to 576 m at the top. Select the plane or use the arrow keys. The highlighted points exceed the error by more than ten micrometres in this numerical search.</p>' +
      '<div class="filters">' +
      labelButton('findBest', 'Best location', null, 'text-action') +
      labelButton('nearProbe', 'Try (333, 402)', null, 'text-action') +
      labelButton('nextProbe', 'Next passing point', null, 'text-action') +
      '</div>',
  )
  const response = box(
    header('Probe location', unit('3 m spacing')) +
      '<div id="scanCoord" class="design-picked"></div>' +
      '<label class="control-label" for="scanNoise">Measurement error<output id="scanValue"></output></label>' +
      '<input id="scanNoise" type="range" min="0" max="60" value="55" step="1">' +
      '<div id="scanAnswer" aria-live="polite"></div>' +
      '<div class="filters">' +
      labelButton('sendProbe', 'Open in designer', null, 'outline') +
      labelButton('saveProbe', 'Save CSV', null, 'text-action') +
      '</div>',
  )
  const notes = box(
    header('What is limiting the decision?') +
      '<p>Out of 1,024 grouped seas, ' +
      q.onlyA.length +
      ' require A in the conservative table and ' +
      q.onlyB.length +
      ' require B. The rest admit both. These are the only conflicts the search must separate. The original line cannot distinguish them.</p>' +
      '<div id="scanLimits"></div>',
  )
  const bound = box(
    header('What is checked?') +
      '<p>The sign rule takes A when the pilot reads positive and B for negative. The full reading allows any decision function. The plane tests the fixed pair of programs. There is a separate integer proof for (336, 408) m, with a 55 cm error allowance.</p>' +
      '<p>Other positions are floating-point proposals. Opening the table tests the full reading. Use the command below with a source checkout to enclose the selected point independently.</p><code id="verifySpot" class="formula"></code>' +
      link('design/sign', 'Use the checked table'),
  )
  $('content').innerHTML =
    intro(
      'Find a pilot sensor',
      'Search 74,112 positions in a periodic tank at the instant of launch.',
      link('design', 'Back to designer'),
    ) +
    split(screen, response) +
    pair(notes, bound)
  const canvas = $('scanGrid')
  canvas.width = lib.width
  canvas.height = lib.height
  const ctx = canvas.getContext('2d')
  function reading(i, x, y) {
    return Ocean.elevation(sea, Ocean.signsFor(sea, i), x, y, -75)
  }
  function relocate(i) {
    if (!Number.isInteger(i) || i < 0 || i >= lib.width * lib.height) return
    n = i
    const [x, y] = lib.point(n)
    const level = q[method][n]
    const passed = level > noise + lib.guard
    const a = q.conflicts[2 * i],
      b = q.conflicts[2 * i + 1],
      f = q.edge[i]
    $('scanPoint').style.left = (((i % lib.width) + 0.5) / lib.width) * 100 + '%'
    $('scanPoint').style.top = 100 - ((y / 3 + 0.5) / lib.height) * 100 + '%'
    put('scanCoord', '(' + x + ', ' + y + ') m')
    $('scanAnswer').innerHTML =
      line(method === 'binary' ? 'Signed margin' : 'Open error radius', fmt(level, 5) + ' m') +
      line('Numerical screen', passed ? 'Passes' : 'Does not pass') +
      line('Closest conflict', a + ' and ' + b) +
      '<p>' +
      (method === 'binary'
        ? level <= 0
          ? 'Even without error, the sign cannot certify these stored commands at this point.'
          : 'The closest incompatible command boundary is set by world ' + f + '.'
        : 'The radius is half the smallest difference between readings that require opposite actions.') +
      '</p>'
    const ids = method === 'binary' ? [...new Set([f, a, b])] : [a, b]
    $('scanLimits').innerHTML = table(
      ['World', 'Reading', 'Required'],
      ids.map((w) => [w, fmt(reading(w, x, y), 6) + ' m', q.onlyA.includes(w) ? 'A' : 'B']),
    )
    put('verifySpot', 'python -B verification/site_table.py ' + x + ' ' + y + ' --out point.csv')
  }
  function paint() {
    const v = lib.colors(q[method], noise)
    good = v.hits
    put('scanValue', Math.round(noise * 100) + ' cm')
    put('passing', count(good.length) + ' / 74,112')
    $('nextProbe').disabled = !good.length
    if (ctx) ctx.putImageData(new ImageData(v.pixels, lib.width, lib.height), 0, 0)
    relocate(n)
  }
  function csv() {
    const [x, y] = lib.point(n)
    if (x === 336 && y === 408) return Planner.startup(menu, Study.checks.sign)
    return Planner.startup(menu, {
      levels_um: menu.loss.A.map((_, w) => {
        const z = reading(w, x, y) * 1e6
        return [Math.floor(z) - 1, Math.ceil(z) + 1]
      }),
    }).replace('read:Start', 'read:Proposal')
  }
  $('sendProbe').onclick = () => acceptTable(csv(), String(noise))
  $('saveProbe').onclick = () => saveText('point.csv', csv(), 'text/csv')
  $('scanNoise').oninput = (ev) => {
    noise = Number(ev.target.value) / 100
    paint()
  }
  pick('scoreMode', (v) => {
    method = v
    paint()
  })
  $('findBest').onclick = () => relocate(method === 'binary' ? q.sign : q.best)
  $('nearProbe').onclick = () => relocate(lib.index(333, 402))
  $('nextProbe').onclick = () => relocate(good.find((x) => x > n) ?? good[0])
  canvas.onclick = (e) => {
    const r = canvas.getBoundingClientRect()
    const i = Math.min(
      lib.width - 1,
      Math.max(0, Math.floor(((e.clientX - r.left) * lib.width) / r.width)),
    )
    const j = Math.min(
      lib.height - 1,
      Math.max(0, Math.floor(((e.clientY - r.top) * lib.height) / r.height)),
    )
    relocate((lib.height - 1 - j) * lib.width + i)
  }
  canvas.onkeydown = (e) => {
    const [x, y] = lib.point(n),
      keys = { ArrowRight: [3, 0], ArrowLeft: [-3, 0], ArrowUp: [0, 3], ArrowDown: [0, -3] }
    if (!Object.hasOwn(keys, e.key)) return
    e.preventDefault()
    const [dx, dy] = keys[e.key]
    relocate(lib.index(Math.min(573, Math.max(-576, x + dx)), Math.min(576, Math.max(0, y + dy))))
  }
  paint()
}
