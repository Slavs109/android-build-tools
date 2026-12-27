extends SceneTree

const EventBus := preload("event_bus.gd")
const StateMachine := preload("state_machine.gd")
const ObjectPool := preload("object_pool.gd")
const Inventory := preload("inventory.gd")
const Health := preload("health.gd")
const Cooldown := preload("cooldown.gd")
const NpcBrain := preload("npc_brain.gd")
const DayNight := preload("day_night.gd")
const QuestLog := preload("quest_log.gd")

var checks := 0
var failures := 0


func _init() -> void:
	_test_events()
	_test_states()
	_test_pool()
	_test_inventory()
	_test_health()
	_test_cooldown()
	_test_npc()
	_test_day_night()
	_test_quests()
	print("%d checks, %d failures" % [checks, failures])
	quit(1 if failures else 0)


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("FAIL: ", label)


func _json(d: Dictionary) -> Dictionary:
	return JSON.parse_string(JSON.stringify(d))


func _test_events() -> void:
	var bus := EventBus.new()
	var seen: Array = []
	var cb := func(data: Dictionary) -> void: seen.append(data.get("v", 0))
	bus.on("a", cb)
	bus.on("a", cb)
	bus.on("a", Callable())
	bus.emit_event("a", {"v": 3})
	bus.emit_event("unknown")
	check(seen == [3], "one delivery per listener")
	bus.off("a", cb)
	bus.off("never", cb)
	bus.emit_event("a")
	check(seen == [3], "off stops delivery")


func _test_states() -> void:
	var sm := StateMachine.new()
	var trace: Array = []
	sm.add_state(
		"a",
		func() -> void: trace.append("in"),
		func(dt: float) -> void: trace.append(dt),
		func() -> void: trace.append("out")
	)
	sm.add_state("b")
	sm.update(1.0)
	check(sm.state == "" and trace.is_empty(), "idle before first go")
	check(sm.go("a") and not sm.go("a") and not sm.go("zzz"), "go results")
	sm.update(0.5)
	check(is_equal_approx(sm.time_in_state, 0.5), "time accumulates")
	sm.go("b")
	check(trace == ["in", 0.5, "out"] and sm.time_in_state == 0.0, "hooks in order")


func _test_pool() -> void:
	var made: Array = []
	var build := func() -> Dictionary:
		made.append(1)
		return {"used": false}
	var reset := func(obj: Dictionary) -> void: obj["used"] = false
	var pool := ObjectPool.new(build, reset)
	var a: Dictionary = pool.acquire()
	var b: Dictionary = pool.acquire()
	a["used"] = true
	pool.release(a)
	pool.release(a)
	pool.release(null)
	check(pool.size() == 1 and not a["used"], "release resets once")
	pool.release(b)
	check(pool.size() == 2, "equal but distinct objects both kept")
	pool.acquire()
	pool.acquire()
	check(made.size() == 2 and pool.size() == 0, "reuse before building")
	var nodes := ObjectPool.new(func() -> Node: return Node.new())
	var node: Node = nodes.acquire()
	nodes.release(node)
	node.free()
	var fresh: Node = nodes.acquire()
	check(is_instance_valid(fresh), "freed object replaced")
	fresh.free()


func _test_inventory() -> void:
	var inv := Inventory.new()
	inv.add("coin", 5)
	inv.add("coin", -2)
	inv.add("")
	check(inv.count("coin") == 5 and inv.items().size() == 1, "bad adds ignored")
	check(not inv.remove("coin", 6) and not inv.remove("coin", 0), "bad removes refused")
	var copy := inv.items()
	copy["coin"] = 99
	check(inv.count("coin") == 5, "items is a copy")
	var other := Inventory.new()
	other.from_dict(_json(inv.to_dict()))
	check(other.count("coin") == 5, "save round trip")
	check(other.remove("coin", 5) and other.items().is_empty(), "empty entry erased")
	other.from_dict({"items": {"a": "x", "b": -1, "c": NAN, 4: 2}})
	check(other.items().is_empty(), "bad save entries dropped")
	other.from_dict({"items": 7})
	check(other.items().is_empty(), "bad save shape")


func _test_health() -> void:
	var h := Health.new(50, 5)
	check(h.damage(-3) == 0 and h.damage(0) == 0 and h.heal(-1) == 0, "bad amounts")
	check(h.damage(15) == 10 and h.hp == 40, "armor")
	check(h.damage(2) == 1, "minimum one")
	check(h.damage(25, true) == 5, "block")
	check(h.heal(100) == 16 and h.hp == 50, "heal capped")
	h.damage(20)
	var loaded := Health.new()
	loaded.from_dict(_json(h.to_dict()))
	check(loaded.hp == 35 and loaded.max_hp == 50 and loaded.armor == 5, "save round trip")
	loaded.from_dict({"hp": 999, "max_hp": "x"})
	check(loaded.hp == 50 and loaded.max_hp == 50, "bad save clamped")
	check(h.damage(1000) == 35 and h.is_dead(), "overkill")
	check(h.damage(5) == 0 and h.heal(5) == 0, "dead stays dead")
	check(Health.new(-4).hp == 1, "max hp at least one")


