extends RefCounted
## Authored modular accessories attached to the existing licensed rig. No mesh
## replacement, animation changes, equipment stats, save fields or collision.
var _materials := {}
var _geometry := {}
var _accessory_material: StandardMaterial3D
# Combat Lab-only fitted ornament pass on the original rigid equipment.
var _lab_detail := preload("res://art/lab_character_detail.gd").new()

const BRONZE := Color(0.64,0.44,0.19)
const IVORY := Color(0.81,0.76,0.55)
const WINE := Color(0.41,0.07,0.095)


func _role_color(occupation: String) -> Color:
	match occupation:
		"blacksmith": return Color(0.84,0.50,0.25)
		"priest": return Color(0.64,0.58,0.46)
		"herbalist": return Color(0.38,0.76,0.66)
		"courier": return Color(0.49,0.45,0.38)
		"guard","watchman": return Color(0.42,0.60,0.91)
		"innkeeper","merchant": return Color(0.83,0.60,0.29)
		"miller","farmer","shepherd","woodcutter": return Color(0.53,0.72,0.38)
		_: return Color(0.63,0.64,0.58)


func _paint(mesh: MeshInstance3D, tint: Color, roughness: float, metal: float) -> void:
	for i in mesh.mesh.get_surface_count():
		var source: Material = mesh.mesh.surface_get_material(i)
		if not source is StandardMaterial3D:
			continue
		var key := [source,tint,roughness,metal]
		if not _materials.has(key):
			var copy: StandardMaterial3D = source.duplicate()
			copy.albedo_color *= tint
			copy.roughness = roughness
			copy.metallic = metal
			_materials[key] = copy
		mesh.set_surface_override_material(i,_materials[key])


func _tri(st: SurfaceTool,a: Vector3,b: Vector3,c: Vector3,color: Color) -> void:
	for p: Vector3 in [a,b,c]:
		st.set_color(color)
		st.add_vertex(p)


func _quad(st: SurfaceTool,a: Vector3,b: Vector3,c: Vector3,d: Vector3,color: Color) -> void:
	_tri(st,a,b,c,color)
	_tri(st,a,c,d,color)


## Measured front profile of the original domed Round_Shield (radius -> z).
## Detail hugs this surface instead of hovering on a flat disc in front of it.
static func shield_front(radius: float) -> float:
	if radius <= 0.12:
		return lerpf(0.190,0.170,radius/0.12)
	if radius <= 0.30:
		return lerpf(0.170,0.122,(radius-0.12)/0.18)
	return lerpf(0.122,0.092,clampf((radius-0.30)/0.12,0.0,1.0))


func _on_shield(x: float, y: float) -> Vector3:
	return Vector3(x,y,shield_front(Vector2(x,y).length())+0.009)


func _box(st: SurfaceTool, center: Vector3, half: Vector3, color: Color) -> void:
	for axis in 3:
		for side: float in [-1.0,1.0]:
			var n := Vector3.ZERO
			n[axis] = side*half[axis]
			var u := Vector3.ZERO
			u[(axis+1)%3] = half[(axis+1)%3]
			var v := Vector3.ZERO
			v[(axis+2)%3] = half[(axis+2)%3]
			_quad(st,center+n-u-v,center+n+u-v,center+n+u+v,center+n-u+v,color.lightened(0.10) if axis==1 and side>0 else color)


## Faceted overlapping shoulder plate, two lames and a rolled bronze edge.
func _pauldron(st: SurfaceTool, side: float) -> void:
	for lame in 2:
		var top := Vector3(side*(0.31+0.09*lame),0.27-0.085*lame,0.02)
		var size := 0.215+0.045*lame
		var steel := Color(0.62,0.68,0.73).darkened(0.10*lame)
		for i in 6:
			var a := -PI*0.5+i*PI/6.0
			var b := a+PI/6.0
			var ra := Vector3(side*cos(a)*size,-0.13,sin(a)*size*1.25)
			var rb := Vector3(side*cos(b)*size,-0.13,sin(b)*size*1.25)
			_tri(st,top,top+ra,top+rb,steel.lightened(0.07 if i%2==0 else 0.0))
			_quad(st,top+ra,top+rb,top+rb+Vector3(0,-0.028,0),top+ra+Vector3(0,-0.028,0),BRONZE.lightened(0.12))


