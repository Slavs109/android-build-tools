extends Node3D
## Hollowmere: integrates the shared framework, world generator and feel modules.

const Actor := preload("res://actor.gd")
const Nav := preload("res://nav.gd")
const Bot := preload("res://bot.gd")
const WorldGen := preload("res://procgen/world_gen.gd")
const Brain := preload("res://framework/npc_brain.gd")
const Inventory := preload("res://framework/inventory.gd")
const Health := preload("res://framework/health.gd")
const Cooldown := preload("res://framework/cooldown.gd")
const QuestLog := preload("res://framework/quest_log.gd")
const DayNight := preload("res://framework/day_night.gd")
const Feel := preload("res://fx/game_feel.gd")
const Sfx := preload("res://fx/sfx.gd")
const Hud := preload("res://fx/hud.gd")
const SaveStore := preload("res://save_store.gd")

var seed_value := 7
var save_path := "user://hollowmere.json"
var world := {}
var nav := Nav.new()
var player: Actor
var npcs: Array = []
var animals: Array = []
var enemies: Array = []
var loot: Array = []
var chest: Node3D
var chest_open := false
var coins := 0
var inventory := Inventory.new()
var health := Health.new(100, 2)
var quests := QuestLog.new()
var attack_cd := Cooldown.new(0.55)
var dodge_cd := Cooldown.new(1.2)
var dodge_time := 0.0
var blockers: Array = []
var visited := {}
var camera: Camera3D
var sun: DirectionalLight3D
var day: Node
var feel: Node
var sfx: Node
var hud: CanvasLayer
var bot: Node
var rng := RandomNumberGenerator.new()
var think_timer := 0.0
var step_timer := 0.0
var torches: Array = []
var won := false
var guide: MeshInstance3D
var _tinted := {}
const FOLIAGE_TINT := Color(0.72, 0.66, 0.36)

func _ready() -> void:
	var args := {}
	for a in OS.get_cmdline_user_args():
		var parts := a.trim_prefix("--").split("=")
		args[parts[0]] = parts[1] if parts.size() > 1 else "1"
	seed_value = int(args.get("seed", seed_value))
	rng.seed = seed_value
	world = WorldGen.generate(seed_value)
	_environment()
	_ground()
	_structures()
	nav.setup(world.size, blockers)
	_people()
	_items()
	_systems()
	if args.has("bot") or args.has("shots"):
		bot = Bot.new()
		add_child(bot)
		bot.start(self, args)
	else:
		_load()
	_refresh_hud()

## Save when Android backgrounds or closes the app, so progress is never lost.
func _notification(what: int) -> void:
	if bot or player == null:
		return
	if what in [NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_GO_BACK_REQUEST, NOTIFICATION_WM_CLOSE_REQUEST]:
		save_game()

# ---------- world construction ----------

func _environment() -> void:
	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.light_energy = 0.75
	sun.directional_shadow_max_distance = 45.0
	sun.rotation_degrees = Vector3(-50, -35, 0)
	add_child(sun)
	var env := Environment.new()
	var sky := Sky.new()
	sky.sky_material = ProceduralSkyMaterial.new()
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.9
	env.fog_enabled = true
	env.fog_density = 0.004
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	day = DayNight.new()
	add_child(day)
	day.day_length = 420.0
	day.hour = 10.0
	day.setup(sun, env)
	camera = Camera3D.new()
	camera.fov = 45.0
	camera.current = true
	add_child(camera)

