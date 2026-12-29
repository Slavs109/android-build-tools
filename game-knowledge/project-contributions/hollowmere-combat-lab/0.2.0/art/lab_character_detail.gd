extends RefCounted
## Combat Lab visual accents only, projected on the original rigid KayKit
## equipment mesh itself. No character replacement, bone changes, skin or
## hitbox changes. Geometry cached by original mesh and detail profile;
## accessories use one additional surface each, never cast extra shadows.
const BRONZE := Color(0.63,0.45,0.24)
const BRONZE_LIGHT := Color(0.72,0.55,0.31)
const TARNISHED := Color(0.42,0.34,0.24)
const TARNISHED_LIGHT := Color(0.53,0.43,0.31)
const STEEL_GROOVE := Color(0.24,0.30,0.34)
const RUST_GROOVE := Color(0.28,0.25,0.23)
const LEATHER := Color(0.31,0.25,0.19)
const LIFT := 0.010

var _triangles := {}
var _detail_meshes := {}
var _material: StandardMaterial3D
var _build_vertices := 0

## Read actual original indexed triangle geometry. Projection coordinates are
## equipment-local, so the detail follows the same existing head/weapon/cape
## mounted transform and every native animation without new skeleton tracks.
func _get_triangles(mesh: Mesh) -> Array[Vector3]:
	if _triangles.has(mesh):
		return _triangles[mesh]
	var out: Array[Vector3] = []
	for surface in mesh.get_surface_count():
		var arr := mesh.surface_get_arrays(surface)
		var positions: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] is PackedInt32Array else PackedInt32Array()
		if indices.is_empty():
			for v in positions:
				out.append(v)
		else:
			for i in indices:
				out.append(positions[i])
	_triangles[mesh] = out
	return out

func _plane(v: Vector3, axis: int) -> Vector2:
	match axis:
		1: return Vector2(v.x,v.z)
		2: return Vector2(v.x,v.y)
		_: return Vector2(v.y,v.z)

func _surface(mesh: Mesh, axis: int, uv: Vector2, positive: bool) -> Variant:
	var best: float = -INF if positive else INF
	var corners := _get_triangles(mesh)
	for i in range(0,corners.size(),3):
		var a := corners[i]
		var b := corners[i+1]
		var c := corners[i+2]
		var a2 := _plane(a,axis)
		var e := _plane(b,axis)-a2
		var f := _plane(c,axis)-a2
		var q := uv-a2
		var denominator := e.cross(f)
		if absf(denominator)<0.0000001:
			continue
		var beta := q.cross(f)/denominator
		var gamma := e.cross(q)/denominator
		if beta < -0.00001 or gamma < -0.00001 or beta+gamma > 1.00001:
			continue
		var value: float = a[axis]+beta*(b[axis]-a[axis])+gamma*(c[axis]-a[axis])
		best = maxf(best,value) if positive else minf(best,value)
	if is_inf(best):
		return null
	best += LIFT if positive else -LIFT
	match axis:
		1: return Vector3(uv.x,best,uv.y)
		2: return Vector3(uv.x,uv.y,best)
		_: return Vector3(best,uv.x,uv.y)

func _face(st: SurfaceTool, mesh: Mesh, axis: int, positive: bool, uv: Array[Vector2], color: Color) -> void:
	var points: Array[Vector3] = []
	for q in uv:
		var p: Variant = _surface(mesh,axis,q,positive)
		# Never manufacture a hovering trim where the existing mesh ends.
		if p==null:
			return
		points.append(p)
	_build_vertices += 6
	for i in [0,1,2,0,2,3]:
		st.set_color(color)
		st.add_vertex(points[i])

func _rect(st: SurfaceTool, mesh: Mesh, axis:int, positive:bool, a:Vector2, b:Vector2, nx:int, ny:int, color:Color) -> void:
	for ix in nx:
		for iy in ny:
			var lo := Vector2(lerpf(a.x,b.x,float(ix)/nx),lerpf(a.y,b.y,float(iy)/ny))
			var hi := Vector2(lerpf(a.x,b.x,float(ix+1)/nx),lerpf(a.y,b.y,float(iy+1)/ny))
			_face(st,mesh,axis,positive,[lo,Vector2(hi.x,lo.y),hi,Vector2(lo.x,hi.y)],color)

func _strip(st: SurfaceTool, mesh: Mesh, axis:int, positive:bool, a:Vector2,b:Vector2,width:float,segments:int,color:Color) -> void:
	var dir := b-a
	var side := Vector2(-dir.y,dir.x).normalized()*width*0.5
	for i in segments:
		var p := a.lerp(b,float(i)/segments)
		var q := a.lerp(b,float(i+1)/segments)
		_face(st,mesh,axis,positive,[p-side,p+side,q+side,q-side],color)

func _rim(st: SurfaceTool, mesh: Mesh, positive: bool, inner:float,outer:float,color:Color) -> void:
	for i in 24:
		var a := Vector2(sin(float(i)*TAU/24.),cos(float(i)*TAU/24.))
		var b := Vector2(sin(float(i+1)*TAU/24.),cos(float(i+1)*TAU/24.))
		_face(st,mesh,2,positive,[a*outer,b*outer,b*inner,a*inner],color)

