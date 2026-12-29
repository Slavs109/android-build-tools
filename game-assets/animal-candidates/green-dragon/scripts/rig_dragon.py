#!/usr/bin/env python3
"""Original landmark-fitted green-dragon anatomy rig. M2M not used because
rest topology and wings are not compatible. Coordinates are source glTF y-up,
+Z forward, all rest joint axes aligned. Native GLB, eight-influence skin."""
from pathlib import Path
import sys, json, hashlib
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'animal-wolf-production/authoring-package/scripts'))
from prepare_candidates import read,write
from revise_canid import arr,smooth
from rig_mint_wolf import put
from wolf_contact_gait import two_bone,align,gait_target
import math
TAU=2*np.pi
Y0=.63502467
def V(p):return np.array(p,dtype=float)+np.array([0,Y0,0])
B=[]
def bone(n,p,h,t,g):B.append(dict(name=n,parent=p,head=V(h),tail=V(t),group=g))
bone('root',None,(0,-.635,0),(0,-.37,0),'root')
bone('hips','root',(0,-.16,-.04),(0,-.15,.13),'core')
bone('spine','hips',(0,-.15,.13),(0,-.105,.32),'core')
bone('chest','spine',(0,-.105,.32),(0,.015,.46),'core')
bone('neck_base','chest',(0,.015,.46),(0,.205,.53),'neck')
bone('neck_mid','neck_base',(0,.205,.53),(0,.345,.60),'neck')
bone('head','neck_mid',(0,.345,.60),(0,.36,.77),'head')
bone('jaw','head',(0,.305,.655),(0,.26,.815),'jaw')
T=[(0,-.16,-.065),(0,-.265,-.275),(0,-.36,-.49),(0,-.33,-.66),(0,-.24,-.775),(0,-.095,-.83),(0,.01,-.835)]
for i in range(len(T)-1):bone('tail_'+str(i+1),'hips' if i==0 else 'tail_'+str(i),T[i],T[i+1],'tail')
for side,s in [('l',1),('r',-1)]:
 def X(a):return (s*a[0],a[1],a[2])
 def limb(n,par,pts,g):
  for i,(a,b) in enumerate(zip(pts,pts[1:])):
   bone(n[i]+'_'+side,par if i==0 else n[i-1]+'_'+side,X(a),X(b),g+'_'+side)
 limb(['fore_upper','fore_lower','fore_paw'],'chest',[(.145,-.13,.47),(.166,-.34,.435),(.15,-.565,.54),(.145,-.60,.665)],'fore')
 limb(['hind_thigh','hind_calf','hind_hock','hind_paw'],'hips',[(.155,-.12,.075),(.168,-.315,.18),(.156,-.47,-.015),(.157,-.57,.095),(.158,-.60,.23)],'hind')
 limb(['wing_shoulder','wing_arm','wing_wrist','wing_tip'],'chest',[(.175,.005,.37),(.38,.235,.33),(.49,.44,.27),(.73,.475,.29),(.932,.455,.31)],'wing')
 # Membrane rays anchored to wing skeleton. Bone tips are inside the true
 # stretched membrane instead of donor feather chains.
 bone('wing_membrane_inner_'+side,'wing_arm_'+side,X((.405,.25,.35)),X((.44,.075,.53)),'wing_'+side)
 bone('wing_membrane_outer_'+side,'wing_wrist_'+side,X((.60,.415,.32)),X((.64,.255,.53)),'wing_'+side)
idx={b['name']:i for i,b in enumerate(B)}
J=len(B)
def dist(P,a,b):
 d=b-a;v=P-a;t=np.clip(v@d/max(d@d,1e-9),0,1);return np.linalg.norm(v-t[:,None]*d,axis=1)
