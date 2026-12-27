extends RefCounted
## Seeded, deterministic village generator. Data shape: examples/medieval-village/CONTRACT.md.
## rot_y is in radians; 0 means the model's +Z front faces world +Z.

const SIZE := 42.0
const ATTEMPTS := 24
const AGENT := 0.35
const CELL := 1.0
const ROAD_HALF := 1.6
const PROPS := [
	"banner_patternA_red",
	"barrel",
	"building_blacksmith_blue",
	"building_church_yellow",
	"building_home_A_blue",
	"building_home_A_yellow",
	"building_home_B_red",
	"building_market_green",
	"building_tavern_red",
	"building_tower_A_blue",
	"building_well_blue",
	"building_windmill_red",
	"chest",
	"cloud_big",
	"coin",
	"crate_A_big",
	"crate_B_small",
	"fence_stone_straight",
	"fence_wood_straight",
	"flag_blue",
	"hills_A_trees",
	"keg",
	"mountain_A_grass_trees",
	"resource_lumber",
	"rock_single_A",
	"rock_single_C",
	"sack",
	"table_medium_tablecloth",
	"tent",
	"torch_lit",
	"tree_single_A",
	"tree_single_B",
	"trees_A_medium",
	"trees_B_large",
	"waterplant_A",
	"weaponrack",
	"wheelbarrow"
]
const KINDS := ["home", "tavern", "blacksmith", "church", "market", "windmill", "tower", "well"]
const NPC_MODELS := ["Smith", "Mage", "Rogue", "Barbarian", "Knight"]
const ENEMY_MODELS := ["Skeleton_Warrior", "Skeleton_Minion"]
const SPECIES := ["sheep", "dog", "chicken"]
const HOMES := ["building_home_A_blue", "building_home_A_yellow", "building_home_B_red"]
## kind, asset, radius at scale 4, nearest and farthest distance along a road from the square
const CIVIC := [
	["tavern", "building_tavern_red", 2.8, 8.0, 14.0],
	["market", "building_market_green", 3.6, 8.0, 15.0],
	["church", "building_church_yellow", 2.4, 10.0, 19.0],
	["blacksmith", "building_blacksmith_blue", 2.7, 9.0, 18.0],
	["tower", "building_tower_A_blue", 2.3, 16.0, 24.0],
	["windmill", "building_windmill_red", 2.3, 18.0, 26.0],
]
## occupation, model, workplace (building kind, "pen", "coop", "forest"), sociable, diligent, brave
const JOBS := [
	["innkeeper", "Rogue", "tavern", 0.85, 0.6, 0.45],
	["blacksmith", "Smith", "blacksmith", 0.45, 0.85, 0.65],
	["priest", "Mage", "church", 0.65, 0.65, 0.5],
	["guard", "Knight", "tower", 0.4, 0.7, 0.9],
	["merchant", "Rogue", "market", 0.8, 0.6, 0.3],
	["miller", "Barbarian", "windmill", 0.5, 0.75, 0.45],
	["shepherd", "Barbarian", "pen", 0.3, 0.65, 0.55],
	["farmer", "Barbarian", "coop", 0.5, 0.8, 0.45],
	["woodcutter", "Barbarian", "forest", 0.35, 0.75, 0.7],
	["herbalist", "Mage", "forest", 0.55, 0.6, 0.35],
	["water carrier", "Rogue", "well", 0.7, 0.5, 0.4],
	["watchman", "Knight", "tower", 0.5, 0.55, 0.8],
]
const FIRST := [
	"Alda",
	"Bram",
	"Cerys",
	"Dunstan",
	"Edda",
	"Fenn",
	"Greta",
	"Hamon",
	"Isolde",
	"Joss",
	"Kenna",
	"Lior",
	"Maud",
	"Ned",
	"Orla",
	"Piers",
	"Quenby",
	"Rowan",
	"Sable",
	"Tamsin",
	"Ulric",
	"Wenna"
]
const FAMILY := [
	"Ashford",
	"Barrow",
	"Coppin",
	"Dray",
	"Elmsley",
	"Fletcher",
	"Garth",
	"Hollis",
	"Marlow",
	"Thorne",
	"Underhill",
	"Wick"
]


static func generate(seed: int, config: Dictionary = {}) -> Dictionary:
	var world: Dictionary = {}
	for attempt in ATTEMPTS:
		world = _build(seed, attempt, config)
		if validate(world).is_empty():
			break
	return world


