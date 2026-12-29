"""Reconstructed from previously authored V2 squirrel builder after scratch loss.
Original source CC0 Mint Red Squirrel. No claim of historical byte identity.
29-joint seated model, native idle/sniff/alert/tail_flick/startle_hop only.
"""
from pathlib import Path
import sys,io,math,json,hashlib,struct
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from PIL import Image

SOURCE_SHA='78f39e8a2aa0ef9eac6bc5eddbace74834a14993996d8d846ba3cc7734d5d6fa'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):
 data=Path(p).read_bytes();magic,version,total=struct.unpack_from('<4sII',data,0)
 assert magic==b'glTF' and version==2 and total==len(data)
 n,t=struct.unpack_from('<I4s',data,12);assert t==b'JSON'
 j=json.loads(data[20:20+n]);bn,bt=struct.unpack_from('<I4s',data,20+n);assert bt==b'BIN\x00'
 blob=bytearray(data[28+n:28+n+bn]);assert len(blob)==bn
 return j,blob
def write(p,j,b):
 j['buffers'][0]['byteLength']=len(b)
 raw=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();raw+=b' '*((-len(raw))%4)
 b+=b'\0'*((-len(b))%4)
 Path(p).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(raw)+len(b))+struct.pack('<I4s',len(raw),b'JSON')+raw+struct.pack('<I4s',len(b),b'BIN\x00')+b)
D={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}
DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def arr(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dt=np.dtype(D[a['componentType']]);d=DIM[a['type']];off=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',dt.itemsize*d)
 return np.ndarray((a['count'],d),dtype=dt,buffer=b,offset=off,strides=(stride,dt.itemsize)).copy()
def put(j,b,a,typ,comp,target=None,bounds=False):
 types={5126:'<f4',5123:'<u2',5125:'<u4'};a=np.ascontiguousarray(a,dtype=types[comp]);b+=b'\0'*((-len(b))%4);off=len(b);r=a.tobytes();b+=r;v=len(j['bufferViews']);view={'buffer':0,'byteOffset':off,'byteLength':len(r)}
 if target is not None:view['target']=target
 j['bufferViews'].append(view);n=len(j['accessors']);access={'bufferView':v,'componentType':comp,'count':len(a),'type':typ}
 if bounds:access['min']=a.min(0).tolist();access['max']=a.max(0).tolist()
 j['accessors'].append(access);return n
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0.,1.);return t*t*(3-2*t)
SCALE=.18;GROUND=-.8520997166633606
raw={'root':(0,-.42,-.12),'spine':(0,-.30,.10),'chest':(0,-.15,.39),'neck':(0,.02,.50),
     'head':(0,.19,.69),'jaw':(0,.02,.83),
     'tail1':(0,-.48,-.35),'tail2':(0,-.40,-.66),'tail3':(0,-.04,-.61),'tail4':(0,.35,-.37),'tail5':(0,.66,-.42)}
parents={'root':None,'spine':'root','chest':'spine','neck':'chest','head':'neck','jaw':'head',
 'tail1':'root','tail2':'tail1','tail3':'tail2','tail4':'tail3','tail5':'tail4'}
for side,sg in [('l',1),('r',-1)]:
 for n,p,par in [('ear1',(sg*.15,.39,.48),'head'),('ear2',(sg*.19,.59,.47),'ear1_'+side),
  ('fore1',(sg*.21,-.16,.38),'chest'),('fore2',(sg*.23,-.28,.51),'fore1_'+side),
  ('fore3',(sg*.24,-.22,.69),'fore2_'+side),
  ('hind1',(sg*.22,-.38,.02),'root'),('hind2',(sg*.28,-.60,.22),'hind1_'+side),
  ('hind3',(sg*.25,-.77,.07),'hind2_'+side),('hind4',(sg*.25,-.81,.30),'hind3_'+side)]:
  raw[n+'_'+side]=p;parents[n+'_'+side]=par
names=list(raw);assert len(names)==29
def norm(p):
 p=np.asarray(p,dtype=float).copy();p[...,1]-=GROUND;return p*SCALE
rest={n:norm(p) for n,p in raw.items()}
local={n:rest[n]-rest[par] if par else rest[n] for n,par in parents.items()}
def chain(x,trans):
 vals=[smooth(a,b,x) for a,b in trans];return [1-vals[0]]+[vals[i-1]-vals[i] for i in range(1,len(vals))]+[vals[-1]]
