#!/usr/bin/env python3
"""CPU reference of exact packed skinned primitives; original candidate GLBs only."""
import sys, struct, json, hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
def read(p):
 with p.open('rb') as f:f.read(12);n,_=struct.unpack('<II',f.read(8));j=json.loads(f.read(n));f.read(8);b=f.read()
 return j,b
def arr(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];d={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];s=np.dtype(d).itemsize;off=v.get('byteOffset',0)+a.get('byteOffset',0);return np.ndarray((a['count'],k),dtype=d,buffer=b,offset=off,strides=(v.get('byteStride',k*s),s)).copy()
def value(times,v,t,path,mode):
 if len(times)==1 or t<=times[0]:return v[0]
 if t>=times[-1]:return v[-1]
 i=np.searchsorted(times,t,side='right')-1
 if mode=='STEP':return v[i]
 u=(t-times[i])/(times[i+1]-times[i])
 if path=='rotation':return Slerp([0,1],Rotation.from_quat(v[i:i+2]))([u]).as_quat()[0]
 return v[i]*(1-u)+v[i+1]*u
def audit(p, floor=None):
 j,b=read(p);parent={c:i for i,n in enumerate(j['nodes']) for c in n.get('children',[])};skin=j['skins'][0];inv=arr(j,b,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
 primitives=[]
 for node in j['nodes']:
  if node.get('skin')!=0:continue
  for prim in j['meshes'][node['mesh']]['primitives']:
   a=prim['attributes'];pos=arr(j,b,a['POSITION']);jo=arr(j,b,a['JOINTS_0']);w=arr(j,b,a['WEIGHTS_0']);idx=arr(j,b,prim['indices']).reshape(-1,3);e=np.unique(np.sort(np.concatenate([idx[:,[0,1]],idx[:,[1,2]],idx[:,[2,0]]]),axis=1),axis=0);l=np.linalg.norm(pos[e[:,0]]-pos[e[:,1]],axis=1);e=e[l>.001];l=l[l>.001];primitives.append((pos,jo,w,e,l,np.c_[pos,np.ones(len(pos))]))
 def matrix(channels,t):
  tr=[dict(translation=n.get('translation',[0,0,0]),rotation=n.get('rotation',[0,0,0,1]),scale=n.get('scale',[1,1,1])) for n in j['nodes']]
  for node,path,ts,v,mode in channels:tr[node][path]=value(ts,v,t,path,mode)
  cache={}
  def g(i):
   if i not in cache:
    n=tr[i];m=np.eye(4);m[:3,:3]=Rotation.from_quat(n['rotation']).as_matrix()*np.asarray(n['scale']);m[:3,3]=n['translation'];cache[i]=g(parent[i])@m if i in parent else m
   return cache[i]
  return np.asarray([g(i)@inv[k] for k,i in enumerate(skin['joints'])])
 def posed(M,jo,w,v):return sum(np.einsum('nij,nj->ni',M[jo[:,i]],v)*w[:,i:i+1] for i in range(4))[:,:3]
 rest=matrix([],0);bind=max(float(np.max(np.linalg.norm(posed(rest,jo,w,v)-pos,axis=1))) for pos,jo,w,e,l,v in primitives)
 out={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':sum(len(r[0]) for r in primitives),'rest_max_error':bind,'clips':{}}
 for anim in j['animations']:
  channels=[]
  for c in anim['channels']:
   s=anim['samplers'][c['sampler']];assert s.get('interpolation','LINEAR') in ('LINEAR','STEP')
   channels.append((c['target']['node'],c['target']['path'],arr(j,b,s['input']).reshape(-1),arr(j,b,s['output']),s.get('interpolation','LINEAR')))
  dur=max(ts[-1] for _,_,ts,_,_ in channels);maxdiff=0;miny=1e6;ratio95=0;worst=0;over=0;ground=[]
  for t in np.linspace(0,dur,241 if floor else (61 if p.stem in ("fox_revised","trout","sea-turtle","giant-spider") else 13)):
   m=matrix(channels,t);ratios=[];frame_y=1e6
   if floor and anim["name"] in floor:
    g=np.array(floor[anim["name"]]);m[:,1,3]+=np.interp(t,g[:,0],g[:,1])
   for pos,jo,w,e,l,v in primitives:
    a=posed(m,jo,w,v);assert np.isfinite(a).all();maxdiff=max(maxdiff,float(np.linalg.norm(a-pos,axis=1).max()));miny=min(miny,float(a[:,1].min()))
    frame_y=min(frame_y,float(a[:,1].min()))
    ratios.append(np.linalg.norm(a[e[:,0]]-a[e[:,1]],axis=1)/l)
   ground.append([float(t),frame_y]);r=np.concatenate(ratios);ratio95=max(ratio95,float(np.quantile(r,.95)));worst=max(worst,float(r.max()));over=max(over,float(np.mean(r>1.5)))
  out['clips'][anim['name']]={'duration':float(dur),'samples':len(ground),'ground_samples':ground,'max_vertex_displacement':maxdiff,'min_y':miny,'worst_p95_edge_ratio':ratio95,'max_edge_ratio':worst,'max_fraction_over_1_5':over}
 return out
if __name__=='__main__':
 args=sys.argv[1:];floor=None
 if args[0]=='--floor':floor=json.load(open(args[1]));args=args[2:]
 out={str(p):audit(p,floor) for p in map(Path,args)};print(json.dumps(out,indent=2))
