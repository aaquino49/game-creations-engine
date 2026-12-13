extends RefCounted


static func setup(_main: Node) -> void:
	var s = Game.current_screen
	s.steer(1)
	s.advance(0.15)
	assert(s.ship_x == 496)
	s.restart()
	for n in s.TARGET:
		s.drops.clear()
		s.drops.append(Vector3(2, 580, 1))
		s.advance(0.01)
	if s.phase != "won":
		push_error("Star delivery failed")
		return
	s.restart()
	for n in 3:
		s.drops.clear()
		s.drops.append(Vector3(2, 580, 0))
		s.advance(0.01)
	if s.phase != "lost":
		push_error("Shield depletion failed")
		return
	s.restart()
	print("STARFERRY CONTROLS PASSED")
