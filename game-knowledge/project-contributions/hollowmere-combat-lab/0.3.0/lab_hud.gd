extends Control
## Full viewport HUD. Native touch indices own joystick and actions independently.
signal attack_requested
signal dodge_requested
signal reset_requested
signal motion_requested
signal sound_requested
signal fighter_requested(id:String)
signal begin_requested
signal change_requested
var lab: Node
var _keys: Dictionary={}
var _stick_index: int=-2
var _stick_value:=Vector2.ZERO
var _mouse_drag:=false
var _font:=ThemeDB.fallback_font
const GOLD:=Color(0.82,0.65,0.34)
const INK:=Color(0.05,0.09,0.09,0.94)
const PAPER:=Color(0.94,0.86,0.67)
func _ready()->void:
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
func move_vector()->Vector2:
	var dx:=float(_keys.has(KEY_D) or _keys.has(KEY_RIGHT))-float(_keys.has(KEY_A) or _keys.has(KEY_LEFT))
	var dy:=float(_keys.has(KEY_S) or _keys.has(KEY_DOWN))-float(_keys.has(KEY_W) or _keys.has(KEY_UP))
	var key:=Vector2(dx,dy).limit_length()
	return key if key.length_squared()>0.01 else _stick_value
func _layout()->Dictionary:
	var s:=get_viewport_rect().size
	return {"stick":Vector2(125,s.y-124),"attack":Vector2(s.x-96,s.y-110),"dodge":Vector2(s.x-240,s.y-110),"reset":Rect2(s.x-160,22,138,48),"motion":Rect2(s.x-160,78,138,38),"sound":Rect2(s.x-160,122,138,38),"change":Rect2(s.x-160,166,138,46)}
func _selector_layout()->Dictionary:
	var s:=get_viewport_rect().size
	var width:=minf(414.0,s.x*0.38)
	var panel:=Rect2(22,22,width,s.y-44)
	var rows:Dictionary={}
	var ids:Array=lab.available_fighters()
	var row_height:=minf(89.0,maxf(60.0,(s.y-250.0)/maxi(ids.size(),1)-7.0))
	for i in ids.size():
		rows[ids[i]]=Rect2(panel.position.x+14,104+i*(row_height+8),width-28,row_height)
	return {"panel":panel,"rows":rows,"begin":Rect2(panel.position.x+14,s.y-112,width-28,60)}
func clear_all()->void:
	_keys.clear();_stick_index=-2;_stick_value=Vector2.ZERO;_mouse_drag=false
func _notification(what:int)->void:
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT:clear_all()
func _stick_at(at:Vector2)->void:
	_stick_value=((at-Vector2(_layout().stick))/75.0).limit_length()
	if _stick_value.length()<0.12:_stick_value=Vector2.ZERO
func _press(at:Vector2,index:int)->void:
	if lab.selector_open:
		var selector:=_selector_layout()
		if selector.begin.has_point(at):begin_requested.emit();return
		for id:String in selector.rows:
			if selector.rows[id].has_point(at):fighter_requested.emit(id);return
		return # never forward taps to attack/stick while modal roster is open
	var l:=_layout()
	if l.reset.has_point(at):reset_requested.emit();return
	if l.motion.has_point(at):motion_requested.emit();return
	if l.sound.has_point(at):sound_requested.emit();return
	if l.change.has_point(at):change_requested.emit();return
	if at.distance_to(l.attack)<=64.0:attack_requested.emit();return
	if at.distance_to(l.dodge)<=64.0:dodge_requested.emit();return
	if _stick_index==-2 and at.distance_to(l.stick)<=108.0:
		_stick_index=index;_stick_at(at)
func _release(index:int)->void:
	if index==_stick_index:_stick_index=-2;_stick_value=Vector2.ZERO