# ---------------------------------------------------------------- generation


static func _build(seed: int, attempt: int, config: Dictionary) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed * 1000003 + attempt
	var size: float = clampf(float(config.get("size", SIZE)), 40.0, 60.0)
	var square := Vector3.ZERO
	var camp_angle: float = rng.randf() * TAU
	var camp_pos: Vector3 = _dir(camp_angle) * (size - 9.0)
	var w: Dictionary = {
		"seed": seed,
		"size": size,
		"square": square,
		"spawn": Vector3.ZERO,
		"roads": [],
		"buildings": [],
		"props": [],
		"npcs": [],
		"animals": [],
		"camp": {"pos": camp_pos, "enemies": []},
		"loot": [],
		"chest": {"pos": Vector3.ZERO, "loot": {"coins": 0, "potion": 0}},
		"quests": []
	}

	# Roads: camp road first, then spawn road and two lanes, roughly a quarter turn apart.
	var angles: Array = [
		camp_angle,
		camp_angle + PI + rng.randf_range(-0.25, 0.25),
		camp_angle + PI * 0.5 + rng.randf_range(-0.25, 0.25),
		camp_angle - PI * 0.5 + rng.randf_range(-0.25, 0.25)
	]
	var lengths: Array = [size - 9.0, size - 12.0, 26.0, 26.0]
	for i in 4:
		var a: float = angles[i]
		var length: float = lengths[i]
		var road: Array = [square]
		for k in range(1, 4):
			var side: float = 0.0 if k == 3 else rng.randf_range(-2.0, 2.0)
			road.append(_dir(a) * (length * k / 3.0) + _dir(a + PI * 0.5) * side)
		w.roads.append(road)
	w.spawn = w.roads[1][3]

	# Reserved circles [pos, radius]: nothing solid may be placed inside them.
	var taken: Array = [[square, 3.0], [camp_pos, 8.0], [w.spawn, 2.5]]
	_add_building(
		w, taken, "well", "building_well_blue", _dir(camp_angle + PI * 0.25) * 4.0, square, 1.5
	)
	for c: Array in CIVIC:
		_place_by_road(w, taken, rng, c[0], c[1], c[2], c[3], c[4])
	var homes: int = clampi(int(config.get("homes", rng.randi_range(5, 7))), 3, 8)
	for i in homes:
		var asset: String = HOMES[rng.randi_range(0, HOMES.size() - 1)]
		var radius: float = 2.2 if asset == "building_home_B_red" else 1.9
		_place_by_road(w, taken, rng, "home", asset, radius, 7.0, 25.0)

	var pen: Vector3 = _free_spot(w, taken, rng, 6.0, 15.0, 28.0)
	_add_pen(w, taken, pen, 3, "fence_wood_straight")
	var coop: Vector3 = _free_spot(w, taken, rng, 4.0, 11.0, 28.0)
	_add_pen(w, taken, coop, 2, "fence_stone_straight")
	_add_animals(w, rng, pen, coop)
	_add_camp(w, taken, rng, config)
	_add_loot(w, taken, rng, pen, coop)
	_add_npcs(w, rng, pen, coop)
	_add_decor(w, taken, rng, coop)
	_add_forest(w, taken, rng)
	_add_mountains(w, rng)
	_add_quests(w, rng)
	return w


static func _dir(a: float) -> Vector3:
	return Vector3(sin(a), 0.0, cos(a))


static func _yaw(from: Vector3, to: Vector3) -> float:
	var d: Vector3 = to - from
	return atan2(d.x, d.z)


static func _road_distance(w: Dictionary, p: Vector3) -> float:
	var best: float = 1e9
	for road: Array in w.roads:
		for i in road.size() - 1:
			var a: Vector3 = road[i]
			var ab: Vector3 = road[i + 1] - a
			var t: float = clampf((p - a).dot(ab) / maxf(ab.length_squared(), 0.001), 0.0, 1.0)
			best = minf(best, p.distance_to(a + ab * t))
	return best


static func _is_free(taken: Array, p: Vector3, radius: float, gap: float) -> bool:
	for t: Array in taken:
		var other: Vector3 = t[0]
		if p.distance_to(other) < radius + float(t[1]) + gap:
			return false
	return true


