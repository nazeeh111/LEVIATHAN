'use strict'

// A new observation must resolve every group still capable of sharing a report.
// Use integer millionths. At equality the reading intervals touch.
const Augmentation = ((P) => {
  const earlier = (a, b) => {
    if (!b) return true
    for (let i = 0; i < a.length; ++i) if (a[i] !== b[i]) return a[i] < b[i]
    return false
  }
  function analyze(t, candidates, settings) {
    const input = new Set(candidates)
    const proposed = [],
      current = []
    const limit = P.number(settings.limit),
      error = P.number(settings.error ?? '0'),
      extra = P.number(settings.extra_error ?? settings.error ?? '0'),
      by = P.integer(settings.by ?? 1000000),
      lost = P.integer(settings.missing ?? 0)
    if (Math.min(error, extra) < 0 || lost > 12)
      throw Error('Use nonnegative errors and 0 to 12 lost instruments.')
    t.sensors.forEach((s, j) => {
      if (input.has(s.name)) proposed.push(j)
      else if (s.ready <= by) current.push(j)
    })
    if (!Array.isArray(candidates) || !proposed.length || candidates.length !== proposed.length)
      throw Error('Choose at least one distinct candidate from this table.')
    function scan(side) {
      const conflicts = t.actions.map(() => 0),
        pending = t.actions.map(() => 0)
      const gaps = new Map()
      let short = null
      P.conflicts(t, P.groups(t, limit, side), (ids, width) => {
        conflicts[ids.length - 1]++
        let separated = 0
        for (const j of current) if (width[j] > 2 * error && ++separated > lost) return true
        pending[ids.length - 1]++
        const key = [ids.length, ...ids.slice().sort((a, b) => a - b)]
        if (separated < lost) {
          if (earlier(key, short)) short = key
        } else {
          for (const j of proposed) {
            const entry = [width[j], ...key]
            if (earlier(entry, gaps.get(j))) gaps.set(j, entry)
          }
        }
        return true
      })
      const done = !pending.some(Boolean)
      let best = null
      const rows = proposed.map((j) => {
        const { name, ready, cost } = t.sensors[j]
        let status,
          radius = null,
          names = []
        if (ready > by) status = 'late'
        else if (done) status = 'unneeded'
        else if (short) {
          status = 'outage'
          names = short.slice(1)
        } else {
          const e = gaps.get(j)
          names = e.slice(2)
          if (e[0] <= 0) status = 'overlap'
          else {
            radius = P.dec(e[0])
            status = e[0] > 2 * extra ? 'works' : 'too_noisy'
          }
        }
        const priority = [cost, ready, j]
        if (status === 'works' && earlier(priority, best)) best = priority
        return {
          sensor: name,
          cost,
          ready,
          status,
          twice_open_radius: radius,
          worlds: names.map((i) => t.rows[i].name),
        }
      })
      return {
        sufficient_now: done,
        conflicts_by_size: conflicts,
        residual_by_size: pending,
        candidates: rows,
        recommended: best ? t.sensors[best[2]].name : null,
      }
    }
    const conservative = scan(1)
    let optimistic = null,
      status = 'guaranteed'
    if (!conservative.sufficient_now && !conservative.recommended) {
      optimistic = scan(0)
      status = optimistic.sufficient_now || optimistic.recommended ? 'unresolved' : 'impossible'
    }
    return {
      schema: 'leviathan.augment/1',
      worlds: t.rows.length,
      options: {
        candidates: proposed.map((j) => t.sensors[j].name),
        limit: P.dec(limit),
        error: P.dec(error),
        extra_error: P.dec(extra),
        by,
        missing: lost,
      },
      installed: current.map((j) => t.sensors[j].name),
      status,
      conservative,
      optimistic,
    }
  }
  return { analyze }
})(typeof module === 'undefined' ? Planner : require('./planner.js'))
if (typeof module !== 'undefined') module.exports = Augmentation