func _input(event:InputEvent)->void:
	if event is InputEventKey:
		var key:int=event.physical_keycode if event.physical_keycode!=0 else event.keycode
		if lab.selector_open:
			if event.pressed and not event.echo:
				var ids:Array=lab.available_fighters()
				if ids.is_empty():return
				var active_index:int=ids.find(lab.fighter_id)
				match key:
					KEY_ENTER,KEY_SPACE:begin_requested.emit()
					KEY_UP,KEY_LEFT,KEY_W,KEY_A:fighter_requested.emit(ids[posmod(active_index-1,ids.size())])
					KEY_DOWN,KEY_RIGHT,KEY_S,KEY_D:fighter_requested.emit(ids[posmod(active_index+1,ids.size())])
					KEY_1,KEY_2,KEY_3,KEY_4:
						var index:int=key-KEY_1
						if index<ids.size():fighter_requested.emit(ids[index])
			return
		if key in [KEY_W,KEY_A,KEY_S,KEY_D,KEY_UP,KEY_DOWN,KEY_LEFT,KEY_RIGHT]:
			if event.pressed:_keys[key]=true
			else:_keys.erase(key)
		elif event.pressed and not event.echo:
			match key:
				KEY_SPACE:attack_requested.emit()
				KEY_SHIFT:dodge_requested.emit()
				KEY_R:reset_requested.emit()
				KEY_C:change_requested.emit()
	elif event is InputEventScreenTouch:
		if event.pressed and not event.canceled:_press(event.position,event.index)
		else:_release(event.index)
	elif event is InputEventScreenDrag and event.index==_stick_index:
		_stick_at(event.position)
	elif event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT:
		if event.pressed:_press(event.position,-1)
		else:_release(-1)
	elif event is InputEventMouseMotion and _stick_index==-1:
		_stick_at(event.position)
func _process(_dt:float)->void:queue_redraw()
func _label(at:Vector2,value:String,s:int=20,color:Color=PAPER)->void:
	draw_string(_font,at,value,HORIZONTAL_ALIGNMENT_LEFT,-1,s,color)
func _center(at:Vector2,value:String,s:int=20,color:Color=PAPER)->void:
	var w:=_font.get_string_size(value,HORIZONTAL_ALIGNMENT_LEFT,-1,s).x
	_label(at-Vector2(w*0.5,0),value,s,color)
func _bar(at:Vector2,w:float,hp:int,maximum:int,title:String,color:Color)->void:
	draw_rect(Rect2(at,Vector2(w,30)),INK)
	draw_rect(Rect2(at+Vector2(3,3),Vector2((w-6)*clampf(float(hp)/maxi(maximum,1),0,1),24)),color)
	draw_rect(Rect2(at,Vector2(w,30)),GOLD,false,2)
	_label(at+Vector2(10,22),"%s  %d / %d"%[title,hp,maximum],18,Color.WHITE)
func _button(at:Vector2,title:String,key:String,r:float,ready:bool=true)->void:
	draw_circle(at,r,INK)
	draw_arc(at,r,0,TAU,48,GOLD if ready else Color(0.36,0.33,0.26),4,true)
	_center(at+Vector2(0,7 if key.is_empty() else -1),title,21,PAPER if ready else Color(0.55,0.53,0.49))
	if not key.is_empty():_center(at+Vector2(0,23),key,14)
func _draw()->void:
	if not is_instance_valid(lab):return
	var s:=get_viewport_rect().size
	var l:=_layout()
	var mobile:=OS.has_feature("mobile")
	if lab.selector_open:
		_draw_selector(s,mobile)
		return
	draw_rect(Rect2(18,18,326,102),INK);draw_rect(Rect2(18,18,326,102),GOLD,false,2)
	_label(Vector2(30,43),"HOLLOWMERE • COMBAT LAB",20)
	_bar(Vector2(30,55),300,lab.hero_health.hp,lab.hero_health.max_hp,lab.selected_name(),Color(0.66,0.12,0.10))
	_label(Vector2(30,107),"Combo %d/3 · %s"%[lab.combo_step,lab.action_text],17)
	var enemy_at:=Vector2(s.x*0.5-155,22)
	_bar(enemy_at,310,lab.enemy_health.hp,lab.enemy_health.max_hp,"Skeleton",Color(0.49,0.22,0.13))
	_center(enemy_at+Vector2(155,56),lab.enemy_state_label(),20)
	draw_rect(l.reset,INK);draw_rect(l.reset,GOLD,false,2)
	_center(l.reset.get_center()+Vector2(0,7),"Reset" if mobile else "Reset [R]",20)
	for option:String in ["motion","sound"]:
		var rect:Rect2=l[option];draw_rect(rect,INK);draw_rect(rect,GOLD,false,1.5)
		var text: String=("Motion: Low" if lab.reduced_motion else "Motion: Full") if option=="motion" else ("Sound: On" if lab.sfx.enabled else "Sound: Off")
		_center(rect.get_center()+Vector2(0,5),text,16)
	draw_rect(l.change,INK);draw_rect(l.change,GOLD,false,2)
	_center(l.change.get_center()+Vector2(0,6),"Fighter" if mobile else "Fighter [C]",18)
	if lab.enemy_phase=="windup" and lab.outcome=="active":
		var wind:=Rect2(s.x*0.5-125,85,250,6)
		draw_rect(wind,INK);draw_rect(Rect2(wind.position,Vector2(wind.size.x*clampf(lab.enemy_timer/lab.ENEMY_WINDUP,0,1),wind.size.y)),Color(1.0,0.54,0.32))

	draw_circle(l.stick,85,INK);draw_arc(l.stick,85,0,TAU,48,GOLD,3,true)
	draw_circle(l.stick+move_vector()*47,36,Color(0.45,0.35,0.19,0.88));draw_arc(l.stick+move_vector()*47,36,0,TAU,36,GOLD,2,true)
	_button(l.attack,"ATTACK" if lab.can_attack() else ("QUEUED" if lab.attack_buffer>0 else "RECOVER"),"" if mobile else "Space",62,lab.can_attack())
	_button(l.dodge,"DODGE" if lab.can_dodge() else "%.1fs"%maxf(lab.dodge_cd.remaining,0.0),"" if mobile else "Shift",62,lab.can_dodge())
	_center(Vector2(s.x*0.5,s.y-25),"Evade the warning · strike during recovery" if mobile else "WASD / arrows · evade warning, strike during recovery",17)
	if lab.outcome!="active":
		var rect:=Rect2(s*0.5-Vector2(230,90),Vector2(460,180))
		draw_rect(rect,INK);draw_rect(rect,GOLD,false,3)
		_center(Vector2(s.x*0.5,s.y*0.5-16),"VICTORY" if lab.outcome=="victory" else "DEFEAT",40)
		_center(Vector2(s.x*0.5,s.y*0.5+30),"Reset or choose another fighter",22)