## Role gear is fitted in the measured original KayKit chest rest space:
## Rogue torso x[-.385,.488], y[-.596,.275], z[-.327,.372];
## Mage torso x[-.426,.426], y[-.619,.336], z[-.376,.387].
## Keep new pieces above the moving legs and close to the torso.
const LEATHER := Color(0.37,0.27,0.17)
const LEATHER_EDGE := Color(0.56,0.43,0.27)
const OLD_BRASS := Color(0.54,0.43,0.26)
const LINEN := Color(0.70,0.62,0.46)

func _ribbon(st: SurfaceTool,a: Vector3,b: Vector3,width: float,cloth: Color,edge: Color) -> void:
	var tangent := b-a
	var side := Vector3(-tangent.y,tangent.x,0).normalized()*width*0.5
	_quad(st,a-side,a+side,b+side,b-side,cloth)
	# A broad 20% accent follows the strap/stole rather than floating rivets.
	for sign: float in [-1.0,1.0]:
		var outside := side*sign
		var inside := outside*0.70
		var lift := Vector3(0,0,0.004)
		_quad(st,a+outside+lift,a+inside+lift,b+inside+lift,b+outside+lift,edge)

func _pouch(st: SurfaceTool,center: Vector3,half: Vector3,canvas: Color,seal := false) -> void:
	# Chamfered worn leather bag: eight broad faces, top flap and buckle.
	var corners: Array[Vector2] = [
		Vector2(-0.76,-1),Vector2(0.76,-1),Vector2(1,-0.65),Vector2(1,0.64),
		Vector2(0.72,1),Vector2(-0.72,1),Vector2(-1,0.64),Vector2(-1,-0.65)]
	var at := func(i: int,z: float) -> Vector3:
		var v := corners[i%corners.size()]
		return center+Vector3(v.x*half.x,v.y*half.y,z)
	for i in corners.size():
		var a: Vector3 = at.call(i,half.z)
		var b: Vector3 = at.call(i+1,half.z)
		var back_a: Vector3 = at.call(i,-half.z)
		var back_b: Vector3 = at.call(i+1,-half.z)
		_tri(st,center+Vector3(0,0,half.z+0.009),a,b,canvas.darkened(0.11 if i%3==0 else 0.0))
		_quad(st,a,b,back_b,back_a,LEATHER.darkened(0.16 if i in [0,1] else 0.0))
	var z := half.z+0.016
	# Folding flap is wider at the top and closes around the bevel.
	var lip: Array[Vector3] = [
		center+Vector3(-half.x*0.88,half.y*0.82,z),
		center+Vector3(half.x*0.88,half.y*0.82,z),
		center+Vector3(half.x*0.83,half.y*0.17,z+0.014),
		center+Vector3(0,-half.y*0.14,z+0.025),
		center+Vector3(-half.x*0.83,half.y*0.17,z+0.014)]
	for j in range(1,lip.size()-1):
		_tri(st,lip[0],lip[j],lip[j+1],LEATHER_EDGE.darkened(0.10))
	# A single chunky square closure can be seen at phone camera distance.
	_box(st,center+Vector3(0,-half.y*0.10,z+0.018),Vector3(0.052,0.067,0.013),OLD_BRASS)
	_box(st,center+Vector3(0,-half.y*0.10,z+0.035),Vector3(0.025,0.035,0.008),LEATHER)
	if seal:
		# Parchment envelope and its wax seal; no modern zipper or hardware.
		var at_letter := center+Vector3(half.x*0.30,half.y*0.43,z+0.030)
		_quad(st,at_letter+Vector3(-0.06,-0.05,0),at_letter+Vector3(0.065,-0.05,0),at_letter+Vector3(0.065,0.05,0),at_letter+Vector3(-0.06,0.05,0),LINEN)
		_tri(st,at_letter+Vector3(-0.06,0.05,0.003),at_letter+Vector3(0.065,0.05,0.003),at_letter+Vector3(0,-0.015,0.003),LINEN.darkened(0.21))
		_box(st,at_letter+Vector3(0,-0.018,0.011),Vector3(0.027,0.025,0.007),WINE)

