"""Cross-check actual native Jolt time/phase/positions against packed GLB skin at each sample."""
from pathlib import Path
import sys,json
import numpy as np
from prepare_candidates import read
from revise_canid import arr
from verify_frog import frame
base=Path(sys.argv[1]);log=base/'native.log'
rows=[json.loads(x[11:]) for x in log.read_text().splitlines() if x.startswith('HOP_SAMPLE ')]
results={}
for tier in ['mobile','close']:
 j,b=read(base/f'frog-{tier}.glb');p=j['meshes'][0]['primitives'][0];P=arr(j,b,p['attributes']['POSITION']);JO=np.c_[arr(j,b,p['attributes']['JOINTS_0']),arr(j,b,p['attributes']['JOINTS_1'])];W=np.c_[arr(j,b,p['attributes']['WEIGHTS_0']),arr(j,b,p['attributes']['WEIGHTS_1'])]
 clips={a['name']:a for a in j['animations']};durs={k:max(float(arr(j,b,s['input']).max()) for s in a['samplers'])for k,a in clips.items()}
 cache={};records=[]
 paws={f'{s}-{g}':(P[:,0]*sgn>.30)&((P[:,2]>.12)if g=='fore'else(P[:,2]<-.085))&(P[:,1]<.13) for s,sgn in [('l',1),('r',-1)]for g in ['fore','hind']}
 for r in rows:
  clip='idle' if r['state']=='idle' else 'hop';key=(clip,r['p'])
  if key not in cache:cache[key]=frame(j,b,clips[clip],r['p']*durs[clip],P,JO,W)
  v=cache[key];wv=v*.16+np.asarray(r['xyz'])
  foot_min={k:float(wv[m,1].min()) for k,m in paws.items()}
  records.append({**r,'actual_skinned_min_y':float(wv[:,1].min()),'sole_y':foot_min})
 grounded=[r for r in records if r['floor']]
 airborne=[r for r in records if not r['floor']]
 result={'physics_samples':len(records),'grounded_samples':len(grounded),'airborne_samples':len(airborne),'min_actor_skinned_height_m':min(r['actual_skinned_min_y']for r in records),'min_grounded_skinned_height_m':min(r['actual_skinned_min_y']for r in grounded),'min_airborne_skinned_height_m':min(r['actual_skinned_min_y']for r in airborne),'max_grounded_foot_lift_m':max(max(r['sole_y'].values())for r in grounded),'min_grounded_foot_y_m':min(min(r['sole_y'].values())for r in grounded),'samples':records}
 assert result['min_actor_skinned_height_m']>=-.001,result
 assert result['min_airborne_skinned_height_m']>0,result
 assert result['max_grounded_foot_lift_m']<.012,result
 results[tier]=result
(base/'actual_hop_skin_physics.json').write_text(json.dumps(results,indent=2))
for k,v in results.items():print(k,{n:x for n,x in v.items()if n!='samples'})
