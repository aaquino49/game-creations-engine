extends Control
## Glowline | all dimensions below are in the 1280 x 720 design space.
const Board = preload("res://scripts/glow_board.gd")
const GOLD := Color("#ffd185")
const LIGHT := Color("#ffefbd")
const WHITE := Color("#e4faf6")
const MINT := Color("#6ae0ce")
const MUTED := Color("#9abcc4")
const ORIGIN := Vector2(608, 96)
const WIDTH := 528.0
const SAVE := "user://glowline.cfg"
var board := Board.new()
var stats := ConfigFile.new()
var clock := 0.0
var hover := -1
var focus := -1
var hinted := -1
var hover_action := ""
var muted := false
var still := false
var date := ""
var campaign := 0
var suspended: Board
var last_turn := -1
var turn_at := -1.0
var turn_sign := 1
var buttons := {}
var boxes := {}
var sounds := {}
var audio := AudioStreamPlayer.new()
var bold := FontVariation.new()

func _ready() -> void:
	Engine.max_fps = 60
	bold.base_font = ThemeDB.fallback_font
	bold.variation_embolden = 0.65
	add_child(audio)
	if not DevTools.is_automated() and FileAccess.file_exists(SAVE):
		load_progress(SAVE)
	else:
		start(0)

func load_progress(path: String) -> void:
	stats.clear()
	if stats.load(path) != OK:
		stats.clear()
	muted = stats.get_value("prefs","muted",false)
	still = stats.get_value("prefs","still",false)
	start(stats.get_value("prefs","level",0))

func save_progress(path := SAVE) -> void:
	if DevTools.is_automated() and path == SAVE:
		return
	stats.set_value("prefs","level",campaign)
	stats.set_value("prefs","muted",muted)
	stats.set_value("prefs","still",still)
	stats.save(path)

func score_key() -> String:
	return str(board.level) if date.is_empty() else "daily-" + date

func start(i: int, day := "") -> void:
	date = day
	if date.is_empty():
		if suspended != null and i == campaign:
			board = suspended
		else:
			board.setup(i)
		suspended = null
		campaign = board.level
	else:
		if suspended == null:
			suspended = board
			board = Board.new()
		board.setup(8, int(day.replace("-","")))
	hinted = -1
	last_turn = -1
	focus = -1
	hover = -1
	save_progress()
	queue_redraw()

func tone(note: int) -> void:
	if muted or DevTools.is_automated():
		return
	if not sounds.has(note):
		var stream := AudioStreamWAV.new()
		stream.format = AudioStreamWAV.FORMAT_16_BITS
		stream.mix_rate = 22050
		var bytes := PackedByteArray()
		var length := 11025 if note == 12 else 4200
		bytes.resize(length * 2)
		for n in length:
			var t := n / 22050.0
			var angle := TAU * t * 293.66 * pow(2.0,note/12.0)
			var wave := sin(angle) + 0.25*sin(angle*2.0)
			if note == 12:
				wave += 0.55 * sin(angle*1.5)
			bytes.encode_s16(2*n,int(4300 * wave * minf(t*150,1) * pow(1.0-n/float(length),3)))
		stream.data = bytes
		sounds[note] = stream
	audio.stream = sounds[note]
	audio.play()

func rotate_tile(i: int, direction: int) -> void:
	var before := board.moves
	var lit := board.power.size()
	board.turn(i,direction)
	if before == board.moves:
		return
	hinted = -1
	last_turn = i
	turn_at = clock
	turn_sign = direction
	if board.won():
		var key := score_key()
		var best := int(stats.get_value("best",key,999999))
		stats.set_value("best",key,mini(best, board.moves))
		save_progress()
		tone(12)
	else:
		tone(7 if board.power.size() > lit else 0)
	queue_redraw()

func action(which: String) -> void:
	match which:
		"next","continue": start((board.level+1) % Board.NAMES.size() if date.is_empty() else campaign)
		"prev": start(posmod(board.level-1,Board.NAMES.size()))
		"daily":
			if date.is_empty():
				start(campaign,Time.get_date_string_from_system(true))
			else:
				start(campaign)
		"reset": start(board.level,date)
		"undo":
			board.undo()
			last_turn = -1
			hinted = -1
		"hint":
			hinted = board.hint()
			focus = hinted
		"sound":
			muted = not muted
			save_progress()
		"motion":
			still = not still
			save_progress()
	tone(4)
	queue_redraw()

