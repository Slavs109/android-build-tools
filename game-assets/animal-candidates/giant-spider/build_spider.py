"""Studio giant spider variant derived from verified CC0 Mint wolf-spider.
Species-fit eight articulated legs, authored analytic IK contact gait, no combat."""
import bpy,math,sys
from mathutils import Vector,Quaternion,Matrix
from pathlib import Path
from math import sin,cos,pi,tau,sqrt
args=sys.argv[sys.argv.index('--')+1:];source,dest=args[:2];LOW='--low' in args
out=Path(dest);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=str(Path(source).resolve()))
obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');bpy.context.view_layer.objects.active=obj;obj.select_set(True)
if LOW:
 # Preserve rigid fine leg silhouettes and joints while collapsing abdomen.
 group=obj.vertex_groups.new(name='Leg_Protect')
 for v in obj.data.vertices:
  x,y,z=v.co;w=.95 if abs(x)>.37 else .35 if abs(x)>.24 else .02
  group.add([v.index],w,'REPLACE')
 mod=obj.modifiers.new('Mobile geometry reduction','DECIMATE');mod.ratio=.155
 mod.vertex_group=group.name;mod.vertex_group_factor=3.0;mod.invert_vertex_group=True
 bpy.ops.object.modifier_apply(modifier=mod.name)
 if obj.vertex_groups.get('Leg_Protect'):obj.vertex_groups.remove(obj.vertex_groups.get('Leg_Protect'))
scale=1.60/1.8878;raw=[(v.co.x,v.co.z,-v.co.y) for v in obj.data.vertices]
ground=-.38377923
def P(x,y,z):return Vector((x*scale,-z*scale,(y-ground)*scale))
for i,v in enumerate(obj.data.vertices):v.co=P(*raw[i])
obj.name='Giant_Wolf_Spider_Skin'
bones={}
def B(n,h,t,p=None):bones[n]=(P(*h),P(*t),p)
B('body',(0,.055,.10),(0,.055,.34))
B('abdomen',(0,.08,-.20),(0,.12,-.70),'body')
# Source landmark points extracted from actual projected leg centerlines.
chains=[
[(.17,.02,.28),(.43,.15,.55),(.57,-.17,.77),(.645,-.36,.89)],
[(.24,.01,.15),(.61,.13,.22),(.80,-.13,.27),(.93,-.36,.31)],
[(.24,.03,-.02),(.54,.18,-.15),(.77,-.071,-.28),(.89,-.355,-.34)],
[(.19,.09,-.15),(.405,.195,-.37),(.506,-.135,-.768),(.52,-.36,-.925)]]
legs={}
for side,sign in [('L',1),('R',-1)]:
 for i,pts in enumerate(chains):
  pts=[(sign*x,y,z) for x,y,z in pts]
  prefix=f'{side}{i+1}'
  B(prefix+'_femur',pts[0],pts[1],'body');B(prefix+'_tibia',pts[1],pts[2],prefix+'_femur');B(prefix+'_tarsus',pts[2],pts[3],prefix+'_tibia')
  legs[prefix]=[P(*p) for p in pts]
 B('palp_'+side,(sign*.12,.02,.38),(sign*.16,-.20,.54),'body')
arm=bpy.data.armatures.new('Spider_28_Joint_Rig');rig=bpy.data.objects.new('Spider_28_Joint_Rig',arm);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);obj.select_set(False)
bpy.ops.object.mode_set(mode='EDIT')
for n,(h,t,p) in bones.items():
 b=arm.edit_bones.new(n);b.head=h;b.tail=t
 if p:b.parent=arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
groups={n:obj.vertex_groups.new(name=n) for n in bones}
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
# Select the real leg by nearest piecewise anatomical centerline in 3-D.
# At rigid abdomen and cephalothorax, keep body weights; blend coxae into legs.
def nearest_path(point,pts):
 best=(1e10,0,0)
 for j in range(3):
  a,b=pts[j],pts[j+1];d=b-a;t=max(0,min(1,(point-a).dot(d)/max(d.length_squared,1e-9)));r=(point-a-t*d).length_squared
  if r<best[0]:best=(r,j,t)
 return best