func _courier(st: SurfaceTool) -> void:
	# Crossbody leather strap follows the measured convex chest profile.
	var points: Array[Vector3] = [
		Vector3(-0.235,0.20,0.235),Vector3(-0.16,0.10,0.32),
		Vector3(0.02,-0.04,0.355),Vector3(0.23,-0.17,0.39),
		Vector3(0.39,-0.24,0.37)]
	for i in points.size()-1:
		_ribbon(st,points[i],points[i+1],0.105,LEATHER,LEATHER_EDGE)
	# Continue over shoulder so the strap has a real attachment, not a decal.
	_quad(st,Vector3(-0.29,0.225,0.23),Vector3(-0.18,0.225,0.23),Vector3(-0.18,0.267,-0.17),Vector3(-0.29,0.267,-0.17),LEATHER)
	_ribbon(st,Vector3(-0.235,0.25,-0.19),Vector3(0.16,-0.08,-0.36),0.085,LEATHER,LEATHER_EDGE)
	_ribbon(st,Vector3(0.16,-0.08,-0.36),Vector3(0.33,-0.23,-0.22),0.085,LEATHER,LEATHER_EDGE)
	# Messenger satchel is high on the right hip so the original leg clips stay clear.
	_pouch(st,Vector3(0.365,-0.235,0.315),Vector3(0.205,0.185,0.142),Color(0.47,0.35,0.22),true)
	_box(st,Vector3(-0.06,0.028,0.365),Vector3(0.055,0.05,0.014),OLD_BRASS)
	_box(st,Vector3(-0.06,0.028,0.384),Vector3(0.025,0.024,0.009),LEATHER)

func _merchant(st: SurfaceTool) -> void:
	# Broad, lined work apron over the existing tunic; folded lower hem and
	# a separate change pouch. No new tools or arm-held items.
	var cloth := Color(0.52,0.42,0.28)
	var top_l := Vector3(-0.23,0.075,0.34)
	var top_r := Vector3(0.23,0.075,0.34)
	var mid_l := Vector3(-0.255,-0.15,0.375)
	var mid_r := Vector3(0.255,-0.15,0.375)
	var low_l := Vector3(-0.27,-0.385,0.395)
	var low_r := Vector3(0.27,-0.385,0.395)
	_quad(st,top_l,top_r,mid_r,mid_l,cloth.lightened(0.10))
	_quad(st,mid_l,mid_r,low_r,low_l,cloth)
	# Apron split fold and large dull gold hem.
	_quad(st,Vector3(-0.026,0.062,0.35),Vector3(0.027,0.062,0.35),Vector3(0.036,-0.376,0.407),Vector3(-0.030,-0.376,0.407),cloth.darkened(0.26))
	_quad(st,low_l+Vector3(0,0.04,0.012),low_r+Vector3(0,0.04,0.012),low_r+Vector3(0,0,0.012),low_l+Vector3(0,0,0.012),OLD_BRASS)
	_ribbon(st,Vector3(-0.19,0.225,0.27),Vector3(-0.18,0.065,0.35),0.075,LEATHER,LEATHER_EDGE)
	_ribbon(st,Vector3(0.19,0.225,0.27),Vector3(0.18,0.065,0.35),0.075,LEATHER,LEATHER_EDGE)
	_box(st,Vector3(0,-0.095,0.386),Vector3(0.075,0.042,0.013),OLD_BRASS)
	_pouch(st,Vector3(-0.25,-0.225,0.372),Vector3(0.135,0.145,0.092),LEATHER,false)