func zoom() -> float:
	return minf(size.x/1280.0,size.y/720.0)

func offset() -> Vector2:
	return (size-Vector2(1280,720)*zoom())/2.0

func tile_at(pos: Vector2) -> int:
	if not Rect2(ORIGIN,Vector2.ONE*WIDTH).has_point(pos):
		return -1
	var cell := Vector2i((pos-ORIGIN)/(WIDTH/board.side))
	return cell.x + cell.y*board.side

func _input(e: InputEvent) -> void:
	if e is InputEventMouse or e is InputEventScreenTouch:
		var pos: Vector2 = (e.position-offset())/zoom()
		hover = tile_at(pos)
		hover_action = ""
		for key in buttons:
			if buttons[key].has_point(pos):
				hover_action = key
		queue_redraw()
		if e is InputEventMouseMotion or not e.pressed:
			return
		if e is InputEventMouseButton and e.button_index not in [MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT]:
			return
		if hover_action != "":
			action(hover_action)
		elif hover >= 0:
			focus = -1
			rotate_tile(hover,-1 if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_RIGHT else 1)
	elif e is InputEventKey and e.pressed and not e.echo:
		match e.keycode:
			KEY_R: action("reset")
			KEY_H: action("hint")
			KEY_U,KEY_Z: action("undo")
			KEY_M: action("sound")
			KEY_D: action("daily")
			KEY_PAGEUP: action("prev" if date.is_empty() else "daily")
			KEY_PAGEDOWN: action("next")
			KEY_ESCAPE: Game.request_quit()
			KEY_SPACE,KEY_ENTER:
				if board.won():
					action("next")
				else:
					rotate_tile(focus if focus >= 0 else board.source,-1 if e.shift_pressed else 1)
			KEY_UP,KEY_RIGHT,KEY_DOWN,KEY_LEFT:
				var d := [KEY_UP,KEY_RIGHT,KEY_DOWN,KEY_LEFT].find(e.keycode)
				if focus < 0:
					focus = board.source
				else:
					var to := board.neighbor(focus,d)
					if to >= 0: focus = to
				hover = -1
				queue_redraw()

func _process(delta: float) -> void:
	if not still:
		clock += delta
		queue_redraw()

func panel(rect: Rect2, color: Color, radius: int, border := Color.TRANSPARENT) -> void:
	var key := [color, radius, border]
	if not boxes.has(key):
		var style := StyleBoxFlat.new()
		style.bg_color = color
		style.set_corner_radius_all(radius)
		if border.a > 0:
			style.set_border_width_all(2)
			style.border_color = border
		boxes[key] = style
	draw_style_box(boxes[key],rect)

func label(text: String, x: float, y: float, px: int, color: Color, width := -1.0, heavy := false) -> void:
	draw_string(bold if heavy else ThemeDB.fallback_font,Vector2(x,y),text,
		HORIZONTAL_ALIGNMENT_CENTER if width > 0 else HORIZONTAL_ALIGNMENT_LEFT,width,px,color)

func glow(at: Vector2,r: float,col: Color) -> void:
	for j in 7:
		draw_circle(at,r*(1-j*.12),Color(col,.035+j*.009),true,-1,true)

func pine(x: float,y: float,h: float,col: Color) -> void:
	draw_rect(Rect2(x-h*.023,y-h*.78,h*.046,h*.78),col)
	for j in 5:
		var top := Vector2(x,y-h+j*h*.14)
		var spread := h*(.095+.032*j)
		draw_colored_polygon(PackedVector2Array([top,top+Vector2(-spread,h*.34),top+Vector2(0,h*.31),top+Vector2(spread,h*.34)]),col)

