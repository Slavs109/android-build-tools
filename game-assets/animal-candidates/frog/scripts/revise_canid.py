#!/usr/bin/env python3
"""Reversible, deterministic canid anatomy/coat revision of studio-owned rigged wolf.

Edits bound mesh vertices, eyelid and eye meshes, normals using analytic deformation
Jacobian; original joints, inverse bind matrices, weights, UVs, index topology,
animation keys and native clip names stay byte-identical. Coat is actual UV-baked
world-coordinate fur shading, not projection of generated artwork or an overlay.
"""
from pathlib import Path
import hashlib,json,struct,sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from prepare_candidates import read,write,texture

D={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'};DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def arr(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dt=np.dtype(D[a['componentType']]);d=DIM[a['type']];off=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',dt.itemsize*d)
 return np.ndarray((a['count'],d),dtype=dt,buffer=b,offset=off,strides=(stride,dt.itemsize)).copy()
def append_array(j,b,data,kind='VEC3',target=34962):
 f=np.ascontiguousarray(data,dtype='<f4');b+=b'\0'*((-len(b))%4);offset=len(b);raw=f.tobytes();b+=raw
 vi=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(raw),'target':target});i=len(j['accessors']);j['accessors'].append({'bufferView':vi,'componentType':5126,'count':len(f),'type':kind,'min':f.min(0).tolist(),'max':f.max(0).tolist()});return i

def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0.,1.);return t*t*(3-2*t)
def g(x,c,s):return np.exp(-((x-c)/s)**2)

# glTF coordinates +Z forward. The three meshes share exact bind coordinates.
# Changes around eye socket use well-defined regions, not global nonuniform scale.
EYE=np.array([.0735,.7703,.4750])
def body_warp(P):
 x,y,z=P.T.copy(); ax=np.abs(x); sx=np.sign(x)
 # Distinct forequarters/neck ruff and compact loin, without touching paw positions.
 above=smooth(.26,.48,y);shoulder=g(z,.18,.25)*g(y,.57,.17);ruff=g(z,.31,.15)*g(y,.64,.13)
 loin=g(z,-.16,.17)*g(y,.56,.14);hips=g(z,-.32,.20)*g(y,.52,.13)
 x*=1+above*(.14*shoulder+.25*ruff-.09*loin+.04*hips)
 y-=.035*g(z,.24,.18)*g(y,.48,.095)*smooth(.30,.42,y)  # chest volume/ribcage
 # Tiny sculpted collar volume (shallow shape variation, no detached haircards).
 crest=ruff*smooth(.05,.12,ax);x+=sx*.006*crest*(.65+.35*np.sin(z*78+y*53))
 # Head shape: lower forehead crown, defined cheek and angular muzzle.
 cran=smooth(.29,.46,z)*g(y,.81,.105)
 y-=.037*cran*smooth(.785,.89,y)
 # The source triangular ear tips are dog-like; a shorter broader upper ear
 # profile and softer crown match mature wolf proportions.
 ear=smooth(.85,.98,y)*smooth(.25,.38,z); y-=.045*ear; x*=1+.045*ear
 x*=1-.105*cran*g(y,.82,.085)
 cheek=g(z,.43,.10)*g(y,.69,.055);x*=1-.10*cheek
 muzzle=smooth(.48,.64,z)*g(y,.70,.085);x*=1+.065*muzzle
 # The back half of the muzzle comes down slightly: calmer line, less smile.
 y-=.011*g(z,.505,.050)*g(y,.680,.025)
 # More integrated upper orbital arch, so eye shape is never separate googly globe.
 brow=g(ax,.080,.028)*g(y,.792,.019)*g(z,.476,.036)
 x+=sx*.0022*brow;y-=.0018*brow
 # Narrow lower leg shafts above paws; slightly more articulated hind hock contour.
 leg=(1-smooth(.30,.42,y))*smooth(.06,.12,y)
 local_center=sx*.106; x=local_center+(x-local_center)*(1-.11*leg) if False else x+(local_center-x)*.11*leg
 hind=(1-smooth(-.19,-.05,z))*g(y,.195,.070)*smooth(.055,.10,y)
 z-=.020*hind
 # Fuller taper and longer low-hanging tail, rooted at the original tail joints.
 tail=(1-smooth(-.47,-.34,z)); tip=(1-smooth(-.71,-.48,z)); tail_band=tail*g(y,.45,.17)
 x*=1+.30*tail_band*(1-.25*tip)
 y=.45+(y-.45)*(1+.12*tail_band)-.042*tip
 z-=.060*tip
 return np.column_stack([x,y,z])

