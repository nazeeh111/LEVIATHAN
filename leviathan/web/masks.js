'use strict'
// Reconstruct a launch response from the four measured acceleration ratios.
// The three additional masks give three independent phase differences.
const MaskExperiment = (() => {
  function quadratic(r, s, c) {
    return 7 * r * r + 64 * r * s + 100 * s * s - 96 * c * c
  }
  function recover(masks, readings) {
    if (readings.length !== 4 || masks.length !== 3 || !readings.every(Number.isFinite))
      throw Error('Use four readings')
    const matrix = masks.map(([r, s, c], j) => [
      14 * r + 64 * s,
      64 * r + 200 * s,
      -192 * c,
      readings[j + 1] - readings[0] - quadratic(r, s, c),
    ])
    for (let i = 0; i < 3; i++) {
      let pivot = i
      for (let j = i + 1; j < 3; j++)
        if (Math.abs(matrix[j][i]) > Math.abs(matrix[pivot][i])) pivot = j
      if (Math.abs(matrix[pivot][i]) < 1e-10)
        throw Error('These phase changes leave the response ambiguous')
      const tmp = matrix[i]
      matrix[i] = matrix[pivot]
      matrix[pivot] = tmp
      const div = matrix[i][i]
      for (let j = i; j < 4; j++) matrix[i][j] /= div
      for (let k = 0; k < 3; k++)
        if (k !== i) {
          const factor = matrix[k][i]
          for (let j = i; j < 4; j++) matrix[k][j] -= factor * matrix[i][j]
        }
    }
    return 5 / 24 + quadratic(...matrix.map((row) => row[3])) - readings[0]
  }
  return { quadratic, recover }
})()
if (typeof module !== 'undefined') module.exports = MaskExperiment
function phaseMaskScreen(s) {
  const record = Study.checks.masks,
    trick = record.deception,
    plan = record.selection,
    source = record.challenges[s.maskMedium]
  const levels = Study.checks.medium.intensities,
    index = levels.map((_, i) => i)
  const real = source.truth
  const fakes = trick.lower.map((v, i) => (v + trick.upper[i]) / 2)
  const actual = record.challenges.deceptive.truth
  const labels = {
    deceptive: 'Deceptive phase',
    saturating: 'Saturating medium',
    ripple: 'Ripple medium',
  }
  const methods = {
    fine: 'Fine simulation',
    coarse: 'Coarse simulation',
    noisy: 'Perturbed readings',
    mismatch: 'Mismatch on one repeat',
  }
  const data =
    s.maskMode === 'fine' || s.maskMode === 'coarse'
      ? source.tests[Number(s.maskMode === 'fine')].measurements.map((values) =>
          MaskExperiment.recover(plan.chosen.masks, values),
        )
      : source[s.maskMode]
  const incorrect = real.filter((v, j) => v * data[j] < 0).length
  const graphArea = box(
    header('The wrong law can fit', unit('Original comparison')) +
      '<div class="key">' +
      smallLegend('Inferred response') +
      smallLegend('True response', 1, true) +
      '</div>' +
      plotBox('falseResponse') +
      '<div class="hint"><span>Power index</span><span>Response H</span></div>' +
      '<div class="metric-pair">' +
      metric(
        'Wrong signs',
        trick.opposite.length + ' / 21',
        'Indices ' + trick.opposite.join(', '),
      ) +
      metric('True values covered', trick.true_covered + ' / 21', 'Limits assume matched phase') +
      '</div>' +
      '<p>The saturating medium has a positive response. A phase change of less than 0.05 radians within each measured pair makes its response look like the rippled medium. The original method accepts every contrast.</p>',
  )
  const explanation = box(
    header('A different measurement') +
      '<p>At one power, repeat the launch four times. Keep the unknown phase fixed across repeats. The first launch is unchanged. In the other three add a small, known phase pattern called a mask.</p>' +
      table(
        ['Mask', 'sin x', 'sin 2x', 'cos 2x'],
        [[0, 0, 0], ...plan.chosen.masks].map((row, i) => [
          i === 0 ? 'Unchanged' : 'Mask ' + i,
          ...row.map((v) => signed(v, 1)),
        ]),
      ) +
      '<p>These coefficients are in radians. Each contrast now measures one combination of three hidden phase derivatives. Recover those derivatives, then remove their effect from the original measurement.</p>' +
      line('Full-rank designs checked', count(plan.full_rank)) +
      line('Error bound for ±0.001 readings', '0.007004') +
      notice(
        'The bound assumes the specified phase range and exact repeatability. A simple separate mask for each harmonic ties this design.',
      ),
  )
  const follow = box(
    header('Can four settings separate the two?', unit('Fixed simulation')) +
      '<div class="filters">' +
      select('maskMedium', 'Test case', Object.entries(labels), s.maskMedium) +
      select('maskMode', 'Readings', Object.entries(methods), s.maskMode) +
      '</div>' +
      '<div class="key">' +
      smallLegend('Recovered H') +
      smallLegend('True H', 1, true) +
      '</div>' +
      plotBox('recoveryPlot') +
      '<div class="hint"><span>Power index · 0.25 to 4</span><span>Response H</span></div>' +
      '<div class="figures">' +
      metric('Wrong signs', incorrect + ' / 21', 'At measured powers', true) +
      metric(
        'Largest error',
        fmt(Math.max(...data.map((v, j) => Math.abs(v - real[j]))), 7),
        'Absolute units of H',
      ) +
      '</div>' +
      '<p>' +
      (s.maskMode === 'mismatch'
        ? 'An extra 0.01 radian cosine term on the first altered launch breaks repeatability. The readout guarantee no longer applies.'
        : s.maskMode === 'noisy'
          ? 'An added perturbation of up to 0.001 on each response combines with numerical error. The bound computed with the observed combined perturbation is ' +
            fmt(source.combined_bound, 6) +
            '.'
          : 'The program reads four simulated accelerations per level and reconstructs the unknown response without the true phase.') +
      '</p>',
  )
  const reality = box(
    header('What would this cost?') +
      line('Launch settings per power', '4') +
      line('Including time-reversed repeats', '8') +
      line('Total launches across 21 powers', '168') +
      '<p>The simulator uses a launch and its complex conjugate to approximate both sides of the initial instant. Repeating a coherent phase is an experimental requirement. A drifting source can defeat the test.</p>' +
      explain(
        'What do the readings measure?',
        '<p>H gives the nonlinear part of the initial intensity acceleration after normalization by known curvature. A negative response contributes to spreading at a crest. It does not determine the whole trajectory. The four-setting calculation uses a lossless one-dimensional wave equation and calibrated spatial profiles. No field measurements enter.</p>' +
          '<p>The first panel always shows the same deliberately misleading experiment. The controls change the second test only. The four-setting design was developed after examining the counterexample.</p>',
        true,
      ),
  )
  $('content').innerHTML =
    intro(
      'Phase challenge',
      'Can a difference in launch phase impersonate a difference in the medium?',
      link('discovery/response', 'Back to response'),
    ) +
    pair(graphArea, explanation) +
    split(follow, reality)
  choose('maskMedium', s, 'maskMedium')
  choose('maskMode', s, 'maskMode')
  graph(
    'falseResponse',
    [
      { points: zipSeries(index, fakes), dots: true },
      { points: zipSeries(index, actual), dashed: true },
    ],
    { title: 'Inference under a false phase assumption', x: [0, 20], dx: 5 },
  )
  graph(
    'recoveryPlot',
    [
      { points: zipSeries(index, data), dots: true },
      { points: zipSeries(index, real), dashed: true },
    ],
    { title: 'Phase-corrected estimates and true response', x: [0, 20], dx: 5 },
  )
}
