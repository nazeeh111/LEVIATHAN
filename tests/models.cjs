const { readFileSync } = require('node:fs')
const { join } = require('node:path')
const assert = require('node:assert/strict')
const root = join(__dirname, '..', 'leviathan', 'web')
const seaLib = require(join(root, 'sea.js')),
  lab = require(join(root, 'lab.js')),
  tool = require(join(root, 'instrument.js')),
  plot = require(join(root, 'plot.js'))
const study = JSON.parse(
  readFileSync(join(root, 'evidence.js'), 'utf8').slice('const Study = '.length, -2),
).results
const close = (x, y, tol = 1e-9) => assert.ok(Math.abs(x - y) < tol, x + ' differs from ' + y)
const { sea } = study.twins
for (const [name, k] of [
  ['a', 0],
  ['b', 1023],
]) {
  const signs = seaLib.signsFor(sea, k)
  const trace = seaLib.trace(sea, signs, 0, 72, -18, 18)
  const result = seaLib.largest(trace)
  close(result.height, study.twins[name].height)
  const line = seaLib.trace(sea, signs, -96, 0, -20, 12)
  const frame = plot.frame(320, 162, [{ points: line }], { x: [-20, 12] })
  assert.ok(!/NaN|Infinity/.test(frame.drawing))
}
for (let i = 0; i < 1024; i += 13) {
  const signs = seaLib.signsFor(sea, i)
  const trace = seaLib.trace(sea, signs, 0, 72, -18, 18)
  close(seaLib.largest(trace).height / sea.hs, study.twins.catalogue.ratios[i])
}
for (const name of ['primary', 'three', 'six', 'strict', 'absolute']) {
  const trial = study[name]
  for (const test of Object.values(trial.tests)) {
    const replay = test.replay
    close(tool.issue(replay.past, trial.model).probability, replay.p.equation, 1e-8)
  }
}
for (const mode of ['cubic', 'defocus', 'linear', 'quintic', 'springs']) {
  const r = lab.run(mode, 1.6, 0)
  if (mode === 'linear') {
    assert.equal(r.law.selected.length, 0)
    continue
  }
  assert.ok(r.error < 0.001)
  if (mode === 'cubic') {
    assert.equal(r.firstTies, 4)
    close(r.law.selected[0].weight, -0.5, 1e-5)
  }
  if (mode === 'defocus') close(r.law.selected[0].weight, 0.5, 1e-5)
  if (mode === 'quintic') {
    assert.equal(r.law.selected.length, 2)
    close(r.law.selected[1].weight, (2 * 0.22) / 3, 1e-4)
  }
}
const simulator = require(join(root, 'program.js')).prepare(sea, study.launch.patch_m, seaLib)
for (const [name, commands] of Object.entries(study.launch.commands)) {
  const result = simulator(commands)
  const signs = seaLib.signsFor(sea, 0)
  const match = seaLib.trace(sea, signs, 0, 72, -18, 18, 0.125, commands)
  for (let j = 0; j < match.length; j++) close(match[j][1], result.trace[j][1])
  const [x, y] = result.where
  const heights = seaLib.trace(sea, signs, x, y, -18, 18, 0.125, commands).map((v) => v[1])
  close(Math.max(...heights) - Math.min(...heights), result.worst)
  if (name === 'original') assert.ok(result.worst > 9)
  else assert.ok(result.worst < 8)
}
assert.throws(() => simulator(Array(48).fill(0.251)), /Out-of-range/)
const recovered = require(join(root, 'contrast.js'))
const medium = JSON.parse(
  readFileSync(join(root, 'evidence.js'), 'utf8').slice('const Study = '.length, -2),
).checks.medium
for (const law of Object.values(medium.laws)) {
  for (const test of Object.values(law.scores)) {
    const r = recovered.bound(
      21,
      medium.edges,
      test.contrasts,
      law.anchor,
      medium.tolerance,
      true,
    )
    close(r.radius, test.maximum_radius, 1e-8)
    r.levels.forEach(([low, high], i) => {
      close(low, test.lower[i], 1e-8)
      close(high, test.upper[i], 1e-8)
    })
  }
  for (const [k, edge] of medium.edges.entries()) {
    const bad = law.scores.bounded.contrasts.slice()
    bad[k] += 0.23
    const result = recovered.bound(21, medium.edges, bad, law.anchor, 0.003, true)
    assert.deepEqual(result.possible, [k], edge.toString())
    assert.equal(recovered.bound(21, medium.edges, bad, law.anchor, 0.003, false), null)
  }
}
const phaseMasks = require(join(root, 'masks.js'))
const phaseData = JSON.parse(
  readFileSync(join(root, 'evidence.js'), 'utf8').slice('const Study = '.length, -2),
).checks.masks
for (const challenge of Object.values(phaseData.challenges)) {
  for (const row of challenge.tests) {
    row.measurements.forEach((v, i) =>
      close(phaseMasks.recover(phaseData.selection.chosen.masks, v), row.recovered[i], 1e-11),
    )
  }
}
assert.throws(
  () =>
    phaseMasks.recover(
      [
        [1, 0, 0],
        [0, 1, 0],
        [0, 0.5, 0],
      ],
      [1, 2, 3, 4],
    ),
  /ambiguous/,
)
const gate = require(join(root, 'decisionview.js'))
const checks = JSON.parse(
  readFileSync(join(root, 'evidence.js'), 'utf8').slice('const Study = '.length, -2),
).checks
for (const [k, rule] of Object.entries(checks.schedules.rules)) {
  const rows = checks.policy.pilots[k].linear
  const radius = Number(rule.uncertainty_m)
  let total = 0,
    largest = 0
  rows.readings.forEach((v, i) => {
    const [x, y, t] = rule.pilot
    close(v, seaLib.elevation(sea, seaLib.signsFor(sea, i), x, y, t))
    const possible = gate.attainable(v, radius, rule)
    for (const delta of [-radius, -0.001, 0, 0.001, radius])
      assert.ok(possible.includes(gate.command(v + delta, rule)))
    for (const action of possible) {
      const peak = checks.policy.sampled[action][i]
      largest = Math.max(largest, peak)
      total++
    }
  })
  assert.equal(total, checks.decision.rules[k].checks)
  assert.ok(largest <= Number(checks.decision.rules[k].grid_upper_m))
}
const sky = tool.necessary(0.05, 0.5, 7)
assert.ok(sky.bits > 0 && sky.precision > 0.89)
const surface = seaLib.scene(sea, seaLib.signsFor(sea, 0), 450, 250)
const pix = surface.frame(0).slice(),
  later = surface.frame(3)
