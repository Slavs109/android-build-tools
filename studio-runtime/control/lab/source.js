import {sha256} from '@noble/hashes/sha256'
import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'

const roles = {p:'Pawn',n:'Knight',b:'Bishop',r:'Rook',q:'Queen',k:'King'}
const $ = s => document.querySelector(s)
const gallery=await fetch('/gallery').then(r=>r.ok?r.json():[]).catch(()=>[])
const models=gallery.filter(name=>/^[a-zA-Z0-9_-]+\.glb$/i.test(name))
const label=name=>name.replace(/_/g,' ').replace(/\.glb$/i,'')
const db = await new Promise((ok,fail)=>{
  const req = indexedDB.open('StudioArt',1)
  req.onupgradeneeded = ()=>{
    for (const key of ['reviews','files']) req.result.createObjectStore(key,{autoIncrement:true})
  }
  req.onsuccess = ()=>ok(req.result)
  req.onerror = ()=>fail(req.error)
})
function store(key,method,arg){
  return new Promise((ok,fail)=>{
    const tx=db.transaction(key,method==='add'?'readwrite':'readonly')
    const req=tx.objectStore(key)[method](arg)
    tx.oncomplete=()=>ok(req.result)
    tx.onabort=()=>fail(tx.error)
  })
}
async function digest(bytes){
  return Array.from(crypto.subtle?new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)):sha256(new Uint8Array(bytes)),n=>n.toString(16).padStart(2,'0')).join('')
}
async function historyList(){
  const records=await store('reviews','getAll')
  $('ol').replaceChildren(...records.reverse().map(r=>{
    const li=document.createElement('li')
    li.textContent=[r.time,r.name,r.hash.slice(0,10),r.decision,r.note].join(' · ')
    return li
  }))
  $('#export').onclick=()=>{
    const a=document.createElement('a')
    a.download='art-review.json'
    a.href=URL.createObjectURL(new Blob([JSON.stringify(records,null,2)],{type:'application/json'}))
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),5000)
  }
}
await historyList()

function miniature(id){
  const scene=new T.Group()
  const materials=ArmyChessModels.materials.map((name,i)=>new T.MeshStandardMaterial({
    name,color:[0x388495,0xa4b5ce,0x292e46,0xeec169,0x623a29,0xefba94,0xfff9ea][i],
    roughness:0.62,metalness:i===1||i===3?0.45:0,side:T.DoubleSide
  }))
  for(const p of ArmyChessModels.models[id].parts){
    const geometry=new T.BufferGeometry(), vertices=[]
    for(const [a,b,c,m] of p.faces){
      geometry.addGroup(vertices.length/3,3,m)
      for(const i of [a,b,c]) vertices.push(...p.vertices[i])
    }
    geometry.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
    geometry.computeVertexNormals()
    const mesh=new T.Mesh(geometry,materials)
    mesh.name=p.name
    scene.add(mesh)
  }
  scene.rotation.x=-Math.PI/2
  scene.rotation.y=Math.PI
  return {scene,animations:[]}
}
async function parse(bytes){
  const manager=new T.LoadingManager()
  manager.setURLModifier(url=>{
    if(!/^(blob:|data:)/.test(url)) throw Error('Embed all textures and buffers in the GLB.')
    return url
  })
  if(new DataView(bytes).getUint32(0,true)!==0x46546c67) throw Error('Choose a binary glTF model.')
  return new GLTFLoader(manager).parseAsync(bytes,'')
}
function dispose(root){
  const resources=new Set()
  root.traverse(obj=>{
    for(const res of [obj.geometry,obj.skeleton,...[obj.material].flat()]){
      if(!res) continue
      resources.add(res)
      if(res.isMaterial) for(const v of Object.values(res)) if(v?.isTexture) resources.add(v)
    }
  })
  for(const r of resources){ r.image?.close?.(); r.dispose() }
}