func _priest(st: SurfaceTool) -> void:
	# Wide muted linen stole over the original robe, shoulders and collar.
	# Large geometric end motifs, not a new face or costume model.
	var cloth := Color(0.66,0.60,0.44)
	var trim := Color(0.42,0.32,0.18)
	for sign: float in [-1.0,1.0]:
		var upper := Vector3(sign*0.235,0.24,0.22)
		var middle := Vector3(sign*0.18,0.085,0.34)
		var lower := Vector3(sign*0.19,-0.36,0.405)
		_ribbon(st,upper,middle,0.155,cloth,trim)
		_ribbon(st,middle,lower,0.155,cloth,trim)
		# Square end tassel and bold diamond motif make the garment
		# readable from actual gameplay distance.
		var motif := lower+Vector3(0,0.09,0.014)
		_quad(st,motif+Vector3(0,0.065,0),motif+Vector3(0.048,0,0),motif+Vector3(0,-0.060,0),motif+Vector3(-0.048,0,0),trim)
		_quad(st,lower+Vector3(-0.08,0.028,0.008),lower+Vector3(0.08,0.028,0.008),lower+Vector3(0.08,-0.015,0.008),lower+Vector3(-0.08,-0.015,0.008),OLD_BRASS)
		# Continuous shoulder fabric round the collar; avoids the old
		# visible detached badge and preserves the original head/hat.
		_quad(st,upper+Vector3(-0.075,0,0),upper+Vector3(0.075,0,0),Vector3(sign*0.235+0.075,0.285,-0.20),Vector3(sign*0.235-0.075,0.285,-0.20),cloth)
	_quad(st,Vector3(-0.16,0.18,0.31),Vector3(0.16,0.18,0.31),Vector3(0.12,0.12,0.344),Vector3(-0.12,0.12,0.344),OLD_BRASS)


