extends Node2D

const INK := Color("191734")
const CREAM := Color("fff3ce")
const MINT := Color("79e4cc")
const GOLD := Color("ffcd62")
const PINK := Color("ff969d")
const FACES := ["Pip Orchard", "Port Picnic"]
const SCORES := [105080, 111111, 0, 888888]
const SAMPLE := "Ж ё й Щ  O0О  1Il  !:-  Олег и Паша"
const RABBIT := [
	"  xxx  xxx     ",
	" xwwwxxwwwx    ",
	" xwpwxxwpwx    ",
	" xwpwxxwpwx    ",
	" xwqwxxwqwx    ",
	"  xwwwwwwwxx   ",
	" xwwwwwwwwwwx  ",
	" xwwwxwwwxwwx  ",
	" xwppwwxwwppx  ",
	"  xqwwwwwwwx   ",
	"xxrxrrrrrrx    ",
	" xrxwwwwqqx    ",
	"  xwwwwwwwwx   ",
	"  xxxxx xxxx   "]
const STAR := [
	"    x    ",
	"   xgx   ",
	"   xwx   ",
	"xxxwwgxxx",
	" xwggggx ",
	"  xggox  ",
	"  xgogx  ",
	" xgxxxgx ",
	" xx   xx "]
const PALETTE := {"x":INK,"w":CREAM,"q":Color("d3b7d4"),"p":PINK,
	"r":Color("ff5f73"),"g":GOLD,"o":Color("f78549")}

var face := 0
var preset := 0
var score: int = SCORES[0]
var font: FontFile
var player := LineEdit.new()
var buttons: Array[Button] = []
var bunny := 208
var target := 304
var hop := 0.0

func _ready():
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	player.position = Vector2(81, 182)
	player.size = Vector2(381, 28)
	player.text = "Алёна"
	player.add_theme_color_override("font_color", CREAM)
	player.add_theme_color_override("caret_color", GOLD)
	player.add_theme_color_override("selection_color", Color("676094"))
	style(player)
	add_child(player)
	player.text_changed.connect(func(_s): queue_redraw())
	player.text_submitted.connect(func(_s): player.release_focus())
	action(18, 146, "", switch_face)
	action(176, 134, "Test score", cycle_score)
	action(322, 140, "Move  A - D", step.bind(1))
	select_font()
	if "--check" in OS.get_cmdline_user_args():
		var probe = load("res://check.gd").new()
		await probe.run(self)

func style(control: Control):
	for state in ["normal", "hover", "pressed", "focus"]:
		var box := StyleBoxFlat.new()
		box.bg_color = Color("37335e") if control is Button else Color("100f26")
		if state == "hover":
			box.bg_color = Color("53517c")
		box.border_color = MINT if state == "focus" else Color("585081")
		box.draw_center = state != "focus"
		box.set_border_width_all(2)
		box.content_margin_left = 8
		box.content_margin_right = 8
		control.add_theme_stylebox_override(state, box)
	control.add_theme_font_size_override("font_size", 16)

func action(x: int, width: int, title: String, callback: Callable):
	var button := Button.new()
	button.position = Vector2(x, 245)
	button.size = Vector2(width, 29)
	button.text = title
	style(button)
	button.add_theme_color_override("font_color", CREAM)
	button.pressed.connect(callback)
	buttons.append(button)
	add_child(button)

func select_font():
	font = FontFile.new()
	var path := "res://fonts/" + String(FACES[face]).replace(" ", "") + ".ttf"
	font.data = FileAccess.get_file_as_bytes(path)
	font.allow_system_fallback = false
	font.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	font.hinting = TextServer.HINTING_NONE
	font.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	font.oversampling = 1.0
	player.add_theme_font_override("font", font)
	for button in buttons:
		button.add_theme_font_override("font", font)
	buttons[0].text = FACES[face] + " >"
	queue_redraw()

func switch_face():
	face = 1 - face
	select_font()

func cycle_score():
	preset = (preset + 1) % SCORES.size()
	score = SCORES[preset]
	queue_redraw()

func _unhandled_key_input(event: InputEvent):
	if event.is_pressed() and not player.has_focus():
		match event.keycode:
			KEY_A, KEY_LEFT: step(-1)
			KEY_D, KEY_RIGHT: step(1)
			KEY_F: switch_face()
			KEY_S: cycle_score()

