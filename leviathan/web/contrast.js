'use strict'
// Deliberately separate from the all-pairs Python calculation. Units of 10⁻⁹
// keep the interactive example exact after rounding the synthetic contrasts.
const PowerResponse = (() => {
  const scale = 1e9
  function bound(n, edges, values, anchor, delta, canDrop) {
    const levels = Array.from({ length: n }, () => [Infinity, -Infinity])
    let possible = []
    const eps = Math.round(delta * scale)
    const capped = values.map((z) => Math.round(z * scale))
    function path(skip, direction) {
      const dist = Array(n).fill(Infinity)
      dist[0] = 0
      for (let rep = 0; rep < n; rep++) {
        let changed = false
        for (let k = 0; k < edges.length; k++) {
          if (k === skip) continue
          const [u, v] = edges[k],
            z = direction * capped[k]
          if (dist[u] + eps + z < dist[v]) {
            dist[v] = dist[u] + eps + z
            changed = true
          }
          if (dist[v] + eps - z < dist[u]) {
            dist[u] = dist[v] + eps - z
            changed = true
          }
        }
        if (!changed) return dist
      }
      return null
    }
    // All built-in designs remain connected when the requested edge is
    // dropped. Check reachability before using an anchor-only path solve.
    for (let k = canDrop ? 0 : -1; k < (canDrop ? edges.length : 0); k++) {
      const upper = path(k, 1),
        lower = path(k, -1)
      if (!upper || !lower) continue
      if (!upper.every(Number.isFinite)) throw Error('Comparison graph disconnected')
      possible.push(k)
      levels.forEach((span, j) => {
        span[0] = Math.min(span[0], anchor - (eps + lower[j]) / scale)
        span[1] = Math.max(span[1], anchor + (eps + upper[j]) / scale)
      })
    }
    if (!possible.length) return null
    const estimates = levels.map(([l, h]) => (l + h) / 2)
    return {
      possible,
      levels,
      estimates,
      radius: Math.max(...levels.map(([l, h]) => (h - l) / 2)),
    }
  }
  return { bound }
})()
if (typeof module !== 'undefined') module.exports = PowerResponse
