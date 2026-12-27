# Simple ability timer. Starts ready.
extends RefCounted

var seconds: float
var remaining: float = 0.0


func _init(p_seconds: float) -> void:
	seconds = maxf(p_seconds, 0.0)


func tick(dt: float) -> void:
	if dt > 0.0:
		remaining = maxf(remaining - dt, 0.0)


func ready() -> bool:
	return remaining <= 0.0


func use() -> bool:
	if not ready():
		return false
	remaining = seconds
	return true
