'use strict'
// Re-evaluate the threshold on the same grid. Cell values are stored heights,
// never inferred from colors or interpolated between the measured positions.
const Survey = (() => {
  function compare(before, after, cut) {
    let added = 0,
      retained = 0,
      removed = 0,
      gain = -Infinity,
      drop = -Infinity,
      peak = 0,
      first = null
    for (let i = 0; i < 625; i++) {
      const a = before[i],
        b = after[i]
      if (!Number.isFinite(a) || !Number.isFinite(b)) throw Error('Incomplete survey')
      const x = a >= cut,
        y = b >= cut
      if (!x && y) {
        added++
        if (first == null || b > after[first]) first = i
      }
      if (x && y) retained++
      if (x && !y) removed++
      if (b - a > gain) gain = b - a
      if (a - b > drop) drop = a - b
      if (b > after[peak]) peak = i
    }
    return { added, removed, retained, peak, first, gain, drop }
  }
  function loc(i) {
    return [(i % 25) * 24 - 288, Math.floor(i / 25) * 24 - 288]
  }
  return { compare, loc }
})()
if (typeof module !== 'undefined') module.exports = Survey
function surveyScreen(s) {
  const q = Study.checks.survey
  const index =
    s.surveyCase ?? q.jobs.findIndex(([n, k, g]) => n === 176 && k === 'B' && g === 96)
  const current = q.pairs[Math.max(0, index)]
  const after = current.after.height.flat(),
    before = current.before.height.flat()
  const colors = [
    '#112331',
    '#163342',
    '#1a4450',
    '#18585d',
    '#166c70',
    '#1c8783',
    '#36a89a',
    '#80cfb7',
    '#ffb1a0',
    '#f36c67',
  ]
  const cases = q.jobs.map(([n, k, g], i) => [i, '#' + n + ' · ' + k + ' · ' + g + '²'])
  const map = (values, name, id) => {
    let image = ''
    for (let i = 0; i < 625; i++) {
      const x = 33 + 12 * (i % 25),
        y = 8 + 12 * (24 - Math.floor(i / 25))
      image +=
        '<rect data-index="' +
        i +
        '" x="' +
        x +
        '" y="' +
        y +
        '" width="11.6" height="11.6" fill="' +
        colors[Math.min(9, Math.floor(values[i]))] +
        '"/>'
    }
    for (const tick of [-288, 0, 288]) {
      image +=
        '<text x="' + (183 + tick / 2) + '" y="326" text-anchor="middle">' + tick + '</text>'
      image += '<text x="28" y="' + (162 - tick / 2) + '" text-anchor="end">' + tick + '</text>'
    }
    return (
      '<div class="survey-view">' +
      header(name, unit(Math.max(...values).toFixed(3) + ' m peak')) +
      '<svg role="img" tabindex="0" aria-label="' +
      name +
      ' maximum wave at 25 by 25 survey points. Use arrow keys to move the crosshair." id="' +
      id +
      '" viewBox="0 0 353 338">' +
      image +
      '<path d="M177 122H189M183 116V128" stroke="#fff" stroke-width="1.75" pointer-events="none"/>' +
      '<g id="' +
      id +
      'Cursor" pointer-events="none"><rect width="14" height="14" x="-7" y="-7" fill="none" stroke="#101216" stroke-width="4"/><rect width="14" height="14" x="-7" y="-7" fill="none" stroke="#fff" stroke-width="2"/></g></svg></div>'
    )
  }
  const graphic = box(
    header('Maximum complete wave', unit('Cubic simulation · metres')) +
      '<div class="filters">' +
      select('surveyCase', 'World · command · grid', cases, index) +
      '</div>' +
      '<div class="survey-grid">' +
      map(before, 'Untreated', 'surveyBefore') +
      map(after, 'With ' + current.after.command, 'surveyAfter') +
      '</div>' +
      '<div class="survey-scale"><span>0 m</span>' +
      colors.map((c) => '<i style="background:' + c + '"></i>').join('') +
      '<span>9+ m</span></div>' +
      '<p>One metre per color. Red begins at 8 m. The white cross marks the target (0, 72) m. Coordinates are metres. Select either map or focus it and use the arrow keys.</p>',
  )
  const detail = box(
    header('At the selected point', unit('Same world')) +
      '<div id="chosenPoint" class="design-picked"></div>' +
      '<div class="figures">' +
      metric('Before', '<span id="priorHeight"></span>', 'metres') +
      metric('After', '<span id="nextHeight"></span>', 'metres', true) +
      '</div>' +
      line('Change', '<span id="effect"></span>') +
      '<div class="filters">' +
      labelButton('peakPoint', 'After peak', null, 'text-action') +
      labelButton('targetPoint', 'Target', null, 'text-action') +
      labelButton('newPoint', 'New exceedance', null, 'text-action') +
      '</div>' +
      '<label class="control-label" for="surveyLimit">Count waves at least<output id="surveyLabel"></output></label>' +
      '<input id="surveyLimit" type="range" min="5" max="10" step=".1" value="' +
      (s.surveyLimit ?? 8) +
      '">' +
      '<div id="siteTotals" aria-live="polite"></div><p>The cutoff changes the counts. Map colors always show absolute wave height.</p>',
  )
  const qStart = Study.checks.startup
  const outcome = box(
    header('Did the protected area hold?') +
      line('Inner range before', fmt(current.before.range, 4) + ' m') +
      line('Inner range after', fmt(current.after.range, 4) + ' m') +
      '<p>The range spans any two times at a single location. It can be larger than a complete wave. The protected grid covers 24 m by 24 m with 2 m spacing. This wider survey uses 24 m spacing and 625 points.</p>' +
      link('control/decision', 'Inspect the earlier policy'),
  )
  const why = box(
    header('Which cases were checked?') +
      '<p>Under the startup sign, ' +
      qStart.runs.filter((v) => v.inner >= 8).length +
      ' of ' +
      qStart.runs.length +
      ' selected runs reached 8 m inside. The wider grid reached that wave height in ' +
      qStart.runs.filter((v) => v.wider >= 8).length +
      ' runs. We deliberately followed up wider exceedances, with selected controls and finer replays.</p>' +
      '<p>These comparisons do not measure frequency in nature, show that a particular crest travelled, or cover unsampled places and times.</p>' +
      link('design/relocate', 'Design around the failures'),
  )
  $('content').innerHTML =
    intro(
      'Outside the protected square',
      'Did the launch create a new hazard, reduce an existing one or leave it in place?',
      link('control', 'Back to tank'),
    ) +
    split(graphic, detail) +
    pair(outcome, why)
  let picked = after.indexOf(Math.max(...after))
  function move(i) {
    if (!Number.isInteger(i) || i < 0 || i >= 625) return
    picked = i
    const [x, y] = Survey.loc(i)
    for (const name of ['surveyBefore', 'surveyAfter'])
      $(name + 'Cursor').setAttribute(
        'transform',
        'translate(' + (183 + x / 2) + ' ' + (158 - y / 2) + ')',
      )
    put('chosenPoint', '(' + x + ', ' + y + ') m')
    put('priorHeight', fmt(before[i], 3))
    put('nextHeight', fmt(after[i], 3))
    put('effect', signed(after[i] - before[i], 3) + ' m')
  }
  for (const name of ['surveyBefore', 'surveyAfter']) {
    const v = $(name)
    v.onclick = (e) => {
      if (e.target.hasAttribute('data-index')) move(Number(e.target.dataset.index))
    }
    v.onkeydown = (e) => {
      const keys = { ArrowUp: 25, ArrowDown: -25, ArrowLeft: -1, ArrowRight: 1 }
      if (!Object.hasOwn(keys, e.key)) return
      e.preventDefault()
      e.stopPropagation()
      if (
        (picked % 25 === 0 && e.key === 'ArrowLeft') ||
        (picked % 25 === 24 && e.key === 'ArrowRight')
      )
        return
      move(picked + keys[e.key])
    }
  }
  function compare() {
    const cut = Number($('surveyLimit').value)
    s.surveyLimit = cut
    const r = Survey.compare(before, after, cut)
    put('surveyLabel', fmt(cut, 1) + ' m')
    $('siteTotals').innerHTML =
      line('Newly at threshold', r.added) +
      line('Still at threshold', r.retained) +
      line('Now below', r.removed)
    $('newPoint').disabled = r.first === null
    $('newPoint').onclick = () => move(r.first)
    $('peakPoint').onclick = () => move(r.peak)
  }
  $('surveyCase').onchange = (e) => {
    s.surveyCase = Number(e.target.value)
    refresh()
  }
  $('targetPoint').onclick = () => move(15 * 25 + 12)
  $('surveyLimit').oninput = compare
  move(picked)
  compare()
}
