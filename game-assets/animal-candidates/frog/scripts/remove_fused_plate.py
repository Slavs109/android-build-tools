"""Source-specific surgical geometry cleanup. Exact scanned static frog has a
pale platform fused to all four feet. Remove by geometry and exact sampled
albedo, preserve toe pads, skin and belly, remove detached triangle scraps."""
from pathlib import Path
import sys,hashlib,json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
from io import BytesIO
from prepare_candidates import read,write
from revise_canid import arr
from rig_mint_wolf import put
src,dst=map(Path,sys.argv[1:]);j,b=read(src);p=j['meshes'][0]['primitives'][0];P=arr(j,b,p['attributes']['POSITION']);UV=arr(j,b,p['attributes']['TEXCOORD_0']);F=arr(j,b,p['indices']).reshape(-1,3)
im=j['images'][0];v=j['bufferViews'][im['bufferView']];I=np.asarray(Image.open(BytesIO(b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB'))/255
tex=UV[F].mean(1);color=I[np.clip((tex[:,1]*(I.shape[0]-1)).astype(int),0,I.shape[0]-1),np.clip((tex[:,0]*(I.shape[1]-1)).astype(int),0,I.shape[1]-1)]
mask=(P[F][:,:,1].max(1)<-.744)&((color[:,1]-color[:,0])<.125)&(color.mean(1)>.36)
_,iv=np.unique(np.round(P/1e-5).astype('int64'),axis=0,return_inverse=True)
T=iv[F[~mask]];E=np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),axis=1);e=np.unique(E,axis=0);g=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(iv.max()+1,iv.max()+1)).tocsr();n,l=connected_components(g,directed=False);main=int(np.argmax(np.bincount(l[np.unique(T)])))
keep=F[~mask];keep=keep[l[iv[keep[:,0]]]==main]
used=np.unique(keep);remap=np.zeros(len(P),dtype=np.int64);remap[used]=np.arange(len(used));indices=remap[keep].flatten().astype('<u4')
p['indices']=put(j,b,indices.reshape(-1,1),'SCALAR',5125,34963)
for key in ['POSITION','NORMAL','TEXCOORD_0']:
 a=arr(j,b,p['attributes'][key])[used].astype('<f4')
 p['attributes'][key]=put(j,b,a,'VEC3' if key!='TEXCOORD_0' else 'VEC2',5126,34962,bounds=key=='POSITION')
write(dst,j,b)
print(json.dumps({'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'source_triangles':len(F),'removed_platform_faces':int(mask.sum()),'removed_detached_scraps':int(len(F)-mask.sum()-len(keep)),'remaining_triangles':len(keep),'retained_source_vertices':len(used),'filtered_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'note':'Four foot underside holes require actual caps before rigging.'},indent=2))