func landscape() -> void:
	for i in 180:
		var u := i / 179.0
		var shade := Color("#08182e").lerp(Color("#295376"),u*u)
		if i > 110:
			shade = Color("#244964").lerp(Color("#091d33"),(i-110)/69.0)
		draw_rect(Rect2(0,i*4,1280,4),shade)
	for i in 110:
		var pt := Vector2((i*631+90)%1280, (i*89+3)%358)
		var alpha := .55+.32*sin(clock*1.5+i)
		draw_circle(pt,1+i%3*.4,Color(WHITE,alpha),true,-1,true)
		if i%8 == 0:
			draw_line(pt-Vector2(0,5),pt+Vector2(0,5),Color(WHITE,alpha),1.2,true)
			draw_line(pt-Vector2(4,0),pt+Vector2(4,0),Color(WHITE,alpha),1.2,true)
	var moon := Vector2(484,138)
	glow(moon,90,GOLD)
	draw_circle(moon,40,LIGHT,true,-1,true)
	draw_circle(moon+Vector2(-14,-11),34,Color("#19314c"),true,-1,true)
	for j in 3:
		var ridge := PackedVector2Array([Vector2(0,445)])
		for i in 21:
			var height := 285+j*52+31*sin(i*2.3+j*8)+26*cos(i*1.3)
			ridge.append(Vector2(i*64,height))
		ridge.append(Vector2(1280,445))
		draw_colored_polygon(ridge,[Color("#315672"),Color("#234662"),Color("#15354d")][j])
	for i in 84:
		pine(i*16,446,22+absf(sin(i*13))*40,Color("#102f45"))
	for i in 24:
		var x := 484+24*sin(clock+i*17)
		draw_line(Vector2(x-8-i,450+i*6),Vector2(x+8+i,450+i*6),Color(GOLD,.35-i*.013),2,true)
	for i in 36:
		var x := i*38
		pine(x,735,75+cos(i*2.5)*35+maxf(0,115-absf(x-620)*.5),Color("#0b2537"))
	for i in 18:
		pine(i*27-36,747,200-i*8+45*sin(i*8),Color("#081b2c"))
	for i in 40:
		var pos := Vector2((i*157)%1280+sin(clock+i)*8,490+i*73%228+cos(clock*.8+i)*9)
		draw_circle(pos,1.8,Color(GOLD,.6+.38*sin(clock*2+i)),true,-1,true)
func tile(i: int) -> void:
	var pitch := WIDTH/board.side
	var mid := ORIGIN+Vector2(i%board.side+.5,i/board.side+.5)*pitch
	var active := board.power.has(i)
	var highlight := i == hover or i == focus or i == hinted
	var border := GOLD if i == hinted else MINT if highlight else Color("#416068") if active else Color("#263f54")
	var fill := Color("#21414a") if active else Color("#172f45")
	var cell := Rect2(mid-Vector2.ONE*(pitch/2-4),Vector2.ONE*(pitch-8))
	panel(cell,fill.lightened(.06) if highlight else fill,12,border)
	var angle := 0.0
	if not still and last_turn == i:
		angle = -turn_sign*PI/2*pow(maxf(0,1-(clock-turn_at)/.16),3)
	var tint := GOLD if active else Color("#6793a6")
	var thickness := clampf(pitch*.102,8,14)
	for d in 4:
		if not (board.tiles[i] & (1 << d)): continue
		var axis := Vector2(Board.DIRECTIONS[d]).rotated(angle)
		var next := board.neighbor(i,d)
		var linked := next >= 0 and board.tiles[next] & (1 << ((d+2)%4)) != 0
		var end := mid+axis*(pitch*.5 if linked else pitch*.36)
		if active:
			draw_line(mid,end,Color(GOLD,.12),thickness*2.3,true)
		draw_line(mid,end,tint,thickness,true)
		if not linked:
			draw_circle(end,thickness/2,tint,true,-1,true)
		if active:
			draw_line(mid,end,LIGHT,thickness*.32,true)
			var pt := mid.lerp(end,fmod(clock*.65+i*.19,1.0))
			draw_circle(pt,thickness*.27,Color.WHITE,true,-1,true)
	var core := i == board.source
	var r := pitch*(.20 if core else .123)
	if active: glow(mid,r*2.35,GOLD)
	draw_circle(mid,r+2,Color("#102737"),true,-1,true)
	draw_circle(mid,r,tint,true,-1,true)
	draw_circle(mid,r*.73,Color("#142d42"),true,-1,true)
	if core:
		var star := PackedVector2Array()
		for k in 8:
			star.append(mid+Vector2.UP.rotated(k*PI/4)*r*(.61 if k%2==0 else .23))
		draw_colored_polygon(star,LIGHT)
	elif active:
		draw_circle(mid,r*.46,LIGHT,true,-1,true)
	if i == hinted:
		draw_arc(mid,pitch*.4,0,TAU,48,LIGHT,2.5,true)