func _mesh(kind: String, color: Color) -> ArrayMesh:
	var key := [kind,color]
	if _geometry.has(key):
		return _geometry[key]
	if _accessory_material == null:
		_accessory_material = StandardMaterial3D.new()
		_accessory_material.vertex_color_use_as_albedo = true
		_accessory_material.roughness = 0.76
		_accessory_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	match kind:
		"plume":
			# Existing Knight helmet is attached to head and extends ~1.23
			# units above its rest origin. New crest nests into the crown.
			# The swept solid plume follows the original head animation.
			for side: float in [-1.0,1.0]:
				var x := side*0.078
				_quad(st,Vector3(x,1.02,0.22),Vector3(x,1.17,0.16),Vector3(x,1.17,-0.29),Vector3(x,1.02,-0.36),BRONZE)
				var outline: Array[Vector3] = [Vector3(x,1.15,0.17),Vector3(x,1.36,0.08),Vector3(x,1.48,-0.10),Vector3(x,1.35,-0.27),Vector3(x,1.39,-0.39),Vector3(x,1.20,-0.53),Vector3(x,1.12,-0.28)]
				for i in range(1,outline.size()-1):
					_tri(st,outline[0],outline[i],outline[i+1],color.lightened(0.08 if side>0 else 0.0))
			# Faceted crest holder: a riveted bronze saddle seats the plume on the crown.
			for z: float in [0.12,-0.10,-0.30]:
				_box(st,Vector3(0,1.05,z),Vector3(0.105,0.030,0.028),BRONZE.lightened(0.12))
			for p: Array in [[Vector2(0.17,1.15),Vector2(0.08,1.36)],[Vector2(0.08,1.36),Vector2(-0.10,1.48)],[Vector2(-0.10,1.48),Vector2(-0.27,1.35)],[Vector2(-0.27,1.35),Vector2(-0.39,1.39)],[Vector2(-0.39,1.39),Vector2(-0.53,1.20)]]:
				_quad(st,Vector3(-0.078,p[0].y,p[0].x),Vector3(0.078,p[0].y,p[0].x),Vector3(0.078,p[1].y,p[1].x),Vector3(-0.078,p[1].y,p[1].x),color.darkened(0.22))
		"shield":
			# Rim band, quartered field, rivets and boss all follow the dome.
			for i in 16:
				var a := i*TAU/16.0
				var b := (i+1)*TAU/16.0
				var va := Vector2(sin(a),cos(a))
				var vb := Vector2(sin(b),cos(b))
				_quad(st,_on_shield(va.x*0.30,va.y*0.30),_on_shield(vb.x*0.30,vb.y*0.30),_on_shield(vb.x*0.255,vb.y*0.255),_on_shield(va.x*0.255,va.y*0.255),BRONZE)
				var field := WINE if i/4%2==0 else Color(0.19,0.27,0.35)
				_quad(st,_on_shield(va.x*0.245,va.y*0.245),_on_shield(vb.x*0.245,vb.y*0.245),_on_shield(vb.x*0.12,vb.y*0.12),_on_shield(va.x*0.12,va.y*0.12),field)
				if i%2==0:
					var rivet := _on_shield(va.x*0.345,va.y*0.345)
					_box(st,rivet,Vector3(0.016,0.016,0.012),BRONZE.lightened(0.18))
			for i in 8:
				var a := i*TAU/8.0
				var b := (i+1)*TAU/8.0
				var tip := Vector3(0,0,0.235)
				_tri(st,tip,_on_shield(sin(a)*0.115,cos(a)*0.115),_on_shield(sin(b)*0.115,cos(b)*0.115),IVORY if i%2==0 else BRONZE)
		"clasp":
			# Collar yoke, two cloak clasps and a chain across the breastplate.
			# Broad bronze-edged cuirass seam follows the same fitted chest
			# coordinate space, inside the original shoulder silhouette.
			for side: float in [-1.0,1.0]:
				_quad(st,Vector3(0,0.16,0.340),Vector3(side*0.22,0.21,0.290),Vector3(side*0.22,0.15,0.310),Vector3(0,0.10,0.352),BRONZE.darkened(0.08))
				_quad(st,Vector3(0,0.10,0.355),Vector3(side*0.18,0.14,0.324),Vector3(side*0.17,0.10,0.335),Vector3(0,0.06,0.366),Color(0.60,0.64,0.62))
			for side: float in [-1.0,1.0]:
				var disc := Vector3(side*0.185,0.155,0.315)
				for i in 6:
					var a := i*TAU/6.0
					var b := (i+1)*TAU/6.0
					_tri(st,disc+Vector3(0,0,0.026),disc+Vector3(sin(a),cos(a),0)*0.052,disc+Vector3(sin(b),cos(b),0)*0.052,BRONZE.lightened(0.10 if i%2==0 else 0.0))
			for i in 5:
				var t := (i+0.5)/5.0
				_box(st,Vector3(lerpf(-0.15,0.15,t),0.135-0.055*sin(t*PI),0.335),Vector3(0.022,0.010,0.008),BRONZE.lightened(0.15))
		"armor":
			# Purchased armor: pauldrons, breastplate ridge and riveted gorget.
			for side: float in [-1.0,1.0]:
				_pauldron(st,side)
				_quad(st,Vector3(0,0.10,0.385),Vector3(side*0.20,0.08,0.335),Vector3(side*0.17,-0.15,0.365),Vector3(0,-0.22,0.405),Color(0.60,0.66,0.72).darkened(0.08 if side<0 else 0.0))
				_quad(st,Vector3(0,0.125,0.388),Vector3(side*0.215,0.10,0.335),Vector3(side*0.20,0.075,0.340),Vector3(0,0.095,0.392),BRONZE.lightened(0.14))
				_quad(st,Vector3(0,-0.22,0.408),Vector3(side*0.17,-0.15,0.368),Vector3(side*0.17,-0.175,0.366),Vector3(0,-0.25,0.404),BRONZE.lightened(0.14))
			_box(st,Vector3(0,-0.05,0.405),Vector3(0.012,0.14,0.012),BRONZE.lightened(0.20))
		"tempered":
			# Etched fuller, bright edges and a gem in the crossguard. The blade
			# silhouette and grip are the original sword's.
			for side: float in [-1.0,1.0]:
				var z := side*0.060
				_quad(st,Vector3(-0.034,0.36,z),Vector3(0.034,0.36,z),Vector3(0.026,1.16,z),Vector3(-0.026,1.16,z),color)
				for x: float in [-1.0,1.0]:
					_quad(st,Vector3(x*0.150,0.40,z*0.35),Vector3(x*0.185,0.42,0),Vector3(x*0.185,1.18,0),Vector3(x*0.150,1.16,z*0.35),Color(0.93,0.96,1.0))
				_tri(st,Vector3(0,0.31,z*1.35),Vector3(-0.060,0.25,z*1.25),Vector3(0.060,0.25,z*1.25),WINE.lightened(0.30))
				_tri(st,Vector3(0,0.19,z*1.35),Vector3(-0.060,0.25,z*1.25),Vector3(0.060,0.25,z*1.25),WINE.lightened(0.18))
		"crown":
			# Tarnished gold circlet with seven points around the war helm.
			for i in 14:
				var a := i*TAU/14.0
				var b := (i+1)*TAU/14.0
				var va := Vector3(sin(a),0,cos(a))*0.60
				var vb := Vector3(sin(b),0,cos(b))*0.60
				var tone := color.lightened(0.10 if i%2==0 else 0.0)
				_quad(st,va+Vector3(0,0.80,0),vb+Vector3(0,0.80,0),vb*1.03+Vector3(0,1.00,0),va*1.03+Vector3(0,1.00,0),tone)
				if i%2==0:
					_tri(st,va*1.03+Vector3(0,1.00,0),vb*1.03+Vector3(0,1.00,0),(va+vb)*0.55+Vector3(0,1.42 if i==0 else 1.30,0),tone.lightened(0.12))
				else:
					_box(st,(va+vb)*0.525+Vector3(0,0.90,0),Vector3(0.045,0.045,0.045),Color(0.30,0.85,0.78))
		"courier_satchel":
			_courier(st)
		"market_apron":
			_merchant(st)
		"priest_stole":
			_priest(st)
		"guild","warrior":
			# Compact chest-bone mounted badge above original torso, not
			# cloth or limbs. Dark edges, colored shield, small gold crest.
			var center := Vector3(0,-0.09,0.408)
			var scale := 1.0 if kind=="guild" else 1.35
			var p := [Vector3(-0.14,0.10,0),Vector3(0.14,0.10,0),Vector3(0.125,-0.05,0),Vector3(0,-0.17,0),Vector3(-0.125,-0.05,0)]
			for i in p.size():
				_tri(st,center+Vector3(0,0,-0.012),center+p[i]*scale,center+p[(i+1)%p.size()]*scale,BRONZE.darkened(0.31))
				_tri(st,center+Vector3(0,0,0.008),center+p[i]*scale*0.78,center+p[(i+1)%p.size()]*scale*0.78,color)
			_tri(st,center+Vector3(0,0.075,0.014),center+Vector3(-0.045,-0.025,0.014),center+Vector3(0.045,-0.025,0.014),IVORY)
			if kind=="guild":
				# Stitched strap and paired cloak clasps in the trade's own color.
				for side: float in [-1.0,1.0]:
					_box(st,Vector3(side*0.185,0.155,0.325),Vector3(0.036,0.036,0.018),BRONZE)
					_box(st,Vector3(side*0.185,0.155,0.345),Vector3(0.018,0.018,0.008),color.lightened(0.15))
			if kind=="warrior":
				# Two broken-metal collar spurs distinguish the elite.
				for side: float in [-1.0,1.0]:
					_quad(st,Vector3(side*0.14,0.17,0.30),Vector3(side*0.23,0.20,0.25),Vector3(side*0.25,0.11,0.29),Vector3(side*0.17,0.08,0.33),Color(0.31,0.29,0.23))
					_box(st,Vector3(side*0.19,0.12,0.335),Vector3(0.028,0.028,0.014),BRONZE.darkened(0.24))
				for side: float in [-1.0,1.0]:
					_tri(st,Vector3(side*0.22,0.03,0.31),Vector3(side*0.43,0.14,0.29),Vector3(side*0.31,-0.09,0.33),Color(0.35,0.39,0.37))
					_tri(st,Vector3(side*0.22,0.03,0.31),Vector3(side*0.31,-0.09,0.33),Vector3(side*0.29,0.01,0.20),Color(0.18,0.23,0.22))
	st.generate_normals()
	st.set_material(_accessory_material)
	var mesh := st.commit()
	_geometry[key] = mesh
	return mesh


