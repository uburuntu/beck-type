extends Node2D

const INK := Color("33253e")
const CREAM := Color("fff1cd")
const YELLOW := Color("ffcb50")
const RED := Color("db5550")
const ROSE := Color("fe9984")
const MINT := Color("8de3c3")
const PLUM := Color("674059")

var stage := 0
var plant := ""
var gold := false
var tick := 0.0
var ouch := 0.0
var hop := 0.0

# Batch the pixel art into one texture. Godot draws the fonts separately on top.
var field := Image.create_empty(640,360,false,Image.FORMAT_RGBA8)
var paint := ImageTexture.create_from_image(field)
var brushes: Dictionary = {}

func box(x: int, y: int, w: int, h: int, c: Color):
	if c.a >= 1.0:
		field.fill_rect(Rect2i(x,y,w,h),c)
	else:
		if not c in brushes or brushes[c].get_width() < w or brushes[c].get_height() < h:
			var brush := Image.create_empty(maxi(w,96),maxi(h,96),false,Image.FORMAT_RGBA8)
			brush.fill(c)
			brushes[c] = brush
		field.blend_rect(brushes[c],Rect2i(0,0,w,h),Vector2i(x,y))

func oval(x: int, y: int, w: int, h: int, c: Color):
	for j in range(-h,h+1):
		var dx := roundi(w * sqrt(1.0 - j*j/float(h*h)))
		box(x-dx,y+j,2*dx+1,1,c)

func disc(x: int, y: int, r: int, c: Color):
	oval(x,y,r,r,c)

func roundbox(x: int, y: int, w: int, h: int, r: int, c: Color):
	box(x,y+r,w,h-2*r,c)
	for j in r:
		var d := r - roundi(sqrt(r*r - (r-j-0.3)*(r-j-0.3)))
		box(x+d,y+j,w-d*2,1,c)
		box(x+d,y+h-j-1,w-d*2,1,c)

func star(x: int, y: int, r: int, c: Color):
	for i in range(-r,r+1):
		var d := roundi((r - abs(i)) ** 2.0 / (r+2.0))
		box(x-d,y+i,2*d+1,1,c)

func cloud(x: int, y: int, w: int, c: Color):
	box(x-w,y-3,w*2,4,c)
	box(x-w/2,y-6,w,4,c)
	box(x-w/3,y-9,w/2,3,c)
	box(x-2,y+3,w+8,2,c)

func sky(rng: RandomNumberGenerator, dusk: float):
	var zenith := Color("535396").lerp(Color("20224f"),dusk)
	var sun := Color("ffca81").lerp(Color("a7739b"),dusk)
	var mid := Color("ec8893").lerp(Color("515790"),dusk)
	var water := Color("384e7e").lerp(Color("172b56"),dusk)
	var glint := Color("ffc27f").lerp(Color("bcaddf"),dusk)
	var high := Color("f59b91").lerp(Color("877fb3"),dusk)
	for y in range(0,151,3):
		var c := zenith.lerp(mid,y/92.) if y < 92 else mid.lerp(sun,(y-92)/54.)
		box(0,y,640,3,c)
	for i in 52:
		var x := rng.randi_range(4,638)
		var y := rng.randi_range(4,110)
		if x < 194 and y < 45:
			continue
		if i % 5 == 0:
			star(x,y,3+roundi(sin(i+tick*3)),CREAM)
		else:
			box(x,y,2,2,glint)
	for moon in [39,34,29]:
		disc(184,89,moon,Color("ffeab127"))
	disc(184,89,25,Color("fff0bf"))
	for j in range(-21,22):
		var d := roundi(sqrt(441-j*j))
		var a := float(82 + j - (82 + j) % 3)
		var sky_color := zenith.lerp(mid,a/92.) if a < 92 else mid.lerp(sun,(a-92)/54.)
		box(192-d,82+j,2*d+1,1,sky_color)
	star(200,80,4,CREAM)
	cloud(36,83,48,high)
	cloud(217,116,33,glint)
	cloud(113,66,29,high)
	cloud(354,75,60,high)
	cloud(623,86,58,high)
	cloud(144,121,30,glint)
	cloud(275,107,43,high)
	for layer in 2:
		var shade := mid.lerp(water,0.36+0.3*layer)
		for x in range(0,640,2):
			var y := 133 + 9*layer - roundi(7*sin(x*.029+layer)+3*cos(x*.085))
			box(x,y,2,154-y,shade)
	for y in range(152,360,3):
		var value := mid.lerp(water,smoothstep(145,207,y)*0.70+0.27)
		box(0,y,640,3,value)
	for i in 400:
		var y := rng.randi_range(152,276)
		var x := rng.randi_range(1,638) + roundi(3*sin(i+tick))
		var c := Color("beb9ff52") if i % 2 else Color("34316c60")
		if abs(x-184) < 29 - (y-152)/6 and i % 4:
			c = glint
		box(x,y,rng.randi_range(3,18),1+i%2,c)
	for i in 22:
		box(178+rng.randi_range(-17,14)+roundi(2*sin(i+tick)),155+i*2,rng.randi_range(5,15),1,glint)

