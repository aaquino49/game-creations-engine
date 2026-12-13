extends RefCounted

static func setup(main: Node) -> void:
	var screen = main.get_node("ScreenRoot").get_child(0)
	screen.start(4)
	for n in 120:
		if screen.board.won(): break
		screen.rotate_tile(screen.board.hint(),1)
