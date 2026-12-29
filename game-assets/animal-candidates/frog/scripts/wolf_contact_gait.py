#!/usr/bin/env python3
"""Author actual target-fitted canine skeleton animation with analytical planted-paw IK.
No donor gait angle copying: foot trajectories defined in metres, world-space
wrist/ankle targets, adjacent limb groups and exact bone lengths. Offline baked
quaternions in native glTF clips, compatible with the existing AnimationPlayer.
"""
from pathlib import Path
import json,sys,hashlib,math
import numpy as np
from scipy.spatial.transform import Rotation
from prepare_candidates import read,write
from revise_canid import arr,smooth
from rig_mint_wolf import put,globals_,landmarks,ends
TAU=2*np.pi

def norm(x):return np.linalg.norm(x)
def unit(x):return x/max(norm(x),1e-12)
def align(a,b):
 a=unit(a);b=unit(b);cross=np.cross(a,b);s=norm(cross);c=np.clip(a@b,-1,1)
 if s<1e-10:
  if c>0:return np.eye(3)
  axis=unit(np.cross(a,np.array([1.,0,0]) if abs(a[0])<.9 else np.array([0.,0,1.])))
  return Rotation.from_rotvec(axis*np.pi).as_matrix()
 return Rotation.from_rotvec(unit(cross)*np.arctan2(s,c)).as_matrix()
def rx(a):return Rotation.from_rotvec(np.array([a,0,0])).as_matrix()
def ry(a):return Rotation.from_rotvec(np.array([0,a,0])).as_matrix()
def rz(a):return Rotation.from_rotvec(np.array([0,0,a])).as_matrix()

def two_bone(A,target,l1,l2,bend):
 delta=target-A;d=norm(delta);direction=unit(delta);d2=np.clip(d,abs(l1-l2)+.0001,l1+l2-.0001);E=A+direction*d2;mid=(l1*l1-l2*l2+d2*d2)/(2*d2);h=np.sqrt(max(0,l1*l1-mid*mid));perp=bend-direction*(bend@direction)
 if norm(perp)<1e-5:perp=np.cross(direction,[1,0,0])
 K=A+direction*mid+unit(perp)*h
 return K,E,float(norm(E-target))

def gait_target(p,stance,distance,lift):
 # Feet move backward at exactly actor ground speed in stance. Continuous
 # swing movement follows smooth foot-lift and ease-in/out return path.
 travel=distance*stance
 if p<stance:
  return .5*travel-distance*p,0.0,True,0.0
 q=(p-stance)/(1-stance)
 # Cubic Hermite position with matching tangent at touchdown/toe-off.
 h00=2*q**3-3*q**2+1;h10=q**3-2*q**2+q;h01=-2*q**3+3*q**2;h11=q**3-q**2
 tangent=-distance*(1-stance);z=h00*(-travel/2)+h10*tangent+h01*(travel/2)+h11*tangent
 y=lift*np.sin(np.pi*q)**1.6
 return float(z),float(y),False,float(q)