function augmentationPanel(t, fixed, scenario) {
  const root = $('augmentPanel')
  root.hidden = t.sensors.length === 0
  root.innerHTML = ''
  if (root.hidden) return
  const example = scenario === 'add-sixth'
  const choices = new Set([t.sensors.at(-1).name])
  root.innerHTML =
    header('Which extra measurement would help?') +
    '<p>Mark the instruments you could add. Compare them one at a time, keeping every unmarked on-time reading. The deadline and possible losses above still apply.</p>' +
    '<div class="filters add-candidates" role="group" aria-label="Possible extra measurements">' +
    t.sensors
      .map(
        ({ name }, j) =>
          '<button class="outline" id="spare' +
          j +
          '" aria-pressed="' +
          choices.has(name) +
          '">' +
          name +
          '</button>',
      )
      .join('') +
    '</div>' +
    '<div class="filters"><label class="add-error">Error on new sensor ±<input id="spareError" type="text" inputmode="decimal" value="' +
    (example ? '1.46' : fixed.options.error) +
    '"></label>' +
    labelButton('spareCheck', 'Compare candidates', null, 'solid') +
    labelButton('spareSave', 'Save check', 'download') +
    '</div>' +
    '<div id="spareAnswer" aria-live="polite"></div>'
  const words = {
    works: 'Works',
    late: 'Too late',
    unneeded: 'Already sufficient',
    outage: 'Outage defeats it',
    overlap: 'Overlaps even at zero',
    too_noisy: 'Error too large',
  }
  const prompt = $('spareAnswer')
  const reset = () => {
    $('spareSave').disabled = true
    $('spareSave').onclick = null
    prompt.textContent = choices.size
      ? 'Compare to check this choice.'
      : 'Choose at least one candidate.'
    $('spareCheck').disabled = !choices.size
  }
  t.sensors.forEach(({ name }, j) => {
    const b = $('spare' + j)
    b.onclick = () => {
      if (choices.has(name)) choices.delete(name)
      else choices.add(name)
      b.setAttribute('aria-pressed', String(choices.has(name)))
      reset()
    }
  })
  $('spareError').oninput = reset
  function compare() {
    reset()
    try {
      const result = Augmentation.analyze(t, [...choices], {
        ...fixed.options,
        extra_error: $('spareError').value,
      })
      const part = result.conservative
      const title = part.sufficient_now
        ? 'No additional sensor needed'
        : part.recommended
          ? 'Add ' + part.recommended
          : result.status === 'unresolved'
            ? 'Tighter loss bounds needed'
            : 'No listed addition is sufficient'
      const remaining = part.residual_by_size.reduce((a, b) => a + b, 0)
      const bySize = part.residual_by_size.flatMap((n, j) =>
        n ? [count(n) + ' of size ' + (j + 1)] : [],
      )
      const maximum = (gap) =>
        gap === null
          ? '—'
          : '< ' +
            (Planner.number(gap, true) / 2000000)
              .toFixed(7)
              .replace(/0+$/, '')
              .replace(/\.$/, '')
      prompt.innerHTML =
        '<h3>' +
        title +
        '</h3>' +
        line('Installed and on time', result.installed.join(', ') || 'None') +
        line('Unresolved groups before the addition', count(remaining)) +
        (remaining
          ? '<p>Using upper losses, the groups still in conflict are ' +
            bySize.join(', ') +
            '.</p>'
          : '') +
        table(
          ['Candidate', 'Cost', 'Ready', 'Allowed error', 'Limiting states', 'Result'],
          part.candidates.map((r) => [
            r.sensor,
            r.cost,
            r.ready,
            maximum(r.twice_open_radius),
            r.worlds.join(', ') || '—',
            words[r.status],
          ]),
        ) +
        '<p>Equality allows a shared report. If several additions work, the cheapest wins, then the earliest, then the first column. The saved check includes a more favorable test when the upper bounds fail.</p>'
      $('spareSave').disabled = false
      $('spareSave').onclick = () =>
        saveText('augmentation.json', JSON.stringify(result) + '\n')
    } catch (err) {
      prompt.textContent = err.message
    }
  }
  $('spareCheck').onclick = compare
  $('spareError').onkeydown = (e) => {
    if (e.key === 'Enter' && choices.size) compare()
  }
  if (example) compare()
  else reset()
}
