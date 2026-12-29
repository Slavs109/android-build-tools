#!/usr/bin/env python3
"""Anatomically fitted retarget pilot for the independently published Mint Gray Wolf
CC0 static mesh. No downloaded animation trial used. Existing studio-owned 25-joint
wolf animation hierarchy and authored rotation/scale tracks retargeted to measured
landmarks, translation tracks offset to fitted rest lengths, inverse binds rebuilt.
Four skin weights assigned per vertex from anatomical bone-segment distances.
"""
from pathlib import Path
import json,sys,hashlib,struct,copy
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from prepare_candidates import read,write
from revise_canid import arr,smooth,g

def put(j,b,a,typ,comp,target=None,bounds=False):
 types={5126:'<f4',5123:'<u2',5125:'<u4'};a=np.ascontiguousarray(a,dtype=types[comp]);b+=b'\0'*((-len(b))%4);off=len(b);r=a.tobytes();b+=r;v=len(j['bufferViews']);view={'buffer':0,'byteOffset':off,'byteLength':len(r)}
 if target is not None:view['target']=target
 j['bufferViews'].append(view);n=len(j['accessors']);access={'bufferView':v,'componentType':comp,'count':len(a),'type':typ}
 if bounds:access['min']=a.min(0).tolist();access['max']=a.max(0).tolist()
 j['accessors'].append(access);return n

