extends CharacterBody3D
## A rigged character or animal: model, clips, facing and a path to follow.

const LOOPING := ["Idle", "Walking_A", "Running_A", "Sit_Floor_Idle", "Unarmed_Idle", "kk_Idle", "kk_Walking_A", "talk", "idle", "walk"]

var model: Node3D
var anim: AnimationPlayer
var path: PackedVector3Array = []
var data := {}
var busy := 0.0  # seconds a one-shot clip still owns the body
var clip := ""

func setup(file: String, size: float, radius: float) -> void:
	model = (load(file) as PackedScene).instantiate()
	model.scale = Vector3.ONE * size
	add_child(model)
	var found := model.find_children("*", "AnimationPlayer", true, false)
	if not found.is_empty():
		anim = found[0]
		for n in anim.get_animation_list():
			if n in LOOPING:
				anim.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = radius
	capsule.height = maxf(radius * 2.0, 1.6)
	shape.shape = capsule
	shape.position.y = capsule.height * 0.5
	add_child(shape)
	motion_mode = CharacterBody3D.MOTION_MODE_FLOATING

func play(n: String, blend := 0.2, speed := 1.0) -> void:
	if anim == null or busy > 0.0 or clip == n or not anim.has_animation(n):
		return
	clip = n
	anim.play(n, blend, speed)

## Plays a clip once and blocks locomotion clips until it ends.
func act(n: String, speed := 1.0) -> float:
	if anim == null or not anim.has_animation(n):
		return 0.0
	clip = n
	anim.play(n, 0.1, speed)
	anim.seek(0.0, true)
	busy = anim.get_animation(n).length / speed
	return busy

func face(dir: Vector3, delta: float) -> void:
	if Vector2(dir.x, dir.z).length() > 0.01:
		model.rotation.y = lerp_angle(model.rotation.y, atan2(dir.x, dir.z), minf(1.0, delta * 12.0))

func move(dir: Vector3, speed: float, delta: float) -> void:
	velocity = velocity.move_toward(dir * speed, delta * 30.0)
	move_and_slide()
	position.y = 0.0
	face(dir, delta)

## Returns the direction to the next waypoint, or zero on arrival.
func steer() -> Vector3:
	while not path.is_empty():
		var to := path[0] - position
		to.y = 0.0
		if to.length() > 0.6:
			return to.normalized()
		path.remove_at(0)
	return Vector3.ZERO

func _process(delta: float) -> void:
	if busy > 0.0:
		busy -= delta
		if busy <= 0.0:
			clip = ""
