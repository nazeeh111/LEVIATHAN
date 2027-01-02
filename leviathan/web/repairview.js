'use strict'
// Strict comparisons use the saved enclosures, including all 628 matched sites.
// The sampled and continuous criteria deliberately stay separate.
const Repair = (() => {
  const menus = {
    unavailable: ['Original programs', 'continuous', '', 'compact'],
    sampled: ['67 ms · sampled', 'repair', '67', 'compact'],
    between: ['67 ms · continuous', 'continuous', '67', 'compact'],
    adjusted: ['68 ms · continuous', 'continuous', '68', 'compact'],
    ceiling: ['68 ms · precision test', 'continuous', '68', 'sharp'],
    perfect: ['258 ms · three more sites', 'sites', '258', 'joint'],
    oracle: ['133 ms · perfect information', 'perfect_pair', '133', 'joint'],
    single: ['413 ms · one pair', 'single_pair', '1', 'joint'],
    dual: ['162 ms · two pairs', 'co_design', '2', 'joint'],
    veto1: ['One pair · exclude cubic failures', 'single_pair', '1', 'joint'],
    veto2: ['Two pairs · exclude cubic failures', 'co_design', '2', 'joint'],
  }
  const choices = [
    'unavailable',
    'sampled',
    'between',
    'adjusted',
    'perfect',
    'oracle',
    'single',
    'dual',
  ]
  const cases = Object.fromEntries(
    Object.entries(menus).map(([id, [title]]) => [
      id,
      ['Survey · ' + title, '8', id === 'ceiling' ? '0.645939' : '0.55', 0],
    ]),
  )
  const supports = (k) => Object.hasOwn(menus, k)
  function setup(k, c) {
    const [title, name, suffix, type] = menus[k]
    const veto = new Set(
      (k === 'veto1' || k === 'veto2' ? c.control_check.vetoes : []).map(
        ([w, command]) => w + '/' + command,
      ),
    )
    const data = c[name],
      layout = type === 'joint' ? c.joint : c.array_limit[type]
    const original = data.hits.untreated ?? c.continuous.hits.untreated
    const extra = type === 'joint' ? c.sites.extra.untreated : []
    const inner = { ...c.menus.loss, ...c.repair.inner_um, ...data.inner_um }
    function assess(w) {
      const old = new Set(original[w] ?? [])
      extra.forEach((site, i) => {
        if (site.exposed.includes(w)) old.add(625 + i)
      })
      const actions = ['A' + suffix, 'B' + suffix, 'untreated'].map((code) => {
        const range = inner[code][w]
        const cells = code === 'untreated' ? Array.from(old) : (data.hits[code][w] ?? [])
        const newSites = cells.filter((cell) => !old.has(cell))
        const score =
          newSites.length || veto.has(w + '/' + code)
            ? range.map((a) => Math.max(8000000, a))
            : range
        return {
          code,
          title: code === 'untreated' ? 'Unchanged' : code,
          range,
          cells,
          newSites,
          score,
          permitted: score[1] < 8000000,
          blocked: score[0] >= 8000000,
        }
      })
      return { w, actions, old }
    }
    return { title, suffix, layout, assess, extra, total: 625 + extra.length }
  }
  function csv(k, checks) {
    const { suffix, layout, assess } = setup(k, checks)
    const levels = layout.levels_um
    const cell = ([a, b]) => (a === b ? Planner.dec(a) : Planner.dec(a) + '..' + Planner.dec(b))
    const rows = [
      [
        'world',
        ...levels.map((_, i) => 'read:P' + (i + 1)),
        'loss:A' + suffix,
        'loss:B' + suffix,
        'loss:Unchanged',
      ].join(','),
    ]
    for (let w = 0; w < 1024; w++)
      rows.push(
        [
          w,
          ...levels.map((l) => cell(l[w])),
          ...assess(w).actions.map((a) => cell(a.score)),
        ].join(','),
      )
    return rows.join('\n') + '\n'
  }
  function description(k) {
    const shared =
      'Require range below 8 m throughout the inner square and reject any action creating a new 8 m wave at a survey site. The score is at least 8 for a rejected action. '
    if (k === 'veto1' || k === 'veto2')
      return (
        shared +
        'The linear table now also excludes observed failures in the sampled cubic replays. Many world and command combinations were never simulated.'
      )
    return (
      shared +
      (k === 'sampled'
        ? 'The 625 outer tests use 8 Hz samples. Other cases check the full time interval.'
        : 'The linear comparison uses continuous time at ' +
          (menus[k][3] === 'joint' ? '628' : '625') +
          ' sites.')
    )
  }
  function detail(k, c) {
    const { title, layout } = setup(k, c)
    const extra = {
      unavailable:
        'In two worlds, even perfect knowledge leaves no acceptable action. The designer shows the first.',
      sampled:
        'A 67 ms correction clears every world at these sampling times. Sampling faster can change that answer.',
      between:
        'World 296 blocks the menu even with exact measurements. The peak fell between the sampled times.',
      adjusted:
        'A 68 ms correction restores a choice in every world. Six startup probes are sufficient at 55 cm error. At least five are necessary.',
      ceiling:
        'This near-optimal layout works below 0.6459395 m using the rounded table. Even an unlimited number of startup probes fails at 0.645940045 m. No finite real sensor precision is implied by the printed digits.',
      perfect:
        'For the larger survey, this timing choice works with perfect information. At 55 cm error even an adaptive array cannot distinguish worlds 128 and 384 reliably enough.',
      oracle:
        'The exact observer needs changes of −133 and +133 ms to indices 11 and 35. Even this menu leaves worlds 128 and 384 with no common choice. Six noisy sensors work after redesigning the corrections.',
      single:
        'A single 413 ms correction takes one stored delay from +260 to −153 ms. The command still stays within its cap. The same six sensors work for both designs.',
      veto1:
        'World 5 needs B1 in the linear experiment. The same action creates an 8 m wave at a new point in the cubic replay. Keeping this exclusion leaves no action in that world.',
      veto2:
        'Keep both timing corrections and the same six probes. Exclude observed cubic failures in addition to the linear conditions. A feasible table still leaves untested nonlinear outcomes open.',
      dual: 'Two corrections of −162 and +162 ms allow a common action in worlds 128 and 384. Every two-pair design at 161 ms or less fails somewhere, even if the positions can change.',
    }[k]
    return (
      header(title, link('control/repair', 'Compare the cases')) +
      '<p>' +
      extra +
      '</p>' +
      table(
        ['Startup point', 'East (m)', 'North (m)'],
        layout.sites.map((p, i) => ['P' + (i + 1), ...p]),
      ) +
      '<p>The action names identify complete timing programs. P1 through P' +
      layout.sites.length +
      ' refer to the positions shown. The loss limit is fixed here because a score of 8 can encode an additional exposure.</p>' +
      (k === 'sampled' || k === 'between'
        ? link('control/samples', 'Find the hidden crest')
        : link('design/dual', 'Try two smaller changes'))
    )
  }
  function list(k, c) {
    const spec = setup(k, c)
    const all = Array.from({ length: 1024 }, (_, i) => spec.assess(i))
    const blocked = all.filter((r) => r.actions.every((a) => a.blocked)).map((r) => r.w)
    const available = all.filter((r) => r.actions.some((a) => a.permitted))
    const forced = available.filter((r) => r.actions.filter((a) => a.permitted).length === 1)
    return { ...spec, all, blocked, available: available.length, forced: forced.length }
  }
  return { menus, choices, cases, supports, setup, csv, detail, description, list }
})()
if (typeof module !== 'undefined') module.exports = Repair

