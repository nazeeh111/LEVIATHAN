'use strict'

// The policy receives a map of visible values. Keeping the unknown readings out of
// its arguments lets a researcher ask for the next sample without owning the rest.
const ArchiveReadings = ((Sampling) => {
  const size = 101
  const initial = Array.from({ length: 26 }, (_, i) => 4 * i)
  const { decimal, integer } = Sampling
  function parse(text, start = 0) {
    const whole = start === null
    if (whole) start = 0
    if (!Number.isInteger(start) || start < 0 || text.length > 5000000)
      throw Error('Use a nonnegative starting index and up to five million characters.')
    const lines = text.replace(/^\uFEFF/, '').split('\n')
    if (
      lines
        .shift()
        .split(',')
        .map((s) => s.trim().toLowerCase())
        .join(',') !== 'time_s,elevation_m'
    )
      throw Error('Use two columns, time_s,elevation_m.')
    const raw = lines.filter((x) => x.trim())
    if (whole && (raw.length < 3 || raw.length > 65537)) throw Error('Use 3 to 65,537 rows.')
    if (!whole && (raw.length < start + size || raw.length > 65537))
      throw Error('Choose 101 consecutive rows in a file of at most 65,537 rows.')
    const block = []
    for (let i = 0; i < (whole ? raw.length : size); i++) {
      const cells = raw[i + start].split(',')
      if (cells.length !== 2) throw Error('Check data row ' + (1 + i + start) + '.')
      const t = integer(cells[0]),
        z = ['', 'nan'].includes(cells[1].trim().toLowerCase()) ? null : integer(cells[1])
      if (!whole && z == null && i % 4 === 0)
        throw Error('Fill every fourth row including the first and last.')
      if (
        (i && t <= block.at(-1).t) ||
        (i >= 2 && t - block.at(-1).t !== block[1].t - block[0].t)
      )
        throw Error('Use increasing times at a constant interval.')
      block.push({ t, z })
    }
    return block
  }
  function example() {
    const rows = ['time_s,elevation_m']
    for (let i = 0; i < size; i++) {
      let z = 0
      for (const [a, period, phase] of [
        [0.52, 8, 0.3],
        [0.35, 6.7, 0],
        [0.2, 11.8, -0.1],
      ])
        z += a * Math.cos((2 * Math.PI * (i * 0.4 - 24.7)) / period + phase)
      rows.push(decimal(BigInt(i) * 400000000n) + ',' + z.toFixed(7))
    }
    return rows.join('\n') + '\n'
  }
  function spans(z) {
    const out = []
    let prev = null
    for (let i = 1; i < z.length; i++) {
      if (z[i - 1] <= 0 && z[i] > 0) {
        if (prev !== null) out.push([prev, i])
        prev = i
      }
    }
    return out
  }
  function height(visible) {
    const z = [...visible].sort(([a], [b]) => a - b).map(([, x]) => x)
    let result = null
    for (const [a, b] of spans(z)) {
      let hi = z[a],
        lo = z[a]
      for (let j = a + 1; j < b; j++) {
        if (z[j] > hi) hi = z[j]
        if (z[j] < lo) lo = z[j]
      }
      if (result === null || hi - lo > result) result = hi - lo
    }
    return result
  }
  function meanDatum(block) {
    const z = initial.reduce((s, i) => s + block[i].z, 0n)
    const v = z < 0n ? -z : z
    let q = v / 26n
    if (v % 26n > 13n || (v % 26n === 13n && q % 2n !== 0n)) q++
    return z < 0n ? -q : q
  }
  function dot(x, y, n = x.length) {
    let q = 0
    for (let i = 0; i < n; i++) q += x[i] * y[i]
    return q
  }
  // Forward substitution in the Cholesky factor of the observed covariance.
  function predict(corr, visible) {
    const ids = [...visible.keys()].sort((a, b) => a - b)
    const K = (a, b) => corr[Math.abs(a - b)] + (a === b ? 1e-6 : 0)
    const L = []
    for (const i of ids) {
      const row = []
      for (let j = 0; j < L.length; j++) row.push((K(i, ids[j]) - dot(L[j], row, j)) / L[j][j])
      const diag = K(i, i) - dot(row, row)
      if (!(diag > 0)) throw Error('Cannot resolve this covariance.')
      row.push(Math.sqrt(diag))
      L.push(row)
    }
    function whiten(fn) {
      const z = []
      for (let j = 0; j < ids.length; j++) z.push((fn(ids[j]) - dot(L[j], z, j)) / L[j][j])
      return z
    }
    const y = whiten((i) => Number(visible.get(i)) / 1e9)
    const scale = Math.max(1e-18, dot(y, y) / ids.length)
    const mu = [],
      sd = []
    for (let i = 0; i < size; i++) {
      const p = whiten((j) => K(i, j))
      mu.push(visible.has(i) ? Number(visible.get(i)) / 1e9 : dot(y, p))
      sd.push(Math.sqrt(scale * Math.max(0, K(i, i) - dot(p, p))))
    }
    return { mu, sd, ids }
  }
  // Mean positive part of a normal variable. Evaluate the small tail with
  // a continued fraction for the normal Mills ratio to avoid cancellation.
  function gain(x, s) {
    if (!(s > 0)) return Math.max(0, x)
    const t = Math.abs(x) / s,
      pdf = Math.exp(-0.5 * t * t) / Math.sqrt(2 * Math.PI)
    let tail
    if (t >= 3) {
      let r = 0
      for (let j = 64; j > 0; j--) r = j / (t + r)
      tail = (pdf * r) / (t + r)
    } else {
      let sum = t,
        term = t
      for (let j = 3; j < 91; j += 2) {
        term *= (t * t) / j
        sum += term
      }
      tail = Math.max(0, pdf - t * (0.5 - pdf * sum))
    }
    return Math.max(0, x) + s * tail
  }
  function choose(corr, visible) {
    const { mu, sd, ids } = predict(corr, visible)
    const current = Number(height(visible)) / 1e9
    let best = 0,
      index = null
    for (const [a, b] of spans(mu)) {
      const y = mu.slice(a, b)
      const known = ids.filter((i) => i >= a && i < b).map((i) => mu[i])
      const low = Math.min(0, ...known),
        high = Math.max(0, ...known)
      const min = Math.min(...y),
        max = Math.max(...y)
      const u = Math.max(high, current + Math.min(low, min))
      const v = Math.min(low, Math.max(high, max) - current)
      const weight =
        Math.max(0, max - min - current) + sd.slice(a, b).reduce((x, y) => x + y, 0) / (b - a)
      for (let i = a; i < b; i++) {
        if (visible.has(i)) continue
        const score = weight * (gain(mu[i] - u, sd[i]) + gain(v - mu[i], sd[i]))
        if (score > best) {
          best = score
          index = i
        }
      }
    }
    if (index !== null) return index
    best = -1
    for (let k = 1; k < ids.length; k++) {
      const a = ids[k - 1],
        b = ids[k]
      for (let j = a + 1; j < b; j++) {
        const d = Math.abs(mu[j] - (mu[a] + ((j - a) * (mu[b] - mu[a])) / (b - a)))
        if (d > best) {
          best = d
          index = j
        }
      }
    }
    if (index === null) throw Error('No available request.')
    return index
  }
  function replay(
    block,
    selection,
    { start = 0, center = false, budget = 0, policy = 'learned', score = false } = {},
  ) {
    if (
      !Number.isInteger(budget) ||
      budget < 0 ||
      budget > 4 ||
      !['learned', 'spline'].includes(policy)
    )
      throw Error('Choose learned or spline and up to four extra readings.')
    if (selection.chosen !== 'both') throw Error('Unrecognized sampling rule.')
    const offset = center ? meanDatum(block) : 0n
    const visible = new Map(initial.map((i) => [i, block[i].z - offset]))
    const first = height(visible)
    const out = {
      reference_m: decimal(offset),
      initial_m: first == null ? null : decimal(first),
      requests: [],
      next: null,
      status: 'complete',
    }
    if (first == null || first === 0n) out.status = 'ineligible'
    else
      for (let k = 0; k < 4; k++) {
        const j =
          policy === 'learned'
            ? choose(selection.correlation, visible)
            : Sampling.spline(
                block.map(({ t }, i) => ({ t, z: visible.get(i) })),
                [...visible.keys()].sort((a, b) => a - b),
              )
        if (!Number.isInteger(j) || visible.has(j) || j < 0 || j >= size)
          throw Error('Invalid request.')
        const request = { index: start + j, time_s: decimal(block[j].t) }
        if (k >= budget || block[j].z == null) {
          out.status = 'request'
          out.next = request
          break
        }
        visible.set(j, block[j].z - offset)
        out.requests.push({ ...request, height_m: decimal(height(visible)) })
      }
    out.used = visible.size
    const h = height(visible)
    out.height_m = h === null ? null : decimal(h)
    if (score) {
      if (block.some((p) => p.z == null)) throw Error('Scoring requires all 101 measurements.')
      const target = height(block.map((p, i) => [i, p.z - offset]))
      out.all_rows_m = target == null ? null : decimal(target)
      out.absolute_error_m =
        first == null || first === 0n || target == null
          ? null
          : decimal(h > target ? h - target : target - h)
    }
    return out
  }
  return { parse, example, replay, choose, gain }
})(typeof module === 'undefined' ? Sampling : require('./sampling.js'))
if (typeof module !== 'undefined') module.exports = ArchiveReadings
