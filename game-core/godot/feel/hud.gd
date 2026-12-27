extends CanvasLayer
## Medieval touch HUD built in code. One input path handles multi-touch and the mouse.

signal attack_pressed
signal interact_pressed
signal inventory_pressed
signal dodge_pressed
signal save_pressed

const BASE := Vector2(1280, 720)
const MARGIN := 24.0
const MOUSE_ID := -100
const STICK_RADIUS := 110.0
const MAX_QUESTS := 4
const MAX_TOASTS := 3
const MAX_ITEMS := 12

const PARCHMENT := Color(0.93, 0.85, 0.66, 0.96)
const INK := Color(0.2, 0.12, 0.06)
const WOOD := Color(0.27, 0.16, 0.08, 0.94)
const GOLD := Color(0.86, 0.68, 0.27)
const CREAM := Color(0.98, 0.93, 0.8)
const BLOOD := Color(0.72, 0.13, 0.11)

var reduced_motion := false

var _root: Control
var _font: SystemFont
var _view := BASE
var _nodes := {}  # widget name -> Control
var _stick := Vector2.ZERO
var _stick_finger := -1000
var _held := {}  # finger id -> button name
var _hp_ratio := 1.0
var _quest_rows := 0
var _toasts: Array = []  # {node, left}
var _dialog_left := 0.0
var _banner_left := 0.0
var _coin_pulse := 0.0
var _prompt := ""


func _ready() -> void:
	layer = 10
	_font = SystemFont.new()
	_font.font_names = PackedStringArray(["Noto Serif", "serif"])
	_root = Control.new()
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)
	_build()
	get_viewport().size_changed.connect(_on_resize)
	_on_resize()


func _on_resize() -> void:
	layout(get_viewport().get_visible_rect().size, _safe_insets())


## Left, top, right, bottom insets of the display cutout in viewport units.
func _safe_insets() -> Vector4:
	if not OS.has_feature("mobile"):
		return Vector4.ZERO
	var window := Vector2(DisplayServer.window_get_size())
	if window.x <= 0.0 or window.y <= 0.0:
		return Vector4.ZERO
	var safe := Rect2(DisplayServer.get_display_safe_area())
	var k := get_viewport().get_visible_rect().size / window
	return Vector4(
		maxf(0.0, safe.position.x) * k.x, maxf(0.0, safe.position.y) * k.y,
		maxf(0.0, window.x - safe.end.x) * k.x, maxf(0.0, window.y - safe.end.y) * k.y)


# ---- construction ----

func _box(fill: Color, edge: Color, border: int = 4, radius: int = 14) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = edge
	box.set_border_width_all(border)
	box.set_corner_radius_all(radius)
	box.shadow_color = Color(0, 0, 0, 0.35)
	box.shadow_size = 5
	box.shadow_offset = Vector2(0, 3)
	return box


func _panel(parent: Control, style: StyleBoxFlat) -> Panel:
	var panel := Panel.new()
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_theme_stylebox_override("panel", style)
	parent.add_child(panel)
	return panel


func _label(
		parent: Control, size: int, color: Color, align: int = HORIZONTAL_ALIGNMENT_CENTER) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_override("font", _font)
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.horizontal_alignment = align
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.clip_text = true
	label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	parent.add_child(label)
	return label


func _place(control: Control, rect: Rect2) -> void:
	control.position = rect.position
	control.size = rect.size


