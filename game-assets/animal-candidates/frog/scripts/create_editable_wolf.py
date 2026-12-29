import bpy,sys,json
from pathlib import Path
src,dst=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=src)
print('OBJECTS', [(o.name,o.type, len(o.data.bones) if o.type=='ARMATURE' else len(o.data.vertices) if o.type=='MESH' else 0) for o in bpy.context.scene.objects]);arm=[o for o in bpy.context.scene.objects if o.type=='ARMATURE' and len(o.data.bones)==25];meshes=[o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.vertices)>500];assert len(arm)==1 and len(meshes)==1
assert len(arm[0].data.bones)==25
for helper in bpy.context.scene.objects:
 if helper.type=='MESH' and helper not in meshes: helper.hide_render=True; helper.hide_set(True)
names=set()
for a in bpy.data.actions:names.add(a.name)
tracks=[]
if arm[0].animation_data:
 for t in arm[0].animation_data.nla_tracks:tracks.append(t.name)
print('EDITABLE_WOLF',json.dumps({'source':src,'rig':arm[0].name,'bones':len(arm[0].data.bones),'vertices':len(meshes[0].data.vertices),'triangles':sum(len(p.vertices)-2 for p in meshes[0].data.polygons),'actions':sorted(names),'nla_tracks':tracks,'max_weights':max(len(v.groups)for v in meshes[0].data.vertices),'textures':[(im.name,list(im.size)) for im in bpy.data.images if im.size[0]>0]}))
assert len(names)>=5 and all(any(k in n.lower() for n in names|set(tracks))for k in ['idle','walk','run','howl','bite'])
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=dst,compress=True)
