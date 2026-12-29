"""Studio plantigrade bear rig on CC0 Mint Grizzly static source.
Bear weight-bearing paw anatomy and original low-speed four-beat gait.
Flat-floor target animation, not runtime IK. Blender 4.3 only."""
import bpy,sys,math,json
import numpy as np
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
from math import sin,cos,pi,tau
args=sys.argv[sys.argv.index('--')+1:];src=Path(args[0]).resolve();out=Path(args[1]).resolve();out.mkdir(parents=True,exist_ok=True)
mobile='--mobile' in args
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=str(src));mesh=next(o for o in bpy.data.objects if o.type=='MESH')
bpy.ops.object.select_all(action='DESELECT');mesh.select_set(True);bpy.context.view_layer.objects.active=mesh;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
zmin=min(v.co.z for v in mesh.data.vertices)
for v in mesh.data.vertices:v.co.z-=zmin
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.000015);bpy.ops.object.mode_set(mode='OBJECT')
mesh.data.calc_loop_triangles();origtri=len(mesh.data.loop_triangles)
target=3000 if mobile else 14000
mod=mesh.modifiers.new('BearGeometryBudget','DECIMATE');mod.ratio=min(1,target/origtri);mod.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier=mod.name)
for im in bpy.data.images:
 if im.name in ('Render Result','Viewer Node') or not im.size[0] or not im.size[1]:continue
 cap=512 if mobile else 2048
 if max(im.size)>cap:
  ratio=cap/max(im.size); im.scale(round(im.size[0]*ratio),round(im.size[1]*ratio))
 if im.name.lower().startswith('orm'):
  px=np.empty(im.size[0]*im.size[1]*4,dtype=np.float32);im.pixels.foreach_get(px);px=px.reshape(-1,4)
  px[:,1]=np.maximum(px[:,1],.76);px[:,2]=0
  im.pixels.foreach_set(px.ravel())
 if mobile or im.name.lower().startswith("orm"):
  im.update();im.pack()

# Exact measured standing source landmarks, +Z up, -Y forward.
B={
'root':((0,0,0),(0,0,.2),None),
'body':((0,.22,1.02),(0,-.20,1.13),'root'),
'hips':((0,.58,.98),(0,.79,.93),'body'),
'chest':((0,-.18,.99),(0,-.39,1.13),'body'),
'neck':((0,-.38,1.13),(0,-.58,1.03),'chest'),
'head':((0,-.58,1.03),(0,-.85,.93),'neck'),
'jaw':((0,-.66,.93),(0,-.9,.86),'head'),
'ear_l':((.11,-.61,1.26),(.19,-.59,1.39),'head'),
'ear_r':((-.11,-.61,1.26),(-.19,-.59,1.39),'head'),
'tail':((0,.83,.86),(0,.96,.68),'hips')
}
legs={}
for side,sg in [('l',1),('r',-1)]:
 def v(x,y,z):return (sg*x,y,z)
 fore=[v(.35,-.18,.98),v(.38,-.13,.53),v(.35,-.18,.16),v(.35,-.34,.027)]
 hind=[v(.29,.59,.94),v(.27,.49,.56),v(.24,.65,.16),v(.24,.47,.028)]
 for kind,points in [('fore',fore),('hind',hind)]:
  names=[kind+'_'+joint+'_'+side for joint in ('upper','lower','paw')]
  for i,n in enumerate(names):
   B[n]=(points[i],points[i+1],('chest' if kind=='fore' else 'hips') if i==0 else names[i-1])
  legs[(kind,side)]=(names,[Vector(p) for p in points])
arm=bpy.data.armatures.new('UrsidSkeleton');rig=bpy.data.objects.new('GrizzlyRig',arm);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;mesh.select_set(False);rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name,(h,t,parent) in B.items():
 b=arm.edit_bones.new(name);b.head=h;b.tail=t
 if parent:b.parent=arm.edit_bones[parent]
 # X transverse aligns consistent anatomical sagittal axis; zero local rest roll enough.
 b.align_roll(Vector((0,0,1)) if abs((Vector(t)-Vector(h)).normalized().z)<.9 else Vector((0,1,0)))
bpy.ops.object.mode_set(mode='OBJECT')
rest={b.name:b.matrix_local.copy() for b in arm.bones}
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
 return {knots[-1][1]:1}