func _build() -> void:
	var health := _panel(_root, _box(WOOD, GOLD))
	_nodes.health = health
	var ghost := _panel(health, _box(Color(0.95, 0.72, 0.4), Color.TRANSPARENT, 0, 8))
	var fill := _panel(health, _box(BLOOD, Color.TRANSPARENT, 0, 8))
	var hp_text := _label(health, 24, CREAM)
	health.set_meta("ghost", ghost)
	health.set_meta("fill", fill)
	health.set_meta("text", hp_text)

	var coins := _panel(_root, _box(WOOD, GOLD))
	_nodes.coins = coins
	var coin := _panel(coins, _box(GOLD, Color(0.55, 0.38, 0.1), 3, 15))
	_place(coin, Rect2(14, 9, 30, 30))
	var coin_text := _label(coins, 26, CREAM, HORIZONTAL_ALIGNMENT_LEFT)
	_place(coin_text, Rect2(56, 4, 108, 40))
	coins.set_meta("text", coin_text)

	var clock := _panel(_root, _box(WOOD, GOLD))
	_nodes.clock = clock
	clock.set_meta("text", _label(clock, 24, CREAM))

	var quests := _panel(_root, _box(PARCHMENT, WOOD))
	_nodes.quests = quests
	quests.visible = false

	_round_button("attack", "Attack", Color(0.55, 0.14, 0.1, 0.92))
	_round_button("interact", "Use", Color(0.3, 0.2, 0.1, 0.92))
	_round_button("dodge", "Dodge", Color(0.13, 0.27, 0.2, 0.92))
	for pair: Array in [["inventory", "Bag"], ["save", "Save"]]:
		var button := _panel(_root, _box(WOOD, GOLD))
		_nodes[pair[0]] = button
		var text := _label(button, 26, CREAM)
		text.text = pair[1]
		text.set_anchors_preset(Control.PRESET_FULL_RECT)

	var ring := _box(Color(0.15, 0.09, 0.04, 0.45), Color(GOLD, 0.8), 5, int(STICK_RADIUS))
	var stick := _panel(_root, ring)
	_nodes.stick = stick
	var knob := _panel(stick, _box(Color(PARCHMENT, 0.9), WOOD, 5, 46))
	stick.set_meta("knob", knob)

	var prompt := _panel(_root, _box(WOOD, GOLD, 3, 24))
	_nodes.prompt = prompt
	prompt.set_meta("text", _label(prompt, 24, CREAM))
	prompt.visible = false

	var dialog := _panel(_root, _box(PARCHMENT, WOOD, 6))
	_nodes.dialog = dialog
	var who := _label(dialog, 26, BLOOD, HORIZONTAL_ALIGNMENT_LEFT)
	var body := _label(dialog, 23, INK, HORIZONTAL_ALIGNMENT_LEFT)
	body.clip_text = false
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.max_lines_visible = 3
	body.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	dialog.set_meta("who", who)
	dialog.set_meta("body", body)
	dialog.visible = false

	var banner := _panel(_root, _box(WOOD, GOLD, 6, 10))
	_nodes.banner = banner
	banner.set_meta("title", _label(banner, 40, GOLD))
	banner.set_meta("text", _label(banner, 23, CREAM))
	banner.visible = false

	var bag := _panel(_root, _box(PARCHMENT, WOOD, 7))
	_nodes.bag = bag
	bag.visible = false


func _round_button(key: String, caption: String, color: Color) -> void:
	var button := _panel(_root, _box(color, GOLD, 5, 80))
	_nodes[key] = button
	var icon := Control.new()
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	button.add_child(icon)
	icon.set_anchors_preset(Control.PRESET_FULL_RECT)
	icon.draw.connect(_draw_icon.bind(icon, key))
	var text := _label(button, 22, CREAM)
	text.text = caption
	button.set_meta("text", text)


func _draw_icon(icon: Control, key: String) -> void:
	var c := Vector2(icon.size.x * 0.5, icon.size.y * 0.4)
	var u := icon.size.x / 120.0
	match key:
		"attack":  # sword
			icon.draw_line(c + Vector2(-14, 14) * u, c + Vector2(24, -24) * u, CREAM, 9.0 * u, true)
			icon.draw_line(c + Vector2(-22, -2) * u, c + Vector2(2, 22) * u, GOLD, 7.0 * u, true)
			icon.draw_line(c + Vector2(-14, 14) * u, c + Vector2(-24, 24) * u, GOLD, 7.0 * u, true)
		"interact":  # speech bubble
			icon.draw_circle(c, 18.0 * u, CREAM)
			icon.draw_colored_polygon(PackedVector2Array([
				c + Vector2(-14, 8) * u, c + Vector2(-20, 24) * u, c + Vector2(0, 16) * u]), CREAM)
		"dodge":  # double chevron
			for x: float in [-16.0, 4.0]:
				icon.draw_polyline(PackedVector2Array([
					c + Vector2(x, -16) * u, c + Vector2(x + 16, 0) * u, c + Vector2(x, 16) * u]),
					CREAM, 7.0 * u, true)


