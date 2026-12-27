extends SceneTree
## godot --headless -s feel_test.gd

const GameFeel := preload("game_feel.gd")
const Sfx := preload("sfx.gd")
const Hud := preload("hud.gd")

var checks := 0
var failures := 0


func ok(condition: bool, what: String) -> void:
	checks += 1
	if not condition:
		failures += 1
		print("FAIL: ", what)


func _initialize() -> void:
	_run()


func _run() -> void:
	var feel = GameFeel.new()
	var sfx = Sfx.new()
	var hud = Hud.new()
	var world := Node3D.new()
	for node: Node in [world, feel, sfx, hud]:
		root.add_child(node)
	await process_frame
	_test_feel(feel, world)
	_test_sfx(sfx)
	_test_hud(hud)
	for node: Node in [feel, sfx, hud, world]:
		node.queue_free()
	await process_frame
	await process_frame
	print("%d checks, %d failures" % [checks, failures])
	quit(1 if failures > 0 else 0)


func _test_feel(feel, world: Node3D) -> void:
	feel.set_process(false)
	var scale := Engine.time_scale
	feel.hit_stop(0.06)
	feel.hit_stop(0.03)
	ok(Engine.time_scale < scale, "hit stop slows time")
	feel.advance(0.1)
	ok(is_equal_approx(Engine.time_scale, scale), "hit stop restores time")
	feel.shake(0.8)
	feel.advance(0.016)
	ok(feel.camera_offset().length() > 0.0, "shake moves camera")
	feel.advance(1.0)
	ok(feel.camera_offset() == Vector3.ZERO, "shake decays")
	for i in 40:
		feel.burst(world, Vector3.ZERO, Color.RED)
		feel.popup(world, Vector3.UP, str(i), Color.WHITE)
	ok(world.get_child_count() == GameFeel.MAX_BURSTS + GameFeel.MAX_POPUPS, "effects are pooled")
	feel.advance(1.0)
	var shown := 0
	for child in world.get_children():
		if child is Label3D and child.visible:
			shown += 1
	ok(shown == 0, "popups expire")
	feel.reduced_motion = true
	feel.shake(1.0)
	feel.hit_stop()
	ok(feel.camera_offset() == Vector3.ZERO and not feel.is_stopped(), "reduced motion")
	feel.haptic(20)


func _test_sfx(sfx) -> void:
	for sound: String in Sfx.NAMES + Sfx.LOOPS:
		var wav: AudioStreamWAV = sfx.stream(sound)
		ok(wav != null and wav.data.size() > 1000, "synthesized " + sound)
		if wav == null:
			continue
		var peak := 0
		for i in range(0, wav.data.size(), 2):
			peak = maxi(peak, absi(wav.data.decode_s16(i)))
		ok(peak > 1000 and peak < 32000, "%s audible without clipping (peak %d)" % [sound, peak])
		var looped := wav.loop_mode == AudioStreamWAV.LOOP_FORWARD
		ok(looped == Sfx.LOOPS.has(sound), "loop flag " + sound)
		if looped:
			# An inclusive loop_end equal to the frame count crashes Android.
			ok(wav.loop_end == wav.data.size() / 2 - 1, "loop stays inside the data: " + sound)
	ok(sfx.stream("nothing") == null, "unknown sound")
	sfx.play("nothing")
	sfx.play("coin")
	sfx.set_night(true)
	ok(sfx.is_night(), "night")
	sfx.muted = true
	ok(sfx.muted, "muted")


func _no_overlap(hud, view: Vector2, label: String) -> void:
	var rects: Dictionary = hud.rects()
	var keys: Array = rects.keys()
	var screen := Rect2(Vector2.ZERO, view).grow(-Hud.MARGIN + 0.5)
	for i in keys.size():
		var a: Rect2 = rects[keys[i]]
		ok(screen.encloses(a), "%s: %s inside safe margin %s" % [label, keys[i], a])
		for j in range(i + 1, keys.size()):
			# The inventory is modal: it may cover nothing that is still shown.
			var message := "%s: %s overlaps %s" % [label, keys[i], keys[j]]
			ok(not a.intersects(rects[keys[j]]), message)


func _test_hud(hud) -> void:
	hud.set_process(false)
	var quests: Array = []
	for i in 7:
		var title := "A very long quest title for the miller %d" % i
		quests.append({"title": title, "progress": 1, "count": 3, "done": i == 0})
	hud.set_health(40, 100)
	hud.set_coins(12)
	hud.set_coins(13)
	hud.set_clock(13.5, 2)
	hud.set_quests(quests)
	for i in 5:
		hud.toast("Picked up a sack of flour %d" % i)
	hud.show_dialog("Aldric the Smith", "Those skeletons rattle all night. ".repeat(6))
	hud.set_prompt("E  Talk to Aldric")
	hud.show_banner("Quest complete", "The mill is safe again")
	for view: Vector2 in [Vector2(1280, 720), Vector2(1600, 720), Vector2(1280, 960)]:
		hud.layout(view)
		_no_overlap(hud, view, str(view))
	hud.layout(Vector2(1600, 720), Vector4(90, 0, 90, 0))
	_no_overlap(hud, Vector2(1600, 720), "cutout")
	hud.layout(Vector2(1280, 720))
	hud.toggle_inventory({"flour": 2, "potion": 1, "bone": 0})
	ok(hud.inventory_open(), "inventory opens")
	_no_overlap(hud, Vector2(1280, 720), "inventory")
	hud.toggle_inventory({})
	ok(not hud.inventory_open(), "inventory closes")

	var fired: Array[String] = []
	for signal_name: String in ["attack", "interact", "dodge", "inventory", "save"]:
		hud.connect(signal_name + "_pressed", func() -> void: fired.append(signal_name))
	var at: Dictionary = hud.rects()
	var stick: Rect2 = at.stick
	ok(hud.press(stick.get_center(), 0), "stick takes a finger")
	hud.drag(stick.get_center() + Vector2(200, 0), 0)
	ok(hud.move_vector().is_equal_approx(Vector2.RIGHT), "stick right")
	ok(hud.press(at.attack.get_center(), 1), "attack with a second finger")
	ok(hud.move_vector().x > 0.9, "stick holds during attack")
	hud.release(1)
	hud.release(0)
	ok(hud.move_vector() == Vector2.ZERO, "stick releases")
	var i := 2
	for key: String in ["interact", "dodge", "inventory", "save"]:
		hud.press(at[key].get_center(), i)
		hud.release(i)
		i += 1
	ok(fired == ["attack", "interact", "dodge", "inventory", "save"], "button signals %s" % [fired])
	ok(not hud.press(Vector2(640, 200), 9), "empty space is left to the game")
	hud.advance(30.0)
	var left: Dictionary = hud.rects()
	var gone := not left.has("banner") and not left.has("dialog") and not left.has("toast0")
	ok(gone, "messages expire")
