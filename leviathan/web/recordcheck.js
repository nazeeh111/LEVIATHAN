'use strict'

const RecordCheck = ((archive, sampling) => {
  const { integer, decimal } = sampling
  const abs = (v) => (v < 0n ? -v : v)
  function example() {
    const lines = ['time_s,elevation_m']
    for (let i = 0; i < 1010; i++) {
      const t = 0.4 * i
      const z = Math.sin(t) + 0.4 * Math.cos(t * 0.671)
      lines.push(
        decimal(BigInt(i) * 400000000n) +
          ',' +
          (i >= 420 && i < 431 ? '' : i % 160 === 159 ? '9' : z.toFixed(7)),
      )
    }
    return lines.join('\n') + '\n'
  }
  function spacing(ends, dt) {
    if (ends.length < 3) return null
    function gcd(x, y) {
      while (y) [x, y] = [y, x % y]
      return x
    }
    let samples = 0
    for (const i of ends) samples = gcd(samples, i - ends[0])
    if (samples <= 1) return null
    return { samples, seconds: decimal(dt * BigInt(samples)), phase: ends[0] % samples }
  }
  function recurrence(z, target, dt, error) {
    const ends = [],
      closed = []
    let samples = 0,
      max = null
    for (let i = 0; i < z.length; i++) {
      if (z[i] !== target) continue
      samples++
      if (z[i + 1] !== target) {
        ends.push(i)
        if (z[i + 1] != null) closed.push(i)
      }
      for (let j = i - 1; j <= i + 1; j++) {
        if (z[j - 1] == null || z[j] == null || z[j + 1] == null) continue
        const value = abs(z[j - 1] - 2n * z[j] + z[j + 1]) - 4n * error
        if (max === null) max = 0n
        if (value > max) max = value
      }
    }
    return {
      samples,
      runs: ends.length,
      censored: ends.length - closed.length,
      first_ends: ends.slice(0, 16),
      spacing: spacing(ends, dt),
      closed_spacing: spacing(closed, dt),
      touching_hits: 0,
      required_acceleration_m_s2:
        max === null ? null : decimal((max * 1000000000000000000n) / (dt * dt)),
    }
  }
  function mean(total, n) {
    const z = abs(total),
      d = BigInt(n),
      r = z % d
    let q = z / d
    if (2n * r > d || (2n * r === d && q % 2n !== 0n)) q++
    return decimal(total < 0n ? -q : q)
  }
  function reversal(items) {
    let n = items.reduce((sum, x) => sum + x, 0n)
    if (!n) return null
    const sign = n > 0n ? 1n : -1n
    n = abs(n)
    const sorted = items.map((x) => x * sign).sort((x, y) => (x > y ? -1 : x < y ? 1 : 0))
    for (let i = 0; i < sorted.length; i++) {
      n -= sorted[i]
      if (n < 0n) return i + 1
    }
    return null
  }
  function summarize(rows) {
    const n = rows.length
    if (!n) return { blocks: 0 }
    let learned = 0n,
      spline = 0n
    const groups = new Map(),
      delta = []
    for (const [index, a, b] of rows) {
      const g = Math.floor(index / 25)
      groups.set(g, (groups.get(g) || 0n) + a - b)
      learned += a
      spline += b
      delta.push(a - b)
    }
    return {
      blocks: n,
      groups: groups.size,
      learned_m: mean(learned, n),
      spline_m: mean(spline, n),
      difference_m: mean(learned - spline, n),
      winner: learned === spline ? 'tie' : learned < spline ? 'learned' : 'spline',
      reverse_blocks: reversal(delta),
      reverse_groups: reversal([...groups.values()]),
    }
  }
  async function compare(block, levels, selection, progress) {
    const all = [],
      without_high = [],
      without_low = []
    const skipped = { missing: 0, no_initial_wave: 0 }
    const n = Math.floor(block.length / 101)
    for (let i = 0; i < n; i++) {
      if (progress && i % 20 === 0) await progress(i, n)
      const slice = block.slice(i * 101, (i + 1) * 101)
      if (slice.some((p) => p.z === null)) {
        skipped.missing++
        continue
      }
      const run = (policy) => archive.replay(slice, selection, { policy, budget: 4, score: true })
      const learned = run('learned')
      if (learned.status === 'ineligible') {
        skipped.no_initial_wave++
        continue
      }
      const spline = run('spline')
      const row = [i, integer(learned.absolute_error_m), integer(spline.absolute_error_m)]
      all.push(row)
      if (!slice.some((p) => p.z === levels.high)) without_high.push(row)
      if (!slice.some((p) => p.z === levels.low)) without_low.push(row)
    }
    return {
      skipped,
      tail: block.length % 101,
      all: summarize(all),
      without_high: summarize(without_high),
      without_low: summarize(without_low),
    }
  }
  async function diagnose(text, { threshold, error = '0', selection = null, progress = null }) {
    const block = archive.parse(text, null)
    const dt = block[1].t - block[0].t
    const limit = integer(threshold),
      e = integer(error)
    if (limit <= 0n || e < 0n)
      throw Error('Use a positive threshold and a nonnegative error allowance.')
    const z = block.map((p) => p.z)
    let high = null,
      low = null,
      missing = 0
    for (const x of z) {
      if (x === null) {
        missing++
        continue
      }
      if (high === null || x > high) high = x
      if (low === null || x < low) low = x
    }
    if (low === high) throw Error('At least two different measurements are required.')
    const out = {
      schema: 'leviathan.diagnose/1',
      rows: z.length,
      missing,
      interval_s: decimal(dt),
      threshold_m: decimal(limit),
      error_m: decimal(e),
      waves: 0,
      hits: 0,
      high: recurrence(z, high, dt, e),
      low: recurrence(z, low, dt, e),
    }
    let start = null
    for (let i = 1; i < z.length; i++) {
      if (z[i - 1] === null || z[i] === null) start = null
      else if (z[i - 1] <= 0n && z[i] > 0n) {
        if (start !== null) {
          out.waves++
          let hi = z[start],
            lo = z[start]
          for (let j = start + 1; j < i; j++) {
            if (z[j] > hi) hi = z[j]
            if (z[j] < lo) lo = z[j]
          }
          if (hi - lo >= limit) {
            out.hits++
            if (hi === high) out.high.touching_hits++
            if (lo === low) out.low.touching_hits++
          }
        }
        start = i
      }
    }
    if (selection) out.comparison = await compare(block, { high, low }, selection, progress)
    return out
  }
  return { diagnose, example, summarize }
})(
  typeof module === 'undefined' ? ArchiveReadings : require('./archive.js'),
  typeof module === 'undefined' ? Sampling : require('./sampling.js'),
)
if (typeof module !== 'undefined') module.exports = RecordCheck