def solve(j,P,node,kind,t,length):
 rest,par=globals_(j);skin=j['skins'][0];joints=skin['joints'];idx={j['nodes'][i]['name']:i for i in joints};rot={i:Rotation.from_quat(j['nodes'][i].get('rotation',[0,0,0,1])).as_matrix() for i in joints};Rrest={i:rest[i][:3,:3] for i in joints}
 localpos={i:np.array(j['nodes'][i].get('translation',[0,0,0]),dtype=float)for i in joints};root=idx['root'];phase=(t/length)%1.0 if kind in ['walk','run','idle'] else np.clip(t/length,0,1)
 # Target amplitudes chosen after checking fitted limb reach. Runtime matches
 # cycle playback to measured metres/cycle, so stance velocity stays planted.
 params={'walk':(.44,.62,.075), 'run':(.64,.42,.115)}
 if kind=='walk':
  distance,stance,lift=params[kind];drop=-.047+.006*np.cos(TAU*2*phase);roll=.012*np.sin(TAU*phase);pitch=.010*np.sin(TAU*2*phase)
 elif kind=='run':
  distance,stance,lift=params[kind];drop=-.043+.012*np.cos(TAU*2*phase);roll=.009*np.sin(TAU*phase);pitch=.019*np.sin(TAU*2*phase)
 elif kind=='idle':
  drop=-.006*(1-np.cos(TAU*phase));roll=.003*np.sin(TAU*phase);pitch=.004*np.sin(TAU*phase)
 elif kind=='howl':
  env=np.sin(np.pi*phase)**1.6;drop=-.010*env;roll=0.;pitch=-.006*env
 else:
  env=np.sin(np.pi*phase)**2;drop=-.018*env;roll=0.;pitch=.014*env
 delta={'root':rx(pitch)@rz(roll),'spine_01':rx(.005*np.sin(TAU*phase) if kind in ['walk','run','idle'] else 0),'spine_02':rx(.005*np.sin(TAU*phase+.35) if kind in ['walk','run','idle'] else 0)}
 # World-axis modest neck/head/tail articulation, no cartoon exaggeration.
 if kind=='walk' or kind=='run':
  n=.025 if kind=='walk' else .035
  delta.update({'neck':rx(n*np.sin(TAU*phase+.2)),'head':rx(-n*.72*np.sin(TAU*phase+.2)),'tail_1':ry(.055*np.sin(TAU*phase)),'tail_2':ry(.075*np.sin(TAU*phase-.55)),'tail_3':ry(.065*np.sin(TAU*phase-1.0)),'ear_l':ry(.012*np.sin(TAU*phase+.3)),'ear_r':ry(-.010*np.sin(TAU*phase+.7))})
 elif kind=='idle':
  delta.update({'neck':ry(.035*np.sin(TAU*phase)),'head':ry(.022*np.sin(TAU*phase+.45))@rx(.012*np.sin(TAU*phase)),'tail_1':ry(.055*np.sin(TAU*phase)),'tail_2':ry(.080*np.sin(TAU*phase-.3)),'tail_3':ry(.065*np.sin(TAU*phase-.7)),'ear_l':ry(.025*np.sin(TAU*phase+.6)),'ear_r':ry(-.022*np.sin(TAU*phase+1.2))})
 elif kind=='howl':
  e=np.sin(np.pi*phase)**1.6;delta.update({'neck':rx(-.13*e),'head':rx(-.26*e),'jaw':rx(.09*e),'ear_l':ry(.028*e),'ear_r':ry(-.028*e),'tail_1':rx(-.035*e)})
 else:
  e=np.sin(np.pi*phase)**2;mouth=np.sin(np.pi*phase*2)**2 if phase<=.5 else .33*np.sin(np.pi*(phase-.5)*2)**2;delta.update({'neck':rx(.10*e),'head':rx(.14*e),'jaw':rx(.115*mouth),'ear_l':ry(.025*e),'ear_r':ry(-.025*e),'tail_1':rx(.035*e)})
 # Convert modest world-axis delta to rest joint local frame; limb IK below
 # overwrites limb rotations irrespective of animated root and spine parents.
 for name,d in delta.items():
  i=idx[name];p=par[i];rp=rest[p][:3,:3];rot[i]=np.linalg.inv(rp)@d@rp@rot[i]
 # root local translation is ground/world aligned because Beast root is identity.
 localpos[root]=localpos[root]+np.array([.003*np.sin(TAU*phase) if kind in ['walk','run'] else 0.,drop,0.])
 G={}
 def world(i):
  if i in G:return G[i]
  if i not in joints:G[i]=rest[i].copy();return G[i]
  L=np.eye(4);L[:3,:3]=rot[i]@np.diag(j['nodes'][i].get('scale',[1,1,1]));L[:3,3]=localpos[i];G[i]=world(par[i])@L;return G[i]
 def pose_rot(i,Rg):
  # Strip tiny numerical scale from parent rotation, preserve exact local orientation.
  p=world(par[i])[:3,:3];r=np.linalg.inv(p)@Rg;rot[i]=Rotation.from_matrix(r).as_matrix();G.clear();return world(i)
 results={}
 # Phases follow a four-beat walk and diagonal fast gait. Foot target +Z travel
 # is opposite forward locomotion during stance. Distinct swing lift.
 offsets={'walk':{'hind_l':0.0,'fore_l':.75,'hind_r':.5,'fore_r':.25},'run':{'fore_l':0.0,'hind_r':0.0,'fore_r':.5,'hind_l':.5}}
 for side,sign in [('l',1),('r',-1)]:
  for limb in ['fore','hind']:
   names=[f'{limb}_{k}_{side}' for k in range(1,4 if limb=='fore' else 5)];ids=[idx[k]for k in names];endpoint=ids[-1];base=rest[endpoint][:3,3].copy();pawmask=(P[:,0]*sign>.035)&((P[:,2]>.08) if limb=='fore' else (P[:,2]<-.08))&(P[:,1]<.055);sole=float(P[pawmask,1].min());
   if kind in ['walk','run']:
    p=(phase+offsets[kind][limb+'_'+side])%1.; travel,height,planted,swing=gait_target(p,stance,distance,lift)
   else:p=0.;travel=height=swing=0.;planted=True
   target=base+np.array([0.,height-sole,travel]);a,b,c=ids[:3];A=world(a)[:3,3];l1=norm(rest[b][:3,3]-rest[a][:3,3]);l2=norm(rest[c][:3,3]-rest[b][:3,3]);prefer=np.array([0.,0.,-1. if limb=='fore' else 1.])
   if limb=='hind':
    d=ids[3];link=rest[d][:3,3]-rest[c][:3,3];link=rx(.16*np.sin(np.pi*swing) if not planted else 0.)@link;hock=target-link;K,E,err=two_bone(A,hock,l1,l2,prefer)
   else:K,E,err=two_bone(A,target,l1,l2,prefer)
   R1=align(rest[b][:3,3]-rest[a][:3,3],K-A)@Rrest[a];pose_rot(a,R1)
   Kact=world(b)[:3,3];R2=align(rest[c][:3,3]-rest[b][:3,3],E-Kact)@Rrest[b];pose_rot(b,R2)
   if limb=='hind':
    cact=world(c)[:3,3];R3=align(rest[d][:3,3]-rest[c][:3,3],target-cact)@Rrest[c];pose_rot(c,R3)
   # Wrist/ankle orientation remains level under all root/leg motion on
   # planting; add only a small natural toe roll in swing.
   Rfoot=rx(.14*np.sin(TAU*swing) if not planted else 0.)@Rrest[endpoint];pose_rot(endpoint,Rfoot)
   actual=world(endpoint)[:3,3];results[limb+'_'+side]={'planted':bool(planted),'phase':float(p),'target':target.tolist(),'actual':actual.tolist(),'error':float(norm(actual-target))}
 quats={i:Rotation.from_matrix(rot[i]).as_quat() for i in joints}
 return quats,localpos[root],results

