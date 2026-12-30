'use strict'
// An independent browser experiment. The search gets intensity frames only.
const Lab = (() => {
  const n = 256,
    dx = 40 / n,
    dt = 0.0125
  const seq = (len, fn) => Array.from({ length: len }, (_, i) => fn(i))
  const grid = seq(n, (i) => (i - n / 2) * dx)
  const dot = (a, b) => a.reduce((x, v, i) => x + v * b[i], 0)
  const terms = []
  for (let p = 1; p <= 5; p++)
    for (let d of [0, 2, 4, 6]) for (let q = 1; q <= 4; q++) terms.push({ p, d, q })
  function fft(re, im, back = false) {
    for (let i = 1, j = 0; i < n; i++) {
      let m = n >> 1
      while (j & m) {
        j ^= m
        m >>= 1
      }
      j ^= m
      if (i < j) {
        ;[re[i], re[j]] = [re[j], re[i]]
        ;[im[i], im[j]] = [im[j], im[i]]
      }
    }
    for (let stride = 2; stride <= n; stride *= 2) {
      const angle = ((back ? 2 : -2) * Math.PI) / stride,
        C = Math.cos(angle),
        S = Math.sin(angle)
      for (let off = 0; off < n; off += stride) {
        let a = 1,
          b = 0
        for (let j = 0; j < stride / 2; j++) {
          const k = off + j,
            l = k + stride / 2,
            u = a * re[l] - b * im[l],
            v = b * re[l] + a * im[l]
          re[l] = re[k] - u
          im[l] = im[k] - v
          re[k] += u
          im[k] += v
          const z = a * C - b * S
          b = a * S + b * C
          a = z
        }
      }
    }
    if (back)
      for (let i = 0; i < n; i++) {
        re[i] /= n
        im[i] /= n
      }
  }
  function rotate(re, im, i, theta) {
    const a = Math.cos(theta),
      b = Math.sin(theta),
      x = re[i]
    re[i] = a * x - b * im[i]
    im[i] = b * x + a * im[i]
  }
  function runTank(challenge, lambda, width, defect) {
    const profile = grid.map(
      (x) =>
        Math.sqrt(lambda) *
        (Math.exp(-0.5 * (x / width) ** 2) + 0.35 * Math.exp(-0.5 * ((x - 2.4) / 1.45) ** 2)),
    )
    const arg = grid.map((x) => 0.25 * Math.cos(x) + defect * Math.cos(x * 1.5))
    const re = profile.map((h, i) => h * Math.cos(arg[i])),
      im = profile.map((h, i) => h * Math.sin(arg[i]))
    const chain = challenge === 'springs'
    const coeff = challenge === 'defocus' ? -1 : challenge === 'linear' ? 0 : 1
    const fifth = challenge === 'quintic' ? -0.22 : 0
    const parts = chain ? 24 : 12,
      h = dt / parts
    function force(i) {
      return (
        (0.16 * (re[(i + n - 1) % n] + re[(i + 1) % n] - 2 * re[i])) / (dx * dx) -
        re[i] -
        0.38 * re[i] ** 3
      )
    }
    function nonlinear(seconds) {
      for (let i = 0; i < n; i++) {
        const rho = re[i] ** 2 + im[i] ** 2
        rotate(re, im, i, seconds * (coeff * rho + fifth * rho * rho))
      }
    }
    const frames = []
    for (let frame = 0; frame <= 4; frame++) {
      frames.push(re.map((x, i) => x * x + (chain ? 0 : im[i] * im[i])))
      if (frame === 4) break
      for (let step = 0; step < parts; step++) {
        if (chain) {
          for (let i = 0; i < n; i++) im[i] += h * 0.5 * force(i)
          for (let i = 0; i < n; i++) re[i] += h * im[i]
          for (let i = 0; i < n; i++) im[i] += h * 0.5 * force(i)
        } else {
          nonlinear(h / 2)
          fft(re, im)
          for (let i = 0; i < n; i++) {
            const k = ((i < n / 2 ? i : i - n) * 2 * Math.PI) / 40
            rotate(re, im, i, -0.5 * h * k * k)
          }
          fft(re, im, true)
          nonlinear(h / 2)
        }
      }
    }
    return frames
  }
  function sample(center, scale) {
    const u = grid.map((x) => (x - center) / scale)
    const g = u.map((z) => Math.exp(-0.5 * z * z)),
      total = g.reduce((a, b) => a + b)
    const weights = {}
    for (let order of [0, 2, 4, 6]) {
      weights[order] = u.map((v, i) => {
        const a = v * v,
          m = { 0: 1, 2: a - 1, 4: a * a - 6 * a + 3, 6: a ** 3 - 15 * a * a + 45 * a - 15 }
        return (g[i] * m[order]) / (total * scale ** order)
      })
    }
    return { center, scale, weights }
  }
  const windows = seq(21, (i) => i * 0.5 - 5).flatMap((center) => [
    sample(center, 0.65),
    sample(center, 1.6),
  ])
  function experiment(type, levels, width, defect) {
    const [lo, hi] = levels
    const a = runTank(type, lo, width, 0),
      b = runTank(type, hi, width, defect)
    const stencil = [35, -104, 114, -56, 11]
    const response = seq(
      n,
      (i) =>
        dot(
          stencil,
          seq(5, (k) => b[k][i] / hi - a[k][i] / lo),
        ) /
        (12 * dt * dt * (hi - lo)),
    )
    const density = seq(n, (i) => (b[0][i] / hi + a[0][i] / lo) / 2)
    const features = []
    for (let p = 1; p <= 5; p++) {
      const input = density.map((v) => v ** p)
      for (const d of [0, 2, 4, 6]) {
        const signal = windows.map((w) => dot(w.weights[d], input))
        for (let q = 1; q <= 4; q++)
          features.push(signal.map((v) => (v * (hi ** q - lo ** q)) / (hi - lo)))
      }
    }
    return { y: windows.map((w) => dot(w.weights[0], response)), X: features, density }
  }
  function fit(X, y) {
    const total = dot(y, y)
    if (total < 1e-13) return { selected: [], error: null, ties: 0 }
    const scale = X.map((x) => dot(x, x)),
      cross = X.map((x) => dot(x, y))
    const cost = scale.map((v, i) => Math.max(0, 1 - cross[i] ** 2 / (v * total)))
    const min = Math.min(...cost),
      a = cost.indexOf(min)
    const ties = cost.filter((v) => Math.sqrt(v) < Math.sqrt(min) + 0.003).length
    let selected = [{ index: a, weight: cross[a] / scale[a] }],
      best = min
    if (best > 0.003 ** 2) {
      for (let i = 0; i < X.length; i++)
        for (let j = i + 1; j < X.length; j++) {
          const xy = dot(X[i], X[j]),
            det = scale[i] * scale[j] - xy * xy
          if (det < 1e-8 * scale[i] * scale[j]) continue
          const p = (cross[i] * scale[j] - cross[j] * xy) / det,
            q = (cross[j] * scale[i] - cross[i] * xy) / det
          const error = Math.max(0, 1 - (cross[i] * p + cross[j] * q) / total)
          if (error < best) {
            best = error
            selected = [
              { index: i, weight: p },
              { index: j, weight: q },
            ]
          }
        }
    }
    return { selected, error: Math.sqrt(best), ties }
  }
  function run(type, width, defect) {
    const first = experiment(type, [0.5, 1.5], width, defect)
    const second = experiment(type, [1, 2.2], width, defect)
    const blind = experiment(type, [0.63, 1.26], width * 0.78, defect)
    const law = fit(
      first.X.map((v, i) => v.concat(second.X[i])),
      first.y.concat(second.y),
    )
    const predicted = blind.y.map((_, i) =>
      law.selected.reduce((a, t) => a + t.weight * blind.X[t.index][i], 0),
    )
    const residual = predicted.map((x, i) => x - blind.y[i])
    return {
      law,
      firstTies: fit(first.X, first.y).ties,
      truth: blind.y,
      centers: windows.map((w) => w.center),
      predicted,
      error:
        dot(blind.y, blind.y) < 1e-13
          ? null
          : Math.sqrt(dot(residual, residual) / dot(blind.y, blind.y)),
      rms: Math.sqrt(dot(residual, residual) / residual.length),
    }
  }
  return { run, terms, fft }
})()
if (typeof module !== 'undefined') module.exports = Lab
