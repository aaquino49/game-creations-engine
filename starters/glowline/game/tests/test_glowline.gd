extends TestCase
const Board = preload("res://scripts/glow_board.gd")

func test_solve_all_boards() -> void:
	var b := Board.new()
	for level in Board.NAMES.size():
		b.setup(level)
		assert_true(not b.won())
		for step in b.tiles.size()*3:
			if b.won(): break
			var i := b.hint()
			assert_true(i >= 0)
			b.turn(i)
		assert_true(b.won(), "Level %d must have a solution" % level)
		assert_eq(b.power.size(),b.tiles.size())
		assert_eq(b.hint(),-1)
		b.undo()
		assert_true(not b.won())

func test_replay_and_undo() -> void:
	var b := Board.new()
	for level in Board.NAMES.size():
		b.setup(level)
		var original: Array[int] = b.tiles.duplicate()
		var i := b.hint()
		b.turn(i,-1)
		b.undo()
		assert_eq(b.tiles,original)
		assert_eq(b.moves,0)
		b.turn(-1)
		b.turn(b.tiles.size())
		assert_eq(b.moves,0)
		b.setup(level)
		assert_eq(b.tiles,original)

func test_rotation_wrap() -> void:
	for mask in range(1,16):
		assert_eq(Board.rotated(Board.rotated(mask,1),-1),mask)
		assert_eq(Board.rotated(mask,4),mask)

func test_daily_boards_are_shared_and_solvable() -> void:
	var b := Board.new()
	var replay := Board.new()
	for day in range(1,32):
		b.setup(8,20260100+day)
		replay.setup(8,20260100+day)
		assert_eq(b.tiles,replay.tiles)
		assert_true(not b.won())
		for step in 75:
			if b.won(): break
			b.turn(b.hint())
		assert_true(b.won())
