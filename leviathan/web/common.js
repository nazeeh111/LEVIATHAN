'use strict'
const D = Study.results,
  sea = D.twins.sea
const fmt = (n, d = 2) =>
  n == null
    ? '—'
    : n.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d })
const count = (n) => fmt(n, 0),
  pct = (n, d = 1) => (n == null ? '—' : fmt(100 * n, d) + '%'),
  signed = (x, d = 2) => (x > 0 ? '+' : '') + fmt(x, d)
const el = (key, title, suffix = '') =>
  '<span>' + title + '</span><strong id="' + key + '"></strong>' + suffix
const unit = (s) => '<small class="unit">' + s + '</small>'
const num = (n, u, d = 2) => fmt(n, d) + ' ' + unit(u)
const intro = (title, summary, actions = '') =>
  '<div class="intro"><div><h1>' +
  title +
  '</h1><p>' +
  summary +
  '</p></div>' +
  actions +
  '</div>'
const header = (title, aside = '') =>
  '<div class="row"><h2>' + title + '</h2>' + aside + '</div>'
const box = (body, extra = '') => '<section class="box ' + extra + '">' + body + '</section>'
const pair = (a, b) => '<div class="pair">' + a + b + '</div>'
const split = (a, b) => '<div class="split">' + a + b + '</div>'
const line = (label, value) =>
  '<div class="datum"><span>' + label + '</span><strong>' + value + '</strong></div>'
const labelButton = (id, name, symbol, style = 'outline') =>
  '<button class="' +
  style +
  '" id="' +
  id +
  '">' +
  (symbol ? icon(symbol, 16) : '') +
  name +
  '</button>'
const smallLegend = (label, i = 0, dashed = false) =>
  '<span class="legend"><i style="border-color:' +
  Plot.palette[i] +
  ';border-top-style:' +
  (dashed ? 'dashed' : 'solid') +
  '"></i>' +
  label +
  '</span>'
const plotBox = (id, cls = '') => '<div id="' + id + '" class="plot ' + cls + '"></div>'
function tabs(key, options, value) {
  return (
    '<div class="tabs" id="' +
    key +
    '">' +
    options
      .map(
        ([id, text]) =>
          '<button data-pick="' +
          id +
          '" aria-pressed="' +
          (String(value) === String(id)) +
          '">' +
          text +
          '</button>',
      )
      .join('') +
    '</div>'
  )
}
function select(name, title, values, value) {
  return (
    '<label class="select">' +
    title +
    '<select aria-label="' +
    title +
    '" id="' +
    name +
    '">' +
    values
      .map(
        ([id, label]) =>
          '<option value="' +
          id +
          '"' +
          (String(value) === String(id) ? ' selected' : '') +
          '>' +
          label +
          '</option>',
      )
      .join('') +
    '</select></label>'
  )
}
const table = (headers, rows) =>
  '<div class="table-frame" tabindex="0" role="region" aria-label="' +
  headers[0] +
  ' comparison"><table><thead><tr>' +
  headers.map((h) => '<th scope="col">' + h + '</th>').join('') +
  '</tr></thead><tbody>' +
  rows
    .map(
      (r) =>
        '<tr>' +
        r
          .map((d, i) => (i ? '<td>' + d + '</td>' : '<th scope="row">' + d + '</th>'))
          .join('') +
        '</tr>',
    )
    .join('') +
  '</tbody></table></div>'
const explain = (title, body, opened = false) =>
  '<details ' +
  (opened ? 'open' : '') +
  '><summary>' +
  title +
  '</summary><div class="notes">' +
  body +
  '</div></details>'
const link = (to, label) =>
  '<a class="link" href="#' + to + '">' + label + icon('arrow', 15) + '</a>'