assert.notDeepEqual(pix, later)
for (let i = 3; i < pix.length; i += 4) assert.equal(pix[i], 255)
console.log(
  'Waveforms, 79 hidden worlds, 15 synthetic examples with fitted equations, five media, probability and frame checks passed.',
)

const atlas = require(join(root, 'atlas.js'))
const landscape = atlas.calculate(sea, checks.menus)
assert.deepEqual(atlas.point(landscape.best), [336, 408])
close(landscape.radius[landscape.best], checks.pilot_search.studies.tank.initial.radius)
assert.equal(atlas.colors(landscape.binary, 0.55).hits.length, 1)
assert.equal(atlas.colors(landscape.radius, 0.55).hits.length, 13)
assert.equal(atlas.colors(landscape.radius, 0.39).hits.length, 99)
for (const i of [0, 1, 381, 10548, 62374, landscape.sign, atlas.index(333, 402)]) {
  const [x, y] = atlas.point(i)
  const level = (w) => seaLib.elevation(sea, seaLib.signsFor(sea, w), x, y, -75)
  const a = landscape.onlyA.map(level),
    b = landscape.onlyB.map(level)
  close(landscape.binary[i], Math.min(Math.min(...a), -Math.max(...b)))
  close(landscape.radius[i], Math.min(...a.flatMap((v) => b.map((u) => Math.abs(u - v) / 2))))
}
for (let k = 0; k < checks.sign.levels_um.length; k++) {
  const data = checks.sign.levels_um[k],
    x = seaLib.elevation(sea, seaLib.signsFor(sea, k), 336, 408, -75)
  assert.ok(data[0] <= 1e6 * x && 1e6 * x <= data[1])
}
const survey = require(join(root, 'survey.js'))
for (const r of checks.survey.pairs) {
  const gauge = survey.compare(r.before.height.flat(), r.after.height.flat(), 8)
  for (const name of ['added', 'retained', 'removed']) assert.equal(gauge[name], r.summary[name])
  close(gauge.gain, r.summary.largest_increase)
  close(gauge.drop, r.summary.largest_decrease)
  assert.deepEqual(survey.loc(gauge.peak), r.after.location)
}
console.log('Independent probe search, exact startup intervals and matched wider surveys passed.')
