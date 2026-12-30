'use strict'
// Linear response of the 13 × 13 observation patch. Cache the frequencies
// separately so edits to individual launch delays need no fresh spatial fit.
const LaunchModel = (() => {
  function prepare(sea, patch, ocean) {
    const times = Array.from({ length: 289 }, (_, i) => -18 + i / 8)
    const n = sea.kx.length
    const north = patch.map((dy) =>
      sea.ky.map(
        (ky, k) => 2 * sea.amplitude[k] * Math.cos(ky * (sea.target + dy) - sea.split[k]),
      ),
    )
    const east = patch.map((x) =>
      times.map((t) => {
        const row = new Float64Array(n * 2)
        for (let k = 0; k < n; k++) {
          const phase = sea.kx[k] * x - sea.omega[k] * t + sea.phase[k]
          row[2 * k] = Math.cos(phase)
          row[2 * k + 1] = -Math.sin(phase)
        }
        return row
      }),
    )
    return (delays) => {
      if (delays.length !== n || !delays.every((d) => Number.isFinite(d) && Math.abs(d) <= 0.25))
        throw Error('Out-of-range launch')
      const c = delays.map((d, i) => Math.cos(sea.omega[i] * d)),
        s = delays.map((d, i) => Math.sin(sea.omega[i] * d))
      const trace = []
      let worst = 0,
        where = null
      for (const [j, section] of east.entries()) {
        const part = new Float64Array(times.length * n)
        for (let m = 0; m < times.length; m++) {
          const row = section[m]
          for (let k = 0; k < n; k++) part[m * n + k] = row[2 * k] * c[k] + row[2 * k + 1] * s[k]
        }
        for (const [i, f] of north.entries()) {
          let lo = Infinity,
            hi = -Infinity
          for (let m = 0; m < times.length; m++) {
            let level = 0
            for (let k = 0; k < n; k++) level += part[m * n + k] * f[k]
            if (!patch[i] && !patch[j]) trace.push([times[m], level])
            if (level > hi) hi = level
            if (level < lo) lo = level
          }
          if (hi - lo > worst) {
            worst = hi - lo
            where = [patch[j], patch[i] + sea.target]
          }
        }
      }
      return { worst, where, trace, wave: ocean.largest(trace).height }
    }
  }
  return { prepare }
})()
if (typeof module !== 'undefined') module.exports = LaunchModel
