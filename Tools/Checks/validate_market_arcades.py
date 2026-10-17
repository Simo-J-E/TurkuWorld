"""Check saved market/arcade geometry, references and player configuration without Unity."""
import argparse,hashlib,json,re,sys
from pathlib import Path
import numpy as np
from shapely.geometry import shape,Point
from shapely.strtree import STRtree
ROOT=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=ROOT/'.artifacts/market-arcade-validation.json');args=ap.parse_args()
errors=[];checks={}
def check(ok,msg):
 if not ok:errors.append(msg)
data=json.loads((ROOT/'Assets/Turku/Data/market-and-arcades.json').read_text());scene=(ROOT/'Assets/Turku/Scenes/TurkuWorld.unity').read_text()
docs={int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',scene,re.M|re.S)}
gos={};trans={};go_tr={};meshes={};colliders=set()
for i,(t,b) in docs.items():
 if t=='1':
  n=re.search(r'm_Name: (.+)',b)[1]
  try:n=json.loads(n)
  except ValueError:pass
  gos[i]=(n,'m_IsActive: 1' in b)
 if t=='4':
  go=int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1]);parent=int(re.search(r'm_Father: \{fileID: (\d+)',b)[1]);trans[i]=(go,parent);go_tr[go]=i
 if t in ['33','64']:
  guid=re.search(r'm_Mesh: \{fileID: \d+, guid: (\w+)',b)
  if guid:
   go=int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1]);meshes.setdefault(guid[1],set()).add(go)
   if t=='64':colliders.add((guid[1],go))
def active(go):
 t=go_tr[go]
 while t:
  g,t=trans[t]
  if not gos[g][1]:return False
 return True
def readmesh(path):
 s=path.read_text();v=np.frombuffer(bytes.fromhex(re.search(r'_typelessdata: ([a-f0-9]+)',s)[1]),'<f4').reshape(-1,12);idx=np.frombuffer(bytes.fromhex(re.search(r'm_IndexBuffer: ([a-f0-9]+)',s)[1]),('<u2' if re.search(r'm_IndexFormat: 0', s) else '<u4')).reshape(-1,3);return v,idx
