extends Node3D
## One standalone duel: no campaign, progression, saves, external assets or network.
const Actor=preload("res://actor.gd")
const Health=preload("res://framework/health.gd")
const Cooldown=preload("res://framework/cooldown.gd")
const Rules=preload("res://gameplay_rules.gd")
const Styles=preload("res://combat_styles.gd")
const CharacterArt=preload("res://art/character_art.gd")
const HUD=preload("res://lab_hud.gd")
const SFX=preload("res://lab_sfx.gd")
const Roster=preload("res://fighter_roster.gd")
const CAMERA_OFFSET:=Vector3(7.0,11.3,13.0)
## Heavy finisher reuses the compatible one-handed chop at distinct slower
## anticipation/recovery. Do not put the equipped shield arm into a 2H clip.
const COMBO_CLIPS:=["1H_Melee_Attack_Slice_Horizontal","1H_Melee_Attack_Chop","1H_Melee_Attack_Chop"]
const COMBO_SPEEDS:=[1.65,1.50,1.12]
const COMBO_RECOVERY:=[0.64,0.71,0.96]
const HERO_HP:=100
const SKELETON_HP:=80
const HERO_SPEED:=4.0
const ENEMY_SPEED:=2.2
const ENEMY_WINDUP:=0.60
const ENEMY_RECOVERY:=0.8
const DODGE_TIME:=0.35
const DODGE_SPEED:=7.5
var hero:Actor
var enemy:Actor
var hero_health:RefCounted
var enemy_health:RefCounted
var hud:Control
var arena:Node3D
var outcome:="active"
var action_text:="Ready"
var enemy_phase:="approach"
var enemy_timer:=0.0
var enemy_direction:=Vector3.FORWARD
var attack_cd:RefCounted
var dodge_cd:RefCounted
var attack_pending:=0.0
var attack_direction:=Vector3.FORWARD
var dodge_left:=0.0
var dodge_direction:=Vector3.FORWARD
var combo_step:=0
var combo_clock:=99.0
var rng:=RandomNumberGenerator.new()
var art:RefCounted=CharacterArt.new()
var warning:MeshInstance3D
var swing:MeshInstance3D
var swing_time:=0.0
var floating_labels:Array[Label3D]=[]
var hero_hits:=0
var enemy_hits:=0
var evaded_strikes:=0
var attempts:=0
var cam:Camera3D
var camera_focus:=Vector3.ZERO
var camera_shake:=0.0
var shake_clock:=0.0
var reduced_motion:=false
var sfx:Node
var attack_buffer:=0.0
var hero_stagger:=0.0
var attack_clip_history:Array[String]=[]
var sparks:Array[Dictionary]=[]
var spark_mesh:MultiMeshInstance3D
var hero_ring:MeshInstance3D
var enemy_ring:MeshInstance3D
var attack_accepted:=0
var rejected_buffered:=0
var fighter_id:="knight"
var fighter:Dictionary=Roster.profile("knight")
var selector_open:=true
var selection_count:=0


func _ready()->void:
	_build_arena()
	var c:=CanvasLayer.new();add_child(c)
	hud=HUD.new();hud.lab=self;c.add_child(hud)
	hud.attack_requested.connect(attack)
	hud.dodge_requested.connect(dodge)
	hud.reset_requested.connect(reset)
	hud.motion_requested.connect(toggle_motion)
	hud.sound_requested.connect(toggle_sound)
	hud.fighter_requested.connect(select_fighter)
	hud.begin_requested.connect(begin_duel)
	hud.change_requested.connect(change_fighter)
	sfx=SFX.new();add_child(sfx)
	reset()
func _material(color:Color,unshaded:=false)->StandardMaterial3D:
	var m:=StandardMaterial3D.new();m.albedo_color=color;m.roughness=0.96
	if unshaded:m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	if color.a<1.0:m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	return m
