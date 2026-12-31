'use strict'

// Decisions use integers throughout. A quadratic only proposes a sample time.
const Sampling = (() => {
  const S = 1000000000n
  const max = (a, b) => (a > b ? a : b)
  const min = (a, b) => (a < b ? a : b)
  const abs = (x) => (x < 0n ? -x : x)
  const down = (a, b) => a / b - (a % b !== 0n && a < 0n !== b < 0n ? 1n : 0n)
  const ceil = (a, b) => (a + b - 1n) / b
  function integer(v) {
    const s = String(v).trim()
    if (!/^[+-]?(?:[0-9]{1,10}(?:\.[0-9]{1,9})?|\.[0-9]{1,9})$/.test(s))
      throw Error('Use a plain number with at most nine decimal places.')
    const [u, r = ''] = s.replace(/^[+-]/, '').split('.')
    return (s.startsWith('-') ? -1n : 1n) * (BigInt(u || '0') * S + BigInt(r.padEnd(9, '0')))
  }
  const decimal = (n) =>
    (n < 0n ? '-' : '') +
    String(abs(n) / S) +
    ('.' + String(abs(n) % S).padStart(9, '0')).replace(/0+$/, '').replace(/\.$/, '')
  function parse(text) {
    if (text.length > 5000000) throw Error('Use a CSV smaller than five million characters.')
    const lines = text.replace(/^\uFEFF/, '').split('\n')
    const columns = lines[0]
      .trim()
      .toLowerCase()
      .split(',')
      .map((s) => s.trim())
    if (!['time_s,elevation_m', 'time_s,elevation_m,error_m'].includes(columns.join(',')))
      throw Error('Use time_s,elevation_m with optional error_m.')
    const data = []
    for (let i = 1; i < lines.length; i++) {
      if (!lines[i].trim()) continue
      try {
        const cells = lines[i].split(',')
        if (cells.length !== columns.length) throw Error('Wrong number of columns.')
        const [t, z, error = 0n] = cells.map(integer)
        if (error < 0n) throw Error('Uncertainty must be nonnegative.')
        if (data.length && t <= data.at(-1).t) throw Error('Times must increase strictly.')
        if (data.length >= 65537) throw Error('Use at most 65,537 samples.')
        data.push({ t, z, error })
      } catch (e) {
        throw Error('Line ' + (i + 1) + '. ' + e.message)
      }
    }
    if (data.length < 2) throw Error('At least two samples are required.')
    return data
  }
  function example(record) {
    return record.elevation_nm.map((v, i) => ({
      t: (BigInt(i - 18 * record.hz) * S) / BigInt(record.hz),
      z: BigInt(v),
      error: BigInt(record.error_nm),
    }))
  }
  function csv(data) {
    return (
      'time_s,elevation_m,error_m\n' +
      data.map(({ t, z, error }) => [t, z, error].map(decimal).join(',')).join('\n') +
      '\n'
    )
  }
  function peak(a, b, k) {
    const dx = max(0n, k - abs(a - b))
    return max(a, b) + (k === 0n ? 0n : ceil(dx * dx, 4n * k))
  }
  const range = (n) => Array.from({ length: n }, (_, i) => i)
  function inconsistency(data, c, e) {
    for (const sign of [1n, -1n]) {
      const points = data.map(({ t, z, error }) => {
        const offset = c * t * t
        return [
          t,
          (sign * z - error - e) * 2n * S * S + offset,
          (sign * z + error + e) * 2n * S * S + offset,
        ]
      })
      const hull = []
      for (let j = 0; j < points.length; j++) {
        const [x, , y] = points[j]
        while (hull.length > 1) {
          const [a, , b] = points[hull.at(-2)],
            [p, , q] = points[hull.at(-1)]
          if ((q - b) * (x - p) < (y - q) * (p - a)) break
          hull.pop()
        }
        hull.push(j)
      }
      for (let i = 1; i < hull.length; i++) {
        const l = hull[i - 1],
          r = hull[i],
          [a, , b] = points[l],
          [x, , y] = points[r]
        for (let j = l + 1; j < r; j++) {
          const [p, q] = points[j]
          if (q * (x - a) > b * (x - p) + y * (p - a)) return [a, p, x].map(decimal)
        }
      }
    }
    return null
  }
  function inspectVisible(data, l, c, e) {
    const triple = inconsistency(data, c, e)
    if (triple)
      return {
        report: { status: 'inconsistent', at_s: triple[1], conflict_s: triple },
        order: [],
      }
    const result = audit(data, l, c, e)
    if (c === 0n && result.report.status !== 'inconsistent') {
      Object.assign(result.report, { status: 'below', lower_m: '0', upper_m: '0' })
      result.order = []
    }
    return result
  }

  function audit(data, limit, curve, error) {
    const n = data.length
    const lo = data.map((p) => p.z - p.error - error)
    const hi = data.map((p) => p.z + p.error + error)
    const edges = []
    for (let j = 0; j < n - 1; j++) {
      const h = data[j + 1].t - data[j].t
      const k = ceil(curve * h * h, 2n * S * S)
      const a = lo[j + 1] - hi[j] - k,
        b = hi[j + 1] - lo[j] + k
      const last = edges.at(-1)
      if (last && (a * last.h > last.b * h || b * last.h < last.a * h)) {
        return { report: { status: 'inconsistent', at_s: decimal(data[j].t) }, order: [] }
      }
      edges.push({
        a,
        b,
        h,
        up: peak(hi[j], hi[j + 1], k),
        down: -peak(-lo[j], -lo[j + 1], k),
        unclear: true,
      })
    }
    const cuts = []
    let prev = null
    for (let j = 0; j < n; j++) {
      if (lo[j] <= 0n && hi[j] >= 0n) continue
      if (prev !== null) {
        const left = edges[prev]
        const segment = edges.slice(prev, j)
        const rise = segment.every((e) => e.a > 0n)
        const fall = segment.every((e) => e.b < 0n)
        if (rise || fall || (prev + 1 === j && (left.down > 0n || left.up < 0n))) {
          segment.forEach((e) => {
            e.unclear = false
          })
          if (rise && hi[prev] < 0n && lo[j] > 0n) cuts.push([prev, j])
        }
      }
      prev = j
    }
    const choices = []
    let lower = 0n,
      upper = 0n,
      resolved = 0
    for (let q = 0; q <= cuts.length; q++) {
      const start = q === 0 ? 0 : cuts[q - 1][1]
      const stop = q < cuts.length ? cuts[q][0] : n - 1
      const segment = edges.slice(start, stop)
      const unclear = segment.some((e) => e.unclear)
      if (!unclear && (q === 0 || q === cuts.length)) continue
      const rowL = lo.slice(start, stop + 1),
        rowH = hi.slice(start, stop + 1)
      const a = rowH.reduce(max, 0n),
        b = rowL.reduce(min, 0n)
      const roof = segment.reduce((top, e) => max(e.up, top), a)
      const floor = segment.reduce((bottom, e) => min(e.down, bottom), b)
      upper = max(upper, roof - floor)
      if (!unclear) {
        resolved++
        lower = max(lower, rowL.reduce(max) - rowH.reduce(min))
      }
      if (roof - floor < limit) continue
      for (let i = start; i < stop; i++) {
        const e = edges[i]
        const gain = max(0n, max(e.up - a, b - e.down))
        if (e.unclear || gain > 0n)
          choices.push({ i, gain, width: e.h, priority: Number(e.unclear) })
      }
    }
    const status = lower >= limit ? 'reached' : upper < limit ? 'below' : 'unresolved'
    const compare = (a, b) => (a > b ? 1 : a < b ? -1 : 0)
    const order =
      status === 'unresolved'
        ? choices
            .sort(
              (a, b) =>
                b.priority - a.priority ||
                compare(b.gain, a.gain) ||
                compare(b.width, a.width) ||
                a.i - b.i,
            )
            .map((q) => q.i)
        : []
    return {
      report: {
        status,
        lower_m: decimal(lower),
        upper_m: decimal(upper),
        proved_upcrossings: cuts.length,
        complete_intervals: resolved,
        uncertain_gaps: edges.filter((e) => e.unclear).length,
      },
      order,
    }
  }
  function propose(data, order, strategy) {
    if (strategy === 'uniform' && order.length) {
      order = range(data.length - 1)
      const width = (i) => data[i + 1].t - data[i].t
      order.sort((a, b) => (width(a) > width(b) ? -1 : width(a) < width(b) ? 1 : 0))
    }
    const goals = new Map(order.map((i) => [i, down(data[i].t + data[i + 1].t, 2n)]))
    if (strategy === 'turning' && order.length) {
      const gain = new Map()
      for (let i = 1; i < data.length - 1; i++) {
        const p = data[i - 1],
          q = data[i],
          r = data[i + 1]
        const up = q.z - p.z,
          dn = r.z - q.z
        if (up * dn >= 0n) continue
        const a = q.t - p.t,
          b = r.t - q.t
        const num = b * b * up + a * a * dn,
          den = 2n * (b * up - a * dn)
        const target = q.t + down(num, den)
        const j = target < q.t ? i - 1 : i
        if (!goals.has(j) || target <= p.t || target >= r.t || target === q.t) continue
        const benefit = (num * num) / (2n * abs(den) * a * b * (a + b))
        if (benefit > (gain.get(j) || 0n)) {
          gain.set(j, benefit)
          goals.set(j, target)
        }
      }
      const value = (i) => gain.get(i) || 0n
      order.sort((a, b) => (value(a) > value(b) ? -1 : value(a) < value(b) ? 1 : 0))
    }
    return order.map((i) => [i, goals.get(i)])
  }
  function spline(data, ids) {
    // A natural spline ranks requests only. Measurements continue to use
    // the exact integer test above, even if the estimated curve is poor.
    const n = ids.length
    const m = data.length
    if (m === n) return null
    const h = ids.slice(1).map((j, i) => Number(data[j].t - data[ids[i]].t) / 1e9)
    const z = ids.map((j) => Number(data[j].z))
    const coeff = new Float64Array(n),
      diff = new Float64Array(n)
    for (let i = 1; i < n - 1; i++) {
      const a = h[i - 1],
        b = h[i]
      const den = 2 * (a + b) - a * coeff[i - 1]
      coeff[i] = b / den
      diff[i] = (6 * ((z[i + 1] - z[i]) / b - (z[i] - z[i - 1]) / a) - a * diff[i - 1]) / den
    }
    for (let i = n - 2; i > 0; i--) diff[i] -= coeff[i] * diff[i + 1]
    const fitted = new Array(m)
    let best = -1,
      fallback = null
    for (let k = 0; k < n - 1; k++) {
      const i = ids[k],
        j = ids[k + 1]
      fitted[i] = data[i].z
      for (let p = i + 1; p < j; p++) {
        const v = Number(data[p].t - data[i].t) / Number(data[j].t - data[i].t),
          u = 1 - v
        const bend =
          (((u * u * u - u) * diff[k] + (v * v * v - v) * diff[k + 1]) * h[k] * h[k]) / 6
        fitted[p] = BigInt(Math.floor(u * z[k] + v * z[k + 1] + bend + 0.5))
        const score = Math.floor(Math.abs(bend) + 0.5)
        if (score > best) {
          best = score
          fallback = p
        }
      }
    }
    fitted[m - 1] = data[m - 1].z
    const seen = new Set(ids)
    let start = null,
      largest = 0n,
      next = null
    for (let j = 1; j < m; j++) {
      if (fitted[j - 1] > 0n || fitted[j] <= 0n) continue
      if (start !== null) {
        let p = start,
          q = start,
          high = 0n,
          low = 0n
        for (let k = start; k < j; k++) {
          if (fitted[k] > fitted[p]) p = k
          if (fitted[k] < fitted[q]) q = k
          if (seen.has(k)) {
            high = max(high, fitted[k])
            low = min(low, fitted[k])
          }
        }
        const height = fitted[p] - fitted[q]
        if (height > largest) {
          largest = height
          if (seen.has(p)) next = seen.has(q) ? null : q
          else if (seen.has(q)) next = p
          else
            next =
              fitted[p] - high > low - fitted[q]
                ? p
                : fitted[p] - high < low - fitted[q]
                  ? q
                  : Math.min(p, q)
        }
      }
      start = j
    }
    return next ?? fallback
  }

  function visible(n, stride, history) {
    const ids = []
    for (let i = 0; i < n; i += stride) ids.push(i)
    if (ids.at(-1) !== n - 1) ids.push(n - 1)
    for (const r of history) if (r.added != null) ids.push(r.added)
    return ids.sort((a, b) => a - b)
  }
  function check(data, options) {
    const {
      threshold,
      curvature,
      error = '0',
      stride = 1,
      budget = 0,
      strategy = 'turning',
    } = options
    if (!['bisect', 'turning', 'uniform', 'spline'].includes(strategy))
      throw Error('Unknown strategy.')
    const l = integer(threshold),
      c = integer(curvature),
      e = integer(error)
    if (l <= 0n || min(c, e) < 0n)
      throw Error('Require a positive threshold and nonnegative curvature and error.')
    if (
      !Number.isInteger(stride) ||
      !Number.isInteger(budget) ||
      stride < 1 ||
      stride > data.length ||
      budget < 0 ||
      budget > 256
    )
      throw Error(
        'Use an integer stride from one to the sample count and a budget from 0 to 256.',
      )
    if (
      data.length < 2 ||
      data.length > 65537 ||
      data.some((p, i) => p.error < 0n || (i && p.t <= data[i - 1].t))
    )
      throw Error('Invalid samples or time order.')
    const ids = visible(data.length, stride, []),
      initial = ids.length,
      history = []
    let added = null
    while (true) {
      const seen = ids.map((i) => data[i])
      const { report, order } = inspectVisible(seen, l, c, e)
      history.push({ added, ...report })
      let gap = null,
        goal = null,
        request = null
      if (strategy === 'spline' && report.status === 'unresolved' && ids.length < data.length) {
        request = spline(data, ids)
        goal = data[request].t
        gap = ids.findIndex((i) => i > request) - 1
      } else
        for (const [i, target] of propose(seen, order, strategy)) {
          if (gap === null) {
            gap = i
            goal = target
          }
          const a = ids[i],
            b = ids[i + 1]
          if (a + 1 < b) {
            gap = i
            request = a + 1
            for (let j = a + 2; j < b; j++)
              if (abs(data[j].t - target) < abs(data[request].t - target)) request = j
            goal = data[request].t
            break
          }
        }
      if (request == null || ids.length - initial >= budget) {
        const interval = gap == null ? null : [decimal(seen[gap].t), decimal(seen[gap + 1].t)]
        return {
          schema: 'leviathan.sampling/1',
          options: {
            threshold: decimal(l),
            curvature: decimal(c),
            error: decimal(e),
            stride,
            budget,
            strategy,
          },
          source_rows: data.length,
          initial,
          used: ids.length,
          result: report,
          next_interval_s: interval,
          next_time_s:
            gap != null && goal > seen[gap].t && goal < seen[gap + 1].t ? decimal(goal) : null,
          next_index: request,
          history,
        }
      }
      ids.splice(gap + 1, 0, request)
      added = request
    }
  }
  return { parse, example, csv, integer, decimal, check, visible, spline }
})()
if (typeof module !== 'undefined') module.exports = Sampling
