extends SceneTree
var g:Node
var output:String
var rows:Array=[]
func _initialize()->void:run.call_deferred()
func frames(n:int)->void:
	for i in n:await physics_frame
func touch(index:int,pos:Vector2,pressed:bool)->void:
	var e:=InputEventScreenTouch.new();e.index=index;e.position=pos;e.pressed=pressed;Input.parse_input_event(e)
func tap(at:Vector2,index:int=7)->void:touch(index,at,true);touch(index,at,false)
func drag(index:int,at:Vector2)->void:
	var e:=InputEventScreenDrag.new();e.index=index;e.position=at;Input.parse_input_event(e)
func capture(name:String)->bool:
	RenderingServer.render_loop_enabled=true
	for i in 4:await process_frame
	await RenderingServer.frame_post_draw
	var image:=root.get_texture().get_image()
	if image==null or image.get_size()!=Vector2i(1280,720) or image.save_png(output.path_join(name+".png"))!=OK:
		push_error("Capture failed: "+name);return false
	var row:Dictionary={"name":name,"fighter":g.fighter_id,"model":g.hero.model.scene_file_path,"preview":g.selector_open,"outcome":g.outcome,"hero_hp":g.hero_health.hp,"enemy_hp":g.enemy_health.hp,"hero_hits":g.hero_hits,"enemy_hits":g.enemy_hits,"enemy_visible":g.enemy.visible,"camera_size":g.cam.size,"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),"primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"static_mib":Performance.get_monitor(Performance.MEMORY_STATIC)/1048576.0}
	rows.append(row);print("ROSTER_CAPTURE ",JSON.stringify(row))
	RenderingServer.render_loop_enabled=false;return true
func walk_to_enemy()->void:
	var stick:Vector2=g.hud._layout().stick;touch(0,stick,true)
	for i in 180:
		var to:Vector3=g.enemy.position-g.hero.position
		if to.length()<1.9:break
		var right:Vector3=g._world_stick(Vector2.RIGHT)
		var down:Vector3=g._world_stick(Vector2.DOWN)
		drag(0,stick+Vector2(to.dot(right),to.dot(down)).normalized()*70.0)
		await physics_frame
	touch(0,stick,false);await frames(2)
func run()->void:
	output=OS.get_environment("COMBAT_LAB_ROSTER_CAPTURE_DIR")
	if output.is_empty():quit(2);return
	DirAccess.make_dir_recursive_absolute(output);root.size=Vector2i(1280,720)
	g=load("res://main.tscn").instantiate();root.add_child(g);await process_frame
	for id:String in g.available_fighters():
		if not g.selector_open:tap(g.hud._layout().change.get_center());await frames(2)
		var menu:Dictionary=g.hud._selector_layout()
		tap(menu.rows[id].get_center());await frames(3)
		if not g.selector_open or g.fighter_id!=id or not await capture("select-"+id):quit(1);return
		tap(menu.begin.get_center());await frames(2)
		await walk_to_enemy()
		var hit_capture:=false
		for i in 900:
			if g.outcome!="active":break
			if not hit_capture and g.hero_hits>0 and not g.sparks.is_empty():
				if not await capture("hit-"+id):quit(1);return
				hit_capture=true
			if g.can_attack() and g.hero.position.distance_to(g.enemy.position)<=float(g.fighter.reach):tap(g.hud._layout().attack)
			await physics_frame
		if g.outcome!="victory" or not hit_capture or not await capture("victory-"+id):quit(1);return
	var f:=FileAccess.open(output.path_join("metrics.json"),FileAccess.WRITE);f.store_string(JSON.stringify(rows,"\t"));f.close()
	RenderingServer.render_loop_enabled=true;g.sfx.stop();OS.delay_msec(180);g.queue_free();await process_frame;quit(0)