func _box(parent:Node3D,name:String,at:Vector3,size:Vector3,color:Color,wall:=false)->void:
	var mesh:=MeshInstance3D.new();mesh.name=name;var box:=BoxMesh.new();box.size=size;mesh.mesh=box;mesh.material_override=_material(color);mesh.position=at;parent.add_child(mesh)
	if wall:
		var b:=StaticBody3D.new();b.collision_layer=1;b.collision_mask=0;b.position=at;parent.add_child(b)
		var sh:=CollisionShape3D.new();var shape:=BoxShape3D.new();shape.size=size;sh.shape=shape;b.add_child(sh)
func _sector(radius:float,cos_half:float,color:Color)->MeshInstance3D:
	# Ground wedge is exact strike reach and horizontal facing dot threshold.
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half:=acos(cos_half)
	for i in 40:
		var a:=lerpf(-half,half,float(i)/40.0);var b:=lerpf(-half,half,float(i+1)/40.0)
		st.add_vertex(Vector3.ZERO);st.add_vertex(Vector3(sin(a)*radius,0,cos(a)*radius));st.add_vertex(Vector3(sin(b)*radius,0,cos(b)*radius))
	var mesh:=MeshInstance3D.new();mesh.mesh=st.commit()
	var mat:=_material(color,true);mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	mesh.material_override=mat;mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF;mesh.visible=false;add_child(mesh);return mesh
func _build_arena()->void:
	arena=Node3D.new();arena.name="Arena";add_child(arena)
	var world_env:=WorldEnvironment.new();var env:=Environment.new();env.background_mode=Environment.BG_COLOR;env.background_color=Color(0.07,0.095,0.095);env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.ambient_light_color=Color(0.68,0.73,0.73);env.ambient_light_energy=0.6;world_env.environment=env;add_child(world_env)
	var sun:=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-45,-30,0);sun.light_color=Color(1.0,0.89,0.72);sun.light_energy=1.1;sun.shadow_enabled=true;add_child(sun)
	cam=Camera3D.new();cam.projection=Camera3D.PROJECTION_ORTHOGONAL;cam.size=9.4;cam.position=CAMERA_OFFSET;add_child(cam);cam.look_at(Vector3.ZERO);cam.current=true
	_box(arena,"Stone",Vector3(0,-0.15,0),Vector3(16,0.3,12),Color(0.24,0.29,0.28))
	# Low contrast hand-laid floor rectangles, all purely decorative.
	var slab_mesh:=BoxMesh.new();slab_mesh.size=Vector3(0.965,0.045,0.965)
	var slabs:=MultiMesh.new();slabs.transform_format=MultiMesh.TRANSFORM_3D;slabs.use_colors=true;slabs.mesh=slab_mesh;slabs.instance_count=165
	var index:=0
	for x in range(-7,8):
		for z in range(-5,6):
			var t:=float(posmod(x*131+z*37,7))/100.0
			slabs.set_instance_transform(index,Transform3D(Basis.IDENTITY,Vector3(x,0.002,z)))
			slabs.set_instance_color(index,Color(0.29+t,0.33+t,0.31+t));index+=1
	var slab_instance:=MultiMeshInstance3D.new();slab_instance.name="Stone slabs";slab_instance.multimesh=slabs
	var slab_material:=_material(Color.WHITE);slab_material.vertex_color_use_as_albedo=true;slab_instance.material_override=slab_material
	slab_instance.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF;arena.add_child(slab_instance)
	for side in [-1,1]:
		_box(arena,"Side wall",Vector3(side*7.8,0.27,0),Vector3(0.4,0.54,12),Color(0.18,0.22,0.22),true)
		_box(arena,"End wall",Vector3(0,0.27,side*5.8),Vector3(16,0.54,0.4),Color(0.18,0.22,0.22),true)
	warning=_sector(Rules.STRIKE_REACH,Rules.STRIKE_FACING,Color(0.98,0.22,0.12,0.58))
	hero_ring=_ring(Color(0.30,0.84,0.88,0.86));enemy_ring=_ring(Color(0.98,0.61,0.25,0.86))
	_create_sparks()
	swing=_sector(Rules.PLAYER_REACH,Rules.PLAYER_FACING,Color(0.94,0.79,0.37,0.19))