def eye_local(P,lid=False):
 """Compress the exposed sphere/lid to a short elliptical lens without moving iris UV."""
 P=np.array(P,copy=True);sx=np.sign(P[:,0]);center=np.column_stack([sx*EYE[0],np.full(len(P),EYE[1]),np.full(len(P),EYE[2])]);d=P-center
 d[:,0]*=.96;d[:,1]*=.80;d[:,2]*=.98
 target=center+d
 # Recess a tiny amount in the skull, keeping front of iris readable.
 target[:,0]+=sx*.0023;target[:,2]+=.0022;target[:,1]-=.0010
 if lid:
  # Only UV-solid lid region, smoothly fall off away from orbital ellipse.
  r=np.linalg.norm((P-center)/np.array([.045,.035,.046]),axis=1)
  blend=(1-smooth(.90,1.45,r))[:,None];return P+(target-P)*blend
 return target

def deform(P,role):
 if role=='eyes':return body_warp(eye_local(P))
 if role=='solids':return body_warp(eye_local(P,True))
 return body_warp(P)

def normals(P,N,role):
 eps=1e-4;F=deform(P,role);J=np.empty((len(P),3,3))
 for i in range(3):
  p=P.copy();p[:,i]+=eps;J[:,:,i]=(deform(p,role)-F)/eps
 determinant=np.linalg.det(J);assert np.all(determinant>.02),determinant.min()
 M=np.linalg.inv(J).transpose(0,2,1);n=(M@N[:,:,None])[:,:,0];n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
 return F,n,determinant

def raster_coat(j,b,original_positions,new_positions,role,source_texture,dest):
 prim=j['meshes'][0]['primitives'][0];uv=arr(j,b,prim['attributes']['TEXCOORD_0']);ind=arr(j,b,prim['indices']).reshape(-1,3)
 tex=np.asarray(Image.open(source_texture).convert('RGB'),dtype=np.float64)/255;h,w=tex.shape[:2]
 out=tex.copy(); ok=np.zeros((h,w),bool)
 for tri in ind:
  ps=new_positions[tri];orig=original_positions[tri];a,bp,c=uv[tri]*np.array([w-1,h-1]);xmin=max(0,int(np.floor(min(a[0],bp[0],c[0]))));xmax=min(w-1,int(np.ceil(max(a[0],bp[0],c[0]))));ymin=max(0,int(np.floor(min(a[1],bp[1],c[1]))));ymax=min(h-1,int(np.ceil(max(a[1],bp[1],c[1]))));
  if xmax<xmin or ymax<ymin:continue
  yy,xx=np.mgrid[ymin:ymax+1,xmin:xmax+1];den=(bp[1]-c[1])*(a[0]-c[0])+(c[0]-bp[0])*(a[1]-c[1]);
  if abs(den)<1e-9:continue
  u=((bp[1]-c[1])*(xx-c[0])+(c[0]-bp[0])*(yy-c[1]))/den;v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;t=1-u-v; inside=(u>=-.035)&(v>=-.035)&(t>=-.035)
  pos=u[:,:,None]*orig[0]+v[:,:,None]*orig[1]+t[:,:,None]*orig[2];x,y,z=pos.transpose(2,0,1);ax=np.abs(x)
  # Natural coat: deep dorsal saddle, warm brown-grey sides, cream grey chest.
  saddle=smooth(.56,.76,y)*(1-smooth(.31,.50,z))*(1-smooth(.075,.16,ax));belly=1-smooth(.41,.57,y);leg=(1-smooth(.24,.45,y))
  flank=np.array([.37,.34,.30]);dark=np.array([.215,.205,.194]);light=np.array([.60,.56,.49]);tan=np.array([.45,.40,.33])
  col=flank+(dark-flank)*saddle[:,:,None];col=col+(light-col)*(belly*.68)[:,:,None];col=col+(tan-col)*(leg*.75)[:,:,None]
  # Muzzle retains muted pale underjaw; dark, small orbital pigment plus brow.
  face=smooth(.34,.55,z);under=g(y,.67,.05)*face;col=col+(np.array([.50,.47,.42])-col)*(under*.70)[:,:,None]
  orbit=g(ax,.074,.034)*g(y,.767,.040)*g(z,.476,.061)
  col=col+(np.array([.20,.18,.15])-col)*(.76*orbit)[:,:,None]
  # Organic longitudinal coat strand breakup. Coordinates on the real mesh
  # agree across UV islands; phases are irregular, no repeating tile checker.
  legmask=1-smooth(.22,.36,y);flow=z*(1-legmask)+y*legmask;cross=y*(1-legmask)+z*legmask+x*.72
  f1=np.sin(cross*1190+np.sin(flow*180+x*120)*1.6);f2=np.sin(cross*2340+flow*290+np.cos(x*670)*1.9);f3=np.sin(cross*561-flow*104);mott=np.sin(z*41+y*21+x*56)*np.sin(x*27-y*31+z*19)
  grain=.027*f1+.019*f2+.022*f3+.020*mott
  col=np.clip(col+grain[:,:,None],0,1)
  orig_tex=tex[ymin:ymax+1,xmin:xmax+1]
  # Preserve actual nose and jaw slit, but soften exaggerated baked rear smile
  # and bright artificial forehead glints with shape-linked replacement blend.
  nose=smooth(.600,.655,z)*g(ax,0,.04)*g(y,.71,.06)
  mouth=smooth(.51,.57,z)*g(y,.667,.018)
  mask=np.clip(.54+.27*orbit+.18*g(y,.82,.048)*face,0,.84)*(1-.91*nose)*(1-.66*mouth)
  mask=np.maximum(mask,.91*g(y,.690,.039)*g(z,.515,.052)*face*(1-nose))
  cur=orig_tex*(1-mask[:,:,None])+col*mask[:,:,None]
  area=out[ymin:ymax+1,xmin:xmax+1];area[inside]=cur[inside];ok[ymin:ymax+1,xmin:xmax+1]|=inside
 # Pad new pixel edges across 4px atlas gutter (preserve unrelated unmapped pixels).
 dist,nearest=distance_transform_edt(~ok,return_indices=True);pad=(~ok)&(dist<=5.0);out[pad]=out[nearest[0][pad],nearest[1][pad]]
 Image.fromarray(np.round(np.clip(out,0,1)*255).astype(np.uint8)).save(dest,compress_level=6)
 return int(ok.sum()),int(pad.sum())