# ---- layout ----

## Positions every widget for a viewport of the given size. Designed for height >= 720.
func layout(view: Vector2, insets: Vector4 = Vector4.ZERO) -> void:
	_view = view
	_place(_root, Rect2(Vector2.ZERO, view))
	var left := maxf(MARGIN, insets.x)
	var top := maxf(MARGIN, insets.y)
	var right := view.x - maxf(MARGIN, insets.z)
	var bottom := view.y - maxf(MARGIN, insets.w)
	var cx := view.x * 0.5

	_place(_nodes.health, Rect2(left, top, 300, 56))
	_place(_nodes.health.get_meta("text"), Rect2(0, 0, 300, 56))
	_update_health_bar()
	_place(_nodes.coins, Rect2(left, top + 66, 170, 48))
	_place(_nodes.inventory, Rect2(left + 316, top, 100, 72))
	_place(_nodes.save, Rect2(left + 428, top, 100, 72))
	_place(_nodes.clock, Rect2(right - 250, top, 250, 56))
	_place(_nodes.clock.get_meta("text"), Rect2(8, 0, 234, 56))
	_place(_nodes.quests, Rect2(right - 320, top + 68, 320, 50 + 34 * _quest_rows))

	var span := STICK_RADIUS * 2
	_place(_nodes.stick, Rect2(left + 16, bottom - 16 - span, span, span))
	_update_knob()
	_place_button("attack", Rect2(right - 150, bottom - 150, 150, 150))
	_place_button("interact", Rect2(right - 290, bottom - 120, 120, 120))
	_place_button("dodge", Rect2(right - 130, bottom - 290, 120, 120))

	_place(_nodes.prompt, Rect2(cx - 220, bottom - 296, 440, 52))
	_place(_nodes.prompt.get_meta("text"), Rect2(16, 0, 408, 52))
	var from: float = _nodes.stick.position.x + _nodes.stick.size.x + 24
	var to: float = _nodes.interact.position.x - 24
	var width := minf(660.0, to - from)
	_place(_nodes.dialog, Rect2(clampf(cx - width * 0.5, from, to - width), bottom - 176, width, 176))
	_place(_nodes.dialog.get_meta("who"), Rect2(24, 12, width - 48, 36))
	_place(_nodes.dialog.get_meta("body"), Rect2(24, 54, width - 48, 110))

	var half := minf(280.0, right - 320 - 12 - cx)
	_place(_nodes.banner, Rect2(cx - half, top + 238, half * 2, 118))
	_place(_nodes.banner.get_meta("title"), Rect2(16, 8, half * 2 - 32, 58))
	_place(_nodes.banner.get_meta("text"), Rect2(16, 68, half * 2 - 32, 38))
	_place(_nodes.bag, Rect2(cx - 280, view.y * 0.5 - 214, 560, 370))
	_layout_toasts()


func _place_button(key: String, rect: Rect2) -> void:
	var button: Panel = _nodes[key]
	_place(button, rect)
	_place(button.get_meta("text"), Rect2(0, rect.size.y * 0.64, rect.size.x, rect.size.y * 0.24))
	button.pivot_offset = rect.size * 0.5


func _layout_toasts() -> void:
	var width := 500.0
	for i in _toasts.size():
		var node: Panel = _toasts[i].node
		var y: float = _nodes.health.position.y + 82 + i * 50
		_place(node, Rect2(_view.x * 0.5 - width * 0.5, y, width, 44))


## Screen rects of the widgets currently visible, for overlap checks.
func rects() -> Dictionary:
	var out := {}
	for key: String in _nodes:
		var node: Control = _nodes[key]
		if node.visible:
			out[key] = Rect2(node.position, node.size)
	for i in _toasts.size():
		var toast_node: Control = _toasts[i].node
		if toast_node.visible:
			out["toast%d" % i] = Rect2(toast_node.position, toast_node.size)
	return out


# ---- public values ----

