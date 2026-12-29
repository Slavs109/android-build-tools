"""Reconstruction of the verified V5 authoring logic after workspace loss.
Not byte-identical source/export guaranteed. Test regenerated assets.
Blender 4.3.2: blender -b -t 2 --python script -- holstein-cow.glb output [--mobile]
"""
import bpy,sys,json
import numpy as np
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
from math import sin,cos,pi,tau
args=sys.argv[sys.argv.index('--')+1:]
src=Path(args[0]).resolve();out=Path(args[1]).resolve();out.mkdir(parents=True,exist_ok=True);mobile='--mobile' in args
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=str(src));mesh=next(o for o in bpy.data.objects if o.type=='MESH')
bpy.ops.object.select_all(action='DESELECT');mesh.select_set(True);bpy.context.view_layer.objects.active=mesh;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
zmin=min(v.co.z for v in mesh.data.vertices)
for v in mesh.data.vertices:v.co.z-=zmin
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.000015);bpy.ops.object.mode_set(mode='OBJECT')
mesh.data.calc_loop_triangles();origtri=len(mesh.data.loop_triangles)
mod=mesh.modifiers.new('CowGeometryBudget','DECIMATE');mod.ratio=min(1,(2800 if mobile else 14000)/origtri);mod.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier=mod.name)
for im in bpy.data.images:
 if im.name in ('Render Result','Viewer Node') or not im.size[0] or not im.size[1]:continue
 cap=512 if mobile else 2048
 if max(im.size)>cap:
  ratio=cap/max(im.size);im.scale(round(im.size[0]*ratio),round(im.size[1]*ratio))
 if im.name.lower().startswith('diffuse'):
  px=np.empty(im.size[0]*im.size[1]*4,dtype=np.float32);im.pixels.foreach_get(px);px=px.reshape(-1,4)
  r,g,b=px[:,0],px[:,1],px[:,2]
  m=np.clip((g-b-.05)/.24,0,1)*np.clip((r-b-.07)/.30,0,1)*np.clip((g-.08)/.24,0,1)*np.clip((r-g+.16)/.16,0,1)
  for ic,col in enumerate((.13,.074,.045)):px[:,ic]=px[:,ic]*(1-m)+col*m
  im.pixels.foreach_set(px.ravel())
 if im.name.lower().startswith('orm'):
  px=np.empty(im.size[0]*im.size[1]*4,dtype=np.float32);im.pixels.foreach_get(px);px=px.reshape(-1,4)
  px[:,1]=np.maximum(px[:,1],.76);px[:,2]=0;im.pixels.foreach_set(px.ravel())
 if mobile or im.name.lower().startswith(("diffuse","orm")):im.update();im.pack()
B={
'root':((0,0,0),(0,0,.2),None),'body':((0,0,1.06),(0,-.22,1.12),'root'),
'hips':((0,.56,1.10),(0,.77,1.12),'body'),'chest':((0,-.28,1.13),(0,-.40,1.15),'body'),
'neck':((0,-.39,1.15),(0,-.64,1.35),'chest'),'head':((0,-.64,1.35),(0,-.90,1.21),'neck'),
'jaw':((0,-.73,1.23),(0,-.91,1.13),'head'),'ear_l':((.13,-.635,1.456),(.29,-.58,1.49),'head'),
'ear_r':((-.13,-.635,1.456),(-.29,-.58,1.49),'head'),'tail_base':((0,.838,1.19),(0,.91,.965),'hips'),
'tail_mid':((0,.91,.965),(0,.93,.725),'tail_base'),'tail_tip':((0,.93,.725),(0,.936,.48),'tail_mid'),'udder':((0,.59,.562),(0,.59,.39),'hips')}
legs={}
for side,s in [('l',1),('r',-1)]:
 def v(x,y,z):return (s*x,y,z)
 fore=[v(.185,-.272,.842),v(.178,-.215,.455),v(.177,-.212,.132),v(.183,-.242,.066),v(.184,-.292,.012)]
 hind=[v(.192,.661,.853),v(.195,.565,.657),v(.178,.763,.414),v(.179,.807,.133),v(.185,.763,.015)]
 for kind,points in [('fore',fore),('hind',hind)]:
  names=[kind+'_'+joint+'_'+side for joint in ('upper','lower','ankle','hoof')]
  for i,n in enumerate(names):B[n]=(points[i],points[i+1],('chest' if kind=='fore' else 'hips') if i==0 else names[i-1])
  legs[(kind,side)]=(names,[Vector(p) for p in points])
