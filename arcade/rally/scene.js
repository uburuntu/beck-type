// Berry Rally artwork. Coordinates are logical pixels on a 368 by 256 canvas.
const canvas = document.querySelector('canvas')
const g = canvas.getContext('2d', {alpha: false})
const W = canvas.width, H = canvas.height
const ink = '#211839', deep = '#392856', plum = '#68497d'
const cream = '#fff3d4', snow = '#fffdf0', yel = '#ffda51', orange = '#ff9439'
const rust = '#d94731', red = '#fa485a', berry = '#b72b59', blush = '#ff9785'
const mint = '#53ecd0', teal = '#20959b', blue = '#3277bc'
const sky = '#56d1ee', haze = '#abf1ff', floor = '#5b5a86', tar = '#484775'

function rect(x, y, w, h, color) {
  g.fillStyle = color
  g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h))
}

function cut(x, y, w, h, color, n = 2) {
  for (let i = 0; i < n; i++) {
    rect(x + n - i, y + i, w - 2 * (n - i), 1, color)
    rect(x + n - i, y + h - 1 - i, w - 2 * (n - i), 1, color)
  }
  rect(x, y + n, w, h - n * 2, color)
}

function oval(cx, cy, w, h, color) {
  for (let j = -h; j <= h; j++) {
    const x = Math.round(Math.sqrt(1 - (j / (h + 0.15)) ** 2) * w)
    rect(cx - x, cy + j, x * 2 + 1, 1, color)
  }
}

// Fill each scanline between edge intersections to avoid half-painted pixels.
function poly(points, color) {
  const a = Array.from({length: points.length / 2}, (_, i) => [points[i * 2], points[i * 2 + 1]])
  const ys = a.map(v => v[1])
  for (let y = Math.min(...ys); y < Math.max(...ys); y++) {
    const xs = []
    for (let i = 0; i < a.length; i++) {
      const [x0, y0] = a[i]
      const [x1, y1] = a[(i + 1) % a.length]
      if ((y0 <= y && y1 > y) || (y1 <= y && y0 > y)) {
        xs.push(Math.round(x0 + (y - y0) * (x1 - x0) / (y1 - y0)))
      }
    }
    xs.sort((a, b) => a - b)
    for (let x = 0; x < xs.length; x += 2) rect(xs[x], y, xs[x + 1] - xs[x], 1, color)
  }
}

function checker(x, y, w, h, color, s = 4) {
  for (let i = 0; i < w; i++) {
    for (let j = 0; j < h; j++) {
      if ((i + j) % 2 === 0) rect(x + i * s, y + j * s, s, s, color)
    }
  }
}

function local(x, y, fn) {
  g.save()
  g.translate(Math.round(x), Math.round(y))
  fn()
  g.restore()
}

function spark(x, y, s, color = snow) {
  rect(x - s, y, s * 2 + 1, 1, color)
  rect(x, y - s, 1, s * 2 + 1, color)
  if (s >= 3) rect(x - 1, y - 1, 3, 3, color)
}

function cloud(x, y, size = 1) {
  local(x, y, () => {
    g.scale(size, size)
    cut(1, -2, 48, 4, haze, 1)
    cut(3, -5, 44, 5, snow, 2)
    cut(11, -9, 22, 7, snow, 3)
    cut(19, -14, 11, 10, snow, 3)
    cut(28, -10, 10, 8, snow, 2)
    rect(-5, 1, 7, 1, snow)
    rect(33, 3, 9, 1, snow)
    rect(49, -2, 4, 1, snow)
  })
}

function alp(x, y, scale = 1) {
  local(x, y, () => {
    g.scale(scale, scale)
    poly([-58, 58, -15, 10, -11, 10, -3, 0, 6, 0, 22, 22, 30, 19, 72, 58], '#5993c9')
    poly([0, 0, 6, 0, 22, 22, 30, 19, 72, 58, -8, 58, 3, 39, -3, 35, 7, 22], '#4865b4')
    poly([-25, 22, -15, 10, -11, 10, -3, 0, 6, 0, 20, 20, 10, 16, 6, 22, -2, 13, -8, 20, -10, 16], snow)
    poly([2, 0, 6, 0, 20, 20, 10, 16, 6, 22, 5, 9], haze)
    poly([-7, 26, -24, 46, -14, 42], '#80c0e1')
  })
}

function spruce(x, y, n, col, shine) {
  local(x, y, () => {
    for (let i = 0; i < 3; i++) {
      const k = n + i * 2, top = i * 5
      poly([0, top, -k, top + k * 2, k, top + k * 2], col)
      poly([0, top, -k, top + k * 2, -1, top + k * 1.5], shine)
    }
    rect(-2, n * 2 + 13, 4, 9, col)
  })
}