func set_health(hp: int, max_hp: int) -> void:
	_hp_ratio = clampf(float(hp) / maxi(1, max_hp), 0.0, 1.0)
	_nodes.health.get_meta("text").text = "Health %d / %d" % [maxi(0, hp), max_hp]
	_update_health_bar()


func _update_health_bar() -> void:
	var health: Panel = _nodes.health
	var fill: Panel = health.get_meta("fill")
	var ghost: Panel = health.get_meta("ghost")
	var full: float = health.size.x - 14
	fill.visible = _hp_ratio > 0.0
	_place(fill, Rect2(7, 7, full * _hp_ratio, health.size.y - 14))
	var width := full * _hp_ratio if reduced_motion else maxf(ghost.size.x, full * _hp_ratio)
	_place(ghost, Rect2(7, 7, minf(width, full), health.size.y - 14))
	ghost.visible = ghost.size.x > fill.size.x + 0.5 or _hp_ratio > 0.0


func set_coins(n: int) -> void:
	var text: Label = _nodes.coins.get_meta("text")
	if text.text != "" and text.text != str(n) and not reduced_motion:
		_coin_pulse = 1.0
	text.text = str(n)


func set_clock(hour: float, day: int) -> void:
	var minutes := int(fposmod(hour, 24.0) * 60.0)
	var h := floori(minutes / 60.0)
	var part := "Day"
	if h < 6 or h >= 20:
		part = "Night"
	elif h < 12:
		part = "Morning"
	elif h >= 17:
		part = "Evening"
	_nodes.clock.get_meta("text").text = "Day %d  %02d:%02d  %s" % [day, h, minutes % 60, part]


func set_quests(list: Array) -> void:
	var panel: Panel = _nodes.quests
	for child in panel.get_children():
		panel.remove_child(child)
		child.queue_free()
	var ordered: Array = []
	for done: bool in [false, true]:
		for quest: Dictionary in list:
			if bool(quest.get("done", false)) == done:
				ordered.append(quest)
	var shown := mini(ordered.size(), MAX_QUESTS)
	_quest_rows = shown + (1 if ordered.size() > shown else 0)
	panel.visible = shown > 0
	if shown == 0:
		return
	var head := _label(panel, 25, BLOOD)
	head.text = "Quests"
	_place(head, Rect2(12, 6, 296, 34))
	for i in shown:
		var quest: Dictionary = ordered[i]
		var done := bool(quest.get("done", false))
		var color := Color(0.16, 0.38, 0.12) if done else INK
		var y := 42 + i * 34
		var title := _label(panel, 22, color, HORIZONTAL_ALIGNMENT_LEFT)
		title.text = str(quest.get("title", ""))
		_place(title, Rect2(16, y, 214, 32))
		var count := _label(panel, 22, color, HORIZONTAL_ALIGNMENT_RIGHT)
		var have := int(quest.get("progress", 0))
		count.text = "Done" if done else "%d/%d" % [have, int(quest.get("count", 1))]
		_place(count, Rect2(232, y, 72, 32))
	if ordered.size() > shown:
		var more := _label(panel, 20, INK)
		more.text = "+%d more" % (ordered.size() - shown)
		_place(more, Rect2(12, 42 + shown * 34, 296, 30))
	panel.size = Vector2(320, 50 + 34 * _quest_rows)


func toast(text: String) -> void:
	if _toasts.size() >= MAX_TOASTS:
		_drop_toast(0)
	var node := _panel(_root, _box(WOOD, GOLD, 3, 12))
	var label := _label(node, 23, CREAM)
	label.text = text
	_place(label, Rect2(14, 0, 472, 44))
	node.visible = not _nodes.bag.visible
	# The inventory must stay above toasts.
	_root.move_child(_nodes.bag, -1)
	_toasts.append({"node": node, "left": 3.0})
	_layout_toasts()


func _drop_toast(i: int) -> void:
	var node: Panel = _toasts[i].node
	_toasts.remove_at(i)
	_root.remove_child(node)
	node.queue_free()


func show_dialog(who: String, text: String) -> void:
	_nodes.dialog.get_meta("who").text = who
	_nodes.dialog.get_meta("body").text = text
	_nodes.dialog.visible = true
	_dialog_left = clampf(3.0 + text.length() * 0.06, 4.0, 14.0)


