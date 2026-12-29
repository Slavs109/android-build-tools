import bpy,sys,json
from pathlib import Path
src,dst=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=src)
ob=next(x for x in bpy.context.scene.objects if x.type=='MESH');bpy.context.view_layer.objects.active=ob;bpy.ops.object.select_all(action='DESELECT');ob.select_set(True)
def cnt():return sum(len(p.vertices)-2 for p in ob.data.polygons)
before=cnt();bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.000015);bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
mod=ob.modifiers.new('mobile candidate reduction','DECIMATE');mod.ratio=6500/before; bpy.ops.object.modifier_apply(modifier=mod.name)
for p in ob.data.polygons:p.use_smooth=True
print('DECIMATE',before,cnt(),len(ob.data.vertices))
assert 5000<=cnt()<=6600
bpy.ops.export_scene.gltf(filepath=dst,export_format='GLB',export_animations=False,export_yup=True,export_normals=True,export_materials='EXPORT')
