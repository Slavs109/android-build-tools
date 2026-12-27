# Named states with optional enter(), update(dt) and exit() callables.
extends RefCounted

var state: String = ""
var time_in_state: float = 0.0
var _states: Dictionary = {}
var _exiting: bool = false


func add_state(
	name: String,
	on_enter: Callable = Callable(),
	on_update: Callable = Callable(),
	on_exit: Callable = Callable()
) -> void:
	_states[name] = {"enter": on_enter, "update": on_update, "exit": on_exit}


# False for unknown states, the current state, or a call made from inside exit().
func go(name: String) -> bool:
	if _exiting or name == state or not _states.has(name):
		return false
	_exiting = true
	_run("exit")
	_exiting = false
	state = name
	time_in_state = 0.0
	_run("enter")
	return true


func update(dt: float) -> void:
	if not _states.has(state):
		return
	time_in_state += dt
	var cb: Callable = _states[state]["update"]
	if cb.is_valid():
		cb.call(dt)


func _run(hook: String) -> void:
	if _states.has(state):
		var cb: Callable = _states[state][hook]
		if cb.is_valid():
			cb.call()