def weights(P):
 q=P/SCALE;q[:,1]+=GROUND;x,y,z=q.T;ax=np.abs(x)
 W=np.zeros((len(P),len(names)));ix={n:i for i,n in enumerate(names)}
 T=chain(z-.13*(1-smooth(-.36,-.04,y)),[(-.15,.08),(.16,.35),(.40,.58),(.58,.72)])
 ear=smooth(.35,.48,y)*smooth(.065,.14,ax)*smooth(.32,.45,z)
 tail=1-smooth(-.44,-.27,z)
 tail=np.maximum(tail,(1-smooth(-.24,.04,z))*smooth(-.17,.00,y))
 tail*=1-smooth(-.31,-.12,z)*(1-smooth(-.55,-.40,y))
 jaw=smooth(.78,.90,z)*(1-smooth(.04,.13,y))*smooth(-.13,-.06,y)*.4
 side=smooth(.035,.22,ax)
 fore=smooth(.37,.50,z)*(1-smooth(-.13,-.02,y))*smooth(.10,.22,ax)*smooth(-.43,-.32,y)
 hind=(1-smooth(.36,.50,z))*(1-smooth(-.28,-.13,y))*side
 hind=np.maximum(hind,smooth(-.37,-.16,z)*(1-smooth(-.74,-.60,y))*smooth(.055,.12,ax))
 fore*=1-ear;hind*=1-tail
 total=tail+ear+jaw+fore+hind;div=np.maximum(1.,total);tail/=div;ear/=div;jaw/=div;fore/=div;hind/=div
 body=1-tail-ear-jaw-fore-hind
 for n,w in zip(['root','spine','chest','neck','head'],T):W[:,ix[n]]+=body*w
 ty=y-.18*smooth(-.53,-.31,z)*(1-smooth(-.25,-.10,y))
 TW=chain(ty,[(-.48,-.31),(-.19,.06),(.18,.40),(.52,.69)])
 for i,w in enumerate(TW,1):W[:,ix[f'tail{i}']]+=tail*w
 W[:,ix['jaw']]+=jaw
 EW=chain(y,[(.53,.65)])
 FW=chain(z,[(.42,.53),(.61,.72)])
 HW=chain(-y,[(.47,.62),(.65,.77),(.78,.83)])
 hindfoot=(1-smooth(-.79,-.72,y))*smooth(.05,.22,z)
 HW=[w*(1-hindfoot) for w in HW];HW[-1]+=hindfoot
 for sd,mask in [('l',x>=0),('r',x<0)]:
  for i,w in enumerate(EW,1):W[:,ix[f'ear{i}_{sd}']]+=ear*mask*w
  for i,w in enumerate(FW,1):W[:,ix[f'fore{i}_{sd}']]+=fore*mask*w
  for i,w in enumerate(HW,1):W[:,ix[f'hind{i}_{sd}']]+=hind*mask*w
 W=np.maximum(W,0);W/=W.sum(1,keepdims=True)
 ds,near=cKDTree(P).query(P,k=18);ker=np.exp(-(ds/.012)**2)*(ds<.025);ker/=ker.sum(1,keepdims=True)
 alpha=.45*(1-smooth(-.72,-.63,y))*smooth(.015,.09,ax)
 alpha=np.maximum(alpha,.5*smooth(-.66,-.46,y)*(1-smooth(-.28,-.06,y))*side)
 for _ in range(3):
  W=(1-alpha[:,None])*W+alpha[:,None]*np.sum(W[near]*ker[:,:,None],axis=1)
 idx=np.argsort(-W,axis=1)[:,:4];v=np.take_along_axis(W,idx,axis=1);discard=1-v.sum(1);v/=v.sum(1,keepdims=True)
 return idx.astype('<u2'),v.astype('<f4'),float(discard.max())
def qs(a=0,axis='x'):
 return Rotation.from_rotvec(np.eye(3)['xyz'.index(axis)]*a)
