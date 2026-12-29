extends SceneTree
const Art=preload("res://art/character_art.gd")
const Baseline=preload("res://tests/fixtures/character_art_baseline.gd")
var checks:=0
var failures:=0
func ck(v:bool,why:String)->void:
	checks+=1
	if not v:failures+=1;push_error(why)
func _initialize()->void:_run.call_deferred()
func _mesh_stats(model:Node3D)->Dictionary:
	var nodes:Array= model.find_children("*","MeshInstance3D",true,false)
	var tris:=0;var details:=0;var detail_tris:=0;var skins:=0
	for m:MeshInstance3D in nodes:
		if m.skin!=null:skins+=1
		if m.mesh==null:continue
		for s in m.mesh.get_surface_count():
			var a:=m.mesh.surface_get_arrays(s);var ix:PackedInt32Array=a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX] is PackedInt32Array else PackedInt32Array();var v:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
			var count:=int(ix.size()/3 if not ix.is_empty() else v.size()/3)
			tris+=count
			if String(m.name).begins_with("LabDetail_"):detail_tris+=count
		if String(m.name).begins_with("LabDetail_"):
			details+=1;ck(m.get_parent() is MeshInstance3D,"detail uses exact rigid equipment parent")
			ck(m.transform==Transform3D.IDENTITY,"detail local transform stable")
			ck(m.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,"no extra shadow cost")
			ck(m.mesh.get_surface_count()==1,"one surface per detail")
			ck(m.mesh.get_aabb().size.length()>0.04,"visible actual detail geometry")
			ck(m.mesh.get_aabb().size.is_finite(),"finite detail bounds")
			var p:MeshInstance3D=m.get_parent()
			var parent_bounds:=p.mesh.get_aabb().grow(.035)
			ck(parent_bounds.encloses(m.mesh.get_aabb()),"projected trim inside original equipment tolerance")
	return {"meshes":nodes.size(),"tris":tris,"details":details,"detail_tris":detail_tris,"skins":skins}
func _run()->void:
	for role in ["hero","Skeleton_Warrior"]:
		var file:="Knight" if role=="hero" else "Skeleton_Warrior"
		var prior:Node3D=load("res://assets/characters/"+file+".glb").instantiate();root.add_child(prior);var before:=Baseline.new();before.style(prior,role)
		if role!="hero":before.arm(prior,"lunger")
		var previous:=_mesh_stats(prior);var prior_sk:Skeleton3D=prior.find_children("*","Skeleton3D",true,false)[0];var prior_bones:=prior_sk.get_bone_count();prior.queue_free();await process_frame
		var m:Node3D=load("res://assets/characters/"+file+".glb").instantiate();root.add_child(m)
		var art:=Art.new();art.style(m,role)
		if role!="hero":art.arm(m,"lunger")
		var after:=_mesh_stats(m)
		ck(after.details==(4 if role=="hero" else 2),role+" exact attached trim count")
		ck(after.skins==previous.skins,role+" original skinned surfaces preserved")
		ck(after.detail_tris<1200,role+" low triangle cost")
		var sk:Skeleton3D=m.find_children("*","Skeleton3D",true,false)[0];var anim:AnimationPlayer=m.find_children("*","AnimationPlayer",true,false)[0]
		ck(sk.get_bone_count()==prior_bones and prior_bones==41,role+" exact original native bones")
		for clip in ["Idle","Walking_A","1H_Melee_Attack_Slice_Horizontal","Hit_A","Death_A"]:
			ck(anim.has_animation(clip),role+" actual native animation "+clip)
			if not anim.has_animation(clip):continue
			for f in 9:
				anim.play(clip);anim.seek(anim.get_animation(clip).length*float(f)/8.,true);anim.pause();sk.force_update_all_bone_transforms()
				for n:Node3D in m.find_children("LabDetail_*","MeshInstance3D",true,false):
					ck(n.transform==Transform3D.IDENTITY and n.global_transform.is_finite(),role+" actual mounted detail stable "+clip)
				for i in sk.get_bone_count():ck(sk.get_bone_global_pose(i).is_finite(),role+" original native bone "+clip)
		print("LAB_CHARACTER_ART ",JSON.stringify({"role":role,"before":previous,"after":after,"bones":sk.get_bone_count()}))
		m.queue_free();await process_frame
	print("LAB_CHARACTER_ART_COMPLETE checks=",checks," failures=",failures);quit(1 if failures else 0)
