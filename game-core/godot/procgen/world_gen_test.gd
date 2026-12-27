extends SceneTree
## Headless: godot --headless -s world_gen_test.gd

const WorldGen = preload("world_gen.gd")
const SEEDS := 300

var checks: int = 0
var failures: int = 0


func _init() -> void:
	var failing: Array = []
	var retried: Array = []
	var layouts: Dictionary = {}
	for i in SEEDS:
		var seed: int = (
			i if i < SEEDS - 4 else [-1, -999999, 2147483647, 123456789012][i - (SEEDS - 4)]
		)
		var a: Dictionary = WorldGen.generate(seed)
		var b: Dictionary = WorldGen.generate(seed)
		var problems: Array = WorldGen.validate(a)
		var same: bool = var_to_str(a) == var_to_str(b)
		_check(problems.is_empty(), "seed %d: %s" % [seed, ", ".join(problems.slice(0, 4))])
		_check(same, "seed %d is not deterministic" % seed)
		if not problems.is_empty() or not same:
			failing.append(seed)
		if not WorldGen.validate(WorldGen._build(seed, 0, {})).is_empty():
			retried.append(seed)
		layouts[var_to_str(a.buildings)] = true
	_check(layouts.size() == SEEDS, "different seeds gave identical layouts")
	_test_validator()
	print("failing seeds: ", failing)
	print("seeds needing a retry: %d of %d %s" % [retried.size(), SEEDS, str(retried)])
	print("%d checks, %d failures" % [checks, failures])
	quit(1 if failures > 0 else 0)


func _check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("FAIL ", what)


## validate() must reject broken worlds.
func _test_validator() -> void:
	var good: Dictionary = WorldGen.generate(7)
	_check(not WorldGen.validate({}).is_empty(), "empty world accepted")

	var w: Dictionary = good.duplicate(true)
	w.buildings[1].pos = w.buildings[0].pos
	_expect(w, "overlap")

	w = good.duplicate(true)
	for i in 24:
		var a: float = i * TAU / 24.0
		w.props.append(
			{
				"asset": "tent",
				"pos": w.chest.pos + Vector3(sin(a), 0, cos(a)) * 2.0,
				"rot_y": 0.0,
				"scale": 5.0,
				"radius": 0.8
			}
		)
	_expect(w, "chest is unreachable")

	w = good.duplicate(true)
	w.quests[0].target = "nobody"
	_expect(w, "talk target")

	w = good.duplicate(true)
	w.quests[-1].count = 99
	_expect(w, "more enemies")

	w = good.duplicate(true)
	w.quests[0].requires = [w.quests[-1].id]
	_expect(w, "never unlock")

	w = good.duplicate(true)
	w.loot.clear()
	_expect(w, "more loot")


func _expect(world: Dictionary, needle: String) -> void:
	_check(str(WorldGen.validate(world)).contains(needle), "validator missed: " + needle)