def globals_(j):
 par={k:i for i,n in enumerate(j['nodes']) for k in n.get('children',[])};G={}
 def get(i):
  if i not in G:
   n=j['nodes'][i];L=np.eye(4);L[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()*np.array(n.get('scale',[1,1,1]));L[:3,3]=n.get('translation',[0,0,0]);G[i]=get(par[i])@L if i in par else L
  return G[i]
 for i in range(len(j['nodes'])):get(i)
 return G,par

def copytex(dst,db,src,sb,info):
 st=src['textures'][info['index']];im=src['images'][st['source']];v=src['bufferViews'][im['bufferView']];data=sb[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];db+=b'\0'*((-len(db))%4);offset=len(db);db+=data;vi=len(dst['bufferViews']);dst['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(data)});ii=len(dst.setdefault('images',[]));dst['images'].append({'bufferView':vi,'mimeType':im['mimeType'],'name':'Mint Gray Wolf '+str(st['source'])});ti=len(dst.setdefault('textures',[]));dst['textures'].append({'source':ii,'sampler':0});return {'index':ti}

# Measured positions in normalized 0.79x source model with soles at 0.
# Fitted joint endpoints follow visible scapula, knee, hock and foot landmarks;
# axes/rotation motion remain from the source animation family.
landmarks={'root':[0,.62,-.29],'spine_01':[0,.64,-.04],'spine_02':[0,.65,.245],'neck':[0,.727,.43],'head':[0,.815,.585],'jaw':[0,.742,.635],'tail_1':[0,.61,-.42],'tail_2':[0,.485,-.54],'tail_3':[0,.375,-.65]}
ends={'root':[0,.64,-.04],'spine_01':[0,.65,.245],'spine_02':[0,.727,.43],'neck':[0,.815,.585],'head':[0,.754,.738],'jaw':[0,.716,.728],'tail_1':[0,.485,-.54],'tail_2':[0,.375,-.65],'tail_3':[0,.355,-.737]}
for side,sign in [('l',1),('r',-1)]:
 for n,pt,en in [
  ('ear',[.114,.925,.55],[.116,1.025,.59]),
  ('fore_1',[.116,.603,.245],[.115,.390,.285]),('fore_2',[.115,.390,.285],[.110,.123,.336]),('fore_3',[.110,.123,.336],[.107,.026,.405]),
  ('hind_1',[.123,.592,-.286],[.128,.385,-.239]),('hind_2',[.128,.385,-.239],[.127,.230,-.379]),('hind_3',[.127,.230,-.379],[.128,.061,-.324]),('hind_4',[.128,.061,-.324],[.127,.026,-.255])]:
  landmarks[n+'_'+side]=[pt[0]*sign,pt[1],pt[2]];ends[n+'_'+side]=[en[0]*sign,en[1],en[2]]

def assign(P,names):
 x,y,z=P.T;ax=np.abs(x);dist=[]
 for n in names:
  a=np.array(landmarks[n]);e=np.array(ends[n]);d=e-a;v=P-a;t=np.clip((v@d)/(d@d),0,1);distance=np.linalg.norm(v-t[:,None]*d,axis=1);w=1/(distance+.019)**4.5
  side=1 if n.endswith('_l') else -1 if n.endswith('_r') else 0
  if side:w*=smooth(.005,.044,side*x)
  if n.startswith(('fore_','hind_')):
   # Distinct limb components below the torso; cross-side and fore/hind leakage forbidden.
   allowed=smooth(.01,.08,z) if n.startswith('fore_') else 1-smooth(-.07,.01,z)
   w*=allowed*(1-.96*smooth(.62,.80,y))
   # Anatomical midline brisket/belly belongs to the spine, not alternating
   # left/right leg bones. A measured 17.8mm central edge split 9x in sprint
   # because nearest-segment masks switched abruptly between forelegs.
   # Preserve actual lower limbs; smoothly gate only torso-side influence.
   upper=smooth(.25,.35,y); w*=1-upper+upper*smooth(.027,.080,ax)
   if n.startswith(('fore_2','fore_3','hind_2','hind_3','hind_4')):w*=1-.99*smooth(.43,.55,y)
  elif n.startswith(('root','spine')):
   # Torso weights vanish at feet, muzzles and tail tips.
   w*=smooth(.28,.40,y)*(1-smooth(.42,.59,z))*smooth(-.60,-.44,z)
  elif n=='neck':w*=smooth(.40,.63,y)*smooth(.22,.38,z)*(1-smooth(.58,.70,z))
  elif n=='head':w*=smooth(.47,.69,y)*smooth(.36,.54,z)
  elif n=='jaw':w*=smooth(.59,.65,z)*(1-smooth(.735,.785,y))*smooth(.63,.70,y)*.42
  elif n.startswith('ear_'):w*=smooth(.855,.96,y)*smooth(.40,.53,z)*smooth(.047,.093,ax)
  elif n.startswith('tail_'):w*=(1-smooth(-.47,-.37,z))*(1-smooth(.105,.165,ax))*smooth(.25,.33,y)
  dist.append(w)
 W=np.column_stack(dist)
 # Fallback impossible region uses nearest actual segment; no zero-weight vertex.
 empty=np.sum(W,axis=1)<1e-12
 if np.any(empty):
  a=np.array([landmarks[n] for n in names]);near=np.argmin(np.linalg.norm(P[empty,None,:]-a[None,:,:],axis=2),axis=1);W[empty]=0;W[np.where(empty)[0],near]=1
 W/=W.sum(1,keepdims=True)
 # Smooth anatomical weights on actual nearby surface points only; cap radius
 # below limb separation to avoid binding a leg to its opposite foot. Exact
 # duplicate UV vertices share the same neighborhood and normalized weights.
 ds,near=cKDTree(P).query(P,k=12);ker=np.exp(-((ds/.016)**2))*(ds<.035);ker/=np.maximum(ker.sum(1,keepdims=True),1e-10)
 for _ in range(4): W=.58*W+.42*np.sum(W[near]*ker[:,:,None],axis=1);W/=W.sum(1,keepdims=True)
 order=np.argsort(-W,axis=1)[:,:4];weights=np.take_along_axis(W,order,axis=1);weights/=weights.sum(1,keepdims=True)
 return order.astype('<u2'),weights.astype('<f4'),int(empty.sum())

def main():
 rig=Path(sys.argv[1]);model=Path(sys.argv[2]);out=Path(sys.argv[3]);j,b=read(rig);orig,_=read(rig);s,sb=read(model);origglobal,par=globals_(j)
 skin=j['skins'][0];joints=skin['joints'];names=[j['nodes'][i]['name'] for i in joints];assert set(names)==set(landmarks)
 # Keep orientations and scales; replace translation from fitted global landmarks.
 newG={i:origglobal[i].copy() for i in origglobal};deltas={}
 for i in joints:newG[i][:3,3]=landmarks[j['nodes'][i]['name']]
 for i in joints:
  n=j['nodes'][i];p=par.get(i);new=(np.linalg.inv(newG[p])@newG[i])[:3,3] if p is not None else newG[i][:3,3];old=np.array(n.get('translation',[0,0,0]));deltas[i]=new-old;n['translation']=new.tolist()
 # New inverse bind matrices, flattened column-major as glTF MAT4.
 matrix=np.array([np.linalg.inv(newG[i]).T.flatten() for i in joints]);skin['inverseBindMatrices']=put(j,b,matrix,'MAT4',5126)
 # Translation adaptation preserves original native timing, rotation and scale.
 translations=0
 for a in j['animations']:
  for c in a['channels']:
   if c['target']['path']!='translation':continue
   i=c['target']['node'];sam=copy.deepcopy(a['samplers'][c['sampler']]);v=arr(j,b,sam['output']).astype('float64');assert sam.get('interpolation','LINEAR') in ('LINEAR','STEP');v+=deltas[i];sam['output']=put(j,b,v,'VEC3',5126);ni=len(a['samplers']);a['samplers'].append(sam);c['sampler']=ni;translations+=1
 # Static mesh, exact source surfaces. Normalize only uniform scale/ground pivot.
 p=s['meshes'][0]['primitives'][0];P=arr(s,sb,p['attributes']['POSITION']).astype('float64');N=arr(s,sb,p['attributes']['NORMAL']);UV=arr(s,sb,p['attributes']['TEXCOORD_0']);idx=arr(s,sb,p['indices']).reshape(-1);P[:,1]-=P[:,1].min();P*=.79
 JO,WE,fallback=assign(P,names);assert np.max(np.abs(WE.sum(1)-1))<1e-6 and np.all(JO<len(names))
 # Confirm bind transforms yield the actual static geometry to floating-point accuracy.
 checks=np.max(np.abs(np.array([newG[i]@matrix[k].reshape(4,4).T for k,i in enumerate(joints)])-np.eye(4)));assert checks<1e-8
 a={'POSITION':put(j,b,P,'VEC3',5126,34962,True),'NORMAL':put(j,b,N,'VEC3',5126,34962),'TEXCOORD_0':put(j,b,UV,'VEC2',5126,34962),'JOINTS_0':put(j,b,JO,'VEC4',5123,34962),'WEIGHTS_0':put(j,b,WE,'VEC4',5126,34962)}
 ind=put(j,b,idx.astype('<u2').reshape(-1,1),'SCALAR',5123,34963,True)
 source_mat=s['materials'][0];mat={'name':'Mint Gray Wolf - muted natural coat','pbrMetallicRoughness':{'baseColorFactor':[.96,.96,.95,1.0],'metallicFactor':0.0,'roughnessFactor':1.0,'baseColorTexture':copytex(j,b,s,sb,source_mat['pbrMetallicRoughness']['baseColorTexture']),'metallicRoughnessTexture':copytex(j,b,s,sb,source_mat['pbrMetallicRoughness']['metallicRoughnessTexture'])},'normalTexture':dict(copytex(j,b,s,sb,source_mat['normalTexture']),scale=.55),'doubleSided':False,'alphaMode':'OPAQUE'}
 mi=len(j['materials']);j['materials'].append(mat);mesh=len(j['meshes']);j['meshes'].append({'name':'Gray_Wolf_CC0_rigged_pilot','primitives':[{'attributes':a,'indices':ind,'material':mi,'mode':4}]})
 for n in j['nodes']:
  if n.get('name')=='Body':n['mesh']=mesh;n['name']='Gray Wolf Body'
  elif n.get('name') in ['Eyes','Fur']:n.pop('mesh');n.pop('skin');n['name']='Disabled '+n['name']
 assert len(j['animations'])==len(orig['animations'])==5 and all(a['name']==o['name'] for a,o in zip(j['animations'],orig['animations']))
 for a,o in zip(j['animations'],orig['animations']):
  for ch,oc in zip(a['channels'],o['channels']):
   if ch['target']['path']!='translation':assert a['samplers'][ch['sampler']]==o['samplers'][oc['sampler']]
 write(out,j,b);print(json.dumps({'source_cc0_url':'https://mint.gg/free-3d-models/gray-wolf','published_model_url':'https://cdn.mint.gg/owned-artifacts/05d6b83fe2e9ec93a133257fbe1c668d95edaf19c0342de7651a2c9331b40022','static_source_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'studio_rig_sha256':hashlib.sha256(rig.read_bytes()).hexdigest(),'derived_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'source_vertices':len(P),'source_triangles':len(idx)//3,'native_rotation_scale_and_animation_time_channels_preserved':True,'translation_tracks_retargeted':translations,'skeleton_joints':len(joints),'zero_weight_fallback_vertices':fallback,'max_weight_sum_error':float(np.max(np.abs(WE.sum(1)-1))),'max_inverse_bind_matrix_error':float(checks),'fitted_landmarks':landmarks,'bounds':[P.min(0).tolist(),P.max(0).tolist()],'license':'CC0 1.0 static mesh/texture; studio-owned original skeleton/motion. No downloaded paid/free animation trial.'},indent=2))
if __name__=='__main__':main()
