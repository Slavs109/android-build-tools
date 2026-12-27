# Hit points. Armor subtracts from each hit (at least 1 gets through); blocking
# then removes three quarters. The dead cannot be healed.
extends RefCounted

const BLOCK_FACTOR := 0.25

var max_hp: int
var hp: int
var armor: int


func _init(p_max_hp: int = 100, p_armor: int = 0) -> void:
	max_hp = maxi(p_max_hp, 1)
	hp = max_hp
	armor = maxi(p_armor, 0)


func damage(amount: int, blocking: bool = false) -> int:
	if amount <= 0 or is_dead():
		return 0
	var dealt := maxi(amount - armor, 1)
	if blocking:
		dealt = int(dealt * BLOCK_FACTOR)
	dealt = mini(dealt, hp)
	hp -= dealt
	return dealt


# Returns the amount actually restored.
func heal(n: int) -> int:
	if n <= 0 or is_dead():
		return 0
	var healed := mini(n, max_hp - hp)
	hp += healed
	return healed


func is_dead() -> bool:
	return hp <= 0


func to_dict() -> Dictionary:
	return {"hp": hp, "max_hp": max_hp, "armor": armor}


# Missing or non-numeric fields keep their current value.
func from_dict(d: Dictionary) -> void:
	max_hp = maxi(_int(d, "max_hp", max_hp), 1)
	armor = maxi(_int(d, "armor", armor), 0)
	hp = clampi(_int(d, "hp", hp), 0, max_hp)


func _int(d: Dictionary, key: String, fallback: int) -> int:
	var v: Variant = d.get(key)
	if v is int or (v is float and is_finite(v)):
		return int(v)
	return fallback


## Brings a dead actor back at full health; heal() deliberately refuses to.
func revive() -> void:
	hp = max_hp
