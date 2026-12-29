extends SceneTree
const Art=preload("res://art/character_art.gd")
const Roles=["Knight","Rogue","Mage","Barbarian"]
const Clips=["Idle","Walking_A","Running_A","Dodge_Forward","Hit_A","Death_A","1H_Melee_Attack_Chop","1H_Melee_Attack_Slice_Horizontal","Cheer"]
var checks:=0
var failures:=0
func check(ok:bool,message:String):
	checks+=1
	if not ok:
		failures+=1
		push_error(message)
func _initialize():
	call_deferred("run")
func run():
	for role in Roles:
		var model=load("res://assets/characters/%s.glb"%role).instantiate()
		root.add_child(model)
		var art=Art.new()
		art.style(model,"hero" if role=="Knight" else role)
		if role in ["Rogue","Mage"]:
			art.arm(model,"lunger")
		var sk:Skeleton3D=model.find_children("*","Skeleton3D",true,false)[0]
		var ap:AnimationPlayer=model.find_children("*","AnimationPlayer",true,false)[0]
		var bone_count=sk.get_bone_count()
		check(bone_count==41,role+" rig bone count")
		var hand=sk.find_bone("handslot.r")
		check(hand>=0,role+" right handslot")
		var weapon:MeshInstance3D=model.find_child("1H_Axe" if role=="Barbarian" else "1H_Sword",true,false)
		var weapon_attachment=sk.get_node_or_null("HollowmereGear_sword")
		if weapon_attachment:
			weapon=weapon_attachment.get_child(0)
			check(weapon_attachment.bone_idx==hand,role+" sword actual mounting")
		check(weapon!=null,role+" actual sword/axe")
		var prev_weapon={}
		var skins=0
		for mesh in model.find_children("*","MeshInstance3D",true,false):
			if mesh.skin!=null:
				skins+=1
				check(mesh.skeleton!=NodePath(),role+" has skin skeleton path")
		check(skins>=6,role+" skinned meshes")
		var sample_motion={}
		for clip in Clips:
			check(ap.has_animation(clip),role+" clip "+clip)
			if not ap.has_animation(clip): continue
			var length=ap.get_animation(clip).length
			check(length>0.1,role+" motion length "+clip)
			var pos=Vector3.ZERO;var moved=0.;var start:Vector3
			for f in range(17):
				ap.play(clip);ap.seek(length*f/16.,true);ap.pause();sk.force_update_all_bone_transforms()
				await process_frame
				for i in bone_count:
					check(sk.get_bone_global_pose(i).is_finite(),role+" finite "+clip)
				check(weapon.global_transform.is_finite(),role+" finite held gear "+clip)
				var hand_pos=(sk.global_transform*sk.get_bone_global_pose(hand)).origin
				if f==0:
					start=hand_pos
					pos=weapon.global_position-hand_pos
				moved=maxf(moved,hand_pos.distance_to(start))
				check((weapon.global_position-hand_pos).length()<1.5,role+" weapon in hand vicinity")
			sample_motion[clip]={"duration":length,"max_hand_delta":moved}
			if clip in ["Walking_A","Dodge_Forward","1H_Melee_Attack_Chop","1H_Melee_Attack_Slice_Horizontal","Hit_A","Death_A"]:
				check(moved>0.035,role+" actual changed hand pose "+clip)
		print("ROSTER_NATIVE ",JSON.stringify({"role":role,"native_bones":bone_count,"skinned_meshes":skins,"weapon":weapon.name,"hand":hand,"clips":sample_motion}))
		model.queue_free()
		await process_frame
	print("ROSTER_NATIVE_COMPLETE checks=",checks," failures=",failures)
	quit(1 if failures else 0)
