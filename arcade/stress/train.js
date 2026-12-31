// Draw on an integer grid. The narrow view keeps the engine and crops the cars.
const ctx = document.querySelector("canvas").getContext("2d")
function box(x, y, w, h, color) {
  ctx.fillStyle = color
  ctx.fillRect(x, y, w, h)
}
const ink = "#17182f", coal = "#322643", gold = "#ffbd60", light = "#fff3aa"
const jade = "#309993", mint = "#83dfba", dark = "#205268", red = "#cd4d4d"
const sky = ["#303164", "#453877", "#704385", "#a25185", "#d9627c", "#f57d76", "#ff9e71", "#ffc57e"]
sky.forEach((color, i) => box(0, 7*i, 320, 8, color))
for (let i=0; i<66; i++) {
  const x = (i*71)%320, y = (i*i+5*i+3)%23
  if (x<87 || x>233 || y<4) box(x,y,1,1,"#f3acbc")
}
for (const x of [39, 77, 237, 281]) {
  const y = x%13 + 4
  box(x-1, y, 3, 1, light)
  box(x, y-1, 1, 3, light)
}
for (let i=0; i<27; i++) {
  const r = Math.round(Math.sqrt(182-(i-13)**2))
  box(206-r, 23+i, r*2, 1, i<17 ? light : gold)
}
for (const [x,y,w] of [[6,16,45],[55,27,66],[139,31,47],[216,27,41],[265,11,30],[287,29,36]]) {
  box(x,y,w,2,"#f4969a")
  box(x+4,y-2,w>>1,3,"#f4969a")
  box(x+11,y-4,8,2,"#f4969a")
  box(x-8,y+3,14,1,"#f4969a")
}
for (let x=0; x<320; x+=2) {
  const ridge = Math.round(40+5*Math.sin(x/14)+4*Math.cos(x/6))
  box(x,ridge,2,25,"#935078")
  box(x,Math.round(45+6*Math.sin(x/12)),2,25,"#573964")
}
function pine(x,y,color) {
  for (let i=0; i<17; i++) {
    const r = Math.floor(i/4) + (i%5>>1)
    box(x-r,y+i,2*r+1,1,color)
  }
  box(x-1,y+17,3,9,color)
}
for (let x=1; x<324; x+=5) pine(x, 40+x%7, coal)
for (const x of [13,22,46,64,72,92,103,258,295,308]) pine(x,25+x%14,ink)
box(0,57,320,17,ink)
box(0,65,320,1,"#97516c")
for (let x=0; x<320; x+=9) box(x,66,6,1,coal)

// Signal mast and lamp.
box(87,28,2,37,ink)
box(84,26,8,15,ink)
box(85,25,6,17,ink)
for (const [y,color] of [[28,coal],[35,mint]]) {
  box(86,y,4,4,color)
  box(85,y+1,6,2,color)
}
box(86,35,2,2,light)
box(83,59,10,6,ink)

// Coaches with lit panes.
for (const x of [197,257,317]) {
  box(x,39,58,23,ink)
  box(x+3,37,52,2,coal)
  box(x+2,41,54,17,red)
  box(x+2,41,54,2,gold)
  box(x+2,45,54,8,coal)
  for (let i=x+4; i<x+54; i+=9) {
    box(i,46,6,6,gold)
    box(i,46,6,3,light)
    if (i%4===0) {
      box(i+2,49,2,2,coal)
      box(i+1,51,4,1,coal)
    }
  }
  box(x+2,54,54,1,gold)
  for (const i of [x+3,x+47]) {
    box(i,61,8,4,coal)
    box(i+3,62,2,2,red)
  }
}
// Steam, boiler, cab and running gear.
for (const [x,y,w] of [[133,33,5],[135,30,8],[141,28,12],[150,26,16],[160,24,14]]) {
  box(x,y,w,4,"#ecabb7")
  box(x+2,y-1,w-4,4,"#ffdbb3")
}
box(129,41,58,21,ink)
box(122,56,75,5,ink)
box(132,36,7,9,ink)
box(130,35,11,3,ink)
box(131,35,9,1,gold)
box(149,38,8,5,ink)
box(150,37,6,3,gold)
box(132,43,40,12,jade)
box(132,43,40,2,mint)
box(132,51,40,4,dark)
for (const x of [135,146,158]) {
  box(x,43,3,12,coal)
  box(x,43,2,10,gold)
}
box(165,34,26,25,ink)
box(167,35,22,20,jade)
box(167,36,22,1,mint)
box(162,31,32,3,ink)
box(164,30,28,2,red)
box(166,30,24,1,gold)
for (const x of [169,180]) {
  box(x,39,8,10,coal)
  box(x+1,40,6,8,gold)
  box(x+1,40,6,4,light)
}
// The conductor is looking out of the window.
box(170,44,6,5,ink)
box(170,42,1,2,ink)
box(175,42,1,2,ink)
box(171,45,1,1,light)
box(174,45,1,1,light)
box(167,52,22,3,dark)
box(125,46,6,8,ink)
box(124,48,5,4,gold)
box(123,49,4,2,light)
box(123,57,69,2,red)
box(124,57,67,1,gold)
for (let i=0; i<5; i++) box(121-i,60+i,5+i,1,red)
box(122,54,69,1,mint)
for (const x of [135,154,173]) {
  box(x-7,54,14,9,ink)
  box(x-5,52,10,13,ink)
  box(x-5,55,10,7,red)
  box(x-3,54,6,9,red)
  box(x-3,56,6,5,coal)
  box(x-2,55,4,7,coal)
  box(x-1,57,2,4,gold)
  box(x-2,58,4,2,light)
}
box(135,60,39,1,gold)