static func _add_building(
	w: Dictionary,
	taken: Array,
	kind: String,
	asset: String,
	pos: Vector3,
	face: Vector3,
	radius: float
) -> void:
	var b: Dictionary = {
		"id": "b%d" % w.buildings.size(),
		"asset": asset,
		"kind": kind,
		"pos": pos,
		"rot_y": _yaw(pos, face),
		"scale": 4.0,
		"radius": radius
	}
	w.buildings.append(b)
	taken.append([pos, radius])
	taken.append([_door(b), 0.6])


static func _door(b: Dictionary) -> Vector3:
	var pos: Vector3 = b.pos
	return pos + _dir(b.rot_y) * (float(b.radius) + 0.9)


static func _place_by_road(
	w: Dictionary,
	taken: Array,
	rng: RandomNumberGenerator,
	kind: String,
	asset: String,
	radius: float,
	near: float,
	far: float
) -> bool:
	for attempt in 300:
		var road: Array = w.roads[rng.randi_range(0, w.roads.size() - 1)]
		var along: float = rng.randf_range(near, far)
		var side: float = 1.0 if rng.randf() < 0.5 else -1.0
		var setback: float = ROAD_HALF + radius + rng.randf_range(0.4, 1.6)
		for i in road.size() - 1:
			var a: Vector3 = road[i]
			var b: Vector3 = road[i + 1]
			var length: float = a.distance_to(b)
			if along > length:
				along -= length
				continue
			var forward: Vector3 = (b - a) / length
			var foot: Vector3 = a + forward * along
			var pos: Vector3 = foot + Vector3(forward.z, 0.0, -forward.x) * (side * setback)
			if pos.length() > float(w.size) - 11.0 or _road_distance(w, pos) < radius + ROAD_HALF:
				break
			var door: Vector3 = pos + (foot - pos).normalized() * (radius + 0.9)
			if not _is_free(taken, pos, radius, 0.8) or not _is_free(taken, door, 0.4, 0.0):
				break
			_add_building(w, taken, kind, asset, pos, foot, radius)
			return true
	return false


static func _free_spot(
	w: Dictionary, taken: Array, rng: RandomNumberGenerator, radius: float, near: float, far: float
) -> Vector3:
	for attempt in 500:
		var p: Vector3 = _dir(rng.randf() * TAU) * rng.randf_range(near, far)
		if _road_distance(w, p) > radius + 1.0 and _is_free(taken, p, radius, 0.5):
			return p
	return _dir(rng.randf() * TAU) * far


static func _prop(
	w: Dictionary, asset: String, pos: Vector3, rot_y: float, scale: float, radius: float
) -> void:
	w.props.append({"asset": asset, "pos": pos, "rot_y": rot_y, "scale": scale, "radius": radius})


## Square pen of side*side fence segments, with a gate on the side facing the village.
static func _add_pen(
	w: Dictionary, taken: Array, center: Vector3, side: int, asset: String
) -> void:
	var step: float = 1.16 * 2.4
	var half: float = step * side * 0.5
	var gate: int = int(roundf(_yaw(center, w.square) / (PI * 0.5)))
	gate = posmod(gate, 4)
	for edge in 4:
		var out: Vector3 = _dir(edge * PI * 0.5).round()
		var tangent := Vector3(out.z, 0.0, -out.x)
		for i in side:
			if edge == gate and i == int(side / 2.0):
				continue
			var mid: Vector3 = center + out * half + tangent * (-half + step * (i + 0.5))
			var yaw: float = atan2(tangent.x, tangent.z)
			# The fence mesh sits at local x = -1.0, so shift the origin to put the mesh on the edge.
			var origin: Vector3 = mid + Vector3(cos(yaw), 0.0, -sin(yaw)) * 2.4
			_prop(w, asset, Vector3(origin.x, 0.0, origin.z), yaw, 2.4, 0.0)
	taken.append([center, half * 1.42])


static func _add_animals(
	w: Dictionary, rng: RandomNumberGenerator, pen: Vector3, coop: Vector3
) -> void:
	var groups: Array = [
		["sheep", pen, rng.randi_range(3, 5), 3.0],
		["chicken", coop, rng.randi_range(3, 6), 2.0],
		["dog", w.square, rng.randi_range(1, 2), 8.0]
	]
	for g: Array in groups:
		var center: Vector3 = g[1]
		var spread: float = g[3]
		for i in int(g[2]):
			var pos: Vector3 = (
				center + _dir(rng.randf() * TAU) * rng.randf_range(0.4, minf(spread, 3.0))
			)
			w.animals.append(
				{"id": "a%d" % w.animals.size(), "species": g[0], "pos": pos, "home_radius": spread}
			)