func _fighter(file:String,at:Vector3,layer:int,mask:int)->Actor:
	var a:=Actor.new();add_child(a);a.name=String(fighter.name) if layer==2 else "Skeleton"
	a.setup(file,0.95,0.40);a.position=at;a.collision_layer=layer;a.collision_mask=mask
	return a
func reset()->void:
	# Entire two-actor transient round is replaced; no stale pending hits or
	# contact body is left in physics after a reset.
	for a in [hero,enemy]:
		if is_instance_valid(a):a.collision_layer=0;a.collision_mask=0;a.free()
	for p:Label3D in floating_labels:
		if is_instance_valid(p):p.free()
	floating_labels.clear()
	hud.clear_all()
	fighter=Roster.profile(fighter_id)
	hero_health=Health.new(int(fighter.hp),int(fighter.armor));enemy_health=Health.new(SKELETON_HP,0)
	attack_cd=Cooldown.new(0.55/float(fighter.attack_rate));dodge_cd=Cooldown.new(float(fighter.dodge_cd))
	rng.seed=17
	hero=_fighter(String(fighter.file),Vector3(0,0,3.1),2,1|4)
	enemy=_fighter("res://assets/characters/Skeleton_Warrior.glb",Vector3(0,0,-2.8),4,1|2)
	art.style(hero.model,String(fighter.art_role));art.style(enemy.model,"Skeleton_Warrior")
	if fighter.mount_sword:art.arm(hero.model,"lunger")
	# Existing exact original Knight sword mesh on the original skeleton's hand slot.
	art.arm(enemy.model,"lunger")
	hero.face(Vector3.FORWARD,1.0);enemy.face(Vector3.BACK,1.0)
	hero.play("Idle");enemy.play("Idle")
	outcome="active";action_text="Ready";enemy_phase="approach";enemy_timer=0.25
	attack_pending=0.0;dodge_left=0.0;combo_step=0;combo_clock=99.0
	attack_direction=Vector3.FORWARD;enemy_direction=Vector3.BACK
	warning.visible=false;swing.visible=false;swing_time=0.0
	attack_buffer=0.0;hero_stagger=0.0;camera_shake=0.0;shake_clock=0.0;sparks.clear();attack_clip_history.clear();attack_accepted=0;rejected_buffered=0
	spark_mesh.multimesh.visible_instance_count=0;sfx.stop()
	_camera_step(0.0,true)
	hero_hits=0;enemy_hits=0;evaded_strikes=0
	if selector_open:_show_preview()
	else:attempts+=1
func _forward(actor:Actor)->Vector3:
	return Vector3(sin(actor.model.rotation.y),0,cos(actor.model.rotation.y))
func _clear_strike(a:Actor,b:Actor)->bool:
	var q:=PhysicsRayQueryParameters3D.create(a.position+Vector3.UP*0.8,b.position+Vector3.UP*0.8)
	q.exclude=[a.get_rid(),b.get_rid()];q.collision_mask=1
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()
func can_attack()->bool:
	return not selector_open and outcome=="active" and attack_cd.ready() and dodge_left<=0.0 and attack_pending<=0.0 and hero_stagger<=0.0
func can_dodge()->bool:
	return not selector_open and outcome=="active" and dodge_cd.ready() and dodge_left<=0.0
func attack()->void:
	if not can_attack():
		# One short edge-trigger buffer saves a just-early touch from getting
		# lost, never auto-repeats and never queues through death/dodge.
		if not selector_open and outcome=="active" and dodge_left<=0.0 and hero_stagger<=0.0 and attack_cd.remaining<=0.20:
			attack_buffer=0.23;rejected_buffered+=1
		return
	_start_attack()