def main():
 src,dst=map(Path,sys.argv[1:]);j,b=read(src);orig,_=read(src);node=next(n for n in j['nodes']if 'mesh'in n and n.get('skin',-1)==0);prim=j['meshes'][node['mesh']]['primitives'][0];P=arr(j,b,prim['attributes']['POSITION']);joints=j['skins'][0]['joints'];root=next(i for i in joints if j['nodes'][i]['name']=='root');durations={'idle':3.0,'walk':.66,'run':.36,'howl':2.60,'bite':.80};actions=[];report={}
 for kind,length in durations.items():
  n=int(round(length*60))+1;times=np.linspace(0,length,n);Q={i:[]for i in joints};T=[];targets=[]
  for t in times:
   q,rt,paws=solve(j,P,node,kind,float(t),length)
   for i in joints:
    v=q[i];prev=Q[i][-1] if Q[i]else None
    if prev is not None and np.dot(prev,v)<0:v=-v
    Q[i].append(v)
   T.append(rt);targets.append({'t':float(t),'paws':paws})
  # Deterministic exact repeat of looping clip endpoint.
  if kind in ['walk','run','idle']:
   for i in joints:Q[i][-1]=Q[i][0].copy()
   T[-1]=T[0].copy();targets[-1]=dict(targets[0],t=length)
  input_id=put(j,b,times.reshape(-1,1),'SCALAR',5126,bounds=True);a={'name':kind,'samplers':[],'channels':[]}
  for i in joints:
   si=len(a['samplers']);a['samplers'].append({'input':input_id,'output':put(j,b,np.array(Q[i]),'VEC4',5126),'interpolation':'LINEAR'});a['channels'].append({'sampler':si,'target':{'node':i,'path':'rotation'}})
  si=len(a['samplers']);a['samplers'].append({'input':input_id,'output':put(j,b,np.array(T),'VEC3',5126),'interpolation':'LINEAR'});a['channels'].append({'sampler':si,'target':{'node':root,'path':'translation'}});actions.append(a)
  report[kind]={'duration_s':length,'samples':len(times),'max_ik_endpoint_error_m':max(p['error'] for s in targets for p in s['paws'].values()),'max_planted_ik_error_m':max(p['error']for s in targets for p in s['paws'].values() if p['planted']),'meters_per_cycle':.44 if kind=='walk' else .64 if kind=='run' else 0.,'calibrated_speed_mps':(.44/length if kind=='walk' else .64/length if kind=='run' else 0.),'targets':targets}
 j['animations']=actions;assert j['skins']==orig['skins']and j['meshes']==orig['meshes'];write(dst,j,b);print(json.dumps({'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'derived_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'methods':'actual two-bone foreleg IK; three-link hind leg using fixed ankle/hock geometry; world-level planted paws; exact source bone lengths; Hermite swing and stance velocity law; native 60Hz GLTF baked clips','clip_results':report},indent=2))
if __name__=='__main__':main()