static func _add_camp(
	w: Dictionary, taken: Array, rng: RandomNumberGenerator, config: Dictionary
) -> void:
	var center: Vector3 = w.camp.pos
	var back: float = atan2(center.x, center.z)
	for i in 3:
		var p: Vector3 = center + _dir(back + (i - 1) * 1.1) * 5.5
		_prop(w, "tent", p, _yaw(p, center), 5.0, 1.3)
		taken.append([p, 1.3])
	for s: float in [-1.0, 1.0]:
		var gate: Vector3 = center + _dir(back + PI + s * 0.5) * 6.0
		_prop(w, "banner_patternA_red", gate, _yaw(gate, w.square), 1.0, 0.0)
		_prop(w, "torch_lit", center + _dir(back + s * PI * 0.5) * 3.5, 0.0, 1.2, 0.0)
	var count: int = clampi(int(config.get("enemies", rng.randi_range(4, 6))), 1, 10)
	for i in count:
		var model: String = ENEMY_MODELS[0] if i % 3 == 0 else ENEMY_MODELS[1]
		var warrior: bool = model == ENEMY_MODELS[0]
		var p: Vector3 = center + _dir(back + PI + i * TAU / count) * rng.randf_range(2.0, 3.8)
		w.camp.enemies.append(
			{
				"id": "e%d" % i,
				"model": model,
				"pos": p,
				"hp": 60 if warrior else 35,
				"damage": 14 if warrior else 8
			}
		)
	w.chest.pos = center + _dir(back) * 2.0
	w.chest.loot = {"coins": rng.randi_range(40, 90), "potion": rng.randi_range(1, 3)}


static func _add_loot(
	w: Dictionary, taken: Array, rng: RandomNumberGenerator, pen: Vector3, coop: Vector3
) -> void:
	for item: String in ["herb", "wood", "ore"]:
		for i in 5:
			var p: Vector3 = _free_spot(w, taken, rng, 0.5, 21.0, float(w.size) - 12.0)
			taken.append([p, 0.5])
			w.loot.append({"id": "l%d" % w.loot.size(), "item": item, "pos": p})
			if item == "wood":
				_prop(w, "resource_lumber", p + Vector3(1.0, 0.0, 0.0), rng.randf() * TAU, 3.0, 0.0)
	for group: Array in [["wool", pen], ["egg", coop]]:
		var center: Vector3 = group[1]
		for i in 4:
			var p: Vector3 = (
				center + _dir(i * PI * 0.5 + rng.randf_range(0.2, 1.2)) * rng.randf_range(1.0, 2.6)
			)
			w.loot.append({"id": "l%d" % w.loot.size(), "item": group[0], "pos": p})


static func _add_npcs(
	w: Dictionary, rng: RandomNumberGenerator, pen: Vector3, coop: Vector3
) -> void:
	var homes: Array = []
	var places: Dictionary = {}
	for b: Dictionary in w.buildings:
		if b.kind == "home":
			homes.append(b)
		else:
			places[b.kind] = _door(b)
	if homes.is_empty():
		return
	places["pen"] = pen
	places["coop"] = coop
	places["forest"] = w.loot[0].pos
	var firsts: Array = _shuffled(rng, FIRST)
	var surnames: Array = _shuffled(rng, FAMILY)
	var count: int = mini(rng.randi_range(10, JOBS.size()), firsts.size())
	for i in count:
		var job: Array = JOBS[i]
		var h: int = i % homes.size()
		var home: Dictionary = homes[h]
		var work: Vector3 = places.get(job[2], w.square)
		w.npcs.append(
			{
				"id": "n%d" % i,
				"name": "%s %s" % [firsts[i], surnames[h]],
				"occupation": job[0],
				"age": rng.randi_range(18, 68),
				"model": job[1],
				"home": _door(home),
				"work": work,
				"personality":
				{
					"sociable": _trait(rng, job[3]),
					"diligent": _trait(rng, job[4]),
					"brave": _trait(rng, job[5])
				},
				"friends": [],
				"line": ""
			}
		)
	# Families are friends; sociable people make more friends outside the home.
	for i in count:
		for j in range(i + 1, count):
			if i % homes.size() == j % homes.size():
				_befriend(w.npcs[i], w.npcs[j])
	for i in count:
		var npc: Dictionary = w.npcs[i]
		var wanted: int = 1 + int(float(npc.personality.sociable) * 2.5)
		for attempt in 20:
			if npc.friends.size() >= wanted:
				break
			var other: int = rng.randi_range(0, count - 1)
			if other != i:
				_befriend(npc, w.npcs[other])
	for npc: Dictionary in w.npcs:
		npc.line = _line(w, rng, npc)