def weights(P,faces):
 x,y,z=P.T;Y=y-Y0;ax=np.abs(x)
 # Conservative attachment blending near torso; distal wings, paws and tail
 # use exclusive branch masks. All skin weights originate from fitted anatomy.
 groups={}
 groups['wing']=np.maximum(smooth(.15,.28,ax)*smooth(-.035,.09,Y)*smooth(.11,.22,z)*(1-smooth(.58,.64,z)),smooth(.235,.34,ax))
 leg_side=np.maximum(smooth(.035,.095,ax),1-smooth(-.44,-.30,Y))
 groups['fore']=leg_side*(1-smooth(-.29,-.10,Y))*smooth(.27,.37,z)
 groups['hind']=leg_side*(1-smooth(-.25,-.075,Y))*(1-smooth(.24,.34,z))*smooth(-.21,-.10,z)
 groups['tail']=(1-smooth(-.12,.025,z))*(1-smooth(.09,.19,ax))
 groups['head']=smooth(.25,.36,Y)*smooth(.47,.60,z)
 groups['jaw']=smooth(.635,.72,z)*(1-smooth(.30,.345,Y))*smooth(.19,.23,Y)*(1-smooth(.09,.15,ax))
 groups['head']*=1-groups['jaw']*.75
 groups['neck']=smooth(-.035,.16,Y)*smooth(.30,.45,z)*(1-groups['head'])*(1-groups['jaw'])
 groups['wing']*=1-groups['head']
 allscores=np.stack(list(groups.values()),axis=1)
 groups['core']=np.clip(1-allscores.sum(axis=1),0.006,1)
 D=np.zeros((len(P),J))
 # Distal weights blend adjacent anatomical bones via a soft segment metric.
 for gr,g in groups.items():
  sides=['l','r'] if gr in ['wing','fore','hind'] else ['']
  for side in sides:
   group=gr+'_'+side if side else gr;ids=[i for i,b in enumerate(B) if b['group']==group]
   if not ids:continue
   ds=np.stack([dist(P,B[i]['head'],B[i]['tail']) for i in ids],axis=1)
   width={'wing':.057,'fore':.049,'hind':.048,'tail':.055,'core':.075,'neck':.055,'head':.07,'jaw':.06}[gr]
   q=np.exp(-(ds*ds-ds.min(1)[:,None]**2)/(width*width));q/=q.sum(1,keepdims=True)
   w=g*(smooth(-.035,.035,x if side=='l' else -x) if side else 1)
   if gr in ['fore','hind']:
    paw=1-smooth(-.565,-.488,Y);q=q*(1-paw[:,None]);q[:,-1]+=paw
   D[:,ids]=q*w[:,None]
 D/=D.sum(1,keepdims=True)
 # Diffuse on true welded surface graph, not through gaps between wings/legs.
 _,iv=np.unique(np.round(P/1e-5).astype(np.int64),axis=0,return_inverse=True);n=iv.max()+1;cnt=np.bincount(iv);Q=np.zeros((n,J));pos=np.zeros((n,3));np.add.at(Q,iv,D);np.add.at(pos,iv,P);Q/=cnt[:,None];pos/=cnt[:,None]
 e=np.unique(np.sort(iv[np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]])],axis=1),axis=0);e=e[e[:,0]!=e[:,1]];r,c=e.T;w=1/(np.linalg.norm(pos[r]-pos[c],axis=1)+.003);w/=np.median(w)
 adj=coo_matrix((np.r_[w,w],(np.r_[r,c],np.r_[c,r])),shape=(n,n)).tocsr();L=diags(np.asarray(adj.sum(1)).ravel())-adj
 fidelity=1.5+22*smooth(.49,.61,np.abs(pos[:,0]))+30*(1-smooth(.065,.12,pos[:,1]))+16*(1-smooth(-.68,-.51,pos[:,2]))+12*smooth(.70,.81,pos[:,2])
 R=spsolve((diags(fidelity)+1.9*L).tocsc(),fidelity[:,None]*Q);R=np.clip(R,0,None);R/=R.sum(1,keepdims=True);R=R[iv]
 order=np.argsort(-R,axis=1,kind='stable')[:,:8];w=np.take_along_axis(R,order,axis=1);discard=1-w.sum(1);w/=w.sum(1,keepdims=True)
 return order.astype('<u2'),w.astype('<f4'),{'joints':J,'welded':int(n),'edges':len(e),'max_discarded':float(discard.max()),'mean_discarded':float(discard.mean())}
