'use strict'

function placementDetail(k) {
  const c = Study.checks
  const sites = Placement.sites(c, k).sites_mm.slice()
  if (k === 'add-sixth') sites.push(c.placement.extra.site_mm)
  return (
    header('Fixed positions', link('sensors/place', 'Explore the layout')) +
    table(
      ['Gauge', 'East (m)', 'North (m)'],
      sites.map(([x, y], j) => ['G' + (j + 1), fmt(x / 1000, 3), fmt(y / 1000, 3)]),
    ) +
    '<p>A1 and B1 use a one-pair timing change. A2 and B2 change two pairs. Both families are available after the pilot. A score of 8 can encode a veto.</p>' +
    (k === 'add-sixth'
      ? '<p>The fixed-panel calculation gives every gauge the same error. Use the extra-measurement comparison for a less precise sixth gauge.</p>'
      : '') +
    '<div class="filters">' +
    link('design/revised-five', 'Load the revised five') +
    link('control/failure', 'Inspect the failure and repair') +
    '</div>'
  )
}

function placementScreen(s) {
  const c = Study.checks,
    a = c.five,
    proof = c.placement,
    model = s.gauge
  const sites = a.layouts.initial.sites_mm
  const triples = Placement.groups(c)
  const trial = a.surveys.excluded.conservative
  const title = (id, label, min, max, step) =>
    '<label>' +
    label +
    '<input type="number" id="' +
    id +
    '" min="' +
    min +
    '" max="' +
    max +
    '" step="' +
    step +
    '"></label>'
  const map = box(
    header(
      'Where a reading separates the states',
      labelButton('siteZoom', 'Zoom to 24 m', 'zoom'),
    ) +
      '<div class="gauge-plane"><canvas id="siteField" tabindex="0" aria-label="Startup site map. Use arrow keys to move one metre. Hold Shift for ten metres."></canvas>' +
      '<div class="gauge-overlay" aria-hidden="true" id="siteMarks"></div></div>' +
      '<div class="gauge-axis" id="siteAxis"><span>−576 m</span><span>East</span><span>576 m</span></div>' +
      '<div class="gauge-key"><span><i></i>Unseparated</span><span><i></i>Separated</span></div>' +
      '<p id="siteMapNote"></p><p id="siteSummary"></p><p>North increases upwards. The pilot measures elevation at −75 s. Use arrow keys or enter a coordinate to test a position between pixels.</p>',
  )
  const instrument = box(
    header('Test a position') +
      select(
        'placeMode',
        'Change',
        [[-1, 'Add a sixth gauge'], ...sites.map((_, j) => [j, 'Move G' + (j + 1) + ' only'])],
        model.removed,
      ) +
      '<div class="gauge-fields">' +
      title('siteEast', 'East (m)', -576, 576, 0.001) +
      title('siteNorth', 'North (m)', 0, 576, 0.001) +
      '</div>' +
      '<div class="gauge-fields">' +
      title('siteError', 'Error ± (m)', 0, 3, 0.001) +
      labelButton('siteBest', 'Best addition', 'target', 'solid') +
      '</div>' +
      '<div id="siteReading" aria-live="polite"></div>' +
      '<div class="filters">' +
      labelButton('siteBlind', 'Try the centre line', null) +
      labelButton('siteRaise', 'Try ±1.46 m', null) +
      '</div>' +
      '<p>All retained gauges have ±0.55 m error. Reports at the exact boundary can coincide.</p>',
  )
  const configs = [
    ['first-five', 'Initial', a.surveys.linear.conservative.initial],
    ['screened-five', 'Same sites after exclusions', trial.initial],
    ['revised-five', 'Revised sites', trial.revised],
  ]
  const compare = box(
    header('All pairs pass. Seven triples still fail.') +
      '<p>After two numerical simulations rule out four changed commands, each pair in these triples still shares an action or has distinguishable readings. The three states together can share all five readings and have no common action.</p>' +
      select(
        'siteTriple',
        'Inspect states',
        triples.map((g, j) => [j, g.join(' · ')]),
        model.triple,
      ) +
      '<div id="tripleReading"></div>' +
      link('design/screened-five', 'Inspect the failed design'),
  )
  const alternatives = box(
    header('How many fixed gauges?') +
      '<p class="gauge-minimum"><strong>5</strong> needed and sufficient</p>' +
      '<p>Choose among four prepared launch programs and an unchanged launch. With this menu, four fixed positions cannot work anywhere, even at ±0.53 m. Five can work at ±0.55 m.</p>' +
      table(
        ['Panel', 'Min. spread (m)', 'Conflicts left'],
        configs.map(([key, name, r]) => [
          '<a class="link" href="#design/' + key + '">' + name + '</a>',
          fmt(r.minimum_um / 1e6, 6),
          r.blocked.length,
        ]),
      ) +
      '<p>The requirement is strictly above 1.10 m. The revised layout clears it by just 137 micrometres. The calculation covers 1,024 modeled states, a continuous inner square and 628 outside sites.</p>' +
      '<div class="filters">' +
      link('design/add-sixth', 'Try a less precise gauge') +
      link('design/revised-five', 'Use the new locations') +
      '</div>',
  )
  $('content').innerHTML =
    intro(
      'Place gauges',
      'Five installed gauges leave seven conflicts. Can moving one fix them, or do we need another reading?',
      sensorNav(s),
    ) +
    split(map, instrument) +
    '<div id="siteCompare"></div>' +
    pair(compare, alternatives) +
    '<div id="forcedEvidence"></div>' +
    box(
      header('What the proof covers') +
        '<p>Every permitted error is considered. All five positions are fixed before the pilot. In the next launch the hidden signs must repeat. The observations, wave propagation and action table depend on the specified linear model. Observed cubic failures exclude particular choices. Other failures may remain.</p>' +
        explain(
          'How the continuous lower bound works',
          '<p>Each of ' +
            count(proof.lower.pairs) +
            ' conflicting pairs requires at least one gauge to separate it. Bounds on surface curvature exclude impossible regions across ' +
            count(proof.lower.cells) +
            ' cells. A branching proof tries every possible assignment of a selected pair to one of four gauges, reusing the symmetry of unused gauges. All ' +
            count(proof.lower.leaves) +
            ' terminal branches fail.</p>' +
            '<p>Moving just one of the original five also fails. For each removal a small set of conflicts cannot all be separated by a single replacement, anywhere on the continuous surface. With all five retained the best extra gauge has an open error limit between 1.4607655 and 1.460766 m. The printed precision refers only to the mathematical model.</p>',
        ) +
        '<div class="filters">' +
        link('control/repair', 'Compare timing changes') +
        link('control/survey', 'Check wider exposure') +
        '</div>',
    )
  const canvas = $('siteField'),
    ctx = canvas.getContext('2d')
  const overlays = $('siteMarks')
  let field, groups, painted
  const zoomed = () => field?.step < 1
  function mapField(detail) {
    field = Placement.field(sea, groups, detail ? [model.x, model.y] : null)
    painted = null
    $('siteZoom').textContent = detail ? 'Show full tank' : 'Zoom to 24 m'
    $('siteZoom').setAttribute('aria-pressed', String(detail))
    $('siteAxis').innerHTML =
      '<span>' +
      fmt(field.left, detail ? 3 : 0) +
      ' m</span><span>East</span><span>' +
      fmt(field.left + field.width * field.step, detail ? 3 : 0) +
      ' m</span>'
  }
  function inside(x, y) {
    return (
      x >= field.left &&
      x <= field.left + field.step * field.width &&
      y <= field.north &&
      y >= field.north - field.step * field.height
    )
  }
  const optimum = proof.extra.site_mm.map((x) => x / 1000)
  function locate(x, y) {
    model.x = Math.min(576, Math.max(-576, Math.round(1000 * x) / 1000))
    model.y = Math.min(576, Math.max(0, Math.round(1000 * y) / 1000))
    $('siteEast').value = String(model.x)
    $('siteNorth').value = String(model.y)
  }
  function setMode(removed) {
    model.removed = removed
    const add = removed === -1
    $('siteError').disabled = !add
    if (!add) model.error = 0.55
    $('siteError').value = String(model.error)
    groups = Placement.groups(c, removed)
    mapField(add && model.error >= 1.45)
    $('siteMapNote').textContent = add
      ? 'The weakest of the seven triples sets the score. Numbered rings mark the existing gauges. Select the map to place G6.'
      : 'Moving G' +
        (removed + 1) +
        ' leaves ' +
        groups.length +
        ' witness groups that one new position cannot separate. This map tests only those groups. The other four gauges stay in place.'
    draw()
  }
  function renderPlane() {
    if (painted === model.error) return
    const { pixels, clear } = Placement.color(field, model.error)
    const summary = $('siteSummary')
    summary.textContent =
      'North ' +
      fmt(field.north - field.height * field.step, zoomed() ? 3 : 0) +
      ' to ' +
      fmt(field.north, zoomed() ? 3 : 0) +
      ' m. ' +
      count(clear) +
      ' of ' +
      count(field.radii.length) +
      ' pixel centres pass the displayed test at ' +
      (zoomed() ? '6.25 cm' : '3 m') +
      ' spacing.'
    if (!zoomed() && !clear && model.removed === -1 && model.error === 1.46)
      summary.textContent += ' The 3 m grid misses a working location. Try ±1.46 m to zoom in.'
    canvas.width = field.width
    canvas.height = field.height
    if (ctx) ctx.putImageData(new ImageData(pixels, field.width, field.height), 0, 0)
    else
      $('siteMapNote').textContent =
        'Map unavailable. The position fields and interval checks still work.'
    painted = model.error
  }
  function draw() {
    const add = model.removed === -1
    const x = model.x,
      y = model.y,
      r = model.error
    const gaps = Placement.spreads(sea, groups, x, y)
    const least = Math.min(...gaps),
      id = groups[gaps.indexOf(least)]
    const pinned = add && x === optimum[0] && y === optimum[1]
    const label = !add
      ? 'One move cannot repair this layout'
      : r * 2 >= proof.extra.maximum_um / 1e6
        ? 'No placement can tolerate this error'
        : pinned && r * 2 < proof.extra.minimum_um / 1e6
          ? 'Verified for all seven triples'
          : Math.abs(least - 2 * r) < 1e-8
            ? 'Near equality · check exact bounds'
            : least > 2 * r
              ? 'Separates all seven in the preview'
              : 'A shared report remains in the preview'
    const good = add && least > 2 * r + 1e-8
    if (!inside(x, y)) mapField(zoomed())
    renderPlane()
    const place = (x, y) =>
      'left:' +
      (100 * (x - field.left)) / (field.width * field.step) +
      '%;top:' +
      (100 * (field.north - y)) / (field.height * field.step) +
      '%'
    overlays.innerHTML =
      sites
        .map(([a, b], j) =>
          j === model.removed || !inside(a / 1000, b / 1000)
            ? ''
            : '<span style="' + place(a / 1000, b / 1000) + '">' + (j + 1) + '</span>',
        )
        .join('') +
      '<b style="' +
      place(x, y) +
      '"></b>'
    $('siteReading').innerHTML =
      '<p class="gauge-outcome ' +
      (good ? 'good' : '') +
      '">' +
      label +
      '</p>' +
      line('Weakest group', id.join(' · ')) +
      line('Separation', num(least, 'm', 6)) +
      line('Required', '&gt; ' + num(2 * r, 'm', 3)) +
      line('Preview · error below', num(least / 2, 'm', 6)) +
      '<div class="gauge-bars">' +
      groups
        .map(
          (g, i) =>
            '<div><span>' +
            g.join(' · ') +
            '</span><div><i class="' +
            (gaps[i] > 2 * r ? 'clear' : '') +
            '" style="width:' +
            Math.min(100, (gaps[i] / 6) * 100) +
            '%"></i><b style="left:' +
            (r / 3) * 100 +
            '%"></b></div><span>' +
            fmt(gaps[i], 3) +
            '</span></div>',
        )
        .join('') +
      '</div>' +
      '<p>Spread in metres. Each tick marks twice the allowed error.</p>'
  }
  function readValues() {
    const inputs = [$('siteEast'), $('siteNorth'), $('siteError')]
    const [x, y, e] = inputs.map((q) => Number(q.value))
    if (
      inputs.some((q) => q.value.trim() === '' || !Number.isFinite(Number(q.value))) ||
      x < -576 ||
      x > 576 ||
      y < 0 ||
      y > 576 ||
      e < 0 ||
      e > 3
    ) {
      $('siteReading').textContent =
        'Use east from −576 to 576 m, north from 0 to 576 m and error from 0 to 3 m.'
      return
    }
    locate(x, y)
    model.error = model.removed < 0 ? Math.round(e * 1000) / 1000 : 0.55
    $('siteError').value = String(model.error)
    draw()
  }
  function reset(error) {
    locate(...optimum)
    model.error = error
    const mode = $('placeMode')
    for (const o of mode.querySelectorAll('option')) o.selected = o.value === '-1'
    if (model.removed !== -1) setMode(-1)
    else {
      $('siteError').value = String(error)
      mapField(error >= 1.45)
      draw()
    }
  }
  function aim(e) {
    const box = canvas.getBoundingClientRect()
    if (!box.width || !box.height) return
    locate(
      field.left + ((e.clientX - box.left) * field.width * field.step) / box.width,
      field.north - ((e.clientY - box.top) * field.height * field.step) / box.height,
    )
    $('siteError').value = String(model.error)
    draw()
  }
  $('siteZoom').onclick = () => {
    mapField(!zoomed())
    draw()
  }
  canvas.onclick = aim
  canvas.onpointermove = (e) => {
    if (e.buttons === 1 && e.pointerType === 'mouse') aim(e)
  }
  canvas.onkeydown = (e) => {
    const dx = Number(e.key === 'ArrowRight') - Number(e.key === 'ArrowLeft')
    const dy = Number(e.key === 'ArrowUp') - Number(e.key === 'ArrowDown')
    if (!dx && !dy) return
    e.preventDefault()
    locate(model.x + dx * (e.shiftKey ? 10 : 1), model.y + dy * (e.shiftKey ? 10 : 1))
    $('siteError').value = String(model.error)
    draw()
  }
  for (const id of ['siteEast', 'siteNorth', 'siteError']) {
    $(id).onchange = readValues
    $(id).onkeydown = (e) => {
      if (e.key === 'Enter') readValues()
    }
  }
  $('placeMode').onchange = (e) => {
    locate(model.x, model.y)
    setMode(Number(e.target.value))
  }
  $('siteBest').onclick = () => reset(0.55)
  $('siteRaise').onclick = () => reset(1.46)
  $('siteBlind').onclick = () => {
    locate(0, 0)
    if (zoomed()) mapField(false)
    $('siteError').value = String(model.error)
    draw()
  }
  const loss = Placement.choices(c, 'screened-five')
  function triple() {
    const group = triples[model.triple],
      allowed = group.map((w) => a.columns.filter((_, j) => loss[w][j][0] < 8000000))
    const values = Placement.shared(a.layouts.initial.levels_um, group)
    $('tripleReading').innerHTML =
      table(
        ['State', 'Choices not ruled out'],
        group.map((w, j) => [
          w,
          allowed[j].map((k) => (k === 'untreated' ? 'Unchanged' : k)).join(', '),
        ]),
      ) +
      header('A report they can all give', unit('±0.55 m error')) +
      '<div class="gauge-values">' +
      values.map((v, j) => line('G' + (j + 1), num(v / 1e6, 'm', 6))).join('') +
      '</div>' +
      '<p>The same five reported levels fit all three states. No action appears in all three rows.</p>'
  }
  $('siteTriple').onchange = (e) => {
    model.triple = Number(e.target.value)
    triple()
  }
  locate(model.x, model.y)
  setMode(model.removed)
  triple()
  compareSites(c.site_choices, (xy, error) => {
    locate(...xy)
    model.error = error
    const mode = $('placeMode')
    for (const item of mode.querySelectorAll('option')) item.selected = item.value === '-1'
    setMode(-1)
    if (canvas.scrollIntoView) canvas.scrollIntoView({ block: 'center' })
  })
  forcedPanel(c)
}

