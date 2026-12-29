extends CharacterBody3D
## Isolated reusable real terrestrial frog actor. Native animation is aligned
## to actual launch and Jolt floor collision; not a water or flight controller.
const SCALE:=0.16
const PREP:=0.15
const LAND:=0.15
const EXPECTED_FLIGHT:=0.40
const LAUNCH_V:=2.06
const HOP_SPEED:=0.90
var state:="idle"
var phase:=0.0
var timer:=0.0
var air_time:=0.0
var direction:=Vector3.FORWARD
var launches:=0
var contact_landings:=0
var model:Node3D
var animator:AnimationPlayer
var landed_collision_count:=0
var launch_tick:=-1
var land_tick:=-1
var ticks:=0
func setup(scene:PackedScene)->void:
	collision_layer=2;collision_mask=1;floor_snap_length=0.0;safe_margin=.0002;motion_mode=CharacterBody3D.MOTION_MODE_GROUNDED
	var shape:=CapsuleShape3D.new();shape.radius=.075;shape.height=.18
	var s:=CollisionShape3D.new();s.shape=shape;s.position.y=.09;add_child(s)
	model=scene.instantiate() as Node3D;add_child(model);model.scale=Vector3.ONE*SCALE
	animator=model.find_children("*","AnimationPlayer",true,false)[0] as AnimationPlayer
func _pose(clip:String,p:float)->void:
	animator.play(clip);animator.seek(clampf(p,0,1)*animator.get_animation(clip).length,true);animator.pause()
func start_hop(dir:Vector3)->bool:
	if state!="idle" or not is_on_floor():return false
	var flat:=Vector3(dir.x,0,dir.z)
	if not flat.is_finite() or flat.length()<.01:return false
	direction=flat.normalized();rotation.y=atan2(direction.x,direction.z)
	state="prepare";timer=0.;phase=0.;air_time=0.;return true
func step(dt:float)->void:
	ticks+=1;timer+=dt
	if state=="idle":
		velocity=Vector3(0,-.8,0);move_and_slide();phase=fposmod(timer/3.2,1.);_pose("idle",phase);return
	if state=="prepare":
		velocity=Vector3(0,-.8,0);move_and_slide();phase=.2*minf(timer/PREP,1.);_pose("hop",phase)
		if timer>=PREP:
			state="air";timer=0.;air_time=0.;velocity=direction*HOP_SPEED+Vector3.UP*LAUNCH_V;launches+=1;launch_tick=ticks
		return
	if state=="air":
		air_time+=dt;velocity.y-=9.8*dt;move_and_slide();phase=.2+.6*minf(air_time/EXPECTED_FLIGHT,1.0);_pose("hop",phase)
		if is_on_floor() and air_time>.08:
			landed_collision_count=get_slide_collision_count();contact_landings+=1;land_tick=ticks
			state="recover";timer=0.;phase=.8;_pose("hop",phase);velocity=Vector3.ZERO
		elif air_time>.8:
			state="failed";velocity=Vector3.ZERO
		return
	if state=="recover":
		velocity=Vector3(0,-.8,0);move_and_slide();phase=.8+.2*minf(timer/LAND,1.);_pose("hop",phase)
		if timer>=LAND:state="idle";timer=0.;phase=0.;_pose("idle",0.)