static func _shuffled(rng: RandomNumberGenerator, source: Array) -> Array:
	var a: Array = source.duplicate()
	for i in range(a.size() - 1, 0, -1):
		var j: int = rng.randi_range(0, i)
		var tmp: Variant = a[i]
		a[i] = a[j]
		a[j] = tmp
	return a


static func _trait(rng: RandomNumberGenerator, base: float) -> float:
	return snappedf(clampf(base + rng.randf_range(-0.2, 0.2), 0.0, 1.0), 0.01)


static func _befriend(a: Dictionary, b: Dictionary) -> void:
	if not a.friends.has(b.id):
		a.friends.append(b.id)
		b.friends.append(a.id)


static func _line(w: Dictionary, rng: RandomNumberGenerator, npc: Dictionary) -> String:
	var p: Dictionary = npc.personality
	var lines: Array = ["Good day. A %s's work is never done." % npc.occupation]
	if float(p.brave) < 0.45:
		lines.append("Keep off the camp road. I hear bones rattling at night.")
	elif float(p.brave) > 0.7:
		lines.append("Those skeletons won't frighten me.")
	if float(p.sociable) > 0.65:
		lines.append("Come by the tavern, everyone does!")
	if float(p.diligent) > 0.75:
		lines.append("Can't stop long, there is work waiting.")
	if not npc.friends.is_empty():
		var friend_id: String = npc.friends[rng.randi_range(0, npc.friends.size() - 1)]
		for other: Dictionary in w.npcs:
			if other.id == friend_id:
				lines.append("Have you met %s? A good friend of mine." % other.name)
	return lines[rng.randi_range(0, lines.size() - 1)]


static func _add_decor(
	w: Dictionary, taken: Array, rng: RandomNumberGenerator, coop: Vector3
) -> void:
	for i in 4:
		var p: Vector3 = _dir(i * PI * 0.5 + PI * 0.25) * 6.0
		if _road_distance(w, p) > ROAD_HALF and _is_free(taken, p, 0.3, 0.0):
			_prop(w, "torch_lit", p, 0.0, 1.2, 0.3)
			taken.append([p, 0.3])
	var near: Dictionary = {
		"tavern": [["keg", 0.6, 0.6], ["table_medium_tablecloth", 0.8, 0.8], ["barrel", 5.0, 0.55]],
		"blacksmith": [["weaponrack", 5.0, 0.6], ["barrel", 5.0, 0.55], ["crate_A_big", 5.0, 0.6]],
		"market": [["sack", 5.0, 0.4], ["crate_B_small", 5.0, 0.4], ["crate_A_big", 5.0, 0.6]],
		"windmill": [["sack", 5.0, 0.4], ["wheelbarrow", 5.0, 0.7]],
		"tower": [["flag_blue", 4.0, 0.0]],
		"home": [["barrel", 5.0, 0.55]],
		"church": []
	}
	for b: Dictionary in w.buildings:
		for item: Array in near.get(b.kind, []):
			for attempt in 20:
				var at: Vector3 = b.pos
				var p: Vector3 = (
					at
					+ (
						_dir(float(b.rot_y) + rng.randf_range(1.0, TAU - 1.0))
						* (float(b.radius) + float(item[2]) + 0.3)
					)
				)
				if (
					_road_distance(w, p) > ROAD_HALF + float(item[2])
					and _is_free(taken, p, item[2], 0.1)
				):
					_prop(w, item[0], p, rng.randf() * TAU, item[1], item[2])
					taken.append([p, item[2]])
					break
	var cart: Vector3 = coop + Vector3(0.0, 0.0, 2.8)
	_prop(w, "wheelbarrow", cart, rng.randf() * TAU, 5.0, 0.0)
	for i in 16:
		var p: Vector3 = _free_spot(w, taken, rng, 0.6, 10.0, 29.0)
		if _is_free(taken, p, 0.6, 0.3):
			var tree: bool = i % 2 == 0
			var asset: String = (
				("tree_single_A" if i % 4 == 0 else "tree_single_B")
				if tree
				else ("rock_single_A" if i % 4 == 1 else "rock_single_C")
			)
			_prop(w, asset, p, rng.randf() * TAU, 3.5 if tree else 3.0, 0.6 if tree else 0.45)
			taken.append([p, 0.6])