func _test_cooldown() -> void:
	var c := Cooldown.new(1.0)
	check(c.ready() and c.use() and not c.use(), "use once")
	c.tick(-5.0)
	c.tick(0.4)
	check(not c.ready(), "still cooling")
	c.tick(0.6)
	check(c.ready(), "ready again")
	var none := Cooldown.new(-1.0)
	check(none.use() and none.use(), "negative means no cooldown")


func _test_npc() -> void:
	var npc := {
		"id": "n1",
		"home": Vector3(10, 0, 0),
		"work": Vector3(-10, 0, 0),
		"personality": {"sociable": 0.2, "diligent": 0.9, "brave": 0.0},
	}
	var ctx := {"position": Vector3.ZERO, "square": Vector3(0, 0, 5), "danger_at": null}
	var schedule := {2.0: "sleep", 10.0: "work", 12.5: "eat", 23.0: "sleep", 26.0: "sleep"}
	for hour: float in schedule:
		check(NpcBrain.choose(hour, npc, ctx).action == schedule[hour], "schedule %s" % hour)
	check(NpcBrain.choose(10.0, npc, ctx).target == npc["work"], "work target")
	check(NpcBrain.choose(2.0, npc, ctx).target == npc["home"], "sleep target")
	var social := npc.duplicate(true)
	social["personality"] = {"sociable": 1.0, "diligent": 0.0, "brave": 1.0}
	check(NpcBrain.choose(20.0, social, ctx).action == "socialize", "evening social")
	var first := NpcBrain.choose(21.0, npc, ctx)
	check(first == NpcBrain.choose(21.5, npc, ctx), "deterministic within the hour")
	ctx["danger_at"] = Vector3(-9, 0, 0)
	var flee := NpcBrain.choose(2.0, npc, ctx)
	check(flee.action == "flee" and flee.target == npc["home"], "flee home")
	check(NpcBrain.choose(10.0, social, ctx).action != "flee", "brave holds")
	ctx["danger_at"] = Vector3(4, 0, 0)
	flee = NpcBrain.choose(10.0, npc, ctx)
	check(flee.action == "flee" and flee.target.x < 0.0, "never flee past the threat")
	ctx["danger_at"] = Vector3.ZERO
	flee = NpcBrain.choose(10.0, social, ctx)
	check(flee.action == "flee" and flee.target.is_finite(), "danger underfoot")
	var bare := NpcBrain.choose(NAN, {}, {"danger_at": "soon"})
	check(bare.has("action") and bare.target.is_finite(), "malformed input")


func _test_day_night() -> void:
	var clock := DayNight.new()
	var sun := DirectionalLight3D.new()
	var env := Environment.new()
	clock.advance(1.0)
	clock.setup(sun, env)
	clock.hour = 12.0
	clock.day_length = 24.0
	clock.advance(0.0)
	var noon := sun.light_energy
	check(not clock.is_night(), "noon is day")
	clock.advance(11.0)
	check(clock.is_night() and sun.light_energy < noon, "night is darker")
	clock.advance(49.0)
	check(clock.day == 4 and is_equal_approx(clock.hour, 0.0), "days wrap")
	clock.advance(-10.0)
	clock.day_length = 0.0
	clock.advance(10.0)
	check(is_equal_approx(clock.hour, 0.0), "bad time ignored")
	clock.setup(null, null)
	sun.free()
	clock.free()


func _test_quests() -> void:
	var quests := [
		{"id": "talk", "type": "talk", "target": "bob", "count": 1, "requires": []},
		{"id": "herbs", "type": "collect", "target": "herb", "count": 2, "requires": ["talk"]},
		{"id": "report", "type": "talk", "target": "ann", "count": 1, "requires": ["herbs"]},
		{"id": "talk", "type": "talk", "target": "dup"},
		"junk",
	]
	var q := QuestLog.new()
	q.setup(quests)
	check(q.all().size() == 3 and q.active().size() == 1, "only unlocked are active")
	check(q.progress("collect", "herb", 5).is_empty(), "locked cannot complete")
	check(q.progress("talk", "ann").is_empty(), "locked talk not banked")
	check(q.progress("talk", "bob", 0).is_empty(), "zero ignored")
	var saved := _json(q.to_dict())
	check(q.progress("talk", "bob") == ["talk", "herbs"], "banked loot chains")
	check(q.progress("talk", "bob").is_empty(), "completes once")
	check(q.active().size() == 1 and q.active()[0].id == "report", "next unlocked")
	var loaded := QuestLog.new()
	loaded.setup(quests)
	loaded.from_dict(_json(q.to_dict()))
	check(loaded.all() == q.all(), "save round trip")
	loaded.from_dict(saved)
	check(loaded.progress("talk", "bob") == ["talk", "herbs"], "partial save round trip")
	loaded.from_dict({"progress": 3, "done": "x"})
	check(loaded.active().size() == 1 and loaded.active()[0].progress == 0, "bad save")
