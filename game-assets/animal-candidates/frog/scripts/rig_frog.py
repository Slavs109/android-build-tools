#!/usr/bin/env python3
"""Native landmark-fitted seated frog. No donor motions, no fake swim.
Bounded fore/hind IK, throat breathing, crouch/alert, short hop pose synced
to a real actor trajectory externally. Exact preserved source topology."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve
from scipy.spatial.transform import Rotation
from prepare_candidates import read,write
from revise_canid import arr,smooth
from rig_mint_wolf import put
from wolf_contact_gait import two_bone,align
TAU=2*np.pi;Y0=.8446021
def V(p):return np.asarray(p,dtype=float)+np.array([0,Y0,0])
B=[]
def bone(n,p,h,t,g):B.append(dict(name=n,parent=p,head=V(h),tail=V(t),group=g))
bone('root',None,(0,-.8446,0),(0,-.65,0),'root')
bone('hips','root',(0,-.35,-.45),(0,-.12,-.20),'core')
bone('spine','hips',(0,-.12,-.20),(0,.16,.17),'core')
bone('chest','spine',(0,.16,.17),(0,.36,.37),'core')
bone('neck','chest',(0,.36,.37),(0,.53,.57),'neck')
bone('head','neck',(0,.53,.57),(0,.49,.86),'head')
bone('throat','chest',(0,.15,.49),(0,.17,.76),'throat')
for side,s in [('l',1),('r',-1)]:
 def X(a):return (s*a[0],a[1],a[2])
 def limb(names,parent,pts,g):
  for i,(a,b) in enumerate(zip(pts,pts[1:])):bone(names[i]+'_'+side,parent if i==0 else names[i-1]+'_'+side,X(a),X(b),g+'_'+side)
 limb(['fore_upper','fore_lower','fore_paw'],'chest',[(.43,.015,.31),(.60,-.36,.32),(.51,-.75,.47),(.50,-.79,.73)],'fore')
 limb(['hind_thigh','hind_calf','hind_hock','hind_paw'],'hips',[(.36,-.28,-.43),(.68,-.36,-.22),(.54,-.665,-.69),(.63,-.79,-.37),(.86,-.79,-.18)],'hind')
idx={b['name']:i for i,b in enumerate(B)};J=len(B)
def dist(P,a,b):
 d=b-a;t=np.clip((P-a)@d/(d@d),0,1);return np.linalg.norm(P-a-t[:,None]*d,axis=1)
def weights(P,faces):
 x,y,z=P.T;Y=y-Y0;ax=np.abs(x)
 outer=smooth(.26,.52,ax)
 fore=outer*smooth(-.018,.24,z)*(1-smooth(-.30,.13,Y))
 hind=outer*(1-smooth(-.09,.13,z))*(1-smooth(-.24,.02,Y))
 low=1-smooth(-.68,-.50,Y);side=smooth(.17,.30,ax)
 fore=np.maximum(fore,low*side*smooth(-.035,.12,z))
 hind=np.maximum(hind,low*side*(1-smooth(-.07,.065,z)))
 head=smooth(.21,.43,Y)*smooth(.23,.40,z)
 throat=smooth(.25,.48,z)*(1-smooth(.16,.32,Y))*smooth(-.24,.04,Y)*(1-smooth(.24,.40,ax))
 neck=smooth(.075,.30,Y)*smooth(.10,.40,z)*(1-head)*(1-throat)
 groups={'fore':fore,'hind':hind,'head':head,'throat':throat,'neck':neck}
 groups['core']=np.clip(1-np.sum(list(groups.values()),axis=0),.0001,1)
 D=np.zeros((len(P),J))
 for gr,g in groups.items():
  for side in ['l','r'] if gr in ['fore','hind'] else ['']:
   group=gr+'_'+side if side else gr;ids=[i for i,b in enumerate(B) if b['group']==group]
   ds=np.stack([dist(P,B[i]['head'],B[i]['tail']) for i in ids],1)
   width={'fore':.105,'hind':.13,'core':.16,'neck':.12,'head':.12,'throat':.12}[gr]
   q=np.exp(-(ds**2-ds.min(1)[:,None]**2)/width**2);q/=q.sum(1,keepdims=True)
   if side:
    pw=(1-smooth(-.76,-.63,Y))*smooth(.19,.30,ax)
    q*=1-pw[:,None];q[:,-1]+=pw
   w=g*(smooth(-.07,.07,x if side=='l' else -x) if side else 1);D[:,ids]=q*w[:,None]
 D/=D.sum(1,keepdims=True)
 _,iv=np.unique(np.round(P/1e-5).astype('int64'),axis=0,return_inverse=True);n=iv.max()+1;cnt=np.bincount(iv);Q=np.zeros((n,J));pos=np.zeros((n,3));np.add.at(Q,iv,D);np.add.at(pos,iv,P);Q/=cnt[:,None];pos/=cnt[:,None]
 e=np.unique(np.sort(iv[np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]])],axis=1),axis=0);e=e[e[:,0]!=e[:,1]];r,c=e.T;w=1/(np.linalg.norm(pos[r]-pos[c],axis=1)+.004);w/=np.median(w)
 a=coo_matrix((np.r_[w,w],(np.r_[r,c],np.r_[c,r])),shape=(n,n)).tocsr();L=diags(np.asarray(a.sum(1)).ravel())-a
 ambiguity=(1-smooth(.035,.19,np.abs(pos[:,2])))*(1-smooth(.42,.63,np.abs(pos[:,0])))*(1-smooth(.14,.25,pos[:,1]))
 fidelity=1.7+30*(1-smooth(.11,.21,pos[:,1]))*smooth(.14,.32,np.abs(pos[:,0]))*(1-.96*ambiguity)+16*smooth(.95,1.15,pos[:,1]);R=spsolve((diags(fidelity)+2.2*L).tocsc(),fidelity[:,None]*Q);R=np.clip(R,0,None);R/=R.sum(1,keepdims=True);R=R[iv]
 order=np.argsort(-R,1,kind='stable')[:,:8];w=np.take_along_axis(R,order,1);discard=1-w.sum(1);w/=w.sum(1,keepdims=True)
 return order.astype('<u2'),w.astype('<f4'),{'joints':J,'welded':int(n),'edges':len(e),'max_discarded':float(discard.max()),'mean_discarded':float(discard.mean())}
def R(axis,a):return Rotation.from_rotvec(np.asarray(axis)*a).as_matrix()
def RX(a):return R([1,0,0],a)
def RY(a):return R([0,1,0],a)
def RZ(a):return R([0,0,1],a)
def clip_frame(kind,p):
 rs=[np.eye(3)for b in B];h=[b['head']-(B[idx[b['parent']]]['head'] if b['parent'] else 0) for b in B];sc=[np.ones(3)for b in B];G={}
 def world(i):
  if i in G:return G[i]
  par=B[i]['parent']
  if par:A,t=world(idx[par]);G[i]=(A@rs[i],t+A@h[i])
  else:G[i]=(rs[i],h[i])
  return G[i]
 def rw(i,M):
  par=B[i]['parent'];rs[i]=(world(idx[par])[0].T@M if par else M);G.clear()
 def rr(n,M):rs[idx[n]]=M;G.clear()
 t=TAU*p;env=np.sin(np.pi*p)**2
 if kind=='idle':
  h[0]+=np.array([0,.004*(1-np.cos(t)),0]);rr('neck',RX(.012*np.sin(t)));rr('head',RY(.020*np.sin(t)));sc[idx['throat']]=np.array([1.0,1+.025*(1-np.cos(2*t)),1+.018*(1-np.cos(2*t))])
 elif kind=='alert':
  rr('neck',RX(-.048*env));rr('head',RY(.095*env)@RX(-.045*env));sc[idx['throat']]=np.array([1,1+.018*env,1+.010*env])
 elif kind=='crouch':
  h[0]+=np.array([0,-.003*env,0]);rr('neck',RX(.09*env));rr('head',RX(.08*env));rr('chest',RX(.008*env));sc[idx['throat']]=np.array([1,1-.020*env,1])
 elif kind=='hop':
  pre=np.sin(np.pi*min(p/.20,1.))**2 if p<.20 else 0.
  air=np.sin(np.pi*np.clip((p-.20)/.60,0,1))**1.5
  land=np.sin(np.pi*np.clip((p-.80)/.20,0,1))**2 if p>.80 else 0.
  rr('neck',RX(.07*(pre+land)-.045*air));rr('head',RX(.045*(pre+land)-.055*air));rr('chest',RX(.018*(pre+land)-.015*air));h[0]+=np.array([0,-.003*(pre+land),0])
 else:raise ValueError(kind)
 paws={}
 for side in ['l','r']:
  for limb,names in [('fore',['fore_upper','fore_lower','fore_paw']),('hind',['hind_thigh','hind_calf','hind_hock','hind_paw'])]:
   ids=[idx[n+'_'+side]for n in names];a,b,c=ids[:3];end=ids[-1];base=B[end]['head'];A=world(a)[1];ra=B[a]['head'];rb=B[b]['head'];rc=B[c]['head']
   l1=np.linalg.norm(rb-ra);l2=np.linalg.norm(rc-rb);d=rc-ra;d/=np.linalg.norm(d);bend=rb-ra-d*np.dot(rb-ra,d)
   planted=True
   offset=np.array([0.,0.,0.])
   if limb=='hind':offset[1]=-.0055
   if kind=='hop':
    planted=p<=.20 or p>=.80
    if not planted:
     aphase=np.clip((p-.20)/.60,0,1);phase=np.sin(np.pi*aphase)
     offset+=np.array([0.,.010*phase if limb=='fore' else -.020*phase,-.042*phase if limb=='fore' else -.080*phase])
   target=base+offset;tar=target-(B[end]['head']-rc) if limb=='hind' else target
   K,E,err=two_bone(A,tar,l1,l2,bend);rw(a,align(rb-ra,K-A));rw(b,align(rc-rb,E-world(b)[1]))
   if limb=='hind':rw(c,align(B[end]['head']-rc,target-world(c)[1]))
   rw(end,np.eye(3));act=world(end)[1]
   paws[limb+'_'+side]={'planted':bool(planted),'error':float(np.linalg.norm(act-target)),'actual':act.tolist(),'target':target.tolist()}
 return [Rotation.from_matrix(q).as_quat()for q in rs],h[0],sc[idx['throat']],paws
def run(src,dst):
 j,b=read(src);p=j['meshes'][0]['primitives'][0];P=arr(j,b,p['attributes']['POSITION']).copy();P[:,1]+=Y0;faces=arr(j,b,p['indices']).reshape(-1,3)
 JO,W,s=weights(P,faces);p['attributes']['POSITION']=put(j,b,P.astype('<f4'),'VEC3',5126,34962,bounds=True)
 for k in range(2):
  p['attributes'][f'JOINTS_{k}']=put(j,b,JO[:,k*4:k*4+4],'VEC4',5123,34962);p['attributes'][f'WEIGHTS_{k}']=put(j,b,W[:,k*4:k*4+4],'VEC4',5126,34962)
 nodes=[];inv=[]
 for i,bi in enumerate(B):
  n={'name':bi['name'],'translation':(bi['head']-(B[idx[bi['parent']]]['head'] if bi['parent'] else 0)).tolist()};children=[k for k,bk in enumerate(B) if bk['parent']==bi['name']]
  if children:n['children']=children
  nodes.append(n);m=np.eye(4);m[:3,3]=-bi['head'];inv.append(m.T.flatten())
 nodes+=[{'name':'FrogMesh','mesh':0,'skin':0},{'name':'HollowmereFrog','children':[0,J]}];j['nodes']=nodes;j['scenes']=[{'nodes':[J+1]}];j['scene']=0;j['skins']=[{'name':'FittedFrogRig','joints':list(range(J)),'skeleton':0,'inverseBindMatrices':put(j,b,np.array(inv,dtype='<f4'),'MAT4',5126)}]
 j['animations']=[];qa={}
 for name,length in [('idle',3.2),('alert',1.6),('crouch',1.2),('hop',1.30)]:
  times=np.linspace(0,length,round(length*60)+1);qs={i:[]for i in range(J)};ts=[];ss=[];paws=[]
  for t in times:
   rr,rt,st,pa=clip_frame(name,t/length);ts.append(rt);ss.append(st);paws.append(pa)
   for i,v in enumerate(rr):
    if qs[i] and qs[i][-1]@v<0:v=-v
    qs[i].append(v)
  for i in qs:qs[i][-1]=qs[i][0].copy()
  ts[-1]=ts[0].copy();ss[-1]=ss[0].copy();paws[-1]=paws[0]
  anim={'name':name,'samplers':[],'channels':[]};inp=put(j,b,times.astype('<f4').reshape(-1,1),'SCALAR',5126,bounds=True)
  for i in qs:
   anim['channels'].append({'sampler':len(anim['samplers']),'target':{'path':'rotation','node':i}});anim['samplers'].append({'input':inp,'output':put(j,b,np.asarray(qs[i],dtype='<f4'),'VEC4',5126),'interpolation':'LINEAR'})
  for i,path,data in [(0,'translation',ts),(idx['throat'],'scale',ss)]:
   anim['channels'].append({'sampler':len(anim['samplers']),'target':{'path':path,'node':i}});anim['samplers'].append({'input':inp,'output':put(j,b,np.asarray(data,dtype='<f4'),'VEC3',5126),'interpolation':'LINEAR'})
  j['animations'].append(anim);qa[name]={'duration':length,'max_ik_error':max(x['error']for y in paws for x in y.values()),'max_planted_error':max(x['error']for y in paws for x in y.values()if x['planted']),'paws':paws}
 write(dst,j,b);print(json.dumps({'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'derived_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'verts':len(P),'triangles':len(faces),'skin':s,'clips':qa},indent=2))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
