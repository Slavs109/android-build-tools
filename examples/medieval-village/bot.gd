extends Node
## Automated playtester: walks to every quest objective, fights, then explores at random.
## Also captures screenshots (--shots=DIR). Deterministic for a seed under --fixed-fps.

var game: Node
var stick := Vector2.ZERO
var args := {}
var rng := RandomNumberGenerator.new()
var elapsed := 0.0
var stuck_time := 0.0
var last := Vector3.ZERO
var stuck: Array = []
var frames: Array = []

func start(g: Node, a: Dictionary) -> void:
	game = g
	args = a
	rng.seed = g.seed_value + 1
	g.save_path = "user://bot_save.json"
	if a.has("shots"):
		_shoot.call_deferred()
	else:
		_play.call_deferred()

func _walk_to(goal: Vector3, reach: float, limit := 60.0) -> bool:
	var p: CharacterBody3D = game.player
	var t := 0.0
	var path: PackedVector3Array = game.nav.path(p.position, goal)
	while t < limit:
		if p.position.distance_to(goal) < reach:
			stick = Vector2.ZERO
			return true
		while not path.is_empty() and p.position.distance_to(path[0]) < 0.7:
			path.remove_at(0)
		var next: Vector3 = path[0] if not path.is_empty() else goal
		var d: Vector3 = next - p.position
		stick = Vector2(d.x, d.z).normalized()
		var fighting := _fight_nearby()
		if fighting:
			path = game.nav.path(p.position, goal)
		await get_tree().physics_frame
		var step := get_physics_process_delta_time()
		t += step
		stuck_time = stuck_time + step if not fighting and p.position.distance_to(last) < 0.02 else 0.0
		last = p.position
		if stuck_time > 2.0:
			stuck.append([snappedf(p.position.x, 0.1), snappedf(p.position.z, 0.1)])
			stuck_time = 0.0
			path = game.nav.path(p.position + Vector3(rng.randf_range(-2, 2), 0, rng.randf_range(-2, 2)), goal)
	stick = Vector2.ZERO
	return false

func _quest(id: String) -> Dictionary:
	for q in game.quests.all():
		if q.id == id:
			return q
	return {"done": false}

func _fight_nearby() -> bool:
	for e in game.enemies:
		var d: Vector3 = e.position - game.player.position
		if not e.data.health.is_dead() and d.length() < 2.4:
			stick = Vector2(d.x, d.z).normalized() * 0.1
			if game.health.hp < 45 and game.inventory.count("potion") > 0:
				game.health.heal(45)
				game.inventory.remove("potion")
			game.attack()
			return true
	return false

func _play() -> void:
	var log: Array = []
	var world: Dictionary = game.world
	# Die once first: the player must come back and be able to play.
	game.health.damage(100000)
	game.die()
	await get_tree().create_timer(4.0, false, true).timeout
	var respawned: bool = not game.health.is_dead()
	if await _walk_to(game.nav_point(world.chest.pos), 2.2):
		game.interact()
	for q in game.quests.all():
		var goals: Array = []
		match q.type:
			"collect":
				for l in game.loot:
					if l.data.item == q.target:
						goals.append(l.data.pos)
			"defeat":
				for e in game.enemies:
					goals.append(e.data.pos)
			"talk":
				for n in game.npcs:
					if n.data.id == q.target:
						goals.append(n)
			"visit":
				if q.target == "camp":
					goals.append(world.camp.pos)
				for b in world.buildings:
					if b.kind == q.target:
						goals.append(b.pos + Vector3(sin(b.rot_y), 0, cos(b.rot_y)) * (b.radius + 1.0))
		for goal in goals:
			if _quest(q.id).done:
				break
			if goal is Node:
				for attempt in 8:
					# Villagers move, so aim at where they are now and only talk once in reach.
					await _walk_to(goal.position, 1.6, 20.0)
					game.interact()
					if _quest(q.id).done:
						break
			elif q.type == "defeat":
				for e in game.enemies:
					var t := 0.0
					while not e.data.health.is_dead() and t < 40.0:
						await _walk_to(e.position, 2.0, 2.0)
						if not _fight_nearby():
							await get_tree().physics_frame
						else:
							var d: Vector3 = e.position - game.player.position
							stick = Vector2(d.x, d.z).normalized() * 0.1
							await get_tree().create_timer(0.2, false, true).timeout
						t += 0.2
			else:
				await _walk_to(game.nav_point(goal), 1.0)
				await get_tree().create_timer(0.6, false, true).timeout
	for i in int(args.get("explore", "8")):
		await _walk_to(game.nav_point(Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)) * (world.size - 3.0)), 1.5, 25.0)
	for q in game.quests.all():
		log.append({"quest": q.id, "type": q.type, "done": q.done, "progress": q.progress, "count": q.count})
	game.save_game()
	var before: int = game.coins
	game.coins = -1
	game._load()
	var report := {"seed": game.seed_value, "game_seconds": snappedf(elapsed, 0.1), "quests": log,
		"all_done": game.quests.all().all(func(q): return q.done), "save_roundtrip": game.coins == before,
		"stuck": stuck, "hp": game.health.hp}
	report.respawned = respawned
	var passed: bool = respawned and not log.is_empty() and log.all(func(q): return q.done) and report.save_roundtrip
	report.passed = passed
	print("BOT " + JSON.stringify(report))
	get_tree().quit(0 if passed else 1)

func _shoot() -> void:
	var dir: String = args.shots
	DirAccess.make_dir_recursive_absolute(dir)
	var world: Dictionary = game.world
	var views := {"square": [world.square + Vector3(0, 0, 3), 11.0], "spawn": [world.spawn, 16.0],
		"camp": [world.camp.pos + Vector3(0, 0, 5), 14.0], "night": [world.square + Vector3(0, 0, 3), 22.0]}
	if world.animals.size() > 0:
		views["farm"] = [world.animals[0].pos + Vector3(0, 0, 3), 13.0]
	game.health = game.Health.new(100000, 0)  # the capture must not show a death
	RenderingServer.render_loop_enabled = false  # needs --fixed-fps; draw only the captured frames
	for name in views:
		game.player.position = game.nav_point(views[name][0])
		game.day.hour = views[name][1]
		game.camera.position = Vector3.ZERO
		for i in 90:
			RenderingServer.render_loop_enabled = i >= 85
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png(dir.path_join(name + ".png"))
		print("SHOT %s draw_calls=%d primitives=%d video_mem_mb=%.1f nodes=%d" % [name,
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
			Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
			Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
			Performance.get_monitor(Performance.OBJECT_NODE_COUNT)])
	get_tree().quit()

func _physics_process(delta: float) -> void:
	elapsed += delta