func _mesh(mesh:Mesh,profile:String) -> ArrayMesh:
	var key: Array = [mesh,profile]
	if _detail_meshes.has(key):
		return _detail_meshes[key]
	if _material==null:
		_material = StandardMaterial3D.new()
		_material.vertex_color_use_as_albedo = true
		_material.roughness = 0.86
		_material.metallic = 0.08
		_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	_build_vertices=0
	match profile:
		"knight_crown":
			# Wide curved ridge on either side of the original center crest;
			# projected onto measured crown y-surface, not a bigger helmet.
			for side: float in [-1.,1.]:
				var x0 := minf(side*0.16,side*0.26)
				var x1 := maxf(side*0.16,side*0.26)
				_rect(st,mesh,1,true,Vector2(x0,-0.33),Vector2(x1,0.31),2,16,BRONZE)
				var edge := side*0.24
				_rect(st,mesh,1,true,Vector2(edge-0.012,-0.30),Vector2(edge+0.012,0.29),1,15,BRONZE_LIGHT)
			# Matching front brow band, discontinuous at original red plume.
			for side:float in [-1.,1.]:
				_rect(st,mesh,1,true,Vector2(minf(side*0.13,side*0.34),0.34),Vector2(maxf(side*0.13,side*0.34),0.40),7,2,BRONZE)
		"skeleton_crown":
			# Tarnished broken bands on the exact original horned helmet.
			# No new points, horn geometry or luminous armor.
			for side:float in [-1.,1.]:
				var x0:=minf(side*0.17,side*0.25)
				var x1:=maxf(side*0.17,side*0.25)
				_rect(st,mesh,1,true,Vector2(x0,-0.26),Vector2(x1,-0.015),2,7,TARNISHED)
				_rect(st,mesh,1,true,Vector2(x0,0.035),Vector2(x1,0.28),2,7,TARNISHED)
				_rect(st,mesh,1,true,Vector2(minf(side*.15,side*.31),.31),Vector2(maxf(side*.15,side*.31),.36),5,2,TARNISHED_LIGHT)
		"knight_cape":
			# Original cape is a mounted rigid mesh. Gold woven border and
			# short spear sigil follow the actual curved rear surface.
			_rect(st,mesh,2,false,Vector2(-.35,-1.01),Vector2(.35,-.90),14,3,BRONZE)
			_rect(st,mesh,2,false,Vector2(-.35,-.90),Vector2(.35,-.875),14,1,BRONZE_LIGHT)
			for side:float in [-1.,1.]:
				_strip(st,mesh,2,false,Vector2(side*.31,-.90),Vector2(side*.32,-.35),.045,14,BRONZE)
				_strip(st,mesh,2,false,Vector2(side*.13,-.48),Vector2(0.,-.36),.050,6,BRONZE_LIGHT)
			_strip(st,mesh,2,false,Vector2(0.,-.36),Vector2(0.,-.74),.057,10,BRONZE_LIGHT)
		"shield_rear":
			# Strong readable rear rim and leather brace straps; original
			# shield face remains the approved quartered heraldry.
			_rim(st,mesh,false,.31,.39,BRONZE)
			for side:float in [-1.,1.]:
				_strip(st,mesh,2,false,Vector2(side*.18,-.24),Vector2(side*.18,.24),.095,12,LEATHER)
				_strip(st,mesh,2,false,Vector2(side*.18-.024,-.22),Vector2(side*.18-.024,.22),.026,12,BRONZE_LIGHT)
		"knight_blade","skeleton_blade":
			var groove:=STEEL_GROOVE if profile=="knight_blade" else RUST_GROOVE
			var fittings:=BRONZE if profile=="knight_blade" else TARNISHED_LIGHT
			for front:bool in [true,false]:
				# Source blade is ~1.4 units long; groove ends before tip.
				_rect(st,mesh,2,front,Vector2(-.027,.36),Vector2(.027,1.13),2,20,groove)
				_rect(st,mesh,2,front,Vector2(-.16,.22),Vector2(.16,.275),10,2,fittings)
	var result:=ArrayMesh.new()
	if _build_vertices>0:
		st.generate_normals()
		st.set_material(_material)
		result=st.commit()
	_detail_meshes[key]=result
	return result

func _attach(parent: MeshInstance3D, profile: String) -> void:
	if not is_instance_valid(parent) or parent.mesh==null:
		return
	var name_value:="LabDetail_"+profile
	if parent.get_node_or_null(name_value)!=null:
		return
	var detail:=_mesh(parent.mesh,profile)
	if detail.get_surface_count()==0:
		return
	var n:=MeshInstance3D.new()
	n.name=name_value
	n.mesh=detail
	n.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(n)

func hero(model:Node3D) -> void:
	_attach(model.find_child("Knight_Helmet",true,false) as MeshInstance3D,"knight_crown")
	_attach(model.find_child("Knight_Cape",true,false) as MeshInstance3D,"knight_cape")
	_attach(model.find_child("Round_Shield",true,false) as MeshInstance3D,"shield_rear")
	_attach(model.find_child("1H_Sword",true,false) as MeshInstance3D,"knight_blade")

func skeleton(model:Node3D) -> void:
	_attach(model.find_child("Skeleton_Warrior_Helmet",true,false) as MeshInstance3D,"skeleton_crown")

func skeleton_weapon(mesh:MeshInstance3D) -> void:
	_attach(mesh,"skeleton_blade")