func button(id: String,text: String,rect: Rect2,primary := false) -> void:
	buttons[id] = rect
	var hot := hover_action == id
	var bg := GOLD if primary else Color("#244b59") if hot else Color("#102b40")
	panel(rect,bg,12,LIGHT if primary and hot else MINT if hot else Color("#416477"))
	label(text,rect.position.x,rect.get_center().y+6,17,Color("#142538") if primary else WHITE,rect.size.x,true)

func _draw() -> void:
	draw_set_transform(offset(),0,Vector2.ONE*zoom())
	landscape()
	buttons.clear()
	label("N I G H T F A L L     /     P U Z Z L E S",72,83,14,MINT,-1,true)
	button("daily","Daily  D" if date.is_empty() else "Valleys  D",Rect2(335,49,132,42))
	label("Glowline",66,176,80,WHITE,-1,true)
	label("Rotate the paths to light every node.",74,220,21,WHITE)
	panel(Rect2(70,265,418,160),Color("#0c2238ec"),18,Color("#3c6276"))
	if date.is_empty():
		label("VALLEY   %02d / %02d" % [board.level+1, Board.NAMES.size()],94,301,16,MINT,-1,true)
		label(Board.NAMES[board.level],94,349,34,WHITE,-1,true)
		button("prev","‹",Rect2(365,285,44,42))
		button("next","›",Rect2(418,285,44,42))
		for i in Board.NAMES.size():
			var col := GOLD if i == board.level else MINT if stats.has_section_key("best",str(i)) else Color("#34516a")
			panel(Rect2(94+31*i,384,25,7),col,3)
	else:
		label("DAILY   /   " + date + "   UTC",94,301,16,MINT,-1,true)
		label("Moonrise",94,350,34,WHITE,-1,true)
		label("One shared puzzle. Fewest turns wins.",94,393,18,MUTED)
	panel(Rect2(70,449,418,86),Color("#0a2338ee"),15,Color("#31566a"))
	var best := str(stats.get_value("best",score_key(),"—"))
	var counts := ["%d / %d" % [board.power.size(),board.tiles.size()],str(board.moves),best]
	for j in 3:
		var x := 81+j*133
		label(["LIT","TURNS","BEST"][j],x,478,14,MUTED,127,true)
		label(counts[j],x,514,26,GOLD if j==0 else WHITE,127,true)
	if board.won():
		label("Valley restored!",73,595,23,LIGHT,-1,true)
		var caption := "Next valley  ›" if board.level < 11 else "Play again"
		button("continue",caption if date.is_empty() else "Back to valleys",Rect2(300,555,188,60),true)
	else:
		button("undo","Undo  U",Rect2(70,555,127,56))
		button("reset","Reset  R",Rect2(207,555,137,56))
		button("hint","Hint  H",Rect2(354,555,134,56),true)
	button("sound","Sound on" if not muted else "Sound off",Rect2(70,642,132,42))
	button("motion","Motion on" if not still else "Motion off",Rect2(214,642,139,42))
	label("Esc   Exit",388,670,17,MUTED)
	panel(Rect2(585,82,574,574),Color("#0612209f"),28)
	panel(Rect2(585,73,574,574),Color("#0b2033"),28,Color("#65acb1") if board.won() else Color("#416879"))
	for i in board.tiles.size(): tile(i)
	label("Every node is lit. Press Enter to continue." if board.won() else "Click to turn right    /    Right-click to turn left",590,687,18,LIGHT if board.won() else WHITE,564)