def weights(v):
 x,y,z=map(float,v);ax=abs(x);side='l' if x>0 else 'r'
 body=chain(y,[(-.30,'chest'),(0,'body'),(.30,'body'),(.63,'hips')])
 neckmix=(1-smooth(-.62,-.34,y))*smooth(.56,.87,z)
 body=mix(body,chain(-y,[(.32,'chest'),(.48,'neck'),(.66,'head')]),neckmix)
 if y<-.64:
  skull=(1-smooth(-.86,-.63,y))
  jaw=(1-smooth(.86,.96,z))*(1-smooth(-.91,-.68,y))*.45
  body=mix(body,{'head':1-jaw,'jaw':jaw},skull)
 earmix=smooth(.09,.18,ax)*smooth(1.24,1.38,z)*(1-smooth(-.48,-.41,y))*smooth(-.78,-.65,y)
 if earmix>0:body=mix(body,{'ear_'+side:1},earmix)
 tailmask=smooth(.87,.93,y)*(1-smooth(.12,.21,ax))*(1-smooth(.90,1.03,z))
 if tailmask>0:body=mix(body,{'tail':1},tailmask)
 # Paw soles are plantigrade and must stay rigid. Blend wrist joint,
 # elbow/shoulder into broad body separately. No horse hoof target.
 threshold=.12+.16*smooth(.42,.90,z)
 fore=(1-smooth(.08,.22,y))*(1-smooth(.67,1.13,z))*smooth(.055,threshold,ax)
 hind=smooth(.29,.43,y)*(1-smooth(.66,1.03,z))*smooth(.035,threshold,ax)*(1-tailmask)
 if fore>=hind and fore>0:
  part=chain(z,[(.11,'fore_paw_'+side),(.22,'fore_lower_'+side),(.45,'fore_lower_'+side),(.73,'fore_upper_'+side)])
  return mix(body,part,fore)
 if hind>0:
  part=chain(z,[(.11,'hind_paw_'+side),(.22,'hind_lower_'+side),(.41,'hind_lower_'+side),(.67,'hind_upper_'+side)])
  return mix(body,part,hind)
 return body
groups={n:mesh.vertex_groups.new(name=n) for n in names}
pts=np.array([tuple(v.co)for v in mesh.data.vertices]);W=np.zeros((len(pts),len(names)),np.float32)
for v in mesh.data.vertices:
 for n,w in weights(v.co).items():W[v.index,idx[n]]=w
# Gentle smoothing on connected welded mesh, preserving region separation.
pairs=np.array([tuple(e.vertices)for e in mesh.data.edges],np.int32)
ix=np.r_[pairs[:,0],pairs[:,1]];jx=np.r_[pairs[:,1],pairs[:,0]]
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
mesh.parent=rig;mesh.modifiers.new('UrsidSkin','ARMATURE').object=rig
rig.animation_data_create()
# Set native pose as actual global (armature-space) bone segment alignment.
def align_pose(name,hd,tl):
 hd=Vector(hd);tl=Vector(tl);d=(tl-hd).normalized()
 rest_dir=(Vector(B[name][1])-Vector(B[name][0])).normalized()
 q=rest_dir.rotation_difference(d)@rest[name].to_quaternion()
 rig.pose.bones[name].matrix=Matrix.LocRotScale(hd,q,Vector((1,1,1)))
 bpy.context.view_layer.update()
 err=(rig.pose.bones[name].head-hd).length
 if err>.001:raise RuntimeError(f'Pose matrix propagation failed {name} {err}')
def reset_pose():
 for pb in rig.pose.bones:
  pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion();pb.location=(0,0,0);pb.scale=(1,1,1)
def axis_delta(name,angle,axis=(1,0,0),offset=(0,0,0)):
 pb=rig.pose.bones[name];q=rest[name].to_quaternion().inverted();pb.rotation_quaternion=Quaternion(q@Vector(axis),angle);pb.location=q@Vector(offset)
def key_all(frame):
 for p in rig.pose.bones:
  p.keyframe_insert('rotation_quaternion',frame=frame);p.keyframe_insert('location',frame=frame);p.keyframe_insert('scale',frame=frame)
# FABRIK on actual sagittal leg joints seeded with naturally bent cow stifle /
# hock shape. End targets prescribed by four-beat stance/swing motion.
def fabrik(p,goal):
 p=[x.copy() for x in p];length=[(p[i+1]-p[i]).length for i in range(len(p)-1)]
 root=p[0].copy();goal=goal.copy()
 d=(goal-root).length;reach=sum(length)
 if d>reach-.0008:goal=root+(goal-root).normalized()*(reach-.0008)
 for _ in range(12):
  p[-1]=goal.copy()
  for i in range(len(p)-2,-1,-1):
   p[i]=p[i+1]+(p[i]-p[i+1]).normalized()*length[i]
  p[0]=root.copy()
  for i,l in enumerate(length):p[i+1]=p[i]+(p[i+1]-p[i]).normalized()*l
 return p

