"""Inspect saved Tori mesh geometry, collision, retirement and facade surfaces.
Independent of the generator; does not claim Unity/URP/PhysX execution.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import numpy as np
from shapely.geometry import Point, shape

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'Assets/Turku/Data'
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--output',type=Path,default=ROOT/'.artifacts/tori-validation.json')
args=ap.parse_args()
r=json.loads((DATA/'tori-facades.json').read_text())
scene=(ROOT/'Assets/Turku/Scenes/TurkuWorld.unity').read_text()
docs={int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',scene,re.M|re.S)}
errors=[];checks={}
def check(ok,message):
 if not ok and message not in errors:errors.append(message)
def decode(path):
 s=path.read_text()
 v=np.frombuffer(bytes.fromhex(re.search(r'_typelessdata: ([a-f0-9]+)',s)[1]),'<f4').reshape(-1,12)
 idx=np.frombuffer(bytes.fromhex(re.search(r'm_IndexBuffer: ([a-f0-9]+)',s)[1]),('<u2' if re.search(r'm_IndexFormat: 0', s) else '<u4')).reshape(-1,3)
 return v,idx

gos={};trans={};gotr={};refs={};colliders=set();lods=set()
for i,(typ,b) in docs.items():
 if typ=='1':
  n=re.search(r'^  m_Name: (.*)$',b,re.M)[1]
  try:n=json.loads(n)
  except ValueError:pass
  gos[i]=(n,'m_IsActive: 1' in b)
 if typ=='4':
  g=int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1]);p=int(re.search(r'm_Father: \{fileID: (\d+)',b)[1]);trans[i]=(g,p);gotr[g]=i
 if typ in ['33','64']:
  match=re.search(r'm_Mesh: \{fileID: \d+, guid: (\w+)',b)
  if match:
   g=int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1]);refs.setdefault(match[1],set()).add(g)
   if typ=='64' and 'm_Enabled: 1' in b:colliders.add((match[1],g))
 if typ=='205':lods.add(int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1]))
def active(g):
 t=gotr[g]
 while t:
  g,t=trans[t]
  if not gos[g][1]:return False
 return True

def roof_hits(v,idx,x,z):
 tri=v[idx,:3].astype(float);a,b,c=tri[:,0],tri[:,1],tri[:,2]
 den=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2])
 ok=(abs(den)>1e-9)&(v[idx,4].mean(1)>.03)
 a,b,c,den=a[ok],b[ok],c[ok],den[ok]
 u=((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/den
 w=((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/den
 t=1-u-w;mask=(u>=-1e-5)&(w>=-1e-5)&(t>=-1e-5)
 return (u*a[:,1]+w*b[:,1]+t*c[:,1])[mask]

assets={}
for a in r['assets']:
 p=ROOT/a['path'];check(p.exists(),'Missing '+p.name)
 if not p.exists():continue
 check(hashlib.sha256(p.read_bytes()).hexdigest()==a['sha256'],'Unrecorded mesh change: '+p.name)
 v,idx=decode(p);assets[a['path']]=(v,idx)
 check(np.isfinite(v).all(),'Non-finite vertex: '+p.name)
 check(int(idx.max())<len(v),'Invalid vertex index: '+p.name)
 area=np.linalg.norm(np.cross(v[idx[:,1],:3]-v[idx[:,0],:3],v[idx[:,2],:3]-v[idx[:,0],:3]),axis=1)
 check((area>1e-8).all(),'Degenerate triangles: '+p.name)
 check(any(active(g) for g in refs.get(a['guid'],[])),'Inactive new geometry: '+p.name)
 if a['collision']:check(any(active(g) for gu,g in colliders if gu==a['guid']),'Missing active collision: '+p.name)
 else:
  check(not any(gu==a['guid'] for gu,g in colliders),'Decorations have unnecessary collision: '+p.name)
  check(any(g in lods for g in refs.get(a['guid'],[])),'Facade has no LOD culling: '+p.name)
for n in r['disabled_objects']:
 matches=[g for g,(name,on) in gos.items() if name==n]
 check(bool(matches) and not any(active(g) for g in matches),'Old model/storefront active: '+n)

samples=0;glass={}
for b in r['buildings']:
 v,idx=assets[b['shell']];g=shape(b['footprint']);allow=g.buffer(.85)
 check(all(allow.covers(Point(q)) for q in v[:,:3][:,[0,2]]),'Shell outside mapped footprint: '+b['name'])
 for zone in b['roof_zones']:
  poly=shape(zone['footprint']);x0,z0,x1,z1=poly.bounds;points=[poly.representative_point()]
  for x in np.arange(x0+.71,x1,2.5):
   for z in np.arange(z0+.63,z1,2.5):
    q=Point(x,z)
    if poly.buffer(-.1).contains(q):points.append(q)
  for q in points:
   hits=roof_hits(v,idx,q.x,q.y)
   check(any(zone['minimum_y']-.03<=h<=zone['maximum_y']+.12 for h in hits),'Missing/incorrect roof: '+b['name'])
   samples+=1
 v,idx=assets[b['facade']];count=int((np.rint(v[idx,9].mean(1)*32)==21).sum());glass[b['name']]=count
 check(count>=16,'Missing glazing or wrong surface IDs: '+b['name'])
fragment=''.join(f'--- !u!{docs[i][0]} &{i}\n{docs[i][1]}' for i in r['scene_ids'])
check(hashlib.sha256(fragment.encode()).hexdigest()==r['fragment_sha256'],'Tori scene fragment mismatch')
check(r['preservation']['unexpected_changes']==[],'Unrelated scene documents changed')
check(r['preservation']['checked_existing_documents']>10000,'Insufficient scene preservation audit')
prev=json.loads((DATA/'landmarks.json').read_text());removed={s['source'] for s in r['storefront_cleanup']['removed_exteriors']}
check(not removed.intersection(s['source'] for s in prev['shops']['exteriors']),'Old coverage still claims replaced shops')
for a in r['storefront_cleanup']['changed_assets']:
 check(hashlib.sha256((ROOT/a['path']).read_bytes()).hexdigest()==a['after_sha256'],'Unrecorded cleanup change: '+a['path'])
check(not list(ROOT.rglob('*.regenerated')),'Unresolved manual-edit conflict')
checks.update(building_groups=len(r['buildings']),active_saved_meshes=len(r['assets']),triangles=sum(a['triangles'] for a in r['assets']),retired_objects=len(r['disabled_objects']),roof_samples=samples,glazing_triangles=glass,removed_generic_storefronts=len(removed),preserved_scene_documents=r['preservation']['checked_existing_documents'])
result=dict(status='FAIL' if errors else 'PASS',checks=checks,errors=errors,limitations=['Architectural interpretation, not a measured facade survey','Unity Editor import, URP appearance and Play Mode not run here'])
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2));raise SystemExit(bool(errors))