func hide_dialog() -> void:
	_nodes.dialog.visible = false
	_dialog_left = 0.0


func set_prompt(text: String) -> void:
	_prompt = text
	_nodes.prompt.get_meta("text").text = text
	_refresh_overlays()


func show_banner(title: String, text: String) -> void:
	_nodes.banner.get_meta("title").text = title
	_nodes.banner.get_meta("text").text = text
	_banner_left = 3.5
	_refresh_overlays()


func inventory_open() -> bool:
	return _nodes.bag.visible


func toggle_inventory(items: Dictionary) -> void:
	var bag: Panel = _nodes.bag
	if bag.visible:
		_close_inventory()
		return
	for child in bag.get_children():
		bag.remove_child(child)
		child.queue_free()
	var head := _label(bag, 32, BLOOD)
	head.text = "Inventory"
	_place(head, Rect2(20, 12, 420, 56))
	var close := _panel(bag, _box(BLOOD, GOLD, 3, 12))
	_place(close, Rect2(470, 12, 74, 64))
	var cross := _label(close, 30, CREAM)
	cross.text = "X"
	_place(cross, Rect2(0, 0, 74, 64))
	bag.set_meta("close", close)
	var ids: Array = []
	for id in items:
		if int(items[id]) > 0:
			ids.append(id)
	ids.sort()
	if ids.is_empty():
		var empty := _label(bag, 24, INK)
		empty.text = "Your bag is empty."
		_place(empty, Rect2(20, 160, 520, 40))
	for i in mini(ids.size(), MAX_ITEMS):
		var row := floori(i / 2.0)
		var slot := _panel(bag, _box(Color(0.82, 0.71, 0.5), WOOD, 2, 8))
		_place(slot, Rect2(20 + (i % 2) * 266, 88 + row * 42, 254, 36))
		var text := _label(slot, 22, INK, HORIZONTAL_ALIGNMENT_LEFT)
		text.text = "%s  x%d" % [str(ids[i]).capitalize(), int(items[ids[i]])]
		_place(text, Rect2(12, 0, 232, 36))
	if ids.size() > MAX_ITEMS:
		var more := _label(bag, 20, INK)
		more.text = "+%d more" % (ids.size() - MAX_ITEMS)
		_place(more, Rect2(20, 340, 520, 26))
	bag.visible = true
	_root.move_child(bag, -1)
	_refresh_overlays()


func _close_inventory() -> void:
	_nodes.bag.visible = false
	_refresh_overlays()


func _refresh_overlays() -> void:
	var open: bool = _nodes.bag.visible
	_nodes.prompt.visible = not open and _prompt != ""
	_nodes.banner.visible = not open and _banner_left > 0.0
	for entry: Dictionary in _toasts:
		entry.node.visible = not open


# ---- time ----

func _process(delta: float) -> void:
	advance(delta)


func advance(dt: float) -> void:
	for i in range(_toasts.size() - 1, -1, -1):
		_toasts[i].left -= dt
		if _toasts[i].left <= 0.0:
			_drop_toast(i)
			_layout_toasts()
		else:
			_toasts[i].node.modulate.a = minf(1.0, _toasts[i].left * 2.0)
	if _banner_left > 0.0:
		_banner_left -= dt
		_nodes.banner.modulate.a = clampf(_banner_left * 2.0, 0.0, 1.0)
		if _banner_left <= 0.0:
			_refresh_overlays()
	if _dialog_left > 0.0:
		_dialog_left -= dt
		if _dialog_left <= 0.0:
			hide_dialog()
	var ghost: Panel = _nodes.health.get_meta("ghost")
	var goal: float = (_nodes.health.size.x - 14) * _hp_ratio
	ghost.size.x = move_toward(ghost.size.x, goal, dt * 140.0)
	_coin_pulse = maxf(0.0, _coin_pulse - dt * 4.0)
	var coins: Panel = _nodes.coins
	coins.pivot_offset = coins.size * 0.5
	coins.scale = Vector2.ONE * (1.0 + 0.08 * _coin_pulse)


