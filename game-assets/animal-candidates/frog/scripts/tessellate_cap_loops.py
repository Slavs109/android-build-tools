"""Blender exact 3D polygon tessellation of extracted independent foot loops."""
import numpy as np,json,sys
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from pathlib import Path
src,dst=sys.argv[sys.argv.index('--')+1:]
z=np.load(src);Q=z['Q']*1e-5;out=[]
for name in sorted(k for k in z.files if k.startswith('cycle')):
 c=z[name];v=[Vector(tuple(x))for x in Q[c]];t=tessellate_polygon([v]);assert len(t)==len(c)-2
 out.append({'cycle':c.tolist(),'triangles':[[int(c[i])for i in x]for x in t]})
Path(dst).write_text(json.dumps(out))