func _add(parent: Node3D, kind: String, color: Color) -> void:
	var instance := MeshInstance3D.new()
	instance.name = "HollowmereArt_"+kind
	instance.mesh = _mesh(kind,color)
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(instance)


func _chest(model: Node3D, kind: String, color: Color, label := "HollowmereChestArt") -> void:
	var rigs := model.find_children("*","Skeleton3D",true,false)
	if rigs.is_empty():
		return
	var rig := rigs[0] as Skeleton3D
	var index := rig.find_bone("chest")
	if index < 0:
		return
	var attachment := BoneAttachment3D.new()
	attachment.name = label
	rig.add_child(attachment)
	attachment.bone_idx = index
	_add(attachment,kind,color)


func style(model: Node3D, role: String, occupation := "") -> void:
	var guild := _role_color(occupation)
	var hero := role=="hero"
	var undead := role in ["Skeleton_Minion","Skeleton_Warrior"]
	for mesh: MeshInstance3D in model.find_children("*","MeshInstance3D",true,false):
		var part := str(mesh.name).to_lower()
		if hero:
			if part.contains("cape"):
				_paint(mesh,Color(0.56,0.23,0.20),0.94,0.0)
			elif part.contains("helmet"):
				# Muted old steel with separate bronze crest trims, rather
				# than turning the entire original helm into a gold shell.
				_paint(mesh,Color(0.86,0.84,0.76),0.72,0.21)
			elif part.contains("shield"):
				_paint(mesh,Color(0.82,0.73,0.58),0.82,0.10)
			elif part.contains("sword"):
				_paint(mesh,Color(0.82,0.85,0.86),0.58,0.20)
			elif not part.contains("head"):
				_paint(mesh,Color(0.82,0.85,0.82),0.72,0.15)
		elif undead:
			if part.contains("eyes"):
				var key := "eyes:"+role
				if not _materials.has(key):
					var eyes := StandardMaterial3D.new()
					eyes.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
					eyes.albedo_color = Color(0.94,0.22,0.14) if role=="Skeleton_Warrior" else Color(0.30,0.83,0.71)
					_materials[key] = eyes
				mesh.material_override = _materials[key]
			elif part.contains("helmet"):
				_paint(mesh,Color(0.62,0.62,0.59) if role=="Skeleton_Warrior" else Color(0.38,0.48,0.41),0.90,0.08)
			elif part.contains("cloak"):
				_paint(mesh,Color(0.47,0.36,0.34),0.96,0.0)
			elif part.contains("head") or part.contains("jaw"):
				# The source exposed skull and jaw remain unchanged mesh;
				# lighter matte bone makes the face read against aged iron.
				_paint(mesh,Color(0.86,0.84,0.80),0.94,0.0)
			else:
				_paint(mesh,Color(0.81,0.79,0.69),0.92,0.0)
		elif occupation=="courier" and part=="rogue_body":
			_paint(mesh,Color(0.62,0.72,0.60),0.96,0.0)
		elif occupation=="merchant" and part=="rogue_body":
			_paint(mesh,Color(0.82,0.69,0.49),0.96,0.0)
		elif occupation=="priest" and part=="mage_body":
			_paint(mesh,Color(0.76,0.68,0.57),0.96,0.0)
		elif part.contains("cape") or part.contains("outfit") or part.contains("hat"):
			_paint(mesh,guild,0.94,0.0)
	if hero:
		var helmet := model.find_child("Knight_Helmet",true,false) as MeshInstance3D
		var shield := model.find_child("Round_Shield",true,false) as MeshInstance3D
		if helmet and helmet.get_parent() is Node3D:
			_add(helmet.get_parent(),"plume",WINE)
		if shield:
			_add(shield,"shield",BRONZE)
		_chest(model,"clasp",BRONZE)
		_lab_detail.hero(model)
	elif role=="Skeleton_Warrior":
		_chest(model,"warrior",WINE)
		_lab_detail.skeleton(model)
	elif not undead:
		var kit := "guild"
		if occupation=="courier" and role=="Rogue":
			kit = "courier_satchel"
		elif occupation=="merchant" and role=="Rogue":
			kit = "market_apron"
		elif occupation=="priest" and role=="Mage":
			kit = "priest_stole"
		_chest(model,kit,guild)


