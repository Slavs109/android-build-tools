#!/usr/bin/env python3
"""Prune unused GLB buffers/materials after deterministic review retarget. Preserve all
active geometry/skin/animation/texture accessor bytes exactly, only remap indices.
Supported one-buffer glTF subset with no sparse/external data/extension refs.
"""
from pathlib import Path
import sys,json,hashlib,copy
from prepare_candidates import read,write

def main():
 src=Path(sys.argv[1]);out=Path(sys.argv[2]);j,b=read(src);orig,_=read(src);assert not j.get('extensionsUsed') and len(j['buffers'])==1 and not any('sparse' in a for a in j['accessors']);
 def retain(key,used):
  keep=sorted(set(used));m={i:k for k,i in enumerate(keep)};j[key]=[j[key][i] for i in keep];return m
 mm=retain('meshes',[n['mesh'] for n in j['nodes'] if 'mesh'in n]);
 for n in j['nodes']:
  if 'mesh'in n:n['mesh']=mm[n['mesh']]
 mats=retain('materials',[p['material'] for m in j['meshes'] for p in m['primitives'] if 'material'in p]);tex=[]
 for m in j['meshes']:
  for p in m['primitives']:
   if 'material'in p:p['material']=mats[p['material']]
 def texrefs(mat):
  for k in ('normalTexture','occlusionTexture','emissiveTexture'):
   if k in mat:yield mat[k]
  for k in ('baseColorTexture','metallicRoughnessTexture'):
   if k in mat.get('pbrMetallicRoughness',{}):yield mat['pbrMetallicRoughness'][k]
 for m in j['materials']:tex+=list(texrefs(m))
 tm=retain('textures',[v['index'] for v in tex]);
 for v in tex:v['index']=tm[v['index']]
 im=retain('images',[t['source'] for t in j['textures']]);sm=retain('samplers',[t['sampler'] for t in j['textures'] if 'sampler'in t]);
 for t in j['textures']:
  t['source']=im[t['source']]
  if 'sampler'in t:t['sampler']=sm[t['sampler']]
 # Drop orphan keyframe samplers left by rest/ground track adaptation.
 for a in j['animations']:
  keep=sorted({c['sampler'] for c in a['channels']}); rem={v:i for i,v in enumerate(keep)};a['samplers']=[a['samplers'][i]for i in keep]
  for c in a['channels']:c['sampler']=rem[c['sampler']]
 acc=[]
 for m in j['meshes']:
  for p in m['primitives']:
   acc+=list(p['attributes'].values());acc.append(p['indices'])
 for s in j['skins']:acc.append(s['inverseBindMatrices'])
 for a in j['animations']:
  for s in a['samplers']:acc.extend([s['input'],s['output']])
 ma=retain('accessors',acc)
 for m in j['meshes']:
  for p in m['primitives']:
   p['attributes']={k:ma[v]for k,v in p['attributes'].items()};p['indices']=ma[p['indices']]
 for s in j['skins']:s['inverseBindMatrices']=ma[s['inverseBindMatrices']]
 for a in j['animations']:
  for s in a['samplers']:
   s['input']=ma[s['input']];s['output']=ma[s['output']]
 views=retain('bufferViews',[a['bufferView']for a in j['accessors']]+[i['bufferView']for i in j['images']]);
 for a in j['accessors']:a['bufferView']=views[a['bufferView']]
 for i in j['images']:i['bufferView']=views[i['bufferView']]
 packed=bytearray();hashes=[]
 for v in j['bufferViews']:
  d=b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];packed+=b'\0'*((-len(packed))%4);v['byteOffset']=len(packed);packed+=d;hashes.append(hashlib.sha256(d).hexdigest())
 write(out,j,packed);x,y=read(out);assert [hashlib.sha256(y[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]).hexdigest() for v in x['bufferViews']]==hashes
 print(json.dumps({'source_bytes':src.stat().st_size,'derived_bytes':out.stat().st_size,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'derived_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'preserved_active_view_bytes':len(hashes),'active_meshes':len(x['meshes']),'active_images':len(x['images']),'native_animations':len(x['animations'])},indent=2))
if __name__=='__main__':main()
