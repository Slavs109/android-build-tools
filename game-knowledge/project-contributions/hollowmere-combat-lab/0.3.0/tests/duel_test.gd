extends SceneTree
const Rules=preload("res://gameplay_rules.gd")
var g:Node
var checks:=0
var failures:=0
func _initialize()->void:run.call_deferred()
func check(ok:bool,msg:String)->void:
	checks+=1
	if not ok:failures+=1;printerr("FAIL ",msg)
func frames(n:int)->void:
	for i in n:await physics_frame
func key(k:int,pressed:bool)->void:
	var e:=InputEventKey.new();e.physical_keycode=k;e.keycode=k;e.pressed=pressed
	Input.parse_input_event(e)
func tap(k:int)->void:
	key(k,true);key(k,false)
func touch(index:int,at:Vector2,pressed:bool)->void:
	var e:=InputEventScreenTouch.new();e.index=index;e.position=at;e.pressed=pressed;Input.parse_input_event(e)
func drag(index:int,at:Vector2)->void:
	var e:=InputEventScreenDrag.new();e.index=index;e.position=at;Input.parse_input_event(e)
func wait_windup()->bool:
	for i in 360:
		if g.enemy_phase=="windup":return true
		if g.outcome!="active":return false
		await physics_frame
	return false
func run()->void:
	root.size=Vector2i(1280,720)
	g=load("res://main.tscn").instantiate();root.add_child(g);await process_frame
	# Launch now opens the roster. Explicitly enter original Knight via real UI input.
	tap(KEY_ENTER);await frames(2)
	check(g.hero.model.scene_file_path=="res://assets/characters/Knight.glb","exact original Knight")
	check(g.enemy.model.scene_file_path=="res://assets/characters/Skeleton_Warrior.glb","exact original skeleton")
	check(g.hero.anim.has_animation("Dodge_Forward") and g.enemy.anim.has_animation("1H_Melee_Attack_Chop"),"native combat clips")
	check(g.enemy.model.find_children("HollowmereGear_sword","BoneAttachment3D",true,false).size()==1,"actual sword hand attachment")
	check(g.hero_health.hp==100 and g.enemy_health.hp==80 and g.outcome=="active","fresh duel state")
	# Out-of-range swing cannot do damage.
	tap(KEY_SPACE);await frames(25)
	check(g.enemy_health.hp==80 and g.hero_hits==0,"out-of-range actual swing misses")
	tap(KEY_R);await frames(2)
	var start:Vector3=g.hero.position
	key(KEY_W,true);await frames(17);key(KEY_W,false);await frames(2)
	check(g.hero.position.z<start.z-0.4,"desktop movement dispatch")
	tap(KEY_R);await frames(2)
	var l:Dictionary=g.hud._layout()
	touch(0,l.stick,true);drag(0,l.stick+Vector2(65,0));await frames(18)
	check(g.hero.position.x>0.5 and g.hud.move_vector().x>0.7,"actual touch drag movement")
	touch(1,l.attack,true);touch(1,l.attack,false);await frames(2)
	check(g.attack_pending>0 and g.hud.move_vector().x>0.7,"second touch attacks while first controls move")
	touch(0,l.stick,false);await frames(2)
	check(g.hud.move_vector()==Vector2.ZERO,"joystick release neutral")
	touch(0,l.stick,true);drag(0,l.stick+Vector2(60,0));await frames(3)
	touch(3,l.reset.get_center(),true);touch(3,l.reset.get_center(),false);await frames(2)
	check(g.hud.move_vector()==Vector2.ZERO and g.hud._stick_index==-2,"touch Reset clears held joystick")
	touch(0,l.stick,false);await frames(1)
	tap(KEY_R);await frames(2)
	check(await wait_windup(),"real skeleton reaches and winds up")
	check(g.warning.visible and g.enemy.anim.current_animation=="1H_Melee_Attack_Chop","actual visible warning and strike animation")
	var oldhp:int=g.hero_health.hp
	# Dodge close to contact, through actual touch HUD action.
	while g.enemy_phase=="windup" and g.enemy_timer>0.13:await physics_frame
	l=g.hud._layout()
	touch(2,l.dodge,true);touch(2,l.dodge,false);await frames(18)
	check(g.hero_health.hp==oldhp and g.evaded_strikes>0,"touch dodge prevents actual incoming damage")
	check(g.hero.anim.has_animation("Dodge_Forward") and not g.warning.visible,"real dodge clip and warning clear")
	# Reset mid-simulation: no lingering action, state or collider.
	tap(KEY_R);await frames(2)
	check(g.hero_health.hp==100 and g.enemy_health.hp==80 and g.attack_pending==0 and g.dodge_left==0 and not g.warning.visible,"real mid-round reset clears transients")
	# Let enemy land actual normal AI hits until defeat. No damage is injected.
	for i in 1500:
		if g.outcome!="active":break
		await physics_frame
	check(g.outcome=="defeat" and g.hero_health.hp==0 and g.enemy_hits>=1,"actual normal enemy defeats idle hero")
	check(g.hero.collision_layer==0 and g.hero.anim.current_animation=="Death_A","death clip and collision disabled")
	tap(KEY_R);await frames(2)
	check(g.outcome=="active" and g.hero_health.hp==100 and g.hero.collision_layer==2,"reset after defeat")
	# Approach via actual joystick keys and then press Space during the duel.
	# Use movement facing and in-range check, no health/position injection.
	key(KEY_W,true)
	for i in 120:
		if g.hero.position.distance_to(g.enemy.position)<=1.9:break
		await physics_frame
	key(KEY_W,false);await frames(2)
	var max_combo:=0
	var heavy_seen:=false
	for i in 900:
		if g.outcome!="active":break
		if g.can_attack() and g.hero.position.distance_to(g.enemy.position)<2.5:
			tap(KEY_SPACE)
		max_combo=maxi(max_combo,g.combo_step)
		if g.combo_step==3 and g.attack_pending>0.0 and g.hero.anim.current_animation=="1H_Melee_Attack_Chop" and g.attack_cd.seconds>=0.95:heavy_seen=true
		await physics_frame
	check(g.hero_hits>=1,"actual player damaging hit")
	check(max_combo==3,"third attack combo reached")
	check(heavy_seen and not "2H_Melee_Attack_Chop" in g.attack_clip_history,"actual slower heavy one-handed finisher with equipped shield")
	check(g.outcome=="victory" and g.enemy_health.hp==0 and g.enemy.collision_layer==0,"actual player victory and skeleton death")
	check(g.enemy.anim.current_animation=="Death_A","actual skeleton death clip")
	tap(KEY_R);await frames(2)
	check(g.hero_health.hp==100 and g.enemy_health.hp==80 and g.outcome=="active" and g.combo_step==0 and g.floating_labels.is_empty(),"reset victory clears round")
	check(g.find_children("Knight","CharacterBody3D",true,false).size()==1 and g.find_children("Skeleton","CharacterBody3D",true,false).size()==1,"exactly two actors after repeated resets")
	print("COMBAT_LAB checks=",checks," failures=",failures," attempts=",g.attempts," combo=",max_combo)
	g.queue_free();await process_frame;quit(0 if failures==0 else 1)
