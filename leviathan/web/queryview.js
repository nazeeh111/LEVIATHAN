'use strict'

// This panel is rebuilt on Solve. Test replies and uploaded tables never
// enter the shared experiment settings or the general evidence export.
function queryPanel(t, fixed, scenario) {
  const target = $('queryPanel'),
    root = document.createElement('div')
  target.innerHTML = ''
  target.append(root)
  const live = () =>
    $('queryPanel') === target && target.firstChild === root && !$('designOutput').hidden
  const button = (id, label, solid = false) =>
    labelButton(id, label, null, solid ? 'solid' : 'outline')
  const options = fixed.options
  const candidate = Study.checks['strategy_' + scenario]
  const ready =
    candidate &&
    ['limit', 'error', 'by', 'missing'].every(
      (k) => String(options[k]) === String(candidate.options[k]),
    )
  let mode = 'hard',
    answers = [],
    policy = null,
    worst = null
  const worlds = new Map(t.rows.map((r) => [r.name, r]))
  let subject = worlds.has('4') ? '4' : t.rows[0].name
  const intro =
    header('Ask one question at a time', unit('Sequential decisions')) +
    '<p>Each answer can change which sensor is worth reading next. Compare the worst cost with choosing a fixed panel. The instruments are already present and each request costs its listed price, even if the reply is lost.</p>'
  function history(result) {
    const max = t.rows.length
    let rows = [
      ['Start', '—', max],
      ...result.history.map((r) => [r.sensor, r.value ?? 'Lost', r.compatible]),
    ]
    return (
      '<div class="query-history">' +
      rows
        .map(
          ([key, x, left]) =>
            '<div class="query-measure"><span>' +
            key +
            '</span><span>' +
            x +
            '</span><div class="query-meter"><i style="width:' +
            (left ? Math.max(1, (100 * left) / max) : 0) +
            '%"></i></div><strong>' +
            count(left) +
            '</strong></div>',
        )
        .join('') +
      '</div><div class="hint"><span>Sensor · reply</span><span>Compatible worlds</span></div>'
    )
  }
  function paint() {
    if (!live()) return
    const proof = policy.conservative
    const detail = explain(
      'What exactly is proved?',
      '<p>Each sensor may be read at most once. A reply must stay compatible with one world through the entire session. Each reported outage consumes one lost response. All requested sensors must be available by the deadline. There is no extra delay between requests in this model.</p>' +
        '<p>The upper strategy specifies a next question for every unresolved set of replies. At one unit less the adversary supplies a possible answer to each affordable request. The demonstration follows one such path.</p>' +
        '<p>Save the CSV and the policy. In a source checkout run <code>python3 verification/adaptive.py table.csv policy.json</code>. The file identifies the tested assumptions and branches. Test replies are excluded.</p>',
    )
    const exportButton = button('querySave', 'Save policy')
    if (policy.status !== 'guaranteed') {
      root.innerHTML =
        intro +
        line(
          'Sequential decision',
          policy.status === 'unresolved' ? 'Tighter bounds needed' : 'No strategy',
        ) +
        '<p>Changing the order cannot resolve the current conflict. Inspect the shared report in the fixed-panel test.</p>' +
        exportButton +
        detail
    } else {
      const r = Adaptive.follow(t, policy, answers)
      const j = t.sensors.findIndex((s) => s.name === r.next)
      const best = fixed.conservative.frontier[0]
      const priced =
        best.sensors.every((name) => t.sensors.find((s) => s.name === name).cost === 1) &&
        t.sensors.every((s) => s.cost === 1)
      const prefix = priced ? 'Maximum readings' : 'Worst query cost'
      const metric = (v, label) =>
        '<div><strong>' + v + '</strong><span>' + label + '</span></div>'
      const headline =
        '<div class="query-stats">' +
        metric(count(best.cost), 'Fixed panel') +
        metric(count(proof.cost), prefix) +
        metric(count(r.additional_cost), priced ? 'Read so far' : 'Spent so far') +
        '</div>'
      const actions =
        r.status === 'outside'
          ? 'Outside model'
          : r.status === 'decided'
            ? r.actions.join(' · ')
            : 'Read ' + r.next
      const question =
        '<div class="sample-next" role="status">' +
        unit(
          r.status === 'request'
            ? 'Next sensor'
            : r.status === 'decided'
              ? 'Common actions'
              : 'Withhold a decision',
        ) +
        '<strong>' +
        actions +
        '</strong></div>'
      let controls = ''
      if (r.status === 'request') {
        controls =
          mode === 'manual'
            ? '<div class="sampling-options"><label class="sample-input">' +
              r.next +
              ' reading<input type="text" inputmode="decimal" id="queryValue"></label>' +
              button('queryStep', 'Use reading', true) +
              (r.lost_left ? button('queryLost', 'Report lost') : '') +
              '</div>'
            : '<div class="filters">' +
              button(
                'queryStep',
                mode === 'hard' ? 'Reveal hardest reply' : 'Read ' + r.next,
                true,
              ) +
              button('queryAll', 'Run to decision') +
              '</div>'
      } else if (r.status === 'outside')
        controls =
          '<p>No listed world fits this sequence. Check the measurement or expand the table.</p>'
      else
        controls =
          '<p>Every remaining world admits the indicated action' +
          (r.actions.length > 1 ? 's' : '') +
          '. A precise identification is unnecessary.</p>'
      const selector =
        mode === 'world'
          ? '<label class="sample-input">World name<input id="queryWorld" maxlength="48" value="' +
            subject +
            '"></label>'
          : ''
      root.innerHTML =
        intro +
        headline +
        tabs(
          'queryMode',
          [
            ['hard', 'Worst case'],
            ['world', 'Choose a world'],
            ['manual', 'My readings'],
          ],
          mode,
        ) +
        '<div class="query-body"><div>' +
        selector +
        question +
        controls +
        '<div class="filters">' +
        (answers.length ? button('queryUndo', 'Undo') + button('queryReset', 'Start over') : '') +
        exportButton +
        '</div><p class="design-error" id="queryError" role="alert"></p></div>' +
        history(r) +
        '</div>' +
        detail
      pick('queryMode', (v) => {
        mode = v
        answers = []
        paint()
      })
      const enter = (complete = false, lost = false) => {
        try {
          if (mode === 'world') {
            const name = $('queryWorld').value.trim()
            if (!worlds.has(name)) throw Error('Enter a world name from this table.')
            if (name !== subject && answers.length)
              throw Error('Start over before changing worlds.')
            subject = name
          }
          let result = r
          while (result.status === 'request') {
            const idx = t.sensors.findIndex((s) => s.name === result.next)
            const sample = () => {
              if (lost) return null
              if (mode === 'manual')
                return Planner.dec(Planner.number($('queryValue').value, true))
              if (mode === 'hard') return worst.history[answers.length].value
              const [a, b] = worlds.get(subject).readings[idx]
              return Planner.dec(Math.floor((a + b) / 2))
            }
            const next = [...answers, sample()]
            result = Adaptive.follow(t, policy, next)
            answers = next
            if (!complete) break
          }
          paint()
          if ($('queryValue')) $('queryValue').focus({ preventScroll: true })
          else if ($('queryStep')) $('queryStep').focus({ preventScroll: true })
        } catch (e) {
          put('queryError', e.message)
        }
      }
      if (j >= 0) $('queryStep').onclick = () => enter()
      if ($('queryAll')) $('queryAll').onclick = () => enter(true)
      if ($('queryLost')) $('queryLost').onclick = () => enter(false, true)
      if ($('queryValue'))
        $('queryValue').onkeydown = (e) => {
          if (e.key === 'Enter') enter()
        }
      if ($('queryWorld')) $('queryWorld').disabled = !!answers.length
      if ($('queryUndo'))
        $('queryUndo').onclick = () => {
          answers.pop()
          paint()
        }
      if ($('queryReset'))
        $('queryReset').onclick = () => {
          answers = []
          paint()
        }
    }
    $('querySave').onclick = () => saveText('policy.json', JSON.stringify(policy) + '\n')
  }
  function use(proof) {
    policy = proof
    if (proof.status === 'guaranteed') worst = Adaptive.follow(t, policy, [], true)
    paint()
  }
  if (ready) use(candidate)
  else {
    root.innerHTML =
      intro +
      button('queryStart', 'Find a sequential strategy') +
      '<p id="queryProgress" role="status"></p>'
    $('queryStart').onclick = async () => {
      const btn = $('queryStart')
      btn.disabled = true
      try {
        const result = await Adaptive.plan(t, options, async (n) => {
          if (!live()) throw Error('Cancelled')
          put('queryProgress', 'Checking possible replies · ' + count(n) + ' states')
          await new Promise((done) => setTimeout(done, 0))
        })
        if (live()) use(result)
      } catch (e) {
        if (live()) {
          put('queryProgress', e.message)
          btn.disabled = false
        }
      }
    }
  }
}
