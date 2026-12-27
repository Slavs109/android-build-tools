# Reuses objects built by factory(); reset(obj) runs on release. size() = idle objects.
extends RefCounted

var _factory: Callable
var _reset: Callable
var _idle: Array = []


func _init(factory: Callable, reset: Callable = Callable()) -> void:
	_factory = factory
	_reset = reset


func acquire() -> Variant:
	while not _idle.is_empty():
		var obj: Variant = _idle.pop_back()
		if _alive(obj):
			return obj
	return _factory.call() if _factory.is_valid() else null


# Null, freed and already released objects are ignored.
func release(obj: Variant) -> void:
	if not _alive(obj):
		return
	for held: Variant in _idle:
		if is_same(held, obj):
			return
	if _reset.is_valid():
		_reset.call(obj)
	_idle.append(obj)


func size() -> int:
	return _idle.size()


func _alive(obj: Variant) -> bool:
	if typeof(obj) == TYPE_OBJECT:
		return is_instance_valid(obj)
	return obj != null
