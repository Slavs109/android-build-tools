"""Original offline procedural wool material. Irregular fibrous curls, no straight cell borders.
1024 and 512 albedo and subtle tangent-space maps. Deterministic and seamless."""
import numpy as np, sys, math
from PIL import Image,ImageDraw,ImageFilter
from pathlib import Path
p=Path(sys.argv[1]);p.mkdir(parents=True,exist_ok=True)
n=1024
rng=np.random.default_rng(1037125)
# physically plausible subtle low-frequency wool bunch variation using periodic noises.
def smooth_noise(grid):
    g=rng.random((grid,grid))
    a=np.arange(n)*grid/n; k=a.astype(int);f=a-k;f=f*f*(3-2*f)
    r0=g[np.ix_(k,k)]*(1-f[None,:])+g[np.ix_(k,(k+1)%grid)]*f[None,:]
    r1=g[np.ix_((k+1)%grid,k)]*(1-f[None,:])+g[np.ix_((k+1)%grid,(k+1)%grid)]*f[None,:]
    return r0*(1-f[:,None])+r1*f[:,None]
macro=smooth_noise(10);mid=smooth_noise(31);micro=smooth_noise(91)
# irregular wool locks: each random cluster forms partial spirals and curved
# fine fibers. No Voronoi hard borders or repetitive round "cobble" cells.
img=Image.new('L',(n,n),125);dr=ImageDraw.Draw(img)
def draw_periodic(points,c,width):
    for oy in (-n,0,n):
        for ox in (-n,0,n):
            if max(x+ox for x,y in points)<0 or min(x+ox for x,y in points)>=n or max(y+oy for x,y in points)<0 or min(y+oy for x,y in points)>=n:continue
            dr.line([(int(x+ox),int(y+oy)) for x,y in points],fill=c,width=width,joint='curve')
for _ in range(4200):
    x,y=rng.uniform(0,n,2)
    rx=rng.uniform(3.0,10.5);ry=rx*rng.uniform(.55,1.15);ang=rng.uniform(0,2*math.pi);phase=rng.uniform(0,2*math.pi)
    count=rng.integers(2,5)
    shade=rng.integers(102,156)
    for j in range(count):
        off=(j-(count-1)*.5)*rng.uniform(.9,2.3)
        theta=np.linspace(phase,phase+rng.uniform(2.2,4.6),13)
        rad=np.linspace(.65,1.2,len(theta))
        coords=[]
        for t,r in zip(theta,rad):
            xx=(rx+off)*r*math.cos(t);yy=(ry+off)*r*math.sin(t)
            coords.append((x+xx*math.cos(ang)-yy*math.sin(ang),y+xx*math.sin(ang)+yy*math.cos(ang)))
        draw_periodic(coords,int(shade+rng.integers(-12,13)),int(rng.integers(1,3)))
fiber=np.asarray(img.filter(ImageFilter.GaussianBlur(.45)),dtype=np.float32)/255
# Small varying crimp shadows + broad wool tufts. Value contrasts restrained.
q=.865+.052*(macro-.5)+.087*(mid-.5)+.038*(micro-.5)+.16*(fiber-.50)
rgb=np.clip(np.stack([q*.74,q*.693,q*.607],axis=-1),0,1)
height=.35*mid+.17*micro+.47*fiber
# Soft normals: avoid harsh polygons or simulated stones.
du=(np.roll(height,-1,1)-np.roll(height,1,1))*.58
dv=(np.roll(height,1,0)-np.roll(height,-1,0))*.58
normal=np.stack([-du,-dv,np.ones_like(du)],axis=-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
col=Image.fromarray(np.round(rgb*255).astype('uint8'),'RGB');norm=Image.fromarray(np.round((normal*.5+.5)*255).astype('uint8'),'RGB')
for size in (1024,512):
 col.resize((size,size),Image.Resampling.LANCZOS).save(p/f'wool_albedo_{size}.png')
 norm.resize((size,size),Image.Resampling.LANCZOS).save(p/f'wool_normal_{size}.png')
print('Original seeded fine-fiber wool textures complete')
