extends SceneTree
var g:Node
var checks:=0
var failures:=0
var records:Array=[]
func _initialize()->void:run.call_deferred()
func check(ok:bool,label:String)->void:
	checks+=1
	if not ok:failures+=1;printerr("FAIL ",label)
func frames(n:int)->void:
	for i in n:await physics_frame
func touch(index:int,pos:Vector2,pressed:bool)->void:
	var e:=InputEventScreenTouch.new();e.index=index;e.position=pos;e.pressed=pressed;Input.parse_input_event(e)
func tap(at:Vector2,index:int=7)->void:touch(index,at,true);touch(index,at,false)
func drag(index:int,pos:Vector2)->void:
	var e:=InputEventScreenDrag.new();e.index=index;e.position=pos;Input.parse_input_event(e)
func key(k:int,pressed:bool)->void:
	var e:=InputEventKey.new();e.keycode=k;e.physical_keycode=k;e.pressed=pressed;Input.parse_input_event(e)
func key_tap(k:int)->void:key(k,true);key(k,false)
func actor_count()->int:
	return g.find_children("*","CharacterBody3D",true,false).size()
func move_to_enemy()->void:
	var stick:Vector2=g.hud._layout().stick
	touch(0,stick,true)
	for i in 180:
		var to:Vector3=g.enemy.position-g.hero.position
		if to.length()<1.9:break
		var right:Vector3=g._world_stick(Vector2.RIGHT)
		var down:Vector3=g._world_stick(Vector2.DOWN)
		var v:=Vector2(to.dot(right),to.dot(down)).normalized()
		drag(0,stick+v*70.0)
		await physics_frame
	touch(0,stick,false);await frames(2)
func run()->void:
	root.size=Vector2i(1280,720)
	g=load("res://main.tscn").instantiate();root.add_child(g);await process_frame
	check(g.selector_open and g.fighter_id=="knight","launch native roster defaults Knight")
	check(g.available_fighters()==["knight","barbarian","rogue","mage"],"exact four eligible models")
	check(actor_count()==2 and not g.enemy.visible and g.hero.collision_layer==0 and g.enemy.collision_layer==0,"one live preview and hidden frozen opponent")
	var preview:Vector3=g.hero.position
	var l:Dictionary=g.hud._layout();tap(l.attack);tap(l.dodge);await frames(120)
	check(g.hero.position==preview and g.enemy_health.hp==80 and g.attack_pending==0.0 and g.hero_health.hp==100,"selector consumes combat controls and freezes combat")
	g.select_fighter("not-a-fighter")
	check(g.fighter_id=="knight","malformed choice rejected")
	key_tap(KEY_DOWN);await frames(2)
	check(g.fighter_id=="barbarian","desktop keyboard selection uses same native selector")
	key_tap(KEY_1);await frames(2)
	check(g.fighter_id=="knight","desktop number choice")
	for id:String in g.available_fighters():
		if not g.selector_open:
			tap(g.hud._layout().change.get_center());await frames(2)
		var menu:Dictionary=g.hud._selector_layout()
		check(menu.rows.has(id),"actual native selectable card "+id)
		tap(menu.rows[id].get_center());await frames(2)
		var p:Dictionary=g.fighter_profile(id)
		check(g.fighter_id==id and g.hero.model.scene_file_path==p.file,"exact native preview model "+id)
		check(not g.enemy.visible and actor_count()==2,"bounded hidden opponent "+id)
		check(g.hero.anim.has_animation("Idle") and g.hero.anim.current_animation=="Idle","actual idle preview "+id)
		var pos:Vector3=g.hero.position;await frames(30)
		check(g.hero.position==pos and g.enemy_health.hp==80 and g.attack_accepted==0,"preview remains paused "+id)
		if id=="barbarian":
			check(g.hero.model.find_children("1H_Axe","MeshInstance3D",true,false).size()==1,"native mounted axe")
		elif id in ["rogue","mage"]:
			check(g.hero.model.find_children("HollowmereGear_sword","BoneAttachment3D",true,false).size()==1,"actual hero hand-attached blade "+id)
		else:
			check(g.hero.model.find_children("1H_Sword","MeshInstance3D",true,false).size()==1,"native original knight sword")
		tap(menu.begin.get_center());await frames(2)
		check(not g.selector_open and g.enemy.visible and g.hero.collision_layer==2 and g.enemy.collision_layer==4 and actor_count()==2,"begin actual duel "+id)
		check(g.hero_health.hp==int(p.hp) and g.hero_health.armor==int(p.armor) and g.hero.model.scene_file_path==p.file and g.enemy.model.scene_file_path=="res://assets/characters/Skeleton_Warrior.glb","actual selected rival and stats "+id)
		var start:Vector3=g.hero.position
		await move_to_enemy()
		check(g.hero.position.distance_to(start)>0.35,"actual selected fighter moved "+id)
		check(g.hero.position.distance_to(g.enemy.position)<=2.5,"actual fight in range "+id)
		var attack:Vector2=g.hud._layout().attack
		for i in 900:
			if g.outcome!="active":break
			if g.can_attack() and g.hero.position.distance_to(g.enemy.position)<=float(p.reach):
				tap(attack)
			await physics_frame
		check(g.hero_hits>0 and g.attack_accepted>0 and g.enemy_health.hp<80,"actual selected fighter damage "+id)
		check("1H_Melee_Attack_Slice_Horizontal" in g.attack_clip_history and not "2H_Melee_Attack_Chop" in g.attack_clip_history,"native compatible combo "+id)
		check(g.outcome=="victory" and g.enemy_health.hp==0 and g.hero_health.hp>0,"playable selected fighter wins unmodified duel "+id)
		records.append({"fighter":id,"outcome":g.outcome,"hp":g.hero_health.hp,"hero_hits":g.hero_hits,"enemy_hits":g.enemy_hits,"attack_count":g.attack_accepted,"model":g.hero.model.scene_file_path})
		tap(g.hud._layout().reset.get_center());await frames(2)
		check(g.fighter_id==id and g.hero_health.hp==int(p.hp) and g.enemy_health.hp==80 and g.hero.model.scene_file_path==p.file and g.outcome=="active","reset retains selection "+id)
		# Real mid-round change with held joystick and a just-accepted attack.
		l=g.hud._layout();touch(0,l.stick,true);drag(0,l.stick+Vector2(60,0));tap(l.attack,1);await frames(2)
		check(g.attack_pending>0.0 and g.hud.move_vector().length()>0.6,"mid-round input active "+id)
		tap(l.change.get_center(),2);await frames(2)
		check(g.selector_open and g.attack_pending==0.0 and g.attack_buffer==0.0 and g.hud.move_vector()==Vector2.ZERO and g.enemy_health.hp==80 and not g.enemy.visible,"mid-duel change clears all transients "+id)
		touch(0,l.stick,false);await frames(1)
	print("ROSTER_GAMEPLAY ",JSON.stringify({"checks":checks,"failures":failures,"records":records}))
	g.sfx.stop();g.queue_free();await process_frame;quit(1 if failures else 0)
