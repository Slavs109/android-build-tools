extends Node
## Hit stop, camera shake, pooled particles and damage popups, haptics.

const MAX_BURSTS := 12
const MAX_POPUPS := 16
const STOP_SCALE := 0.05
const POPUP_LIFE := 0.8

var reduced_motion := false
var vibration := true

var _stop_left := 0.0
var _saved_scale := 1.0
var _trauma := 0.0
var _clock := 0.0
var _last_usec := 0
var _bursts: Array = []  # {node, until}
var _popups: Array = []  # {node, age, start}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_last_usec = Time.get_ticks_usec()


func _process(_delta: float) -> void:
	# Real time, so that hit stop can end while Engine.time_scale is lowered.
	var now := Time.get_ticks_usec()
	advance(minf((now - _last_usec) / 1000000.0, 0.1))
	_last_usec = now


func advance(real_dt: float) -> void:
	_clock += real_dt
	_trauma = maxf(0.0, _trauma - real_dt * 2.2)
	if _stop_left > 0.0:
		_stop_left -= real_dt
		if _stop_left <= 0.0:
			_end_stop()
	for i in range(_popups.size() - 1, -1, -1):
		var entry: Dictionary = _popups[i]
		if not is_instance_valid(entry.node):
			_popups.remove_at(i)
			continue
		var label: Label3D = entry.node
		if not label.visible:
			continue
		entry.age += real_dt
		var t: float = entry.age / POPUP_LIFE
		if t >= 1.0:
			label.visible = false
			continue
		var rise := 0.0 if reduced_motion else 1.0 - (1.0 - t) * (1.0 - t)
		label.position = entry.start + Vector3(0.0, rise * 0.9, 0.0)
		label.modulate.a = clampf((1.0 - t) * 2.5, 0.0, 1.0)
		label.outline_modulate.a = label.modulate.a


func hit_stop(s: float = 0.06) -> void:
	if reduced_motion or s <= 0.0:
		return
	if _stop_left <= 0.0:
		_saved_scale = Engine.time_scale
		Engine.time_scale = STOP_SCALE
	_stop_left = maxf(_stop_left, minf(s, 0.25))


func is_stopped() -> bool:
	return _stop_left > 0.0


func _end_stop() -> void:
	_stop_left = 0.0
	Engine.time_scale = _saved_scale


func shake(strength: float) -> void:
	if reduced_motion:
		return
	_trauma = clampf(_trauma + strength, 0.0, 1.0)


func camera_offset() -> Vector3:
	if reduced_motion or _trauma <= 0.0:
		return Vector3.ZERO
	var power := _trauma * _trauma * 0.35
	return Vector3(sin(_clock * 71.0), sin(_clock * 93.0 + 1.7), sin(_clock * 57.0 + 4.1)) * power


func burst(parent: Node3D, at: Vector3, color: Color, amount: int = 16) -> CPUParticles3D:
	if not is_instance_valid(parent):
		return null
	var entry := _free_burst()
	var p: CPUParticles3D = entry.node
	_reparent_to(p, parent)
	p.position = at
	p.color = color
	p.amount = maxi(1, ceili(amount * 0.4) if reduced_motion else amount)
	p.restart()
	p.emitting = true
	entry.until = _clock + p.lifetime + 0.1
	return p


func _free_burst() -> Dictionary:
	for i in range(_bursts.size() - 1, -1, -1):
		if not is_instance_valid(_bursts[i].node):
			_bursts.remove_at(i)
	var oldest: Dictionary = {}
	for entry: Dictionary in _bursts:
		if entry.until <= _clock:
			return entry
		if oldest.is_empty() or entry.until < oldest.until:
			oldest = entry
	if _bursts.size() >= MAX_BURSTS:
		return oldest
	var made := {"node": _make_particles(), "until": 0.0}
	_bursts.append(made)
	return made


func _make_particles() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	var box := BoxMesh.new()
	box.size = Vector3.ONE * 0.09
	box.material = mat
	p.mesh = box
	p.emitting = false
	p.one_shot = true
	p.explosiveness = 0.95
	p.lifetime = 0.55
	p.direction = Vector3.UP
	p.spread = 70.0
	p.initial_velocity_min = 2.0
	p.initial_velocity_max = 4.5
	p.gravity = Vector3(0.0, -11.0, 0.0)
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.3
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return p


func popup(parent: Node3D, at: Vector3, text: String, color: Color) -> Label3D:
	if not is_instance_valid(parent):
		return null
	var entry: Dictionary = {}
	for i in range(_popups.size() - 1, -1, -1):
		if not is_instance_valid(_popups[i].node):
			_popups.remove_at(i)
	for e: Dictionary in _popups:
		if not e.node.visible:
			entry = e
			break
	if entry.is_empty() and _popups.size() < MAX_POPUPS:
		var made := Label3D.new()
		made.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		made.no_depth_test = true
		made.font_size = 72
		made.outline_size = 18
		made.pixel_size = 0.006
		entry = {"node": made, "age": 0.0, "start": at}
		_popups.append(entry)
	elif entry.is_empty():
		entry = _popups[0]
		for e: Dictionary in _popups:
			if e.age > entry.age:
				entry = e
	var label: Label3D = entry.node
	_reparent_to(label, parent)
	entry.age = 0.0
	entry.start = at
	label.text = text
	label.modulate = color
	label.outline_modulate = Color(0.12, 0.07, 0.03)
	label.position = at
	label.visible = true
	return label


func haptic(ms: int) -> void:
	# Android exports need the VIBRATE permission.
	if vibration and not reduced_motion and ms > 0 and OS.has_feature("mobile"):
		Input.vibrate_handheld(mini(ms, 200))


func _reparent_to(node: Node, parent: Node) -> void:
	if node.get_parent() == parent:
		return
	if node.get_parent() != null:
		node.get_parent().remove_child(node)
	parent.add_child(node)


func _exit_tree() -> void:
	if _stop_left > 0.0:
		_end_stop()
	for entry: Dictionary in _bursts + _popups:
		if is_instance_valid(entry.node):
			entry.node.queue_free()
	_bursts.clear()
	_popups.clear()