func tower(rng: RandomNumberGenerator, beam: Color):
	var lit := stage == 5
	# Island, fir trees and a round-topped keeper's door.
	for i in 12:
		var x := 238 + i*9
		var y := 116 + rng.randi_range(-15,17)
		if x < 270:
			y += 16
		for j in range(y,156,2):
			var w := mini(13,2+(j-y)/6+(j-y)%12/2)
			box(x-w,j,w*2,2,Color("39426a"))
	for i in 13:
		oval(224 + i*11,157,rng.randi_range(7,20),rng.randi_range(6,11),INK)
	oval(294,150,64,13,Color("336371"))
	oval(290,149,57,9,Color("63947c"))
	box(268,45,2,14,INK)
	disc(268,44,2,YELLOW)
	box(270,45,12,6,RED)
	box(281,46,6,6,ROSE)
	box(262,62,15,20,INK)
	box(260,64,18,14,Color("534566"))
	for i in 18:
		box(266-i,49+i,6+i*2,2,INK)
	for i in 14:
		box(267-i,51+i,4+i*2,1,Color("a13d4f"))
		box(269,51+i,i+1,1,ROSE)
	if lit:
		for i in 258:
			var d := 3 + (260-i)/9
			box(i,71-d,1,2*d,Color(beam,0.27))
		for r in [13,20,27]:
			disc(269,71,r,Color(beam,0.2))
		box(260,66,18,11,beam)
		star(269,71,5,CREAM)
	else:
		box(264,68,4,6,Color("9387a0"))
		box(273,68,2,6,Color("9387a0"))
	for i in 7:
		box(251+i*6,71,2,10,INK)
	box(251,72,38,1,INK)
	box(248,78,43,5,INK)
	box(250,79,39,1,ROSE)
	for i in 68:
		var w := 12 + i/9
		var stripe := i < 9 or (i > 23 and i < 39)
		box(269-w,83+i,w*2,1,INK)
		box(271-w,83+i,w*2-4,1,Color("a84050") if stripe else Color("e8b096"))
		box(266,83+i,w+1,1,RED if stripe else CREAM)
	roundbox(264,95,8,10,3,INK)
	roundbox(266,97,4,6,2,beam if lit else Color("645478"))
	roundbox(260,128,16,23,7,INK)
	roundbox(262,130,12,21,6,Color("905064") if stage < 4 else YELLOW)
	box(270,140,2,2,YELLOW)
	box(252,151,34,3,PLUM)
	for i in 6:
		box(257-i*3,154+i*2,19,2,Color("b27c70"))
	for i in 13:
		var x := rng.randi_range(221,333)
		var y := rng.randi_range(165,179)
		box(x,y,rng.randi_range(4,16),1,Color("333259"))

func boat(x: int, y: int):
	oval(x,y+3,30,2,Color("343364"))
	box(x-4,y-28,7,15,INK)
	box(x-3,y-27,5,3,RED)
	roundbox(x-16,y-21,34,13,3,INK)
	box(x-14,y-19,30,9,CREAM)
	for i in 4:
		box(x-12+7*i,y-18,5,6,YELLOW if stage == 5 else Color("685178"))
	box(x-19,y-22,39,3,RED)
	for i in 11:
		box(x-25+i,y-10+i,51-i*2,1,INK)
	for i in 6:
		box(x-20+i,y-8+i,42-i*2,1,RED)
	box(x-19,y-7,39,2,ROSE)
	for i in 4:
		disc(x-9-i*6,y-33-i*4+roundi(sin(tick*2+i)),3,Color("fff2c38a"))