func _start_attack()->void:
	attack_buffer=0.0
	var stick:Vector2=hud.move_vector()
	var direction:=_world_stick(stick)
	if stick.length()>0.18:hero.face(direction,1.0)
	# Stationary action button acquires nearby visible enemy in forward
	# hemisphere; explicit stick keeps intentional facing. Never auto-turn
	# behind or strike through world collision, preserve original hit cone.
	var f:=_forward(hero);var to:=enemy.position-hero.position
	var clear:=_clear_strike(hero,enemy)
	attack_direction=Rules.assisted_direction(hero.position,f,[{"alive":not enemy_health.is_dead() and to.length()<=float(fighter.reach),"position":enemy.position,"clear":clear}])
	if stick.length()<0.18 and clear and to.length()<=float(fighter.reach)+0.15 and Rules.flat_direction(to).dot(f)>=0.12:
		attack_direction=Rules.flat_direction(to)
	hero.face(attack_direction,1.0)
	combo_step=Styles.next_combo(combo_step,combo_clock);combo_clock=0.0
	var finisher:=combo_step==Styles.FINISHER_STEP
	var clip:String=COMBO_CLIPS[combo_step-1]
	var speed:float=COMBO_SPEEDS[combo_step-1]*float(fighter.attack_rate)
	attack_cd.seconds=maxf(COMBO_RECOVERY[combo_step-1]/float(fighter.attack_rate),hero.anim.get_animation(clip).length/speed)
	attack_cd.use()
	var duration:float=hero.act(clip,speed)
	attack_pending=duration*0.45;action_text="Finisher windup" if finisher else ("Chop windup" if combo_step==2 else "Slash windup")
	attack_clip_history.append(clip)
	if attack_clip_history.size()>16:attack_clip_history.pop_front()
	attack_accepted+=1
	sfx.cue("swing",0.82 if finisher else 1.05 if combo_step==1 else 0.96)
	swing.position=hero.position+Vector3.UP*0.075;swing.rotation.y=atan2(attack_direction.x,attack_direction.z)
	swing.scale=Vector3.ONE*((float(fighter.reach)+(Styles.FINISHER_REACH if finisher else 0.0))/Rules.PLAYER_REACH);swing.visible=true;swing_time=attack_pending+0.08
func dodge()->void:
	if not can_dodge():return
	dodge_cd.use();attack_pending=0.0;attack_buffer=0.0;hero_stagger=0.0;swing.visible=false;swing_time=0.0
	dodge_direction=_world_stick(hud.move_vector()).normalized() if hud.move_vector().length()>=0.18 else _forward(hero);dodge_left=DODGE_TIME;sfx.cue("dodge")
	hero.busy=0.0;hero.face(dodge_direction,1.0);hero.act("Dodge_Forward",1.4);action_text="Evading"
func _feedback(at:Vector3,value:String,color:Color)->void:
	var f:=Label3D.new();f.text=value;f.modulate=color;f.outline_modulate=Color(0.04,0.05,0.05);f.outline_size=10;f.font_size=36;f.pixel_size=0.008
	f.billboard=BaseMaterial3D.BILLBOARD_ENABLED;f.no_depth_test=true;f.position=at+Vector3.UP*1.9;add_child(f);f.set_meta("ttl",0.7);floating_labels.append(f)
func _hurt(victim:Actor,hp:RefCounted,amount:int)->int:
	var dealt:int=hp.damage(amount);var toward:=Rules.flat_direction((enemy.position if victim==hero else hero.position)-victim.position);_impact(victim.position+toward*0.38,victim==hero);sfx.cue("hurt" if victim==hero else "hit",0.85 if combo_step==3 and victim==enemy else 1.0);_feedback(victim.position,str(dealt),Color(1.0,0.8,0.42) if victim==enemy else Color(1.0,0.46,0.36))
	if hp.is_dead():
		victim.velocity=Vector3.ZERO;victim.collision_layer=0;victim.collision_mask=0;victim.busy=0.0;victim.act("Death_A");victim.busy=9999
		outcome="victory" if victim==enemy else "defeat";warning.visible=false;swing.visible=false;attack_pending=0.0;attack_buffer=0.0;hud.clear_all();sfx.cue("death")
	return dealt