function forcedPanel(c) {
  const compare = c.obligations,
    choices = c.forced.cases
  $('forcedEvidence').innerHTML = box(
    header('What if only one action remains?', unit('Sampled cubic model')) +
      '<p>Each of five fixed reports forces a single action in the revised layout. Test that action on every compatible state using two numerical grids. A trial passes when the sampled inner range stays below 8 m and no new 8 m wave appears at the same 628 sites.</p>' +
      select(
        'forcedCommand',
        'Required action',
        choices.map((r, i) => [i, r.command === 'untreated' ? 'Unchanged' : r.command]),
        0,
      ) +
      '<div id="forcedRows" aria-live="polite"></div>' +
      '<p>Only five reports were challenged. The pilot remains linear. A pass here gives no guarantee for other reports, unsampled times or locations.</p>' +
      '<div class="filters">' +
      link('control/failure', 'See why A1 failed') +
      link('design/revised-five', 'Try these reports in Decide') +
      '</div>',
  )
  const show = (i) => {
    const q = choices[i]
    function entry(group, w) {
      return compare[group].cases.find((r) => r.word === w && r.command === q.command)
    }
    function note(row) {
      return (
        fmt(row.inner, 4) + ' m · ' + (row.passed ? 'pass' : 'fail') + ' · ' + row.new + ' new'
      )
    }
    $('forcedRows').innerHTML =
      line('Forcing states', q.witness.join(', ')) +
      line('G1 to G5 (m)', q.report_um.map((n) => Planner.dec(n)).join(', ')) +
      table(
        ['Compatible state', '96 grid · range', '144 grid · range'],
        q.worlds.map((w) => [w, note(entry('coarse', w)), note(entry('fine', w))]),
      )
  }
  $('forcedCommand').onchange = (e) => show(Number(e.target.value))
  show(0)
}