arm=bpy.data.armatures.new('BovineSkeleton');rig=bpy.data.objects.new('HolsteinRig',arm);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;mesh.select_set(False);rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name,(h,t,parent) in B.items():
 b=arm.edit_bones.new(name);b.head=h;b.tail=t
 if parent:b.parent=arm.edit_bones[parent]
 b.align_roll(Vector((0,0,1)) if abs((Vector(t)-Vector(h)).normalized().z)<.9 else Vector((0,1,0)))
bpy.ops.object.mode_set(mode='OBJECT');rest={b.name:b.matrix_local.copy() for b in arm.bones}
names=list(B);idx={n:i for i,n in enumerate(names)}
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def mix(a,b,t):
 out={}
 for n,w in a.items():out[n]=out.get(n,0)+w*(1-t)
 for n,w in b.items():out[n]=out.get(n,0)+w*t
 return {n:w for n,w in out.items() if w>1e-8}
def chain(p,knots):
 if p<=knots[0][0]:return {knots[0][1]:1}
 if p>=knots[-1][0]:return {knots[-1][1]:1}
 for (a,n),(b,m) in zip(knots,knots[1:]):
  if p<=b:
   t=smooth(a,b,p);return {n:1-t,m:t}
def weights(v):
 x,y,z=map(float,v);ax=abs(x);side='l' if x>0 else 'r'
 body=chain(y,[(-.38,'chest'),(-.05,'body'),(.27,'body'),(.62,'hips')])
 body=mix(body,chain(-y,[(.34,'chest'),(.52,'neck'),(.67,'head')]),(1-smooth(-.61,-.36,y))*smooth(.92,1.23,z))
 if y<-.59 and z>1.06:
  skull=(1-smooth(-.83,-.57,y))*smooth(1.02,1.20,z);jaw=(1-smooth(1.13,1.23,z))*(1-smooth(-.88,-.70,y))*.50
  body=mix(body,{'head':1-jaw,'jaw':jaw},skull)
 earmix=smooth(.145,.27,ax)*smooth(1.36,1.47,z)*(1-smooth(-.49,-.43,y))*smooth(-.79,-.69,y)
 if earmix>0:body=mix(body,{'ear_'+side:1},earmix)
 uddermix=smooth(.44,.55,y)*(1-smooth(.68,.74,y))*(1-smooth(.10,.16,ax))*(1-smooth(.49,.64,z))*smooth(.28,.35,z)
 if uddermix>0:body=mix(body,{'udder':1},uddermix)
 tailmask=smooth(.875,.920,y)*(1-smooth(.10,.15,ax))*smooth(.44,.49,z)
 if tailmask>0:
  tail=chain(z,[(.48,'tail_tip'),(.76,'tail_mid'),(1.08,'tail_base')])
  if z>1.02:tail=mix(tail,{'hips':1},smooth(1.03,1.23,z))
  body=mix(body,tail,tailmask)
  if tailmask>.995:return body
 threshold=.10+.055*smooth(.50,.85,z)
 fore=(1-smooth(.03,.18,y))*(1-smooth(.57,.96,z))*smooth(.025,threshold,ax)
 hind=smooth(.31,.49,y)*(1-smooth(.63,1.06,z))*smooth(.025,threshold,ax)*(1-uddermix)*(1-tailmask)
 if fore>=hind and fore>0:return mix(body,chain(z,[(.075,'fore_hoof_'+side),(.12,'fore_ankle_'+side),(.36,'fore_lower_'+side),(.70,'fore_upper_'+side)]),fore)
 if hind>0:return mix(body,chain(z,[(.075,'hind_hoof_'+side),(.34,'hind_ankle_'+side),(.55,'hind_lower_'+side),(.76,'hind_upper_'+side)]),hind)
 return body
groups={n:mesh.vertex_groups.new(name=n) for n in names}
pts=np.array([tuple(v.co)for v in mesh.data.vertices]);W=np.zeros((len(pts),len(names)),np.float32)
for v in mesh.data.vertices:
 for n,w in weights(v.co).items():W[v.index,idx[n]]=w
pairs=np.array([tuple(e.vertices)for e in mesh.data.edges],np.int32);ix=np.r_[pairs[:,0],pairs[:,1]];jx=np.r_[pairs[:,1],pairs[:,0]]
strength=np.tile(1/(.005+np.linalg.norm(pts[pairs[:,0]]-pts[pairs[:,1]],axis=1)),2).astype(np.float32)
degree=np.bincount(ix,weights=strength,minlength=len(pts)).astype(np.float32)
for _ in range(5 if mobile else 10):
 nxt=np.zeros_like(W);np.add.at(nxt,ix,W[jx]*strength[:,None]);nxt/=np.maximum(degree[:,None],1e-9);W=W*.50+nxt*.50
