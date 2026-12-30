// TrueType stores points in font units, y up. Adjacent controls imply a midpoint.
const Geometry = (() => {
  const clamp = (v, min, max) => Math.max(min, Math.min(max, v));
  const mid = (a, b) => [(a[0]+b[0])/2, (a[1]+b[1])/2];
  const xy = p => p[0] + ' ' + p[1];
  function contours(drawing, visit) {
    let first = 0;
    for (const last of drawing.ends) {
      for (let i = first; i <= last; i++) visit(i, i === first ? last : i-1, i === last ? first : i+1);
      first = last+1;
    }
  }
  function outline(drawing, points = drawing.points) {
    const on = i => drawing.points[i][2];
    let d = '', start = 0;
    contours(drawing, (i, prev, next) => {
      if (i === start) {
        const origin = on(i) ? points[i] : on(prev) ? points[prev] : mid(points[i], points[prev]);
        d += 'M' + xy(origin);
      }
      if (!on(i)) {
        const end = on(next) ? points[next] : mid(points[i], points[next]);
        d += 'Q' + xy(points[i]) + ' ' + xy(end);
      } else if (i !== start && on(prev)) d += 'L' + xy(points[i]);
      if (next === start) {
        d += 'Z';
        start = i+1;
      }
    });
    return d;
  }
  function bounds(points) {
    const x = points.map(p => p[0]), y = points.map(p => p[1]);
    const left = Math.min(...x), bottom = Math.min(...y);
    return {left, bottom, width:Math.max(...x)-left, height:Math.max(...y)-bottom};
  }
  // Transform from the start of the gesture so repeated slider events never
  // accumulate integer rounding. Keep the baseline fixed for height changes.
  function transform(points, key, value) {
    const b = bounds(points);
    const w = key === 'width' ? value : b.width;
    const h = key === 'height' ? value : b.height;
    const x = clamp(key === 'left' ? value : Math.round(b.left + (b.width-w)/2), 0, 600-w);
    const y = clamp(Math.round(b.bottom*h/b.height), -250, 900-h);
    return points.map(([u,v]) => [x+Math.round((u-b.left)*w/b.width), y+Math.round((v-b.bottom)*h/b.height)]);
  }
  return {bounds, clamp, contours, outline, transform};
})();
if (typeof module !== 'undefined') module.exports = Geometry;
