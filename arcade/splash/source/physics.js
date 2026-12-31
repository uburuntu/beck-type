/* All dimensions are in a 640-unit-wide aquarium, y points down.
   A ray starts at the tusk. The same trace powers aim, animation and scoring.
   Only rails and starfish change its direction. A freed duck never blocks it. */
const Pool = (() => {
  const origin = [320, 600],
    width = 640,
    top = -10,
    bottom = 618;
  const radius = 14,
    duck = 49,
    star = 48,
    shell = 39,
    limit = 68,
    range = 1560;
  const eps = 1e-6;
  const clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x));
  const aim = (x, y) =>
    clamp((Math.atan2(x - origin[0], origin[1] - y) * 180) / Math.PI, -limit, limit);
  // Distance to the first surface point on a swept disk, not just its centre.
  function collision(x, y, dx, dy, [cx, cy], r) {
    const dot = dx * (cx - x) + dy * (cy - y);
    if (dot <= 0) return Infinity;
    const across = dx * (cy - y) - dy * (cx - x);
    const discriminant = (r + radius) ** 2 - across ** 2;
    return discriminant <= 0 ? Infinity : Math.max(0, dot - Math.sqrt(discriminant));
  }

  function trace(level, degrees, freed = 0) {
    const rad = (clamp(degrees, -limit, limit) * Math.PI) / 180;
    let [x, y] = origin,
      dx = Math.sin(rad),
      dy = -Math.cos(rad),
      total = 0,
      mask = 0;
    const segments = [],
      events = [];
    while (total < range - eps && segments.length < 10) {
      let distance = Math.min(
        range - total,
        Math.abs(dy) < eps ? Infinity : dy < 0 ? (top - y) / dy : (bottom - y) / dy,
      );
      let bounce = null;
      const wall = Math.abs(dx) < eps ? Infinity : (dx < 0 ? radius - x : width - radius - x) / dx;
      if (wall < distance) {
        distance = wall;
        bounce = "side";
      }
      level.stars.forEach((c, i) => {
        const d = collision(x, y, dx, dy, c, star);
        if (d > eps && d < distance) {
          distance = d;
          bounce = i;
        }
      });
      let jump = null;
      level.shells?.forEach((c, i) => {
        const d = collision(x, y, dx, dy, c, shell);
        if (d > eps && d < distance) {
          distance = d;
          jump = i;
        }
      });
      level.ducks.forEach((c, i) => {
        if ((mask | freed) & (1 << i)) return;
        const d = collision(x, y, dx, dy, c, duck);
        if (d <= distance) {
          mask |= 1 << i;
          events.push({ at: total + d, kind: "pop", i, x: c[0], y: c[1] });
        }
      });
      segments.push({ x, y, dx, dy, distance, from: total, bounce });
      x += dx * distance;
      y += dy * distance;
      total += distance;
      if (jump !== null) {
        // Cross the portal in zero time, leaving along the same heading.
        const [cx, cy] = level.shells[1 - jump];
        x = cx + dx * (shell + radius);
        y = cy + dy * (shell + radius);
        events.push({ at: total, kind: "jump", i: jump, x, y });
        continue;
      }
      if (bounce === null) break;
      events.push({ at: total, kind: "bounce", i: bounce, x, y });
      if (bounce === "side") dx = -dx;
      else {
        const [cx, cy] = level.stars[bounce],
          nx = (x - cx) / (star + radius),
          ny = (y - cy) / (star + radius);
        const twiceDot = 2 * (dx * nx + dy * ny);
        dx -= twiceDot * nx;
        dy -= twiceDot * ny;
      }
    }
    return { segments, events: events.sort((a, b) => a.at - b.at), total, mask };
  }

  function at({ segments, total }, travelled) {
    const d = clamp(travelled, 0, total);
    const s = segments.find((v) => d <= v.from + v.distance) || segments[segments.length - 1];
    return [s.x + (d - s.from) * s.dx, s.y + (d - s.from) * s.dy];
  }

  return { origin, width, radius, duck, star, limit, range, clamp, aim, trace, at };
})();
