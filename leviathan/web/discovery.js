'use strict'
const challenges = {
  cubic: 'Focusing wave',
  defocus: 'Defocusing wave',
  quintic: 'Saturating wave',
  springs: 'Spring chain',
  linear: 'Linear wave',
}
function explainTerm(term) {
  const { p, d, q } = Lab.terms[term.index]
  const derivative =
    d === 0 ? 'intensity power' : d === 2 ? 'curvature' : 'derivative of order ' + d
  return (
    '<div class="term"><b>' +
    signed(term.weight, 5) +
    '</b><span>' +
    derivative +
    ' · intensity power ' +
    p +
    ' · power scaling ' +
    q +
    '</span></div>'
  )
}
pages.discovery = (s) => {
  if (s.section === 'response') {
    recoveryScreen(s)
    return
  }
  if (s.section === 'masks') {
    phaseMaskScreen(s)
    return
  }
  if (!s.width) s.width = 1.6
  const search = D.law,
    test = search.tests.unseen
  const description =
    'Keep the launch shape fixed and vary the power. Can the response reveal what drives focusing?'
  const probe = box(
    header('Choose a physical system', unit('Simulation')) +
      select('medium', 'Medium', Object.entries(challenges), s.challenge) +
      '<label class="control-label" for="width">Pulse width<output id="widthOut">' +
      fmt(s.width, 1) +
      '</output></label>' +
      '<input id="width" type="range" min="1" max="2.6" step=".1" value="' +
      s.width +
      '">' +
      '<label class="control-label" for="phase">Phase mismatch<output id="phaseOut">' +
      fmt(s.phase, 2) +
      ' rad</output></label>' +
      '<input id="phase" type="range" min="0" max=".5" step=".05" value="' +
      s.phase +
      '">' +
      '<p>Each trial uses two power pairs and five intensity frames per launch. The search sees the images and power settings. Its test uses a narrower, unseen pulse.</p>' +
      '<div class="row line-top">' +
      labelButton('search', 'Run experiment', 'play', 'solid') +
      labelButton('resetLab', 'Reset', null, 'text-action') +
      '</div>',
  )
  const display = box(
    header('Predicted and measured response', unit('Dimensionless')) +
      '<div class="key">' +
      smallLegend('Simulated measurement') +
      smallLegend('Learned prediction', 1, true) +
      '</div>' +
      plotBox('contrastCurve', 'tall') +
      '<div class="hint"><span>Position along the pulse</span><span>Window width 0.65</span></div>' +
      '<p id="labResult" role="status"></p><div id="terms"></div>',
  )
  const active = box(
    header('Why run a second trial?') +
      '<p>Four explanations fit the first wave-tank experiment. The search chose powers 1.0 and 2.2 from eight options to make their predictions diverge.</p>' +
      table(
        ['Power scaling', 'Prediction', 'Observed'],
        search.contenders.map((r) => [r.exposure, fmt(r.prediction, 4), fmt(search.actual, 4)]),
      ) +
      '<p>These are predictions at the most discriminating spatial window, chosen before measuring the second response. The simplest scaling survived.</p>' +
      line('Unseen simulated pulses', count(search.test_profiles)) +
      line('Relative error', pct(test.relative, 5)),
  )
  const contrasting = D.contrast
  const stability = box(
    header('Can it survive noise?') +
      '<p>A tiny error in intensity can swamp the acceleration estimate. A longer fit with matched phase-reversed launches costs more measurements and suppresses this error.</p>' +
      table(
        ['Noise scale', 'Forward', 'Reversed pair'],
        contrasting.errors
          .filter((_, j) => [0, 2, 3, 4, 5].includes(j))
          .map((r) => [r.sigma || 'Clean', fmt(r.forward.rmse, 5), fmt(r.conjugate.rmse, 5)]),
      ) +
      '<p>Values are root mean square errors in a single fitted coefficient. The test uses ' +
      contrasting.replicates +
      ' noise draws at each nonzero level. Reversing phase requires control of the launch.</p>',
  )
  $('content').innerHTML =
    intro('Mechanism search', description, link('discovery/response', 'Find a hidden response')) +
    split(display, probe) +
    pair(active, stability) +
    box(
      header('What the equation means') +
        '<p>The response measures how quickly intensity curves in time when launch power changes. In the focusing wave model it depends on the spatial curvature of intensity squared. In a chain of nonlinear springs, the same experiment gives a local term instead. Two systems can concentrate energy without obeying the same law.</p>' +
        explain(
          'Inside the search',
          '<p>Each candidate combines a power of initial intensity, a spatial derivative and a power-dependent factor. Scaling q uses the change in launch power raised to q divided by the change in launch power itself. The 80 candidates use intensity powers 1 to 5, even derivative orders up to six and four power scalings. A two-term fit is allowed if a single term is inadequate.</p><p>The interactive runs use a periodic 256-point grid, Fourier splitting for waves and velocity Verlet for springs. The fixed tables report separate Python experiments. Only the integrated response is compared. The width, time and intensity are expressed in model units. Low residuals in these controlled systems do not identify a mechanism in the ocean.</p>',
        ) +
        explain(
          'Where it fails',
          '<p>Defocusing reverses the sign. An extra fifth-power term defeats the first law. A mismatch between launch phases contaminates the cancellation. A single-launch alternative recovered the coefficient product in clean positive intensity simulations but could not resolve a plane wave. Change the medium or increase phase mismatch to challenge a forecast.</p>',
        ),
    )
  let draw
  function attempt() {
    const result = Lab.run(s.challenge, s.width, s.phase)
    s.run = true
    const xy = result.centers.map((x, i) => [x, result.truth[i]]).filter((_, i) => i % 2 === 0)
    const series = result.centers
      .map((x, i) => [x, result.predicted[i]])
      .filter((_, i) => i % 2 === 0)
    draw = () =>
      Plot.draw(
        'contrastCurve',
        [
          { points: xy, dots: true },
          { points: series, dashed: true },
        ],
        {
          x: [-5, 5],
          dx: 2.5,
          title: 'Predicted and measured intensity response in a held-out simulation',
        },
      )
    draw()
    const noSignal = result.error === null
    const readable = noSignal
      ? 'No resolvable power-dependent response.'
      : result.error < 0.01
        ? 'The law passed this simulated challenge.'
        : 'The candidate exceeds the 1% test tolerance.'
    put(
      'labResult',
      readable +
        (noSignal ? '' : ' Relative error on the new pulse was ' + pct(result.error, 4) + '.'),
    )
    $('terms').innerHTML = result.law.selected.map(explainTerm).join('')
    $('search').innerHTML = icon('play', 15) + ' Run again'
  }
  function dirty() {
    s.run = false
    put('labResult', 'Settings changed. Run the experiment to test them.')
    draw = () => {
      $('contrastCurve').innerHTML = '<p class="empty">Run a trial to compare the new pulse.</p>'
    }
    draw()
    $('terms').innerHTML = ''
    $('search').innerHTML = icon('play', 15) + ' Run experiment'
  }
  $('medium').onchange = (e) => {
    s.challenge = e.target.value
    dirty()
  }
  $('width').oninput = (e) => {
    s.width = Number(e.target.value)
    put('widthOut', fmt(s.width, 1))
    dirty()
  }
  $('phase').oninput = (e) => {
    s.phase = Number(e.target.value)
    put('phaseOut', fmt(s.phase, 2) + ' rad')
    dirty()
  }
  $('search').onclick = attempt
  $('resetLab').onclick = () => {
    Object.assign(s, { challenge: 'cubic', width: 1.6, phase: 0 })
    refresh()
  }
  attempt()
  afterResize.push(() => draw())
}