const TEMPERED_GLOW := Color(0.36,0.72,0.95)
const GEAR_SOURCES := {"axe":["Barbarian","1H_Axe"],"sword":["Knight","1H_Sword"],"shield":["Knight","Round_Shield"],"cape":["Barbarian","Barbarian_Cape"]}
var _gear := {}


## Purchased upgrades appear on the hero at once. Safe to call repeatedly.
func equip(model: Node3D, tempered: bool, armored: bool) -> void:
	var sword := model.find_child("1H_Sword",true,false) as MeshInstance3D
	if sword:
		_toggle(sword,"tempered",TEMPERED_GLOW,tempered)
	var rigs := model.find_children("*","Skeleton3D",true,false)
	if rigs.is_empty():
		return
	var existing := rigs[0].get_node_or_null("HollowmereArmorArt")
	if armored and existing == null:
		_chest(model,"armor",BRONZE,"HollowmereArmorArt")
	elif not armored and existing != null:
		existing.queue_free()
	# Polished, gilded helmet: the part of the hero seen most from above.
	var helmet := model.find_child("Knight_Helmet",true,false) as MeshInstance3D
	if helmet:
		_paint(helmet,Color(1.0,0.72,0.34) if armored else Color(0.90,0.78,0.55),0.50 if armored else 0.63,0.30 if armored else 0.20)