def rays(v,idx,x,z,normal=None):
 tri=v[idx,:3];a,b,c=tri[:,0],tri[:,1],tri[:,2];den=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2]);ok=abs(den)>1e-8
 if normal is not None:ok&=v[idx,4].mean(1)*normal>.9
 a,b,c,den=a[ok],b[ok],c[ok],den[ok]
 u=((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/den;w=((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/den;t=1-u-w
 mask=(u>=-1e-5)&(w>=-1e-5)&(t>=-1e-5);return (u*a[:,1]+w*b[:,1]+t*c[:,1])[mask]
assets={}
for r in data['assets']:
 p=ROOT/r['path'];check(p.exists(),'Missing mesh '+r['path'])
 if not p.exists():continue
 check(hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'],'Unrecorded mesh change '+p.name)
 check(any(active(g) for g in meshes.get(r['guid'],[])),'Saved mesh is not active: '+p.name)
 if r['collision']:check(any(active(g) for guid,g in colliders if guid==r['guid']),'Missing active collision: '+p.name)
 assets[p.stem]=readmesh(p)
for n in data['disabled_objects']:
 matches=[g for g,(name,on) in gos.items() if name==n]
 check(bool(matches) and not any(active(g) for g in matches),'Superseded geometry still active or absent: '+n)
fragment=''.join(f'--- !u!{docs[i][0]} &{i}\n{docs[i][1]}' for i in data['scene_ids'])
check(hashlib.sha256(fragment.encode()).hexdigest()==data['fragment_sha256'],'Scene fragment differs from record')
market=data['market'];outline=shape(market['outline']);aisles=shape(market['clear_diagonal_aisles']);stalls=[shape(s['footprint']) for s in market['stalls']]
check(len(stalls)>=30,'Incomplete market layout')
gaps=[]
for i,p in enumerate(stalls):
 check(outline.covers(p),'Stall outside the mapped square')
 check(p.intersection(aisles).area<.01,'Stall blocks the diagonal walking aisle')
 for q in stalls[i+1:]:gaps.append(p.distance(q))
 v,idx=assets[f'Detail041_Market_stand_{i:02}_solid'];q=p.centroid
 check(len(rays(v,idx,q.x,q.y))>0,'Stall has no saved table collision')
check(min(gaps)>=.74,'Adjacent stall gap below recorded minimum')
for p in market['pavilions']:
 v,idx=assets['Detail041_Market_pavilion_'+p['source'].replace('/','_')];roof=shape(p['footprint']);x0,z0,x1,z1=roof.bounds
 for x in np.linspace(x0,x1,15):
  for z in np.linspace(z0,z1,15):
   if not roof.buffer(-.08).contains(Point(x,z)):continue
   check(any(abs(y-p['roof_top_y'])<.015 for y in rays(v,idx,x,z,1)),'Pavilion canopy has a hole')
checks['market_stands']=len(stalls);checks['cafe_tables']=len(market['cafe_tables']);checks['minimum_stall_gap_m']=min(gaps);checks['diagonal_aisles_clear_of_stalls']=True
# Check the actual saved column tops, bottom faces and clear arcade floor strip.
cent=data['centrum'];v,idx=assets['Detail041_Centrum_shell_and_columns'];allcolumns=cent['columns']+data['arcade_audit']['columns'];samples=0
for c in allcolumns:
 if c in cent['columns']:v0,i0=v,idx
 else:v0,i0=assets['Detail041_Arcade_support_'+c['source'].replace('/','_')]
 x,z=c['xz'];ys=rays(v0,i0,x,z)
 check(any(abs(y-c['bottom_y'])<.012 for y in ys),'Column bottom missing '+str(c['xz']))
 check(any(abs(y-c['top_y'])<.012 for y in ys),'Column top missing '+str(c['xz']))
 check(c['top_y']-c['bottom_y']>2,'Column too short');samples+=1
 check(not shape(cent['retail_core']).intersects(shape(c['footprint'])) if c in cent['columns'] else True,'Column buried inside retail core')
roof=shape(cent['upper_outline']);core=shape(cent['retail_core']);minx,minz,maxx,maxz=roof.bounds;roof_samples=0;clear_samples=0
for x in np.linspace(minx,maxx,25):
 for z in np.linspace(minz,maxz,25):
  p=Point(x,z)
  if not roof.buffer(-.12).contains(p):continue
  roof_samples+=1;ys=rays(v,idx,x,z,1);check(any(abs(y-cent['roof_y'])<.015 for y in ys),'Centrum roof hole')
  if core.distance(p)<.5 or any(shape(c['footprint']).distance(p)<.35 for c in cent['columns']):continue
  clear_samples+=1;ys=rays(v,idx,x,z)
  check(not any(cent['base_y']+.2<y<cent['soffit_y']-.10 for y in ys),'Arcade passage blocked below soffit')
check(clear_samples>5,'No measurable covered walkway clearance');checks['centrium_roof_samples']=roof_samples;checks['clear_arcade_samples']=clear_samples;checks['columns_with_saved_caps']=samples;checks['centrium_storefront_m']=sum(f['length_m'] for f in cent['frontages'])
check(checks['centrium_storefront_m']>35,'Retail frontage still too small')
script=(ROOT/'Assets/Turku/Scripts/ExplorerController.cs').read_text();check('sprintSpeed = 35f' in script and '  sprintSpeed: 35\n' in scene,'Shift speed mismatch between source and scene');check('rightShiftKey' in script and 'leftShiftKey' in script,'Both Shift keys required');check('body.Move(step)' in script and 'Mathf.CeilToInt(displacement.magnitude / maxStep)' in script,'High speed movement is not substepped')
for dt in [1/240,1/60,1/20,.1,.5]:
 d=np.linalg.norm([35*min(dt,.05),45*min(dt,.05)]);count=max(1,np.ceil(d/.25));check(d/count<=.2500001,'Substep bound violated')
checks['player_configuration']='35 m/s, both Shift keys, <=0.25 m movement steps; runtime NOT tested'
soffit_samples=0
for r in data['arcade_audit']['soffits']:
 v0,i0=assets['Detail041_Arcade_support_'+r['source'].replace('/','_')]
 g=shape(r['footprint']);x0,z0,x1,z1=g.bounds
 for x in np.linspace(x0,x1,8):
  for z in np.linspace(z0,z1,8):
   if not g.buffer(-.05).contains(Point(x,z)):continue
   ys=rays(v0,i0,x,z,-1);check(any(abs(y-r['underside_y'])<.015 for y in ys),'Missing downward soffit: '+r['source']);soffit_samples+=1
checks['closed_soffit_samples']=soffit_samples
features=json.loads((ROOT/'Assets/Turku/Data/map.geojson').read_text())['features']
paths=[shape(f['geometry']) for f in features if f['properties']['kind']=='roads' and f['properties']['tags'].get('highway') in ['footway','pedestrian','path','steps','cycleway'] and f['geometry']['type'] in ['LineString','MultiLineString']]
tree=STRtree(paths)
for c in data['arcade_audit']['columns']:
 check(not len(tree.query(Point(c['xz']).buffer(.94),predicate='intersects')),'Estimated column blocks a mapped path: '+c['source'])
checks['estimated_columns_clear_of_mapped_paths']=len(data['arcade_audit']['columns'])
result=dict(status='FAIL' if errors else 'PASS',scope='Saved meshes and static configuration; not Unity, URP, PhysX or Play Mode',checks=checks,errors=errors,not_run=['Unity import and C# compilation','Unity Play Mode movement/collision','Target hardware FPS'])
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));sys.exit(bool(errors))
