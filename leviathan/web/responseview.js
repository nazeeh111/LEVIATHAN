'use strict'
function powerWeb(n, edges, emphasis = -1) {
  const points = Array.from({ length: n }, (_, j) => {
    const a = (2 * Math.PI * j) / n - Math.PI / 2
    return [170 + 128 * Math.cos(a), 170 + 128 * Math.sin(a)]
  })
  const mark = ([x, y]) => [170 + (x - 170) * 1.154, 170 + (y - 170) * 1.154]
  const group = (edge, k) =>
    '<path d="M' +
    points[edge[0]].join(' ') +
    'L' +
    points[edge[1]].join(' ') +
    '" fill="none" stroke="' +
    (k === emphasis ? '#ff8492' : edge[1] - edge[0] === 5 ? '#7ce6d7' : '#858d99') +
    '" opacity="' +
    (k === emphasis ? '1' : '.65') +
    '" stroke-width="' +
    (k === emphasis ? '3' : '1.15') +
    '"/>'
  const nodes = points
    .map(([x, y], j) => {
      const [a, b] = mark([x, y])
      return (
        '<circle cx="' +
        x +
        '" cy="' +
        y +
        '" r="5" fill="' +
        (j ? '#131217' : '#7ce6d7') +
        '" stroke="#eef1f3" stroke-width="1.5"/><text x="' +
        a +
        '" y="' +
        (b + 4) +
        '" font-size="13" fill="#ced1d6" text-anchor="middle">' +
        j +
        '</text>'
      )
    })
    .join('')
  return (
    '<svg class="powerweb" viewBox="0 0 340 340" role="img" aria-label="' +
    n +
    ' intensity levels connected by ' +
    edges.length +
    ' paired observations">' +
    edges.map(group).join('') +
    (emphasis < 0 ? '' : group(edges[emphasis], emphasis)) +
    nodes +
    '</svg>'
  )
}
function recoveryScreen(s) {
  const study = Study.checks.medium,
    levels = study.intensities,
    edges = study.edges,
    n = levels.length
  const law = study.laws[s.material],
    base = study.laws.saturating,
    ripple = study.laws.ripple
  const selected = law.scores[s.offset ? 'fault' : 'bounded']
  const grid = levels.map((_, i) => i)
  const kinds = {
    first: 'Double power only',
    designed: 'Three ratios',
    irregular: 'Mixed ratios',
  }
  const diagram =
    s.arrangement === 'first'
      ? edges.slice(0, 16)
      : s.arrangement === 'irregular'
        ? study.irregular.edges
        : edges
  const delta = study.tolerance
  const gap = Math.max(...base.first.map((v, i) => Math.abs(v - ripple.first[i])))
  const problem = box(
    header('Two laws that look the same', unit('Simulated · launch response')) +
      '<div class="key">' +
      smallLegend('Saturating') +
      smallLegend('Saturating with ripple', 1, true) +
      '</div>' +
      plotBox('susceptibility') +
      '<div class="hint"><span>Power index · 0.25 to 4</span><span>Response H</span></div>' +
      '<p>H measures how strongly the local phase rate changes with intensity. The two media have opposite signs at four levels. Doubling the launch power moves five steps here. The ripple then repeats, so taking the difference cancels it.</p>' +
      line('Largest simulated difference after cancellation', fmt(1e6 * gap, 3) + ' × 10⁻⁶') +
      '<p>Only this particular launch measurement agrees. Other properties of the two movies can differ.</p>' +
      explain(
        'Where does the number come from?',
        '<p>At a peak of known curvature, compare the second time derivative of intensity divided by its spatial curvature in two launches. Launch the same shape and phase at different powers. The lower reading minus the higher reading gives the change in H. A separate known-phase launch anchors level zero.</p>',
      ),
  )
  const design = box(
    header('Choose the measurements') +
      select('arrangement', 'Design', Object.entries(kinds), s.arrangement) +
      powerWeb(n, diagram, s.arrangement === 'designed' && s.offset ? s.badPair : -1) +
      '<div class="key">' +
      smallLegend('Power doubled') +
      smallLegend('Other ratios', 2) +
      '</div>' +
      line('Pairs measured', diagram.length + ' / 210') +
      line(
        'Worst error with one faulty pair',
        s.arrangement === 'first'
          ? 'Unbounded'
          : fmt(
              delta *
                (1 + (s.arrangement === 'designed' ? study.design : study.irregular).distance),
              3,
            ),
      ) +
      '<p>' +
      (s.arrangement === 'first'
        ? 'The first design splits into five disconnected groups. Even perfect data leave four groups unanchored.'
        : s.arrangement === 'designed'
          ? 'The best extension with two extra ratios compares levels 5, 6 or 9 steps apart. Each link measures a difference.'
          : 'Choosing individual pairs shortens the longest reliable route. Three steps are necessary because only one two-step route reaches level 20 from level zero under the power cap.') +
      '</p>' +
      '<p>All designs use the same 21 powers and one reference at index 0. Bounds assume errors of at most 0.003 on the reference and on each good link.</p>',
  )
  const workshop = box(
    header('Can the learner spot a bad reading?', unit('43 measured pairs · editable')) +
      '<div class="filters">' +
      select(
        'material',
        'Medium',
        [
          ['ripple', 'With ripple'],
          ['saturating', 'Saturating'],
        ],
        s.material,
      ) +
      select(
        'badPair',
        'Edited pair',
        edges.map(([i, j], k) => [k, i + ' → ' + j]),
        s.badPair,
      ) +
      select(
        'tolerate',
        'Fault allowance',
        [
          [1, 'One pair'],
          [0, 'None'],
        ],
        s.permit,
      ) +
      '</div>' +
      '<label class="control-label" for="badSize">Added error<output id="badLabel"></output></label>' +
      '<input type="range" id="badSize" min="-.25" max=".25" value="' +
      s.offset +
      '" step=".001">' +
      '<div class="row">' +
      labelButton('clean', 'Clear error', null, 'text-action') +
      labelButton('spoil', 'Reproduce test', null, 'text-action') +
      '</div>' +
      '<div id="inferred" aria-live="polite"></div>' +
      '<div class="key">' +
      smallLegend('Inferred H') +
      smallLegend('Hidden answer', 1, true) +
      '</div>' +
      plotBox('unknownLaw') +
      '<div class="hint"><span>Power index</span><span>Response H</span></div>' +
      '<p>Each solve starts with the recorded synthetic estimates and bounded perturbations, rounded to nine decimal places. The edited link is highlighted above when the three-ratio design is shown. The learner gets only the differences, the reference and the error limits.</p>',
  )
  const methods = {
    least_squares: 'Least squares',
    absolute: 'Least absolute deviations',
    polynomial: 'Fourth-degree polynomial',
    interval: 'Interval midpoint',
  }
  const scoreboard = box(
    header('Predict the unmeasured pairs', unit('167 tests · fixed study')) +
      table(
        ['Model', 'Bounded', 'One bad pair'],
        Object.entries(methods).map(([k, title]) => [
          title,
          fmt(law.scores.bounded.errors[k].rmse, 6),
          fmt(law.scores.fault.errors[k].rmse, 6),
        ]),
      ) +
      '<p>Root mean squared error for the ' +
      (s.material === 'ripple' ? 'rippled' : 'saturating') +
      ' medium. The fixed faulty example adds 0.23 to pair 0 → 5. The table stays fixed while you edit above. These tests reuse the same 21 intensity levels with fresh simulated phases.</p>' +
      line(
        'True contrasts inside intervals',
        selected.held_truth_covered + ' / ' + law.withheld,
      ) +
      line('Phase mismatch test', law.mismatch.consistent ? 'Accepted' : 'Rejected') +
      explain(
        'Why drop two links for a single fault?',
        '<p>Two candidate explanations can blame different readings. Once both suspect links are removed, all remaining readings constrain both explanations. The farthest an answer can move depends on the shortest surviving path to the reference. We checked every way of removing two links.</p><p>The response between measured powers remains unknown. All guarantees concern the assumed intensity equation and bounded contrast errors. They do not establish a physical camera accuracy or a new law of ocean waves.</p>',
        true,
      ),
  )
  $('content').innerHTML =
    intro(
      'Hidden response',
      'What if an entire family of launch experiments cancels the feature you need to measure?',
      link('discovery', 'Back to mechanism search'),
    ) +
    pair(problem, design) +
    pair(workshop, scoreboard) +
    box(
      header(
        'What if every reading fits the wrong law?',
        link('discovery/masks', 'Test the phase assumption'),
      ) +
        '<p>A phase change can imitate a material response in all 43 comparisons. Try a second measurement that separates the two explanations.</p>',
    )
  choose('arrangement', s, 'arrangement')
  choose('material', s, 'material')
  choose('badPair', s, 'badPair', true)
  choose('tolerate', s, 'permit', true)
  graph(
    'susceptibility',
    [
      { points: zipSeries(grid, base.exact), dots: true },
      { points: zipSeries(grid, ripple.exact), dots: true, dashed: true },
    ],
    { title: 'Response of two synthetic materials to intensity', x: [0, 20], dx: 5 },
  )
  function update() {
    const y = law.scores.bounded.contrasts.slice()
    y[s.badPair] += s.offset
    const fit = PowerResponse.bound(n, edges, y, law.anchor, delta, s.permit)
    put('badLabel', signed(s.offset, 3))
    if (!fit) {
      $('inferred').innerHTML = notice(
        'No response fits these measurements at the chosen fault allowance. The learner abstains.',
      )
      $('unknownLaw').innerHTML = '<p class="empty">Inconsistent measurements</p>'
      return
    }
    const feasible = fit.possible
    const answer = !s.permit
      ? 'All readings used'
      : feasible.length === 1
        ? edges[feasible[0]].join(' → ')
        : feasible.length + ' possible omissions'
    $('inferred').innerHTML =
      line('Which pair could be faulty?', answer) +
      line('Largest interval radius', fmt(fit.radius, 5)) +
      line('Signs resolved', fit.levels.filter(([lo, hi]) => lo > 0 || hi < 0).length + ' / ' + n)
    Plot.draw(
      'unknownLaw',
      [
        { points: zipSeries(grid, fit.estimates), dots: true },
        { points: zipSeries(grid, law.exact), dashed: true },
      ],
      { title: 'Estimated and true response on the 21 measured powers', x: [0, 20], dx: 5 },
    )
  }
  $('badSize').oninput = (e) => {
    s.offset = +e.target.value
    update()
  }
  $('badSize').onchange = () => refresh()
  $('clean').onclick = () => {
    s.offset = 0
    refresh()
  }
  $('spoil').onclick = () => {
    s.offset = 0.23
    s.badPair = 0
    s.permit = 1
    s.arrangement = 'designed'
    refresh()
  }
  watch(update)
}