func _resolve_attack()->void:
	if outcome!="active":return
	var to:=enemy.position-hero.position
	var finisher:=combo_step==Styles.FINISHER_STEP
	var reach:=float(fighter.reach)+(Styles.FINISHER_REACH if finisher else 0.0)
	if to.length()>reach or Rules.flat_direction(to).dot(attack_direction)<Rules.PLAYER_FACING or not _clear_strike(hero,enemy):
		action_text="Miss";_feedback(enemy.position,"Miss",Color(0.75,0.72,0.63));return
	var raw:=rng.randi_range(int(fighter.damage_min),int(fighter.damage_max))
	if finisher:raw=roundi(raw*Styles.FINISHER_DAMAGE)
	var damage:=_hurt(enemy,enemy_health,raw);hero_hits+=1
	action_text="Hit %d · Recover"%damage
	if outcome=="active" and enemy_phase!="windup":
		enemy.busy=0.0;enemy.act("Hit_A",1.4)
	# Keep a committed Warrior strike facing locked. Finisher provides larger
	# damage, not hidden stun-lock.
func _begin_enemy_strike()->void:
	enemy_phase="windup";enemy_timer=ENEMY_WINDUP;enemy_direction=Rules.flat_direction(hero.position-enemy.position)
	if enemy_direction==Vector3.ZERO:enemy_direction=_forward(enemy)
	enemy.face(enemy_direction,1.0);enemy.velocity=Vector3.ZERO;enemy.busy=0.0
	var duration:float=enemy.anim.get_animation("1H_Melee_Attack_Chop").length
	enemy.act("1H_Melee_Attack_Chop",clampf(duration*0.45/ENEMY_WINDUP,0.5,1.5))
	warning.position=enemy.position+Vector3.UP*0.06;warning.rotation.y=atan2(enemy_direction.x,enemy_direction.z);warning.visible=true
func _enemy_step(dt:float)->void:
	enemy_timer=maxf(0.0,enemy_timer-dt)
	match enemy_phase:
		"windup":
			enemy.move(Vector3.ZERO,0.0,dt,false)
			if enemy_timer<=0.0:
				warning.visible=false
				var lands:=Rules.strike_lands(enemy.position,hero.position,enemy_direction,_clear_strike(enemy,hero),dodge_left>0.0)
				if lands:
					enemy_hits+=1;attack_pending=0.0;attack_buffer=0.0;swing.visible=false;hero.busy=0.0;hero.act("Hit_A",1.4);hero_stagger=0.24;action_text="Hit · Recover";_hurt(hero,hero_health,14)
				else:
					evaded_strikes+=1;_feedback(hero.position,"Evaded",Color(0.65,0.88,0.88))
				enemy_phase="recovery";enemy_timer=ENEMY_RECOVERY
		"recovery":
			enemy.move(Vector3.ZERO,0.0,dt,false)
			if enemy_timer<=0.0:enemy_phase="approach";enemy_timer=0.0
		_:
			var to:=hero.position-enemy.position
			if to.length()<=1.6 and enemy_timer<=0.0 and enemy.busy<=0.0 and _clear_strike(enemy,hero):
				_begin_enemy_strike()
			else:
				var direction:=Rules.flat_direction(to) if to.length()>1.45 and enemy.busy<=0.0 else Vector3.ZERO
				enemy.move(direction,ENEMY_SPEED,dt)
				enemy.play("Walking_A" if direction!=Vector3.ZERO else "Idle")
