# Utility-scored NPC decisions. Pure: the same input gives the same output.
# npc: {id, home:Vector3, work:Vector3, personality:{sociable, diligent, brave} in 0..1}
# ctx: {position:Vector3, square:Vector3, danger_at:Vector3 or null}
extends RefCounted

const FLEE_STEP := 10.0
const WANDER_RADIUS := 6.0


static func choose(hour: float, npc: Dictionary, ctx: Dictionary) -> Dictionary:
	hour = fposmod(hour, 24.0) if is_finite(hour) else 12.0
	var home := _vec(npc.get("home"), Vector3.ZERO)
	var work := _vec(npc.get("work"), home)
	var square := _vec(ctx.get("square"), Vector3.ZERO)
	var position := _vec(ctx.get("position"), home)
	var sociable := _trait(npc, "sociable")
	var diligent := _trait(npc, "diligent")

	var danger: Variant = ctx.get("danger_at")
	if danger is Vector3:
		var threat := _vec(danger, position)
		# The brave let danger come closer before running.
		var radius := lerpf(14.0, 5.0, _trait(npc, "brave"))
		if _flat(position - threat).length() <= radius:
			return {"action": "flee", "target": _flee_to(position, home, threat, radius)}

	var scores := {"wander": 0.35, "sleep": 0.0, "work": 0.0, "eat": 0.0, "socialize": 0.0}
	if hour >= 22.0 or hour < 6.0 + (1.0 - diligent):
		scores["sleep"] = 1.0
	if _within(hour, 7.0, 8.0) or _within(hour, 12.0, 13.0) or _within(hour, 18.0, 19.0):
		scores["eat"] = 0.95
	if _within(hour, 7.0, 18.0):
		scores["work"] = 0.45 + 0.45 * diligent
		scores["socialize"] = 0.55 * sociable
	elif _within(hour, 18.0, 22.0):
		scores["socialize"] = 0.3 + 0.6 * sociable

	var action := "wander"
	for candidate: String in scores:
		if scores[candidate] > scores[action]:
			action = candidate

	var target := home
	match action:
		"work":
			target = work
		"eat":
			target = square if sociable > 0.6 else home
		"socialize":
			target = square
		"wander":
			# A new spot each hour, stable within it.
			var h := hash("%s:%d" % [npc.get("id", ""), int(hour)])
			var offset := Vector3.RIGHT.rotated(Vector3.UP, float(h % 360) * TAU / 360.0)
			target = home + offset * (2.0 + float(h % 97) / 96.0 * (WANDER_RADIUS - 2.0))
	return {"action": action, "target": target}


# Home if it is safe and leads away from the threat, otherwise directly away.
static func _flee_to(position: Vector3, home: Vector3, threat: Vector3, radius: float) -> Vector3:
	var away := _flat(position - threat)
	if away.is_zero_approx():
		away = _flat(home - threat)
	away = Vector3.RIGHT if away.is_zero_approx() else away.normalized()
	if _flat(home - threat).length() > radius and _flat(home - position).dot(away) > 0.0:
		return home
	return _flat(position) + away * FLEE_STEP


static func _within(hour: float, from: float, to: float) -> bool:
	return hour >= from and hour < to


static func _flat(v: Vector3) -> Vector3:
	return Vector3(v.x, 0.0, v.z)


static func _vec(v: Variant, fallback: Vector3) -> Vector3:
	if v is Vector3 and v.is_finite():
		return _flat(v)
	return fallback


static func _trait(npc: Dictionary, key: String) -> float:
	var p: Variant = npc.get("personality")
	if p is Dictionary:
		var v: Variant = p.get(key)
		if v is int or (v is float and is_finite(v)):
			return clampf(float(v), 0.0, 1.0)
	return 0.5
