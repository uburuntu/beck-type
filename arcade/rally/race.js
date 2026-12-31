// Berry Rally. The clock advances to the nearest hundredth of a second.
const lang = document.querySelector('#lang')
const play = document.querySelector('#play')
const instructions = document.querySelector('#instructions')
const result = document.querySelector('#result')
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)')
const portrait = matchMedia('(max-aspect-ratio: 4/5)')
const target = 5000
const timeout = 6000
const laps = 3
let language = 'ru'
let played = 0
let score = 0
let bank = 0
let running = false
let began = 0
let finished = 0
let elapsed = 0
let won = 0
let pressedUntil = 0

function txt(ru, en) {
  return language === 'ru' ? ru : en
}

function seconds(time) {
  return (time / 1000).toFixed(2).padStart(5, '0')
}

function label(text, x, y, scale, color, face = 'normal', alignment = 'center') {
  g.fillStyle = color
  g.textBaseline = 'alphabetic'
  g.font = face + ' ' + (scale * 16) + 'px "Berry Rally"'
  const size = g.measureText(text)
  // Center changing numbers by advance. Ink centering would move every digit
  // when the narrow 1 rolls past either end of the timer or score.
  const origins = {
    left: -size.actualBoundingBoxLeft,
    center: (size.actualBoundingBoxRight - size.actualBoundingBoxLeft) / 2,
    right: size.actualBoundingBoxRight,
    figures: size.width / 2
  }
  g.fillText(text, Math.round(x - origins[alignment]), Math.round(y))
}

function badge(x, y, w, h, color, shadow, light) {
  cut(x, y, w, h, ink, 4)
  cut(x + 2, y + 2, w - 4, h - 4, shadow, 3)
  cut(x + 2, y + 2, w - 4, h - 8, color, 3)
  rect(x + 5, y + 3, w - 10, 2, light)
}

function topbar() {
  const tall = portrait.matches
  rect(0, 0, canvas.width, tall ? 57 : 35, ink)
  checker(0, 0, 37, 8, deep, 4)
  const title = txt('ПИТ-СТОП', 'PIT-STOP')
  const left = tall ? 8 : 15
  label(title, left, 27, 2, berry, 'italic', 'left')
  label(title, left, 24, 2, snow, 'italic', 'left')
  local(tall ? -161 : 0, 0, () => {
    cut(304, 5, 50, 23, plum, 3)
    cut(305, 6, 48, 21, deep, 3)
    label(txt('EN', 'РУ'), 334, 21, 1, snow)
    poly([310,14,318,14,318,12,322,16,318,20,318,18,310,18], mint)
  })

  const lap = Math.min(played + 1, laps) + '/' + laps
  if (tall) {
    rect(0, 33, 200, 24, deep)
    label(txt('КРУГ', 'LAP'), 9, 49, 1, mint, 'normal', 'left')
    label(lap, 59, 49, 1, snow, 'normal', 'figures')
    rect(82, 39, 1, 12, plum)
    label(txt('ОЧКИ', 'SCORE'), 93, 49, 1, yel, 'normal', 'left')
    label(String(bank).padStart(6, '0'), 169, 49, 1, snow, 'normal', 'figures')
    return
  }
  rect(0, 33, W, 1, deep)
  rect(149, 6, 1, 21, plum)
  label(txt('КРУГ', 'LAP'), 162, 21, 1, mint, 'normal', 'left')
  label(lap, 220, 21, 1, snow, 'normal', 'figures')
  for (let i = 0; i < laps; i++) {
    const x = 248 + i * 15
    cut(x, 12, 12, 9, i < played ? mint : i === played ? yel : deep, 2)
    if (i === played) rect(x + 2, 13, 7, 1, cream)
  }
}