CLIPS={'idle':3.2,'sniff':1.7,'alert':1.45,'tail_flick':1.6,'startle_hop':.65}
def pose(clip,t):
 p=2*math.pi*t;k=math.sin(math.pi*t)**2;rot={n:Rotation.identity() for n in names};root=rest['root'].copy()
 if clip=='idle':
  rot['spine']=qs(.012*math.sin(p));rot['chest']=qs(.012*math.sin(p));rot['head']=qs(.025*math.sin(p));rot['jaw']=qs(.018*math.sin(5*p))
 elif clip=='sniff':
  rot['neck']=qs(.045*k);rot['head']=qs(.035*math.sin(4*p)*k);rot['jaw']=qs(.030*math.sin(7*p)*k)
 elif clip=='alert':
  rot['neck']=qs(-.085*k);rot['head']=qs(.20*math.sin(p),'y')
 elif clip=='startle_hop':
  air=max(0.,math.sin(math.pi*np.clip((t-.12)/.76,0,1))) if .12<t<.88 else 0.
  root[1]+=.057*air
  rot['root']=qs(-.075*math.sin(p)*air);rot['spine']=qs(-.055*air);rot['chest']=qs(.025*air);rot['head']=qs(.03*air)
  for sd in ('l','r'):
   rot['fore1_'+sd]=qs(-.13*air+.07*math.sin(p)*air)
   rot['fore2_'+sd]=qs(.14*air);rot['fore3_'+sd]=qs(-.05*air)
   rot['hind1_'+sd]=qs(.16*air);rot['hind2_'+sd]=qs(-.23*air)
   rot['hind3_'+sd]=qs(.14*air);rot['hind4_'+sd]=qs(-.07*air)
 for i in range(1,6):
  if clip=='tail_flick':
   rot['tail'+str(i)]=qs((.025+.024*i)*math.sin(p*2-i*.46)*k,'y')*qs((.015+.009*i)*math.sin(p*2-i*.6)*k)
  elif clip=='startle_hop':
   rot['tail'+str(i)]=qs((.025+.014*i)*math.sin(p-i*.3)*k)
  else:
   rot['tail'+str(i)]=qs((.009+.009*i)*math.sin(p-i*.35),'y')
 for sd,sg in [('l',1),('r',-1)]:
  if clip=='alert':
   rot['ear1_'+sd]=qs(sg*.13*k,'z')*qs(-sg*.13*math.sin(p),'y');rot['ear2_'+sd]=qs(.08*math.sin(p+sg*.5)*k)
  elif clip=='startle_hop':
   rot['ear1_'+sd]=qs(-.14*k);rot['ear2_'+sd]=qs(.08*k)
  else:
   rot['ear1_'+sd]=qs(sg*.06*math.sin(p+sg*.7),'z');rot['ear2_'+sd]=qs(.05*math.sin(2*p+sg*.4))
 return root,rot
