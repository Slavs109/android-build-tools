"""Create true triangulated closed underside caps in original GLB.
Five independent loops, Blender tessellation; separate internal edge midpoints
and triangle centers avoid duplicate original diagonals. Retained source
geometry and UV unchanged, no plate hiding."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,json,hashlib
import numpy as np
from PIL import Image
from io import BytesIO
from prepare_candidates import read,write
from revise_canid import arr
from rig_mint_wolf import put
src,loops,dst=map(Path,sys.argv[1:]);j,b=read(src);p=j['meshes'][0]['primitives'][0];P=arr(j,b,p['attributes']['POSITION']);N=arr(j,b,p['attributes']['NORMAL']);UV=arr(j,b,p['attributes']['TEXCOORD_0']);F=arr(j,b,p['indices']).reshape(-1,3)
Q,iv=np.unique(np.round(P/1e-5).astype('int64'),axis=0,return_inverse=True);T=iv[F];first=np.full(len(Q),-1,dtype=int)
for i,g in enumerate(iv):
 if first[g]<0:first[g]=i
E=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);cnt=Counter(tuple(sorted(e))for e in E);be={(int(b),int(a))for a,b in E if cnt[tuple(sorted([a,b]))]==1}
im=j['images'][0];v=j['bufferViews'][im['bufferView']];I=np.asarray(Image.open(BytesIO(b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB'))/255
U=UV[F].mean(1);CL=I[np.clip((U[:,1]*(I.shape[0]-1)).astype(int),0,I.shape[0]-1),np.clip((U[:,0]*(I.shape[1]-1)).astype(int),0,I.shape[1]-1)]
C=P[F].mean(1);green=(CL[:,1]-CL[:,0]>.035)&(CL[:,1]-CL[:,2]>.035)&(CL.mean(1)<.5)&(C[:,1]<-.66)
newP=list(P);newN=list(N);newUV=list(UV);newF=list(F);metrics=[]
def add(pos,uv):
 i=len(newP);newP.append(np.asarray(pos,dtype=np.float32));newN.append(np.array([0,-1,0],dtype=np.float32));newUV.append(uv);return i
for z in json.loads(loops.read_text()):
 cyc=z['cycle'];cycle_edges={(a,b)for a,b in zip(cyc,cyc[1:]+cyc[:1])};assert cycle_edges<=be
 tri=[list(t)for t in z['triangles']]
 edgeadj=defaultdict(list)
 for i,t in enumerate(tri):
  for a,b0 in zip(t,t[1:]+t[:1]):edgeadj[tuple(sorted((a,b0)))].append((i,a,b0))
 seen={0:False};todo=[0]
 while todo:
  i=todo.pop();t=tri[i]
  for a,b0 in zip(t,t[1:]+t[:1]):
   for k,c,d in edgeadj[tuple(sorted((a,b0)))]:
    if k==i:continue
    flip=seen[i]^((a,b0)==(c,d))
    if k in seen:assert seen[k]==flip
    else:seen[k]=flip;todo.append(k)
 assert len(seen)==len(tri)
 tri=[list(reversed(t))if seen[i] else t for i,t in enumerate(tri)]
 direction=Counter((a,b)for t in tri for a,b in zip(t,t[1:]+t[:1]));score=sum(direction[e] for e in cycle_edges);reverse=sum(direction[(e[1],e[0])]for e in cycle_edges)
 assert max(score,reverse)==len(cyc),(len(cyc),score,reverse);tri=tri if score>reverse else [list(reversed(t))for t in tri]
 boundary={tuple(sorted(e))for e in cycle_edges};positions={g:P[first[g]] for g in cyc};center=np.mean(list(positions.values()),0)
 cand=np.flatnonzero(green);pick=cand[np.argmin(np.linalg.norm(C[cand]-center,axis=1))];base=U[pick]
 def mapuv(q):return np.clip(base+(np.array([q[0]-center[0],q[2]-center[2]])*.004),0,1)
 vi={g:add(q,mapuv(q)) for g,q in positions.items()};mi={}
 def midpoint(a,b):
  key=tuple(sorted((a,b)))
  if key not in mi:
   p0=(positions[a]+positions[b])*.5;p0[1]-=.0012
   mi[key]=add(p0,mapuv(p0))
  return mi[key]
 for t in tri:
  coords=np.stack([positions[g]for g in t]);cent=coords.mean(0);cent[1]-=.0018
  ci=add(cent,mapuv(cent));ring=[]
  for a,b0 in zip(t,t[1:]+t[:1]):
   ring.append(vi[a]);key=tuple(sorted((a,b0)))
   if key not in boundary:ring.append(midpoint(a,b0))
  newF.extend([[ring[i],ring[(i+1)%len(ring)],ci]for i in range(len(ring))])
 P2=np.array([positions[g]for g in cyc]);polygon_area=.5*abs(np.sum(P2[:,0]*np.roll(P2[:,2],-1)-P2[:,2]*np.roll(P2[:,0],-1)))
 tri_area=0.
 for t in tri:
  a,b0,c=[positions[g][[0,2]]for g in t]
  tri_area+=.5*abs((b0[0]-a[0])*(c[1]-a[1])-(b0[1]-a[1])*(c[0]-a[0]))
 metrics.append({'boundary_edges':len(cyc),'tessellated_triangles':len(tri),'new_internal_cap_midpoints':len(mi),'projected_polygon_area':float(polygon_area),'projected_triangle_area':float(tri_area),'area_ratio':float(tri_area/max(polygon_area,1e-12))})
V=np.asarray(newP,dtype='<f4');K=np.asarray(newF,dtype='<u4');_,iv2=np.unique(np.round(V/1e-5).astype('int64'),axis=0,return_inverse=True);TT=iv2[K];E2=np.concatenate([TT[:,[0,1]],TT[:,[1,2]],TT[:,[2,0]]]);c2=Counter(tuple(sorted(e))for e in E2);nopen=sum(v==1 for v in c2.values());nonm=sum(v>2 for v in c2.values())
assert not nopen and not nonm,(nopen,nonm)
assert not any(a==b for a,b in c2),(nopen,nonm)
p['attributes']['POSITION']=put(j,b,V,'VEC3',5126,34962,bounds=True);p['attributes']['NORMAL']=put(j,b,np.asarray(newN,dtype='<f4'),'VEC3',5126,34962);p['attributes']['TEXCOORD_0']=put(j,b,np.asarray(newUV,dtype='<f4'),'VEC2',5126,34962);p['indices']=put(j,b,K.flatten().reshape(-1,1),'SCALAR',5125,34963)
write(dst,j,b);print(json.dumps({'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'derived_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'original_retained_faces':len(F),'actual_cap_faces':len(K)-len(F),'final_triangles':len(K),'boundary_edges':nopen,'nonmanifold_edges':nonm,'caps':metrics,'source_retained_positions_normals_uvs_unchanged':True},indent=2))