for i,(x,y,z) in enumerate(raw):
 point=P(x,y,z);side='L' if x>=0 else 'R'
 choices=[]
 for prefix,pts in legs.items():
  if prefix.startswith(side):
   d,segment,t=nearest_path(point,pts);choices.append((d,prefix,segment,t))
 dist,prefix,j,t=min(choices)
 ax=abs(x)
 leg=smooth(.19,.35,ax)
 # Abdomen extends only ~.25 x; no cross-assignment of belly to hind legs.
 if z<-.25 and ax<.36:leg*=smooth(.28,.38,ax)
 if ax>.38:leg=1.
 ws={}
 # Blend only locally near each articulated transition; no cross-leg weights.
 names=[prefix+'_femur',prefix+'_tibia',prefix+'_tarsus']
 if j==0:
  blend=smooth(.72,1.,t);ws[names[0]]=leg*(1-.5*blend);ws[names[1]]=leg*.5*blend
 elif j==1:
  prev=(1-smooth(0,.25,t))*.5;nextw=smooth(.75,1,t)*.5;ws[names[0]]=leg*prev;ws[names[1]]=leg*(1-prev-nextw);ws[names[2]]=leg*nextw
 else:
  prev=(1-smooth(0,.28,t))*.5;ws[names[1]]=leg*prev;ws[names[2]]=leg*(1-prev)
 rem=1-leg
 palp=smooth(.30,.46,z)*(1-smooth(.20,.29,ax))*(1-smooth(-.02,.08,y))
 abdomen=(1-smooth(-.42,-.21,z))
 ws['palp_'+side]=rem*palp;ws['abdomen']=rem*(1-palp)*abdomen;ws['body']=rem*(1-palp)*(1-abdomen)
 weights=sorted([(w,n) for n,w in ws.items() if w>1e-5],reverse=True)[:4];total=sum(w for w,n in weights)
 for w,n in weights:groups[n].add([i],w/total,'REPLACE')
obj.parent=rig;mod=obj.modifiers.new('Spider_Skin_Bind','ARMATURE');mod.object=rig
for m in obj.data.materials:
 if m.use_nodes:
  bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
  if bs:bs.inputs['Metallic'].default_value=0;bs.inputs['Roughness'].default_value=.84
def begin(name):
 ac=bpy.data.actions.new(name);rig.animation_data_create();rig.animation_data.action=ac
 for pb in rig.pose.bones:pb.rotation_mode='QUATERNION'
 return ac
def solve(pts,target):
 h,k,a,toe=pts;foot=toe-a;new_a=target-foot
 v=new_a-h;d=v.length;L1=(k-h).length;L2=(a-k).length
 clamped=max(abs(L1-L2)+.0001,min(L1+L2-.0001,d));direction=v.normalized()
 if abs(clamped-d)>.00001:new_a=h+direction*clamped;target=new_a+foot
 a1=(L1*L1-L2*L2+clamped*clamped)/(2*clamped)
 bend=(k-h)-direction*(k-h).dot(direction)
 bend=bend.normalized() if bend.length_squared>1e-10 else Vector((0,0,1))
 new_k=h+direction*a1+bend*sqrt(max(0,L1*L1-a1*a1))
 return [h,new_k,new_a,target]
def setglobal(n,h,t,frame):
 pb=rig.pose.bones[n];rest=pb.bone.matrix_local
 rest_axis=(bones[n][1]-bones[n][0]).normalized();target=(t-h).normalized()
 rotation=rest_axis.rotation_difference(target)
 desired=Matrix.Translation(h)@rotation.to_matrix().to_4x4()@rest.to_quaternion().to_matrix().to_4x4()
 pb.matrix=desired
 bpy.context.view_layer.update()
 pb.keyframe_insert('rotation_quaternion',frame=frame);pb.keyframe_insert('location',frame=frame)
def staticbone(n,frame,rot=Quaternion()):
 pb=rig.pose.bones[n];q=pb.bone.matrix_local.to_quaternion();pb.rotation_quaternion=q.inverted()@rot@q;pb.location=(0,0,0);pb.keyframe_insert('rotation_quaternion',frame=frame);pb.keyframe_insert('location',frame=frame)
def posed(frame,phase,mode):
 staticbone('body',frame)
 staticbone('abdomen',frame,Quaternion((1,0,0),.012*sin(tau*phase)))
 for side in ['L','R']:staticbone('palp_'+side,frame,Quaternion((1,0,0),.10*sin(tau*phase) if mode=='alert' else .025*sin(tau*phase)))
 bpy.context.view_layer.update()
 for prefix,pts in legs.items():
  p=(phase+(.5 if (int(prefix[1])+(0 if prefix[0]=='L' else 1))%2 else 0))%1
  target=pts[-1].copy()
  if mode=='walk':
   contact=.60;stride=.24
   if p<contact:travel=stride*(.5*contact-p);lift=0.0
   else:
    x=(p-contact)/(1-contact);travel=stride*contact*(-.5+x*x*(3-2*x));lift=.055*sin(pi*x)
   target.y-=travel;target.z+=lift
  elif mode=='alert' and prefix[1]=='1':
   target.z+=.10*sin(pi*phase)**2;target.y-=.025*sin(pi*phase)**2
  posed_pts=solve(pts,target)
  for j,suffix in enumerate(['_femur','_tibia','_tarsus']):setglobal(prefix+suffix,posed_pts[j],posed_pts[j+1],frame)
for name,frames in [('idle',90),('walk',30),('alert',60)]:
 ac=begin(name)
 for f in range(1,frames+2,2):posed(f,(f-1)/frames,name)
 ac.use_fake_user=True
rig.animation_data.action=None
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);obj.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=str(out/'giant-spider.blend'))
bpy.ops.export_scene.gltf(filepath=str(out/'giant-spider.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_apply=True)