# ---- input ----

func move_vector() -> Vector2:
	var keys := Vector2(
		_axis(KEY_D, KEY_RIGHT) - _axis(KEY_A, KEY_LEFT),
		_axis(KEY_S, KEY_DOWN) - _axis(KEY_W, KEY_UP))
	return (_stick + keys).limit_length(1.0)


func _axis(a: Key, b: Key) -> float:
	return 1.0 if Input.is_physical_key_pressed(a) or Input.is_physical_key_pressed(b) else 0.0


## Starts a touch. Returns true when the HUD took it.
func press(at: Vector2, finger: int) -> bool:
	if _nodes.bag.visible:
		var bag: Panel = _nodes.bag
		var close: Panel = bag.get_meta("close")
		if Rect2(bag.position + close.position, close.size).has_point(at):
			_close_inventory()
			return true
		if Rect2(bag.position, bag.size).has_point(at):
			return true
	for key: String in ["attack", "interact", "dodge", "inventory", "save"]:
		var button: Panel = _nodes[key]
		if _hits(button, at, key in ["attack", "interact", "dodge"]):
			_held[finger] = key
			if not reduced_motion:
				button.scale = Vector2.ONE * 0.92
			button.modulate = Color(1.25, 1.2, 1.1)
			emit_signal(key + "_pressed")
			return true
	var stick: Panel = _nodes.stick
	var center := stick.position + stick.size * 0.5
	if _stick_finger == -1000 and at.distance_to(center) <= STICK_RADIUS * 1.35:
		_stick_finger = finger
		drag(at, finger)
		return true
	var dialog: Panel = _nodes.dialog
	if dialog.visible and Rect2(dialog.position, dialog.size).has_point(at):
		hide_dialog()
		return true
	return false


func _hits(button: Panel, at: Vector2, round_shape: bool) -> bool:
	if round_shape:
		return at.distance_to(button.position + button.size * 0.5) <= button.size.x * 0.5
	return Rect2(button.position, button.size).has_point(at)


func drag(at: Vector2, finger: int) -> bool:
	if finger != _stick_finger:
		return _held.has(finger)
	var stick: Panel = _nodes.stick
	var raw := (at - stick.position - stick.size * 0.5) / (STICK_RADIUS * 0.75)
	_stick = Vector2.ZERO if raw.length() < 0.15 else raw.limit_length(1.0)
	_update_knob()
	return true


func release(finger: int) -> bool:
	if finger == _stick_finger:
		_stick_finger = -1000
		_stick = Vector2.ZERO
		_update_knob()
		return true
	if not _held.has(finger):
		return false
	var button: Panel = _nodes[_held[finger]]
	_held.erase(finger)
	button.scale = Vector2.ONE
	button.modulate = Color.WHITE
	return true


func release_all() -> void:
	for finger: int in _held.keys():
		release(finger)
	release(_stick_finger)


func _update_knob() -> void:
	var knob: Panel = _nodes.stick.get_meta("knob")
	var size := Vector2(92, 92)
	_place(knob, Rect2(Vector2.ONE * STICK_RADIUS - size * 0.5 + _stick * STICK_RADIUS * 0.6, size))


func _input(event: InputEvent) -> void:
	var used := false
	if event is InputEventScreenTouch:
		used = press(event.position, event.index) if event.pressed else release(event.index)
	elif event is InputEventScreenDrag:
		used = drag(event.position, event.index)
	elif event.device == InputEvent.DEVICE_ID_EMULATION:
		return  # already handled as a touch
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		used = press(event.position, MOUSE_ID) if event.pressed else release(MOUSE_ID)
	elif event is InputEventMouseMotion:
		used = drag(event.position, MOUSE_ID)
	if used:
		get_viewport().set_input_as_handled()


func _unhandled_key_input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	match key.physical_keycode if key.physical_keycode != KEY_NONE else key.keycode:
		KEY_SPACE: attack_pressed.emit()
		KEY_E: interact_pressed.emit()
		KEY_I: inventory_pressed.emit()
		KEY_SHIFT: dodge_pressed.emit()
		KEY_F5: save_pressed.emit()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		if _root != null:
			release_all()