def paw(path,points,target_y,lift,shift):
 hd=[p+Vector(shift) for p in points]
 actual=fabrik(hd[:3],Vector((points[2].x,target_y,points[2].z+lift)))
 align_pose(path[0],actual[0],actual[1]);align_pose(path[1],actual[1],actual[2])
 # Plantigrade sole stays flat during support, minimal lift during swing.
 distal=points[3]-points[2]
 align_pose(path[2],actual[2],actual[2]+distal)
def action(name):
 ac=bpy.data.actions.new(name);ac.use_fake_user=True;rig.animation_data.action=ac;reset_pose();return ac
def gait(frames=48,stride=.36,stance=.72,peak=.065):
 ac=action('walk')
 for f in range(frames+1):
  scene.frame_set(f);reset_pose();phase=f/frames
  bob=.009*cos(tau*phase*4)
  shift=(0,0,-.055+bob)
  axis_delta('body',0,offset=shift)
  axis_delta('neck',.025*sin(tau*phase*2));axis_delta('head',.020*cos(tau*phase*2))
  bpy.context.view_layer.update()
  for (kind,side),(path,points) in legs.items():
   i=0 if side=='l' else 1
   offset=i*.5+(.25 if kind=='fore' else 0)
   q=(phase+offset)%1.0
   if q<stance:
    dy=-stride*.5+stride*q/stance;lift=0.
   else:
    u=(q-stance)/(1-stance);sm=u*u*(3-2*u);dy=stride*.5-stride*sm;lift=peak*sin(pi*u)**1.5
   paw(path,points,points[2].y+dy,lift,shift)
  key_all(f)
 for fc in ac.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
gait()
for name,frames in [('idle',96),('alert',60),('sniff',84)]:
 ac=action(name)
 for f in range(frames+1):
  scene.frame_set(f);reset_pose();u=f/frames;s=sin(pi*u)**2
  if name=='idle':
   axis_delta('neck',.019*sin(tau*u));axis_delta('head',.017*sin(tau*u))
   axis_delta('ear_l',.05*sin(tau*u*2),axis=(0,1,0));axis_delta('ear_r',-.04*sin(tau*u*2),axis=(0,1,0))
  elif name=='alert':
   axis_delta('neck',-.10*s);axis_delta('head',-.12*s,axis=(0,0,1));axis_delta('ear_l',.10*s,axis=(0,1,0));axis_delta('ear_r',-.10*s,axis=(0,1,0))
  elif name=='sniff':
   axis_delta('neck',.14*s);axis_delta('head',.08*s);axis_delta('jaw',.015*s*max(0,sin(tau*u*7)))
  key_all(f)
 for fc in ac.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
# Measure each actual deformed frame and correct root only. Gait FK pose
# positions remain enforceable independent real terrain IK after integration.
summary={}
for ac in bpy.data.actions:
 rig.animation_data.action=ac;lo,hi=map(int,ac.frame_range);raw=[]
 for f in range(lo,hi+1):
  scene.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();ev=mesh.evaluated_get(dg);dm=ev.to_mesh()
  bottom=min((ev.matrix_world@v.co).z for v in dm.vertices);ev.to_mesh_clear();raw.append(bottom)
  r=rig.pose.bones['root'];r.location+=rest['root'].to_quaternion().inverted()@Vector((0,0,.006-bottom));r.keyframe_insert('location',frame=f)
 summary[ac.name]={'frames':hi-lo+1,'duration':(hi-lo)/30,'raw_floor_min':min(raw),'raw_floor_max':max(raw)}
 print(ac.name,summary[ac.name],flush=True)
rig.animation_data.action=None;reset_pose();scene.frame_set(0)
mesh.data.calc_loop_triangles()
summary['_asset']={'source_triangles':origtri,'triangles':len(mesh.data.loop_triangles),'vertices':len(mesh.data.vertices),'bones':len(B),'unweighted':unweighted,'clips':sorted(a.name for a in bpy.data.actions),'nominal_walk_mps':.36/(1.6*.72)}
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);mesh.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(out/'bear-candidate.glb'),export_format='GLB',use_selection=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_optimize_animation_size=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'bear-candidate.blend'));(out/'authoring-evidence.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary['_asset'])
