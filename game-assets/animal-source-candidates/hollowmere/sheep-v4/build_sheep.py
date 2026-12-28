"""Hollowmere art review candidate. Studio-original procedural sheep mesh, rig and authored clips.
Scale/forward orientation and source palette derived from approved sheep.glb and original_pipeline.py.
Requires Blender 4.3; no third-party textures or models."""
import bpy, math, random, os, sys
from mathutils import Vector, Quaternion, noise
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from pathlib import Path
from math import sin, cos, pi, tau
OUT=Path(sys.argv[sys.argv.index("--")+1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
LOD='--lod' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=30
random.seed(1037)
def mat(name,c, rough=.87, color=False):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*c,1)
    bs.inputs["Roughness"].default_value=rough
    if color:
        v=m.node_tree.nodes.new('ShaderNodeVertexColor');v.layer_name='CoatTint'
        m.node_tree.links.new(v.outputs['Color'],bs.inputs['Base Color'])
    return m
wool=mat('sheep_coat',(.68,.61,.47),.97,False)
# Two generated images, packed into glTF; native tangent-space normal map.
texture_size=512 if LOD else 1024
texdir=Path(__file__).resolve().parent/'textures'
wn=wool.node_tree.nodes;wl=wool.node_tree.links;wb=wn.get('Principled BSDF')
for kind in ('albedo','normal'):
    im=bpy.data.images.load(str(texdir/f'wool_{kind}_{texture_size}.png'),check_existing=True);im.pack()
    tx=wn.new('ShaderNodeTexImage');tx.image=im;tx.extension='REPEAT'
    if kind=='albedo':wl.new(tx.outputs['Color'],wb.inputs['Base Color'])
    else:
        im.colorspace_settings.name='Non-Color'
        norm=wn.new('ShaderNodeNormalMap');norm.inputs['Strength'].default_value=.24
        wl.new(tx.outputs['Color'],norm.inputs['Color']);wl.new(norm.outputs['Normal'],wb.inputs['Normal'])
skin=mat('sheep_skin',(.071,.058,.046),.94,True)
inner=mat('sheep_inner_ear',(.090,.068,.055),.94)
hoof=mat('sheep_foot',(.046,.039,.030),.94)
eye=mat('sheep_iris',(.105,.062,.021),.85)
pupil=mat('sheep_pupil',(.006,.005,.004),.74)
nostril=mat('sheep_nostril',(.014,.011,.009),.85)
V=[];F=[];M=[];W=[];C=[]
MATS=[wool,skin,inner,hoof,eye,pupil,nostril]
def append(vs,fs,mi,weights,colors=None):
    i=len(V);V.extend(vs);F.extend([tuple(i+a for a in f) for f in fs]);M.extend([mi]*len(fs));W.extend(weights if isinstance(weights,list) else [weights]*len(vs))
    c0=(.69,.62,.50) if mi==0 else (.067,.052,.039) if mi==1 else (1,1,1)
    C.extend(colors if colors else [(*c0,1)]*len(vs))
def vertc(p,mi):
    x,y,z=p
    noise=.5*sin(x*83+y*35)*sin(z*60-y*58)+.22*sin(x*137-z*113)
    if mi==0:
        q=.88+.10*noise+.09*min(1,max(0,z));return (.74*q,.675*q,.558*q,1)
    if mi!=1:return (1,1,1,1)
    q=.94+.10*noise+.13*max(0,min(1,z))
    bridge=1+.22*math.exp(-((x/.067)**2+((z-.875)/.06)**2))*float(y<-.50)
    return (.145*q*bridge,.125*q*bridge,.103*q*bridge,1)
def ellipsoid(c,r,mi,weights,n=24,m=13,wave=.0,axis=None):
    if LOD:n=max(8,round(n*.66));m=max(6,round(m*.66))
    vs=[];fs=[];cols=[];ws=[]
    # UV sphere with proper poles.
    for i in range(m+1):
        th=pi*i/m
        for j in range(1 if i in (0,m) else n):
            a=tau*j/n
            d=Vector((sin(th)*cos(a),sin(th)*sin(a),cos(th)))
            k=1+wave*(.52*sin(17*d.x+7*d.z)*sin(15*d.y-8*d.z)+.30*sin(25*d.y+12*d.x)*cos(20*d.z)+.18*sin(37*d.x+31*d.y))
            v=Vector(tuple(r[t]*d[t]*k for t in range(3)))
            if axis is not None:v=axis@v
            p=Vector(c)+v; vs.append(tuple(p));cols.append(vertc(p,mi));ws.append(weights(p) if callable(weights) else weights)
    for j in range(n):
        fs.append((0,1+j,1+(j+1)%n)[::-1])
    for i in range(m-2):
        a=1+i*n;b=a+n
        for j in range(n):fs.append((a+j,b+j,b+(j+1)%n,a+(j+1)%n))
    a=1+(m-2)*n;end=len(vs)-1
    for j in range(n):fs.append((a+j,end,a+(j+1)%n))
    append(vs,fs,mi,ws,cols)
def loft(rings,mi,weights,n=12):
    if LOD:n=max(8,round(n*.66))
    vs=[];fs=[];cols=[];ws=[]
    for i,(p,rx,ry) in enumerate(rings):
        p=Vector(p); tangent=Vector(rings[min(len(rings)-1,i+1)][0])-Vector(rings[max(i-1,0)][0])
        tangent.normalize(); side=Vector((1,0,0)); side=(side-tangent*side.dot(tangent)).normalized(); across=tangent.cross(side)
        for j in range(n):
            a=tau*j/n; v=p+side*(rx*cos(a))+across*(ry*sin(a));vs.append(tuple(v));cols.append(vertc(v,mi));ws.append(weights(v,i) if callable(weights) else weights)
    for i in range(len(rings)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n; c=b+n;d=a+n;fs.append((a,b,c,d))
    fs.append(tuple(range(n-1,-1,-1)));fs.append(tuple(range((len(rings)-1)*n,len(rings)*n)))
    append(vs,fs,mi,ws,cols)
# Continuous single loft through throat, brisket, withers, ribs and rump.
# A seamless throat-to-chest cross-section avoids overlapping neck/body ridges.
loft([((0,-.54,.852),.083,.085),((0,-.51,.830),.102,.107),((0,-.475,.790),.130,.141),
      ((0,-.44,.744),.159,.176),((0,-.405,.695),.189,.206),((0,-.355,.656),.216,.233),((0,-.29,.63),.235,.250),
      ((0,-.215,.609),.246,.264),((0,-.10,.607),.258,.271),((0,.07,.600),.254,.263),
      ((0,.23,.614),.24,.253),((0,.38,.625),.213,.226),((0,.49,.620),.15,.178),((0,.56,.617),.07,.105)],0,
     lambda p,i:([{'head':1},{'head':1},{'head':.85,'body':.15},{'head':.65,'body':.35},{'head':.38,'body':.62},{'head':.15,'body':.85}]+[{'body':1}]*8)[i],
     n=46)
# Head shape: 345mm poll-to-muzzle, elongated convex Roman bridge, broad narrow nostril end.
startv=len(V);startf=len(F)
loft([((0,-.433,.890),.035,.043),((0,-.454,.902),.072,.080),((0,-.480,.903),.092,.094),((0,-.515,.892),.100,.099),
      ((0,-.552,.876),.095,.098),((0,-.588,.852),.083,.088),((0,-.628,.834),.071,.081),
      ((0,-.657,.817),.066,.076),((0,-.692,.803),.064,.064),((0,-.728,.792),.060,.053),
      ((0,-.754,.786),.050,.037),((0,-.766,.784),.037,.027),((0,-.771,.783),.017,.014)],1,{'head':1},n=32)
# Build face raycasting against actual topology for genuinely embedded eyes and nostrils.
facebvh=BVHTree.FromPolygons([Vector(v) for v in V[startv:]],[[idx-startv for idx in f] for f in F[startf:]])
# Lower mandible follows muzzle taper, animated via a small weight mask later.
loft([((0,-.558,.829),.060,.035),((0,-.619,.79),.061,.036),((0,-.661,.758),.054,.031),
      ((0,-.723,.747),.048,.027),((0,-.759,.759),.031,.017)],1,{'head':1},n=22)
for s in (-1,1):
    side='L' if s>0 else 'R';ear='ear_'+side
    # Suffolk ears broad at midspan, softly tapering and drooping. Sculpted
    # front/rear surface and softly inset inner ear with actual 3D thickness.
    pts=[(.073,-.473,.904),(.103,-.472,.932),(.138,-.462,.944),(.181,-.454,.935),(.220,-.448,.916),
         (.254,-.445,.891),(.231,-.47,.867),(.195,-.49,.864),(.154,-.50,.875),(.111,-.487,.890)]
    points=[(s*x,y,z) for x,y,z in pts]
    mid=(s*.164,-.472,.899)
    rim=[tuple(Vector(v)*.92+Vector(mid)*.08+Vector((0,-.004,0))) for v in points]
    verts=points+rim+[mid,(s*.164,-.453,.900)]
    faces=[];n=len(points)
    for k in range(n):
        faces.append((k,(k+1)%n,(k+1)%n+n,k+n));faces.append((k+n,(k+1)%n+n,2*n));faces.append(((k+1)%n,k,2*n+1))
    append(verts,faces,1,{ear:1})
    e=[tuple(Vector(v)*.83+Vector(mid)*.17+Vector((0,-.005,0))) for v in points]+[tuple(Vector(mid)+Vector((0,-.003,0)))]
    append(e,[(i,(i+1)%n,n) for i in range(n)],2,{ear:1})
    # eye normal and placement are sampled directly from the authored skull.
    # The iris is a small narrow oval, not a protruding bright button.
    hit,norm,idx,_=facebvh.ray_cast(Vector((s*.3,-.562,.894)),Vector((-s,0,0)),1.0)
    if hit is None:
        raise RuntimeError('Eye ray failed against face')
    norm=Vector((s*abs(norm.x),norm.y,norm.z)).normalized()
    axis=Vector((1,0,0)).rotation_difference(norm)
    ellipsoid(hit+norm*.0007,(.0038,.020,.012),6,{'head':1},n=20,m=9,axis=axis)
    ellipsoid(hit+norm*.0030,(.0026,.0145,.008),4,{'head':1},n=20,m=9,axis=axis)
    ellipsoid(hit+norm*.0051,(.0014,.0100,.0043),5,{'head':1},n=16,m=8,axis=axis)
    # Placed nostril at actual muzzle surface by raycast.
    hit2,n2,idx,_=facebvh.ray_cast(Vector((s*.2,-.754,.797)),Vector((-s,0,0)),1.0)
    if hit2 is not None:
        n2=Vector((s*abs(n2.x),n2.y,n2.z)).normalized();orient=Vector((1,0,0)).rotation_difference(n2)
        ellipsoid(hit2+n2*.001,(.0029,.013,.0065),6,{'head':1},n=14,m=8,axis=orient)
# tail, short natural sheep's docking silhouette
loft([((0,.429,.708),.074,.075),((0,.49,.695),.066,.066),((0,.548,.654),.045,.044),((0,.55,.602),.023,.022)],0,{'tail':1},n=16)
# leg chains. Controlled lean, thick fleece on upper segment and slim split hooves.
B={'body':((0,0,.625),(0,0,.79),None),'head':((0,-.33,.68),(0,-.59,.86),'body'),
   'ear_L':((.073,-.473,.904),(.254,-.445,.891),'head'),
   'ear_R':((-.073,-.473,.904),(-.254,-.445,.891),'head'),
   'jaw':((0,-.59,.81),(0,-.789,.750),'head'),
   'tail':((0,.43,.708),(0,.55,.60),'body')}
for i,s in enumerate((-1,1)):
    x=s*.163
    for j,y in enumerate((-.30,.36)):
        name=f'leg{i}{j}'; shin=name+'_shin'; foot=name+'_hoof'
        hip=(x,y,.55)
        knee=(x,y+(.011 if j==0 else -.092),.333 if j else .288)
        ankle=(x,y+(.008 if j==0 else .031),.081)
        B[name]=(hip,knee,'body');B[shin]=(knee,ankle,name);B[foot]=(ankle,(x,y-.025,.027),shin)
        # continuous leg skin loft, blended around knee for real deformation.
        rings=[((x,y,.58),.051,.053),((x,y,.47),.044,.052),((x,knee[1],knee[2]+.045),.044,.048),(knee,.039,.042),
               ((x,knee[1]*.36+ankle[1]*.64,.205),.029,.034),((x,ankle[1],.13),.023,.026),(ankle,.030,.033)]
        weights=[{name:1},{name:1},{name:.79,shin:.21},{name:.45,shin:.55},{shin:1},{shin:.9,foot:.1},{shin:.45,foot:.55}]
        loft(rings,1,lambda v,k:weights[k],n=14)
        # fleece tapers on each upper limb, never a separate stick geometry.
        ellipsoid((x,y,.500),(.085,.102,.142),0,{name:.48,'body':.52},n=23,m=17,wave=.025)
        for k in (-1,1):
            loft([((x+k*.014,ankle[1]-.006,.082),.014,.028),((x+k*.017,ankle[1]-.014,.050),.017,.032),((x+k*.018,ankle[1]-.020,.017),.017,.036),((x+k*.017,ankle[1]-.020,.008),.014,.030)],3,{foot:1},n=10)
# Voxel union fleece across body, shoulder, neck and tail volumes before
# skinning. This removes all visible disconnected shape seams. Transfer nearest
# four continuously blended source weights, preserving shared articulated rig.
def unify_fleece():
    global V,F,M,W,C
    fi=[f for f,mi in zip(F,M) if mi==0]
    ids=sorted(set(i for f in fi for i in f)); remap={v:i for i,v in enumerate(ids)}
    temp=bpy.data.meshes.new('FleeceAuthoring');temp.from_pydata([V[i] for i in ids],[],[tuple(remap[i] for i in f) for f in fi]);temp.update()
    o=bpy.data.objects.new('FleeceAuthoring',temp);bpy.context.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
    mod=o.modifiers.new('UnifiedFleece','REMESH');mod.mode='VOXEL';mod.voxel_size=.041 if LOD else .025
    bpy.ops.object.modifier_apply(modifier=mod.name)
    sm=o.modifiers.new('FleeceContinuity','SMOOTH');sm.factor=.85;sm.iterations=6
    bpy.ops.object.modifier_apply(modifier=sm.name)
    # Decimate to actual mobile budget before adding small coat waves.
    tri=sum(len(f.vertices)-2 for f in o.data.polygons)
    target=2450 if LOD else 6200
    if tri>target:
        dec=o.modifiers.new('FleeceBudget','DECIMATE');dec.ratio=target/tri
        bpy.ops.object.modifier_apply(modifier=dec.name)
    sm=o.modifiers.new('FinalFleeceSmoothing','SMOOTH');sm.factor=.66;sm.iterations=3
    bpy.ops.object.modifier_apply(modifier=sm.name)
    kd=KDTree(len(ids))
    for i,vi in enumerate(ids):kd.insert(Vector(V[vi]),vi)
    kd.balance()
    nv=[]; nw=[]; nc=[]
    for vert in o.data.vertices:
        p=vert.co.copy(); n=vert.normal.normalized()
        a=noise.fractal(p*35.0,1.4,2.0,2.0)
        b=noise.noise(p*71.0)
        p+=n*(.005*a+.002*b)
        mix={}
        for loc,idx,dist in kd.find_n(vert.co,4):
            ww=1/(.006+dist)**2
            for bone,weight in W[idx].items():mix[bone]=mix.get(bone,0)+ww*weight
        items=sorted(mix.items(),key=lambda it:it[1],reverse=True)[:4];total=sum(v for _,v in items)
        nw.append({k:v/total for k,v in items});nv.append(tuple(p))
        q=.96+.021*a+.013*b
        nc.append((1,1,1,1))
    nf=[tuple(poly.vertices) for poly in o.data.polygons]
    bpy.data.objects.remove(o,do_unlink=True)
    keep=[(f,mi) for f,mi in zip(F,M) if mi!=0]
    ids=sorted(set(i for f,mi in keep for i in f));ind={v:i for i,v in enumerate(ids)}
    V=[V[i] for i in ids];W=[W[i] for i in ids];C=[C[i] for i in ids]
    F=[tuple(ind[i] for i in f) for f,mi in keep];M=[mi for f,mi in keep]
    append(nv,nf,0,nw,nc)
unify_fleece()
# mesh construction
mesh=bpy.data.meshes.new('SuffolkSheepSurface');mesh.from_pydata(V,[],F);mesh.update()
obj=bpy.data.objects.new('Sheep',mesh);bpy.context.collection.objects.link(obj)
for m in MATS:mesh.materials.append(m)
for p,mi in zip(mesh.polygons,M):p.material_index=mi;p.use_smooth=mi in (0,1,2,4,5,6)
# consistent outward normals
bpy.context.view_layer.objects.active=obj;obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.mesh.quads_convert_to_tris(quad_method='BEAUTY',ngon_method='BEAUTY')
bpy.ops.uv.smart_project(angle_limit=math.radians(80),island_margin=.003)
bpy.ops.object.mode_set(mode='OBJECT')
# Uniform texture tile density, seam-safe actual UV islands, no polar pinch.
for uv in mesh.uv_layers.active.data:uv.uv*=3.0
attribute=mesh.color_attributes.new(name='CoatTint',type='FLOAT_COLOR',domain='POINT')
for i,c in enumerate(C):attribute.data[i].color=c
# Remove jaw bone until it drives actual mesh weights. Jaw cheek geometry weighted separately below.
# Give lower muzzle jaw independent deformation using geometric mask only within contiguous cheek surface.
for idx,p in enumerate(V):
    if W[idx]=={'head':1} and p[1]<-.610 and p[2]<.779 and abs(p[0])<.073:W[idx]={'jaw':.70,'head':.30}
for b in B:
    g=obj.vertex_groups.new(name=b)
    for i,weights in enumerate(W):
        if b in weights and weights[b]>0:g.add([i],weights[b],'REPLACE')
arm=bpy.data.armatures.new('SheepSkeleton');rig=bpy.data.objects.new('SheepRig',arm);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig
obj.select_set(False);rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for name,(a,b,parent) in B.items():
    n=arm.edit_bones.new(name);n.head=a;n.tail=b
    if parent:n.parent=arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
obj.parent=rig;obj.modifiers.new('SheepSkin','ARMATURE').object=rig
rig.animation_data_create()
def begin(name):
    ac=bpy.data.actions.new(name);ac.use_fake_user=True
    rig.animation_data.action=ac
    for pb in rig.pose.bones:
        pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion();pb.location=(0,0,0)
    return ac
def key(name,f,angle=0,axis=(1,0,0),offset=(0,0,0)):
    p=rig.pose.bones[name];r=p.bone.matrix_local.to_quaternion().inverted()
    p.rotation_quaternion=Quaternion(r@Vector(axis),angle);p.location=r@Vector(offset)
    p.keyframe_insert('rotation_quaternion',frame=f);p.keyframe_insert('location',frame=f)
def finish(action): 
    for fc in action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='BEZIER'
def static(f,head=0,tail=0,e=0,jaw=0,lower=0,shift=0):
    for name in B:
        angle=head if name=='head' else tail if name=='tail' else e if name=='ear_L' else -e if name=='ear_R' else jaw if name=='jaw' else 0
        axis=(0,1,0) if name.startswith('ear') else (0,0,1) if name=='tail' else (1,0,0)
        key(name,f,angle,axis,offset=(0,0,shift) if name=='body' else (0,0,-lower) if name=='head' else (0,0,0))
def gait(name,frames,span,flex,run=False):
    ac=begin(name)
    for f in range(1,frames+2,2):
        ph=tau*(f-1)/frames
        key('body',f,.018*sin(ph),axis=(0,1,0),offset=(0,0,.008+.015*(1-cos(2*ph)) if run else .006*(1-cos(2*ph))))
        key('head',f,.035*sin(2*ph-.4));key('tail',f,.12*sin(ph),axis=(0,0,1))
        key('jaw',f,0);key('ear_L',f,.06*sin(2*ph),axis=(0,1,0));key('ear_R',f,-.06*sin(2*ph+.4),axis=(0,1,0))
        for i in range(2):
            for j in range(2):
                leg=f'leg{i}{j}'; phase=ph+((i+j)%2)*pi if run else ph+ (i*2+j)*pi/2
                swing=max(0,sin(phase))
                upper=span*cos(phase); lower=(-1 if j==0 else 1)*flex*swing
                key(leg,f,upper);key(leg+'_shin',f,lower);key(leg+'_hoof',f,-.6*upper-.5*lower)
    finish(ac)
gait('walk',30,.31,.27)
gait('trot',24,.48,.43,True)
gait('run',20,.63,.60,True)
for name,params in {
'idle':[(1,0,0,0,0),(24,-.035,.05,.07,0),(48,.025,-.04,-.04,.05),(72,-.015,.10,0,0),(96,0,0,0,0)],
'graze':[(1,0,0,0,0),(16,.90,.07,.03,0),(29,.98,.03,.04,.19),(42,.93,-.04,-.03,0),(55,.98,.04,.03,.19),(70,.92,-.03,.02,0),(90,0,0,0,0)],
'drink':[(1,0,0,0,0),(20,1.06,.0,-.03,0),(32,1.08,.04,.03,.12),(44,1.05,0,0,0),(60,0,0,0,0)],
'alert':[(1,0,0,0,0),(8,-.12,.04,.17,0),(30,-.10,-.04,.10,0),(50,0,0,0,0)],
}.items():
    ac=begin(name)
    for f,he,ta,e,ja in params:static(f,he,ta,e,ja,lower=max(0,min(.19,(he-.20)*.22)) if name in ('graze','drink') else 0,shift=.003*sin(f*.15))
    finish(ac)
# Match planted hoof elevation to the measured, deformed mesh at every frame.
# This is flat-floor contact correction for root height, not multi-bone IK.
for action in bpy.data.actions:
    rig.animation_data.action=action
    lo,hi=map(int,action.frame_range)
    for f in range(lo,hi+1):
        bpy.context.scene.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        ev=obj.evaluated_get(dg); em=ev.to_mesh()
        bottom=min((ev.matrix_world@v.co).z for v in em.vertices)
        ev.to_mesh_clear()
        target=.006
        if action.name=='run':
            phase=2*pi*(f-lo)/max(1,hi-lo)
            target+=.031*max(0,sin(phase*2))**2
        root=rig.pose.bones['body']
        root.location+=root.bone.matrix_local.to_quaternion().inverted()@Vector((0,0,target-bottom))
        root.keyframe_insert('location',frame=f)
    finish(action)
# Export all animations with actual skin matrices. Keep original unmodified.
rig.animation_data.action=None
for p in rig.pose.bones:p.rotation_quaternion=Quaternion();p.location=(0,0,0)
bpy.context.scene.frame_set(1)
bpy.ops.export_scene.gltf(filepath=str(OUT/'sheep-candidate.glb'),export_format='GLB',export_animation_mode='ACTIONS',export_tangents=True,export_force_sampling=True,export_optimize_animation_size=True,export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'sheep-candidate.blend'))
print('MESH_TRIANGLES',sum(len(f)-2 for f in F),'BONES',len(B),'ACTIONS',[a.name for a in bpy.data.actions],flush=True)
