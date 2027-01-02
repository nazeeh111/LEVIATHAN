'use strict'
// Keep pasted data in this closure. The experiment export contains published
// evidence only. Downloading an input table or a check is a separate action.
pages.design = (() => {
  const cases = {
    sign: ['One bit at launch', '8', '0.55', 0],
    ...Placement.cases,
    ...Repair.cases,
    fixed: ['Wider risk · original probe', '8', '0.55', 0],
    relocate: ['Wider risk · move the probes', '8', '0.55', 0],
    retain: ['Wider risk · keep the original', '8', '0.55', 0],
    tank: ['Two commands · six probes', '8', '0.39', 45],
    mixed: ['Two commands · changed pilot', '8', '0.39', 45],
    tank250: ['Three commands · six probes', '8', '0.05', 45],
    mixed250: ['Three commands · changed pilot', '8', '0.05', 45],
    resonance: ['Structure · three frequencies', '1', '0.25', 6],
    bands: ['Structure · continuous frequencies', '1', '0.25', 6],
    refined: ['Structure · refined model', '1', '0.25', 3],
    drift: ['Structure · uncertain phase', '1', '0.25', 6],
    custom: ['Your decision table', '8', '0.10', 10],
  }
  const sample =
    'world,read:Near:1:0,read:Far:3:4,loss:Hold,loss:Shift\nWest,1,2,5,9\nEast,1,3,8..9,6\nSouth,0,3,4,5\n'
  const structural = (k) => ['resonance', 'bands', 'drift', 'refined'].includes(k)
  const panels = { fixed: [0], retain: [0, 1, 2], relocate: [5, 6] }
  const titles = ['Original', 'East', 'West', 'Test1', 'Test2', 'Northwest', 'Northeast']
  function footprint(k, c) {
    const idx = panels[k],
      readings = [c.sign.levels_um, c.cover.levels_um, ...c.redeploy.levels_um]
    const cell = ([a, b]) => (a === b ? Planner.dec(a) : Planner.dec(a) + '..' + Planner.dec(b))
    const cols = [
      'world',
      ...idx.map((i) => 'read:' + titles[i]),
      'loss:A',
      'loss:B',
      'loss:Unchanged',
    ]
    const rows = [cols.join(',')]
    for (let w = 0; w < 1024; w++) {
      const veto = c.redeploy.veto[String(w)] || ''
      const loss = ['A', 'B', 'untreated'].map((a) =>
        cell(c.menus.loss[a][w].map((v) => (veto.includes(a) ? Math.max(8000000, v) : v))),
      )
      rows.push([w, ...idx.map((i) => cell(readings[i][w])), ...loss].join(','))
    }
    return rows.join('\n') + '\n'
  }
  function textFor(k) {
    const c = Study.checks
    if (k === 'custom') return personal || sample
    if (Placement.supports(k)) return Placement.csv(k, c)
    if (Repair.supports(k)) return Repair.csv(k, c)
    if (Object.hasOwn(panels, k)) return footprint(k, c)
    if (k === 'sign') return Planner.startup(c.menus, c.sign)
    if (k === 'refined') return c.refinement.table
    if (k === 'resonance') return c.transfer.resonance
    if (structural(k)) return c.structure[k]
    return Planner.tank(
      c.menus,
      k.endsWith('250') ? '250' : '260',
      k.startsWith('mixed') ? c.boxes : null,
    )
  }
  function description(k) {
    if (Placement.supports(k)) return Placement.description(k)
    if (Repair.supports(k)) return Repair.description(k)
    if (Object.hasOwn(panels, k))
      return 'Require the linear range below 8 m across the 1,024 seas. For five cases, also block any command that created a new 8 m wave in the wider simulation. A prohibited command scores at least 8. Unchanged means no adjustment.'
    if (k === 'custom')
      return 'Rows are possible worlds. Each sensor reading and each loss may be a number or a closed interval. Lower loss is better. Try the sample or open your own CSV.'
    if (k === 'sign')
      return 'Sense the sign of the elevation at (336, 408) m at the start of a pilot. Repeat the launch with A for a positive reading and B for a negative one. At zero either works. Both commands are limited to 260 ms.'
    if (k === 'refined')
      return 'At zero phase, eight targeted splits recover a cheaper early sensor. Try 1,000 drives with phase uncertainty to see where it fails.'
    if (structural(k))
      return (
        'A steady periodic force drives a structure. Choose one of three natural frequencies. Loss is the displacement amplitude. Each clock tick is π/6 time units. ' +
        (k === 'resonance'
          ? 'The three possible drives are exact.'
          : k === 'bands'
            ? '100 closed bands cover every frequency from 0.75 to 3.25 rad per time unit. Start phase is zero.'
            : 'Frequency, amplitude and damping vary continuously. Start phase can drift by up to 22.5 degrees.')
      )
    return (
      'Each Y label is a probe offset in metres. Time is seconds after pilot startup. ' +
      (k.startsWith('mixed')
        ? 'Intervals include two cubic pilots and the linear pilot. '
        : 'Readings come from linear propagation. ') +
      'The controlled repeat always uses the linear model.'
    )
  }
  const input = (id, name, value) =>
    '<label class="design-input">' +
    name +
    '<input autocomplete="off" spellcheck="false" inputmode="decimal" id="' +
    id +
    '" value="' +
    value +
    '"></label>'
  const button = (id, text) => labelButton(id, text, null, 'text-action')
  let personal = '',
    localOptions = null
  const notice = (msg) => '<p class="design-note">' + msg + '</p>'
  function readFile(file, done) {
    if (!file) return
    if (file.size > 2000000) {
      put('importError', 'Use a CSV file up to 2 MB.')
      return
    }
    file
      .text()
      .then(done)
      .catch(() => put('importError', 'Could not read the selected local file.'))
  }
  function importSheet(test, src, action) {
    openSheet(
      test ? 'Challenge the plan' : 'Use your own cases',
      '<p>' +
        (test
          ? 'Use the same header and fresh world names. Supply measured values for every sensor and the losses of every action. The chosen panel stays fixed.'
          : 'Use one row per possible world. Name your observations with read: and actions with loss:. A reading or loss can be a decimal or an interval like 1.2..1.6.') +
        '</p>' +
        '<label class="design-upload">Choose a local CSV<input type="file" id="importFile" accept=".csv,text/csv,text/plain"></label>' +
        '<label for="importText">Or edit the table here</label><textarea id="importText" class="design-editor" wrap="off" spellcheck="false"></textarea>' +
        '<p id="importError" role="alert" class="design-error"></p>' +
        '<div class="row">' +
        labelButton('importApply', test ? 'Test fixed panel' : 'Use table', null, 'solid') +
        button('importSample', test ? 'Clear' : 'Load sample') +
        '</div>' +
        '<p>The optional numbers in read:West:2:5 mean cost 2 and ready at tick 5. Default cost is one, ready at zero. Use names of up to 48 characters. Up to 4,096 rows, 12 sensors and 8 actions. Up to six decimal places.</p>' +
        '<p>Data stays in this window. Experiment export excludes your inputs. Saving a table or a check separately can include your data.</p>',
    )
    const area = $('importText')
    area.value = src
    $('importFile').onchange = (e) =>
      readFile(e.target.files[0], (txt) => {
        area.value = txt
        put('importError', '')
      })
    $('importSample').onclick = () => {
      area.value = test ? '' : sample
      put('importError', '')
    }
    $('importApply').onclick = () => {
      try {
        const t = Planner.parse(area.value, test)
        action(area.value, t)
        $('sheet').close()
      } catch (error) {
        put('importError', error.message)
      }
    }
  }
  function union(segments) {
    const result = []
    for (const [left, right] of segments.sort((a, b) => a[0] - b[0])) {
      const last = result.at(-1)
      if (last && left <= last[1]) last[1] = Math.max(last[1], right)
      else result.push([left, right])
    }
    return result
  }
  // Each bar is a union of intervals. Start with modeled readings, then paint
  // over any reading for which a possible world blocks this action.
  function chart(t, obs, options, axis, onRead) {
    const host = $('decisionMap')
    if (!host) return
    if (axis == null) {
      host.innerHTML = notice('No observation is needed or available for this panel.')
      return
    }
    const e = Planner.number(options.error),
      threshold = Planner.number(options.limit)
    const rows = t.rows.filter((w) =>
      t.sensors.every(
        (s, j) =>
          j === axis ||
          !Object.hasOwn(obs, s.name) ||
          (w.readings[j][0] - e <= Planner.number(obs[s.name], true) &&
            Planner.number(obs[s.name], true) <= w.readings[j][1] + e),
      ),
    )
    if (!rows.length) {
      host.innerHTML = notice('Other reported values already fall outside the model.')
      return
    }
    const name = t.sensors[axis].name
    const spans = rows.map((w) => [w.readings[axis][0] - e, w.readings[axis][1] + e])
    let min = Math.min(...spans.map((r) => r[0])),
      max = Math.max(...spans.map((r) => r[1]))
    if (min === max) {
      min--
      max++
    }
    const cursor = Object.hasOwn(obs, name) ? Planner.number(obs[name], true) : null
    const W = Math.max(300, host.clientWidth || 720)
    const L = Math.min(W * 0.28, Math.max(32, ...t.actions.map((a) => 10 + a.length * 7)))
    const R = W - 18,
      H = t.actions.length * 41 + 73
    const X = (v) => L + ((v - min) * (R - L)) / (max - min)
    const scaleLabel = (v) => Number((v / 1e6).toPrecision(7))
    const marks = W > 560 ? 4 : 2
    const title =
      'Possible decisions as ' +
      name +
      ' varies. Shaded bars show where each action is guaranteed, blocked or inconclusive.'
    let body =
      '<svg viewBox="0 0 ' +
      W +
      ' ' +
      H +
      '" role="img" aria-label="' +
      title +
      '"><title>' +
      title +
      '</title>'
    for (let i = 0; i <= marks; i++) {
      const value = min + ((max - min) * i) / marks,
        x = X(value)
      body +=
        '<path stroke="var(--grid)" d="M' +
        x +
        ' 23V' +
        (H - 28) +
        '"/><text y="' +
        (H - 7) +
        '" x="' +
        x +
        '" text-anchor="' +
        (i === 0 ? 'start' : i === marks ? 'end' : 'middle') +
        '">' +
        scaleLabel(value) +
        '</text>'
    }
    t.actions.forEach((a, j) => {
      const y = 32 + j * 41
      const count = Math.max(3, Math.floor((L - 6) / 7))
      const label = a.length <= count ? a : a.slice(0, count - 1) + '…'
      body += '<text x="0" y="' + (y + 17) + '">' + label + '</text>'
      body +=
        '<rect x="' +
        L +
        '" y="' +
        y +
        '" width="' +
        (R - L) +
        '" height="25" fill="var(--rule)"/>'
      for (const [filter, fill] of [
        [() => true, 'var(--accent)'],
        [(r) => r.losses[j][1] >= threshold, 'var(--warning)'],
        [(r) => r.losses[j][0] >= threshold, '#a44e5b'],
      ]) {
        for (const [a, b] of union(spans.filter((v, i) => filter(rows[i]))))
          body +=
            '<rect x="' +
            X(a) +
            '" y="' +
            y +
            '" width="' +
            Math.max(0.8, X(b) - X(a)) +
            '" height="25" fill="' +
            fill +
            '"/>'
      }
    })
    if (cursor !== null && cursor >= min && cursor <= max) {
      const px = X(cursor)
      body +=
        '<path stroke="var(--text)" stroke-width="1.5" d="M' +
        px +
        ' 20V' +
        (H - 27) +
        '"/><text fill="var(--text)" y="13" x="' +
        Math.min(W - 54, Math.max(54, px)) +
        '" text-anchor="middle">' +
        Planner.dec(cursor) +
        '</text>'
    }
    host.innerHTML = body + '</svg>'
    host.querySelector('svg').onclick = (ev) => {
      const rect = ev.currentTarget.getBoundingClientRect()
      const p = (((ev.clientX - rect.left) * W) / rect.width - L) / (R - L)
      if (p >= 0 && p <= 1) onRead(Planner.dec(Math.round(min + p * (max - min))))
    }
  }
  function planCard(t, record) {
    const c = record.conservative
    if (!c.possible) {
      const isFail = record.status === 'impossible',
        w = (isFail ? record.optimistic : c).witness
      return (
        header(isFail ? 'No panel can guarantee this' : 'The bounds leave a gap') +
        '<p>' +
        w.worlds.length +
        (w.worlds.length === 1 ? ' world blocks' : ' worlds together block') +
        ' every action. ' +
        (isFail
          ? 'Each indicated loss reaches the limit even at its lower bound.'
          : 'The upper bounds deny a guarantee. Tighter outcome bounds could change this result.') +
        '</p>' +
        table(
          ['Action', 'World', 'Loss ' + (isFail ? '≥' : '≤')],
          Object.entries(w.blocked).map(([a, r]) => [a, r.world, r.loss]),
        ) +
        line('Lost sensors', w.lost.join(' · ') || 'None') +
        '<p>One shared report fits these worlds. It is loaded in the tester.</p>' +
        labelButton('findChange', 'Find a workable change', null, 'outline') +
        '<div id="changes" aria-live="polite"></div>'
      )
    }
    const p = c.frontier[0],
      n = c.conflicts_by_size.reduce((s, b) => s + b, 0)
    return (
      header('Least-cost panel', unit('Listed worlds')) +
      '<div class="design-picked">' +
      (p.sensors.join(' + ') || 'No sensor needed') +
      '</div>' +
      line('Cost', count(p.cost)) +
      line('Ready at tick', count(p.ready)) +
      (c.limiting
        ? line('Extra error must stay below', Number(c.limiting.twice_open_radius) / 2) +
          line('Limiting worlds', c.limiting.worlds.join(' · '))
        : '<p>One action already works without a reading.</p>') +
      line('Minimal conflicts', count(n)) +
      '<p>' +
      (n
        ? 'Every conflict is separated by the selected measurements, including the allowed outages.'
        : 'This result is independent of sensor error.') +
      '</p>' +
      (c.frontier.length > 1
        ? table(
            ['Options', 'Cost', 'Tick'],
            c.frontier.map((r) => [r.sensors.join(' + '), r.cost, r.ready]),
          )
        : '')
    )
  }
  function evidence(k) {
    if (Placement.supports(k)) return placementDetail(k)
    if (Repair.supports(k)) return Repair.detail(k, Study.checks)
    if (Object.hasOwn(panels, k)) {
      const q = Study.checks.redeploy
      return (
        header('The cost of keeping a probe') +
        '<p>With errors of 55 cm, two relocated probes suffice. Keeping the original requires three in total. This lower bound covers every point in the tank. The additional constraints come from specific simulations.</p>' +
        table(
          ['Startup sensor', 'East (m)', 'North (m)'],
          panels[k].map((i) => [titles[i], ...q.sites[i]]),
        ) +
        '<p>In world 399 both changes introduced new hazards. A decision to leave the wave field unchanged avoids making this particular situation worse.</p>' +
        '<div class="filters">' +
        (k === 'relocate'
          ? link('design/retain', 'Keep the original')
          : link('design/relocate', 'Move the probes')) +
        link('control/survey', 'Check the wider survey') +
        '</div>'
      )
    }
    if (k === 'sign') {
      const s = Study.checks.sign
      return (
        header(
          'Can a sign be more useful than a forecast?',
          link('control/decision', 'Earlier rule'),
        ) +
        '<p>Worlds 0 and 30 admit the same 0.630110 m report within a millimetre. Without a change, one wave exceeds 9.81 m while the full range everywhere in the other square stays below 6.27 m. The sign chooses A for both.</p>' +
        '<p>Across ' +
        count(s.zero.checked) +
        ' eligible combinations, the original sign rule bounds the linear range at ' +
        s.zero.upper_um / 1e6 +
        ' m. A 0.559816 m error can break that rule. The designer above uses the full reading and can choose among all certified actions. Its tolerance can be higher.</p>' +
        '<div class="filters">' +
        link('design/fixed', 'Add the wider constraint') +
        link('design/mixed', 'Try a changed pilot') +
        '</div>'
      )
    }
    if (k === 'refined' || k === 'bands') {
      const r = Study.checks.refinement
      return (
        header('Where the model lost information') +
        '<p>One hundred cells appeared to require the Early sensor at cost 3 by tick 3. A force level that rules out one tuning cannot always coexist with the extreme displacement in the same cell.</p>' +
        '<p>The search split only cells implicated in a conflict. ' +
        r.search.splits.length +
        ' splits recover a cost-2 design using Middle alone. That assumes zero drive phase.</p>' +
        explain(
          'Inspect the subdivisions',
          table(
            ['Cell', 'Split along'],
            r.search.splits.map((event) => [
              event.parent,
              event.axis ? 'Force amplitude' : 'Frequency',
            ]),
          ),
        ) +
        (k === 'bands'
          ? link('design/refined', 'Use the refined design')
          : link('design/drift', 'Restore phase uncertainty'))
      )
    }
    if (structural(k))
      return (
        header('Why pairwise tests miss an impossibility') +
        '<p>Each of the three drives defeats one tuning. Every pair shares a third option. All three together leave no choice. The force trace at the final sample can remove the ambiguity.</p>' +
        '<p>Try one missing reading with uncertain phase. Three actual drives can agree at 0.90, −0.575 and −0.73 before the last reading, yet each forces a different tuning above the limit. The mechanics use a steady, driven oscillator and omit switching transients.</p>' +
        link('design/drift', 'Include phase uncertainty')
      )
    return (
      header('What the table assumes') +
      '<p>Each row fixes a possible world. A sensor reading can be anywhere inside its interval, plus the extra error. The allowances may combine in the worst way. Every loss must stay strictly below the selected limit. A lost sensor gives no reading, and its identity is known.</p>' +
      '<p>For the tank, loss is the maximum temporal range on a 24 m square in a repeated linear launch. Measurements are made in a pilot. No field intervention follows.</p>' +
      link('design/sign', 'Inspect the start sensor')
    )
  }
  function fieldTest() {
    const sites = Study.checks.panel.sites
    const { rule, matched } = Study.checks.field_addition.sites.amets_a.scores.Mean
    return (
      header(
        'Do decisions transfer to later buoy records?',
        link('forecasts/ireland', 'Irish clocks'),
      ) +
      '<p>Design on January and February 2022. Test March through August. A normal call at 4 m or higher and a precaution at 3 m or lower both count as errors. The target is reported significant height one hour later.</p>' +
      table(
        ['AMETS', 'Issued / scored', 'Errors', 'Persistence'],
        ['amets_a', 'amets_b'].map((name) => {
          const a = sites[name].scores,
            b = a.planned,
            h = a.planned_matched_persistence
          return [
            name === 'amets_a' ? 'A · mean' : 'B · all four',
            count(b.issued) + ' / ' + count(b.scored),
            b.missed + b.unnecessary,
            h.missed + h.unnecessary,
          ]
        }),
      ) +
      '<p>At B even all four readings could not guarantee a choice during design. Results show the fallback. Persistence uses the same issued cases. The table approach made more errors at both sites.</p>' +
      header('What if a local reading is already available?') +
      '<p>At A, adding the recent mean to the local reading resolved all five conflicts in the design months. The new rule issued ' +
      count(rule.issued) +
      ' decisions on ' +
      count(rule.scored) +
      ' later cases. It declined the rest.</p>' +
      table(
        ['Same issued cases at A', 'Missed highs', 'Unnecessary precautions'],
        [
          ['Local + mean', rule.missed, rule.unnecessary],
          ['Persistence', matched.missed, matched.unnecessary],
        ],
      ) +
      '<p>No single addition resolved every training conflict at B. Neither trial establishes a warning rule.</p>'
    )
  }
  return function (s) {
    if (s.example === 'scan') {
      probeScreen((txt, error) => {
        personal = txt
        localOptions = { limit: '8', error, by: 0, missing: 0 }
        s.example = 'custom'
        render(true)
      })
      return
    }
    if (!Object.hasOwn(cases, s.example)) s.example = 'sign'
    const k = s.example
    const [, limit, error, by] = cases[k]
    const opt = k === 'custom' && localOptions ? localOptions : { limit, error, by, missing: 0 }
    const src = textFor(k),
      t = Planner.parse(src)
    let current = null,
      axis = null,
      obs = {},
      outcome = null,
      testSource = '',
      testResult = null,
      chosen = []
    const options = Object.entries(cases).map(([id, row]) => [id, row[0]])
    const main = box(
      '<div class="filters">' +
        select('scenario', 'Study', options, k) +
        (k === 'sign' ? link('design/scan', 'Move the sensor') : '') +
        button('editInput', k === 'custom' ? 'Edit table' : 'Use your own CSV') +
        '</div>' +
        '<p>' +
        description(k) +
        '</p>' +
        '<div class="design-form">' +
        input('lossLimit', 'Loss below', opt.limit) +
        input('extraError', 'Extra error ±', opt.error) +
        input('lastTick', 'Deadline', opt.by) +
        input('lostCount', 'Lost sensors', opt.missing) +
        labelButton('solvePlan', 'Solve', null, 'solid') +
        '</div>' +
        '<div id="designError" role="alert" class="design-error"></div>' +
        '<div class="row"><small>' +
        count(t.rows.length) +
        ' worlds · ' +
        t.sensors.length +
        ' sensors · ' +
        t.actions.length +
        ' actions</small><div class="filters">' +
        button('downloadTable', 'Save CSV') +
        button('downloadPlan', 'Save check') +
        '</div></div>',
    )
    function fullReportTest() {
      const base = k === 'veto2' ? '4' : k === 'veto1' ? '5' : t.rows[0].name
      const example = k === 'veto2' ? '846' : ''
      const choose = (id, title, initial) =>
        '<label class="sample-input">' +
        title +
        '<input type="text" id="' +
        id +
        '" maxlength="48" value="' +
        initial +
        '"></label>'
      return box(
        header('Test every possible report', unit('One fixed action')) +
          '<p>Enter one or two world names. Use every sensor ready by the deadline. Include every other world that could give the same readings under the current errors and outages.</p>' +
          '<div class="sampling-options">' +
          choose('triggerFirst', 'First world', base) +
          choose('triggerSecond', 'Second world · optional', example) +
          button('testTriggers', 'Find all matches') +
          '</div>' +
          '<div id="triggerSummary" aria-live="polite"></div>',
      )
    }
    const tester = box(
      header('Test a reading', unit('Blank means unavailable')) +
        '<div class="design-fields" id="measurements"></div><div id="readControls" class="filters"></div>' +
        '<p id="measureError" role="alert" class="design-error"></p>' +
        '<div id="readResult" aria-live="polite"></div><div id="decisionMap" class="decision-map"></div>' +
        '<div id="legendBox" class="design-key"><span>Guaranteed</span><span>Unresolved</span><span>Blocked</span><span>Outside</span></div>' +
        '<p id="chartHint"></p>',
    )
    const challenge = box(
      header('Try unfamiliar cases') +
        '<p>Freeze the cheapest design. Apply it to new measurements and check actual losses. Unknown cases remain visible. If multiple actions work, take the smallest worst loss and break a tie in column order.</p>' +
        '<div class="filters design-test">' +
        (structural(k) ? labelButton('testBuiltIn', 'Test 1,000 drives', null, 'solid') : '') +
        labelButton('testFile', 'Use a test CSV', null) +
        '</div>' +
        '<div id="transferResult" aria-live="polite"></div>',
    )
    $('content').innerHTML =
      intro(
        'Decision designer',
        'Find the least expensive observations that guarantee a choice, or see exactly where they fail.',
        link('control/decision', 'One-bit experiment'),
      ) +
      split(
        main,
        '<section class="box design-side" id="planStatus" aria-live="polite"></section>',
      ) +
      '<div id="designOutput">' +
      '<section class="box" id="queryPanel"></section>' +
      '<section class="box" id="augmentPanel"></section>' +
      '<section class="box" id="criticalPanel"></section>' +
      split(tester, '<div class="stack">' + challenge + box(evidence(k)) + '</div>') +
      fullReportTest() +
      pair(
        box(
          header('Measurement menu') +
            '<p>Costs and availability are inputs. The guarantee applies only to the stated model and error boxes. Gaps between cases are not filled by interpolation.</p>' +
            table(
              ['Sensor', 'Cost', 'Ready'],
              t.sensors.map((v) => [v.name, v.cost, v.ready]),
            ) +
            explain(
              'Verify the plan',
              '<p>Save the CSV and the check. From a source checkout run <code>python3 verification/panel.py table.csv plan.json</code>. For a challenge also pass <code>--test test.csv</code>. These explicit downloads can contain your data.</p>',
            ),
        ),
        box(fieldTest()),
      ) +
      '</div>'
    function edit() {
      importSheet(false, k === 'custom' ? src : sample, (txt, table) => {
        personal = txt
        localOptions = {
          limit: '8',
          error: '0.1',
          by: Math.max(0, ...table.sensors.map((x) => x.ready)),
          missing: 0,
        }
        s.example = 'custom'
        render(true)
      })
    }
    if (Object.hasOwn(panels, k) || Repair.supports(k) || Placement.supports(k))
      $('lossLimit').readOnly = true
    $('editInput').onclick = edit
    $('scenario').onchange = (e) => {
      s.example = e.target.value
      render(true)
    }
    $('downloadTable').onclick = () => saveText('table.csv', src, 'text/csv')
    $('downloadPlan').onclick = () => {
      if (!current) return
      const record = { ...current }
      if (outcome) record.report = { readings: obs, result: outcome }
      if (testResult) record.test = testResult
      saveText('plan.json', JSON.stringify(record, null, 2))
    }
    function draw() {
      if (!current || !outcome) return
      chart(t, obs, current.options, axis, (v) => {
        $('observe' + axis).value = v
        measure()
      })
    }
    function measure() {
      const { limit, error, by } = current.options
      obs = {}
      for (const j of chosen) {
        const v = $('observe' + j).value.trim()
        if (v) obs[t.sensors[j].name] = v
      }
      try {
        outcome = Planner.decide(t, obs, limit, error, by)
        put('measureError', '')
      } catch (err) {
        outcome = null
        put('measureError', err.message)
        put('readResult', '')
        put('decisionMap', '')
        return
      }
      const actions = outcome.actions
      const selected =
        outcome.status === 'outside'
          ? 'Outside model'
          : outcome.status === 'unresolved'
            ? 'Insufficient bounds'
            : outcome.status === 'impossible'
              ? 'No common action'
              : actions.join(' · ')
      let info =
        '<div class="figures">' +
        metric('Compatible worlds', count(outcome.compatible.length), 'Given this report') +
        metric(
          'Allowed actions',
          selected,
          actions.length ? 'Lowest upper bound first' : 'Withhold a decision',
          true,
        ) +
        '</div>'
      if (outcome.scores) {
        info += table(
          ['Action', 'Worst loss ≤', 'Witness'],
          outcome.scores.map((w) => [w.action, w.upper, w.worst]),
        )
      } else
        info += notice(
          'Nearest world ' +
            outcome.nearest +
            ' needs ' +
            outcome.excess +
            ' more error allowance. Check the measurements or expand the model.',
        )
      $('readResult').innerHTML = info
      $('legendBox').hidden = axis === null
      put(
        'chartHint',
        axis === null
          ? ''
          : 'Click the chart or edit ' +
              t.sensors[axis].name +
              '. Other readings stay fixed. The numbers above decide exact boundary cases.',
      )
      draw()
    }
    function showReadings(initial) {
      for (const j of chosen) $('observe' + j).value = initial[t.sensors[j].name] ?? ''
      measure()
    }
    function showTest(txt, test) {
      const result = Planner.challenge(t, current, test)
      testResult = result
      testSource = txt
      const v = result.totals
      $('transferResult').innerHTML =
        line('Below limit', count(v.passed) + ' / ' + count(result.rows)) +
        line('Reached limit', count(v.failed)) +
        line('Unresolved losses', count(v.unresolved)) +
        line('Outside model', count(v.outside)) +
        line('Other abstentions', count(v.refused)) +
        line('Exceeded predicted bound', count(result.escaped)) +
        '<p>A loss can stay below the limit while exceeding the predicted upper bound. The last count overlaps the rows above.</p>' +
        (result.worst
          ? line('Highest upper loss', result.worst.upper + ' · ' + result.worst.world) +
            button('testWorst', 'Load its readings')
          : '') +
        '<div>' +
        button('saveTest', 'Save test CSV') +
        '</div>'
      $('saveTest').onclick = () => saveText('test.csv', testSource, 'text/csv')
      if ($('testWorst')) $('testWorst').onclick = () => showReadings(result.worst.readings)
    }
    function solve() {
      current = null
      outcome = null
      testSource = ''
      testResult = null
      put('transferResult', '')
      const args = {
        limit: $('lossLimit').value,
        error: $('extraError').value,
        by: $('lastTick').value,
        missing: $('lostCount').value,
      }
      try {
        current = Planner.plan(t, args.limit, args.error, args.by, args.missing)
      } catch (err) {
        put('planStatus', 'Design paused. Correct the inputs and solve again.')
        put('designError', err.message)
        $('designOutput').hidden = true
        $('downloadPlan').disabled = true
        return
      }
      $('designOutput').hidden = false
      $('downloadPlan').disabled = false
      if (k === 'custom') localOptions = current.options
      put('designError', '')
      $('planStatus').innerHTML = planCard(t, current)
      queryPanel(t, current, k)
      augmentationPanel(t, current, k)
      criticalPanel(t, current.options, showReadings)
      if ($('findChange'))
        $('findChange').onclick = () => {
          try {
            current.alternatives = Planner.alternatives(t, current)
            const keys = {
              error: ['Extra error', 'extraError'],
              missing: ['Lost sensors', 'lostCount'],
              by: ['Deadline', 'lastTick'],
            }
            const suggestions = current.alternatives.filter((a) => a.revised)
            $('changes').innerHTML = suggestions.length
              ? '<p>Each option changes one assumption. Loss and the other settings stay fixed. Only use a change if it is physically achievable.</p>' +
                suggestions
                  .map((item) => {
                    const v = item.revised.options[item.key],
                      panel = item.revised.conservative.frontier[0]
                    return (
                      '<div class="row">' +
                      button('use-' + item.key, keys[item.key][0] + ' → ' + v) +
                      unit('Cost ' + panel.cost) +
                      '</div>'
                    )
                  })
                  .join('')
              : notice(
                  'Changing the deadline, the error or the outage allowance alone cannot certify this panel.',
                )
            for (const item of suggestions)
              $('use-' + item.key).onclick = () => {
                $(keys[item.key][1]).value = item.revised.options[item.key]
                solve()
              }
          } catch (err) {
            put('changes', err.message)
          }
        }
      function checkTriggers() {
        const first = $('triggerFirst').value.trim(),
          second = $('triggerSecond').value.trim()
        const container = $('triggerSummary')
        try {
          const opts = current.options
          const d = Planner.cover(
            t,
            second ? [first, second] : [first],
            opts.limit,
            opts.error,
            opts.by,
            opts.missing,
          )
          const decision = d.actions.length
            ? d.actions.join(' · ')
            : d.status === 'unresolved'
              ? 'Tighter bounds needed'
              : 'No fixed action'
          const entries = Object.entries(d.neighborhoods)
          container.innerHTML =
            '<div class="line-top">' +
            line('Worlds to check', count(d.worlds.length)) +
            line('Works for every covered report', decision) +
            '</div>' +
            table(
              ['Trigger', 'Compatible worlds', 'Count'],
              entries.map(([key, v]) => [
                key,
                v.slice(0, 14).join(', ') + (v.length > 14 ? ' …' : ''),
                count(v.length),
              ]),
            ) +
            '<p>Each match can share some report with a trigger. Different matches may need different reports. If no single action works for the entire set, a rule that adapts to the readings might still work.</p>' +
            button('saveTriggers', 'Save coverage check')
          $('saveTriggers').onclick = () =>
            saveText('leviathan-coverage.json', JSON.stringify(d, null, 2) + '\n')
        } catch (e) {
          container.textContent = e.message
        }
      }
      $('testTriggers').onclick = checkTriggers
      for (const id of ['triggerFirst', 'triggerSecond']) {
        $(id).oninput = () =>
          put('triggerSummary', 'Choose Find all matches to update the result.')
        $(id).onkeydown = (e) => {
          if (e.key === 'Enter') checkTriggers()
        }
      }
      checkTriggers()
      const c = current.conservative
      const witness = c.possible
        ? null
        : (current.status === 'impossible' ? current.optimistic : c).witness
      chosen = t.sensors.flatMap((v, j) =>
        (c.possible ? c.frontier[0].sensors.includes(v.name) : v.ready <= current.options.by)
          ? [j]
          : [],
      )
      axis = chosen[0] ?? null
      $('measurements').innerHTML = chosen
        .map((j) => input('observe' + j, t.sensors[j].name, ''))
        .join('')
      for (const j of chosen) {
        const node = $('observe' + j)
        node.oninput = () => {
          axis = j
          if ($('viewAxis')) $('viewAxis').value = String(j)
          measure()
        }
        node.onfocus = () => {
          axis = j
          if ($('viewAxis')) $('viewAxis').value = String(j)
          measure()
        }
      }
      $('readControls').innerHTML =
        button('readReset', witness ? 'Shared report' : 'Example reading') +
        button('clearReadings', 'Clear readings') +
        (k === 'sign' ? button('closeSeas', 'Two hidden seas') : '') +
        (chosen.length > 1
          ? select(
              'viewAxis',
              'Plot',
              chosen.map((j) => [j, t.sensors[j].name]),
              axis,
            )
          : '')
      if (Object.hasOwn(panels, k) || Repair.supports(k) || Placement.supports(k)) {
        const choices = (
          Placement.supports(k)
            ? [0, 1, 4, 5, 48, 114, 128, 136, 312, 384, 515, 624, 665, 824, 921]
            : Repair.supports(k)
              ? [0, 1, 4, 5, 8, 16, 128, 260, 296, 384, 515, 590, 846]
              : [0, 1, 152, 176, 271, 399, 778]
        ).map((i) => [i, '#' + i])
        $('readControls').insertAdjacentHTML(
          'beforeend',
          select('riskWorld', 'Load world', choices, 0),
        )
        $('riskWorld').onchange = (e) => {
          const v = t.rows[Number(e.target.value)]
          showReadings(
            Object.fromEntries(
              chosen.map((j) => [t.sensors[j].name, Planner.dec(v.readings[j][0])]),
            ),
          )
        }
      }
      if (
        k === 'revised-five' &&
        current.options.error === '0.55' &&
        current.options.missing === 0 &&
        current.options.by === 0
      ) {
        const reports = Study.checks.forced.cases
        $('readControls').insertAdjacentHTML(
          'beforeend',
          select(
            'forcedExample',
            'Compulsory report',
            [
              ['', 'Choose a report'],
              ...reports.map((r, i) => [
                i,
                r.command === 'untreated' ? 'Unchanged' : r.command,
              ]),
            ],
            '',
          ),
        )
        $('forcedExample').onchange = (e) => {
          if (e.target.value === '') return
          const report = reports[Number(e.target.value)]
          showReadings(
            Object.fromEntries(report.report_um.map((v, j) => ['G' + (j + 1), Planner.dec(v)])),
          )
          e.target.selectedIndex = 0
        }
      }
      if ($('viewAxis'))
        $('viewAxis').onchange = (ev) => {
          axis = Number(ev.target.value)
          measure()
        }
      const values = witness
        ? witness.shared
        : Object.fromEntries(
            chosen.map((j) => [
              t.sensors[j].name,
              Planner.dec(
                Math.floor((t.rows[0].readings[j][0] + t.rows[0].readings[j][1]) / 2),
              ),
            ]),
          )
      $('readReset').onclick = () => showReadings(values)
      $('clearReadings').onclick = () => showReadings({})
      if ($('closeSeas')) $('closeSeas').onclick = () => showReadings({ Start: '0.630110' })
      $('testFile').disabled = !c.possible
      if ($('testBuiltIn')) $('testBuiltIn').disabled = !c.possible
      if (!c.possible) put('transferResult', 'Resolve the conflict before testing a panel.')
      showReadings(k === 'sign' && c.possible ? { Start: '0.630110' } : values)
    }
    if ($('testBuiltIn'))
      $('testBuiltIn').onclick = () =>
        showTest(Study.checks.transfer.test, Planner.parse(Study.checks.transfer.test))
    $('testFile').onclick = () => importSheet(true, testSource, showTest)
    $('solvePlan').onclick = solve
    for (const id of ['lossLimit', 'extraError', 'lastTick', 'lostCount']) {
      $(id).oninput = () => {
        $('downloadPlan').disabled = true
        $('designOutput').hidden = true
        put('planStatus', 'Solve to apply the new settings.')
      }
      $(id).onkeydown = (e) => {
        if (e.key === 'Enter') solve()
      }
    }
    solve()
    afterResize.push(draw)
  }
})()
