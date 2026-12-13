extends Control

const TARGET := 12
const GOLD := Color("ffdb75")
const MINT := Color("6bf3db")
const ROSE := Color("ff7791")
const INK := Color("10132f")
var lane := 2
var ship_x := 640.0
var cargo := 0
var shields := 3
var phase := "ready"
var drops: Array[Vector3] = []
var clock := 0.0
var next_drop := 0.0
var pulse := 0.0
var flash := MINT


func open(_args: Dictionary) -> void:
	pass


func _ready() -> void:
	Engine.max_fps = 60
	restart()
	phase = "ready"


func restart() -> void:
	lane = 2
	ship_x = 640.0
	shields = 3
	cargo = 0
	next_drop = 0.7
	pulse = 0.0
	drops = [Vector3(2, 325, 1), Vector3(1, 195, 0), Vector3(4, 120, 1)]
	phase = "flying"


func steer(to: int) -> void:
	if phase == "ready":
		phase = "flying"
	if phase == "flying":
		lane = clampi(to, 0, 4)


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_ESCAPE: Game.request_quit()
			KEY_R: restart()
			KEY_LEFT, KEY_A: steer(lane - 1)
			KEY_RIGHT, KEY_D: steer(lane + 1)
			KEY_SPACE, KEY_ENTER:
				if phase == "flying":
					phase = "paused"
				elif phase in ["paused", "ready"]:
					phase = "flying"
				else:
					restart()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if phase in ["won", "lost"]:
			restart()
		elif phase == "paused":
			phase = "flying"
		else:
			var px: float = (event.position.x - size.x * 0.5) / zoom()
			steer(roundi(px / 144.0) + 2)


func zoom() -> float:
	return minf(size.x / 1280.0, size.y / 720.0)


func advance(dt: float) -> void:
	ship_x = move_toward(ship_x, 352.0 + lane * 144, 1250 * dt)
	next_drop -= dt
	if next_drop <= 0:
		next_drop = maxf(0.48, 0.82 - cargo * 0.027)
		drops.append(Vector3(randi_range(0, 4), 80, 1 if randf() > 0.32 else 0))
	for i in range(drops.size() - 1, -1, -1):
		var d := drops[i]
		d.y += (185 + cargo * 14) * dt
		drops[i] = d
		if d.y >= 558 and d.y <= 630 and absf(352 + d.x * 144 - ship_x) < 48:
			drops.remove_at(i)
			pulse = 0.35
			if d.z > 0:
				cargo += 1
				flash = GOLD
				if cargo == TARGET:
					phase = "won"
					return
			else:
				shields -= 1
				flash = ROSE
				if shields == 0:
					phase = "lost"
					return
		elif d.y > 690:
			drops.remove_at(i)


func _process(dt: float) -> void:
	clock += dt
	pulse = maxf(0, pulse - dt)
	if phase == "flying":
		advance(minf(dt, 0.08))
	queue_redraw()


func label(text: String, y: float, px: int, tint: Color = Color.WHITE) -> void:
	draw_string(ThemeDB.fallback_font, Vector2(0, y), text, HORIZONTAL_ALIGNMENT_CENTER, 1280, px, tint)


func gem(pos: Vector2, radius: float, tint: Color, points: int) -> void:
	var poly := PackedVector2Array()
	for i in points * 2:
		poly.append(pos + Vector2.UP.rotated(i * PI / points) * radius * (1.0 if i % 2 == 0 else 0.45))
	draw_colored_polygon(poly, tint)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), INK)
	draw_set_transform(size / 2 - Vector2(640, 360) * zoom(), 0, Vector2.ONE * zoom())
	for i in 180:
		var v := Vector2(i * 277 % 1280, fmod(i * 73 + clock * (8 + i % 20), 720))
		draw_circle(v, 1 + i % 2, Color(0.72, 0.83, 1, 0.24 + sin(clock + i) * 0.18))
	for p in [Vector2(105, 230), Vector2(1180, 458)]:
		draw_circle(p, 92, Color("282552"))
		draw_circle(p + Vector2(-17, 8), 78, Color("40376e"))
		draw_set_transform(size / 2 + (p - Vector2(640, 360)) * zoom(), -0.32, Vector2(1, 0.21) * zoom())
		draw_arc(Vector2.ZERO, 132, 0, TAU, 80, Color("897ce2"), 9, true)
		draw_set_transform(size / 2 - Vector2(640, 360) * zoom(), 0, Vector2.ONE * zoom())
	for i in 5:
		var x := 352 + 144 * i
		draw_rect(Rect2(x - 69, 92, 138, 552), Color("24415991") if i == lane else Color("28285c66"))
		draw_line(Vector2(x - 67, 644), Vector2(x + 67, 644), MINT if i == lane else Color("414d7d"), 3)
	for d in drops:
		var pos := Vector2(352 + 144 * d.x, d.y)
		var tint := GOLD if d.z > 0 else ROSE
		draw_circle(pos, 37 + sin(clock * 4 + d.x) * 3, Color(tint, 0.12))
		gem(pos, 27, tint, 5 if d.z > 0 else 9)
		if d.z == 0:
			draw_circle(pos, 8, INK)
	var ship := Vector2(ship_x, 596)
	if pulse > 0:
		draw_arc(ship, 82 - pulse * 120, 0, TAU, 48, Color(flash, pulse * 2.8), 4)
	gem(ship + Vector2(0, 19), 16 + sin(clock * 22) * 4, GOLD, 4)
	draw_colored_polygon(PackedVector2Array([ship + Vector2(-46, 15), ship - Vector2(0, 38), ship + Vector2(46, 15), ship]), MINT)
	draw_circle(ship - Vector2(0, 10), 10, INK)
	label("S T A R    F E R R Y", 57, 29, MINT)
	draw_string(ThemeDB.fallback_font, Vector2(284, 56), "Cargo  %02d / %d" % [cargo, TARGET], 0, -1, 22, GOLD)
	for n in 3:
		gem(Vector2(912 + n * 34, 47), 13, ROSE if n < shields else Color("494265"), 4)
	label("Move with arrows or click a lane      /      Space to pause      /      R to restart", 691, 19, Color("b9bfea"))
	if phase != "flying":
		draw_rect(Rect2(272, 370, 736, 134), Color("0b1028f5"))
		var titles := {"ready":"Bring 12 stars home", "won":"Delivery complete!", "lost":"Out of shields", "paused":"Flight paused"}
		label(titles[phase], 427, 36)
		label("Catch gold, avoid pink. Press Space or click to fly." if phase == "ready" else "Press Space or click to continue", 469, 21, MINT)
