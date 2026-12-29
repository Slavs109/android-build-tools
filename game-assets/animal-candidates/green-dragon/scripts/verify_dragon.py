#!/usr/bin/env python3
"""Quantitative CPU reference evaluation of actual packed GLB vertex skinning.
Samples native retargeted clips at 33 positions incl endpoints. Reports deformation,
loop closure, paw/ground relative geometry; not mobile runtime or foot IK certification.
"""
from pathlib import Path
import sys,json,math
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'animal-wolf-production/authoring-package/scripts'))
from prepare_candidates import read
from revise_canid import arr

def interpolation(j,b,s,t,path):
 times=arr(j,b,s['input']).reshape(-1);v=arr(j,b,s['output']);mode=s.get('interpolation','LINEAR')
 if len(times)==1 or t<=times[0]:return v[0]
 if t>=times[-1]:return v[-1]
 i=np.searchsorted(times,t,side='right')-1
 if mode=='STEP':return v[i]
 assert mode=='LINEAR',mode
 f=(t-times[i])/(times[i+1]-times[i]);
 if path=='rotation':return Slerp([0,1],Rotation.from_quat(v[i:i+2]))([f]).as_quat()[0]
 return v[i]+(v[i+1]-v[i])*f

def frame(j,b,anim,t,P,JO,W):
 tr={i:{'translation':n.get('translation',[0,0,0]),'rotation':n.get('rotation',[0,0,0,1]),'scale':n.get('scale',[1,1,1])} for i,n in enumerate(j['nodes'])};par={k:i for i,n in enumerate(j['nodes']) for k in n.get('children',[])}
 if anim:
  for c in anim['channels']:
   target=c['target'];tr[target['node']][target['path']]=interpolation(j,b,anim['samplers'][c['sampler']],t,target['path'])
 G={}
 def mat(i):
  if i not in G:
   n=tr[i];L=np.eye(4);L[:3,:3]=Rotation.from_quat(n['rotation']).as_matrix()*np.array(n['scale']);L[:3,3]=n['translation'];G[i]=mat(par[i])@L if i in par else L
  return G[i]
 skin=j['skins'][0];inv=arr(j,b,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);trans=np.array([mat(i)@inv[k] for k,i in enumerate(skin['joints'])]);V=np.c_[P,np.ones(len(P))];weighted=np.zeros((len(P),4))
 for k in range(JO.shape[1]):weighted+=np.einsum('nij,nj->ni',trans[JO[:,k]],V)*W[:,k:k+1]
 return weighted[:,:3]

def verify(p):
 j,b=read(p);node=next(n for n in j['nodes'] if 'mesh' in n and n.get('skin',-1)==0);prim=j['meshes'][node['mesh']]['primitives'][0];P=arr(j,b,prim['attributes']['POSITION']);JO=arr(j,b,prim['attributes']['JOINTS_0']);W=arr(j,b,prim['attributes']['WEIGHTS_0']);
 if 'JOINTS_1' in prim['attributes']: JO=np.concatenate([JO,arr(j,b,prim['attributes']['JOINTS_1'])],axis=1);W=np.concatenate([W,arr(j,b,prim['attributes']['WEIGHTS_1'])],axis=1)
 idx=arr(j,b,prim['indices']).reshape(-1,3);e=np.unique(np.sort(np.concatenate([idx[:,[0,1]],idx[:,[1,2]],idx[:,[2,0]]]),axis=1),axis=0);length=np.linalg.norm(P[e[:,0]]-P[e[:,1]],axis=1);ok=length>0.001;e=e[ok];length=length[ok];
 rest=frame(j,b,None,0,P,JO,W);err=float(np.max(np.linalg.norm(rest-P,axis=1)));assert err<.00001,err
 paws={f'{side}-{limb}':(P[:,0]*sign>.045)&((P[:,2]>.35) if limb=='fore' else (P[:,2]<.30))&(P[:,1]<.055) for side,sign in [('l',1),('r',-1)] for limb in ['fore','hind']}
 assert all(a.sum()>20 for a in paws.values())
 R={'file':str(p),'vertex_count':len(P),'checked_edges_gt_1mm':len(e),'rest_max_bind_error_m':err,'clips':{}}
 for a in j['animations']:
  duration=max(float(arr(j,b,s['input']).max()) for s in a['samplers']);snapshots=[];ground=[];stretch_hi=[];stretch_lo=[];p95=[];p99=[];max_edge=[];max_move=[];pawdata={k:[] for k in paws}
  for t in np.linspace(0,duration,49):
   V=frame(j,b,a,float(t),P,JO,W);assert np.all(np.isfinite(V))
   ratio=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1)/length;stretch_hi.append(float(np.mean(ratio>1.5)));stretch_lo.append(float(np.mean(ratio<.65)));p95.append(float(np.quantile(ratio,.95)));p99.append(float(np.quantile(ratio,.99)));max_edge.append(float(np.max(ratio)));ground.append(float(V[:,1].min()));max_move.append(float(np.max(np.linalg.norm(V-P,axis=1))));
   for k,m in paws.items():
    A=V[m];pawdata[k].append({'t':float(t),'sole_y':float(A[:,1].min()),'center':A.mean(0).tolist()})
   snapshots.append(V)
  loop=float(np.max(np.linalg.norm(snapshots[-1]-snapshots[0],axis=1)))
  R['clips'][a['name']]={'duration':duration,'sample_count':49,'max_deformation_m':max(max_move),'min_ground_y_m':min(ground),'max_edge_length_ratio':max(max_edge),'worst_95th_percentile_edge_ratio':max(p95),'worst_99th_percentile_edge_ratio':max(p99),'max_fraction_edges_stretch_gt_50pct':max(stretch_hi),'max_fraction_edges_compression_gt_35pct':max(stretch_lo),'first_last_max_vertex_gap_m':loop,'paws':{k:{'sole_min_y':min(a['sole_y'] for a in l),'sole_max_y':max(a['sole_y'] for a in l),'stance_center_travel_z':float(np.ptp([a['center'][2] for a in l if a['sole_y']<min(z['sole_y'] for z in l)+.02])),'samples':l} for k,l in pawdata.items()}}
 return R
if __name__=='__main__':
 print(json.dumps(verify(Path(sys.argv[1])),indent=2))
