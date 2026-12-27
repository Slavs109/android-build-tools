# Quests unlock when everything in `requires` is done. collect and defeat
# progress is banked while locked, so early loot or kills cannot soft-lock a
# chain; talk and visit only count while active.
extends RefCounted

const BANKED := ["collect", "defeat"]

var _quests: Array = []
var _progress: Dictionary = {}
var _done: Dictionary = {}


# Entries without a unique String id are skipped.
func setup(quests: Array) -> void:
	_quests.clear()
	_progress.clear()
	_done.clear()
	for q: Variant in quests:
		if not q is Dictionary or not q.get("id") is String:
			continue
		var id: String = q["id"]
		if id == "" or _progress.has(id):
			continue
		var quest: Dictionary = q.duplicate(true)
		quest["count"] = maxi(_int(quest.get("count")), 1)
		_quests.append(quest)
		_progress[id] = 0


# Unlocked, unfinished quests with "progress" and "done" added.
func active() -> Array:
	return all().filter(func(q: Dictionary) -> bool: return not q["done"] and _unlocked(q))


func all() -> Array:
	return _quests.map(_view)


# Returns the ids completed by this event, including chained ones.
func progress(type: String, target: String, n: int = 1) -> Array:
	if n <= 0:
		return []
	for q: Dictionary in _quests:
		var id: String = q["id"]
		if _done.has(id) or q.get("type") != type or q.get("target") != target:
			continue
		if type in BANKED or _unlocked(q):
			_progress[id] = mini(_progress[id] + n, q["count"])
	return _complete()


func to_dict() -> Dictionary:
	return {"progress": _progress.duplicate(), "done": _done.keys()}


# Call after setup(). Unknown ids and bad values are ignored.
func from_dict(d: Dictionary) -> void:
	var saved: Variant = d.get("progress")
	var done: Variant = d.get("done")
	_done.clear()
	for q: Dictionary in _quests:
		var id: String = q["id"]
		var value := _int(saved.get(id)) if saved is Dictionary else 0
		_progress[id] = clampi(value, 0, q["count"])
		if done is Array and done.has(id):
			_done[id] = true
			_progress[id] = q["count"]
	_complete()


func _complete() -> Array:
	var completed: Array = []
	var changed := true
	while changed:
		changed = false
		for q: Dictionary in _quests:
			var id: String = q["id"]
			if not _done.has(id) and _progress[id] >= q["count"] and _unlocked(q):
				_done[id] = true
				completed.append(id)
				changed = true
	return completed


func _unlocked(q: Dictionary) -> bool:
	var requires: Variant = q.get("requires", [])
	if requires is Array:
		for id: Variant in requires:
			if not _done.has(id):
				return false
	return true


func _view(q: Dictionary) -> Dictionary:
	var view := q.duplicate(true)
	view["progress"] = _progress[q["id"]]
	view["done"] = _done.has(q["id"])
	return view


func _int(v: Variant) -> int:
	if v is int or (v is float and is_finite(v)):
		return int(v)
	return 0