unweighted=0
for i,w in enumerate(W):
 keep=np.argsort(w)[-4:];total=float(w[keep].sum())
 if total<=1e-9:unweighted+=1;groups['body'].add([i],1,'REPLACE');continue
 for j in keep:
  if w[j]>1e-8:groups[names[j]].add([i],float(w[j]/total),'REPLACE')
mesh.parent=rig;mesh.modifiers.new('BovineSkin','ARMATURE').object=rig;rig.animation_data_create()
def align_pose(name,hd,tl):
 hd=Vector(hd);tl=Vector(tl);d=(tl-hd).normalized();rest_dir=(Vector(B[name][1])-Vector(B[name][0])).normalized()
 q=rest_dir.rotation_difference(d)@rest[name].to_quaternion();rig.pose.bones[name].matrix=Matrix.LocRotScale(hd,q,Vector((1,1,1)))
 bpy.context.view_layer.update();err=(rig.pose.bones[name].head-hd).length
 if err>.001:raise RuntimeError(f'Pose propagation failed {name} {err}')
def reset_pose():
 for pb in rig.pose.bones:pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion();pb.location=(0,0,0);pb.scale=(1,1,1)
def axis_delta(name,angle,axis=(1,0,0),offset=(0,0,0)):
 pb=rig.pose.bones[name];q=rest[name].to_quaternion().inverted();pb.rotation_quaternion=Quaternion(q@Vector(axis),angle);pb.location=q@Vector(offset)
def key_all(frame):
 for p in rig.pose.bones:
  p.keyframe_insert('rotation_quaternion',frame=frame);p.keyframe_insert('location',frame=frame);p.keyframe_insert('scale',frame=frame)
def fabrik(p,goal):
 p=[x.copy() for x in p];length=[(p[i+1]-p[i]).length for i in range(len(p)-1)];root=p[0].copy();goal=goal.copy();d=(goal-root).length;reach=sum(length)
 if d>reach-.0008:goal=root+(goal-root).normalized()*(reach-.0008)
 for _ in range(12):
  p[-1]=goal.copy()
  for i in range(len(p)-2,-1,-1):p[i]=p[i+1]+(p[i]-p[i+1]).normalized()*length[i]
  p[0]=root.copy()
  for i,l in enumerate(length):p[i+1]=p[i]+(p[i+1]-p[i]).normalized()*l
 return p
def hoof(path,points,target_y,lift,shift):
 hd=[p+Vector(shift) for p in points]
 if path[0].startswith('fore'):
  actual=fabrik(hd[:3],Vector((points[2].x,target_y,points[2].z+lift)))
  align_pose(path[0],actual[0],actual[1]);align_pose(path[1],actual[1],actual[2])
  p3=actual[2]+(points[3]-points[2]);p4=p3+(points[4]-points[3])
  if lift>.01:p3=actual[2]+Quaternion(Vector((1,0,0)),.17*sin(lift*10))@(points[3]-points[2]);p4=p3+(points[4]-points[3])
  align_pose(path[2],actual[2],p3);align_pose(path[3],p3,p4)
 else:
  actual=fabrik(hd[:4],Vector((points[3].x,target_y,points[3].z+lift)))
  for i in range(3):align_pose(path[i],actual[i],actual[i+1])
  p4=actual[-1]+(points[4]-points[3]);align_pose(path[3],actual[-1],p4)
def action(name):
 ac=bpy.data.actions.new(name);ac.use_fake_user=True;rig.animation_data.action=ac;reset_pose();return ac
def gait(name,frames,stride,stance,peak,trot):
 ac=action(name)
 for f in range(frames+1):
  scene.frame_set(f);reset_pose();phase=f/frames
  bob=.008*cos(tau*phase*(2 if trot else 4));shift=(0.,0.,-.058+bob if trot else -.043+bob)
  axis_delta('body',0,offset=shift);axis_delta('neck',.028*sin(tau*phase*2));axis_delta('head',.016*cos(tau*phase*2));axis_delta('tail_mid',.12*sin(tau*phase),axis=(0,1,0));axis_delta('udder',.025*sin(tau*phase*2),axis=(0,1,0));bpy.context.view_layer.update()
  for (kind,side),(path,points) in legs.items():
   i=0 if side=='l' else 1
   offset=(i+(1 if kind=='hind' else 0))*.5 if trot else i*.5+(.25 if kind=='fore' else 0)
   q=(phase+offset)%1.0
   if q<stance:dy=-stride*.5+stride*q/stance;lift=0.
   else:
    u=(q-stance)/(1-stance);sm=u*u*(3-2*u);dy=stride*.5-stride*sm;lift=peak*sin(pi*u)**1.5
   ankle=points[2] if kind=='fore' else points[3]
   hoof(path,points,ankle.y+dy,lift+(.018 if trot and kind=='fore' else 0),shift)
  key_all(f)
 for fc in ac.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