const levelTrace = (points, label = '') => ({ points, label })
const zipSeries = (x, y) => x.map((v, i) => [v, y[i]])
const clockLabel = (t) => (t > 0 ? '+' : '') + fmt(Math.abs(t) < 0.0001 ? 0 : t, 1) + ' s'
const state = {
  design: { example: 'sign' },
  ocean: {
    t: 0,
    mask: 0,
    mode: 'surface',
    yaw: -0.52,
    pitch: 0.53,
    offset: 0,
    layout: 0,
    noise: 3,
    speed: 1,
  },
  field: { case: 1, lead: 3, model: 'raw_vector', t: 0, speed: 1 },
  discovery: {
    section: 'symbols',
    maskMedium: 'deceptive',
    maskMode: 'fine',
    material: 'ripple',
    arrangement: 'designed',
    offset: 0.23,
    badPair: 0,
    permit: 1,
    challenge: 'cubic',
    level: 0,
    phase: 0,
    run: false,
  },
  forecasts: {
    section: 'windows',
    berth: 'amets_b',
    latency: 3,
    cut: 5,
    irishModel: 'physical_ridge',
    receive: 'caloundra',
    hours: 2,
    reference: 'raw_ridge',
    eventRule: 'transport',
    onsetFold: 'early',
    onsetModel: 'paired_cdf',
    job: 'primary',
    fold: 'transfer',
    model: 'equation',
    budget: '7',
    recall: 50,
  },
  sensors: {
    section: 'clocks',
    gauge: { removed: -1, x: -317.77, y: 58.995, error: 0.55, triple: 0 },
    t: 0,
    speed: 1,
    crossGrid: 2,
    crossY: 144,
    rows: 'refined',
    duration: 180,
    at: 48,
    aggregate: 1,
    burst: 0,
    seconds: 5,
    target: 2,
    method: 'hybrid',
    cursor: 60,
    late: 3,
    group: 'all',
    law: 'mixed_fine',
    allowance: 3,
    position: 23,
    network: 'probe',
    grid: 'resolution',
    example: 0,
  },
  control: {
    section: 'tank',
    patch: { view: 'refined', key: 'A2', index: 312, setup: 'balanced', mm: 80 },
    replay: { site: 1, law: 'cubic', time: -7.375, path: 'demonstration', progress: 0 },
    capMs: 260,
    world: 0,
    readError: 0,
    program: 'sparse',
    grid: 144,
    pair: 0,
    timing: null,
    cap: 0,
    mode: 'retimed',
    delay: 0,
    site: 'yura',
    t: 0,
    yaw: -0.52,
    pitch: 0.53,
    speed: 1,
  },
}
const pages = {}
let page = 'ocean',
  playback = null,
  afterResize = [],
  stopRender = () => {}