function timer() {
  if (portrait.matches) {
    rect(0, 57, 200, 36, sky)
    cut(13, 72, 174, 53, blue, 8)
    cut(13, 66, 174, 54, snow, 8)
    cut(15, 68, 170, 50, ink, 7)
    label(seconds(elapsed), 100, 111, 4, running ? snow : mint, 'normal', 'figures')
    cut(47, 127, 106, 20, deep, 4)
    label(txt('ЦЕЛЬ', 'TARGET'), 76, 141, 1, yel)
    label(seconds(target), 127, 141, 1, snow, 'normal', 'figures')
    return
  }
  cut(112, 43, 144, 43, teal, 7)
  cut(112, 40, 144, 40, snow, 6)
  cut(114, 42, 140, 36, ink, 5)
  label(seconds(elapsed), 184, 74, 3, running ? snow : mint, 'normal', 'figures')
  for (const x of [14, 265]) {
    cut(x, 44, 89, 34, blue, 5)
    cut(x, 42, 89, 34, deep, 5)
    cut(x, 42, 89, 31, ink, 5)
  }
  label(txt('ЦЕЛЬ', 'TARGET'), 59, 55, 1, yel)
  label(seconds(target), 59, 69, 1, snow, 'normal', 'figures')
  label(txt('ОЧКИ', 'SCORE'), 310, 55, 1, yel)
  label(String(bank).padStart(6, '0'), 310, 69, 1, snow, 'normal', 'figures')
}

function action() {
  if (running) return txt('СТОП', 'STOP')
  if (played >= laps) return txt('СНОВА', 'RESET')
  return txt('ГАЗ', 'GO')
}

function gas(now) {
  const tall = portrait.matches
  let description = txt('СТОП В ', 'STOP AT ') + seconds(target)
  if (played && !running) {
    description = played >= laps ? txt('ИТОГ ', 'TOTAL ') + score :
      won ? '+' + won : txt('ЕЩЁ РАЗ', 'TRY AGAIN')
  }
  rect(0, 208, W, tall ? 140 : 48, ink)
  rect(0, 209, W, 2, deep)
  label(description, tall ? 11 : 15, 228, 1, cream, 'normal', 'left')
  label(txt('БУСТ', 'BOOST'), tall ? 189 : 211, 228, 1, mint, 'italic', 'right')
  const start = tall ? 13 : 18
  const step = tall ? 7 : 8
  const h = tall ? 12 : 7
  cut(start - 3, 234, step * 24 + 5, h + 4, deep, 2)
  for (let i = 0; i < 24; i++) {
    const full = i < Math.floor(24 * elapsed / timeout)
    const active = i > 20 ? red : i >= 14 ? orange : yel
    const color = (i === 19 || i === 20) ? (full ? snow : mint) : (full ? active : plum)
    const x = start + i * step
    poly([x+2,236,x+step,236,x+step-2,236+h,x,236+h], color)
  }
  const mark = start + step * 20
  poly([mark-4,232,mark+4,232,mark,236], snow)
  const down = now < pressedUntil ? 2 : 0
  const arrow = !running && played < laps
  if (tall) {
    checker(0, 329, 50, 3, deep)
    badge(10, 260 + down, 180, 58 - down, running ? red : yel,
      running ? berry : orange, running ? blush : cream)
    label(action(), arrow ? 89 : 100, 301 + down, 3, running ? snow : ink, 'italic')
  } else {
    badge(225, 215 + down, 129, 34 - down, running ? red : yel,
      running ? berry : orange, running ? blush : cream)
    label(action(), arrow ? 283 : 289, 239 + down, 2, running ? snow : ink, 'italic')
  }
  if (arrow) {
    local(tall ? 142 : 317, (tall ? 282 : 224) + down, () => {
      for (const x of [0, 7]) poly([x,0,x+4,0,x+8,5,x+4,11,x,11,x+4,5], ink)
    })
  }
}

// Draw the mountains and rail once, outside the timing loop.
const landscape = document.createElement('canvas')
landscape.width = W
landscape.height = H
hills(2)
landscape.getContext('2d').drawImage(canvas, 0, 0)

