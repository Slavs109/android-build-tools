extends Node3D
## One standalone duel: no campaign, progression, saves, external assets or network.
const Actor=preload("res://actor.gd")
const Health=preload("res://framework/health.gd")
const Cooldown=preload("res://framework/cooldown.gd")
const Rules=preload("res://gameplay_rules.gd")
const Styles=preload("res://combat_styles.gd")
const CharacterArt=preload("res://art/character_art.gd")
const HUD=preload("res://lab_hud.gd")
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

func _ready()->void:
	_build_arena()
	var c:=CanvasLayer.new();add_child(c)
	hud=HUD.new();hud.lab=self;c.add_child(hud)
	hud.attack_requested.connect(attack)
	hud.dodge_requested.connect(dodge)
	hud.reset_requested.connect(reset)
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
	var cam:=Camera3D.new();cam.projection=Camera3D.PROJECTION_ORTHOGONAL;cam.size=15.0;cam.position=Vector3(0,18,12);add_child(cam);cam.look_at(Vector3(0,0.25,0));cam.current=true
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
	swing=_sector(Rules.PLAYER_REACH,Rules.PLAYER_FACING,Color(0.94,0.79,0.37,0.32))
func _fighter(file:String,at:Vector3,layer:int,mask:int)->Actor:
	var a:=Actor.new();add_child(a);a.name="Knight" if layer==2 else "Skeleton"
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
	hero_health=Health.new(HERO_HP,2);enemy_health=Health.new(SKELETON_HP,0)
	attack_cd=Cooldown.new(0.55);dodge_cd=Cooldown.new(1.2)
	rng.seed=17
	hero=_fighter("res://assets/characters/Knight.glb",Vector3(0,0,3.1),2,1|4)
	enemy=_fighter("res://assets/characters/Skeleton_Warrior.glb",Vector3(0,0,-2.8),4,1|2)
	art.style(hero.model,"hero");art.style(enemy.model,"Skeleton_Warrior")
	# Existing exact original Knight sword mesh on the original skeleton's hand slot.
	art.arm(enemy.model,"lunger")
	hero.face(Vector3.FORWARD,1.0);enemy.face(Vector3.BACK,1.0)
	hero.play("Idle");enemy.play("Idle")
	outcome="active";action_text="Ready";enemy_phase="approach";enemy_timer=0.25
	attack_pending=0.0;dodge_left=0.0;combo_step=0;combo_clock=99.0
	attack_direction=Vector3.FORWARD;enemy_direction=Vector3.BACK
	warning.visible=false;swing.visible=false;swing_time=0.0
	hero_hits=0;enemy_hits=0;evaded_strikes=0;attempts+=1
func _forward(actor:Actor)->Vector3:
	return Vector3(sin(actor.model.rotation.y),0,cos(actor.model.rotation.y))
func _clear_strike(a:Actor,b:Actor)->bool:
	var q:=PhysicsRayQueryParameters3D.create(a.position+Vector3.UP*0.8,b.position+Vector3.UP*0.8)
	q.exclude=[a.get_rid(),b.get_rid()];q.collision_mask=1
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()
func can_attack()->bool:
	return outcome=="active" and attack_cd.ready() and dodge_left<=0.0 and attack_pending<=0.0
func can_dodge()->bool:
	return outcome=="active" and dodge_cd.ready() and dodge_left<=0.0
func attack()->void:
	if not can_attack():return
	attack_cd.use()
	var stick:Vector2=hud.move_vector()
	if stick.length()>0.18:hero.face(Vector3(stick.x,0,stick.y),1.0)
	attack_direction=Rules.assisted_direction(hero.position,_forward(hero),[{"alive":not enemy_health.is_dead(),"position":enemy.position,"clear":_clear_strike(hero,enemy)}])
	hero.face(attack_direction,1.0)
	combo_step=Styles.next_combo(combo_step,combo_clock);combo_clock=0.0
	var finisher:=combo_step==Styles.FINISHER_STEP
	hero.act("1H_Melee_Attack_Chop" if finisher else "1H_Melee_Attack_Slice_Horizontal",1.6 if finisher else 1.8)
	attack_pending=0.22 if finisher else 0.16;action_text="Heavy finisher" if finisher else "Swing"
	swing.position=hero.position+Vector3.UP*0.075;swing.rotation.y=atan2(attack_direction.x,attack_direction.z)
	swing.scale=Vector3.ONE*((Rules.PLAYER_REACH+Styles.FINISHER_REACH)/Rules.PLAYER_REACH if finisher else 1.0);swing.visible=true;swing_time=0.23