function compareSites(comparison, activate) {
  const labels = {
    variance: 'Largest variance',
    logdet: 'Smaller uncertainty volume',
    trace: 'Smaller total variance',
    separation: 'Separate all triples',
  }
  const host = $('siteCompare')
  host.innerHTML = box(
    header('Would a different objective pick the same site?', unit('One additional gauge')) +
      '<p>Compare four goals on the same grid. The first three use equally likely signs. The middle two reduce uncertainty in the ten hidden signs for a linear estimator. The last maximizes the weakest separation. Select a row’s location to inspect it on the map.</p>' +
      select(
        'compareError',
        'New gauge error',
        [
          [0, '±0.55 m'],
          [1, '±1.46 m'],
        ],
        0,
      ) +
      '<div id="siteChoices"></div>',
  )
  function display(index) {
    const trial = comparison.trials[index]
    const data = Object.keys(labels).map((k) => trial.choices[k])
    $('siteChoices').innerHTML =
      table(
        [
          'Goal',
          'East, north (m)',
          'Volume gain¹',
          'Trace drop',
          'Error limit (m)',
          'Triples left',
        ],
        data.map((r, j) => [
          labels[Object.keys(labels)[j]],
          '<button class="text-action" id="objective' +
            j +
            '" aria-label="Inspect ' +
            labels[Object.keys(labels)[j]] +
            ' on map">' +
            r.site_m.join(', ') +
            '</button>',
          fmt(r.scores.logdet, 3),
          fmt(r.scores.trace, 3),
          fmt(r.scores.separation, 6),
          r.remaining,
        ]),
      ) +
      '<p>' +
      count(trial.accepted) +
      ' of ' +
      count(comparison.points) +
      ' cell centres separate all seven triples at this error.' +
      (index === 1
        ? ' The continuous solution falls between grid points. Use Try ±1.46 m to see the narrow region.'
        : '') +
      ' Error limits are rounded and open.</p>' +
      '<p>¹ Log determinant reduction for the error covariance of a linear estimator. Trace drop is the reduction in its summed error variances. The error model for these two scores assumes uniform, uncorrelated noise. The decision test checks every allowed error.</p>'
    data.forEach(
      (r, i) => ($('objective' + i).onclick = () => activate(r.site_m, trial.error_m)),
    )
  }
  $('compareError').onchange = (e) => display(Number(e.target.value))
  display(0)
}
