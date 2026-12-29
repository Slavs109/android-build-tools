from pathlib import Path
from collections import Counter
import sys,json
import numpy as np
from prepare_candidates import read
from revise_canid import arr
D=Path(sys.argv[1]);r={}
for tier in ['mobile','close']:
 j,b=read(D/f'frog-{tier}.glb');p=j['meshes'][0]['primitives'][0];P=arr(j,b,p['attributes']['POSITION']);F=arr(j,b,p['indices']).reshape(-1,3);_,iv=np.unique(np.round(P/1e-5).astype('i8'),axis=0,return_inverse=True);T=iv[F];E=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);c=Counter(tuple(sorted(e))for e in E)
 r[tier]={'triangles':len(F),'welded_vertices':int(iv.max()+1),'boundary_edges':int(sum(v==1 for v in c.values())),'nonmanifold_edges':int(sum(v>2 for v in c.values())),'degenerate_welded_edges':int(sum(a==b for a,b in c))}
 assert not any(r[tier][k]for k in ['boundary_edges','nonmanifold_edges','degenerate_welded_edges'])
print(json.dumps(r,indent=2));(D/'final-topology.json').write_text(json.dumps(r,indent=2))
