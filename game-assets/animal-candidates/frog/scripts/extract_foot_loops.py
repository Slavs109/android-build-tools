"""Extract directed geometric boundary loops from exact plate-excised GLB."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,numpy as np
from prepare_candidates import read
from revise_canid import arr
src,dst=map(Path,sys.argv[1:]);j,b=read(src);p=j['meshes'][0]['primitives'][0];P=arr(j,b,p['attributes']['POSITION']);F=arr(j,b,p['indices']).reshape(-1,3)
Q,iv=np.unique(np.round(P/1e-5).astype('int64'),axis=0,return_inverse=True);T=iv[F];E=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);cnt=Counter(tuple(sorted(e)) for e in E);be=[(b,a)for a,b in E if cnt[tuple(sorted([a,b]))]==1];adj=defaultdict(list)
for a,b in be:adj[a].append(b)
cycles=[]
while any(adj.values()):
 start=next(x for x,a in adj.items()if a);seq=[start];cur=start
 while True:
  assert adj[cur];nxt=adj[cur].pop()
  if nxt in seq:
   at=seq.index(nxt);cycles.append(seq[at:]);seq=seq[:at+1]
   if nxt==start:break
  else:seq.append(nxt)
  cur=nxt
assert sum(len(x)for x in cycles)==209
np.savez(dst,P=P,F=F,iv=iv,Q=Q,**{f'cycle{i}':np.array(x)for i,x in enumerate(cycles)})
print('Actual directed loop sizes',list(map(len,cycles)))
