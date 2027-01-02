'use strict'
function guide() {
  if (playback) playback.pause()
  const docs = [
    [
      'https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/repair-test.md',
      'The failed command and its follow-up test',
    ],
    [
      'https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/augmentation.md',
      'How to test an extra measurement on your own data',
    ],
    [
      'https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/placement.md',
      'Five fixed gauges and the best extra reading',
    ],
    [
      'https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/adaptive.md',
      'Why five sequential readings can be enough',
    ],
    [
      'https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/ambiguity.md',
      'How to choose the next simulation',
    ],
    [
      'https://github.com/wafo-project/pywafo/blob/a7f8e50ea2cc188461249818efd58afa47c68d86/src/wafo/data/info.py',
      'Gullfaks C · Dr S. Haver, STATOIL · non-commercial data and WAT example',
    ],
    [
      'https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/record-check.md',
      'Laser record and sampling comparison',
    ],
    [
      'https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/between-samples.md',
      'Continuous waves and sampling checks',
    ],
    [
      'https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/combined-design.md',
      'Measurement and control results',
    ],
    [
      'https://github.com/sofarocean/spotter-sd-parser/tree/aac3c476a2e2a99360a385fe6d257baefab160bc/example_data',
      'Spotter retrieval study · Sofar Ocean',
    ],
    ['https://github.com/nazeeh111/LEVIATHAN', 'LEVIATHAN · source and installation'],
    [
      'https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/index.md',
      'Research guide and original study plans',
    ],
    ['https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/data.md', 'Data register and terms'],
    [
      'https://github.com/nazeeh111/LEVIATHAN/blob/main/docs/planner.md',
      'Decision designer · input format and checker',
    ],
    [
      'https://github.com/SASlabgroup/TheNextWave/tree/40dfbaa22df000e56b558c2512d09d52c35f64ad',
      'SWIFT examples · The Next Wave · CC0',
    ],
    [
      'https://developer.sbg-systems.com/sbgECom/5.4/binary_messages.html',
      'SBG instrument clock conventions',
    ],
    [
      'https://www.data.qld.gov.au/dataset/coastal-data-system-historical-wave-data',
      'Queensland Coastal Data System · CC BY 4.0',
    ],
    [
      'https://erddap.marine.ie/erddap/tabledap/IWaveBNetwork30Min.html',
      'Marine Institute · Irish Wave Buoys',
    ],
    [
      'https://github.com/DrakonianMight/waveTools/tree/22108f0a1f2726bf3c77309e0f71689016e7420d',
      'waveTools · Leo · MIT',
    ],
    [
      'https://github.com/wafo-project/pywafo/blob/a7f8e50ea2cc188461249818efd58afa47c68d86/src/wafo/data/info.py',
      'Yura 1987 · H. Tomita, Ship Research Institute · non-commercial source',
    ],
    [
      'https://github.com/dspelaez/extended-wdm/tree/ebd8c618c6cf3ed69d97cde264ff671cf51ad13a',
      'EWDM · Spotter sample',
    ],
    [
      'https://github.com/HelmholtzAI-Consultants-Munich/rogue_wave_forecasting/releases/tag/v1.0.3',
      'K14 · Helmholtz AI release',
    ],
    [
      'https://doi.org/10.1073/pnas.2306275120',
      'Machine-guided discovery of a real-world rogue wave model',
    ],
    ['https://doi.org/10.1017/S002211208700288X', 'High-order spectral gravity waves'],
    ['https://arxiv.org/abs/2007.02848', 'Weak-form equation discovery'],
  ]
  openSheet(
    'Methods and sources',
    '<p>LEVIATHAN is an open research instrument for studying extreme waves. It cannot issue safety warnings or validate a physical intervention.</p>' +
      '<button id="allExperiments" class="text-action">Browse all experiments</button><h3>Wave height and elevation</h3><p>Elevation is the displacement from the mean level. Wave height is the distance from a crest to a trough. The laboratory and buoy replays measure a wave between consecutive upward crossings of zero.</p>' +
      '<h3>Three reference heights</h3><p>Hs is a scale for the surrounding sea. In the tank it is four times the spatial standard deviation. In the replay it uses the preceding 30 minutes of the buoy’s vertical motion. The forecast trials use the archive’s reported Hs, which can have a different estimator.</p>' +
      '<h3>Clock and sensor checks</h3><p>Array samples on the same numbered row can occur seconds apart. The clock audit applies to the two pinned examples. The forecast replay uses a common issue time. The limits tab uses a finite set of known-amplitude wave fields. Array design allows unknown amplitudes within an energy budget. The crossed lines use a separate standing field with a 4 m long-time height reference.</p>' +
      '<h3>Overlapping and unseen events</h3><p>Window probabilities and individual wave timing answer different questions. Never read an archive timestamp offset as an available warning time. Recall is the fraction of positive windows detected. Precision is the fraction of alerts that were correct. Lower probability loss is better. Average precision summarizes ranking across thresholds.</p>' +
      '<h3>Replay and export</h3><p>Switch experiments from the rail or press 1–7. Drag the sea to rotate it. Use Space to play or pause. Export saves the current experiment with evidence and source fingerprints to this device. Pasted histories and decision tables are excluded. To save a decision table or its check, use the separate download buttons in the designer. These files can contain your own input.</p>' +
      '<h3>Provenance</h3><p>All calculations run locally. Observed replays show derived averages, time-aligned validation values and event statistics. The CSV example is synthetic. © State of Queensland, Coastal Data System, adapted under CC BY 4.0. Irish wave summaries adapted from Marine Institute Wave Buoy Network records, CC BY 4.0. Array records from The Next Wave, CC0. Wave replay data © 2020 Leo, MIT. Public Sans © the Public Sans Project Authors, SIL OFL 1.1.</p>' +
      '<ul>' +
      docs
        .map(
          ([url, name]) =>
            '<li><a class="text-action" target="_blank" rel="noopener" href="' +
            url +
            '">' +
            name +
            '</a></li>',
        )
        .join('') +
      '</ul>' +
      '<p>Study ' +
      Study.version +
      ' · ' +
      count(Object.keys(Study.sources).length) +
      ' pinned inputs. Methods and reproducibility instructions accompany the source.</p>',
  )
  $('allExperiments').onclick = browseExperiments
}
document.querySelector('.skip').onclick = (e) => {
  e.preventDefault()
  $('content').focus()
}
$('methods').onclick = guide
$('export').onclick = () => {
  const { custom, ...settings } = state[page]
  const scope = {
    design: ['twins', 'catalogue', 'resolution', 'amets'],
    ocean: ['twins', 'bounds', 'euler', 'challenge'],
    sensors: [
      'timing',
      'swift',
      'latency',
      'challenge',
      'catalogue',
      'resolution',
      'twins',
      'crossing',
      'recovery',
      'design',
      'spectral',
    ],
    field: ['orbital', 'cases', 'yura', 'ewdm'],
    discovery: ['law', 'contrast'],
    forecasts: [
      state.forecasts.job,
      'followup',
      'overlap',
      'audit',
      'onsets',
      'absolute',
      'coast',
      'amets',
    ],
    control: ['control', 'launch', 'challenge', 'yura_response', 'ewdm_response', 'twins'],
  }[page]
  saveText(
    'LEVIATHAN-' + page + '.json',
    JSON.stringify(
      {
        schema: Study.schema,
        version: Study.version,
        page,
        settings,
        results: Object.fromEntries(scope.map((k) => [k, D[k]])),
        provenance: Study.provenance,
        sources: Study.sources,
        checks: Study.checks,
        usage: 'For research only. See Methods for sources and conditions.',
      },
      null,
      2,
    ),
  )
}
window.addEventListener('hashchange', () => {
  if ($('sheet').open) $('sheet').close()
  render()
  $('content').focus({ preventScroll: true })
})
let sizing = 0
window.addEventListener('resize', () => {
  clearTimeout(sizing)
  sizing = setTimeout(redraw, 130)
})
document.addEventListener('visibilitychange', () => {
  if (document.hidden && playback) playback.pause()
})
document.addEventListener('keydown', (e) => {
  if (
    e.altKey ||
    e.ctrlKey ||
    e.metaKey ||
    $('sheet').open ||
    /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)
  )
    return
  if (e.key === 'Escape' && document.querySelector('.enlarged')) {
    $('expand').click()
    return
  }
  if (e.key === '?') {
    $('shortcuts').click()
    return
  }
  if (/^[1-7]$/.test(e.key)) {
    location.hash = Object.keys(screens)[Number(e.key) - 1]
    return
  }
  if (!playback || /BUTTON|A|SUMMARY/.test(e.target.tagName)) return
  if (e.code === 'Space') {
    e.preventDefault()
    playback.play()
  }
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault()
    playback.move(e.key === 'ArrowLeft' ? -1 : 1)
  }
})
if (!D.twins || !D.cases) throw Error('The offline study is missing')
render()
