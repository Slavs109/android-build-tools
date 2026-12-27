# Publish/subscribe. Listeners take one Dictionary argument.
extends RefCounted

var _listeners: Dictionary = {}


func on(event: String, cb: Callable) -> void:
	if not cb.is_valid():
		return
	var list: Array = _listeners.get_or_add(event, [])
	if not list.has(cb):
		list.append(cb)


func off(event: String, cb: Callable) -> void:
	if _listeners.has(event):
		_listeners[event].erase(cb)


func emit_event(event: String, data: Dictionary = {}) -> void:
	# Iterate a copy so listeners may subscribe or unsubscribe while handling.
	for cb: Callable in _listeners.get(event, []).duplicate():
		if cb.is_valid():
			cb.call(data)
		else:
			off(event, cb)
