"""Studio-original Hollowmere red-brown farm hen. Anatomical mesh, UV feather 
normal/albedo textures, articulated native bone rig and authored ground clips.
Reuses only approved chicken visual scale/orientation and studio pipeline conventions.
No external model, image, material or protected asset is used."""
import bpy, math, sys, os, random
from pathlib import Path
import numpy as np
from mathutils import Vector, Quaternion
from math import pi, tau, sin, cos, sqrt, exp
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve(); OUT.mkdir(parents=True,exist_ok=True)
LOW='--lod' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps=30
random.seed(401)
# Actual colored feather detail and tangent normal packed into GLB.
def feather_textures(tag,kind):
    n=512 if not LOW else 256
    U,V=np.meshgrid((np.arange(n)+.5)/n,(np.arange(n)+.5)/n)
    if kind=='body':
        # Alternately offset rows. The tips and fine angled barbule lines
        # are visible in close lookdev without needing alpha cards/overdraw.
        cx=np.floor(U*26 + .5*(np.floor(V*26)%2)); cy=np.floor(V*26)
        fx=((U*26+.5*(cy%2))%1-.5)*2; fy=(V*26)%1
        arch=.74-.27*fx**2
        edge=np.exp(-((fy-arch)/.115)**2)*(1-.35*abs(fx))
        shaft=np.exp(-(fx/.10)**2)*np.sin(np.pi*fy)**2
        fib=.5+.5*np.sin(2*pi*(fy*9.5+abs(fx)*2.8))
        seed=np.sin(cx*31.43+cy*13.19)*.5+.5
        tint=(seed-.5)*.17 + .045*(fib-.5) + .034*np.sin(U*49+V*39)*np.sin(U*57-V*32)
        top=(np.sin(tau*U)*.5+.5)
        # Warm chestnut dorsal plumage, honey tones on ventral plumage,
        # darker reddish hackles near neck.
        neck=np.clip((V-.62)*3.2,0,1)
        light=(.27+.22*(1-top)+.15*neck)
        base=np.stack((light,light*(.59+.08*neck),light*(.30+.08*neck)),-1)
        dark=1-.085*edge-.027*shaft+tint
        rgba=np.dstack((np.clip(base*dark[...,None],0,1),np.ones_like(U)))
        h=.003*shaft+.0035*edge+.0015*fib+.0015*np.sin(U*360)*np.cos(V*270)
    else:
        t=V; x=(U-.5)*2
        center=np.exp(-(x/.085)**2)
        rim=np.exp(-((abs(x)-.88)/.09)**2)
        bars=.5+.5*np.sin(tau*(27*t+abs(x)*7.5))
        if kind=='wing':
            # Burnished chestnut coverts with subtly soot-colored distal tips.
            r=.43-.23*t+.032*bars; g=.25-.13*t+.018*bars; b=.11-.05*t+.010*bars
        else:
            # Dark umber/greenish tail feather sheen, not glossy metal.
            r=.21-.09*t+.03*bars;g=.16-.05*t+.020*bars;b=.096-.025*t+.015*bars
        base=np.stack((r,g,b),-1)*(1-.14*rim[...,None])
        base+=.08*center[...,None]*(1-t[...,None])
        rgba=np.dstack((np.clip(base,0,1),np.ones_like(U)))
        h=.010*center+.0035*bars-.002*rim
    dy,dx=np.gradient(h); norm=np.stack((-dx*22,-dy*22,np.ones_like(h)),-1); norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
    na=np.dstack((norm*.5+.5,np.ones_like(h)))
    images=[]
    for suffix,pixels in [('_albedo',rgba),('_normal',na)]:
        img=bpy.data.images.new(tag+suffix,width=n,height=n,alpha=False)
        img.colorspace_settings.name='sRGB' if suffix=='_albedo' else 'Non-Color'
        img.pixels.foreach_set(pixels.astype(np.float32).reshape(-1));img.pack()
        # Persist editable texture on disk and pack as well.
        img.filepath_raw=str(OUT/(tag+suffix+'.png'));img.file_format='PNG';img.save();img.pack()
        images.append(img)
    return images
