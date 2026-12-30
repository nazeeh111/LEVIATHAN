'use strict'
const Instrument = (() => {
  const clamp = (x, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, x))
  const mean = (a) => a.reduce((s, x) => s + x, 0) / a.length
  const spread = (a) => {
    const mu = mean(a)
    return Math.sqrt(mean(a.map((x) => (x - mu) ** 2)))
  }
  const entropy = (p) => (p === 0 || p === 1 ? 0 : -p * Math.log2(p) - (1 - p) * Math.log2(1 - p))
  function necessary(rate, recall, days) {
    const falseRate = Math.min(recall, 1 / (days * 48 * (1 - rate)))
    const alerts = rate * recall + (1 - rate) * falseRate
    return {
      bits: entropy(alerts) - rate * entropy(recall) - (1 - rate) * entropy(falseRate),
      precision: (rate * recall) / alerts,
      falseRate,
      alerts,
    }
  }
  function issue(past, model) {
    if (
      past.length !== 12 ||
      past.some(
        (row) =>
          row.length !== 4 ||
          row.some((v) => !Number.isFinite(v) || v <= 0) ||
          row[0] > row[1] ||
          row[2] < 1 ||
          row[2] > 30 ||
          row[3] < 1 ||
          row[3] > 40,
      ) ||
      past[11][0] < 0.5
    )
      throw Error(
        'Use 12 valid reports. Check ordered heights, periods and the latest 0.50 m minimum.',
      )
    const terms = {}
    const series = past.map(([h, m, t, p]) => {
      const N = Math.log(1596 / t),
        A = m / h
      return {
        N,
        A,
        S: Math.log((((2 * Math.PI) / 9.81) * h) / t ** 2),
        B: Math.log(p / t),
        Z: 2 * A * A - N,
        R: (N + 0.5772156649015329) / A ** 2,
      }
    })
    for (const [key, [avg, sd]] of Object.entries(model.law.standardizers)) {
      const [op, s] = key.slice(0, -1).split('(')
      const a = series.map((item) => item[s])
      const v = {
        last: a[11],
        mean: mean(a),
        spread: spread(a),
        drift: mean(a.slice(-3)) - mean(a.slice(0, 3)),
        short: mean(a.slice(-3)),
        shock: a[11] - mean(a.slice(0, -1)),
      }[op]
      terms[key] = clamp((v - avg) / sd, -5, 5)
    }
    const [bias, gain] = model.calibration.equation
    const logit = model.law.terms.reduce(
      (s, t) => s + t.weight * t.keys.reduce((p, k) => p * terms[k], 1),
      model.law.bias,
    )
    const raw = clamp(1 / (1 + Math.exp(-logit)), 1e-8, 1 - 1e-8)
    const probability = clamp(
      1 / (1 + Math.exp(-bias - gain * Math.log(raw / (1 - raw)))),
      1e-8,
      1 - 1e-8,
    )
    return { terms, probability }
  }
  function parseTable(text) {
    const lines = text.trim().split(/\r?\n/)
    if (lines.length < 13 || lines[0].trim() !== 'time,hs_m,hmax_m,tz_s,tp_s')
      throw Error('Use the example header and at least 12 comma-separated records.')
    let prev = null,
      year = null,
      rows = []
    for (const line of lines.slice(-12)) {
      const [date, ...values] = line.split(',').map((v) => v.trim())
      if (!/^\d{4}-\d\d-\d\d[T ]\d\d:(00|30)(:00)?Z?$/.test(date))
        throw Error('Timestamps must use whole or half hours in ISO format.')
      const canonical = date.replace(' ', 'T').replace('Z', '').slice(0, 16)
      const t = Date.parse(canonical + ':00Z')
      if (!Number.isFinite(t) || new Date(t).toISOString().slice(0, 16) !== canonical)
        throw Error('Check the calendar dates in the file.')
      if ((prev !== null && t - prev !== 1800000) || (year !== null && date.slice(0, 4) !== year))
        throw Error('The last twelve reports must be consecutive, in order and in one year.')
      rows.push(values.map((v) => Number(v)))
      prev = t
      year = date.slice(0, 4)
    }
    return rows
  }
  return { issue, parseTable, necessary, entropy }
})()
if (typeof module !== 'undefined') module.exports = Instrument