func step(direction: int):
	bunny = wrapi(bunny + 32 * direction, 16, 464)
	hop = 0.16
	if bunny == target:
		score = (score + 10) % 1000000
		target = wrapi(target + 160, 16, 464)
	queue_redraw()

func _process(delta: float):
	if hop > 0:
		hop = maxf(0, hop - delta)
		queue_redraw()

func box(x, y, w, h, color):
	draw_rect(Rect2(x,y,w,h), color)

func disc(x, y, radius, color):
	for j in range(-radius, radius + 1):
		var d := floori(sqrt(radius * radius - j * j))
		box(x-d, y+j, 2*d+1, 1, color)

func sprite(rows, x, y):
	for j in rows.size():
		for i in rows[j].length():
			var code = rows[j][i]
			if code != " ":
				box(x+2*i, y+2*j, 2, 2, PALETTE[code])

func landscape():
	var rng := RandomNumberGenerator.new()
	rng.seed = 207
	for y in 145:
		box(0, y, 480, 1, Color("24235a").lerp(Color("ff9a9e"), pow(y/145.0, 1.5)))
	for i in 68:
		var x := rng.randi_range(4, 476)
		var y := rng.randi_range(6, 100)
		if y < 67 and (x < 252 or x > 308):
			continue
		box(x,y,2,2,CREAM)
		if i % 8 == 0:
			box(x-2,y,6,2,CREAM)
			box(x,y-2,2,6,CREAM)
	disc(362,81,37,Color("ffbd953e"))
	disc(362,81,30,Color("ffbc86"))
	disc(362,81,28,CREAM)
	for i in 11:
		var x := rng.randi_range(0, 480)
		var y := rng.randi_range(66, 109)
		box(x-24, y, 56, 3, PINK)
		box(x-10, y-3, 32, 3, PINK)
	for layer in 2:
		var shade := Color("67588f") if layer == 0 else Color("423e75")
		for x in range(0,480,3):
			var y := 108 + 19 * layer + 2 * roundi(8*sin(x*.038+layer)+3*sin(x*.08))
			box(x,y,3,156-y,shade)
	for x in range(0,480,13):
		var peak := rng.randi_range(108, 141) - maxi(0, 45-mini(x,480-x))
		for y in range(peak,152,3):
			var width := 2 + (y-peak) % 15 + (y-peak)/5
			box(x-width,y,2*width,3,Color("20305a"))
	box(0,151,480,20,Color("283663"))
	box(0,151,480,4,MINT)
	box(0,155,480,4,Color("3aa29b"))
	for i in 68:
		var x := rng.randi_range(0,480)
		box(x,156,3,rng.randi_range(2,7),Color("3aa29b"))
		if i % 4 == 0:
			box(x,145,2,6,MINT)
			box(x-1,143,4,4,GOLD if i%8 else PINK)

func label(text, x, y, color, size_px = 16):
	draw_string(font, Vector2(x,y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, color)

func missing_glyph(text: String) -> String:
	# Combining marks may compose with the base even without a direct mapping.
	var line := TextLine.new()
	line.add_string(text, font, 16)
	var ts := TextServerManager.get_primary_interface()
	for glyph in ts.shaped_text_get_glyphs(line.get_rid()):
		if glyph.index == 0 or glyph.font_rid not in font.get_rids():
			return "Missing glyph: U+%04X" % text.unicode_at(glyph.start)
	return ""

func _draw():
	landscape()
	label("Moon Harvest", 18, 42, INK, 32)
	label("Moon Harvest", 18, 39, CREAM, 32)
	label("Собери звёзды!", 20, 62, CREAM)
	box(311,13,151,30,INK)
	label("Score",321,33,MINT)
	for i in 6:
		var digit := ("%06d" % score)[i]
		# Port's 1 is three pixels narrower. Pin the outer edges and
		# center the internal ones in their slots at this raster size.
		var offset: int = [0, 2, 2, 2, 2, 3][i] if face == 1 and digit == "1" else 0
		label(digit, 380 + 12*i + offset, 33, GOLD)
	sprite(STAR,target-9,120)
	sprite(RABBIT,bunny-15,123-roundi(9*sin(hop*PI/0.16)))
	box(0,171,480,117,INK)
	label("Name",18,201,MINT)
	var missing := missing_glyph(player.text)
	label(SAMPLE if missing.is_empty() else missing, 19,231,
		Color("c2bce5") if missing.is_empty() else PINK)