func _pbr(kind: String, tile: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = load("res://assets/textures/%s_albedo.png" % kind)
	m.normal_enabled = true
	m.normal_texture = load("res://assets/textures/%s_normal.png" % kind)
	m.roughness_texture = load("res://assets/textures/%s_rough.png" % kind)
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE / tile
	return m

func _mesh(mesh: Mesh, material: Material, at: Vector3) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = material
	mi.position = at
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mi

func _ground() -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * (world.size * 2.0 + 60.0)
	_mesh(plane, _pbr("grass", 6.0), Vector3.ZERO)
	var dirt := _pbr("dirt", 4.0)
	var height := 0.01
	for road: Array in world.roads:
		for i in road.size() - 1:
			var a: Vector3 = road[i]
			var b: Vector3 = road[i + 1]
			var box := BoxMesh.new()
			box.size = Vector3(2.6, 0.02, a.distance_to(b) + 1.3)
			height += 0.0002  # avoids z-fighting between overlapping segments
			var mi := _mesh(box, dirt, (a + b) * 0.5 + Vector3(0, height, 0))
			mi.rotation.y = atan2(b.x - a.x, b.z - a.z)
			for end in [a, b]:
				var cap := CylinderMesh.new()
				cap.top_radius = 1.3
				cap.bottom_radius = 1.3
				cap.height = 0.02
				cap.radial_segments = 16
				height += 0.0002
				_mesh(cap, dirt, end + Vector3(0, height, 0))
	var rim := CylinderMesh.new()
	rim.top_radius = 7.8
	rim.bottom_radius = 7.8
	rim.height = 0.03
	_mesh(rim, dirt, world.square + Vector3(0, 0.015, 0))
	for i in 4:
		var angle := PI * 0.25 + i * PI * 0.5
		_torch(world.square + Vector3(cos(angle), 0, sin(angle)) * 7.4)
	var disc := CylinderMesh.new()
	disc.top_radius = 7.0
	disc.bottom_radius = 7.0
	disc.height = 0.06
	_mesh(disc, _pbr("cobble", 3.5), world.square + Vector3(0, 0.02, 0))

func prop_scene(asset: String) -> PackedScene:
	for ext in ["gltf", "glb"]:
		var file := "res://assets/props/%s.%s" % [asset, ext]
		if ResourceLoader.exists(file):
			return load(file)
	push_warning("missing asset " + asset)
	return null

func place(asset: String, at: Vector3, rot: float, size: float, radius: float) -> Node3D:
	var scene := prop_scene(asset)
	if scene == null:
		return null
	var node: Node3D = scene.instantiate()
	node.position = at
	node.rotation.y = rot
	node.scale = Vector3.ONE * size
	add_child(node)
	if not asset.begins_with("building"):
		for mi: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if asset.begins_with("tree") or asset.begins_with("hills") or asset.begins_with("mountain") or asset == "tent":
		_tint(node, FOLIAGE_TINT)
	if radius > 0.0:
		var body := StaticBody3D.new()
		var shape := CollisionShape3D.new()
		var cylinder := CylinderShape3D.new()
		cylinder.radius = radius
		cylinder.height = 3.0
		shape.shape = cylinder
		body.add_child(shape)
		body.position = at + Vector3(0, 1.5, 0)
		add_child(body)
		blockers.append({"pos": at, "radius": radius})
	return node

## The source foliage is mint green; pull it towards the olive of the grass. One material per source.
func _tint(node: Node, color: Color) -> void:
	for mi: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			var source: Material = mi.mesh.surface_get_material(i)
			if not source is StandardMaterial3D:
				continue
			if not _tinted.has(source):
				var copy: StandardMaterial3D = source.duplicate()
				copy.albedo_color *= color
				_tinted[source] = copy
			mi.set_surface_override_material(i, _tinted[source])

func _structures() -> void:
	for b in world.buildings:
		place(b.asset, b.pos, b.rot_y, b.scale, b.radius)
		if b.kind in ["tavern", "blacksmith", "church"]:
			var front := Vector3(sin(b.rot_y), 0, cos(b.rot_y))
			_torch(b.pos + front * (b.radius + 0.4) + front.cross(Vector3.UP) * 1.2)
	for p in world.props:
		place(p.asset, p.pos, p.rot_y, p.scale, p.radius)
	_torch(world.camp.pos + Vector3(1.5, 0, 0))

func _torch(at: Vector3) -> void:
	place("torch_lit", at + Vector3(0, 0.45, 0), 0.0, 1.2, 0.0)
	var light := OmniLight3D.new()
	light.position = at + Vector3(0, 1.8, 0)
	light.light_color = Color(1.0, 0.6, 0.25)
	light.omni_range = 7.0
	add_child(light)
	torches.append(light)
	var flame := CPUParticles3D.new()
	flame.position = at + Vector3(0, 1.45, 0)
	flame.amount = 14
	flame.lifetime = 0.55
	flame.direction = Vector3.UP
	flame.spread = 12.0
	flame.gravity = Vector3(0, 1.2, 0)
	flame.initial_velocity_min = 0.2
	flame.initial_velocity_max = 0.6
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * 0.16
	var fire := StandardMaterial3D.new()
	fire.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	fire.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	fire.albedo_color = Color(1.0, 0.55, 0.12)
	quad.material = fire
	flame.mesh = quad
	add_child(flame)

func _actor(file: String, at: Vector3, size: float, radius: float, info: Dictionary) -> Actor:
	var a: Actor = Actor.new()
	add_child(a)
	a.setup("res://assets/" + file + ".glb", size, radius)
	a.position = nav_point(at)
	a.data = info
	return a

func nav_point(p: Vector3) -> Vector3:
	var c: Vector2i = nav.open_cell(p)
	return Vector3(c.x, 0, c.y)

func _people() -> void:
	player = _actor("characters/Knight", world.spawn, 0.75, 0.4, {})
	var ring := TorusMesh.new()
	ring.inner_radius = 0.55
	ring.outer_radius = 0.68
	player.add_child(_marker(ring, Color(1.0, 0.82, 0.25), Vector3(0, 0.08, 0)))
	var arrow := CylinderMesh.new()
	arrow.top_radius = 0.0
	arrow.bottom_radius = 0.32
	arrow.height = 0.8
	arrow.radial_segments = 6
	guide = _marker(arrow, Color(1.0, 0.82, 0.25), Vector3.ZERO)
	add_child(guide)
	for n in world.npcs:
		var a := _actor("characters/" + n.model, n.home, 0.75 if n.age >= 14 else 0.55, 0.35, n)
		a.data.action = "wander"
		var tag := Label3D.new()
		tag.text = n.name
		tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		tag.position.y = 2.4
		tag.font_size = 40
		tag.pixel_size = 0.006
		tag.outline_size = 10
		tag.visibility_range_end = 14.0
		a.add_child(tag)
		npcs.append(a)
	for info in world.animals:
		var a := _actor("animals/" + info.species, info.pos, 1.0, 0.25, info.duplicate())
		a.data.wait = rng.randf_range(0.0, 4.0)
		animals.append(a)
	for e in world.camp.enemies:
		var a := _actor("characters/" + e.model, e.pos, 0.75, 0.4, e.duplicate())
		a.data.health = Health.new(e.hp, 0)
		a.data.cool = 0.0
		enemies.append(a)

func _marker(mesh: Mesh, color: Color, at: Vector3) -> MeshInstance3D:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = color
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = material
	mi.position = at
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi

## Where the first active quest wants the player to go, or null.
func objective() -> Variant:
	for q in quests.active():
		var spots: Array = []
		match q.type:
			"talk": spots = npcs.filter(func(n): return n.data.id == q.target).map(func(n): return n.position)
			"collect": spots = loot.filter(func(l): return l.data.item == q.target).map(func(l): return l.data.pos)
			"defeat": spots = enemies.filter(func(e): return not e.data.health.is_dead()).map(func(e): return e.position)
			"visit":
				spots = [world.camp.pos] if q.target == "camp" else world.buildings.filter(func(b): return b.kind == q.target).map(func(b): return b.pos)
		if spots.is_empty():
			continue
		spots.sort_custom(func(a, b): return player.position.distance_squared_to(a) < player.position.distance_squared_to(b))
		return spots[0]
	return null

## The arrow hovers over a nearby objective and points the way to a distant one.
func _guide() -> void:
	var goal: Variant = objective()
	guide.visible = goal != null
	if goal == null:
		return
	var to: Vector3 = goal - player.position
	to.y = 0.0
	var bob := sin(Time.get_ticks_msec() * 0.005) * 0.15
	if to.length() < 5.0:
		guide.position = goal + Vector3(0, 3.4 + bob, 0)
		guide.rotation = Vector3(PI, 0, 0)
	else:
		guide.position = player.position + to.normalized() * 1.7 + Vector3(0, 0.25, 0)
		guide.rotation = Vector3(PI * 0.5, atan2(to.x, to.z), 0)

func _items() -> void:
	for l in world.loot:
		var node := place("coin" if l.item == "coin" else "sack", l.pos + Vector3(0, 0.5, 0), 0.0, 1.6 if l.item == "coin" else 6.0, 0.0)
		if node:
			loot.append({"node": node, "data": l})
	chest = place("chest", world.chest.pos, 0.0, 0.7, 0.0)

func _systems() -> void:
	feel = Feel.new()
	add_child(feel)
	sfx = Sfx.new()
	add_child(sfx)
	hud = Hud.new()
	add_child(hud)
	quests.setup(world.quests)
	hud.attack_pressed.connect(attack)
	hud.interact_pressed.connect(interact)
	hud.dodge_pressed.connect(dodge)
	hud.inventory_pressed.connect(func(): hud.toggle_inventory(inventory.items()))
	hud.save_pressed.connect(save_game)

# ---------- player actions ----------

func attack() -> void:
	if health.is_dead() or not attack_cd.use():
		return
	player.act("1H_Melee_Attack_Slice_Horizontal", 1.8)
	sfx.play("swing")
	var forward := Vector3(sin(player.model.rotation.y), 0, cos(player.model.rotation.y))
	for e in enemies:
		var to: Vector3 = e.position - player.position
		if e.data.health.is_dead() or to.length() > 2.6 or to.normalized().dot(forward) < 0.2:
			continue
		var dealt: int = e.data.health.damage(rng.randi_range(16, 24))
		feel.hit_stop()
		feel.shake(0.25)
		feel.burst(self, e.position + Vector3(0, 1.2, 0), Color(1.0, 0.85, 0.4))
		feel.popup(self, e.position + Vector3(0, 2.2, 0), str(dealt), Color.WHITE)
		feel.haptic(30)
		sfx.play("hit")
		e.position += to.normalized() * 0.3
		if e.data.health.is_dead():
			e.busy = 0.0
			e.act("Death_A")
			e.busy = 9999.0
			e.collision_layer = 0
			e.collision_mask = 0
			_reward(rng.randi_range(4, 9))
			_progress("defeat", "skeleton")
		else:
			e.act("Hit_A", 1.5)

func dodge() -> void:
	if health.is_dead() or not dodge_cd.use():
		return
	dodge_time = 0.35
	player.busy = 0.0
	player.act("Dodge_Forward", 1.4)

## The closest villager in reach, preferring one a quest asks the player to speak with.
func nearest_talker() -> Actor:
	var wanted: Array = quests.active().filter(func(q): return q.type == "talk").map(func(q): return q.target)
	var best: Actor = null
	var best_score := INF
	for n in npcs:
		var d: float = player.position.distance_to(n.position)
		var score := d - (10.0 if n.data.id in wanted else 0.0)
		if d < 2.4 and score < best_score:
			best = n
			best_score = score
	return best

func interact() -> void:
	if health.is_dead():
		return
	if chest and not chest_open and player.position.distance_to(world.chest.pos) < 2.6:
		chest_open = true
		player.act("Interact")
		sfx.play("chest")
		feel.burst(self, chest.position + Vector3(0, 1.0, 0), Color(1.0, 0.8, 0.2), 32)
		_reward(world.chest.loot.coins)
		inventory.add("potion", world.chest.loot.potion)
		chest.scale.y *= 0.8
		return
	var who := nearest_talker()
	if who:
		player.face(who.position - player.position, 1.0)
		who.face(player.position - who.position, 1.0)
		who.path.clear()
		who.data.talking = 3.0
		player.act("Interact")
		sfx.play("ui")
		hud.show_dialog("%s, %s" % [who.data.name, who.data.occupation], who.data.line)
		_progress("talk", who.data.id)
	elif health.hp < health.max_hp and inventory.remove("potion"):
		health.heal(45)
		sfx.play("pickup")
		feel.popup(self, player.position + Vector3(0, 2.3, 0), "+45", Color(0.4, 1.0, 0.4))
		_refresh_hud()

func _reward(amount: int) -> void:
	coins += amount
	sfx.play("coin")
	feel.popup(self, player.position + Vector3(0, 2.4, 0), "+%d coins" % amount, Color(1.0, 0.85, 0.3))
	_refresh_hud()

func _progress(type: String, target: String) -> void:
	for id in quests.progress(type, target):
		for q in quests.all():
			if q.id == id:
				coins += int(q.reward.coins)
				hud.show_banner("Quest complete", q.title)
				sfx.play("quest")
				player.act("Cheer")
	_refresh_hud()
	if not won and quests.all().all(func(q): return q.done):
		won = true
		hud.show_banner("Hollowmere is safe", "Every quest is done. Explore as long as you like.")
		save_game()

func _refresh_hud() -> void:
	hud.set_health(health.hp, health.max_hp)
	hud.set_coins(coins)
	hud.set_quests(quests.active().map(func(q): return {"title": q.title, "progress": q.progress, "count": q.count, "done": q.done}))

# ---------- persistence ----------

func save_game() -> void:
	var data := {"seed": seed_value, "coins": coins, "inventory": inventory.to_dict(), "health": health.to_dict(),
		"quests": quests.to_dict(), "chest": chest_open, "hour": day.hour, "day": day.day, "won": won,
		"pos": [player.position.x, player.position.z],
		"loot": loot.map(func(l): return l.data.id),
		"dead": enemies.filter(func(e): return e.data.health.is_dead()).map(func(e): return e.data.id)}
	var error := SaveStore.save_data(save_path, data)
	hud.toast("Game saved" if error == OK else "Save failed")

func _load() -> void:
	var data := SaveStore.load_data(save_path, {})
	if data.get("seed", -1) != seed_value:
		return
	coins = int(data.coins)
	won = data.won
	day.hour = data.hour
	inventory.from_dict(data.inventory)
	health.from_dict(data.health)
	quests.from_dict(data.quests)
	player.position = Vector3(data.pos[0], 0, data.pos[1])
	day.day = int(data.get("day", 1))
	if health.is_dead():  # saved while down: wake in the square
		health.revive()
		player.position = nav_point(world.spawn)
	chest_open = data.chest
	if chest_open and chest:
		chest.scale.y *= 0.8
	for l in loot.duplicate():
		if not l.data.id in data.loot:
			l.node.queue_free()
			loot.erase(l)
	for e in enemies:
		if e.data.id in data.dead:
			e.data.health.damage(99999)
			e.visible = false
			e.collision_layer = 0
			e.collision_mask = 0

# ---------- simulation ----------

func _physics_process(delta: float) -> void:
	if hud.inventory_open():  # the world waits while the bag is open
		return
	attack_cd.tick(delta)
	dodge_cd.tick(delta)
	day.advance(delta)
	_player(delta)
	think_timer -= delta
	var think := think_timer <= 0.0
	if think:
		think_timer = 0.5
		sfx.set_night(day.is_night())
		hud.set_clock(day.hour, day.day)
		for t in torches:
			t.light_energy = 2.2 if day.is_night() else 0.5
		_visits()
	_villagers(delta, think)
	_wildlife(delta)
	_skeletons(delta)

func _player(delta: float) -> void:
	if health.is_dead():
		return
	var v: Vector2 = bot.stick if bot else hud.move_vector()
	var dir := Vector3(v.x, 0, v.y)
	if dodge_time > 0.0:
		dodge_time -= delta
		dir = Vector3(sin(player.model.rotation.y), 0, cos(player.model.rotation.y))
		player.move(dir, 10.0, delta)
	else:
		var swinging: bool = player.busy > 0.0 and player.clip.begins_with("1H")
		player.move(dir.limit_length(1.0), 2.0 if swinging else 5.0, delta)
	var limit: float = world.size - 1.0
	player.position.x = clampf(player.position.x, -limit, limit)
	player.position.z = clampf(player.position.z, -limit, limit)
	var speed := player.velocity.length()
	player.play("Running_A" if speed > 2.5 else ("Walking_A" if speed > 0.3 else "Idle"))
	step_timer -= delta * speed
	if speed > 0.5 and step_timer <= 0.0:
		step_timer = 1.6
		sfx.play("step")
		feel.burst(self, player.position, Color(0.55, 0.45, 0.3), 4)
	for l in loot.duplicate():
		l.node.rotate_y(delta * 2.0)
		if player.position.distance_to(Vector3(l.data.pos.x, 0, l.data.pos.z)) < 1.3:
			loot.erase(l)
			l.node.queue_free()
			inventory.add(l.data.item)
			sfx.play("pickup")
			feel.burst(self, l.data.pos + Vector3(0, 0.8, 0), Color(1.0, 0.9, 0.5), 10)
			hud.toast("Picked up " + String(l.data.item).replace("_", " "))
			_progress("collect", l.data.item)
	var prompt := ""
	if not chest_open and player.position.distance_to(world.chest.pos) < 2.6:
		prompt = "Open chest"
	elif nearest_talker():
		prompt = "Talk to " + nearest_talker().data.name
	elif health.hp < health.max_hp and inventory.count("potion") > 0:
		prompt = "Drink potion"
	hud.set_prompt(prompt)

func _visits() -> void:
	if health.is_dead():
		return
	if player.position.distance_to(world.camp.pos) < 8.0:
		_progress("visit", "camp")
	for b in world.buildings:
		if player.position.distance_to(b.pos) < b.radius + 2.0:
			_progress("visit", b.kind)

func _villagers(delta: float, think: bool) -> void:
	var danger: Variant = null
	for e in enemies:
		if not e.data.health.is_dead() and e.position.distance_to(world.square) < 14.0:
			danger = e.position
	for n in npcs:
		if n.data.get("talking", 0.0) > 0.0:
			n.data.talking -= delta
			n.move(Vector3.ZERO, 0.0, delta)
			n.play("talk" if n.anim and n.anim.has_animation("talk") else "Idle")
			continue
		if think:
			var choice: Dictionary = Brain.choose(day.hour, n.data, {"position": n.position, "square": world.square, "danger_at": danger})
			if choice.action != n.data.action or (n.path.is_empty() and rng.randf() < 0.08):
				n.data.action = choice.action
				var target: Vector3 = choice.target + Vector3(rng.randf_range(-2.5, 2.5), 0, rng.randf_range(-2.5, 2.5))
				n.path = nav.path(n.position, target)
		var dir: Vector3 = n.steer()
		n.move(dir, 3.5 if n.data.action == "flee" else 1.6, delta)
		var smith: bool = n.data.model == "Smith"
		if dir != Vector3.ZERO:
			n.play("kk_Walking_A" if smith else "Walking_A")
		elif n.data.action == "work":
			n.play("kk_1H_Melee_Attack_Chop" if smith else "Interact")
			if n.busy <= 0.0:
				n.clip = ""
		else:
			n.play("kk_Idle" if smith else "Idle")

func _wildlife(delta: float) -> void:
	for a in animals:
		a.data.wait -= delta
		var near: bool = a.position.distance_to(player.position) < 1.8
		if a.path.is_empty() and (a.data.wait <= 0.0 or near):
			a.data.wait = rng.randf_range(3.0, 8.0)
			var away: Vector3 = (a.position - player.position).normalized() * 3.0 if near else Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)) * a.data.home_radius
			var goal: Vector3 = a.position + away if near else a.data.pos + away
			a.path = nav.path(a.position, goal)
			if near:
				sfx.play({"sheep": "bleat", "dog": "bark", "chicken": "cluck"}[a.data.species])
		var dir: Vector3 = a.steer()
		a.move(dir, 2.6 if near else 0.9, delta)
		a.play("walk" if dir != Vector3.ZERO else "idle")

