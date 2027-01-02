'use strict'
const $ = (id) => document.getElementById(id)
const glyphs = {
  ocean:
    'M2 8C9 8 9 2 15 2c4 0 6 3 6 6-2-3-5-2-6 0S12 14 2 14M3 19c7 0 10-5 14-6 2-1 4 0 5 1M10 22c4-2 8-6 11-3',
  field: 'M2 6h20M5 6l4 12h6l4-12M12 2v4M3 21q3-2 6 0t6 0 6 0M7 12h10',
  discovery: 'M8 3h8m-6 0v6l-6 10q-1 2 2 2h12q3 0 2-2L14 9V3M7 15c3-3 7 2 10-1',
  forecasts: 'M3 3v17h18M6 15l4-5 4 3 7-9M17 4h4v4',
  control:
    'M2 6h6m5 0h9M2 18h12m5 0h3M13 6a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M19 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
  sensors: 'M3 18V6m6 14V4m6 13V7m6 12V5M1 10h4m2 5h4m2-6h4m2 5h4',
  design: 'M3 5h8v8H3zM13 17l3 3 6-8M7 13v5h3M11 9h6V4',
  keys: 'M2 5h20v14H2zM6 9h.1m4 0h.1m4 0h.1m4 0h.1M6 12h.1m4 0h.1m4 0h.1m4 0h.1M8 15h8',
  down: 'm6 9 6 6 6-6',
  up: 'm6 15 6-6 6 6',
  close: 'M5 5l14 14M19 5 5 19',
  download: 'M12 2v13m-5-5 5 5 5-5M4 15v5h16v-5',
  arrow: 'M4 12h15m-6-6 6 6-6 6',
  doc: 'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14',
  play: 'M7 4v16l13-8Z',
  pause: 'M7 5v14M17 5v14',
  reset: 'M3 4v6h6M3.6 10a8.5 8.5 0 1 1 2 8',
  zoom: 'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6',
  minus: 'M4 12h16',
  plus: 'M4 12h16M12 4v16',
  target: 'M9 12h6m-3-3v6M3 12a9 9 0 1 1 18 0 9 9 0 1 1-18 0',
  help: 'M9 9a3 3 0 1 1 5 2c-1 1-2 1-2 3m0 3h.01M2 12a10 10 0 1 1 20 0 10 10 0 1 1-20 0',
}
const icon = (name, size = 18) =>
  '<svg aria-hidden="true" width="' +
  size +
  '" height="' +
  size +
  '" viewBox="0 0 24 24" fill="' +
  (name === 'play' ? 'currentColor' : 'none') +
  '" stroke="currentColor" stroke-width="' +
  (name === 'pause' ? 3 : 1.65) +
  '" stroke-linecap="round" stroke-linejoin="round"><path d="' +
  glyphs[name] +
  '"/></svg>'
const screens = {
  ocean: ['Seas', 'Rogue wave laboratory', 'Can identical measurements lead to different waves?'],
  field: ['Buoys', 'Buoy replay', 'What did a five-second forecast miss?'],
  discovery: ['Lab', 'Mechanism search', 'Which experiment separates competing explanations?'],
  forecasts: ['Alerts', 'Forecast trials', 'Do the warnings transfer to new locations?'],
  control: ['Control', 'Intervention tests', 'How much risk moves somewhere else?'],
  sensors: ['Sensors', 'Sensor laboratory', 'When do measurements arrive? What do they reveal?'],
  design: ['Decide', 'Decision designer', 'What is the least we need to measure to act?'],
}
$('rail').innerHTML = Object.entries(screens)
  .map(
    ([k, [label, title]]) =>
      '<a href="#' +
      k +
      '" aria-label="' +
      title +
      '" data-label="' +
      title +
      '">' +
      icon(k, 19) +
      '<span>' +
      label +
      '</span></a>',
  )
  .join('')
$('rail').firstElementChild.setAttribute('aria-current', 'page')
$('browse').innerHTML += ' ' + icon('down', 14)
$('methods').innerHTML = icon('doc', 16) + ' Methods'
$('shortcuts').innerHTML = icon('keys')
$('export').innerHTML = icon('download', 16) + ' <span>Export</span>'
$('export').setAttribute('aria-label', 'Export experiment')
$('close').innerHTML = icon('close')
$('close').onclick = () => $('sheet').close()
$('sheet').onclick = (e) => {
  if (e.target === $('sheet') && e.clientX < $('sheet').getBoundingClientRect().left)
    $('sheet').close()
}
const openSheet = (title, body) => {
  if (playback) playback.pause()
  $('sheet-title').textContent = title
  $('sheet-body').innerHTML = body
  if (!$('sheet').open) $('sheet').showModal()
  $('sheet').scrollTop = 0
}
const sections = {
  discovery: [
    ['response', 'Recover a response'],
    ['masks', 'Test phase errors'],
  ],
  forecasts: [
    ['onsets', 'First exceedance'],
    ['coast', 'Queensland'],
    ['ireland', 'Irish deadlines'],
  ],
  control: [
    ['failure', 'When control fails'],
    ['samples', 'Between samples'],
    ['records', 'Check the recording'],
    ['repair', 'Sensor and control design'],
    ['survey', 'Wider survey'],
    ['limits', 'Timing limits'],
    ['decision', 'One-bit decision'],
  ],
  sensors: [
    ['place', 'Place gauges'],
    ['cross', 'Crossed lines'],
    ['design', 'Design an array'],
    ['limits', 'Sensor limits'],
    ['stress', 'Resolution'],
  ],
  design: [
    ['scan', 'Find a pilot sensor'],
    ['relocate', 'Wider risk'],
    ['dual', 'Two-pair correction'],
    ['drift', 'Unknown forcing'],
    ['mixed', 'Pilot mismatch'],
    ['custom', 'Import a table'],
  ],
}
function browseExperiments() {
  openSheet(
    'Experiments',
    Object.entries(screens)
      .map(
        ([k, [, title, question]]) =>
          '<a class="choice" href="#' +
          k +
          '">' +
          icon(k, 22) +
          '<div><strong>' +
          title +
          '</strong><p>' +
          question +
          '</p></div>' +
          icon('arrow') +
          '</a>' +
          (sections[k]
            ? '<div class="jump-list">' +
              sections[k]
                .map(([key, label]) => '<a href="#' + k + '/' + key + '">' + label + '</a>')
                .join('') +
              '</div>'
            : ''),
      )
      .join(''),
  )
}
$('browse').onclick = browseExperiments
$('sheet-body').addEventListener('click', (e) => {
  if (e.target.closest('a[href^="#"]')) $('sheet').close()
})
$('shortcuts').onclick = () =>
  openSheet(
    'Keyboard shortcuts',
    '<p>Press 1 to 7 to change experiments. In a replay, Space toggles playback and the arrow keys step through time. Press ? to return here or Escape to close a dialog.</p>',
  )
