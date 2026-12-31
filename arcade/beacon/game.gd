extends "res://bay.gd"

# Stable creator-assigned names, in play order. The map supplies characters and English.
const ITEMS := ["sprout", "packet", "mushroom", "can", "flask", "bee", "key", "ribbon", "lantern"]
const LABELS_RU := {
	"sprout":"Росток", "packet":"Семена", "mushroom":"Звёздник",
	"can":"Лейка", "flask":"Роса", "bee":"Шмель",
	"key":"Ключ", "ribbon":"Лента", "lantern":"Фонарь",
}
const INKS := ["2a755e", "a34c3a", "b54354", "336e9a", "9151a1", "9e560a", "9b6117", "b64668", "486196"]
const LANG := Rect2i(553,26,57,24)
const USE := Rect2i(353,295,151,31)
const BACK := Rect2i(513,295,97,31)

var symbols: FontFile
var body: FontFile
var catalog: Dictionary
var labels: Dictionary
var russian := false
var cursor := 1
var pad := false
var history: Array[String] = []
var endings: Dictionary = {}
var probe
var checking := false
var stick := Vector2i.ZERO

func read_face(path: String) -> FontFile:
	var face := FontFile.new()
	face.data = FileAccess.get_file_as_bytes("res://fonts/" + path + ".ttf")
	face.allow_system_fallback = false
	face.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	face.hinting = TextServer.HINTING_NONE
	face.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	face.oversampling = 1.0
	return face

func load_assets() -> bool:
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://fonts/icons.json"))
	if not data is Dictionary or not data.has_all(["family","icons","map","sha256"]):
		return false
	catalog = data
	if FileAccess.get_sha256("res://fonts/MallowCache.ttf") != catalog.sha256:
		return false
	symbols = read_face("MallowCache")
	body = read_face("PortPicnic")
	for entry in catalog.icons:
		labels[entry.name] = entry.label
	for item in ITEMS:
		if not labels.has(item) or not catalog.map.has(item):
			return false
		if not symbols.has_char(catalog.map[item].unicode_at(0)):
			return false
	return symbols.get_font_name() == catalog.family and body.get_font_name() == "Port Picnic"

func _ready():
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if not load_assets():
		push_error("Stage the matching fonts and name map with stage.sh")
		get_tree().quit(1)
		return
	checking = "--check" in OS.get_cmdline_user_args()
	if checking:
		probe = load("res://check.gd").new()
		await probe.run(self)

func tile(i: int) -> Rect2i:
	return Rect2i(353 + (i % 3) * 89, 61 + (i / 3) * 76, 79, 68)

func choices() -> Array:
	match history.size():
		0: return ["sprout", "packet", "mushroom"]
		1: return ["can", "flask"]
		2: return ["bee"] if history[0] == "packet" else ["ribbon"]
		3: return ["key"]
		4: return ["lantern"]
	return []

func set_step():
	stage = history.size()
	plant = history[0] if stage > 0 else ""
	gold = stage > 1 and history[1] == "flask"
	ouch = 0
	hop = 0.5
	if stage == 5:
		endings[history[0] + history[1]] = true
	queue_redraw()

func pick():
	if stage == 5:
		history.clear()
		cursor = 1
	elif ITEMS[cursor] in choices():
		history.append(ITEMS[cursor])
	else:
		ouch = 1.2
		hop = 0
		queue_redraw()
		return
	set_step()

func undo():
	if history:
		cursor = ITEMS.find(history.pop_back())
		set_step()

func point(p: Vector2i, pressed: bool):
	if pressed:
		if LANG.has_point(p):
			russian = not russian
		elif USE.has_point(p):
			pick()
		elif BACK.has_point(p):
			undo()
	for i in ITEMS.size():
		if tile(i).has_point(p):
			if cursor != i:
				ouch = 0
			cursor = i
			if pressed and stage < 5:
				pick()

func move(dx: int, dy: int):
	cursor = wrapi(cursor % 3 + dx, 0, 3) + 3 * wrapi(cursor / 3 + dy, 0, 3)
	ouch = 0