func _skeletons(delta: float) -> void:
	for e in enemies:
		if e.data.health.is_dead():
			continue
		e.data.cool -= delta
		var to: Vector3 = player.position - e.position
		var dist := to.length()
		var dir := Vector3.ZERO
		var home: Vector3 = e.data.pos
		if not health.is_dead() and dist < 8.0 and e.position.distance_to(home) < 14.0:
			if dist > 1.6:
				dir = to.normalized()
			else:
				e.face(to, delta)
				if e.data.cool <= 0.0:
					e.data.cool = rng.randf_range(1.5, 2.2)
					e.act("1H_Melee_Attack_Chop", 1.2)
					_strike_later(e)
		elif e.position.distance_to(home) > 0.8:
			dir = (home - e.position).normalized()
		e.move(dir if e.busy <= 0.0 else Vector3.ZERO, 2.4, delta)
		e.play("Walking_A" if dir != Vector3.ZERO else "Idle")

func _strike_later(e: Actor) -> void:
	# The blow lands on the swing's downstroke, so dodging in time works.
	await get_tree().create_timer(0.45, false, true).timeout
	if e.data.health.is_dead() or health.is_dead() or dodge_time > 0.0 or e.position.distance_to(player.position) > 2.3:
		return
	var dealt := health.damage(e.data.damage)
	sfx.play("hurt")
	feel.shake(0.4)
	feel.haptic(60)
	feel.popup(self, player.position + Vector3(0, 2.3, 0), str(dealt), Color(1.0, 0.3, 0.3))
	_refresh_hud()
	if health.is_dead():
		die()
	else:
		player.act("Hit_A", 1.6)

func die() -> void:
	player.busy = 0.0
	player.act("Death_A")
	player.busy = 9999.0
	hud.show_banner("You fell", "You wake in the village square.")
	await get_tree().create_timer(3.0).timeout
	player.busy = 0.0
	player.position = nav_point(world.spawn)
	health.revive()
	_refresh_hud()

func _process(delta: float) -> void:
	_guide()
	var want := player.position + Vector3(0, 9.0, 8.8)
	camera.position = camera.position.lerp(want, minf(1.0, delta * 6.0)) if camera.position != Vector3.ZERO else want
	camera.look_at(camera.position - Vector3(0, 8.0, 8.8))
	var offset: Vector3 = feel.camera_offset()
	camera.h_offset = offset.x
	camera.v_offset = offset.y