func pier(rng: RandomNumberGenerator):
	for x in [3, 134, 319]:
		roundbox(x+2,174,22,40,4,INK)
		box(x+5,180,16,34,Color("965356"))
		oval(x+13,177,11,5,INK)
		oval(x+13,177,9,3,Color("eea672"))
		box(x+1,186,24,7,INK)
		box(x+2,187,22,4,Color("f4c48c"))
	for y in range(210,360,18):
		box(0,y,640,18,INK)
		box(0,y+2,640,15,Color("bd6a56"))
		box(0,y+2,640,3,Color("ee955f"))
		for i in 16:
			var x := rng.randi_range(0,639)
			box(x,y+rng.randi_range(6,14),rng.randi_range(7,52),2,Color("995154"))
		for i in 6:
			var x := i*128+y%31
			box(x,y,3,16,INK)
			box(x+5,y+7,3,3,PLUM)

func otter(x: int, y: int):
	var fur := Color("b96a40")
	var brown := Color("753d3b")
	var peach := Color("eb9659")
	var flash := Color("ffac5f")
	var leap := roundi(10*sin(hop*TAU))
	var bob := roundi(sin(tick*2))
	oval(x-4,y+70,59,8,Color("65364d"))
	oval(x-37,y+57,35,13,INK)
	oval(x-37,y+57,31,10,brown)
	oval(x-36,y+53,28,6,fur)
	y -= leap
	for side in [-1,1]:
		oval(x+side*16,y+66,14,9,INK)
		oval(x+side*16,y+66,11,6,brown)
		oval(x+side*17,y+64,9,4,fur)
	oval(x,y+41,31,28,INK)
	oval(x,y+41,28,25,Color("e17930"))
	oval(x+4,y+39,24,23,YELLOW)
	oval(x+7,y+53,3,3,INK)
	disc(x+7,y+52,1,CREAM)
	# Raised paws and a coral sailor scarf.
	y += bob
	for side in [-1,1]:
		var px: int = x+side*(35 if stage == 5 else 29)
		var py := y+46 if stage < 5 and hop == 0 else y+34
		disc(px,py,12,INK)
		disc(px,py,9,brown)
		disc(px+1,py-2,7,fur)
		box(px-4,py-6,1,4,brown)
		box(px,py-7,1,4,brown)
	oval(x,y+34,30,11,INK)
	oval(x,y+34,27,8,RED)
	oval(x-25,y+43,8,11,INK)
	oval(x-25,y+43,6,9,RED)
	disc(x-21,y+36,9,INK)
	disc(x-21,y+36,6,ROSE)
	# Furry cheeks, rounded ears and a muzzle.
	for side in [-1,1]:
		disc(x+side*37,y-20,14,INK)
		disc(x+side*37,y-20,11,fur)
		disc(x+side*37,y-20,7,brown)
		disc(x+side*37,y-19,5,ROSE)
	oval(x,y,48,38,INK)
	oval(x,y,45,35,brown)
	oval(x+2,y-3,43,31,fur)
	oval(x+5,y-7,39,26,peach)
	oval(x+5,y+12,39,21,Color("ffcf90"))
	oval(x+8,y+11,35,20,CREAM)
	for side in [-1,1]:
		var ex: int = x + side*18 + 6
		oval(ex+side*8,y+10,7,4,ROSE)
		box(ex+side*6,y+9,1,3,CREAM)
		box(ex+side*6+3,y+9,1,3,CREAM)
		if fmod(tick,4.0) > 3.82 or stage == 5:
			box(ex-5,y,11,3,INK)
			box(ex-3,y-2,7,2,INK)
		else:
			oval(ex,y,5,7,INK)
			disc(ex+1,y-3,2,CREAM)
			box(ex-2,y+3,2,2,Color("b87158"))
		for i in 2:
			box(x+side*42-6,y+10+i*5,12,2,INK)
		oval(ex-1,y-12,4,2,brown)
	if ouch > 0:
		oval(x+7,y+19,4,4,INK)
	else:
		oval(x+7,y+17,7,7,INK)
		oval(x+7,y+20,4,2,RED)
		oval(x+1,y+12,7,6,INK)
		oval(x+13,y+12,7,6,INK)
		oval(x+1,y+10,7,6,CREAM)
		oval(x+13,y+10,7,6,CREAM)
	oval(x+7,y+9,8,5,INK)
	box(x+4,y+6,5,2,Color("c27766"))
	# Wool cap and pom-pom.
	var hx := x-5
	disc(hx-15,y-57,10,INK)
	disc(hx-15,y-57,7,CREAM)
	oval(hx,y-36,32,22,INK)
	oval(hx,y-36,29,19,Color("b74343"))
	oval(hx+5,y-38,24,16,RED)
	for i in 4:
		box(hx-9+i*8,y-51,3,19,Color("f57953"))
	roundbox(hx-35,y-39,72,20,7,INK)
	roundbox(hx-32,y-36,66,14,5,RED)
	box(hx-28,y-35,58,3,ROSE)
	for i in 8:
		box(hx-28+i*8,y-31,3,9,Color("b04348"))
	disc(hx+19,y-29,8,INK)
	disc(hx+19,y-29,6,YELLOW)
	star(hx+19,y-29,4,CREAM)

