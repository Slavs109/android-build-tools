#!/usr/bin/env python3
"""Offline, auditable asset derivatives for Hollowmere's unapproved vertical slice.

Source GLBs and exact pinned WebP blobs are unchanged. Add missing texture data
and disable a duplicate authoring bake mesh. Native skeletons/animation channels
and original skinned mesh primitives remain exactly preserved. For a fox LOD,
disable the separate protruding fur mesh while retaining the painted/normal base.
"""
from pathlib import Path
import hashlib, io, json, struct, sys
from PIL import Image

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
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

def texture(j,b,source):
    """Convert exact decoded WebP pixels to PNG (glTF core image encoding)."""
    im=Image.open(source); f=io.BytesIO();im.save(f,format='PNG'); png=f.getvalue()
    assert Image.open(io.BytesIO(png)).tobytes()==im.tobytes()
    b+=b'\0'*((-len(b))%4); offset=len(b);b+=png
    views=j.setdefault('bufferViews',[]); vi=len(views);views.append({'buffer':0,'byteOffset':offset,'byteLength':len(png)})
    images=j.setdefault('images',[]); ii=len(images);images.append({'name':source.stem,'bufferView':vi,'mimeType':'image/png'})
    samplers=j.setdefault('samplers',[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}])
    tex=j.setdefault('textures',[]); ti=len(tex);tex.append({'source':ii,'sampler':0});return {'index':ti}

def disable_node_mesh(j,node_name):
    matches=[x for x in j['nodes'] if x.get('name')==node_name]
    assert len(matches)==1 and 'mesh' in matches[0]
    m=matches[0];m.pop('mesh');m.pop('skin',None);m['name']='Disabled '+node_name

def unchanged(original,derived):
    for prop in ('animations','skins','meshes','accessors'):
        assert original[prop]==derived[prop],prop
    for i in original['skins'][0]['joints']:
        assert original['nodes'][i]==derived['nodes'][i],i

def main():
    src=Path(sys.argv[1]);dst=Path(sys.argv[2]);dst.mkdir(parents=True,exist_ok=True)
    mode=sys.argv[3] if len(sys.argv)>3 else 'amber'
    assert mode in ('amber','clean')
    wolf_name='wolf_'+mode+'.glb'
    fox=src/'fox/frontier-fox-v3-standard.glb';wolf=src/'frontier-wolf/wolf.glb'
    j,b=read(fox);original,_=read(fox)
    disable_node_mesh(j,'Reference directional fur close')
    # Modest saturation/brightness correction via material multiplier; original
    # PBR maps, texture pixels, skin weights, and native motion remain intact.
    j['materials'][0]['pbrMetallicRoughness']['baseColorFactor']=[0.91,0.96,0.97,1.0]
    unchanged(original,j);write(dst/'fox_clean.glb',j,b)
    j,b=read(wolf);original,_=read(wolf);disable_node_mesh(j,'Light')
    root=src/'frontier-wolf'; files={name:root/('wolf_'+name+'.webp') for name in ('color','eye','hair_color','hair_normal','hair_orm','normal','orm')}
    t={name:texture(j,b,path) for name,path in files.items()}
    body,eye,hair=j['materials'];body['pbrMetallicRoughness']={'baseColorTexture':t['color'],'metallicFactor':0.0,'roughnessFactor':1.0,'metallicRoughnessTexture':t['orm']};body['occlusionTexture']=dict(t['orm'],strength=.75);body['normalTexture']=dict(t['normal'],scale=.42)
    eye['pbrMetallicRoughness']=({'baseColorTexture':t['eye'],'baseColorFactor':[.38,.34,.28,1.0],'metallicFactor':0.0,'roughnessFactor':.52} if mode=='amber' else {'baseColorTexture':t['eye'],'metallicFactor':0.0,'roughnessFactor':.40})
    hair['pbrMetallicRoughness']={'baseColorTexture':t['hair_color'],'metallicFactor':0.0,'roughnessFactor':1.0,'metallicRoughnessTexture':t['hair_orm']};hair['occlusionTexture']=dict(t['hair_orm'],strength=.75);hair['normalTexture']=dict(t['hair_normal'],scale=.28)
    hair['alphaMode']='MASK';hair['alphaCutoff']=.52
    unchanged(original,j);write(dst/wolf_name,j,b)
    print(json.dumps({'method':'exact pinned WebP pixels losslessly packed PNG; material and mesh-node changes only','source':{'fox':digest(fox),'wolf':digest(wolf),'textures':{name:digest(p) for name,p in files.items()}},'derived':{name:digest(dst/name) for name in ('fox_clean.glb',wolf_name)},'animations_unchanged':True,'skin_unchanged':True,'original_primitive_geometry_unchanged':True},indent=2))
if __name__=='__main__':main()