def mat(name,color,rough=.9,tex=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;tree=m.node_tree; bs=tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough
    if tex:
        al,norm=feather_textures(name,tex)
        a=tree.nodes.new('ShaderNodeTexImage');a.image=al;tree.links.new(a.outputs['Color'],bs.inputs['Base Color'])
        b=tree.nodes.new('ShaderNodeTexImage');b.image=norm
        node=tree.nodes.new('ShaderNodeNormalMap');node.inputs['Strength'].default_value=.65
        tree.links.new(b.outputs['Color'],node.inputs['Color']);tree.links.new(node.outputs['Normal'],bs.inputs['Normal'])
    return m
MATS=[mat('Hen_body_feather',(.43,.19,.075),.94,'body'),mat('Hen_wing_feather',(.35,.15,.055),.9,'wing'),
      mat('Hen_tail_feather',(.14,.09,.04),.86,'tail'),mat('Hen_comb',(.28,.035,.022),.86),
      mat('Hen_beak',(.45,.30,.11),.82),mat('Hen_tarsus',(.34,.25,.125),.94),
      mat('Hen_iris',(.41,.20,.033),.72),mat('Hen_pupil',(.008,.006,.004),.66),
      mat('Hen_dark',(.04,.025,.015),.9),mat('Hen_claw',(.17,.12,.065),.91)]
V=[]; F=[]; M=[]; W=[]; UV=[]; SM=[]
def append(vs,fs,mi,ws,uv=None,smooth=True):
    p=len(V); V.extend(vs); F.extend([tuple(p+i for i in f) for f in fs]);M.extend([mi]*len(fs));SM.extend([smooth]*len(fs))
    W.extend(ws if isinstance(ws,list) else [ws]*len(vs));UV.extend(uv if uv else [(0,0)]*len(vs))
def loft(rings,mi,weights,n=16,stretch=1.0):
    if LOW:n=max(8,int(n*.70))
    vs=[];fs=[];uv=[];ws=[]
    for i,(center,rx,rz) in enumerate(rings):
        p=Vector(center);tangent=(Vector(rings[min(i+1,len(rings)-1)][0])-Vector(rings[max(0,i-1)][0])).normalized()
        side=Vector((1,0,0));side=(side-tangent*side.dot(tangent)).normalized();across=tangent.cross(side)
        for j in range(n):
            a=tau*j/n; vv=p+side*(rx*cos(a))+across*(rz*sin(a))
            vs.append(tuple(vv));ws.append(weights(vv,i) if callable(weights) else weights);uv.append((j/n,i/(len(rings)-1)))
    for i in range(len(rings)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n;fs.append((a,b,b+n,a+n))
    fs.append(tuple(range(n-1,-1,-1)));fs.append(tuple(range((len(rings)-1)*n,len(rings)*n)))
    append(vs,fs,mi,ws,uv)
def oval(c,r,mi,weight,n=16,m=10,axis=None):
    if LOW:n=max(8,round(n*.65));m=max(6,round(m*.65))
    vs=[];uv=[];fs=[]
    for i in range(m+1):
        a=pi*i/m
        for j in range(1 if i in (0,m) else n):
            b=tau*j/n; p=Vector((r[0]*sin(a)*cos(b),r[1]*sin(a)*sin(b),r[2]*cos(a)))
            if axis is not None:p=axis@p
            vs.append(tuple(Vector(c)+p));uv.append((j/n,i/m))
    for j in range(n):fs.append((0,1+(j+1)%n,1+j))
    for i in range(m-2):
        a=1+i*n;b=a+n
        for j in range(n):fs.append((a+j,a+(j+1)%n,b+(j+1)%n,b+j))
    a=1+(m-2)*n;last=len(vs)-1
    for j in range(n):fs.append((a+j,a+(j+1)%n,last))
    append(vs,fs,mi,weight,uv)
def feather(base, tip,width, normal,mi,bone1,bone2=None,curve=.007,profile=1.,conform=None):
    # Volumetric curved vane, closed silhouette with a softly convex rachis.
    a=Vector(base);b=Vector(tip);N=Vector(normal).normalized();dir=(b-a).normalized()
    side=N.cross(dir).normalized(); N=dir.cross(side).normalized()
    nr=8 if not LOW else 6; nx=5 if not LOW else 4
    vs=[];uv=[];ws=[];fs=[]
    for back in ((False,) if LOW or conform is not None else (False,True)):
        for i in range(nr):
            t=i/(nr-1);half=width*(.045+.955*sin(pi*(.10+.90*t))**.43)*(1-.14*t)
            if conform is not None:half=width*(.018+.982*sin(pi*t)**.48)*(1-.10*t)
            center=a.lerp(b,t)+N*(curve*sin(pi*t))
            for j in range(nx):
                q=j/(nx-1)*2-1;pt=center+side*(q*half)+N*((1-q*q)*.0035*(sin(pi*t)**.6)+(-.0015 if back else .0015))
                if conform is not None:pt.x=conform(pt.y,pt.z)+N.x*((1-q*q)*.002*(sin(pi*t)**.6)+(-.001 if back else .001))
                vs.append(tuple(pt));uv.append(((q+1)*.5,t))
                ws.append({bone1:1.} if not bone2 else {bone1:1-min(1,max(0,(t-.32)*1.7)),bone2:min(1,max(0,(t-.32)*1.7))})
    L=nr*nx
    for back in ((False,) if LOW or conform is not None else (False,True)):
        k=L if back else 0
        for i in range(nr-1):
            for j in range(nx-1):
                x=k+i*nx+j;f=(x,x+1,x+nx+1,x+nx);fs.append(f[::-1] if back else f)
    # connect edges on higher detail, reduced uses opaque two-sided vane
    if not LOW and conform is None:
        for i in range(nr-1):
            for j in (0,nx-1):
                x=i*nx+j;fs.append((x,x+nx,L+x+nx,L+x))
        for i in (0,nr-1):
            for j in range(nx-1):
                x=i*nx+j;fs.append((x,x+1,L+x+1,L+x))
    append(vs,fs,mi,ws,uv)
# Continuous body, neck, skull profile with intentionally small bird head.
rings=[
((0,.205,.319),.010,.012),((0,.181,.308),.060,.065),((0,.145,.293),.102,.094),
((0,.100,.285),.132,.111),((0,.050,.280),.142,.126),((0,.000,.278),.146,.134),
((0,-.049,.280),.142,.131),((0,-.091,.287),.132,.121),((0,-.126,.305),.115,.107),
((0,-.151,.337),.092,.087),((0,-.169,.369),.073,.065),((0,-.176,.399),.060,.056),
((0,-.181,.423),.051,.050),((0,-.190,.441),.043,.048),((0,-.215,.451),.049,.051),
((0,-.237,.448),.047,.044),((0,-.260,.438),.030,.030),((0,-.274,.431),.017,.017)]
mixes=[]
for i in range(len(rings)):
    if i<8: mixes.append({'body':1})
    elif i<11: t=(i-8)/3;mixes.append({'body':1-t,'neck_base':t})
    elif i<14: t=(i-11)/3;mixes.append({'neck_base':1-t,'neck_top':t})
    elif i==14:mixes.append({'neck_top':.3,'head':.7})
    else: mixes.append({'head':1})
loft(rings,0,lambda v,i:mixes[i],n=56)
B={'body':((0,0,.278),(0,0,.36),None),
   'neck_base':((0,-.118,.299),(0,-.173,.399),'body'),
   'neck_top':((0,-.173,.399),(0,-.205,.45),'neck_base'),
   'head':((0,-.203,.449),(0,-.270,.435),'neck_top'),
   'jaw':((0,-.254,.423),(0,-.318,.420),'head'),
   'tail':((0,.143,.303),(0,.260,.413),'body'),
   'tail_tip':((0,.26,.413),(0,.33,.463),'tail')}
# Folded wing shoulder = contour feather mass; broad, layered flight vanes.
for s in [-1,1]:
    l='L' if s>0 else 'R'
    shoulder=(s*.114,-.078,.340); elbow=(s*.139,.012,.285); wrist=(s*.136,.092,.260)
    a='wing_'+l;b='wing_tip_'+l
    B[a]=(shoulder,elbow,'body');B[b]=(elbow,wrist,a)
    # Folded wing patch follows actual body in bind pose, avoiding detached shoulder lobes.
    flank=list(reversed(rings[:9]))
    def surface_x(y,z):
        y=max(-.126,min(.181,y))
        r0,r1=flank[0],flank[1]
        for j in range(len(flank)-1):
            p0,p1=flank[j],flank[j+1]
            if p0[0][1]<=y<=p1[0][1]:
                r0,r1=p0,p1;break
        else:r0,r1=flank[-2],flank[-1]
        t=max(0,min(1,(y-r0[0][1])/max(.0001,r1[0][1]-r0[0][1])))
        rx=r0[1]*(1-t)+r1[1]*t; rz=r0[2]*(1-t)+r1[2]*t;zc=r0[0][2]*(1-t)+r1[0][2]*t
        return rx*sqrt(max(.015,1-((z-zc)/rz)**2))
    def patch(y,z,offset):return s*(surface_x(y,z)+offset)
    # Base wing covert surface: a continuous flattened ellipse mounted flush against flank.
    vv=[];ff=[];uu=[];ww=[]
    nr=16 if not LOW else 12;nc=14 if not LOW else 10
    for j in range(nr):
        t=j/(nr-1);y=-.085+.238*t
        mid=.323-.047*t; half=.078*sin(pi*t)**.70+.008
        for k in range(nc):
            q=k/(nc-1)*2-1;z=mid+q*half
            vv.append((patch(y,z,.003+.006*(1-q*q)*sin(pi*t)),y,z));uu.append((t,(q+1)*.5))
            blend=max(0,min(1,(t-.38)*1.7));ww.append({a:1-blend,b:blend})
    for j in range(nr-1):
        for k in range(nc-1):
            i=j*nc+k;f=(i,i+1,i+1+nc,i+nc);ff.append(f if s>0 else f[::-1])
    append(vv,ff,0,ww,uu)
    for i in range(6):
        t=i/5
        feather((s*.14,-.010+.024*t,.256+.056*t),
                (s*.105,.168+.015*t,.265+.062*t),
                .018+.002*t,(s,0,.06),1,a,b,curve=.002,
                conform=lambda y,z,off=.0125+.001*i:patch(y,z,off))
    for i in range(5):
        t=i/4
        feather((s*.135,-.065+.065*t,.343-.026*t),
                (s*.136,.024+.067*t,.290-.014*t),
                .017,(s,0,.12),1,a,b,curve=.002,
                conform=lambda y,z,off=.019+.0006*i:patch(y,z,off))
# Tail feathers in short fanned hen tail, not rooster sickle.
for i in range(7):
    q=(i-3)/3; x=.038*q
    feather((x*.35,.163,.326),(.084*q,.274+.030*(1-abs(q)),.402+.028*(1-abs(q))),
            .029,(q*.25,-.25,1),2,'tail','tail_tip',curve=.009)
# Face: tapered upper/lower beak, nostrils, low comb and wattles.
loft([((0,-.249,.438),.023,.014),((0,-.272,.437),.023,.015),((0,-.296,.429),.014,.011),((0,-.321,.421),.003,.004)],4,{'head':1},n=14)
loft([((0,-.256,.420),.021,.007),((0,-.278,.416),.019,.005),((0,-.318,.418),.003,.002)],4,{'jaw':1},n=14)
# Short serrated single comb: a fleshy red silhouette, not rooster crest.
comb=[(-.246,.484),(-.235,.492),(-.228,.521),(-.216,.510),(-.208,.524),(-.196,.511),(-.187,.518),(-.176,.5),(-.165,.507),(-.153,.492),(-.157,.48),(-.18,.476),(-.218,.474)]
vs=[]
for s in (-1,1):vs.extend([(s*.005*(.8+.2*sin(pi*i/(len(comb)-1))),y,z) for i,(y,z) in enumerate(comb)])
N=len(comb);fs=[tuple(range(N)),tuple(range(N,2*N))[::-1]]
for i in range(N):j=(i+1)%N;fs.append((i,j,N+j,N+i))
append(vs,fs,3,{'head':1})
for s in (-1,1):
    oval((s*.014,-.259,.404),(.014,.011,.020),3,{'jaw':.75,'head':.25},n=14,m=9)
    # Ears and skin patches, restrained size. Eyes embedded in lateral skull.
    oval((s*.045,-.204,.439),(.003,.010,.006),3,{'head':1},n=12,m=8)
    axis=Vector((1,0,0)).rotation_difference(Vector((s*.92,-.39,0)).normalized())
    oval((s*.043,-.239,.456),(.0037,.0108,.009),8,{'head':1},n=16,m=10,axis=axis)
    oval((s*.047,-.241,.456),(.0038,.009,.0075),6,{'head':1},n=16,m=10,axis=axis)
    oval((s*.050,-.2425,.456),(.0029,.0044,.0044),7,{'head':1},n=14,m=8,axis=axis)
    oval((s*.016,-.283,.435),(.0035,.004,.0025),8,{'head':1},n=10,m=7)
# Natural articulated leg/hock, scaled tarsus, anisodactyl toes + claws.
for s in (-1,1):
    l='L' if s>0 else 'R';x=s*.071
    hip=(x,.038,.264); knee=(x,-.032,.202); hock=(x,.042,.119);toe=(x,-.001,.027)
    a='thigh_'+l;b='shin_'+l;c='tarsus_'+l;d='toes_'+l
    B[a]=(hip,knee,'body');B[b]=(knee,hock,a);B[c]=(hock,toe,b);B[d]=(toe,(x,-.066,.012),c)
    loft([((x,.043,.282),.046,.047),((x,.015,.240),.045,.041),((x,-.023,.207),.036,.033),((x,-.01,.178),.020,.022)],0,lambda p,i:{a:1-min(.75,i*.25),b:min(.75,i*.25)},n=20)
    loft([((x,-.015,.185),.018,.019),((x,.013,.157),.019,.020),((x,.036,.130),.018,.017), (hock,.017,.016),((x,.039,.112),.015,.014)],5,lambda p,i:{b:1-i*.17,c:i*.17},n=16)
    # scaly overlapping ring profile rather than stick cylinder.
    leg_rings=[]
    for i in range(11):
        t=i/10;p=Vector(hock).lerp(Vector(toe),t)
        rr=.015*(1-.32*t)*(1+.07*cos(i*pi));leg_rings.append((tuple(p),rr,rr*.92))
    loft(leg_rings,5,lambda p,i:{c:1-min(.4,max(0,(i-7)*.14)),d:min(.4,max(0,(i-7)*.14))},n=14)
    for j in range(4):
        if j==3:end=(x-s*.013,.047,.012); mid=(x-s*.008,.022,.018)
        else:
            q=j-1;end=(x+q*.035,-.078+abs(q)*.018,.010);mid=(x+q*.018,-.033,.016)
        tb='digit_%s_%d'%(l,j); B[tb]=(toe,mid,d)
        loft([(toe,.010,.009),(mid,.008,.006),(end,.005,.005)],5,lambda p,i:{d:1-i*.5,tb:i*.5},n=9)
        direction=(Vector(end)-Vector(mid)).normalized();cl=Vector(end)+.012*direction;cl.z=.004
        loft([(end,.0055,.0048),(tuple(cl),.0013,.0015)],9,{tb:1},n=8)
# Build a one-material texture atlas with padded regions (no extra draw per feather/solid feature).
# Albedo and tangent normal textures are packed as two GPU samplers, opaque and double-sided.
size=1024 if not LOW else 512; cell=size//2; pad=5 if not LOW else 3
al=np.ones((size,size,4),dtype=np.float32); nm=np.ones((size,size,4),dtype=np.float32); nm[:,:,:3]=(.5,.5,1.)
region={0:(0,0),1:(cell,0),2:(0,cell)}
for idx,(x,y) in region.items():
    tag=MATS[idx].name
    for suf,dest in [('_albedo',al),('_normal',nm)]:
        im=bpy.data.images[tag+suf]
        pix=np.array(im.pixels[:],dtype=np.float32).reshape((im.size[1],im.size[0],4))
        coords=np.rint(np.linspace(0,im.size[0]-1,cell-2*pad)).astype(int)
        small=pix[coords[:,None],coords[None,:]]
        dest[y:y+cell,x:x+cell,:]=np.pad(small,((pad,pad),(pad,pad),(0,0)),mode='edge')
solid_regions={}
for i in range(3,len(MATS)):
    k=i-3;tile=cell//4; x=cell+(k%4)*tile;y=cell+(k//4)*tile
    co=tuple(MATS[i].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value)
    al[y:y+tile,x:x+tile,:]=co
    solid_regions[i]=((x+tile*.5)/size,(y+tile*.5)/size)
def packed_image(name,pix,space):
    i=bpy.data.images.new(name,width=size,height=size,alpha=False);i.colorspace_settings.name=space
    i.pixels.foreach_set(pix.reshape(-1));i.pack();i.filepath_raw=str(OUT/(name+'.png'));i.file_format='PNG';i.save();i.pack();return i
at=packed_image('HenAtlasAlbedo',al,'sRGB');nt=packed_image('HenAtlasNormal',nm,'Non-Color')
atlas=bpy.data.materials.new('HenFeatherAtlas');atlas.use_nodes=True;atlas.use_backface_culling=False
tr=atlas.node_tree;bs=tr.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.9
a=tr.nodes.new('ShaderNodeTexImage');a.image=at;tr.links.new(a.outputs['Color'],bs.inputs['Base Color'])
b=tr.nodes.new('ShaderNodeTexImage');b.image=nt;n=tr.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.48;tr.links.new(b.outputs['Color'],n.inputs['Color']);tr.links.new(n.outputs['Normal'],bs.inputs['Normal'])
mesh=bpy.data.meshes.new('HenSurface');mesh.from_pydata(V,[],F);mesh.update()
obj=bpy.data.objects.new('Hen',mesh);bpy.context.collection.objects.link(obj)
mesh.materials.append(atlas)
for poly,sm in zip(mesh.polygons,SM):poly.material_index=0;poly.use_smooth=sm
uv=mesh.uv_layers.new(name='FeatherUV')
for p,mi in zip(mesh.polygons,M):
    values=[UV[mesh.loops[i].vertex_index] for i in p.loop_indices]
    seam=mi==0 and max(u[0] for u in values)-min(u[0] for u in values)>.5
    for i,(u,v) in zip(p.loop_indices,values):
        if mi>=3:uv.data[i].uv=solid_regions[mi];continue
        if seam and u<.5:u+=1
        u=min(1,max(0,u));v=min(1,max(0,v))
        x,y=region[mi]
        uv.data[i].uv=((x+pad+.5+u*(cell-2*pad-1))/size,(y+pad+.5+v*(cell-2*pad-1))/size)
bpy.context.view_layer.objects.active=obj;obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
# ensure all skin vertices normalize weights
for name in B:
    vg=obj.vertex_groups.new(name=name)
    for i,ws in enumerate(W):
        tw=sum(ws.values());v=ws.get(name,0)
        if v>0:vg.add([i],v/tw,'REPLACE')
arm=bpy.data.armatures.new('HenSkeleton');rig=bpy.data.objects.new('HenRig',arm);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;obj.select_set(False);rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name,(a,b,parent) in B.items():
    n=arm.edit_bones.new(name);n.head=a;n.tail=b
    if parent:n.parent=arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT');obj.parent=rig;obj.modifiers.new('HenSkin','ARMATURE').object=rig
rig.animation_data_create()
def begin(name):
    ac=bpy.data.actions.new(name);ac.use_fake_user=True;rig.animation_data.action=ac
    for pb in rig.pose.bones:pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion();pb.location=(0,0,0)
    return ac
def key(name,frame,angle=0,axis=(1,0,0),offset=(0,0,0)):
    pb=rig.pose.bones[name];r=pb.bone.matrix_local.to_quaternion().inverted()
    pb.rotation_quaternion=Quaternion(r@Vector(axis),angle);pb.location=r@Vector(offset)
    pb.keyframe_insert('rotation_quaternion',frame=frame);pb.keyframe_insert('location',frame=frame)
def keyed(frame,vals):
    for k in B:
        a,axis,off=vals.get(k,(0,(1,0,0),(0,0,0)));key(k,frame,a,axis,off)
def val(a,axis=(1,0,0),off=(0,0,0)):return a,axis,off
def finish(ac):
    for fc in ac.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='BEZIER'
def gait(name,frames,span,flex):
    ac=begin(name)
    for f in range(1,frames+2,2):
        t=tau*(f-1)/frames;v={'body':val(.021*sin(t),axis=(0,1,0),off=(0,0,.004*(1-cos(2*t)))),
            'neck_base':val(.08*sin(2*t),off=(0,.016*sin(2*t),0)),
            'neck_top':val(-.06*sin(2*t)), 'tail':val(.025*sin(2*t))}
        for s,l in [(-1,'R'),(1,'L')]:
            p=t+(pi if s<0 else 0);lift=max(0,sin(p))
            u=span*cos(p);bend=flex*lift
            v['thigh_'+l]=val(u);v['shin_'+l]=val(-bend)
            v['tarsus_'+l]=val(-.45*u+.58*bend);v['toes_'+l]=val(-.5*u+.4*bend)
            for j in range(4):v['digit_%s_%d'%(l,j)]=val(.25*lift)
        keyed(f,v)
    finish(ac)
gait('walk',30,.40,.36)
gait('run',20,.60,.60)
for name,keys in {
'idle':[(1,0,0,0,0),(18,-.05,.06,0,.01),(36,.03,-.04,.025,0),(60,-.04,.06,0,.007),(90,0,0,0,0)],
'peck':[(1,0,0,0,0),(10,.8,.35,.07,0),(16,1.03,.60,-.07,.10),(23,.88,.44,.05,0),(29,1.10,.60,-.07,.10),(38,.60,.22,0,0),(50,0,0,0,0)],
'drink':[(1,0,0,0,0),(12,.90,.45,.09,0),(20,1.08,.57,.07,.09),(27,.24,-.20,-.08,.02),(36,-.16,-.17,-.09,.12),(48,0,0,0,0)],
'alert':[(1,0,0,0,0),(9,-.15,-.24,-.07,.03),(28,-.1,-.08,-.08,0),(45,0,0,0,0)],
}.items():
    ac=begin(name)
    for f,k1,k2,khead,jaw in keys:
        lowering=name in ('peck','drink')
        v={'neck_base':val(k1,off=(0,0,-max(0,k1)*.012 if lowering else 0)),
           'neck_top':val(k2),'head':val(khead),'jaw':val(jaw),
           'tail':val(.035*sin(f*.2))}
        if lowering:
            k=max(0,k1)
            v['body']=val(.17*k)
            for l in ('L','R'):
                v['thigh_'+l]=val(-.43*k)
                v['shin_'+l]=val(.68*k)
                v['tarsus_'+l]=val(-.25*k)
                v['toes_'+l]=val(-.17*k)
        keyed(f,v)
    finish(ac)
# Feather and wing motion actual articulation, naturally suitable wing-set stretch.
ac=begin('wing_stretch')
for f,t in [(1,0),(12,.5),(24,1),(40,.8),(60,0)]:
    v={'wing_L':val(-.55*t,(0,1,0)),'wing_R':val(.55*t,(0,1,0)),
       'wing_tip_L':val(-.23*t,(0,0,1)),'wing_tip_R':val(.23*t,(0,0,1)),
       'neck_base':val(-.08*t),'tail':val(.13*t)}
    keyed(f,v)
finish(ac)
ac=begin('scratch')
for f,t in [(1,0),(10,.9),(18,-.4),(25,.85),(33,-.38),(40,.8),(58,0)]:
    v={'thigh_L':val(.45*t),'shin_L':val(-.55*abs(t)),'tarsus_L':val(.36*abs(t)-.2*t),'toes_L':val(.14*t),'tail':val(.08*t),
       'body':val(-.06*abs(t),axis=(0,1,0)),'neck_base':val(.08*abs(t))}
    keyed(f,v)
finish(ac)
# Correct overall contact elevation against actual deformed mesh each frame.
# Not individual foot IK or terrain fitting; fixed root contact only.
beak_indices=sorted(set(idx for f,mi in zip(F,M) if mi==4 for idx in f)); clip_metrics={}
for ac in bpy.data.actions:
    rig.animation_data.action=ac
    lo,hi=map(int,ac.frame_range);min_beak=1e9;max_beak=-1e9
    for f in range(lo,hi+1):
        bpy.context.scene.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get();ev=obj.evaluated_get(dg);em=ev.to_mesh()
        bottom=min((ev.matrix_world@v.co).z for v in em.vertices);beak=min((ev.matrix_world@em.vertices[i].co).z for i in beak_indices);ev.to_mesh_clear()
        root=rig.pose.bones['body'];target=.004
        if ac.name=='run':target+=.015*max(0,sin(tau*(f-lo)/max(1,hi-lo)*2))**2
        root.location+=root.bone.matrix_local.to_quaternion().inverted()@Vector((0,0,target-bottom))
        root.keyframe_insert('location',frame=f)
        min_beak=min(min_beak,beak+target-bottom);max_beak=max(max_beak,beak+target-bottom)
    finish(ac)
    clip_metrics[ac.name]={'beak_min_m':min_beak,'beak_max_m':max_beak}
import json
(OUT/'clip-beak-metrics.json').write_text(json.dumps(clip_metrics,indent=2))
rig.animation_data.action=None
for p in rig.pose.bones:p.rotation_quaternion=Quaternion();p.location=(0,0,0)
bpy.context.scene.frame_set(1)
bpy.ops.export_scene.gltf(filepath=str(OUT/'hen-candidate.glb'),export_format='GLB',export_animation_mode='ACTIONS',export_force_sampling=True,export_optimize_animation_size=True,export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'hen-candidate.blend'))
print('HEN_TRIANGLES',sum(len(f)-2 for f in F),'BONES',len(B),'ACTIONS',[a.name for a in bpy.data.actions],flush=True)
