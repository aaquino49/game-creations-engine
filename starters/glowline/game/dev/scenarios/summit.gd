extends RefCounted

static func setup(main: Node) -> void:
	var screen = main.get_node("ScreenRoot").get_child(0)
	screen.start(10)
	screen.action("hint")