function banner(x, y, flip) {
  local(x, y, () => {
    g.scale(flip ? -1 : 1, 1)
    rect(-1, -3, 4, 64, ink)
    rect(0, -2, 1, 62, snow)
    cut(-2, -4, 6, 5, ink, 1)
    rect(-1, -3, 4, 3, yel)
    for (let i = 0; i < 6; i++) {
      const dy = [2, 1, 0, 1, 2, 2][i]
      rect(3 + i * 5, dy - 1, 5, 22, ink)
      for (let j = 0; j < 4; j++) rect(3 + i * 5, dy + j * 5, 5, 5, (i + j) % 2 ? snow : ink)
    }
    rect(33, 2, 1, 21, ink)
  })
}

function hills(t) {
  rect(0, 34, W, 122, sky)
  rect(0, 80, W, 70, '#74e3f8')
  rect(0, 105, W, 55, haze)
  oval(308, 94, 23, 23, '#ffeb8a')
  oval(308, 94, 19, 19, '#fffbc3')
  for (let i = 0; i < 5; i++) cloud((i * 97 + t) % 475 - 72, [85, 94, 102, 91, 103][i], 1)
  alp(-8, 91)
  alp(64, 83)
  alp(139, 104)
  alp(190, 99)
  alp(268, 89)
  alp(354, 91)
  poly([0, 113, 39, 124, 82, 116, 125, 136, 271, 118, 286, 122, 324, 111, 368, 123, 368, 160, 0, 160], '#3383a7')
  for (let i = -1; i < 25; i++) spruce(i * 16, 116 + Math.round(Math.sin(i * 4) * 5), 5, teal, '#48c3ac')
  for (const x of [2, 35, 88, 108, 249, 281, 343, 367]) spruce(x, x % 3 ? 112 : 99, 11, '#235577', '#207c8a')
  rect(0, 141, W, 18, '#49b78e')
  rect(0, 145, W, 15, '#9cdb76')
  for (let i = 0; i < 55; i++) {
    const x = (i * 63) % W, y = 144 + i % 10
    rect(x, y, 6, 1, i % 2 ? mint : '#48b383')
    if (i % 3 === 0) rect(x + 1, y - 1, 2, 2, yel)
  }
  banner(19, 85, false)
  banner(349, 85, true)
  for (let i = 0; i <= 18; i++) {
    const x = i * 22 - 9, c = i % 2 === 0
    rect(x, 154, 22, 11, c ? red : snow)
    rect(x, 154, 22, 2, c ? blush : snow)
    rect(x, 162, 22, 4, c ? berry : '#b6c5d8')
    rect(x, 166, 22, 3, ink)
  }
  rect(0, 169, W, 40, floor)
  rect(0, 169, W, 4, tar)
  rect(0, 202, W, 7, tar)
  rect(0, 204, W, 2, '#8380a8')
  for (let i = 0; i < 24; i++) rect(i * 19 % W, 174 + i * 13 % 29, 2 + i % 5, 1, i % 2 ? tar : '#7874a1')
  for (let x = -10; x < W; x += 62) rect(x, 183, 32, 3, '#b0adc8')
  poly([88, 200, 112, 172, 118, 172, 96, 200], yel)
  poly([252, 172, 258, 172, 280, 200, 272, 200], yel)
  rect(91, 198, 186, 2, yel)
}

function wheel(x, y, spin) {
  local(x, y, () => {
    cut(-18, -15, 33, 31, ink, 7)
    cut(-15, -13, 27, 27, deep, 7)
    cut(-14, -12, 25, 24, ink, 6)
    for (let a = 0; a < 8; a++) rect(Math.round(Math.cos(a * .785 + spin) * 12) - 1, Math.round(Math.sin(a * .785 + spin) * 12) - 1, 3, 2, deep)
    cut(-10, -10, 21, 21, rust, 5)
    cut(-9, -10, 19, 17, yel, 4)
    cut(-8, -7, 17, 16, orange, 4)
    cut(-6, -7, 13, 13, deep, 3)
    cut(-4, -5, 9, 9, teal, 2)
    rect(-2, -4, 5, 5, snow)
    rect(-1, -3, 3, 2, haze)
    rect(-6, -9, 9, 2, cream)
  })
}