static func _add_forest(w: Dictionary, taken: Array, rng: RandomNumberGenerator) -> void:
	var size: float = w.size
	var x: float = -size + 2.0
	while x <= size - 2.0:
		var z: float = -size + 2.0
		while z <= size - 2.0:
			var p := Vector3(x + rng.randf_range(-1.2, 1.2), 0.0, z + rng.randf_range(-1.2, 1.2))
			z += 4.0
			if (
				p.length() < size - 10.0
				or _road_distance(w, p) < 4.0
				or not _is_free(taken, p, 1.0, 0.3)
			):
				continue
			var cluster: bool = (
				maxf(absf(p.x), absf(p.z)) > size - 5.0
				and rng.randf() < 0.3
				and _road_distance(w, p) > 6.0
				and _is_free(taken, p, 2.4, 0.3)
			)
			var asset: String
			if cluster:
				asset = "trees_A_medium" if rng.randf() < 0.5 else "trees_B_large"
			else:
				asset = "tree_single_A" if rng.randf() < 0.5 else "tree_single_B"
			_prop(w, asset, p, rng.randf() * TAU, 3.5, 2.4 if cluster else 0.7)
		x += 4.0


static func _add_mountains(w: Dictionary, rng: RandomNumberGenerator) -> void:
	var edge: float = float(w.size) + 12.0
	for side in 4:
		var out: Vector3 = _dir(side * PI * 0.5).round()
		var tangent := Vector3(out.z, 0.0, -out.x)
		for i in 6:
			var p: Vector3 = (
				out * (edge + rng.randf_range(0.0, 4.0)) + tangent * (-edge + edge * 0.4 * i)
			)
			var asset: String = "mountain_A_grass_trees" if rng.randf() < 0.65 else "hills_A_trees"
			_prop(w, asset, Vector3(p.x, 0.0, p.z), rng.randf() * TAU, 12.0, 0.0)


static func _quest(
	w: Dictionary,
	title: String,
	giver: Dictionary,
	type: String,
	target: String,
	count: int,
	coins: int,
	requires: Array
) -> String:
	var id: String = "q%d" % w.quests.size()
	w.quests.append(
		{
			"id": id,
			"title": title,
			"giver": giver.id,
			"type": type,
			"target": target,
			"count": count,
			"reward": {"coins": coins},
			"requires": requires
		}
	)
	return id


static func _add_quests(w: Dictionary, rng: RandomNumberGenerator) -> void:
	var by_job: Dictionary = {}
	for npc: Dictionary in w.npcs:
		by_job[npc.occupation] = npc
	var stock: Dictionary = {}
	for l: Dictionary in w.loot:
		stock[l.item] = int(stock.get(l.item, 0)) + 1
	var kinds: Array = []
	for b: Dictionary in w.buildings:
		kinds.append(b.kind)
	if w.npcs.size() < 4:
		return
	var host: Dictionary = by_job["innkeeper"]
	var smith: Dictionary = by_job["blacksmith"]
	var guard: Dictionary = by_job["guard"]
	var first: String = _quest(
		w, "Meet %s the smith" % smith.name.get_slice(" ", 0), host, "talk", smith.id, 1, 5, []
	)
	var errands: Array = [
		["ore", "blacksmith", "Ore for the forge"],
		["herb", "priest", "Healing herbs"],
		["wood", "miller", "Timber for the mill"],
		["wool", "shepherd", "Gather the loose wool"],
		["egg", "farmer", "Find the eggs"]
	]
	for e: Array in _shuffled(rng, errands).slice(0, 3):
		if by_job.has(e[1]) and stock.has(e[0]):
			var need: int = rng.randi_range(2, mini(4, int(stock[e[0]])))
			_quest(w, e[2], by_job[e[1]], "collect", e[0], need, need * 5, [first])
	var friend_id: String = (
		host.friends[rng.randi_range(0, host.friends.size() - 1)]
		if not host.friends.is_empty()
		else guard.id
	)
	for npc: Dictionary in w.npcs:
		if npc.id == friend_id:
			_quest(w, "Word for %s" % npc.name.get_slice(" ", 0), host, "talk", npc.id, 1, 8, [first])
	for kind: String in _shuffled(rng, ["church", "windmill", "well", "market"]):
		if kinds.has(kind):
			_quest(w, "See the %s" % kind, host, "visit", kind, 1, 5, [])
			break
	var scout: String = _quest(w, "Scout the skeleton camp", guard, "visit", "camp", 1, 15, [first])
	var foes: int = w.camp.enemies.size()
	_quest(w, "Break the skeleton camp", guard, "defeat", "skeleton", foes, foes * 10, [scout])


