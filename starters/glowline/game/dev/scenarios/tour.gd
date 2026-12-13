extends RefCounted
## Deterministic guided playthrough for visual review and movie capture.
static func setup(main: Node) -> void:
	var screen = main.get_node("ScreenRoot").get_child(0)
	var tree := main.get_tree()
	for frame in 410:
		await tree.process_frame
		if frame == 32:
			screen.action("hint")
		if frame in [56, 86, 116, 212, 236, 260, 284, 336, 356, 376]:
			var b = screen.board
			var i: int = b.hint()
			if i >= 0:
				var step := -1 if b.rotated(b.tiles[i],-1) == b.goal[i] else 1
				screen.rotate_tile(i,step)
		if frame == 168:
			screen.start(4)
		if frame == 193 or frame == 317:
			screen.action("hint")
		if frame == 300:
			screen.start(10)