async function panel(id,initial){
  const el=$('template').content.firstElementChild.cloneNode(true)
  $('main').append(el)
  const get=s=>el.querySelector(s)
  get('b').textContent=id
  const versions=get('.versions'), stage=get('.stage'), clips=get('.clips'), rig=get('.rig')
  const decisions=[...get('textarea').nextElementSibling.children]
  const info=get('output')
  const warn=e=>info.textContent=e.message
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(36,1,0.01,100)
  const renderer=new T.WebGLRenderer({alpha:true,antialias:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.5))
  stage.append(renderer.domElement)
  const orbit=new OrbitControls(camera,renderer.domElement)
  const light=new T.DirectionalLight(0xffedd8,2.35)
  light.position.set(4,6,5)
  scene.add(light,new T.HemisphereLight(0xf4f8ff,0xe7ddff,1.6))
  let asset, mixer, helper, current, action, dirty=true, loading=false
  const draw=()=>{dirty=true}
  orbit.addEventListener('change',draw)
  const reset=()=>{
    const box=new T.Box3()
    asset.scene.updateMatrixWorld(true)
    asset.scene.traverseVisible(o=>{if(o.isMesh)box.expandByObject(o)})
    const radius=box.getSize(new T.Vector3()).length()/2 || 1
    box.getCenter(orbit.target)
    camera.near=radius/100
    camera.far=radius*100
    camera.position.copy(orbit.target).addScaledVector(new T.Vector3(.25,.15,1),radius*3.4/Math.min(1,camera.aspect))
    camera.updateProjectionMatrix()
    orbit.update()
    draw()
  }
  get('.reset').onclick=reset
  new ResizeObserver(()=>{
    renderer.setSize(stage.clientWidth,stage.clientHeight,false)
    camera.aspect=stage.clientWidth/stage.clientHeight
    camera.updateProjectionMatrix()
    draw()
  }).observe(stage)
  let last=performance.now()
  function frame(now){
    if(mixer?.timeScale){
      if(now-last<32&&!dirty){requestAnimationFrame(frame);return}
      mixer.update(Math.min((now-last)/1000,.08))
      updateTime()
      draw()
    }
    if(dirty){renderer.render(scene,camera);dirty=false}
    last=now
    requestAnimationFrame(frame)
  }
  requestAnimationFrame(frame)
  rig.onchange=()=>{helper.visible=rig.checked;draw()}
  const play=get('.play')
  const seek=get('.transport input'),speed=get('.transport select')
  const joints=get('.pose select'),edits=new Map()
  function updateTime(){
    seek.value=action.time
    get('.transport span').textContent=action.time.toFixed(2)+' / '+Number(seek.max).toFixed(2)+' s'
  }
  function clearPose(){
    for(const [bone,state] of edits)bone.quaternion.copy(state.origin)
    edits.clear()
    joints.onchange()
    draw()
  }
  get('.pose button').onclick=clearPose
  joints.onchange=()=>{
    const bone=helper.bones[joints.selectedIndex]
    if(!bone)return
    const angles=get('.angles')
    angles.replaceChildren()
    for(const [i,axis] of ['X','Y','Z'].entries()){
      const row=document.createElement('label'), slider=document.createElement('input'),out=document.createElement('span')
      slider.type='range'
      slider.min=-180
      slider.max=180
      slider.value=edits.get(bone)?.degrees[i]||0
      out.textContent=slider.value+'°'
      slider.oninput=()=>{
        if(mixer?.timeScale)play.onclick()
        if(!edits.has(bone))edits.set(bone,{origin:bone.quaternion.clone(),degrees:[0,0,0]})
        const state=edits.get(bone)
        state.degrees[i]=Number(slider.value)
        bone.quaternion.copy(state.origin).multiply(new T.Quaternion().setFromEuler(
          new T.Euler(...state.degrees.map(T.MathUtils.degToRad))))
        out.textContent=slider.value+'°'
        draw()
      }
      row.append(axis,slider,out)
      angles.append(row)
    }
  }
  seek.oninput=()=>{
    if(mixer.timeScale)play.onclick()
    clearPose()
    action.time=Math.min(Number(seek.value),Number(seek.max)-.00001)
    mixer.update(0)
    updateTime()
    draw()
  }
  speed.onchange=()=>{if(mixer.timeScale)mixer.timeScale=Number(speed.value)}
  play.onclick=()=>{
    if(!mixer.timeScale)clearPose()
    mixer.timeScale=mixer.timeScale?0:Number(speed.value)
    play.textContent=mixer.timeScale?'Pause':'Play'
  }
  clips.onchange=()=>{
    clearPose()
    mixer.stopAllAction()
    const clip=asset.animations[clips.selectedIndex]
    action=mixer.clipAction(clip).play()
    seek.max=clip.duration
    mixer.timeScale=Number(speed.value)
    mixer.update(0)
    updateTime()
    play.textContent='Pause'
  }
  const config=()=>Array.from(el.querySelectorAll('.parts input,.wardrobe select'),input=>({
    name:input.getAttribute('aria-label')||input.parentElement.textContent,value:input.type==='checkbox'?input.checked:input.value
  }))
  function controls(){
    const parts=get('.parts')
    parts.replaceChildren()
    function add(name,type,value,set){
      const label=document.createElement('label'), input=document.createElement('input')
      label.textContent=name
      input.type=type
      if(type==='range'){input.min=0;input.max=1;input.step=.01}
      if(type==='checkbox') input.checked=value
      else input.value=value
      input.oninput=()=>{set(type==='checkbox'?input.checked:input.value);draw()}
      label.prepend(input)
      parts.append(label)
    }
    const materials=new Set()
    const catalog=asset.scene.userData.studioEquipment
    const wardrobe=get('.wardrobe div')
    wardrobe.replaceChildren()
    get('.wardrobe').hidden=!catalog
    if(catalog){
      const fields=new Map()
      function field(key,items,optional){
        const row=document.createElement('label'),select=document.createElement('select')
        select.setAttribute('aria-label',key)
        if(optional)select.add(new Option('None',''))
        for(const item of items)select.add(new Option(label(item),item))
        row.append(label(key),select)
        wardrobe.append(row)
        fields.set(key,select)
        return select
      }
      const preset=field('Preset',Object.keys(catalog.presets))
      const slots=Object.entries(catalog.slots)
      function apply(){
        const main=fields.get('main_hand'),off=fields.get('off_hand')
        if(off.disabled=catalog.two_handed.includes(main.value))off.value=''
        const face=fields.get('face'),helmet=fields.get('helmet')
        if(catalog.closed_helmets.includes(helmet.value)){
          const crop=catalog.face_crops[face.value]
          if(crop)face.value=crop
          else if(!Object.values(catalog.face_crops).includes(face.value)&&catalog.helmet_faces[helmet.value])
            face.value=catalog.helmet_faces[helmet.value]
        }
        for(const [key,items] of slots)for(const item of items){
          const node=asset.scene.getObjectByName(item)
          if(node)node.visible=fields.get(key).value===item
        }
        draw()
      }
      for(const [key,items] of slots){
        const slot=field(key,items,['main_hand','off_hand','helmet','cape'].includes(key))
        slot.onchange=()=>{
          preset.selectedIndex=-1
          if(catalog.face_blocks_helmet.includes(fields.get('face').value)){
            if(key==='helmet'&&slot.value)fields.get('face').value='Cropped_Head'
            else fields.get('helmet').value=''
          }
          apply()
        }
      }
      preset.onchange=()=>{
        for(const [key,items] of slots)fields.get(key).value=items.find(i=>catalog.presets[preset.value].includes(i))||''
        apply()
      }
      preset.value=catalog.default
      preset.onchange()
    }
    let count=0
    asset.scene.traverse(o=>{
      if(!o.isMesh) return
      const name=o.name||'Mesh '+(++count)
      if(!catalog)add(name,'checkbox',o.visible,v=>o.visible=v)
      for(const mat of [o.material].flat()) materials.add(mat)
      for(const [key,i] of Object.entries(o.morphTargetDictionary||{})){
        add(name+' / '+key,'range',o.morphTargetInfluences[i],v=>o.morphTargetInfluences[i]=Number(v))
      }
    })
    let i=0
    for(const m of materials){
      const title=m.name||'Surface '+(++i)
      if(m.color) add(title,'color','#'+m.color.getHexString(),v=>m.color.set(v))
      if(m.map){
        const texture=m.map
        add(title+' texture','checkbox',true,v=>{m.map=v?texture:null;m.needsUpdate=true})
      }
    }
  }
  function addVersion(v){
    if(!Array.from(versions.options).some(o=>o.value===v.hash))
      versions.add(new Option(v.name+' · '+v.hash.slice(0,8),v.hash))
  }
  for(const [key,name] of Object.entries(roles)) versions.add(new Option('Army Chess / '+name,key))
  for(const key of await store('files','getAllKeys')) addVersion(await store('files','get',key))
  async function load(key,file){
    if(loading)return
    loading=true
    decisions.forEach(b=>b.disabled=true)
    versions.disabled=true
    info.textContent='Opening model…'
    try{
      let next,version
      if(roles[key]){
        next=miniature(key)
        version={name:roles[key],hash:await digest(new TextEncoder().encode(JSON.stringify(ArmyChessModels.models[key])))}
      }else if(models.includes(key)){
        const response=await fetch('/gallery/'+encodeURIComponent(key))
        if(!response.ok)throw Error('Gallery model unavailable.')
        const bytes=await response.arrayBuffer()
        version={name:key,hash:await digest(bytes)}
        next=await parse(bytes)
      }else{
        if(file){
          if(file.size>64*1024*1024) throw Error('Model exceeds the local 64 MiB preview budget.')
          key=await digest(await file.arrayBuffer())
        }
        version=await store('files','get',key)
        const isNew=!version
        version??={name:file.name,hash:key,file}
        next=await parse(await version.file.arrayBuffer())
        if(isNew){
          await new Promise((ok,fail)=>{
            const tx=db.transaction('files','readwrite')
            tx.objectStore('files').put(version,key)
            tx.oncomplete=ok
            tx.onabort=()=>fail(tx.error)
          })
          document.dispatchEvent(new CustomEvent('imported',{detail:version}))
        }
      }
      if(asset){scene.remove(asset.scene,helper); dispose(asset.scene);helper.dispose()}
      asset=next
      current={name:version.name,hash:version.hash,key}
      versions.value=key
      scene.add(asset.scene)
      helper=new T.SkeletonHelper(asset.scene)
      helper.material.depthTest=false
      helper.renderOrder=99
      scene.add(helper)
      rig.checked=helper.visible=false
      rig.disabled=!helper.bones.length
      get('.pose').hidden=rig.disabled
      edits.clear()
      joints.replaceChildren(...helper.bones.map((bone,i)=>new Option(bone.name||'Joint '+(i+1),i)))
      joints.onchange()
      mixer=asset.animations.length?new T.AnimationMixer(asset.scene):null
      get('.transport').hidden=!mixer
      clips.disabled=play.disabled=!mixer
      clips.replaceChildren(...asset.animations.map((c,i)=>new Option(c.name||'Clip '+(i+1),i)))
      clips.selectedIndex=Math.max(0,asset.animations.findIndex(c=>/^idle$/i.test(c.name)))
      if(mixer) clips.onchange()
      else{clips.add(new Option('Static model'));play.textContent='Play'}
      controls()
      reset()
      get('textarea').value=''
      info.textContent=helper.bones.length+' bones · '+asset.animations.length+' clips · '+version.hash.slice(0,12)
    }catch(e){warn(e);versions.value=current?.key||''}
    finally{loading=versions.disabled=false;decisions.forEach(b=>b.disabled=!current)}
  }
  document.addEventListener('imported',e=>addVersion(e.detail))
  versions.onchange=()=>load(versions.value)
  const input=get('input[type=file]')
  input.onchange=()=>{if(input.files[0])load(null,input.files[0]);input.value=''}
  stage.ondragover=e=>e.preventDefault()
  stage.ondrop=e=>{e.preventDefault();if(e.dataTransfer.files[0])load(null,e.dataTransfer.files[0])}
  for(const button of decisions) button.onclick=async()=>{
    try{
      await store('reviews','add',{...current,decision:button.textContent,note:get('textarea').value,
        pose:[...edits].map(([bone,state])=>({joint:bone.name,index:helper.bones.indexOf(bone),angles:state.degrees})),
        seconds:mixer?action.time:null,rate:mixer?.timeScale,
        time:new Date().toISOString(),config:config(),clip:clips.value,rig:rig.checked})
      await historyList()
      info.textContent='Recorded · '+button.textContent+' · '+current.hash.slice(0,12)
    }catch(e){warn(e)}
  }
  for(const name of models)versions.add(new Option(label(name),name))
  await load(models.find(name=>(id==='A'?/ModularKnightV4/i:/-dog\.glb/i).test(name))||initial)
}
await Promise.all([panel('A','r'),panel('B','k')])
