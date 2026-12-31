extends RefCounted

const REQUIRED := " ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя0123456789!:-"
var failed := false

func check(ok: bool, message: String):
	if not ok:
		failed = true
		push_error(message)

func run(game):
	var window: Window = game.get_window()
	var scale := window.size.x / 480
	check(window.size == scale * Vector2i(480,288) and scale in [1,2], "resolution")
	check(game.texture_filter == CanvasItem.TEXTURE_FILTER_NEAREST, "filter")
	var ts := TextServerManager.get_primary_interface()
	print("Testing ", window.size, " ", ts.get_name())
	for i in 2:
		var f: FontFile = game.font
		check(not f.allow_system_fallback and f.fallbacks.is_empty(), "system fallback")
		check(f.antialiasing == TextServer.FONT_ANTIALIASING_NONE and
			f.hinting == TextServer.HINTING_NONE and f.oversampling == 1 and
			f.subpixel_positioning == TextServer.SUBPIXEL_POSITIONING_DISABLED, "rasterizer")
		check(f.get_font_name() == game.FACES[i] and game.player.get_theme_font("font") == f, "face")
		for c in REQUIRED:
			check(f.has_char(c.unicode_at(0)), "missing " + c)
		check(not f.has_char(0x04d8), "expected missing Ә")
		for s in ["Алёна","Але\u0308на","Юля-Ёж", "Max Fox", game.SAMPLE, "Собери звёзды!", "Олег и Паша"]:
			game.player.text = s
			check(game.player.text == s, "input changed")
			check(game.missing_glyph(s).is_empty(), "false warning for " + s)
			if s in ["Алёна", "Але\u0308на"]:
				await capture(game, "%d-%d-name%d" % [scale,i,s.length()])
			var line := TextLine.new()
			line.add_string(s, f, 16)
			for glyph in ts.shaped_text_get_glyphs(line.get_rid()):
				check(glyph.index != 0 and glyph.font_rid in f.get_rids(), "shaping " + s)
		for value in game.SCORES:
			check(game.score == value, "score cycle")
			await capture(game, "%d-%d-%06d" % [scale, i, value])
			game.buttons[1].pressed.emit()
		game.player.text = "Әлия"
		check(game.missing_glyph(game.player.text).ends_with("04D8"), "missing warning")
		await capture(game, "%d-%d-gap" % [scale,i])
		game.buttons[0].pressed.emit()
	for j in 3:
		game.step(1)
	check(game.score == 105090, "catch")
	game.get_tree().quit(1 if failed else 0)

func capture(game, stem):
	game.queue_redraw()
	for tick in 3:
		await RenderingServer.frame_post_draw
	var bounds := Rect2i(DisplayServer.window_get_position(), DisplayServer.window_get_size())
	var image := DisplayServer.screen_get_image(0).get_region(bounds)
	check(image != null and image.get_size() == bounds.size, "screen capture")
	if image:
		check(image.save_png("res://captures/" + stem + ".png") == OK, "save")