function repairScreen(s) {
  const c = Study.checks
  const preferred = {
    unavailable: 5,
    sampled: 296,
    between: 296,
    adjusted: 296,
    perfect: 128,
    oracle: 128,
    single: 128,
    dual: 128,
  }
  const k = Repair.choices.includes(s.repairCase) ? s.repairCase : 'perfect'
  const study = Repair.list(k, c)
  const word =
    Number.isInteger(s.repairWorld) && s.repairWorld >= 0 && s.repairWorld < 1024
      ? s.repairWorld
      : preferred[k]
  const row = study.all[word]
  const unitText = k === 'sampled' ? '8 Hz samples' : 'Continuous time'
  const choices = row.actions.filter((a) => a.permitted)
  const noChoice = row.actions.every((a) => a.blocked)
  const legend = [
    ['#233e43', '2–3 choices'],
    ['#70d9ca', 'One choice'],
    ['#ff8492', 'None'],
    ['#f0c879', 'Unresolved'],
  ]
  function grid() {
    let contents = ''
    for (const r of study.all) {
      const n = r.actions.filter((a) => a.permitted).length
      const j = n > 1 ? 0 : n === 1 ? 1 : r.actions.every((a) => a.blocked) ? 2 : 3
      contents +=
        '<rect x="' +
        (1 + 11 * (r.w % 64)) +
        '" y="' +
        (1 + 11 * Math.floor(r.w / 64)) +
        '" width="9" height="9" rx="1.4" fill="' +
        legend[j][0] +
        '"><title>World ' +
        r.w +
        ' · ' +
        n +
        ' certified choices</title></rect>'
    }
    const x = 1 + 11 * (word % 64),
      y = 1 + 11 * Math.floor(word / 64)
    const label = 'World ' + word + ', ' + choices.length + ' certified choices'
    return (
      '<svg id="repairGrid" viewBox="-2 -2 708 180" role="img" aria-label="' +
      label +
      '">' +
      contents +
      '<rect x="' +
      (x - 1) +
      '" y="' +
      (y - 1) +
      '" width="11" height="11" stroke="#fff" stroke-width="2" fill="none" pointer-events="none"/></svg>'
    )
  }
  const values = choices.length
    ? choices.map((q) => q.title).join(' or ')
    : noChoice
      ? 'No usable action'
      : 'Tighten the bounds'
  const pressed = box(
    header('All 1,024 simulated seas', unit(unitText + ' · ' + study.total + ' sites')) +
      '<div class="figures">' +
      metric('Have a choice', count(study.available), 'With exact knowledge', true) +
      metric('One certified option', count(study.forced), 'From the upper bounds') +
      metric('Blocked', count(study.blocked.length), 'Even with exact knowledge') +
      '</div>' +
      grid() +
      '<div class="filters repair-legend">' +
      legend
        .map(
          ([color, label]) =>
            '<span><i style="background:' + color + '"></i>' + label + '</span>',
        )
        .join('') +
      '</div>' +
      '<div class="repair-world"><label>World <input id="repairId" type="number" min="0" max="1023" value="' +
      word +
      '"></label><input type="range" aria-label="World number" id="repairSelect" min="0" max="1023" value="' +
      word +
      '"></div>' +
      '<div class="filters">' +
      [0, 5, 128, 296, 384]
        .map(
          (i) =>
            '<button class="outline" data-world="' +
            i +
            '" aria-pressed="' +
            (word === i) +
            '">#' +
            i +
            '</button>',
        )
        .join('') +
      '</div>' +
      '<p>Each square is a different incident field, numbered left to right. Colour counts certified choices, assuming the world is known. Can a measurement identify a common one?</p>',
  )
  const inspection = box(
    header('World ' + word, unit('Allowed programs')) +
      '<strong class="repair-choice ' +
      (noChoice ? 'negative' : '') +
      '">' +
      values +
      '</strong>' +
      table(
        ['Action', 'Range ≤ (m)', 'New sites'],
        row.actions.map((q) => [q.title, fmt(q.range[1] / 1e6, 4), q.newSites.length]),
      ) +
      '<p>Range is the largest local change over the 36-second window in the inner square. New sites count complete waves reaching 8 m where the untreated field stayed below it.</p>' +
      line('Previously high sites', count(row.old.size)) +
      explain(
        'Inspect the bounds and locations',
        row.actions
          .map((a) => {
            const describe = (id) =>
              id < 625
                ? Survey.loc(id)
                : study.extra[id - 625].site_m.map((v) => (v === '-12001/50' ? '-240.02' : v))
            return (
              '<h3>' +
              a.title +
              '</h3><p>Range between ' +
              fmt(a.range[0] / 1e6, 6) +
              ' and ' +
              fmt(a.range[1] / 1e6, 6) +
              ' m. ' +
              (a.newSites.length
                ? 'Newly high coordinates in metres ' +
                  a.newSites.map((id) => '(' + describe(id).join(', ') + ')').join(', ') +
                  '.'
                : 'No new site reached the limit.') +
              '</p>'
            )
          })
          .join(''),
      ) +
      link('design/' + k, 'Solve with noisy readings'),
  )
  const controls = select(
    'repairMenu',
    'Control test',
    Repair.choices.map((key) => [key, Repair.menus[key][0]]),
    k,
  )
  const shared = box(
    header('Two seas no gauge can tell apart', unit('Independent error ±0.55 m')) +
      '<p>Worlds 128 and 384 differ by at most ' +
      c.authority.conditions.difference_upper_m +
      ' m everywhere and at every time. Reports halfway between them can fit both. More measurements alone cannot guarantee the choice.</p>' +
      table(
        ['Correction', 'World 128', 'World 384', 'Shared'],
        [
          ['perfect', '258 ms'],
          ['oracle', '2 × 133 ms'],
          ['single', '413 ms'],
          ['dual', '2 × 162 ms'],
        ].map(([key, label]) => {
          const q =
            key === 'oracle'
              ? (() => {
                  const candidate = Repair.setup('oracle', c)
                  const pair = [128, 384].map((w) =>
                    candidate
                      .assess(w)
                      .actions.filter((z) => z.permitted)
                      .map((z) => z.code),
                  )
                  return { pair, common: pair[0].filter((x) => pair[1].includes(x)) }
                })()
              : c.joint[key]
          const tidy = (a) =>
            a.map((name) => (name === 'untreated' ? 'Keep' : name)).join(' / ') || 'None'
          return [label, ...q.pair.map(tidy), tidy(q.common)]
        }),
      ) +
      '<p>With the 258 ms correction, only B258 works in world 128. World 384 has to stay unchanged. Two smaller adjustments make B2 work in both. “Keep” leaves the launch alone.</p>' +
      '<div class="filters">' +
      link('design/perfect', 'See a shared report') +
      link('design/dual', 'Choose with six sensors') +
      '</div>',
  )
  const plan = box(
    header('Why the minimum changes') +
      table(
        ['Wider test', 'Measurement', 'Edit'],
        [
          ['625 sites · 8 Hz', 'Exact', '67 ms'],
          ['625 sites · full time', '±55 cm', '68 ms'],
          ['628 sites · full time', 'Exact', '258 ms'],
          ['628 sites · full time', 'Exact', '2 × 133 ms'],
          ['628 sites · full time', '±55 cm', '413 ms'],
          ['628 sites · full time', '±55 cm', '2 × 162 ms'],
        ],
      ) +
      '<p>These are the smallest whole-millisecond changes in each stated class. The two rows marked × allow two pairs to change. Each correction is added to both stored programs. The resulting delays all stay within ±260 ms.</p>' +
      explain(
        'Where do extra sites matter?',
        '<p>In world 296, A68 peaks below 8 m at (288, −240) m. Moving 2 cm south gives more than 8.000172 m. Six metres south the maximum is above 8.069727 m. The other added measurement is (−69, 75) m.</p><p>The extra points were selected after exploring failures. Space outside the tested positions remains open. Every result here concerns a prepared pilot and a repeat launch.</p>',
      ) +
      link('control/samples', 'Inspect the 67 ms failure'),
  )
  const transfer = c.guarded ? transferSummary(c.guarded) : ''
  $('content').innerHTML =
    intro(
      'When better sensors cannot help',
      'Explore which actions survive a wider survey, then test what a noisy sensor can decide.',
      controls,
    ) +
    split(pressed, inspection) +
    pair(shared, plan) +
    transfer +
    (c.ambiguity ? testAlternative(c) : '') +
    box(
      header('Test the assumptions', link('control', 'Back to intervention tests')) +
        '<p>The linear guarantee covers every instant in the inner square, with a separate matched test at the selected wider points. It allows an existing exceedance to persist. The tanks have neither wave breaking nor a physical actuator. These timings apply to a repeated mathematical launch.</p>' +
        '<div class="filters">' +
        link('control/survey', 'Inspect cubic wave maps') +
        link('design/ceiling', 'Test the precision limit') +
        link('design/custom', 'Use your own decisions') +
        '</div>',
    )
  function move(q) {
    if (!Number.isInteger(q) || q < 0 || q > 1023) {
      $('repairId').value = word
      return
    }
    s.repairWorld = q
    refresh()
  }
  $('repairId').onchange = (e) => move(Number(e.target.value))
  $('repairSelect').onchange = (e) => move(Number(e.target.value))
  $('repairSelect').oninput = (e) => {
    $('repairId').value = e.target.value
  }
  $('repairMenu').onchange = (e) => {
    s.repairCase = e.target.value
    s.repairWorld = preferred[s.repairCase]
    refresh()
  }
  document.querySelectorAll('[data-world]').forEach((b) => {
    b.onclick = () => move(Number(b.dataset.world))
  })
  $('repairGrid').onclick = (e) => {
    const rect = e.currentTarget.getBoundingClientRect()
    const x = Math.floor((((e.clientX - rect.left) * 708) / rect.width - 2) / 11)
    const y = Math.floor((((e.clientY - rect.top) * 180) / rect.height - 2) / 11)
    if (x >= 0 && x < 64 && y >= 0 && y < 16) move(x + 64 * y)
  }
}
function transferSummary(data) {
  const designs = [
    ['coarse', '2', 'Full selection · two pairs'],
    ['coarse', '1', 'Anchors · one pair'],
    ['fine', '2', 'Refined · two pairs'],
    ['fine', '1', 'Refined · one pair'],
  ]
  const values = designs.map(([field, group, label]) => {
    const records = data[field].filter((q) => q.command.endsWith(group))
    return [
      label,
      records.length,
      records.filter((q) => q.inner >= 8).length,
      records.filter((q) => q.added.length > 0).length,
      records.filter((q) => q.added.length === 0 && q.inner < 8).length,
    ]
  })
  return box(
    header('Change the propagation law', unit('Sampled cubic simulation')) +
      table(['Study', 'Runs', 'Inner ≥ 8 m', 'New exposure', 'Pass both'], values) +
      '<p>These are tests of actions permitted by the linear model. The two menus have different selection rules. The finer cases include targeted follow-ups. The counts cannot estimate ocean risk.</p>' +
      explain(
        'Inspect each failure at the same location',
        table(
          ['Grid', 'World', 'Action', 'Site (m)', 'Before (m)', 'After (m)', 'Inner (m)'],
          Study.checks.added_waves.map(({ grid, word, command, site, before, after }) => {
            const coord =
              site < 625
                ? Survey.loc(site)
                : [
                    [288, -240.02],
                    [288, -246],
                    [-69, 75],
                  ][site - 625]
            const row = data[grid === 96 ? 'coarse' : 'fine'].find(
              (r) => r.word === word && r.command === command,
            )
            return [
              grid + '²',
              word,
              command,
              coord.join(', '),
              fmt(before, 5),
              fmt(after, 5),
              fmt(row.inner, 4),
            ]
          }),
        ) +
          '<p>Each newly exposed site is compared with its own untreated maximum. On the finer grid, B1 in world 5 exposes a second site. The inner range uses a separate set of 169 locations.</p>',
        true,
      ) +
      '<p>Keep the launch programs and the linear pilot. Exclude every observed failure in the sampled cubic replays. Can the same measurements still support a decision?</p>' +
      '<div class="filters">' +
      link('design/veto1', 'Challenge the one-pair design') +
      link('design/veto2', 'Challenge the two-pair design') +
      '</div>',
  )
}

