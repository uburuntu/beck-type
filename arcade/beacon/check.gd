extends RefCounted

var failed := false
var checked: Dictionary = {}
var captures := false
var ts := TextServerManager.get_primary_interface()

func check(ok: bool, message: String):
	if not ok:
		failed = true
		push_error(message)

func shape(face: FontFile, text: String, size: int) -> float:
	var line := TextLine.new()
	line.add_string(text,face,size)
	for g in ts.shaped_text_get_glyphs(line.get_rid()):
		check(g.index > 0 and g.font_rid in face.get_rids(), "fallback or missing glyph in " + text)
	return line.get_line_width()

func ui_text(game, text: String, size: int, width: int):
	var key := [text, size, width]
	if key in checked:
		return
	checked[key] = true
	var advance := shape(game.body,text,size)
	check(advance <= width,"text overflows %d > %d for %s" % [advance,width,text])

func faces(game):
	print("Text server: ", ts.get_name())
	for face in [game.symbols, game.body]:
		check(not face.allow_system_fallback and face.fallbacks.is_empty(), "fallback enabled")
		print(face.get_font_name(), " fallback off")
	check(not game.symbols.has_char(65),"unexpected text face in symbol slot")
	check(not game.symbols.has_char(0xe129),"unexpected tenth symbol")
	check(not game.body.has_char(0x04d8),"expected an unsupported letter")
	check(game.catalog.map.size() == 9, "expected nine symbols")
	var strip := ""
	for item in game.catalog.icons:
		var s: String = game.catalog.map[item.name]
		var cp := s.unicode_at(0)
		check(s.length() == 1 and item.code == "U+%04X" % cp,"wrong code " + item.name)
		check(game.symbols.has_char(cp) and not game.body.has_char(cp),"coverage " + item.name)
		check(not strip.contains(s), "duplicate code " + item.name)
		check(item.advance == 840 and shape(game.symbols,s,40) == 34,"advance " + item.name)
		strip += s
		print(item.name," ",item.code," ",item.label," ",item.advance," units -> ",shape(game.symbols,s,40)," px")
	var strip_width := shape(game.symbols,strip,40)
	print("One line of 9 icons: ",strip_width," px")
	check(strip_width == roundi(9 * 840 * 40 / 1000.0), "unexpected strip width")
	check(shape(game.symbols,strip,50) == 378, "50 px integral advance")
	for label in ["MallowCache.ttf", "RIGHTS.txt", "PortPicnic.ttf", "PortPicnic-OFL.txt"]:
		check(FileAccess.file_exists("res://fonts/" + label),"missing " + label)

func press(game, code: Key):
	var key := InputEventKey.new()
	key.keycode = code
	key.pressed = true
	game.get_viewport().push_input(key,true)

func pad(game, code: JoyButton):
	var button := InputEventJoypadButton.new()
	button.button_index = code
	button.pressed = true
	game.get_viewport().push_input(button,true)

func click(game, pos: Vector2):
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.pressed = true
	event.position = pos
	game.get_viewport().push_input(event,true)

func touch_item(game, item: String):
	click(game,game.tile(game.ITEMS.find(item)).get_center())

func snap(game, stem: String):
	game.ouch = 0
	game.hop = 0
	game.queue_redraw()
	if DisplayServer.get_name() == "headless":
		for line in game.lines():
			ui_text(game,line,17,278)
		return
	await RenderingServer.frame_post_draw
	if not captures or stem.is_empty():
		return
	var img: Image = game.get_viewport().get_texture().get_image()
	check(img.get_size() == Vector2i(640,360),"viewport dimensions")
	check(img.save_png("res://proof/"+stem+".png") == OK,"write "+stem)
	if stem == "satchel":
		var ink_counts := {}
		for i in 9:
			var crop: Rect2i = game.tile(i)
			var pixels := 0
			for y in range(5,44):
				for x in range(15,63):
					var p: Vector2i = crop.position + Vector2i(x,y)
					if img.get_pixelv(p).is_equal_approx(Color(game.INKS[i])):
						pixels += 1
			ink_counts[game.ITEMS[i]] = pixels
			check(pixels > 100,"empty cell " + game.ITEMS[i])
		print("Ink pixels by name: ",ink_counts)
		if "--screen" in OS.get_cmdline_user_args():
			# Explicit opt-in on a dedicated X11 display only.
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var rect := Rect2i(DisplayServer.window_get_position(),DisplayServer.window_get_size())
			var screen := DisplayServer.screen_get_image(0).get_region(rect)
			var expected := img.duplicate()
			expected.resize(1280,720,Image.INTERPOLATE_NEAREST)
			screen.convert(Image.FORMAT_RGB8)
			expected.convert(Image.FORMAT_RGB8)
			check(screen.get_data() == expected.get_data(),"2x screen differs from viewport")
			if not failed:
				check(screen.save_png("res://proof/satchel-2x.png") == OK,"screen capture")
				print("Screen matches 2x viewport")

