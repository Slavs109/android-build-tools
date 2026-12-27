extends SceneTree
const SaveStore = preload("res://save_store.gd")
const PATH := "user://test_save.json"
var bad := 0

func check(ok: bool, what: String) -> void:
	if not ok:
		bad += 1
		print("FAILED ", what)

func damage() -> void:
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	f.store_string("{broken")
	f.close()

func _initialize() -> void:
	for p in [PATH, PATH + ".bak", PATH + ".tmp"]:
		DirAccess.remove_absolute(p)
	check(SaveStore.load_data(PATH, {"a": 1}).a == 1, "fallback when no save")
	check(SaveStore.save_data(PATH, {"a": 2}) == OK, "first save")
	check(SaveStore.load_data(PATH, {}).a == 2, "round trip")
	check(SaveStore.save_data(PATH, {"a": 3}) == OK, "second save")
	damage()
	check(SaveStore.load_data(PATH, {}).a == 2, "damaged save falls back to backup")
	check(SaveStore.save_data(PATH, {"a": 4}) == OK, "save over damaged file")
	damage()
	check(SaveStore.load_data(PATH, {}).a == 2, "backup was not overwritten by damaged file")
	print("save store: %d failures" % bad)
	quit(1 if bad else 0)