func _physics_process(dt:float)->void:
	if selector_open:return # no enemy AI, hit timers, movement or sparks while selecting
	_camera_step(dt);_spark_step(dt)
	for i in range(floating_labels.size()-1,-1,-1):
		var f:Label3D=floating_labels[i];var ttl:=float(f.get_meta("ttl"))-dt
		if ttl<=0:f.free();floating_labels.remove_at(i)
		else:f.set_meta("ttl",ttl);f.position.y+=dt*0.35
	if outcome!="active":return
	attack_cd.tick(dt);dodge_cd.tick(dt);combo_clock+=dt
	attack_buffer=maxf(0.0,attack_buffer-dt);hero_stagger=maxf(0.0,hero_stagger-dt)
	if attack_buffer>0.0 and can_attack():_start_attack()
	if combo_clock>Styles.COMBO_WINDOW:combo_step=0
	if swing_time>0:
		swing_time=maxf(0,swing_time-dt)
		if swing_time<=0:swing.visible=false
	if attack_pending>0:
		attack_pending=maxf(0,attack_pending-dt)
		if attack_pending<=0:_resolve_attack()
	if outcome!="active":return
	if dodge_left>0.0:
		hero.move(dodge_direction,DODGE_SPEED,dt,false)
		dodge_left=maxf(0,dodge_left-dt)
		if dodge_left<=0.0:action_text="Ready"
	else:
		var v:Vector2=hud.move_vector()
		var direction:=_world_stick(v)
		if hero_stagger>0.0:direction*=0.35
		var committed:bool=attack_pending>0 or not attack_cd.ready() and hero.clip in COMBO_CLIPS
		hero.move(direction,float(fighter.speed)*(0.36 if committed else 1.0),dt,not committed)
		hero.play("Walking_A" if direction.length()>0.05 else "Idle")
	_enemy_step(dt)
func enemy_state_label()->String:
	if outcome!="active":return "Round complete"
	if enemy_phase=="windup":return "WINDUP — DODGE"
	if enemy_phase=="recovery":return "RECOVERING — STRIKE"
	return "Approaching"

func toggle_motion()->void:
	reduced_motion=not reduced_motion
	if reduced_motion:camera_shake=0.0
func toggle_sound()->void:
	sfx.enable(not sfx.enabled)
func _world_stick(stick:Vector2)->Vector3:
	# Constant camera azimuth; touch motion follows screen axes.
	var right:=Vector3(CAMERA_OFFSET.z,0,-CAMERA_OFFSET.x).normalized()
	var down:=Vector3(CAMERA_OFFSET.x,0,CAMERA_OFFSET.z).normalized()
	return right*stick.x+down*stick.y
func _camera_step(dt:float,immediate:=false)->void:
	if not is_instance_valid(hero) or not is_instance_valid(enemy):return
	var desired:Vector3=(hero.position+enemy.position)*0.5+Vector3.UP*0.65
	var blend:=1.0 if immediate else 1.0-exp(-dt*7.5)
	camera_focus=camera_focus.lerp(desired,blend)
	shake_clock+=dt
	camera_shake=maxf(0.0,camera_shake-dt*0.85)
	var shake:=Vector3.ZERO
	if not reduced_motion and camera_shake>0.0:
		shake=Vector3(sin(shake_clock*71.0),cos(shake_clock*57.0)*0.45,0)*camera_shake
	cam.position=camera_focus+CAMERA_OFFSET+shake
	cam.look_at(cam.position-CAMERA_OFFSET)
	var gap:Vector3=enemy.position-hero.position
	var width:float=absf(gap.dot(cam.basis.x));var height:float=absf(gap.dot(cam.basis.y))
	var aspect:float=get_viewport().get_visible_rect().size.aspect()
	var wanted:=maxf(8.5,maxf((height+2.5)/0.62,(width+1.6)/maxf(aspect*0.65,0.6)))
	# Frame expands immediately when fighters separate; zoom back smoothly.
	cam.size=wanted if immediate or wanted>cam.size else lerpf(cam.size,wanted,blend)
	hero_ring.position=hero.position+Vector3.UP*0.04;enemy_ring.position=enemy.position+Vector3.UP*0.04
	hero_ring.visible=not hero_health.is_dead();enemy_ring.visible=not enemy_health.is_dead()
func _ring(color:Color)->MeshInstance3D:
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 48:
		var a:=TAU*i/48.0;var b:=TAU*(i+1)/48.0
		var va:=Vector3(sin(a),0,cos(a));var vb:=Vector3(sin(b),0,cos(b))
		for v:Vector3 in [va*0.56,vb*0.56,va*0.48,va*0.48,vb*0.56,vb*0.48]:st.add_vertex(v)
	var mesh:=MeshInstance3D.new();mesh.mesh=st.commit()
	var mat:=_material(color,true);mat.cull_mode=BaseMaterial3D.CULL_DISABLED;mesh.material_override=mat
	mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF;add_child(mesh);return mesh
