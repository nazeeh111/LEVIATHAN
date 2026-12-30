'use strict'
// True directional gravity waves, in SI units. No time-morphed image or mesh asset.
const Ocean = (() => {
  const PI = Math.PI
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v))
  const smooth = (t) => {
    const x = clamp(t)
    return x * x * (3 - 2 * x)
  }
  function signsFor(sea, mask) {
    return sea.group.map((i) => 1 - 2 * ((mask >> i) & 1))
  }
  function elevation(sea, signs, x, y, t, delays = null) {
    let value = 0
    for (let i = 0; i < sea.kx.length; i++) {
      const phase = sea.kx[i] * x - sea.omega[i] * (t - (delays ? delays[i] : 0)) + sea.phase[i]
      value +=
        2 * sea.amplitude[i] * Math.cos(phase) * Math.cos(sea.ky[i] * y - signs[i] * sea.split[i])
    }
    return value
  }
  function trace(sea, signs, x, y, from, to, step = 0.125, delays = null) {
    const points = []
    for (let i = 0; i <= Math.round((to - from) / step); i++) {
      const t = from + step * i
      points.push([t, elevation(sea, signs, x, y, t, delays)])
    }
    return points
  }
  function largest(points) {
    let previous = null,
      hi = -Infinity,
      lo = Infinity,
      best = { height: 0, crest: 0, trough: 0, begin: 0, end: 0 }
    let start, crestAt, troughAt
    for (const [t, h] of points) {
      if (previous !== null && previous <= 0 && h > 0) {
        if (start !== undefined && hi - lo > best.height) {
          best = {
            height: hi - lo,
            crest: hi,
            trough: lo,
            begin: start,
            end: t,
            crestAt,
            troughAt,
          }
        }
        hi = -Infinity
        lo = Infinity
        start = t
      }
      if (h > hi) {
        hi = h
        crestAt = t
      }
      if (h < lo) {
        lo = h
        troughAt = t
      }
      previous = h
    }
    return best
  }
  // A separable plane-wave sum on a camera-aligned horizontal grid. Each
  // moving patch is projected onto the screen, including occlusion by crests.
  function scene(sea, signs, w, h, options = {}) {
    const {
      fast = false,
      yaw = -0.52,
      pitch = 0.53,
      exaggeration = 10,
      zoom = 1,
      plan = false,
      delays = null,
      centerY = 24,
    } = options
    const c = Math.cos(yaw),
      s = Math.sin(yaw)
    const cp = plan ? 0 : Math.cos(pitch),
      sp = plan ? 1 : Math.sin(pitch)
    const scale = zoom * Math.max(w / 454, h / 310)
    const du = w / scale,
      dv = (h / scale + 140 * cp) / sp
    const nu = Math.min(400, Math.max(95, Math.ceil(du / (fast ? 3.5 : 1.35))))
    const nv = Math.min(420, Math.max(98, Math.ceil(dv / (fast ? 3.4 : 1.45))))
    const stride = nu + 1,
      dz = exaggeration
    const z = new Float32Array((nv + 1) * stride)
    const modes = []
    for (let i = 0; i < sea.kx.length; i++) {
      for (const side of [1, -1]) {
        const ku = sea.kx[i] * c - side * sea.ky[i] * s,
          kv = sea.kx[i] * s + side * sea.ky[i] * c
        const alpha =
          sea.phase[i] +
          side * (sea.ky[i] * centerY - signs[i] * sea.split[i]) +
          sea.omega[i] * (delays ? delays[i] : 0)
        const cosine = new Float32Array(stride),
          sine = new Float32Array(stride)
        for (let j = 0; j < stride; j++) {
          const angle = ku * du * (j / nu - 0.5)
          cosine[j] = sea.amplitude[i] * Math.cos(angle)
          sine[j] = sea.amplitude[i] * Math.sin(angle)
        }
        modes.push({ alpha, omega: sea.omega[i], kv, cosine, sine })
      }
    }
    const data = new Uint8ClampedArray(w * h * 4)
    const colors = new Uint8ClampedArray(256 * 3)
    // The brighter curves are reference-grid lines. Texture never changes the elevation.
    const stops = [
      [0, 8, 13, 19],
      [0.18, 12, 27, 35],
      [0.35, 14, 53, 65],
      [0.53, 24, 97, 109],
      [0.66, 57, 155, 158],
      [0.8, 126, 208, 199],
      [0.93, 202, 243, 232],
      [1, 244, 255, 249],
    ]
    for (let i = 0; i < 256; i++) {
      let j = 1
      while (i / 255 > stops[j][0]) j++
      let a = stops[j - 1],
        b = stops[j],
        q = (i / 255 - a[0]) / (b[0] - a[0])
      for (let l = 0; l < 3; l++) colors[3 * i + l] = a[1 + l] * (1 - q) + b[1 + l] * q
    }
    const project = (x, y, level) => [
      w * 0.5 + scale * (c * x - s * (y - centerY)),
      h * 0.5 + scale * ((s * x + c * (y - centerY)) * sp - level * cp * dz),
    ]
    function frame(t) {
      z.fill(0)
      for (const m of modes) {
        for (let j = 0; j <= nv; j++) {
          const angle = m.kv * dv * (j / nv - 0.5) + m.alpha - m.omega * t
          let q = Math.cos(angle),
            r = Math.sin(angle),
            o = j * stride
          for (let i = 0; i <= nu; i++) z[o + i] += q * m.cosine[i] - r * m.sine[i]
        }
      }
      for (let col = 0; col < w; col++) {
        let u = (col + 0.5 - w / 2) / scale,
          fu = ((col + 0.5) / w) * nu,
          ix = fu | 0,
          q = fu - ix
        let inv = 1 - q,
          prevHeight = 0,
          prior = 0,
          lineTop = h,
          prevColor = 0,
          oldV = 0
        for (let j = nv; j >= 0; j--) {
          const o = j * stride + ix,
            height = z[o] * inv + z[o + 1] * q,
            v = dv * (j / nv - 0.5)
          const py = h / 2 + scale * (v * sp - height * cp * dz)
          const sx = (((z[o + 1] - z[o]) * nu) / du) * dz
          const sy = j === nv ? 0 : (((prevHeight - height) * nv) / dv) * dz
          const len = 1 / Math.sqrt(1 + sx * sx + sy * sy)
          const light = (sx * 0.56 - sy * 0.38 + 0.72) * len
          const rim = clamp((sy * cp - sp) * len + 1)
          const spec0 = Math.max(0, (0.37 * sx - 0.62 * sy + 0.69) * len),
            cube = spec0 * spec0 * spec0,
            spec = cube * cube * cube * cube
          const heightTone = clamp(0.42 + height * 0.135)
          const tint = plan
            ? 0.47 + 0.14 * height
            : 0.04 + heightTone * 0.7 + 0.15 * light + 0.18 * spec + 0.055 * rim
          if (j < nv && py < lineTop && py < prior) {
            const a = Math.max(0, Math.ceil(py - 0.5)),
              b = Math.min(lineTop, Math.ceil(prior - 0.5))
            const invSpan = 1 / Math.max(0.001, prior - py)
            for (let y = a; y < b; y++) {
              const f = (y + 0.5 - py) * invSpan,
                vv = v + f * (oldV - v)
              const worldX = c * u + s * vv,
                worldY = -s * u + c * vv + centerY
              let L = tint + (prevColor - tint) * f
              const zz = height + f * (prevHeight - height)
              const yn = worldY / 4,
                xn = worldX / 6
              const cross = Math.abs(yn - Math.round(yn)) * 4,
                along = Math.abs(xn - Math.round(xn)) * 6
              const line1 = clamp(1.12 - cross * scale * (0.75 + 0.35 * Math.abs(sy)))
              const line2 = clamp(0.96 - along * scale)
              const major = clamp(1.1 - Math.abs(zz * 2 - Math.round(zz * 2)) * 6)
              const taper = plan ? 1 : 0.8 + 0.2 * smooth((y / h) * 5)
              let grid = plan
                ? 0.17 * major
                : (line1 * 0.19 + line2 * 0.095) * (0.56 + 0.44 * heightTone)
              L = clamp((L + grid - 0.035) * taper)
              const at = 3 * Math.round(L * 255),
                rgba = (y * w + col) * 4
              data[rgba] = colors[at]
              data[rgba + 1] = colors[at + 1]
              data[rgba + 2] = colors[at + 2]
              data[rgba + 3] = 255
            }
            lineTop = Math.min(lineTop, a)
          }
          prevColor = tint
          prevHeight = height
          prior = py
          oldV = v
          if (lineTop <= 0) break
        }
      }
      return data
    }
    return { frame, project, scale, w, h }
  }
  return { clamp, signsFor, elevation, trace, largest, scene }
})()
if (typeof module !== 'undefined') module.exports = Ocean
