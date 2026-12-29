import bpy,sys
from pathlib import Path
src,dst=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for a in bpy.data.actions:a.use_fake_user=True
for img in bpy.data.images:
 if img.source=='FILE' and not img.packed_file:img.pack()
bpy.ops.file.pack_all()
rig=next(x for x in bpy.context.scene.objects if x.type=='ARMATURE')
print('EDITABLE_RIG',len(rig.data.bones),[a.name for a in bpy.data.actions], len(bpy.data.images))
bpy.ops.wm.save_as_mainfile(filepath=dst)