gait('walk',45,.52,.68,.079,False);gait('trot',27,.46,.55,.12,True)
for name,frames in [('idle',96),('graze',112),('drink',94),('alert',60),('tail_swish',72),('stand_rest',120)]:
 ac=action(name)
 for f in range(frames+1):
  scene.frame_set(f);reset_pose();u=f/frames;s=sin(pi*u)**2
  if name in ('idle','stand_rest'):
   axis_delta('neck',.021*sin(tau*u));axis_delta('head',.025*sin(tau*u*.9),axis=(0,0,1));axis_delta('jaw',.018*(1-cos(tau*u*6)));axis_delta('ear_l',.07*sin(tau*u*3),axis=(0,1,0));axis_delta('ear_r',-.045*sin(tau*u*3+.2),axis=(0,1,0))
  elif name in ('graze','drink'):
   s=smooth(0,.30,u)*(1-smooth(.70,1,u));a=s*(.16 if name=='graze' else .10)
   axis_delta('body',a,offset=(0,.015*s,-.07*s if name=='graze' else -.04*s));bpy.context.view_layer.update()
   for (kind,side),(path,points) in legs.items():
    parent=rig.pose.bones[path[0]].parent;base=parent.matrix@rest[parent.name].inverted()
    if kind=='fore':
     hd=[base@p for p in points];actual=fabrik(hd[:3],points[2].copy())
     align_pose(path[0],actual[0],actual[1]);align_pose(path[1],actual[1],actual[2])
     p3=actual[2]+(points[3]-points[2]);p4=p3+(points[4]-points[3]);align_pose(path[2],actual[2],p3);align_pose(path[3],p3,p4)
    else:
     hd=[base@p for p in points];actual=fabrik(hd[:4],points[3])
     for i in range(3):align_pose(path[i],actual[i],actual[i+1])
     p4=actual[-1]+(points[4]-points[3]);align_pose(path[3],actual[-1],p4)
   axis_delta('neck',(1.42 if name=='graze' else 1.38)*s,offset=(0,-.035*s,-.08*s));axis_delta('head',(-.30 if name=='graze' else -.24)*s);axis_delta('jaw',(.08 if name=='graze' else .04)*s*max(0,sin(tau*u*8)))
  elif name=='alert':
   axis_delta('neck',-.10*s);axis_delta('head',-.10*s,axis=(0,0,1));axis_delta('ear_l',.12*s,axis=(0,1,0));axis_delta('ear_r',-.12*s,axis=(0,1,0))
  elif name=='tail_swish':
   axis_delta('tail_base',.17*sin(tau*u*2),axis=(0,1,0));axis_delta('tail_mid',.20*sin(tau*u*2-.2),axis=(0,1,0));axis_delta('tail_tip',.16*sin(tau*u*2-.5),axis=(0,1,0))
  key_all(f)
 for fc in ac.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
summary={}
for ac in bpy.data.actions:
 rig.animation_data.action=ac;lo,hi=map(int,ac.frame_range);raw=[]
 for f in range(lo,hi+1):
  scene.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();ev=mesh.evaluated_get(dg);dm=ev.to_mesh();bottom=min((ev.matrix_world@v.co).z for v in dm.vertices);ev.to_mesh_clear();raw.append(bottom)
  r=rig.pose.bones['root'];r.location+=rest['root'].to_quaternion().inverted()@Vector((0,0,.006-bottom));r.keyframe_insert('location',frame=f)
 summary[ac.name]={'frames':hi-lo+1,'duration':(hi-lo)/30,'raw_floor_min':min(raw),'raw_floor_max':max(raw)}
rig.animation_data.action=None;reset_pose();scene.frame_set(0);mesh.data.calc_loop_triangles()
summary['_asset']={'source_triangles':origtri,'triangles':len(mesh.data.loop_triangles),'vertices':len(mesh.data.vertices),'bones':len(B),'unweighted':unweighted,'clips':sorted(a.name for a in bpy.data.actions),'female_only':True,'nominal_walk_mps':.52/(1.5*.68),'nominal_trot_mps':.46/(.9*.55)}
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);mesh.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(out/'cow-candidate.glb'),export_format='GLB',use_selection=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_optimize_animation_size=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'cow-candidate.blend'));(out/'authoring-evidence.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary['_asset'])