function testAlternative(study) {
  const test = study.ambiguity
  const byWorld = new Map(test.fine.map((r) => [r.word + '/' + r.command, r]))
  const previous = new Map(test.coarse.map((r) => [r.word + '/' + r.command, r]))
  const subset = study.ambiguity_check.extension
  const rows = test.design.worlds.map((id) => {
    const key = Object.keys(test.design.neighborhoods).find((k) =>
      test.design.neighborhoods[k].includes(id),
    )
    const a = byWorld.get(id + '/untreated'),
      b = byWorld.get(id + '/A2'),
      d = previous.get(id + '/A2')
    return [
      id + (subset.includes(Number(id)) ? ' *' : ''),
      key,
      fmt(a.inner, 3),
      fmt(b.inner, 3),
      count(d.added.length),
      count(b.added.length),
    ]
  })
  const total = study.ambiguity_check
  return box(
    header('Test the replacement in every matching sea', unit('All reports · ±55 cm')) +
      '<p>B2 produced a new exposure in worlds 4 and 846 on the coarse grid. The same pilot readings could come from 13 worlds. A2 is the only action allowed across both groups after those exclusions. Nine worlds needed additional tests.</p>' +
      line('A2 passed both tests at 96 × 96', count(total.coarse.all['2'].passed) + ' / 13') +
      line('A2 passed both tests at 144 × 144', count(total.fine.all['2'].passed) + ' / 13') +
      explain(
        'See the paired results in all 13 worlds',
        table(
          [
            'World',
            'Trigger',
            'Inner before (m)',
            'Inner A2 (m)',
            'New sites · 96',
            'New sites · 144',
          ],
          rows,
        ) +
          '<p>* Additional world. The measured inner ranges are from the finer simulation. Each last column counts sites crossing 8 m relative to the untreated field on that grid.</p>',
      ) +
      '<p>Leaving the launch unchanged is also compatible with the second group alone in the linear design. All conclusions assume the stated pilot, repeatability and finite list of seas.</p>' +
      link('design/veto2', 'Choose the next reading or check all reports'),
  )
}
