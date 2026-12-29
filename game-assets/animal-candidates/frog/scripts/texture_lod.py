#!/usr/bin/env python3
"""Derive compact 1K texture tier from final rigged same-shape review model.
Gamma-aware color resize; linear ORM; renormalized tangent-space normals.
No geometry, skin or motion changes.
"""
from pathlib import Path
import io,json,hashlib,sys
import numpy as np
from PIL import Image
from prepare_candidates import read,write,texture

def main():
 src=Path(sys.argv[1]);dst=Path(sys.argv[2]);j,b=read(src);orig,_=read(src);mat=j['materials'][-1];pbr=mat['pbrMetallicRoughness'];maps=[(pbr,'baseColorTexture','color'),(pbr,'metallicRoughnessTexture','orm'),(mat,'normalTexture','normal')];rep={}
 for parent,key,kind in maps:
  t=parent[key];im=j['images'][j['textures'][t['index']]['source']];view=j['bufferViews'][im['bufferView']];data=b[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']];raw=Image.open(io.BytesIO(data)).convert('RGB');x=np.asarray(raw,dtype=np.float32)/255.;ow,oh=raw.size;size=(min(ow,1024),min(oh,1024))
  if kind=='color':x=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
  if kind=='normal':x=x*2-1
  y=np.stack([np.asarray(Image.fromarray(x[:,:,i],mode='F').resize(size,Image.Resampling.LANCZOS),dtype=np.float32) for i in range(3)],axis=2)
  if kind=='color':y=np.clip(y,0,1);y=np.where(y<=.0031308,y*12.92,1.055*y**(1/2.4)-.055)
  if kind=='normal':y=y/np.maximum(np.linalg.norm(y,axis=2,keepdims=True),1e-9)*.5+.5
  file=dst.with_suffix('.'+kind+'.png');Image.fromarray(np.round(np.clip(y,0,1)*255).astype(np.uint8)).save(file,compress_level=6);new=texture(j,b,file);parent[key]=dict(t,index=new['index']);rep[kind]={'source':list(raw.size),'derived':list(size),'derived_png_sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
 assert j['animations']==orig['animations'] and j['skins']==orig['skins'] and j['meshes']==orig['meshes'];write(dst,j,b);print(json.dumps({'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'derived_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'images':rep,'original_geometry_and_motion_unchanged':True},indent=2))
if __name__=='__main__':main()