func _draw_selector(s:Vector2,mobile:bool)->void:
	var l:=_selector_layout();var panel:Rect2=l.panel
	draw_rect(panel,INK);draw_rect(panel,GOLD,false,2.5)
	_label(panel.position+Vector2(18,35),"HOLLOWMERE",24)
	_label(panel.position+Vector2(18,64),"CHOOSE YOUR FIGHTER",18,GOLD)
	var index:=0
	for id:String in l.rows:
		var r:Rect2=l.rows[id];var selected:bool=id==lab.fighter_id
		var p:Dictionary=lab.fighter_profile(id)
		draw_rect(r,Color(0.23,0.21,0.15,0.97) if selected else Color(0.10,0.14,0.14,0.96))
		draw_rect(r,GOLD if selected else Color(0.36,0.36,0.30),false,2.5 if selected else 1.0)
		_label(r.position+Vector2(14,27),String(p.name),23,PAPER)
		_label(r.position+Vector2(14,49),String(p.weapon)+" · "+String(p.subtitle),16,Color(0.82,0.79,0.67))
		_label(r.position+Vector2(14,70),"%d HP  •  %d armor  •  %s"%[p.hp,p.armor,("SELECTED" if selected else "Tap to preview")],15,GOLD if selected else PAPER)
		index+=1
	var button:Rect2=l.begin
	draw_rect(button,Color(0.45,0.30,0.12));draw_rect(button,GOLD,false,2.5)
	_center(button.get_center()+Vector2(0,8),"BEGIN DUEL",23,Color.WHITE)
	if not mobile:_center(Vector2(button.get_center().x,s.y-34),"1–4 / arrows · Enter to begin",14)
	# The native model remains visible on the right, posed at true arena scale.
	var p:Dictionary=lab.fighter
	var right_center:float=(panel.end.x+s.x)*0.5
	_center(Vector2(right_center,55),String(p.name).to_upper(),33)
	_center(Vector2(right_center,81),String(p.weapon),20,GOLD)
	# Dark opaque readout is separate from the 3D preview.
	var detail:=Rect2(panel.end.x+22,s.y-142,s.x-panel.end.x-44,111)
	draw_rect(detail,INK);draw_rect(detail,GOLD,false,1.5)
	_center(Vector2(detail.get_center().x,detail.position.y+27),String(p.detail),18)
	_center(Vector2(detail.get_center().x,detail.position.y+53),"HP %d  ·  Armor %d  ·  Reach %.1f"%[p.hp,p.armor,p.reach],17,GOLD)
	_center(Vector2(detail.get_center().x,detail.position.y+80),"Melee %d–%d  ·  Move %.2f  ·  Dodge %.1fs"%[p.damage_min,p.damage_max,p.speed,p.dodge_cd],16)
