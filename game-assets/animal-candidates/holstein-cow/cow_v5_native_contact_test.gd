extends SceneTree
func _initialize():call_deferred("_run")
func _run():
	var checks:=0;var failures:=0
	for tier:String in ["mobile","high"]:
		var m:Node3D=load("res://assets/animal_dairy/cow_v5_"+tier+".glb").instantiate();root.add_child(m)
		var sk:Skeleton3D=m.find_children("*","Skeleton3D",true,false)[0]
		var ap:AnimationPlayer=m.find_children("*","AnimationPlayer",true,false)[0]
		var mesh:MeshInstance3D=m.find_children("*","MeshInstance3D",true,false)[0]
		var arr=mesh.mesh.surface_get_arrays(0)
		var verts:PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
		var bones:PackedInt32Array=arr[Mesh.ARRAY_BONES]
		var weights:PackedFloat32Array=arr[Mesh.ARRAY_WEIGHTS]
		var n:int=bones.size()/verts.size()
		var ids:Array[int]=[]
		for bi in mesh.skin.get_bind_count():
			var b:=mesh.skin.get_bind_bone(bi)
			if b<0:b=sk.find_bone(mesh.skin.get_bind_name(bi))
			ids.append(b)
		for clip in ["graze","drink"]:
			ap.play(clip)
			var ln:=ap.get_animation(clip).length
			var muzzle_min:=INF;var max_hoof_drift:=0.0
			var hoof_ref:Array[Vector3]=[Vector3.ZERO,Vector3.ZERO,Vector3.ZERO,Vector3.ZERO]
			for i in range(41):
				ap.seek(ln*i/40.,true);sk.force_update_all_bone_transforms()
				var mats:Array[Transform3D]=[]
				for k in ids.size():mats.append(sk.get_bone_global_pose(ids[k])*mesh.skin.get_bind_pose(k))
				var muzzle_h:=INF;var muzzle_center:=Vector3.ZERO;var nv:=0;var feet:Array[float]=[INF,INF,INF,INF]
				var hoof_center:Array[Vector3]=[Vector3.ZERO,Vector3.ZERO,Vector3.ZERO,Vector3.ZERO]
				var hoof_count:Array[int]=[0,0,0,0]
				for v in verts.size():
					var src:=verts[v];var mouth:=src.z>.86 and absf(src.x)<.115 and src.y<1.245;var hoof:=src.y<.055
					if not mouth and not hoof:continue
					var pt:=Vector3.ZERO
					for k in n:
						var w:=weights[v*n+k]
						if w>0:pt+=(mats[bones[v*n+k]]*src)*w
					if mouth:
						muzzle_h=minf(muzzle_h,pt.y);muzzle_center+=pt;nv+=1
					if hoof:
						var j:=(0 if src.z>0 else 2)+(0 if src.x>0 else 1)
						feet[j]=minf(feet[j],pt.y);hoof_center[j]+=pt;hoof_count[j]+=1
				muzzle_center/=maxi(nv,1);muzzle_min=minf(muzzle_min,muzzle_h)
				for j in 4:
					hoof_center[j]/=maxi(hoof_count[j],1)
					if i==0:hoof_ref[j]=hoof_center[j]
					var drift:=Vector2(hoof_center[j].x-hoof_ref[j].x,hoof_center[j].z-hoof_ref[j].z).length()
					max_hoof_drift=maxf(max_hoof_drift,drift);checks+=1
					if absf(feet[j])>.026 or drift>.035 or hoof_count[j]==0:failures+=1;print("FAIL hoof ",tier," ",clip," ",i," ",j)
				if i>=12 and i<=28:
					var height:=.355 if clip=="graze" else .430
					var forward:=.537 if clip=="graze" else .575
					checks+=1
					if absf(muzzle_h-height)>.018 or absf(muzzle_center.z-forward)>.035 or absf(muzzle_center.x)>.055 or nv==0:failures+=1;print("FAIL hold ",tier," ",clip," ",i)
			print("NATIVE_CONTACT ",tier," ",clip," muzzle_min=",muzzle_min," max_hoof_drift=",max_hoof_drift)
			ap.stop()
		m.queue_free();await process_frame
	print("COW_V5_NATIVE_CONTACT checks=",checks," failures=",failures)
	quit(1 if failures else 0)
