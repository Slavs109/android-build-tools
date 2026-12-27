extends Node3D
## Temporary CI diagnostic: the smallest lit scene, with one feature added per variant.
const VARIANT := "@VARIANT@"

func _ready() -> void:
	var cam := Camera3D.new()
	add_child(cam)
	cam.position = Vector3(0, 2, 4)
	cam.look_at(Vector3.ZERO)
	var box := MeshInstance3D.new()
	box.mesh = BoxMesh.new()
	add_child(box)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.shadow_enabled = VARIANT == "shadow"
	add_child(sun)
	if VARIANT == "omni":
		var omni := OmniLight3D.new()
		omni.position = Vector3(1, 1, 1)
		add_child(omni)