def rotaxis(axis,x):return Rotation.from_rotvec(np.asarray(axis)*x).as_matrix()
def RX(x):return rotaxis([1,0,0],x)
def RY(x):return rotaxis([0,1,0],x)
def RZ(x):return rotaxis([0,0,1],x)
def clip_frame(kind,phase):
 R=[np.eye(3)for b in B];h=[b['head']-(B[idx[b['parent']]]['head'] if b['parent'] else 0) for b in B]; G={}
 def world(i):
  if i in G:return G[i]
  if B[i]['parent']:
   A,t=world(idx[B[i]['parent']]);G[i]=(A@R[i],t+A@h[i])
  else:G[i]=(R[i],h[i])
  return G[i]
 def set_world(i,M):
  par=B[i]['parent'];R[i]=world(idx[par])[0].T@M if par else M;G.clear()
 def set_r(n,M):R[idx[n]]=M;G.clear()
 t=TAU*phase
 if kind=='walk':
  h[0]=h[0]+np.array([.002*np.sin(t),-.025+.003*np.cos(t*2),0])
  set_r('chest',RX(.006*np.sin(t)))
  set_r('neck_base',RX(.012*np.sin(t+.3)))
  set_r('head',RY(.015*np.sin(t)))
 elif kind=='idle':
  set_r('chest',RX(.007*np.sin(t)));set_r('neck_mid',RX(.015*np.sin(t+.3)));set_r('head',RY(.045*np.sin(t)))
 elif kind=='alert':
  a=np.sin(np.pi*phase)**2;set_r('neck_base',RX(-.055*a));set_r('neck_mid',RX(-.075*a));set_r('head',RX(-.08*a));set_r('jaw',RX(.045*a))
 elif kind=='wingbeat':
  # Visual wing motion only, no simulated flight or animated vertical root.
  set_r('neck_base',RX(-.025*np.sin(t)))
 for i in range(1,7):set_r('tail_'+str(i),RY((.035 if kind=='walk' else .027)*np.sin(t-i*.52))@RX(.007*np.sin(t-i*.4)))
 for side,sgn in [('l',1),('r',-1)]:
  if kind=='wingbeat':w=.32*np.sin(t);elbow=.075*np.sin(t-.4);wrist=.1*np.sin(t-.7)
  elif kind=='alert':w=.06*np.sin(np.pi*phase)**2;elbow=.016*w;wrist=.015*w
  else:w=.015*np.sin(t);elbow=.008*np.sin(t-.3);wrist=.01*np.sin(t-.55)
  set_r('wing_shoulder_'+side,RZ(sgn*w));set_r('wing_arm_'+side,RZ(sgn*elbow));set_r('wing_wrist_'+side,RZ(sgn*wrist));set_r('wing_tip_'+side,RZ(sgn*wrist*.4))
  set_r('wing_membrane_inner_'+side,RZ(sgn*elbow*.3));set_r('wing_membrane_outer_'+side,RZ(sgn*wrist*.3))
 # Both idle and walking retain planted feet using target-specific 2-link IK.
 # Stable initial rest bend direction and exact lengths, no imported donor gait.
 paw={}
 for side,sgn in [('l',1),('r',-1)]:
  for limb,names in [('fore',['fore_upper','fore_lower','fore_paw']),('hind',['hind_thigh','hind_calf','hind_hock','hind_paw'])]:
   ids=[idx[n+'_'+side] for n in names];a,b,c=ids[:3];end=ids[-1]
   base=B[end]['head'];A=world(a)[1];resta=B[a]['head'];restb=B[b]['head'];restc=B[c]['head']
   l1=np.linalg.norm(restb-resta);l2=np.linalg.norm(restc-restb);d=restc-resta;d/=np.linalg.norm(d);bend=restb-resta-d*np.dot(restb-resta,d)
   planted=True;swing=0.;travel=lift=0.
   if kind=='walk':
    offs={('fore','l'):.75,('hind','l'):0.,('fore','r'):.25,('hind','r'):.5}[(limb,side)]
    travel,lift,planted,swing=gait_target((phase+offs)%1.,.72,.18,.045)
   target=base+np.array([0,lift+(.003 if limb=='fore' else -.008),travel])
   # hind third segment keeps natural acute hock shape and stable sole.
   target2=target-(B[end]['head']-restc) if limb=='hind' else target
   K,E,err=two_bone(A,target2,l1,l2,bend)
   set_world(a,align(restb-resta,K-A));Kact=world(b)[1]
   set_world(b,align(restc-restb,E-Kact))
   if limb=='hind':set_world(c,align(B[end]['head']-restc,target-world(c)[1]))
   set_world(end,np.eye(3));act=world(end)[1]
   paw[limb+'_'+side]={'planted':bool(planted),'target':target.tolist(),'actual':act.tolist(),'error':float(np.linalg.norm(act-target))}
 return {i:Rotation.from_matrix(r).as_quat() for i,r in enumerate(R)},h[0],paw
