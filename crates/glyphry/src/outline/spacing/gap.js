"use strict";
// Offline estimate only. Each closed contour starts at [x,y], followed by
// line endpoints [x,y] or quadratic [cx,cy,x,y]. Coordinates are y up.
// Results use the first origin. Null means empty or too complex to estimate.
function gap(left, right, dx) {
  if (!left?.length || !right?.length) return null;
  const eps = 1e-8,
    cuts = [];
  let budget = 50000,
    best = Infinity,
    a,
    b;
  // A quadratic lies within error of its chord at matching parameters.
  function curve(x, y, u, v, cx = (x + u) / 2, cy = (y + v) / 2) {
    const error = Math.hypot(x - 2 * cx + u, y - 2 * cy + v) / 4;
    return { x, y, u, v, cx, cy, error, lo: Math.min(x, cx, u), hi: Math.max(x, cx, u) };
  }
  function point(s, t) {
    const u = 1 - t;
    return [
      u * u * s.x + 2 * t * u * s.cx + t * t * s.u,
      u * u * s.y + 2 * t * u * s.cy + t * t * s.v,
    ];
  }
  function split(s, t) {
    const { x, y, u, v, cx, cy } = s;
    const h = x + t * (cx - x),
      k = y + t * (cy - y);
    const i = cx + t * (u - cx),
      j = cy + t * (v - cy);
    const m = h + t * (i - h),
      n = k + t * (j - k);
    return [curve(x, y, m, n, h, k), curve(m, n, u, v, i, j)];
  }
  // Split at vertical extrema so each piece crosses a scanline at most once.
  function edges(glyph, offset) {
    const pieces = [];
    let remaining = 512;
    for (const ring of glyph) {
      if (!ring.length || (remaining -= ring.length) < 0) return null;
      let [x, y] = ring[0];
      for (let i = 1; i <= ring.length; i++) {
        const cmd = ring[i % ring.length],
          u = cmd.at(-2),
          v = cmd.at(-1);
        if (cmd.length === 4) {
          const s = curve(x + offset, y, u + offset, v, cmd[0] + offset, cmd[1]);
          const t = (s.y - s.cy) / (s.y - 2 * s.cy + s.v);
          if (t > 0 && t < 1) {
            if (--remaining < 0) return null;
            pieces.push(...split(s, t));
          } else pieces.push(s);
        } else if (x !== u || y !== v) pieces.push(curve(x + offset, y, u + offset, v));
        x = u;
        y = v;
      }
    }
    for (const s of pieces) cuts.push(s.y);
    return pieces;
  }
  const A = edges(left, 0),
    B = edges(right, dx);
  if (!A?.length || !B?.length || A.length * B.length > budget) return null;

  // Intersect chords or project endpoints onto finite segments. Refine
  // potential contacts more closely than ordinary distance witnesses.
  function visit(s, t, depth = 0) {
    if (--budget < 0 || depth > 52) return false;
    if (
      Math.max(
        s.lo - t.hi,
        t.lo - s.hi,
        Math.min(s.y, s.v) - Math.max(t.y, t.v),
        Math.min(t.y, t.v) - Math.max(s.y, s.v),
      ) >
      best + eps
    )
      return true;
    const rx = s.u - s.x,
      ry = s.v - s.y,
      sx = t.u - t.x,
      sy = t.v - t.y;
    const x = t.x - s.x,
      y = t.y - s.y,
      den = rx * sy - ry * sx;
    let m = (x * sy - y * sx) / den,
      n = (x * ry - y * rx) / den,
      d = 0;
    if (!(m >= 0 && m <= 1 && n >= 0 && n <= 1)) {
      d = Infinity;
      function test(i, j) {
        const h = i * rx - j * sx - x,
          k = i * ry - j * sy - y;
        const sq = h * h + k * k;
        if (sq < d) {
          d = sq;
          m = i;
          n = j;
        }
      }
      const clamp = (v) => Math.min(1, Math.max(0, v || 0));
      for (let z = 0; z <= 1; z++) {
        test(z, clamp(((z * rx - x) * sx + (z * ry - y) * sy) / (sx * sx + sy * sy)));
        test(clamp(((z * sx + x) * rx + (z * sy + y) * ry) / (rx * rx + ry * ry)), z);
      }
      d = Math.sqrt(d);
    }
    // Subtract the two chord errors for a lower bound on distance.
    const error = s.error + t.error;
    if (d > error + best + eps) return true;
    if (
      error &&
      s.cx === t.cx &&
      s.cy === t.cy &&
      ((s.x === t.x && s.y === t.y && s.u === t.u && s.v === t.v) ||
        (s.x === t.u && s.y === t.v && s.u === t.x && s.v === t.y))
    ) {
      best = 0;
      a = b = [s.x, s.y];
      return true;
    }
    const p = point(s, m),
      q = point(t, n),
      distance = Math.hypot(p[0] - q[0], p[1] - q[1]);
    if (distance <= eps && error <= eps / 8 && cuts.push(p[1]) > 4096) return false;
    if (distance < best) {
      best = distance;
      a = p;
      b = q;
    }
    if (error > 1e-6 || (d <= error + eps && error > eps / 8)) {
      if (s.error > t.error) return split(s, 0.5).every((p) => visit(p, t, depth + 1));
      return split(t, 0.5).every((p) => visit(s, p, depth + 1));
    }
    return true;
  }
  A.sort((a, b) => b.hi - a.hi);
  B.sort((a, b) => a.lo - b.lo);
  for (const s of A) {
    for (const t of B) {
      if (t.lo - s.hi > best + eps) break;
      if (!visit(s, t)) return null;
    }
  }

  // Check both nonzero windings between consecutive event heights. This
  // distinguishes containment, holes, and coincident ink from shared edges.
  if (B[0].lo > A[0].hi + eps) return { relation: "separate", gap: best, a, b };
  // A midpoint can land exactly on a self-crossing. Include those events
  // as well, without letting same-glyph distances change the result.
  const nearest = [best, a, b];
  best = 0;
  for (const glyph of [A, B]) {
    for (let i = 0; i < glyph.length; i++) {
      for (let j = 0; j < i; j++) {
        const s = glyph[i],
          t = glyph[j];
        if (
          s.lo >= t.hi ||
          t.lo >= s.hi ||
          Math.min(s.y, s.v) >= Math.max(t.y, t.v) ||
          Math.min(t.y, t.v) >= Math.max(s.y, s.v)
        )
          continue;
        if (!visit(s, t)) return null;
      }
    }
  }
  [best, a, b] = nearest;
  cuts.sort((a, b) => a - b);
  for (let i = 1; i < cuts.length; i++) {
    if (cuts[i] - cuts[i - 1] <= eps) continue;
    if ((budget -= A.length + B.length) < 0) return null;
    const y = (cuts[i] + cuts[i - 1]) / 2,
      hits = [];
    function cross(s, index) {
      if (s.y < y === s.v < y) return;
      const sign = Math.sign(s.v - s.y),
        k = s.cy - s.y,
        h = y - s.y;
      // Solve y(t) = y on this monotone arc using the stable quadratic root.
      const t = h / (k + sign * Math.sqrt(Math.max(0, k * k + h * (s.y - 2 * s.cy + s.v))));
      hits.push({ x: point(s, t)[0], index, sign });
    }
    for (const s of A) cross(s, 0);
    for (const s of B) cross(s, 1);
    hits.sort((a, b) => a.x - b.x);
    const winding = [0, 0];
    let last;
    for (const hit of hits) {
      if (winding[0] && winding[1] && hit.x - last > eps) {
        const p = [(last + hit.x) / 2, y];
        return { relation: "overlap", gap: 0, a: p, b: p };
      }
      winding[hit.index] += hit.sign;
      last = hit.x;
    }
  }
  if (best <= eps) return { relation: "touch", gap: 0, a, b: a };
  return { relation: "separate", gap: best, a, b };
}