func _input(event: InputEvent):
	if event is InputEventMouseMotion:
		point(event.position, false)
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		pad = false
		point(event.position, true)
	elif event is InputEventKey and event.pressed and not event.echo:
		pad = false
		match event.keycode:
			KEY_LEFT, KEY_A: move(-1,0)
			KEY_RIGHT, KEY_D: move(1,0)
			KEY_UP, KEY_W: move(0,-1)
			KEY_DOWN, KEY_S: move(0,1)
			KEY_L: russian = not russian
			KEY_BACKSPACE, KEY_Z, KEY_U: undo()
			KEY_ENTER, KEY_KP_ENTER, KEY_SPACE: pick()
	elif event is InputEventJoypadButton and event.pressed:
		pad = true
		match event.button_index:
			JOY_BUTTON_DPAD_LEFT: move(-1,0)
			JOY_BUTTON_DPAD_RIGHT: move(1,0)
			JOY_BUTTON_DPAD_UP: move(0,-1)
			JOY_BUTTON_DPAD_DOWN: move(0,1)
			JOY_BUTTON_A: pick()
			JOY_BUTTON_B: undo()
			JOY_BUTTON_X: russian = not russian
	elif event is InputEventJoypadMotion and event.axis in [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y]:
		var d := int(signf(event.axis_value)) if absf(event.axis_value) > 0.55 else 0
		if d != 0 and stick[event.axis] != d:
			pad = true
			if event.axis == JOY_AXIS_LEFT_X:
				move(d,0)
			else:
				move(0,d)
		stick[event.axis] = d
	queue_redraw()

func say(en: String, ru: String) -> String:
	return ru if russian else en

func lines() -> Array:
	var first := ""
	var clue := ""
	match stage:
		0:
			first = say("The ferry needs our beacon!", "Парому нужен наш маяк!")
			clue = say("What should we plant?\nEach grows a different light.", "Что посадим в горшок?\nУ всех растений свой свет.")
		1:
			first = say("One thirsty little friend!", "Наш малыш хочет пить!")
			clue = say("Water makes a blue light.\nSun dew makes a golden one.", "От воды свет будет синим,\nа от росы золотым.")
		2:
			if plant == "packet":
				first = say("The buds are opening!", "Бутоны раскрываются!")
				clue = say("Who can fly from bloom to\nbloom and carry the pollen?", "Кто умеет летать с цветка\nна цветок и носить пыльцу?")
			else:
				first = say("Oh! A gust of wind!", "Ой! Поднялся ветер!")
				clue = say("Let's tie our little friend\nto the stick with a bow.", "Привяжем малыша к палке.\nЧем завяжем бантик?")
		3:
			first = say("What a lovely glow!", "Какой чудесный свет!")
			clue = say("The lighthouse door is locked.\nHow can we get in?", "А дверь маяка заперта.\nЧем бы открыть замок?")
		4:
			first = say("We're in! One last thing.", "Открыто! Теперь за дело.")
			clue = say("What can hold the light\non the way up the stairs?", "В чём отнести наш свет\nна самый верх маяка?")
		5:
			first = say("The ferry made it home!", "Паром вернулся домой!")
			clue = say("Lights found this evening  ", "Собрано огней  ") + str(endings.size()) + "/6\n"
			clue += say("All six! You're a keeper!", "Все шесть! Вот это да!") if endings.size() == 6 else say("Try a new pair next time!", "Попробуем другую пару?")
	if ouch > 0:
		first = say("Hmm... Let's try again.", "Хм... Попробуем ещё раз.")
	return [first] + Array(clue.split("\n"))

func text_at(s: String, x: int, y: int, color: Color, size_px: int = 16, width: int = -1):
	var align := HORIZONTAL_ALIGNMENT_CENTER if width >= 0 else HORIZONTAL_ALIGNMENT_LEFT
	if checking:
		probe.ui_text(self,s,size_px,width if width >= 0 else (310-x if x < 330 else 545-x))
	draw_string(body, Vector2(x,y), s, align, width, size_px, color)

func button(r: Rect2i, s: String, hint: String, top: Color, shade: Color, ink: Color, size_px: int = 16):
	var x := r.position.x
	var y := r.position.y
	var w := r.size.x
	var h := r.size.y
	roundbox(x,y,w,h+3,5,INK)
	roundbox(x+2,y+2,w-4,h-1,4,shade)
	roundbox(x+2,y+2,w-4,h-4,4,top)
	var key_width := 17 if hint.length() == 1 else 47
	var key_x := x+w-7-key_width
	roundbox(key_x,y+h/2-8,key_width,17,3,INK)
	text_at(hint,key_x,y+h/2+4,CREAM,14,key_width)
	text_at(s,x+2,y+h/2+5,ink,size_px,w-key_width-8)