func planter(x: int, y: int, beam: Color):
	oval(x,y+35,34,5,Color("673a49"))
	for i in 31:
		var w := 27-i/5
		box(x-w,y+5+i,w*2,1,INK)
		box(x-w+3,y+5+i,w*2-6,1,Color("a24243"))
		box(x-9,y+5+i,w+6,1,Color("e36f4b"))
	roundbox(x-32,y-3,64,17,4,INK)
	roundbox(x-29,y-1,58,12,3,RED)
	oval(x,y,32,9,INK)
	oval(x,y,29,7,Color("ffa76d"))
	oval(x,y+1,26,5,PLUM)
	star(x+5,y+23,7,CREAM)
	if stage == 0:
		var cy := y-23+roundi(2*sin(4*tick))
		for i in 7:
			box(x-9+i,cy+i,19-2*i,1,INK)
			box(x-8+i,cy-2+i,17-2*i,1,YELLOW)
		return
	var height := 16 if stage == 1 else 47
	var py := y-height
	if stage > 1 and plant != "packet":
		box(x-12,py-4,6,height+6,INK)
		box(x-10,py-4,2,height+6,Color("d19c78"))
	if stage >= 3:
		for i in 10:
			star(x+roundi(33*cos(i*3.56)),py+roundi(32*sin(i*3.56)+4*sin(i+tick*2)),2+i%3,beam)
		disc(x,py,32,Color(beam,0.18))
		disc(x,py,26,Color(beam,0.23))
	var tone := beam if stage >= 3 else MINT
	box(x-4,py,8,height+2,INK)
	box(x-2,py,4,height+2,Color("63b680"))
	if plant == "mushroom":
		roundbox(x-7,py,15,height+2,5,INK)
		roundbox(x-4,py+2,9,height-2,3,CREAM)
		var r := 13 if stage == 1 else 24
		oval(x,py,r,r-4,INK)
		oval(x,py,r-3,r-7,RED if stage < 3 else beam)
		star(x,py-4,r/3,CREAM)
		star(x-r/2,py,3,CREAM)
		star(x+r/2,py,3,CREAM)
	elif plant == "packet" and stage > 1:
		for i in 5:
			var px := x+roundi(12*sin(i*TAU/5.))
			var fy := py-roundi(12*cos(i*TAU/5.))
			disc(px,fy,10,INK)
			disc(px,fy,8,ROSE if stage < 3 else beam)
		disc(x,py,10,INK)
		disc(x,py,8,YELLOW)
		star(x,py,5,CREAM)
	else:
		for s in [-1,1]:
			var dx: int = x+s*10
			oval(dx,py,13,8,INK)
			oval(dx,py,10,6,tone)
			oval(dx+s,py-2,6,2,CREAM)
		if stage > 1:
			star(x,py-13,10,INK)
			star(x,py-13,8,tone)
	if stage >= 3 and plant != "packet":
		for s in [-1,1]:
			oval(x-3+s*7,y-16,7,6,INK)
			oval(x-3+s*7,y-16,5,4,ROSE)
		disc(x-3,y-16,4,RED)

func scene():
	var rng := RandomNumberGenerator.new()
	rng.seed = 1603
	var beam := Color("ffcf52") if gold else Color("7cf6ff")
	sky(rng,stage / 5.)
	tower(rng,beam)
	boat(269 if stage == 5 else 172,192+roundi(2*sin(tick*2)))
	pier(rng)
	otter(83,149)
	planter(229,195,beam)
