extends SceneTree
const Actor=preload("res://actor.gd")
var checks:=0
var failures:=0
func _initialize():call_deferred("_run")
func check(b:bool,msg:String):
	checks+=1
	if not b:
		failures+=1
		push_error(msg)
func _run():
	for path in ["res://assets/animal_lookdev/squirrel-high.glb","res://assets/animal_lookdev/squirrel-normal.glb"]:
		var actor:Actor=Actor.new()
		root.add_child(actor)
		actor.setup(path,1.0,.25)
		var model:Node3D=actor.model
		var sk:Skeleton3D=model.find_children("*","Skeleton3D",true,false)[0]
		var ap:AnimationPlayer=model.find_children("*","AnimationPlayer",true,false)[0]
		check(sk.get_bone_count()==29,path+" articulated bones")
		var meshes=model.find_children("*","MeshInstance3D",true,false)
		check(meshes.size()==1,path+" merged skinned mesh")
		var mesh:MeshInstance3D=meshes[0]
		var mats:=mesh.mesh.get_surface_count()
		check(mats==1,path+" one material grouping")
		for clip in ["idle","sniff","alert","tail_flick","startle_hop"]:
			check(ap.has_animation(clip),"clip "+clip)
			var len:=ap.get_animation(clip).length
			check(len>.25,"nonzero clip "+clip)
			ap.play(clip)
			var first:Dictionary={}
			var motion:=0.0
			var min_ground:=INF
			var max_ground:=0.0
			for s in 12:
				ap.seek(len*float(s)/12.0,true)
				sk.force_update_all_bone_transforms()
				for b in sk.get_bone_count():
					var p:=sk.get_bone_global_pose(b)
					check(p.origin.is_finite() and p.basis.is_finite(),"finite pose "+clip)
					if s==0:first[b]=p
					else:
						motion=maxf(motion,p.origin.distance_to(first[b].origin))
						motion=maxf(motion,p.basis.get_rotation_quaternion().angle_to(first[b].basis.get_rotation_quaternion()))
				var bottom:=INF
				for surface in mats:
					var arr:=mesh.mesh.surface_get_arrays(surface)
					var verts:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
					var bone=arr[Mesh.ARRAY_BONES]
					var weight=arr[Mesh.ARRAY_WEIGHTS]
					var n:int=bone.size()/verts.size()
					for j in verts.size():
						var pt:=Vector3.ZERO
						for slot:int in n:
							var bi:int=bone[j*n+slot]
							var w:float=weight[j*n+slot]
							if w<=.0:continue
							var boneid:=mesh.skin.get_bind_bone(bi)
							if boneid<0:boneid=sk.find_bone(mesh.skin.get_bind_name(bi))
							pt+=(sk.get_bone_global_pose(boneid)*(mesh.skin.get_bind_pose(bi)*verts[j]))*w
						bottom=minf(bottom,pt.y)
				min_ground=minf(min_ground,bottom);max_ground=maxf(max_ground,bottom)
			check(motion>.01,"native motion "+clip)
			check(min_ground>-.02,"floor penetration "+clip)
			check((max_ground>.03 and max_ground<.11) if clip=="startle_hop" else max_ground<.015,"airborne hop / grounded resting clips "+clip)
			print(path," ",clip," floor_min=",min_ground," floor_max=",max_ground," motion=",motion)
			ap.stop()
		actor.queue_free()
		await process_frame
	print("SQUIRREL_NATIVE_RECOVERY_TEST checks=",checks," failures=",failures)
	quit(1 if failures else 0)
