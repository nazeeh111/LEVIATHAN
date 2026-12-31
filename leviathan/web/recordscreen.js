'use strict'

// Data from a local file live only in this closure, outside the shared experiment state.
const recordScreen = (() => {
  const C = Study.checks
  const button = (id, label, solid = false) =>
    labelButton(id, label, null, solid ? 'solid' : 'outline')
  const field = (id, label, val) =>
    '<label class="sample-input">' +
    label +
    '<input id="' +
    id +
    '" type="text" inputmode="decimal" value="' +
    val +
    '"></label>'
  const cm = (x) => fmt(Number(x) * 100, 2)
  const length = (x) => (x == null ? '—' : x + ' m')
  const titles = {
    all: 'All eligible',
    without_high: 'Set high aside',
    without_low: 'Set low aside',
  }
  const names = { 'gfaks89.dat': 'Gullfaks C · 2.5 Hz', 'sea.dat': 'WAT example · 4 Hz' }
  const options = Object.entries(titles)
  let mode = 'audit',
    source = 'gfaks89.dat',
    subset = 'all',
    owned = null
  let sample = null,
    policy = 'learned',
    center = false,
    budget = 0,
    scored = false
  function auditRecord() {
    if (source === 'local') return owned
    const r = C.clock_study.cases[source]
    return { ...r.clock, comparison: r.comparison, gaps: C.clock_raw[source].gaps }
  }
  function resetReading() {
    budget = 0
    scored = false
  }
  const defaultSample = () => ({
    block: ArchiveReadings.parse(ArchiveReadings.example()),
    start: 0,
    custom: false,
  })
  function openFile(retrieve) {
    openSheet(
      retrieve ? 'Choose the next reading' : 'Challenge a recording',
      '<p>Use a regular clock in seconds and elevations in metres. Leave missing elevations blank and keep their times. Use two columns named <code>time_s,elevation_m</code>.</p>' +
        (retrieve
          ? '<p>Select 101 consecutive rows. The first, last and every fourth reading in between must be present. Other values stay hidden until requested.</p>'
          : '<p>The audit checks the highest and lowest levels across the whole record. Complete waves cannot span a gap. A separate four-reading replay uses full 101-row blocks.</p>') +
        '<label class="design-upload">Choose a local CSV<input type="file" id="archiveFile" accept=".csv,text/csv,text/plain"></label>' +
        '<label for="archiveText">Or paste readings</label><textarea class="design-editor" id="archiveText" spellcheck="false" wrap="off" placeholder="time_s,elevation_m"></textarea>' +
        '<div class="sampling-options">' +
        (retrieve
          ? field('archiveStart', 'First data index (from 0)', '0')
          : field('archiveLimit', 'Wave threshold (m)', '8') +
            field('archiveError', 'Error per row ± (m)', '0')) +
        '</div>' +
        '<p id="archiveNote" class="design-error" role="status"></p>' +
        '<div class="filters">' +
        button('archiveLoad', retrieve ? 'Use these rows' : 'Run the audit', true) +
        button('archiveDemo', 'Try an example') +
        '</div>' +
        '<p>Up to 65,537 rows and 5 MB. Use decimals with up to nine places. Nothing leaves this window. The general export excludes local records.</p>',
    )
    const area = $('archiveText'),
      note = $('archiveNote'),
      file = $('archiveFile'),
      load = $('archiveLoad')
    const active = () => $('sheet').open && $('archiveText') === area
    const lock = (v) => {
      for (const el of [
        area,
        file,
        load,
        $('archiveDemo'),
        $('archiveStart'),
        $('archiveError'),
        $('archiveLimit'),
      ])
        if (el) el.disabled = v
    }
    file.onchange = async () => {
      const f = file.files[0]
      if (!f) return
      lock(true)
      try {
        if (f.size > 5000000) throw Error('Use a file up to 5 MB.')
        area.value = await f.text()
        note.textContent = ''
      } catch (e) {
        note.textContent = e.message
      } finally {
        if (active()) lock(false)
      }
    }
    $('archiveDemo').onclick = () => {
      area.value = retrieve ? ArchiveReadings.example() : RecordCheck.example()
      if (retrieve) $('archiveStart').value = '0'
      else {
        $('archiveLimit').value = '8'
        $('archiveError').value = '0'
      }
      note.textContent = 'Synthetic example loaded.'
    }
    load.onclick = async () => {
      lock(true)
      try {
        if (retrieve) {
          const start = Number($('archiveStart').value)
          const block = ArchiveReadings.parse(area.value, start)
          sample = { block, start, custom: true }
          resetReading()
        } else {
          const answer = await RecordCheck.diagnose(area.value, {
            threshold: $('archiveLimit').value,
            error: $('archiveError').value,
            selection: C.selection,
            progress: async (i, n) => {
              if (!active()) throw Error('Cancelled.')
              note.textContent = 'Comparing block ' + count(i + 1) + ' of ' + count(n) + '…'
              await new Promise((done) => setTimeout(done, 0))
            },
          })
          if (!active()) return
          source = 'local'
          owned = answer
          owned.gaps = []
          if (answer.missing && answer.high.spacing) {
            const points = ArchiveReadings.parse(area.value, null)
            for (let i = 0; i < points.length;) {
              if (points[i].z !== null) {
                i++
                continue
              }
              const first = i
              while (i < points.length && points[i].z === null) i++
              owned.gaps.push([first, i])
            }
          }
          subset = 'all'
        }
        area.value = ''
        file.value = ''
        $('sheet').close()
        render(true)
      } catch (e) {
        note.textContent = e.message
      } finally {
        if (active()) lock(false)
      }
    }
  }
  function flip(n) {
    return n == null ? 'No strict reversal' : count(n)
  }
  function cadence(current) {
    const high = current.high
    const period = high.spacing
    const note = period
      ? 'The last observed sample of each run occupies slot ' +
        count(period.phase + 1) +
        ' of ' +
        count(period.samples) +
        '. The spacing is the largest common divisor of the gaps. Shorter divisors also fit.'
      : 'There is no shared spacing of two or more rows across at least three high runs.'
    const size = period ? Math.ceil(current.rows / period.samples) : 0
    let cells = ''
    if (period && size <= 48 && high.runs <= 16) {
      const hits = new Set(high.first_ends.map((i) => Math.floor(i / period.samples)))
      const absent = (i) =>
        current.gaps.some(
          ([a, b]) =>
            a <= i * period.samples && b >= Math.min(current.rows, (i + 1) * period.samples),
        )
      cells =
        '<div class="clock-strip" role="img" aria-label="Successive clock intervals. High runs end in intervals ' +
        [...hits].map((v) => v + 1).join(', ') +
        '.">' +
        Array.from({ length: size }, (_, i) =>
          absent(i)
            ? '<span class="gap" title="Missing interval ' + (i + 1) + '">Gap</span>'
            : '<span class="' + (hits.has(i) ? 'marked' : '') + '">' + (i + 1) + '</span>',
        ).join('') +
        '</div><div class="hint"><span>Intervals of ' +
        period.seconds +
        ' s</span><span>Amber · high run ends</span></div>'
    }
    return box(
      header('When does the record peak?', unit(count(current.rows) + ' rows')) +
        '<p>' +
        note +
        '</p>' +
        cells +
        line('Rows at the maximum', count(high.samples)) +
        line('Separate runs', count(high.runs)) +
        line('Common spacing', period ? period.seconds + ' s' : 'None found') +
        line('Runs ending at a gap or file end', count(high.censored)) +
        line(
          'Spacing without those runs',
          high.closed_spacing ? high.closed_spacing.seconds + ' s' : 'None found',
        ) +
        explain(
          'Check the physical assumption',
          '<p>At the stated ±' +
            current.error_m +
            ' m measurement allowance, the largest second difference in a triple touching the high requires an absolute acceleration of at least ' +
            (high.required_acceleration_m_s2 == null
              ? 'an undetermined amount. There is no complete triple.'
              : high.required_acceleration_m_s2 + ' m/s².') +
            ' This assumes a twice differentiable elevation and an exact clock. The bound alone cannot identify a sensor problem.</p>' +
            line(
              'Observed run ends, from index 0',
              high.first_ends.join(', ') + (high.runs > 16 ? ' …' : ''),
            ) +
            line('Runs at the record low', count(current.low.runs)) +
            line(
              'Common low spacing',
              current.low.spacing ? current.low.spacing.seconds + ' s' : 'None found',
            ),
        ),
    )
  }
  function ranking(r) {
    const stats = r.comparison[subset]
    const info =
      header('Which method wins?', unit('Four extra readings')) +
      tabs('clockCase', options, subset)
    if (!stats.blocks)
      return box(
        info +
          '<p>No eligible 101-row blocks remain. A block needs every measurement and an initial complete wave with positive height.</p>',
      )
    const max = Math.max(0.001, Number(stats.learned_m), Number(stats.spline_m))
    let rows = ''
    for (const [key, label] of [
      ['learned', 'Learned'],
      ['spline', 'Cubic spline'],
    ]) {
      const error = stats[key + '_m']
      rows +=
        '<div class="clock-bar"><span>' +
        label +
        '</span><div><i class="' +
        (key === stats.winner ? 'winner' : '') +
        '" style="width:' +
        (Number(error) * 100) / max +
        '%"></i></div><strong>' +
        cm(error) +
        ' cm</strong></div>'
    }
    return box(
      info +
        '<p>Mean absolute height error across ' +
        count(stats.blocks) +
        ' paired blocks. Lower is better.</p>' +
        rows +
        '<div class="line-top" aria-live="polite">' +
        line(
          'Lower error',
          stats.winner === 'tie'
            ? 'Tie'
            : stats.winner === 'learned'
              ? 'Learned rule'
              : 'Cubic spline',
        ) +
        line('Blocks needed to reverse', flip(stats.reverse_blocks)) +
        line('Time groups needed to reverse', flip(stats.reverse_groups)) +
        '</div>' +
        '<p>Set high or low aside to omit each block touching the file maximum or minimum. The original data stay intact.</p>' +
        explain(
          'What can overturn a result?',
          '<p>Subtract the paired absolute errors on each block. The largest differences favoring the winner can overturn its lead with the fewest removals. Ties do not count. A time group spans 25 consecutive blocks on the original grid.</p><p>This is a sensitivity test after seeing the file. It gives no reason by itself to discard any observation.</p>',
        ),
    )
  }
  function evidence() {
    const laser = C.laser.results['gfaks89.dat']
    const { ewdm, yura_centered } = C.acquisition.reports
    const trials = [
      ['Spotter', ewdm],
      ['Yura, centered', yura_centered],
      ['Gullfaks C', laser],
      ['WAT', C.laser.results['sea.dat']],
    ]
    return box(
      header('How well did the rule travel?', unit('Absolute errors in cm')) +
        table(
          ['Record', 'Blocks', 'Learned', 'Spline', 'Learned minus spline · 95% range'],
          trials.map(([label, row]) => [
            label,
            count(row.eligible),
            cm(row.scores.both.mae_m),
            cm(row.scores.spline.mae_m),
            row.scores.both.interval_m.map(cm).join(' to '),
          ]),
        ) +
        '<p>A single day in Brisbane supplied the correlation and the choice among six rules. The learned rule looks for a reading that might extend a complete wave, giving more weight to uncertain waves. Every final height uses measurements only. The ranges resample adjacent groups and cannot represent independent storms.</p>' +
        explain(
          'What went wrong at Gullfaks C?',
          '<p>All five cases reaching 13.6 m shared the exact maximum value. On 355 eligible blocks, the learned rule caught 34 of 47 cases reaching 8 m. The spline caught 37. After setting aside the five blocks, the counts were 33 and 37 out of 42. No false 8 m calls occurred in either comparison.</p><p>In the 1 Hz Yura file, no full block crossed the stored zero. The separate result uses the average of the 26 starting measurements as the local datum. The WAT example has unknown instrument provenance.</p>',
        ) +
        link('control/samples', 'Bound a wave between readings'),
    )
  }
  function auditPage() {
    const r = auditRecord()
    const local = source === 'local'
    const body = box(
      header('Waves touching an extreme', unit('Whole record')) +
        line('Complete waves', count(r.waves)) +
        line('At least ' + r.threshold_m + ' m', count(r.hits)) +
        line('Of these, at the record high', count(r.high.touching_hits)) +
        line('Of these, at the record low', count(r.low.touching_hits)) +
        line('Missing readings', count(r.missing)) +
        '<p>These counts use uninterrupted runs. The paired test splits the record into 101-row blocks, so it can miss waves near a boundary.</p>' +
        (local
          ? line('Incomplete block tail', count(r.comparison.tail))
          : source === 'gfaks89.dat'
            ? '<p>The original laser file has a 20-minute gap. One final high run reaches the end of the file. Removing that run leaves the spacing unchanged.</p>'
            : '<p>This short example comes from WAT 1.1. Its instrument and location are unknown.</p>'),
    )
    $('content').innerHTML =
      top(
        'Check the recording',
        'Would the method still win if a few blocks were set aside?',
        select(
          'clockSource',
          'Record',
          [...Object.entries(names), ...(owned ? [['local', 'Local CSV']] : [])],
          source,
        ) +
          button('clockFile', 'Use your CSV') +
          (owned ? button('clockForget', 'Clear local result') : ''),
      ) +
      pair(ranking(r), cadence(r)) +
      pair(
        body,
        box(
          header('Test the explanation', unit('Post hoc')) +
            (source === 'gfaks89.dat'
              ? '<p>Switch to <strong>Set high aside</strong>. Five blocks disappear and the winner changes. Every recorded wave of at least 13.6 m touches the same high. The timing warrants a check against original instrument logs.</p>'
              : '<p>Compare both exclusions. A recorded extreme can be real. A repeat may reflect quantization, a recording limit, the physics or coincidence.</p>') +
            '<p>Check an independent gauge or a raw device log before assigning a cause. The comparison recovers a measured maximum from an archive. It supplies no warning time.</p>' +
            button('clockTry', 'Choose four readings', true),
        ),
      ) +
      evidence()
    pick('clockCase', (v) => {
      subset = v
      refresh()
    })
    $('clockSource').onchange = (e) => {
      source = e.target.value
      subset = 'all'
      refresh()
    }
    $('clockFile').onclick = () => openFile(false)
    $('clockTry').onclick = () => {
      mode = 'read'
      render(true)
      window.scrollTo(0, 0)
    }
    if ($('clockForget'))
      $('clockForget').onclick = () => {
        owned = null
        source = 'gfaks89.dat'
        subset = 'all'
        refresh()
      }
  }
  function top(title, description, more) {
    return intro(
      title,
      description,
      '<div class="filters">' +
        tabs(
          'archiveMode',
          [
            ['audit', 'Test the ranking'],
            ['read', 'Pick a reading'],
          ],
          mode,
        ) +
        more +
        '</div>',
    )
  }
  function readingPage() {
    if (!sample) sample = defaultSample()
    const { block, start, custom } = sample
    const replay = (k) =>
      ArchiveReadings.replay(block, C.selection, {
        start,
        budget,
        center,
        policy: k,
        score: scored,
      })
    const r = replay(policy)
    const j = r.next ? r.next.index - start : null
    const blank = j !== null && block[j].z === null
    const full = block.every((p) => p.z !== null)
    const controls =
      button('findFile', 'Use your CSV') + (custom ? button('findForget', 'Clear local CSV') : '')
    const next = r.next
      ? '<div class="sample-next">' +
        unit('Next sample · index ' + r.next.index) +
        '<strong>' +
        r.next.time_s +
        ' s</strong></div>' +
        (blank ? field('supplyLevel', 'Supply this elevation (m)', '') : '') +
        '<div class="filters">' +
        button('findOne', blank ? 'Use measurement' : 'Reveal one', true) +
        (blank ? '' : button('findRest', 'Use all four')) +
        '</div>'
      : r.status === 'ineligible'
        ? '<p>No complete positive wave on the starting grid. Check the datum and time window. A local reference changes the definition of the wave.</p>'
        : '<p>All four requests have been used.</p>' +
          (full && !scored ? button('findTruth', 'Compare with all 101 rows', true) : '')
    const decision = box(
      header('Measured maximum', unit(count(r.used) + ' / 101')) +
        '<div aria-live="polite">' +
        line('Initially', length(r.initial_m)) +
        line('Now', length(r.height_m)) +
        line('Reference level', length(r.reference_m)) +
        next +
        '</div>' +
        '<p id="supplyWarning" role="alert" class="design-error"></p>' +
        (r.requests.length ? button('findReset', 'Start over') : ''),
    )
    const panel = box(
      header(custom ? 'Your recording' : 'Synthetic wave group', unit('Time in seconds')) +
        '<div id="archivePlot" class="sample-chart"></div><div class="hint"><span>Elevation from reference (m)</span><span>Seconds from start</span></div>' +
        '<p>Dots mark measured entries. Amber marks new ones. A line joins them for orientation. The rule cannot see the other readings.</p>' +
        '<div class="sampling-options">' +
        select(
          'findRule',
          'Method',
          [
            ['learned', 'Learned rule'],
            ['spline', 'Cubic spline'],
          ],
          policy,
        ) +
        select(
          'findDatum',
          'Zero level',
          [
            ['fixed', 'Stored zero'],
            ['mean', 'Initial mean'],
          ],
          center ? 'mean' : 'fixed',
        ) +
        '</div>',
    )
    const score = scored
      ? box(
          header('After four requests', unit('Measured grid')) +
            line('Maximum using all rows', length(r.all_rows_m)) +
            table(
              ['Method', 'After four (m)', 'Error (m)'],
              [
                ['learned', 'Learned'],
                ['spline', 'Cubic spline'],
              ].map(([k, name]) => {
                const row = k === policy ? r : replay(k)
                return [name, row.height_m, row.absolute_error_m]
              }),
            ),
        )
      : ''
    const history = r.requests.length
      ? box(
          header('Requests in order', unit('Zero-based indices')) +
            table(
              ['Index', 'Time (s)', 'Updated height (m)'],
              r.requests.map((q) => [q.index, q.time_s, q.height_m]),
            ),
        )
      : ''
    $('content').innerHTML =
      top(
        'Choose four readings',
        'Start with every fourth measurement and retrieve the next value most likely to change the measured maximum.',
        controls,
      ) +
      split(panel, decision) +
      pair(
        history ||
          box(
            header('What remains hidden') +
              '<p>The starting grid has 26 readings. All remaining elevations can be blank. Fill only the requested time to get the next suggestion. With a complete file you can score both policies after four requests.</p>',
          ),
        score ||
          box(
            header('What the model assumes') +
              '<p>The learned rule uses a correlation estimated near 2.56 Hz. It operates by row number with no rescaling for a different cadence. A spline is a useful comparison. Neither model supplies a bound on the physical height.</p>' +
              link('control/samples', 'Check a continuous bound'),
          ),
      )
    const ids = Sampling.visible(
      101,
      4,
      r.requests.map((q) => ({ added: q.index - start })),
    )
    const reference = Sampling.integer(r.reference_m)
    const point = (i) => [
      Number(block[i].t - block[0].t) / 1e9,
      Number(block[i].z - reference) / 1e9,
    ]
    watch(() => {
      const el = $('archivePlot')
      const traces = [{ points: ids.map(point), dots: true, weight: 1.6 }]
      if (r.requests.length)
        traces.push({
          points: r.requests.map((q) => point(q.index - start)),
          color: '#f6bf69',
          dots: true,
          weight: 0,
        })
      el.innerHTML = Plot.frame(Math.max(215, el.clientWidth || 540), 218, traces, {
        title: 'Measured elevations only',
        refs: [0],
        time: (v) => fmt(v, 1),
      }).drawing
    })
    $('findFile').onclick = () => openFile(true)
    if (custom)
      $('findForget').onclick = () => {
        sample = null
        resetReading()
        center = false
        refresh()
      }
    $('findDatum').onchange = (e) => {
      center = e.target.value === 'mean'
      resetReading()
      refresh()
    }
    $('findRule').onchange = (e) => {
      policy = e.target.value
      resetReading()
      refresh()
    }
    if ($('findReset'))
      $('findReset').onclick = () => {
        resetReading()
        refresh()
      }
    if ($('findTruth'))
      $('findTruth').onclick = () => {
        scored = true
        refresh()
      }
    if ($('findRest'))
      $('findRest').onclick = () => {
        budget = 4
        refresh()
      }
    if ($('findOne'))
      $('findOne').onclick = () => {
        try {
          if (blank) block[j].z = Sampling.integer($('supplyLevel').value)
          budget = r.requests.length + 1
          refresh()
        } catch (e) {
          put('supplyWarning', e.message)
        }
      }
  }
  return () => {
    if (mode === 'audit') auditPage()
    else readingPage()
    pick('archiveMode', (v) => {
      mode = v
      refresh()
    })
  }
})()