func dodge()->void:
	if not can_dodge():return
	dodge_cd.use();attack_pending=0.0;swing.visible=false;swing_time=0.0
	dodge_direction=Rules.dodge_direction(hud.move_vector(),_forward(hero));dodge_left=DODGE_TIME
	hero.busy=0.0;hero.face(dodge_direction,1.0);hero.act("Dodge_Forward",1.4);action_text="Evading"
func _feedback(at:Vector3,value:String,color:Color)->void:
	var f:=Label3D.new();f.text=value;f.modulate=color;f.outline_modulate=Color(0.04,0.05,0.05);f.outline_size=10;f.font_size=36;f.pixel_size=0.008
	f.billboard=BaseMaterial3D.BILLBOARD_ENABLED;f.no_depth_test=true;f.position=at+Vector3.UP*1.9;add_child(f);f.set_meta("ttl",0.7);floating_labels.append(f)
func _hurt(victim:Actor,hp:RefCounted,amount:int)->int:
	var dealt:int=hp.damage(amount);_feedback(victim.position,str(dealt),Color(1.0,0.8,0.42) if victim==enemy else Color(1.0,0.46,0.36))
	if hp.is_dead():
		victim.velocity=Vector3.ZERO;victim.collision_layer=0;victim.collision_mask=0;victim.busy=0.0;victim.act("Death_A");victim.busy=9999
		outcome="victory" if victim==enemy else "defeat";warning.visible=false;swing.visible=false;attack_pending=0.0;hud.clear_all()
	return dealt
func _resolve_attack()->void:
	if outcome!="active":return
	var to:=enemy.position-hero.position
	var finisher:=combo_step==Styles.FINISHER_STEP
	var reach:=Rules.PLAYER_REACH+(Styles.FINISHER_REACH if finisher else 0.0)
	if to.length()>reach or Rules.flat_direction(to).dot(attack_direction)<Rules.PLAYER_FACING or not _clear_strike(hero,enemy):
		action_text="Miss";_feedback(enemy.position,"Miss",Color(0.75,0.72,0.63));return
	var raw:=rng.randi_range(16,24)
	if finisher:raw=roundi(raw*Styles.FINISHER_DAMAGE)
	var damage:=_hurt(enemy,enemy_health,raw);hero_hits+=1
	action_text="%d damage"%damage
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
					enemy_hits+=1;hero.busy=0.0;hero.act("Hit_A",1.4);_hurt(hero,hero_health,14)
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
	for i in range(floating_labels.size()-1,-1,-1):
		var f:Label3D=floating_labels[i];var ttl:=float(f.get_meta("ttl"))-dt
		if ttl<=0:f.free();floating_labels.remove_at(i)
		else:f.set_meta("ttl",ttl);f.position.y+=dt*0.35
	if outcome!="active":return
	attack_cd.tick(dt);dodge_cd.tick(dt);combo_clock+=dt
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
		var direction:=Vector3(v.x,0,v.y)
		hero.move(direction,HERO_SPEED*(0.42 if attack_pending>0 else 1.0),dt,attack_pending<=0)
		hero.play("Walking_A" if direction.length()>0.05 else "Idle")
	_enemy_step(dt)
func enemy_state_label()->String:
	if outcome!="active":return "Round complete"
	if enemy_phase=="windup":return "WINDUP — DODGE"
	if enemy_phase=="recovery":return "RECOVERING — STRIKE"
	return "Approaching"