function pick(id, cb) {
  $(id)
    .querySelectorAll('[data-pick]')
    .forEach(
      (b) =>
        (b.onclick = () => {
          $(id)
            .querySelectorAll('[data-pick]')
            .forEach((o) => o.setAttribute('aria-pressed', String(o === b)))
          cb(b.dataset.pick)
        }),
    )
}
function choose(id, obj, key, numeric = false, cb = refresh) {
  $(id).onchange = (e) => {
    obj[key] = numeric ? Number(e.target.value) : e.target.value
    cb()
  }
}
function put(key, value) {
  $(key).textContent = value
}
function redraw() {
  for (const action of afterResize) action()
}
function watch(action) {
  afterResize.push(action)
  action()
}
function graph(id, series, options = {}) {
  const obj = { move: () => {} }
  watch(() => {
    obj.move = Plot.draw(id, series, options)
  })
  return obj
}
function refresh() {
  const node = document.activeElement
  const id = node?.dataset?.pick !== undefined ? node.parentElement.id : node?.id
  const scroll = window.scrollY
  render(true)
  if (id && $(id)) {
    const point = $(id).querySelector('button[aria-pressed="true"]') ?? $(id)
    point.focus({ preventScroll: true })
  }
  window.scrollTo(0, scroll)
}
function transport(start, end, t, step, speed) {
  return (
    '<div class="transport">' +
    '<button id="play" class="circle" aria-label="Play replay" title="Play or pause">' +
    icon('play') +
    '</button>' +
    '<button id="restart" aria-label="Replay from start" title="Replay from start">' +
    icon('reset') +
    '</button>' +
    '<output id="time">' +
    clockLabel(t) +
    '</output><input type="range" id="scrub" aria-label="Seconds from focus" value="' +
    t +
    '" min="' +
    start +
    '" max="' +
    end +
    '" step="' +
    step +
    '">' +
    '<button id="peak" title="Jump to focus" aria-label="Jump to focus">' +
    icon('target', 17) +
    '<span>Focus</span></button>' +
    '<button id="rate" aria-label="Change replay speed">' +
    speed +
    '×</button></div>'
  )
}
function attachPlayer(s, lo, hi, step, update) {
  let active = false,
    last = 0,
    request = null
  function tick(fast = false) {
    $('scrub').value = s.t
    $('scrub').setAttribute('aria-valuetext', clockLabel(s.t))
    $('scrub').style.setProperty('--pos', pct((s.t - lo) / (hi - lo), 4))
    put('time', clockLabel(s.t))
    update(s.t, fast)
  }
  function pause(redraw = true) {
    active = false
    if (request !== null) cancelAnimationFrame(request)
    $('play').innerHTML = icon('play')
    $('play').setAttribute('aria-label', 'Play replay')
    if (redraw) tick()
  }
  function loop(now) {
    if (!active) return
    if (last) s.t = Math.min(hi, s.t + Math.min(0.18, (now - last) / 1000) * s.speed)
    last = now
    if (s.t >= hi) {
      pause()
      return
    }
    tick(true)
    request = requestAnimationFrame(loop)
  }
  function play() {
    if (active) {
      pause()
      return
    }
    if (s.t >= hi - 0.01) s.t = lo
    $('play').innerHTML = icon('pause')
    $('play').setAttribute('aria-label', 'Pause replay')
    active = true
    last = 0
    request = requestAnimationFrame(loop)
  }
  function jump(t, fast = false) {
    if (active) pause(false)
    s.t = Ocean.clamp(t, lo, hi)
    tick(fast)
  }
  $('play').onclick = play
  $('restart').onclick = () => {
    jump(lo, true)
    play()
  }
  $('scrub').oninput = (e) => jump(Number(e.target.value), true)
  $('scrub').onchange = () => tick()
  $('peak').onclick = () => jump(0)
  $('rate').onclick = () => {
    s.speed = { 1: 2, 2: 4, 4: 0.5, 0.5: 1 }[s.speed]
    put('rate', s.speed + '×')
  }
  playback = { play, pause, jump, move: (d) => jump(s.t + d * step), tick }
  watch(() => tick())
}
function saveText(name, text, type = 'application/json') {
  const blob = new Blob([text], { type })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.download = name
  link.href = url
  document.body.append(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}
function render(stay = false) {
  if (playback) playback.pause(false)
  stopRender()
  stopRender = () => {}
  playback = null
  afterResize = []
  const [route, section] = location.hash.slice(1).split('/')
  page = Object.hasOwn(screens, route) ? route : 'ocean'
  if (!stay && page === 'design') state.design.example = section || 'sign'
  if (!stay && page === 'discovery')
    state.discovery.section = ['response', 'masks'].includes(section) ? section : 'symbols'
  if (!stay && page === 'control')
    state.control.section = [
      'limits',
      'decision',
      'survey',
      'repair',
      'failure',
      'samples',
      'records',
    ].includes(section)
      ? section
      : 'tank'
  if (!stay && page === 'sensors')
    state.sensors.section = ['limits', 'stress', 'design', 'cross', 'place'].includes(section)
      ? section
      : 'clocks'
  if (!stay && page === 'forecasts')
    state.forecasts.section = ['coast', 'onsets', 'ireland'].includes(section)
      ? section
      : 'windows'
  $('rail')
    .querySelectorAll('a')
    .forEach((a) => {
      if (a.getAttribute('href') === '#' + page) a.setAttribute('aria-current', 'page')
      else a.removeAttribute('aria-current')
    })
  document.title = screens[page][1] + ' · LEVIATHAN'
  if (!stay) window.scrollTo(0, 0)
  try {
    pages[page](state[page])
  } catch (err) {
    $('content').innerHTML =
      intro(screens[page][1], 'The experiment could not load.') +
      box('<p id="failure"></p>' + labelButton('retry', 'Try again'))
    put('failure', String(err.message))
    $('retry').onclick = () => render()
    console.error(err)
  }
}
