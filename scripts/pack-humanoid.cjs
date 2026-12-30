const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const hash=b=>require('node:crypto').createHash('sha256').update(b).digest('hex')
const root=process.argv[2]||'C:/GameStudio/Assets/Blender/knight_classes/exports'
function read(b){
 const n=b.readUInt32LE(12),g=JSON.parse(b.toString('utf8',20,20+n)),bin=b.subarray(28+n)
 assert.equal(b.readUInt32LE(8),b.length)
 return {g,bin}
}

const out=path.resolve(process.argv[3]||'shared-humanoid.glb')
const files=fs.readdirSync(root).filter(f=>/\.glb$/i.test(f)&&path.resolve(root,f)!==out)
const parts=files.filter(f=>/^part-[a-z0-9_-]+\.glb$/i.test(f))
const full=files.filter(f=>!parts.includes(f)&&!/-lod\d+\.glb$/i.test(f)).sort()
const load=f=>read(fs.readFileSync(path.join(root,f)))
const bytes=(m,i)=>{
 const v=m.g.bufferViews[i],start=v.byteOffset||0
 const b=m.bin.subarray(start,start+v.byteLength)
 assert.equal(b.length,v.byteLength)
 return b
}
function motion(m){
 const a=m.g.animations
 assert(a?.length,'Missing motion library')
 const ids=a.flatMap(x=>x.samplers.flatMap(s=>[s.input,s.output]))
 assert(Math.min(...ids)===7)
 const views=m.g.bufferViews.slice(10).map((v,i)=>[v.byteLength,hash(bytes(m,i+10))])
 return hash(JSON.stringify([a,m.g.accessors.slice(7),views]))
}
function pack(){
 assert(full.length>=2,'Need two distinct full character exports')
 const master=full.find(f=>load(f).g.animations?.length)
 assert(master,'Missing master animations')
 full.unshift(...full.splice(full.indexOf(master),1))
 const first=load(master),g=structuredClone(first.g),signature=motion(first)
 const chunks=[first.bin],images=new Map(),geometries=new Set()
 let size=first.bin.length
 const addView=(m,i)=>{
   const v=m.g.bufferViews[i],data=bytes(m,i)
   const pad=Buffer.alloc((4-size%4)%4)
   chunks.push(pad,data)
   size+=pad.length
   const j=g.bufferViews.push({...v,byteOffset:size})-1
   size+=data.length
   return j
 }
 g.nodes[42].children=[40]
 g.nodes[42].name=g.skins[0].name='SharedHumanoid'
 g.scenes=[]
 for(const f of [...full,...files.filter(x=>!full.includes(x)&&!parts.includes(x)).sort(),...parts]){
   const m=load(f),s=m.g,name=f.slice(0,-4)
   assert.equal(s.nodes.length,43)
   assert.deepEqual(s.nodes.slice(0,41),first.g.nodes.slice(0,41),f+' rest pose')
   assert.deepEqual({...s.nodes[42],name:''},{...first.g.nodes[42],name:''})
   assert.deepEqual(s.skins[0].joints,g.skins[0].joints)
   assert.equal(s.skins[0].inverseBindMatrices,6)
   assert.deepEqual(s.accessors[6],g.accessors[6])
   assert(bytes(m,9).equals(bytes(first,9)),f+' bind pose')
   assert.deepEqual(s.samplers,g.samplers)
   assert.equal(s.meshes.length,1)
   assert.equal(s.meshes[0].primitives.length,1)
   assert.equal(s.nodes[41].skin,0)
   assert.equal(s.nodes[41].mesh,0)
   if(full.includes(f)){
     geometries.add(hash(bytes(m,s.accessors[s.meshes[0].primitives[0].attributes.POSITION].bufferView)))
   }else if(!parts.includes(f))assert(full.includes(f.replace(/-lod\d+\.glb$/i,'.glb')),'Orphan LOD')
   if(s.animations?.length)assert.equal(motion(m),signature,f+' different animation data')
   const base=f===full[0]
   const ids=s.images.map((im,i)=>{
     const key=hash(bytes(m,im.bufferView))
     if(base)images.set(key,i)
     if(!images.has(key))images.set(key,g.images.push({...im,bufferView:addView(m,im.bufferView)})-1)
     return images.get(key)
   })
   let node=41
   if(!base){
     const tex=s.textures.map(t=>g.textures.push({...t,source:ids[t.source]})-1)
     assert.equal(s.materials.length,1)
     const mat=s.materials[0]
     for(const obj of [mat,mat.pbrMetallicRoughness])for(const [k,v] of Object.entries(obj))
       if(k.endsWith('Texture')){assert(Number.isInteger(tex[v.index]));v.index=tex[v.index]}
     const mesh=s.meshes[0],p=mesh.primitives[0]
     assert(!p.targets&&!p.extensions&&!mat.extensions)
     p.material=g.materials.push(mat)-1
     const copy=i=>{
       const a=s.accessors[i]
       assert(!a.sparse&&i<6)
       return g.accessors.push({...a,bufferView:addView(m,a.bufferView)})-1
     }
     p.indices=copy(p.indices)
     for(const k of Object.keys(p.attributes))p.attributes[k]=copy(p.attributes[k])
     node=g.nodes.push({...s.nodes[41],mesh:g.meshes.push(mesh)-1})-1
   }
   if(parts.includes(f)){
     assert(!s.animations?.length,'Parts must use the shared clips')
     g.nodes[node].name=name
     for(const scene of g.scenes)scene.nodes.push(node)
   }else g.scenes.push({name,nodes:[42,node]})
 }
 assert(geometries.size>=2,'Copies of one character cannot establish reuse')
 g.buffers[0].byteLength=size
 const json=Buffer.from(JSON.stringify(g)),j=Buffer.concat([json,Buffer.alloc((4-json.length%4)%4,32)])
 const b=Buffer.concat([...chunks,Buffer.alloc((4-size%4)%4)])
 const u=n=>{let a=Buffer.alloc(4);a.writeUInt32LE(n);return a}
 const result=Buffer.concat([Buffer.from('glTF'),u(2),u(28+j.length+b.length),u(j.length),Buffer.from('JSON'),j,u(b.length),u(0x004e4942),b])
 const check=read(result)
 // Verify all source animation bytes are preserved in place.
 assert(check.bin.subarray(0,first.bin.length).equals(first.bin))
 assert.deepEqual(check.g.animations,first.g.animations)
 const data=(m,i)=>bytes(m,m.g.accessors[i].bufferView)
 for(const scene of [...check.g.scenes,...parts.map((f,i)=>({name:f.slice(0,-4),nodes:[42,check.g.scenes[0].nodes[i+2]]}))]){
   const orig=load(scene.name+'.glb')
   const p=check.g.meshes[check.g.nodes[scene.nodes[1]].mesh].primitives[0],q=orig.g.meshes[0].primitives[0]
   for(const k of Object.keys(q.attributes))assert(data(check,p.attributes[k]).equals(data(orig,q.attributes[k])))
   assert(data(check,p.indices).equals(data(orig,q.indices)))
   const textures=(m,i)=>{
     const mat=m.g.materials[i],r=mat.pbrMetallicRoughness
     return [mat.normalTexture,r.baseColorTexture,r.metallicRoughnessTexture].map(t=>hash(bytes(m,m.g.images[m.g.textures[t.index].source].bufferView)))
   }
   assert.deepEqual(textures(check,p.material),textures(orig,q.material))
 }
 const before=files.reduce((n,f)=>n+fs.statSync(path.join(root,f)).size,0)
 if(fs.existsSync(out))assert(fs.readFileSync(out).equals(result),'Choose a new output path')
 else fs.writeFileSync(out,result,{flag:'wx'})
 console.log({characters:full.length,scenes:g.scenes.length,clips:g.animations.length,before,after:result.length})
}
pack()