def generate(src,dst):
 j,b=read(src);p=j['meshes'][0]['primitives'][0];P=arr(j,b,p['attributes']['POSITION']).copy();P[:,1]+=Y0;face=arr(j,b,p['indices']).reshape(-1,3)
 JO,W,stats=weights(P,face);p['attributes']['POSITION']=put(j,b,P.astype('<f4'),'VEC3',5126,34962,bounds=True);p['attributes']['JOINTS_0']=put(j,b,JO[:,:4],'VEC4',5123,34962);p['attributes']['WEIGHTS_0']=put(j,b,W[:,:4],'VEC4',5126,34962);p['attributes']['JOINTS_1']=put(j,b,JO[:,4:],'VEC4',5123,34962);p['attributes']['WEIGHTS_1']=put(j,b,W[:,4:],'VEC4',5126,34962)
 # glTF single mesh and one skeleton; source textures/indices/normals/UV preserved.
 nodes=[];inv=[]
 for i,Bi in enumerate(B):
  q=Bi['head']-(B[idx[Bi['parent']]]['head'] if Bi['parent'] else 0);n={'name':Bi['name'],'translation':q.tolist()};child=[k for k,Bk in enumerate(B) if Bk['parent']==Bi['name']]
  if child:n['children']=child
  nodes.append(n);m=np.eye(4);m[:3,3]=-Bi['head'];inv.append(m.T.flatten())
 nodes.append({'name':'GreenDragonMesh','mesh':0,'skin':0});nodes.append({'name':'HollowmereDragon','children':[0,J]});j['nodes']=nodes;j['scenes']=[{'nodes':[J+1]}];j['scene']=0
 j['skins']=[{'name':'FittedDragonRig','joints':list(range(J)),'skeleton':0,'inverseBindMatrices':put(j,b,np.array(inv,dtype='<f4'),'MAT4',5126)}]
 for m in j['materials']:m['doubleSided']=True;m['pbrMetallicRoughness']['metallicFactor']=.25
 j['animations']=[];res={}
 for name,length in [('idle',3.2),('walk',1.4),('alert',1.35),('wingbeat',1.25)]:
  times=np.linspace(0,length,round(length*60)+1);qs={i:[]for i in range(J)};ts=[];paws=[]
  for t in times:
   q,r,pa=clip_frame(name,float(t/length));ts.append(r);paws.append(pa)
   for i,v in q.items():
    if qs[i] and qs[i][-1]@v<0:v=-v
    qs[i].append(v)
  if name!='alert':
   for i in qs:qs[i][-1]=qs[i][0].copy()
   ts[-1]=ts[0].copy();paws[-1]=paws[0]
  anim={'name':name,'samplers':[],'channels':[]};inp=put(j,b,times.astype('<f4').reshape(-1,1),'SCALAR',5126,bounds=True)
  for i in qs:
   anim['channels'].append({'sampler':len(anim['samplers']),'target':{'path':'rotation','node':i}});anim['samplers'].append({'input':inp,'output':put(j,b,np.array(qs[i],dtype='<f4'),'VEC4',5126),'interpolation':'LINEAR'})
  anim['channels'].append({'sampler':len(anim['samplers']),'target':{'path':'translation','node':0}});anim['samplers'].append({'input':inp,'output':put(j,b,np.array(ts,dtype='<f4'),'VEC3',5126),'interpolation':'LINEAR'})
  j['animations'].append(anim);res[name]={'duration':length,'max_target_error':max(p['error'] for pa in paws for p in pa.values()),'max_planted_error':max(p['error'] for pa in paws for p in pa.values() if p['planted']),'paws':paws}
 write(dst,j,b);print(json.dumps({'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'vertices':len(P),'triangles':len(face),'skin':stats,'clips':res},indent=2))
if __name__=='__main__':generate(Path(sys.argv[1]),Path(sys.argv[2]))
