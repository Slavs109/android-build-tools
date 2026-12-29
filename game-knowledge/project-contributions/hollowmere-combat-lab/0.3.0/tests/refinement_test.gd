extends SceneTree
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
	var e:=InputEventKey.new();e.physical_keycode=k;e.keycode=k;e.pressed=pressed;Input.parse_input_event(e)
func tap(k:int)->void:key(k,true);key(k,false)
func touch(index:int,at:Vector2,pressed:bool)->void:
	var e:=InputEventScreenTouch.new();e.index=index;e.position=at;e.pressed=pressed;Input.parse_input_event(e)
func tap_touch(at:Vector2)->void:touch(8,at,true);touch(8,at,false)
func wait_windup()->bool:
	for i in 360:
		if g.enemy_phase=="windup":return true
		if g.outcome!="active":return false
		await physics_frame
	return false
func framed(actor:Node)->bool:
	var p:Vector2=g.cam.unproject_position(actor.position+Vector3.UP*0.8)
	var size:=root.get_visible_rect().size
	return p.x>=175 and p.x<=size.x-175 and p.y>=120 and p.y<=size.y-145
func run()->void:
	root.size=Vector2i(1280,720)
	g=load("res://main.tscn").instantiate();root.add_child(g);await process_frame
	# Launch now opens the roster. Explicitly enter original Knight via real UI input.
	tap(KEY_ENTER);await frames(2)
	check(g.cam.size<11.0,"start closer than baseline size15")
	check(absf(g.CAMERA_OFFSET.x)>6 and g.CAMERA_OFFSET.y<g.CAMERA_OFFSET.z,"lower and three-quarter offset")
	check(framed(g.hero) and framed(g.enemy),"both original actors framed at start")
	# Explicit camera-only fixture: opposite arena corners and close contact
	# around all axial approaches; normal movement is independently tested.
	g.set_physics_process(false)
	for pair:Array in [[Vector3(-7,0,-5),Vector3(7,0,5)],[Vector3(-7,0,5),Vector3(7,0,-5)],[Vector3(7,0,4),Vector3(6,0,4)],[Vector3(-5,0,0),Vector3(-5,0,1)],[Vector3(0,0,0),Vector3(0.6,0,0.6)],[Vector3(0,0,0),Vector3(0.8,0,0)]]:
		g.hero.position=pair[0];g.enemy.position=pair[1];g._camera_step(0.0,true)
		check(framed(g.hero) and framed(g.enemy),"camera safe margins "+str(pair)+" "+str(g.cam.size))
		if pair[0].distance_to(pair[1])<2:
			var a:Vector2=g.cam.unproject_position(pair[0]+Vector3.UP*0.8);var b:Vector2=g.cam.unproject_position(pair[1]+Vector3.UP*0.8)
			check(a.distance_to(b)>24,"close fighter center separation")
	check(g._world_stick(Vector2.RIGHT).dot(g.cam.basis.x)>0.99,"screen right maps camera right")
	check(g._world_stick(Vector2.UP).dot(Vector3(g.cam.basis.z.x,0,g.cam.basis.z.z).normalized())< -0.99,"screen up maps camera forward")
	g.reset();g.set_physics_process(true);await frames(2)
	# Actual early edge input buffer, then dodge cancels all pending attacks.
	tap(KEY_SPACE);await frames(2)
	check(g.attack_accepted==1 and g.attack_clip_history==["1H_Melee_Attack_Slice_Horizontal"],"first native slash")
	check(absf(g.attack_pending-(g.hero.anim.get_animation(g.attack_clip_history[0]).length/float(g.COMBO_SPEEDS[0])*0.45))<0.05,"calibrated contact delay")
	tap(KEY_SPACE);await frames(2)
	check(g.attack_buffer==0,"too-early tap not queued")
	while g.attack_cd.remaining>0.15:await physics_frame
	tap(KEY_SPACE);await frames(2)
	check(g.attack_buffer>0 and g.attack_accepted==1,"one near-ready touch queued")
	await frames(18)
	check(g.attack_accepted==2 and g.attack_clip_history[-1]=="1H_Melee_Attack_Chop","buffer executes distinct second native chop once")
	while g.attack_cd.remaining>0.15:await physics_frame
	tap(KEY_SPACE);await frames(1)
	check(g.attack_buffer>0,"third input buffered")
	tap(KEY_SHIFT);await frames(2)
	check(g.attack_buffer==0 and g.attack_pending==0,"dodge cancels buffered and active strike")
	await frames(25)
	check(g.attack_accepted==2,"no stale buffered attack after dodge")
	var layout_focus:Dictionary=g.hud._layout();touch(3,layout_focus.stick,true)
	var drag_event:=InputEventScreenDrag.new();drag_event.index=3;drag_event.position=layout_focus.stick+Vector2(60,0);Input.parse_input_event(drag_event);await frames(2)
	check(g.hud.move_vector().x>0.7,"actual joystick held before focus loss")
	g.hud.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT);await frames(1)
	check(g.hud.move_vector()==Vector2.ZERO and g.hud._stick_index==-2,"focus notifications clear held joystick")
	touch(3,layout_focus.stick,false)
	tap(KEY_R);await frames(2)
	# Actual stationary target assistance; explicit fixture positions only.
	g.set_physics_process(false)
	g.hero.position=Vector3.ZERO;g.enemy.position=Vector3(1.7,0,0.8);g.hero.face(Vector3.BACK,1.0)
	g.attack();check(g.attack_direction.dot((g.enemy.position-g.hero.position).normalized())>0.99,"stationary visible front target assist")
	g.reset();g.hero.position=Vector3.ZERO;g.enemy.position=Vector3(0,0,-1.7);g.hero.face(Vector3.BACK,1.0)
	g.attack();check(g.attack_direction.dot(Vector3.BACK)>0.99,"no rear autoaim")
	g.reset();g.set_physics_process(true);await frames(2)
	check(await wait_windup(),"actual enemy windup")
	while g.enemy_phase=="windup" and g.enemy_timer>0.12:await physics_frame
	var oldhp:int=g.hero_health.hp;var oldenemy:int=g.enemy_health.hp
	tap(KEY_SPACE);await frames(18)
	check(g.hero_health.hp<oldhp and g.enemy_hits==1 and g.enemy_health.hp==oldenemy and g.attack_pending==0,"actual enemy hit interrupts pre-contact player swing")
	check(g.sfx.played.get("hurt",0)>0,"injury cue dispatch")
	# All generated sounds are finite short non-looping bounded PCM, no music.
	check(g.sfx.streams.keys().size()==5 and g.sfx.voices.size()==4,"bounded five-effect/four-voice pool")
	for name:String in g.sfx.streams:
		var wav:AudioStreamWAV=g.sfx.streams[name]
		check(wav.loop_mode==AudioStreamWAV.LOOP_DISABLED and wav.data.size()>0 and wav.get_meta("peak_bound")<=0.91,"bounded non-looping PCM "+name)
	var layout:Dictionary=g.hud._layout()
	tap_touch(layout.sound.get_center());await frames(2)
	check(not g.sfx.enabled,"native touch sound toggle")
	var count:int=int(g.sfx.played.get("hit",0));g.sfx.cue("hit")
	check(int(g.sfx.played.get("hit",0))==count,"muted cue suppressed")
	tap_touch(layout.motion.get_center());await frames(2)
	check(g.reduced_motion,"native touch reduced-motion toggle")
	g._impact(Vector3.ZERO,true);check(g.camera_shake==0,"reduced motion disables screen shake")
	check(g.sparks.size()<=32,"bounded spark pool")
	tap(KEY_R);await frames(2)
	check(g.attack_buffer==0 and g.sparks.is_empty() and g.camera_shake==0 and g.reduced_motion and not g.sfx.enabled,"reset clears transients retains accessibility settings")
	tap_touch(layout.motion.get_center());await frames(2)
	check(not g.reduced_motion,"motion toggle restores full effects")
	g._impact(Vector3.ZERO,true);check(g.camera_shake>0,"full motion permits subtle shake")
	tap_touch(layout.sound.get_center());await frames(2)
	check(g.sfx.enabled,"sound toggle restores cues")
	# Controlled repeat input: hold both actors apart, exercise 20 accepted
	# swing requests past bounded diagnostic history without gameplay damage.
	g.set_physics_process(false);g.hero.position=Vector3(0,0,4);g.enemy.position=Vector3(0,0,-4)
	for i in 20:
		g.attack_cd.remaining=0.0;g.attack_pending=0.0;g.attack()
	check(g.attack_clip_history.size()==16,"bounded history after repeated actual attack requests")
	print("COMBAT_REFINEMENT checks=",checks," failures=",failures)
	g.sfx.stop();g.queue_free();await process_frame;quit(0 if failures==0 else 1)