func stick(game, axis: JoyAxis, value: float):
	var motion := InputEventJoypadMotion.new()
	motion.axis = axis
	motion.axis_value = value
	game.get_viewport().push_input(motion,true)

func run(game):
	captures = "--proof" in OS.get_cmdline_user_args()
	if captures:
		check(DisplayServer.get_name() != "headless","capture requires a display")
		check(DirAccess.make_dir_recursive_absolute("res://proof") == OK,"proof folder")
	faces(game)
	await snap(game,"satchel")
	if "--only-first" in OS.get_cmdline_user_args():
		game.get_tree().quit(1 if failed else 0)
		return
	stick(game,JOY_AXIS_LEFT_X,0.97)
	stick(game,JOY_AXIS_LEFT_X,0.98)
	check(game.cursor == 2,"stick detent")
	stick(game,JOY_AXIS_LEFT_X,0)
	stick(game,JOY_AXIS_LEFT_X,-0.81)
	check(game.cursor == 1,"stick reverse")
	press(game,KEY_LEFT)
	check(game.cursor == 0,"keyboard navigation")
	press(game,KEY_LEFT)
	check(game.cursor == 2,"horizontal wrap")
	pad(game,JOY_BUTTON_DPAD_UP)
	check(game.cursor == 8,"vertical wrap")
	pad(game,JOY_BUTTON_A)
	check(game.stage == 0 and game.ouch > 0,"wrong item")
	ui_text(game,game.lines()[0],17,278)
	pad(game,JOY_BUTTON_X)
	check(game.russian,"gamepad locale")
	ui_text(game,game.lines()[0],17,278)
	pad(game,JOY_BUTTON_DPAD_DOWN)
	pad(game,JOY_BUTTON_A)
	check(game.plant == "mushroom","gamepad choice")
	pad(game,JOY_BUTTON_B)
	check(game.stage == 0,"gamepad undo")
	press(game,KEY_ENTER)
	press(game,KEY_DOWN)
	press(game,KEY_LEFT)
	press(game,KEY_SPACE)
	check(game.gold and game.stage == 2,"keyboard choices")
	press(game,KEY_U)
	check(game.stage == 1,"keyboard undo")
	click(game,game.BACK.get_center())
	check(game.stage == 0,"pointer undo")
	click(game,game.LANG.get_center())
	check(not game.russian,"pointer locale")
	for plant in ["packet", "sprout", "mushroom"]:
		for liquid in ["can", "flask"]:
			var helper := "bee" if plant == "packet" else "ribbon"
			for item in [plant,liquid,helper,"key","lantern"]:
				touch_item(game,item)
				check(game.history.back() == item,"picker " + item)
				var title := ""
				if plant == "packet" and liquid == "can" and game.stage == 5:
					title = "home"
				await snap(game,title)
				press(game,KEY_L)
				check(game.russian,"keyboard locale")
				if plant == "mushroom" and liquid == "flask" and game.stage == 4:
					pad(game,JOY_BUTTON_DPAD_RIGHT)
					pad(game,JOY_BUTTON_DPAD_RIGHT)
					await snap(game,"beacon-ru")
				else:
					await snap(game,"")
				press(game,KEY_L)
			check(game.stage == 5,"route failed")
			click(game,game.USE.get_center())
			check(game.stage == 0,"replay")
	check(game.endings.size() == 6,"endings")
	print("Verified 6 paths, two locales and ", checked.size(), " text runs. Errors: ",failed)
	game.get_tree().quit(1 if failed else 0)
