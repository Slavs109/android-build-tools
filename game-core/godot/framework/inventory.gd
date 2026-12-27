# Item counts by String id.
extends RefCounted

var _items: Dictionary = {}


func add(id: String, n: int = 1) -> void:
	if id != "" and n > 0:
		_items[id] = count(id) + n


# All or nothing: false (and no change) if fewer than n are held.
func remove(id: String, n: int = 1) -> bool:
	if n <= 0 or count(id) < n:
		return false
	_items[id] -= n
	if _items[id] == 0:
		_items.erase(id)
	return true


func count(id: String) -> int:
	return _items.get(id, 0)


func items() -> Dictionary:
	return _items.duplicate()


func to_dict() -> Dictionary:
	return {"items": items()}


# Replaces the contents. Bad entries are dropped; JSON floats are accepted.
func from_dict(d: Dictionary) -> void:
	_items.clear()
	var saved: Variant = d.get("items")
	if not saved is Dictionary:
		return
	for id: Variant in saved:
		var n: Variant = saved[id]
		if id is String and (n is int or (n is float and is_finite(n))):
			add(id, int(n))
