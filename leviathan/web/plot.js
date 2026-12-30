'use strict'
const Plot = (() => {
  const palette = ['#7ce6d7', '#f0f1f2', '#979ca5']
  function label(value, digits) {
    return Number(value.toFixed(digits)).toLocaleString('en-US', {
      maximumFractionDigits: digits,
    })
  }
  function step(range, minimum) {
    let step = 10 ** Math.floor(Math.log10(range / minimum))
    for (const multiple of [1, 2, 2.5, 5, 10])
      if (step * multiple >= range / minimum) return step * multiple
    return step * 10
  }
  function ticks(low, high, spacing) {
    const values = []
    if (!Number.isFinite(spacing) || spacing <= 0) return values
    for (
      let i = Math.ceil(low / spacing - 1e-9);
      i <= high / spacing + 1e-8 && values.length < 40;
      i++
    )
      values.push(i * spacing)
    return values
  }
  function frame(width, height, series, options = {}) {
    const small = width < 460
    const left = options.left ?? (small ? 34 : 41),
      right = width - 12,
      top = 13,
      bottom = height - 27
    const values = series
      .flatMap((s) => s.points)
      .filter(([t, v]) => Number.isFinite(t) && Number.isFinite(v))
    if (!values.length) return { drawing: '<p class="empty">No observations in this window.</p>' }
    const time = values.map((p) => p[0]),
      heights = values.map((p) => p[1])
    const [start, end] = options.x ?? [Math.min(...time), Math.max(...time)]
    const max = Math.max(0.00001, ...heights.map(Math.abs))
    const unit = options.positive ? step(max * 1.025, 4) : step(max * 1.025, 2)
    const m = unit * Math.ceil((max * 1.025) / unit),
      [low, high] = options.y ?? [options.positive ? 0 : -m, m]
    const x = (t) => left + ((right - left) * (t - start)) / (end - start)
    const y = (v) => bottom - ((v - low) / (high - low)) * (bottom - top)
    const dataTicks = options.yTicks ?? ticks(low, high, options.dy ?? (high - low) / 4)
    const timeTicks =
      options.xTicks ?? ticks(start, end, options.dx ?? step(end - start, small ? 4 : 7))
    const lines = []
    for (const h of dataTicks) {
      const py = y(h).toFixed(1)
      lines.push(
        '<path stroke="' +
          (h === 0 ? '#4b4b51' : '#303139') +
          '" d="M' +
          left +
          ' ' +
          py +
          'H' +
          right +
          '"/>',
      )
      lines.push(
        '<text x="' +
          (left - 8) +
          '" y="' +
          py +
          '" dy="4" text-anchor="end">' +
          (options.value ? options.value(h) : label(h, 3)) +
          '</text>',
      )
    }
    for (const t of timeTicks) {
      let q = x(t),
        anchor = q > right - 20 ? 'end' : q < left + 12 ? 'start' : 'middle'
      lines.push(
        '<text x="' +
          q.toFixed(1) +
          '" y="' +
          (bottom + 19) +
          '" text-anchor="' +
          anchor +
          '">' +
          (options.time ? options.time(t) : label(t, 2)) +
          '</text>',
      )
    }
    if (options.zone) {
      const [startTime, endTime] = options.zone
      lines.push(
        '<rect x="' +
          x(startTime) +
          '" y="' +
          top +
          '" width="' +
          (x(endTime) - x(startTime)) +
          '" height="' +
          (bottom - top) +
          '" fill="#7ce6d7" opacity=".115"/>',
      )
    }
    for (const ref of options.refs ?? []) {
      lines.push(
        '<path fill="none" stroke="#92969e" stroke-dasharray="4 5" d="M' +
          left +
          ' ' +
          y(ref) +
          'H' +
          right +
          '"/>',
      )
    }
    series.forEach((s, i) => {
      let line = '',
        startNew = true
      for (const [u, v] of s.points) {
        if (v === null || !Number.isFinite(v) || u < start - 1e-8 || u > end + 1e-8) {
          startNew = true
          continue
        }
        line += (startNew ? 'M' : 'L') + x(u).toFixed(2) + ' ' + y(v).toFixed(2)
        startNew = false
      }
      if (s.dots)
        for (const [u, v] of s.points) {
          if (!Number.isFinite(u) || !Number.isFinite(v) || u < start || u > end) continue
          lines.push(
            '<circle cx="' +
              x(u).toFixed(2) +
              '" cy="' +
              y(v).toFixed(2) +
              '" r="3.5" fill="' +
              (s.color ?? palette[i]) +
              '"/>',
          )
        }
      lines.push(
        '<path fill="none" stroke="' +
          (s.color ?? palette[i]) +
          '" stroke-width="' +
          (s.weight ?? 1.7) +
          '" stroke-linejoin="round" stroke-linecap="round" ' +
          (s.dashed ? 'stroke-dasharray="5 4"' : '') +
          ' d="' +
          line +
          '"/>',
      )
    })
    const markers = series
      .map(
        (s, i) =>
          '<circle r="3.3" fill="' +
          (s.color ?? palette[i]) +
          '" stroke="#131217" stroke-width="1.3"/>',
      )
      .join('')
    const svg =
      '<svg width="100%" height="' +
      height +
      '" viewBox="0 0 ' +
      width +
      ' ' +
      height +
      '" role="img" aria-label="' +
      (options.title ?? 'Series') +
      '"><g fill="#a9adb4" font-size="11.5">' +
      lines.join('') +
      '</g><g class="cursor" visibility="hidden"><path stroke="#f8f9f9" stroke-width="1" d="M0 ' +
      top +
      'V' +
      bottom +
      '"/>' +
      markers +
      '</g></svg>'
    return { drawing: svg, x, y, start, end, left, right }
  }
  function draw(id, series, options = {}) {
    const box = typeof id === 'string' ? document.getElementById(id) : id
    const width = Math.max(215, box.clientWidth || 500)
    const frameInfo = frame(
      width,
      options.height ?? Math.max(124, box.clientHeight || 185),
      series,
      options,
    )
    box.innerHTML = frameInfo.drawing
    const { x, y, start, end, left, right } = frameInfo
    const cursor = box.querySelector('.cursor')
    if (!cursor) return () => {}
    let circles = cursor.querySelectorAll('circle')
    function mark(t) {
      if (t === null || t < start || t > end) {
        cursor.setAttribute('visibility', 'hidden')
        return
      }
      cursor.setAttribute('visibility', 'visible')
      cursor.setAttribute('transform', 'translate(' + x(t).toFixed(1) + ' 0)')
      series.forEach((s, i) => {
        let j = s.points.findIndex((p) => p[0] >= t)
        if (j < 0 || !s.points.length || t < s.points[0][0]) {
          circles[i].setAttribute('visibility', 'hidden')
          return
        }
        circles[i].removeAttribute('visibility')
        let [u, v] = s.points[j]
        if (j > 0 && u !== t) {
          let [prev, level] = s.points[j - 1]
          v = level + ((v - level) * (t - prev)) / (u - prev)
        }
        if (!Number.isFinite(v)) {
          circles[i].setAttribute('visibility', 'hidden')
          return
        }
        circles[i].setAttribute('cy', y(v).toFixed(1))
      })
    }
    if (options.seek) {
      function seek(e) {
        const dx = (e.clientX - box.getBoundingClientRect().left - left) / (right - left)
        options.seek(start + Math.min(1, Math.max(0, dx)) * (end - start))
      }
      box.onpointerdown = (e) => {
        box.setPointerCapture?.(e.pointerId)
        seek(e)
      }
      box.onpointermove = (e) => {
        if (box.hasPointerCapture?.(e.pointerId)) seek(e)
      }
      box.classList.add('seek')
    }
    return mark
  }
  return { palette, draw, frame }
})()
if (typeof module !== 'undefined') module.exports = Plot
