"""Original technical art adaptation of CC0 skin maps. Preserve visible source scales,
subdue saturated lacquer green into muted olive/forest palette, physically plausible
reptile keratin roughness; no changes to geometry, topology or animations."""
from pathlib import Path
from io import BytesIO
import json, sys, hashlib
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'animal-wolf-production/authoring-package/scripts'))
from prepare_candidates import read,write,texture
from revise_canid import smooth
src,dst=map(Path,sys.argv[1:]);j,b=read(src);o,_=read(src);m=j['materials'][0];p=m['pbrMetallicRoughness']
if not j.get('samplers'):j['samplers']=[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]
def data(t):
 im=j['images'][j['textures'][t['index']]['source']];v=j['bufferViews'][im['bufferView']];return np.asarray(Image.open(BytesIO(b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB'),dtype=np.float32)/255.
def tex(x,name,parent,key):
 f=dst.with_suffix('.'+name+'.png');Image.fromarray(np.round(np.clip(x,0,1)*255).astype(np.uint8)).save(f,compress_level=6);new=texture(j,b,f);parent[key]=dict(parent[key],index=new['index']);return str(f)
c=data(p['baseColorTexture']);r,g,blue=c.transpose(2,0,1)
mask=smooth(.035,.19,g-np.maximum(r,blue));mx=np.max(c,axis=2);lum=.22*r+.70*g+.08*blue
muted=np.stack([.79*r+.16*g+.072,.78*g+.066,.82*blue+.115*g+.033],axis=-1)
neutral=c*.94+.022;out=neutral*(1-mask[:,:,None])+muted*mask[:,:,None]
orange=smooth(.10,.30,r-g)*smooth(.16,.38,r-blue);out=out*(1-.15*orange[:,:,None])+.15*orange[:,:,None]*np.stack([lum*1.05,lum*.85,lum*.68],axis=-1)
color=tex(out,'matte-color',p,'baseColorTexture')
orm=data(p['metallicRoughnessTexture']);orm[:,:,1]=.60+.35*orm[:,:,1];orm[:,:,2]=0.0
rough=tex(orm,'matte-orm',p,'metallicRoughnessTexture')
p['metallicFactor']=0.0;p['roughnessFactor']=1.0
# Existing normal maps and geometry preserved, no painted fake highlights.
assert j['animations']==o['animations'] and j['skins']==o['skins'] and j['meshes']==o['meshes']
write(dst,j,b);print(json.dumps({'src':str(src),'dst':str(dst),'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'color':color,'roughness':rough,'metallic':0,'roughness_range':[.60,.95],'geometry_native_clips_unchanged':True},indent=2))
