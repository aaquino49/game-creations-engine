extends RefCounted
## Each bit is a connector, clockwise from north. The generator grows a
## spanning tree before scrambling, so every layout has a known solution.
const DIRECTIONS := [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]
const NAMES := ["First light", "Pine ridge", "Silver brook", "Mirror lake",
	"Quiet passage", "Copper cliff", "Northern trail", "Windfall",
	"Frost bridge", "Blue summit", "Star harbor", "Daybreak"]
var level: int
var side: int
var source: int
var moves := 0
var tiles: Array[int] = []
var goal: Array[int] = []
var power := {}
var history: Array[Vector2i] = []

func neighbor(i: int, d: int) -> int:
	var point := Vector2i(i % side, i / side) + Vector2i(DIRECTIONS[d])
	if point.x < 0 or point.x >= side or point.y < 0 or point.y >= side:
		return -1
	return point.x + point.y * side

static func rotated(mask: int, steps: int) -> int:
	var n := posmod(steps, 4)
	return ((mask << n) | (mask >> (4 - n))) & 15

func setup(index: int, daily_seed := 0) -> void:
	level = clampi(index, 0, NAMES.size() - 1)
	side = 3 + level / 3
	source = (side / 2) * side + (side - 1) / 2
	moves = 0
	history.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = daily_seed if daily_seed > 0 else 5007 + level * 197
	goal.resize(side * side)
	goal.fill(0)
	var connected: Array[int] = [source]
	while connected.size() < goal.size():
		var edges: Array[Vector2i] = []
		for i in connected:
			for d in 4:
				var next := neighbor(i, d)
				if next >= 0 and next not in connected:
					edges.append(Vector2i(i,d))
		var edge := edges[rng.randi_range(0,edges.size()-1)]
		var target := neighbor(edge.x,edge.y)
		goal[edge.x] |= 1 << edge.y
		goal[target] |= 1 << ((edge.y+2)%4)
		connected.append(target)
	tiles = goal.duplicate()
	var choices: Array[int] = []
	for i in goal.size():
		if goal[i] != 15:
			choices.append(i)
	for j in mini(choices.size(), 3 + level*2):
		var i := choices.pop_at(rng.randi_range(0,choices.size()-1)) as int
		var turns := rng.randi_range(1,3) if level > 0 else 3
		tiles[i] = rotated(goal[i],turns)
		if tiles[i] == goal[i]:
			tiles[i] = rotated(goal[i],1)
	refresh()

func refresh() -> void:
	power.clear()
	power[source] = true
	var pending: Array[int] = [source]
	while not pending.is_empty():
		var i: int = pending.pop_back()
		for d in 4:
			if tiles[i] & (1 << d):
				var n := neighbor(i,d)
				if n >= 0 and not power.has(n) and tiles[n] & (1 << ((d+2)%4)):
					power[n] = true
					pending.append(n)

func won() -> bool:
	return not tiles.is_empty() and power.size() == tiles.size()

func turn(i: int, direction := 1) -> void:
	if i < 0 or i >= tiles.size() or tiles[i] == 15 or won():
		return
	history.append(Vector2i(i, tiles[i]))
	tiles[i] = rotated(tiles[i], direction)
	moves += 1
	refresh()

func undo() -> void:
	if history.is_empty():
		return
	var change: Vector2i = history.pop_back()
	tiles[change.x] = change.y
	moves -= 1
	refresh()

func hint() -> int:
	for i in tiles.size():
		if tiles[i] != goal[i] and power.has(i):
			return i
	for i in tiles.size():
		if tiles[i] != goal[i]:
			return i
	return -1
