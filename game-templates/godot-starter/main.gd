extends Control
## Starter scene: proves launch, saving and capture. Replace with the game.
const SaveStore = preload("res://save_store.gd")

func _ready() -> void:
	var data := SaveStore.load_data("user://save.json", {"launches": 0})
	data.launches = int(data.launches) + 1
	var saved := SaveStore.save_data("user://save.json", data)
	var label := Label.new()
	label.text = "Studio starter\nLaunch %d\nSave %s" % [data.launches, "ok" if saved == OK else "failed"]
	label.add_theme_font_size_override("font_size", 48)
	label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	add_child(label)
	var shot := OS.get_environment("STUDIO_SHOT")
	if shot != "":
		await RenderingServer.frame_post_draw
		var error := get_viewport().get_texture().get_image().save_png(shot)
		get_tree().quit(0 if error == OK else 1)
