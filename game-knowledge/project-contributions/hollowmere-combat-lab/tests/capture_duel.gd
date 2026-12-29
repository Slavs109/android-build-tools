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
	var row={"name":name,"outcome":g.outcome,"hero_hp":g.hero_health.hp,"enemy_hp":g.enemy_health.hp,"enemy_phase":g.enemy_phase,"warning":g.warning.visible,"hero_hits":g.hero_hits,"enemy_hits":g.enemy_hits,"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),"primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"static_mib":Performance.get_monitor(Performance.MEMORY_STATIC)/1048576.0}
	rows.append(row);print("COMBAT_LAB_CAPTURE ",JSON.stringify(row));RenderingServer.render_loop_enabled=false;return true
func run()->void:
	output=OS.get_environment("COMBAT_LAB_CAPTURE_DIR")
	if output.is_empty():quit(2);return
	DirAccess.make_dir_recursive_absolute(output);root.size=Vector2i(1280,720)
	g=load("res://main.tscn").instantiate();root.add_child(g);await process_frame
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
	for i in 900:
		if g.outcome!="active":break
		if g.can_attack() and g.hero.position.distance_to(g.enemy.position)<2.5:tap(KEY_SPACE)
		await physics_frame
	if g.outcome!="victory" or not await capture("04-victory"):quit(1);return
	var f:=FileAccess.open(output.path_join("metrics.json"),FileAccess.WRITE);f.store_string(JSON.stringify(rows,"\t"));f.close()
	RenderingServer.render_loop_enabled=true
	g.queue_free();await process_frame;quit(0)