def main():
 src=Path(sys.argv[1]);textures=Path(sys.argv[2]);dst=Path(sys.argv[3]);dst.parent.mkdir(parents=True,exist_ok=True);j,b=read(src);original,_=read(src); report={}
 orig_body=None;new_body=None
 for i,role in enumerate(['body','eyes','solids']):
  prim=j['meshes'][i]['primitives'][0];pos=arr(j,b,prim['attributes']['POSITION']).astype('float64');nor=arr(j,b,prim['attributes']['NORMAL']).astype('float64');new,norm,det=normals(pos,nor,role)
  moved=np.linalg.norm(new-pos,axis=1);assert moved.max()<.18 and np.all(np.isfinite(new))
  if i==0:orig_body=pos;new_body=new
  prim['attributes']['POSITION']=append_array(j,b,new);prim['attributes']['NORMAL']=append_array(j,b,norm)
  report[role]={'vertices':len(pos),'mean_displacement_m':float(moved.mean()),'max_displacement_m':float(moved.max()),'jacobian_min':float(det.min()),'bounds_before':[pos.min(0).tolist(),pos.max(0).tolist()],'bounds_after':[new.min(0).tolist(),new.max(0).tolist()]}
 color=dst.with_suffix('.pelt.png');coverage,pad=raster_coat(j,b,orig_body,new_body,'body',textures/'wolf_color.webp',color)
 j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']=texture(j,b,color); j['materials'][0]['normalTexture']['scale']=.57;j['materials'][0]['pbrMetallicRoughness']['baseColorFactor']=[.93,.94,.95,1.0];j['materials'][0]['pbrMetallicRoughness']['roughnessFactor']=1
 j['materials'][1]['pbrMetallicRoughness']['baseColorFactor']=[.33,.29,.21,1.0];j['materials'][1]['pbrMetallicRoughness']['roughnessFactor']=.62
 assert original['animations']==j['animations'] and original['skins']==j['skins']
 for i in range(3):
  a=original['meshes'][i]['primitives'][0];d=j['meshes'][i]['primitives'][0];assert a['indices']==d['indices'];assert all(a['attributes'][k]==d['attributes'][k] for k in ('JOINTS_0','WEIGHTS_0','TEXCOORD_0'))
 write(dst,j,b);print(json.dumps({'source':str(src),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'derived_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'original_skin_animations_native_names_indices_joint_weights_uvs_preserved':True,'actual_geometry_revision':report,'uv_painted_texels':coverage,'uv_pad_texels':pad,'texture':str(color)},indent=2))
if __name__=='__main__':main()