func _create_sparks()->void:
	var primitive:=BoxMesh.new();primitive.size=Vector3(0.055,0.055,0.16)
	var mm:=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.use_colors=true;mm.mesh=primitive;mm.instance_count=32;mm.visible_instance_count=0
	spark_mesh=MultiMeshInstance3D.new();spark_mesh.multimesh=mm;var mat:=_material(Color.WHITE,true);mat.vertex_color_use_as_albedo=true; spark_mesh.material_override=mat
	spark_mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF;add_child(spark_mesh)
func _impact(at:Vector3,is_player:bool)->void:
	if not reduced_motion:camera_shake=0.10 if is_player else 0.055
	var color:=Color(1.0,0.42,0.20) if is_player else Color(1.0,0.8,0.30)
	var count:=5 if reduced_motion else 11
	for i in count:
		if sparks.size()>=32:sparks.pop_front()
		var ang:=TAU*i/count+shake_clock;var direction:=Vector3(cos(ang),0.7+0.1*(i%3),sin(ang)).normalized()
		sparks.append({"pos":at+Vector3.UP*0.95,"vel":direction*(2.4+0.4*(i%5)),"life":0.24,"col":color})
func _spark_step(dt:float)->void:
	if not is_instance_valid(spark_mesh):return
	for i in range(sparks.size()-1,-1,-1):
		var p:Dictionary=sparks[i];p.life-=dt
		if p.life<=0:sparks.remove_at(i)
		else:
			p.vel+=Vector3.DOWN*5.0*dt;p.pos+=p.vel*dt
	var mm:MultiMesh=spark_mesh.multimesh;mm.visible_instance_count=sparks.size()
	for i in sparks.size():
		var p:Dictionary=sparks[i];var basis:=Basis.looking_at(p.vel.normalized(),Vector3.UP).scaled(Vector3.ONE*clampf(float(p.life)/0.24,0.25,1))
		mm.set_instance_transform(i,Transform3D(basis,p.pos));mm.set_instance_color(i,p.col)

func available_fighters()->Array:
	return Roster.ORDER.filter(func(id):return Roster.has(id))
func fighter_profile(id:String)->Dictionary:
	return Roster.profile(id)
func selected_name()->String:
	return String(fighter.get("name","Knight"))
func select_fighter(id:String)->void:
	# Reject malformed/unavailable selection and all mid-fight direct selects.
	if not selector_open or not Roster.has(id):return
	if id==fighter_id:return
	fighter_id=id;selection_count+=1;reset()
func change_fighter()->void:
	if selector_open:return
	selector_open=true;reset()
func begin_duel()->void:
	if not selector_open or not Roster.has(fighter_id):return
	selector_open=false;reset()
func _show_preview()->void:
	# Same actual game-ready Actor displayed, not a substitute illustration.
	# Both physics layers are disabled for the paused gallery; begin_duel
	# recreates native bodies/health and transients using the selected profile.
	hero.position=Vector3.ZERO;hero.velocity=Vector3.ZERO
	hero.collision_layer=0;hero.collision_mask=0
	enemy.visible=false;enemy.velocity=Vector3.ZERO;enemy.collision_layer=0;enemy.collision_mask=0
	hero.face(Vector3(CAMERA_OFFSET.x,0,CAMERA_OFFSET.z),1.0);hero.play("Idle")
	hero_ring.visible=false;enemy_ring.visible=false;warning.visible=false;swing.visible=false
	var right:=Vector3(CAMERA_OFFSET.z,0,-CAMERA_OFFSET.x).normalized()
	camera_focus=hero.position-right*1.65+Vector3.UP*0.65
	cam.position=camera_focus+CAMERA_OFFSET;cam.look_at(camera_focus);cam.size=5.7