def export(src,out,low,original):
 assert sha(original)==SOURCE_SHA,'wrong source'
 j,b=read(src);pr=j['meshes'][0]['primitives'][0];P=norm(arr(j,b,pr['attributes']['POSITION']));JO,W,discard=weights(P)
 pr['attributes']['POSITION']=put(j,b,P,'VEC3',5126,34962,True);pr['attributes']['JOINTS_0']=put(j,b,JO,'VEC4',5123,34962);pr['attributes']['WEIGHTS_0']=put(j,b,W,'VEC4',5126,34962)
 for m in j['materials']:
  m['pbrMetallicRoughness']['metallicFactor']=0.;m['pbrMetallicRoughness']['roughnessFactor']=.95;m['pbrMetallicRoughness'].pop('metallicRoughnessTexture',None)
  if 'normalTexture'in m:m['normalTexture']['scale']=.3
 if low:
  for im in j['images']:
   v=j['bufferViews'][im['bufferView']];o=v.get('byteOffset',0);img=Image.open(io.BytesIO(b[o:o+v['byteLength']])).convert('RGB');img.thumbnail((1024,1024),Image.Resampling.LANCZOS);f=io.BytesIO();img.save(f,format='JPEG',quality=92,subsampling=0);data=f.getvalue();b+=b'\0'*((-len(b))%4);im['bufferView']=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':len(b),'byteLength':len(data)});b+=data;im['mimeType']='image/jpeg'
 nodes=[{'name':n,'translation':local[n].tolist()} for n in names]
 for i,n in enumerate(names):
  children=[k for k,c in enumerate(names) if parents[c]==n]
  if children:nodes[i]['children']=children
 nodes.append({'name':'Red squirrel body','mesh':0,'skin':0});j['nodes']=nodes;j['scene']=0;j['scenes']=[{'nodes':[0,len(names)]}]
 inv=[]
 for n in names:
  M=np.eye(4);M[:3,3]=-rest[n];inv.append(M.T.flatten())
 j['skins']=[{'name':'RedSquirrel29','joints':list(range(len(names))),'skeleton':0,'inverseBindMatrices':put(j,b,inv,'MAT4',5126)}]
 j['animations']=[]
 for clip,dur in CLIPS.items():
  count=math.ceil(dur*30);ts=np.linspace(0,dur,count+1);qsamp={n:[] for n in names};roots=[]
  for t in np.linspace(0,1,count+1):
   root,R=pose(clip,float(t));roots.append(root)
   for n in names:
    q=R[n].as_quat()
    if qsamp[n] and np.dot(q,qsamp[n][-1])<0:q=-q
    qsamp[n].append(q)
  a={'name':clip,'samplers':[],'channels':[]};inp=put(j,b,ts[:,None],'SCALAR',5126,bounds=True)
  for k,n in enumerate(names):
   a['channels'].append({'sampler':len(a['samplers']),'target':{'node':k,'path':'rotation'}});a['samplers'].append({'input':inp,'output':put(j,b,qsamp[n],'VEC4',5126),'interpolation':'LINEAR'})
  a['channels'].append({'sampler':len(a['samplers']),'target':{'node':0,'path':'translation'}});a['samplers'].append({'input':inp,'output':put(j,b,roots,'VEC3',5126),'interpolation':'LINEAR'});j['animations'].append(a)
 write(out,j,b)
 receipt={'source_url':'https://mint.gg/free-3d-models/red-squirrel','source_sha256':sha(original),'tier_sha256':sha(src),'derived_sha256':sha(out),'license':'CC0 source, studio authored original rig/animation','bones':len(names),'triangles':j['accessors'][pr['indices']]['count']//3,'source_pose':'naturally seated upright on hind paws; five-bone bowed tail; startle hop is one-shot in-place, not normal gait','clips':CLIPS,'max_discarded_weight':discard,'raw_landmarks':raw}
 Path(str(out)+'.receipt.json').write_text(json.dumps(receipt,indent=2));print(receipt)

def material(src,dst):
 j,b=read(src);m=j['materials'][0]
 idx=m['pbrMetallicRoughness']['baseColorTexture']['index'];im=j['images'][j['textures'][idx]['source']]
 v=j['bufferViews'][im['bufferView']];o=v.get('byteOffset',0)
 p=np.array(Image.open(io.BytesIO(b[o:o+v['byteLength']])).convert('RGB'),float)/255
 r,g,bl=p.transpose(2,0,1)
 mask=smooth(0,1,(r-g-.035)/.22)*smooth(0,1,(r-bl-.045)/.26)
 Y=.2126*r+.7152*g+.0722*bl
 target=(.85*p+.15*Y[...,None])*np.array([.78,.83,.89])
 q=np.clip(p*(1-mask[...,None])+target*mask[...,None],0,1)
 f=io.BytesIO();Image.fromarray(np.uint8(q*255+.5)).save(f,format='JPEG',quality=95,subsampling=0);data=f.getvalue()
 b+=b'\0'*((-len(b))%4);im['bufferView']=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':len(b),'byteLength':len(data)});b+=data
 write(dst,j,b)
 receipt=json.loads(Path(str(src)+'.receipt.json').read_text());receipt['v1_source_sha256']=sha(src);receipt['derived_sha256']=sha(dst);receipt['material_revision']='subdued natural red-orange fur toward russet; near-neutral areas preserved; existing skin, mesh and animation buffer bytes unchanged';Path(str(dst)+'.receipt.json').write_text(json.dumps(receipt,indent=2))
 a,ab=read(src);c,cb=read(dst)
 for k in ('nodes','meshes','skins','animations','accessors'):assert a[k]==c[k]
 for v in a['bufferViews']:
  off=v.get('byteOffset',0);end=off+v['byteLength'];assert ab[off:end]==cb[off:end]
 print(dst,receipt['derived_sha256'],'all original data buffers retained exact')
if __name__=='__main__':
 if sys.argv[1]=='rig':export(Path(sys.argv[2]),Path(sys.argv[3]),'--low' in sys.argv,Path(sys.argv[4]))
 elif sys.argv[1]=='material':material(Path(sys.argv[2]),Path(sys.argv[3]))
 else:raise SystemExit('rig INPUT OUTPUT ORIGINAL [--low] or material INPUT OUTPUT')