func symbol(item: String, cx: int, cy: int, ink: Color):
	var char: String = catalog.map[item]
	var w := symbols.get_string_size(char, HORIZONTAL_ALIGNMENT_LEFT, -1, 40).x
	draw_string(symbols, Vector2(cx - roundi(w/2),cy+14),char,HORIZONTAL_ALIGNMENT_LEFT,-1,40,ink)

func inventory():
	roundbox(338,17,287,330,12,Color("36243e94"))
	roundbox(338,13,287,330,12,INK)
	roundbox(341,16,281,324,10,Color("bb745b"))
	roundbox(341,16,281,320,10,Color("ffedbd"))
	roundbox(343,18,277,316,8,Color("d99669"))
	roundbox(344,19,275,314,7,Color("f8cb8e"))
	roundbox(344,19,275,34,7,CREAM)
	box(344,44,275,9,CREAM)
	box(344,53,275,2,Color("da936d"))
	text_at(say("Satchel","Сумка"),363,44,INK,22)
	var key := "X" if pad else "L"
	button(LANG, "EN" if russian else "RU",key, Color("f0cc9c"), Color("bb735a"), INK, 14)
	for i in ITEMS.size():
		var r := tile(i)
		var x := r.position.x
		var y := r.position.y
		var name_id: String = ITEMS[i]
		var used := name_id in history
		var focus := i == cursor and stage < 5
		var base := Color("ffe7ab") if focus else Color("fff8dc")
		var accent := Color("995955")
		var ink := Color(INKS[i])
		if used:
			base = Color("e4b88d")
			ink = Color("8c665a")
		if focus:
			x += roundi(2 * sin(ouch * 44)) if ouch > 0.8 else 0
			roundbox(x-3,y-3,85,76,7,INK)
			roundbox(x-1,y-1,81,72,6,Color("e15759") if ouch > 0 else Color("ff9e35"))
			y -= 1
		else:
			roundbox(x,y,79,71,5,accent)
			roundbox(x+1,y+1,77,69,4,Color("d49172"))
		roundbox(x+2,y+2,75,65,3,base)
		symbol(name_id,x+39,y+25,ink)
		var label: String = LABELS_RU[name_id] if russian else labels[name_id]
		text_at(label,x,y+58,INK if not used else Color("705145"),14,79)
		if used:
			disc(x+68,y+11,8,Color("2f7067"))
			for d in 3:
				box(x+63+d,y+10+d,2,3,CREAM)
			for d in 6:
				box(x+66+d,y+13-d,2,3,CREAM)
		if focus:
			star(x+5,y+7,4,Color("ffad31"))
			star(x+73,y+60,4,Color("ffad31"))
	var use := say("Use","Взять") if stage < 5 else say("Again","Заново")
	button(USE,use,"A" if pad else "Enter",Color("4b9480"),Color("2e6766"),CREAM)
	button(BACK,say("Undo","Назад"),"B" if pad else "U",Color("ffefc9") if history else Color("e5b88e"),Color("b87a64"),INK)

func dialogue():
	var title := say("Beacon Bay","Бухта огней")
	text_at(title,21,43,INK,32)
	var end := 31 + roundi(body.get_string_size(title,HORIZONTAL_ALIGNMENT_LEFT,-1,32).x)
	star(end,28,5,YELLOW)
	star(end+7,20,2,CREAM)
	text_at(title,21,40,CREAM,32)
	roundbox(15,250,309,97,10,Color("36243e94"))
	roundbox(15,246,309,97,10,INK)
	roundbox(18,249,303,91,8,Color("d29770"))
	roundbox(18,249,303,87,8,CREAM)
	roundbox(29,234,78,26,7,INK)
	roundbox(31,236,74,22,5,Color("bf4e48"))
	text_at(say("Otto","Отто"),29,252,CREAM,16,78)
	for i in 5:
		disc(240+15*i,248,6,INK)
		disc(240+15*i,248,4,Color("ffd153") if i < stage else Color("9b7261"))
	var script_lines := lines()
	for i in 3:
		text_at(script_lines[i],32,280+i*22,Color("863c45") if i == 0 else INK,17)

func _process(delta: float):
	if not checking:
		tick += delta
		hop = maxf(0, hop - delta)
		ouch = maxf(0, ouch - delta)
		queue_redraw()

func _draw():
	if not body:
		return
	# Submit the background texture first, then update its pixels before the frame renders.
	draw_texture(paint,Vector2.ZERO)
	scene()
	inventory()
	dialogue()
	paint.update(field)