function draw(now) {
  const t = reduceMotion.matches ? 2 : now / 1000
  g.save()
  if (portrait.matches) g.translate(-84, 59)
  g.drawImage(landscape, 0, 0)
  if (portrait.matches) {
    banner(91, 82, false)
    banner(277, 82, true)
  }
  for (let i = 0; i < 4; i++) {
    const k = (t * (running ? 3 : 0.8) + i * 0.25) % 1
    const x = Math.round(115 - k * 42)
    const y = Math.round(166 - k * 21)
    cut(x, y, 4 + Math.round(9 * k), 4 + Math.round(7 * k), k < 0.5 ? snow : haze, 2)
  }
  kart(t, running && !reduceMotion.matches)
  spark(223, 108, 3)
  spark(230, 101, 1)
  spark(134, 101, 2)
  spark(266, 147, 2, yel)
  if (!reduceMotion.matches && won && !running && now - finished < 1200) {
    const p = (now - finished) / 1200
    for (let i = 0; i < 45; i++) {
      const x = 184 + Math.sin(i * 33) * (i % 31 + 145) * p
      const y = 160 - (i % 50 + 255) * p + 300 * p * p
      rect(x, y, 2 + i % 3, 3, [red, mint, yel, snow][i % 4])
    }
  }
  g.restore()
  timer()
  topbar()
  local(0, portrait.matches ? 59 : 0, () => gas(now))
}

function sync() {
  document.documentElement.lang = language
  document.title = 'Berry Rally · ' + txt('Пит-стоп', 'Pit stop')
  instructions.textContent = txt('Нажми ГАЗ, затем СТОП через пять секунд. Три круга.',
    'Press GO, then STOP after five seconds. Three laps.')
  lang.ariaLabel = txt('English', 'Русский')
  play.ariaLabel = action()
  result.textContent = played && !running ?
    txt('Время ', 'Time ') + seconds(elapsed) + txt(' Очки ', ' Score ') + score : ''
}

function stop(now) {
  running = false
  finished = now
  won = Math.round(5000 * Math.max(0, 1 - Math.abs(elapsed - target) / 750))
  score += won
  played++
  sync()
}

function readClock(now) {
  elapsed = Math.min(timeout, Math.max(0, Math.round((now - began) / 10) * 10))
}

function toggle() {
  const now = performance.now()
  pressedUntil = now + 100
  if (running) {
    readClock(now)
    stop(now)
  } else if (played >= laps) {
    played = elapsed = score = bank = won = 0
  } else {
    began = now
    elapsed = 0
    running = true
    bank = score
  }
  sync()
  draw(now)
}

function frame(now) {
  if (running) {
    readClock(now)
    if (elapsed >= timeout) stop(now)
  }
  if (!running) {
    const remaining = reduceMotion.matches ? 0 : Math.max(0, 1 - (now - finished) / 650)
    bank = score - Math.round(won * remaining ** 3)
  }
  draw(now)
  requestAnimationFrame(frame)
}

function resize() {
  canvas.width = portrait.matches ? 200 : W
  canvas.height = portrait.matches ? 400 : H
  draw(performance.now())
}

window.pitReady = Promise.all(['normal', 'italic'].map(
  style => document.fonts.load(style + ' 32px "Berry Rally"')
))
  .then(() => {
    sync()
    resize()
    portrait.addEventListener('change', resize)
    play.disabled = lang.disabled = false
    play.onclick = toggle
    lang.onclick = () => {
      language = txt('en', 'ru')
      sync()
      draw(performance.now())
    }
    document.addEventListener('keydown', event => {
      if (event.code === 'KeyL' && !event.repeat) lang.click()
      if (event.code === 'Space' && document.activeElement !== lang) {
        event.preventDefault()
        if (!event.repeat) toggle()
      }
    })
    frame(performance.now())
  })