func _toggle(parent: Node3D, kind: String, color: Color, wanted: bool) -> void:
	var existing := parent.get_node_or_null("HollowmereArt_"+kind)
	if wanted and existing == null:
		_add(parent,kind,color)
	elif not wanted and existing != null:
		existing.queue_free()


## Skeletons carry worn copies of the game's own weapons, so the silhouette
## says which attack to expect. Original rigs, skulls and sizes are unchanged.
func arm(model: Node3D, style: String) -> void:
	match style:
		"captain","warrior": _hold(model,"handslot.r","axe",Color(0.50,0.44,0.40))
		"lunger": _hold(model,"handslot.r","sword",Color(0.70,0.65,0.56))
		"guard":
			_hold(model,"handslot.r","axe",Color(0.46,0.42,0.38))
			_hold(model,"handslot.l","shield",Color(0.42,0.38,0.34))


## The Barrow King keeps the original warrior rig and helm, and adds a crown,
## a burial cloak, cold eyes and a gilded axe.
func crown(model: Node3D) -> void:
	var helmet := model.find_child("Skeleton_Warrior_Helmet",true,false) as MeshInstance3D
	if helmet:
		_paint(helmet,Color(0.42,0.44,0.50),0.62,0.35)
		_add(helmet.get_parent(),"crown",Color(0.86,0.62,0.22))
	var eyes := model.find_child("Skeleton_Warrior_Eyes",true,false) as MeshInstance3D
	if eyes:
		var glow := StandardMaterial3D.new()
		glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		glow.albedo_color = Color(0.35,1.0,0.90)
		eyes.material_override = glow
	_hold(model,"handslot.r","axe",Color(0.95,0.72,0.36))
	_hold(model,"chest","cape",Color(0.34,0.30,0.52))


func _hold(model: Node3D, bone: String, kind: String, tint: Color) -> void:
	var rig := model.find_children("*","Skeleton3D",true,false)[0] as Skeleton3D
	var index := rig.find_bone(bone)
	if index < 0:
		return
	if not _gear.has(kind):
		var source: Array = GEAR_SOURCES[kind]
		var scene := (load("res://assets/characters/%s.glb" % source[0]) as PackedScene).instantiate()
		var part := scene.find_child(source[1],true,false) as MeshInstance3D
		_gear[kind] = {"mesh":part.mesh,"at":part.transform}
		scene.free()
	var attachment := BoneAttachment3D.new()
	attachment.name = "HollowmereGear_"+kind
	rig.add_child(attachment)
	attachment.bone_idx = index
	var held := MeshInstance3D.new()
	held.mesh = _gear[kind].mesh
	held.transform = _gear[kind].at
	held.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	attachment.add_child(held)
	_paint(held,tint,0.86,0.08)
	if kind=="sword":
		_lab_detail.skeleton_weapon(held)