function pilot(bob) {
  local(0, bob, () => {

    // scarf, ear, suit
    poly([7, 24, -11, 4, -25, 5, -32, 2, -28, 10, -39, 15, -18, 17, -7, 23], ink)
    poly([4, 22, -12, 7, -24, 8, -28, 6, -24, 11, -32, 13, -17, 14, -7, 21], red)
    rect(-18, 7, 3, 7, yel)
    rect(-24, 8, 3, 5, orange)
    cut(-3, 17, 31, 26, ink, 6)
    cut(0, 20, 24, 20, blue, 5)
    rect(2, 24, 8, 12, '#52c1fe')
    cut(0, 17, 27, 9, ink, 2)
    rect(1, 19, 23, 4, red)
    rect(5, 19, 14, 2, blush)

    // face and helmet
    cut(-7, -24, 48, 46, ink, 12)
    cut(-4, -21, 42, 40, orange, 10)
    cut(19, 1, 26, 18, ink, 5)
    cut(22, 3, 21, 14, cream, 4)
    cut(11, 10, 24, 10, cream, 5)
    cut(36, 2, 10, 7, ink, 2)
    rect(39, 3, 3, 1, snow)
    cut(25, -4, 12, 13, cream, 3)
    rect(29, -2, 4, 7, ink)
    rect(30, -2, 2, 2, snow)
    rect(20, -2, 5, 2, rust)
    rect(22, 7, 6, 3, blush)
    rect(30, 11, 3, 2, ink)
    rect(32, 13, 7, 2, ink)
    rect(34, 15, 3, 5, berry)
    rect(35, 15, 2, 4, red)

    // racing helmet, visor
    poly([-8, 6, -11, 3, -11, -11, -8, -19, 0, -26, 8, -29, 24, -29, 32, -26, 40, -19, 44, -11, 50, -10, 50, -6, 13, -4, 12, 8], ink)
    poly([-7, 4, -8, -9, -5, -17, 2, -24, 10, -26, 24, -26, 31, -23, 37, -17, 40, -10, 42, -9, 10, -7, 8, 5], red)
    poly([-6, -9, 2, -17, 3, -12, 12, -13, 11, -8, 7, 5, -5, 4], berry)
    poly([7, -25, 15, -26, 25, -18, 29, -10, 22, -10, 18, -18], snow)
    poly([20, -26, 23, -26, 34, -15, 36, -10, 33, -10, 30, -16], yel)
    rect(3, -23, 6, 2, blush)
    rect(0, -21, 4, 2, blush)
    cut(9, -13, 42, 8, ink, 2)
    rect(13, -11, 34, 3, teal)
    rect(16, -11, 26, 2, mint)
    rect(42, -11, 4, 2, haze)
    cut(-9, -7, 20, 25, ink, 5)
    cut(-6, -4, 14, 19, rust, 4)
    cut(-5, -4, 10, 15, orange, 3)
    cut(-8, -9, 17, 15, ink, 4)
    cut(-5, -6, 11, 9, blue, 3)
    rect(-2, -4, 6, 5, haze)

    // gloves
    poly([13, 28, 19, 24, 36, 30, 41, 39, 12, 37], ink)
    cut(14, 26, 13, 9, blue, 3)
    cut(23, 25, 16, 12, ink, 3)
    cut(25, 27, 12, 7, snow, 2)
    rect(30, 31, 7, 3, '#bbc2db')
  })
}

function kart(t, moving) {
  local(168, 117, () => {
    const bob = moving ? Math.round(Math.sin(t * 27)) : 0
    oval(13, 77, 75, 5, tar)
    oval(15, 76, 68, 3, ink)

    // spoiler, seat and exhaust
    cut(-56, 42, 26, 14, ink, 2)
    rect(-54, 45, 15, 8, deep)
    rect(-52, 45, 3, 8, plum)
    rect(-47, 45, 8, 3, snow)
    poly([-46, 25, -32, 51, -15, 51, -35, 25], ink)
    poly([-42, 25, -31, 47, -23, 47, -36, 25], orange)
    cut(-59, 14, 40, 13, ink, 3)
    cut(-56, 16, 35, 8, red, 2)
    rect(-53, 17, 23, 2, blush)
    rect(-54, 21, 10, 3, yel)
    cut(-20, 19, 27, 36, ink, 5)
    cut(-17, 22, 19, 22, deep, 4)
    pilot(bob)
    poly([31, 32, 38, 24, 45, 21, 48, 24, 38, 41], ink)
    rect(41, 25, 3, 3, plum)

    // body
    poly([-46, 43, -29, 36, 32, 36, 47, 29, 64, 32, 77, 48, 88, 51, 88, 64, 78, 70, -44, 70, -54, 58], ink)
    poly([-45, 45, -28, 39, 31, 39, 48, 32, 63, 35, 74, 50, 85, 54, 85, 60, 74, 66, -42, 66, -51, 56], red)
    poly([-42, 49, 31, 49, 48, 36, 59, 37, 73, 50, 81, 53, 82, 63, -45, 67], berry)
    poly([-49, 53, 27, 52, 48, 37, 56, 37, 32, 58, -42, 59], yel)
    poly([20, 46, 49, 33, 60, 35, 49, 36, 31, 46], snow)
    rect(-34, 40, 56, 3, blush)
    rect(-18, 43, 8, 3, cream)
    cut(65, 55, 26, 12, ink, 2)
    cut(68, 57, 20, 6, orange, 1)
    rect(71, 57, 13, 2, yel)
    rect(-37, 62, 97, 3, rust)

    // racing number
    cut(-5, 41, 34, 23, ink, 5)
    cut(-2, 43, 28, 19, cream, 4)
    label('7', 11, 61, 2, red, 'italic')
    wheel(-31, 62, moving ? t * 5 : 0)
    wheel(56, 62, moving ? t * 5 : 0)
  })
}
