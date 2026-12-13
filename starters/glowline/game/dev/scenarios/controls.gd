extends RefCounted
## Exercise UI actions on a real scene without touching the player's save file.
static func setup(main: Node) -> void:
	var screen = main.get_node("ScreenRoot").get_child(0)
	var board = screen.board
	var initial = board.tiles.duplicate()
	var packet := InputEventMouseButton.new()
	packet.pressed = true
	packet.position = screen.offset() + Vector2(696,184) * screen.zoom()
	packet.button_index = MOUSE_BUTTON_LEFT
	screen._input(packet)
	if board.moves != 1: return fail("left click")
	packet.button_index = MOUSE_BUTTON_RIGHT
	screen._input(packet)
	if board.tiles != initial: return fail("reverse")
	var key := InputEventKey.new()
	key.pressed = true
	key.keycode = KEY_U
	screen._input(key)
	if board.moves != 1: return fail("undo")
	key.keycode = KEY_R
	screen._input(key)
	if board.tiles != initial or board.moves != 0: return fail("reset")
	for i in 12:
		if board.won(): break
		key.keycode = KEY_H
		screen._input(key)
		key.keycode = KEY_SPACE
		screen._input(key)
	if not board.won(): return fail("hint solve")
	key.keycode = KEY_ENTER
	screen._input(key)
	if board.level != 1: return fail("advance")
	screen.rotate_tile(board.hint(),1)
	var puzzle = board.tiles.duplicate()
	screen.action("daily")
	board = screen.board
	var today = board.tiles.duplicate()
	if screen.date.is_empty() or board.side != 5: return fail("daily mode")
	screen.rotate_tile(board.hint(),1)
	screen.action("reset")
	if board.tiles != today: return fail("daily reset")
	for n in 75:
		if board.won(): break
		screen.rotate_tile(board.hint(),1)
	if not board.won() or not screen.stats.has_section_key("best",screen.score_key()): return fail("daily score")
	if screen.stats.has_section_key("best","8"): return fail("daily overwrote campaign")
	screen.action("continue")
	board = screen.board
	if board.level != 1 or not screen.date.is_empty(): return fail("return to campaign")
	if board.tiles != puzzle or board.moves != 1: return fail("campaign moves")
	screen.action("sound")
	screen.action("motion")
	var path := "user://controls_%s.cfg" % OS.get_process_id()
	screen.save_progress(path)
	screen.start(5)
	screen.load_progress(path)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	if board.level != 1 or not screen.muted or not screen.still: return fail("load preferences")
	if not screen.stats.has_section_key("best","0"): return fail("save score")
	print("GLOWLINE CONTROLS PASSED")

static func fail(message: String) -> void:
	push_error("Glowline controls failed: "+message)
	Engine.get_main_loop().quit(1)
