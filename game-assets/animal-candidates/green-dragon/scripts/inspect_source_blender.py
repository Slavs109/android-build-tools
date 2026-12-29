import bpy,numpy as np,sys,os
from mathutils import Vector
p=sys.argv[-2];out=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(p))
for o in bpy.context.scene.objects:
 print(o.name,o.type,tuple(o.dimensions),tuple(o.location))
 if o.type=="MESH":
  v=np.array([list(o.matrix_world @ x.co) for x in o.data.vertices]);e=np.array([list(x.vertices) for x in o.data.edges]);f=np.array([list(x.vertices) for x in o.data.polygons])
  print("bounds",v.min(0),v.max(0),"triangles",len(f),"edges",len(e),"mats",[m.name for m in o.data.materials])
  np.savez(out,verts=v,edges=e,faces=f)
print("done")