# ---------------------------------------------------------------- validation


static func validate(world: Dictionary) -> Array:
	var out: Array = []
	for key: String in [
		"seed",
		"size",
		"square",
		"spawn",
		"roads",
		"buildings",
		"props",
		"npcs",
		"animals",
		"camp",
		"loot",
		"chest",
		"quests"
	]:
		if not world.has(key):
			out.append("missing key " + key)
	if not out.is_empty():
		return out
	var size: float = world.size
	_check_point(out, size, world.square, "square")
	_check_point(out, size, world.spawn, "spawn")
	_check_point(out, size, world.camp.pos, "camp")
	_check_point(out, size, world.chest.pos, "chest")
	if int(world.chest.loot.coins) < 0 or int(world.chest.loot.potion) < 0:
		out.append("negative chest loot")
	if world.roads.is_empty():
		out.append("no roads")
	for road: Array in world.roads:
		if road.size() < 2:
			out.append("road too short")

	var ids: Dictionary = {}
	var kinds: Dictionary = {}
	for list: Array in [
		world.buildings, world.npcs, world.animals, world.camp.enemies, world.loot, world.quests
	]:
		for item: Dictionary in list:
			if ids.has(item.id):
				out.append("duplicate id " + str(item.id))
			ids[item.id] = true

	for i in world.buildings.size():
		var b: Dictionary = world.buildings[i]
		kinds[b.kind] = true
		_check_point(out, size, b.pos, "building " + str(b.id))
		if not KINDS.has(b.kind):
			out.append("unknown building kind " + str(b.kind))
		if not PROPS.has(b.asset):
			out.append("unknown asset " + str(b.asset))
		for j in range(i + 1, world.buildings.size()):
			var o: Dictionary = world.buildings[j]
			var at: Vector3 = b.pos
			if at.distance_to(o.pos) < float(b.radius) + float(o.radius):
				out.append("buildings overlap %s %s" % [b.id, o.id])
	for kind: String in KINDS:
		if not kinds.has(kind):
			out.append("no building of kind " + kind)
	for p: Dictionary in world.props:
		if not PROPS.has(p.asset):
			out.append("unknown asset " + str(p.asset))

	var npcs: Dictionary = {}
	for n: Dictionary in world.npcs:
		npcs[n.id] = n
	if npcs.is_empty():
		out.append("no npcs")
	for n: Dictionary in world.npcs:
		_check_point(out, size, n.home, "home of " + str(n.id))
		_check_point(out, size, n.work, "work of " + str(n.id))
		if not NPC_MODELS.has(n.model):
			out.append("unknown npc model " + str(n.model))
		for t: String in ["sociable", "diligent", "brave"]:
			var v: float = n.personality.get(t, -1.0)
			if v < 0.0 or v > 1.0:
				out.append("bad personality %s %s" % [n.id, t])
		for f: String in n.friends:
			if f == n.id or not npcs.has(f) or not npcs[f].friends.has(n.id):
				out.append("bad friendship %s %s" % [n.id, f])
	for a: Dictionary in world.animals:
		_check_point(out, size, a.pos, "animal " + str(a.id))
		if not SPECIES.has(a.species):
			out.append("unknown species " + str(a.species))
	for e: Dictionary in world.camp.enemies:
		_check_point(out, size, e.pos, "enemy " + str(e.id))
		if not ENEMY_MODELS.has(e.model) or int(e.hp) <= 0:
			out.append("bad enemy " + str(e.id))
	var stock: Dictionary = {}
	for l: Dictionary in world.loot:
		_check_point(out, size, l.pos, "loot " + str(l.id))
		stock[l.item] = int(stock.get(l.item, 0)) + 1

	_check_reach(out, world)
	_check_quests(out, world, npcs, kinds, stock)
	return out


static func _check_point(out: Array, size: float, p: Vector3, what: String) -> void:
	if p.y != 0.0 or absf(p.x) > size or absf(p.z) > size:
		out.append(what + " is outside the play area")


