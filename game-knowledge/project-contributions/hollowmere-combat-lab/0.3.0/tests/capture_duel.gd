extends SceneTree
var g:Node
var output:String
var rows:Array=[]
func _initialize()->void:run.call_deferred()
func frame(n:int=1)->void:
	for i in n:await physics_frame
func key(k:int,pressed:bool)->void:
	var e:=InputEventKey.new();e.physical_keycode=k;e.keycode=k;e.pressed=pressed;Input.parse_input_event(e)
func tap(k:int)->void:key(k,true);key(k,false)
func capture(name:String)->bool:
	RenderingServer.render_loop_enabled=true
	for i in 4:await process_frame
	await RenderingServer.frame_post_draw
	var img:=root.get_texture().get_image()
	if img==null or img.get_size()!=Vector2i(1280,720) or img.save_png(output.path_join(name+".png"))!=OK:
		push_error("Capture failure: "+name);return false
	var row={"name":name,"outcome":g.outcome,"hero_hp":g.hero_health.hp,"enemy_hp":g.enemy_health.hp,"enemy_phase":g.enemy_phase,"warning":g.warning.visible,"camera_size":g.cam.size,"camera_pos":[g.cam.position.x,g.cam.position.y,g.cam.position.z],"hero_screen":[g.cam.unproject_position(g.hero.position+Vector3.UP*0.8).x,g.cam.unproject_position(g.hero.position+Vector3.UP*0.8).y],"enemy_screen":[g.cam.unproject_position(g.enemy.position+Vector3.UP*0.8).x,g.cam.unproject_position(g.enemy.position+Vector3.UP*0.8).y],"sparks":g.sparks.size(),"hero_hits":g.hero_hits,"enemy_hits":g.enemy_hits,"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),"primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"static_mib":Performance.get_monitor(Performance.MEMORY_STATIC)/1048576.0}
	rows.append(row);print("COMBAT_LAB_CAPTURE ",JSON.stringify(row));RenderingServer.render_loop_enabled=false;return true
func run()->void:
	output=OS.get_environment("COMBAT_LAB_CAPTURE_DIR")
	if output.is_empty():quit(2);return
	DirAccess.make_dir_recursive_absolute(output);root.size=Vector2i(1280,720)
	g=load("res://main.tscn").instantiate();root.add_child(g);await process_frame
	tap(KEY_ENTER);await frame(2)
	if not await capture("01-start"):quit(1);return
	for i in 360:
		if g.enemy_phase=="windup" and g.enemy_timer<=0.38:break
		await physics_frame
	if not g.warning.visible or g.enemy_phase!="windup" or not await capture("02-telegraph"):quit(1);return
	for i in 1500:
		if g.outcome!="active":break
		await physics_frame
	if g.outcome!="defeat" or not await capture("03-defeat"):quit(1);return
	tap(KEY_R);await frame(2)
	key(KEY_W,true)
	for i in 120:
		if g.hero.position.distance_to(g.enemy.position)<=1.9:break
		await physics_frame
	key(KEY_W,false);await frame(2)
	var finisher_captured:=false
	var impact_captured:=false
	for i in 900:
		if g.outcome!="active":break
		if not finisher_captured and g.combo_step==3 and g.attack_pending>0.0 and g.attack_pending<0.16:
			if not await capture("05-finisher"):quit(1);return
			finisher_captured=true
		if not impact_captured and g.hero_hits>0 and not g.sparks.is_empty():
			if not await capture("06-impact"):quit(1);return
			impact_captured=true
		if g.can_attack() and g.hero.position.distance_to(g.enemy.position)<2.5:tap(KEY_SPACE)
		await physics_frame
	if g.outcome!="victory" or not await capture("04-victory"):quit(1);return
	var f:=FileAccess.open(output.path_join("metrics.json"),FileAccess.WRITE);f.store_string(JSON.stringify(rows,"\t"));f.close()
	RenderingServer.render_loop_enabled=true
	g.sfx.stop()
	OS.delay_msec(180)
	g.queue_free();await process_frame;quit(0)