## Flood fill from the square over a 1 m grid; solid circles are grown by the agent radius.
static func _check_reach(out: Array, world: Dictionary) -> void:
	var half: int = int(ceilf(float(world.size) / CELL))
	var width: int = half * 2 + 1
	var grid := PackedByteArray()  # 0 open, 1 blocked, 2 reached
	grid.resize(width * width)
	var solids: Array = world.buildings + world.props
	for s: Dictionary in solids:
		var radius: float = s.radius
		if radius <= 0.0:
			continue
		var r: float = radius + AGENT
		var c: Vector3 = s.pos
		for x in range(maxi(-half, floori(c.x - r)), mini(half, ceili(c.x + r)) + 1):
			for z in range(maxi(-half, floori(c.z - r)), mini(half, ceili(c.z + r)) + 1):
				if Vector2(x - c.x, z - c.z).length() < r:
					grid[(x + half) + (z + half) * width] = 1
	var square: Vector3 = world.square
	var start: int = (roundi(square.x) + half) + (roundi(square.z) + half) * width
	if start < 0 or start >= grid.size() or grid[start] == 1:
		out.append("square is blocked")
		return
	grid[start] = 2
	var queue: Array[int] = [start]
	var head: int = 0
	while head < queue.size():
		var cell: int = queue[head]
		head += 1
		var cx: int = cell % width
		var cz: int = cell / width
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var nx: int = cx + d.x
			var nz: int = cz + d.y
			if nx < 0 or nz < 0 or nx >= width or nz >= width:
				continue
			var next: int = nx + nz * width
			if grid[next] == 0:
				grid[next] = 2
				queue.append(next)

	var targets: Array = [
		["spawn", world.spawn], ["camp", world.camp.pos], ["chest", world.chest.pos]
	]
	for l: Dictionary in world.loot:
		targets.append(["loot " + str(l.id), l.pos])
	for n: Dictionary in world.npcs:
		targets.append(["home of " + str(n.id), n.home])
		targets.append(["work of " + str(n.id), n.work])
	for b: Dictionary in world.buildings:
		targets.append(["door of " + str(b.id), _door(b)])
	for t: Array in targets:
		var p: Vector3 = t[1]
		var ok: bool = false
		for s: Dictionary in solids:
			if float(s.radius) > 0.0 and p.distance_to(s.pos) < float(s.radius):
				out.append("%s is inside a solid" % t[0])
				break
		for x in range(floori(p.x), ceili(p.x) + 1):
			for z in range(floori(p.z), ceili(p.z) + 1):
				if (
					absi(x) <= half
					and absi(z) <= half
					and grid[(x + half) + (z + half) * width] == 2
				):
					ok = true
		if not ok:
			out.append("%s is unreachable" % t[0])


static func _check_quests(
	out: Array, world: Dictionary, npcs: Dictionary, kinds: Dictionary, stock: Dictionary
) -> void:
	if world.quests.is_empty():
		out.append("no quests")
	var needed: Dictionary = {}
	var foes: int = 0
	for q: Dictionary in world.quests:
		var id: String = q.id
		if not npcs.has(q.giver):
			out.append(id + " has no giver")
		if int(q.count) < 1 or int(q.reward.coins) < 0:
			out.append(id + " has a bad count or reward")
		match str(q.type):
			"collect":
				needed[q.target] = int(needed.get(q.target, 0)) + int(q.count)
				if int(needed[q.target]) > int(stock.get(q.target, 0)):
					out.append(id + " needs more loot than exists")
			"defeat":
				foes += int(q.count)
				if q.target != "skeleton" or foes > world.camp.enemies.size():
					out.append(id + " needs more enemies than exist")
			"talk":
				if not npcs.has(q.target) or q.target == q.giver:
					out.append(id + " has a bad talk target")
			"visit":
				if q.target != "camp" and not kinds.has(q.target):
					out.append(id + " visits a missing place")
			_:
				out.append(id + " has an unknown type")
	# Repeatedly complete whatever is unlocked; anything left has a missing or circular requirement.
	var done: Dictionary = {}
	var progressed: bool = true
	while progressed:
		progressed = false
		for q: Dictionary in world.quests:
			if not done.has(q.id) and q.requires.all(func(r: Variant) -> bool: return done.has(r)):
				done[q.id] = true
				progressed = true
	for q: Dictionary in world.quests:
		if not done.has(q.id):
			out.append(str(q.id) + " can never unlock")
