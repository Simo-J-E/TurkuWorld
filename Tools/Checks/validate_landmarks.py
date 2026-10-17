"""Check actual saved landmark meshes and safe banks without claiming Unity execution."""
import argparse,hashlib,json,re,sys
from collections import Counter
from pathlib import Path
import numpy as np
from shapely.geometry import shape,Point,Polygon,box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.strtree import STRtree
ROOT=Path(__file__).resolve().parents[2];DATA=ROOT/'Assets/Turku/Data';MESH=ROOT/'Assets/Turku/Meshes'
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=ROOT/'.artifacts/landmark-validation.json');args=ap.parse_args()
errors=[];checks={}
def check(ok,msg):
 if not ok and msg not in errors:errors.append(msg)
def readmesh(path):
 s=path.read_text();v=np.frombuffer(bytes.fromhex(re.search(r'_typelessdata: ([a-f0-9]+)',s)[1]),'<f4').reshape(-1,12);idx=np.frombuffer(bytes.fromhex(re.search(r'm_IndexBuffer: ([a-f0-9]+)',s)[1]),('<u2' if re.search(r'm_IndexFormat: 0', s) else '<u4')).reshape(-1,3);return v,idx
class Surface:
 def __init__(self,paths,min_ny=.65):
  self.tri=[];poly=[]
  for p in paths:
   v,idx=readmesh(p)
   for t in v[idx]:
    if t[:,4].mean()<min_ny:continue
    g=Polygon(t[:,[0,2]])
    if g.area>1e-7:poly.append(g);self.tri.append(t[:,:3].astype(float))
  self.tree=STRtree(poly)
 def hits(self,xz):
  hits=[]
  for i in self.tree.query(Point(xz).buffer(.0002),predicate='intersects'):
   t=self.tri[i];a,b,c=np.linalg.solve(np.c_[t[:,[0,2]],np.ones(3)],t[:,1]);hits.append(a*xz[0]+b*xz[1]+c)
  return hits
def ray(v,idx,origin,direction,limit):
 t=v[idx,:3].astype(float);e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0];d=np.array(direction);o=np.array(origin)
 p=np.cross(d,e2);det=(e1*p).sum(1);ok=abs(det)>1e-8;inv=np.zeros(len(det));inv[ok]=1/det[ok]
 delta=o-t[:,0];u=(delta*p).sum(1)*inv;q=np.cross(delta,e1);w=(q*d).sum(1)*inv;dist=(e2*q).sum(1)*inv
 return dist[ok&(u>=-1e-6)&(w>=-1e-6)&(u+w<=1.000001)&(dist>.0001)&(dist<limit)]
def grid(g,spacing):
 x0,z0,x1,z1=g.bounds
 for x in np.arange(x0+spacing*.43,x1,spacing):
  for z in np.arange(z0+spacing*.43,z1,spacing):
   if g.buffer(-.08).contains(Point(x,z)):yield (x,z)
r=json.loads((DATA/'landmarks.json').read_text());scene=(ROOT/'Assets/Turku/Scenes/TurkuWorld.unity').read_text()
docs={int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',scene,re.M|re.S)}
gos={};tr={};gotr={};references={};colliders=set()
for i,(t,b) in docs.items():
 if t=='1':
  name=re.search(r'^  m_Name: (.+)$',b,re.M)[1]
  try:name=json.loads(name)
  except ValueError:pass
  gos[i]=(name,'m_IsActive: 1' in b)
 if t=='4':
  g=int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1]);p=int(re.search(r'm_Father: \{fileID: (\d+)',b)[1]);tr[i]=(g,p);gotr[g]=i
 if t in ['33','64']:
  m=re.search(r'm_Mesh: \{fileID: \d+, guid: (\w+)',b)
  if m:
   g=int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1]);references.setdefault(m[1],set()).add(g)
   if t=='64' and 'm_Enabled: 1' in b:colliders.add((m[1],g))
def active(g):
 t=gotr[g]
 while t:
  g,t=tr[t]
  if not gos[g][1]:return False
 return True
for a in r['assets']:
 p=ROOT/a['path'];check(p.exists(),'Missing asset '+p.name)
 check(hashlib.sha256(p.read_bytes()).hexdigest()==a['sha256'],'Unrecorded generated change '+p.name)
 check(any(active(g) for g in references.get(a['guid'],[])),'Inactive saved mesh '+p.name)
 if a['collision']:check(any(gu==a['guid'] and active(g) for gu,g in colliders),'Missing active collider '+p.name)
for n in r['disabled_objects']:
 found=[g for g,(name,on) in gos.items() if name==n]
 if found:check(not any(active(g) for g in found),'Superseded object active '+n)
fragment=''.join(f'--- !u!{docs[i][0]} &{i}\n{docs[i][1]}' for i in r['scene_ids'])
check(hashlib.sha256(fragment.encode()).hexdigest()==r['fragment_sha256'],'Landmark scene has unrecorded edits')
checks['active_saved_meshes']=len(r['assets']);checks['triangles']=sum(a['triangles'] for a in r['assets'])
# Roof samples inspect the saved vertices, not a duplicate generator implementation.
roof_count=0
targets=[('Library_historic_shell',shape(r['library']['old_footprint']),None),('Wiklund_department_store_and_hotel',shape(r['wiklund']['footprint']),None),('Kupittaa_station_structure',shape(r['station']['footprint']),r['station']['concourse_roof_y'])]
targets.extend(('Library_modern_shell',shape(p['footprint']),p['roof_y']) for p in r['library']['parts'])
targets.extend(('Fuel_station_'+p['source'].replace('/','_'),shape(p['footprint']),p['roof_y']) for p in r['fuel_stations'])
for name,g,y in targets:
 s=Surface([MESH/f'Detail042_{name}.asset'],min_ny=.05)
 for q in grid(g,2.2):
  hits=s.hits(q);check(bool(hits),'Saved roof hole '+name)
  if y is not None:check(any(abs(a-y)<.025 for a in hits),'Wrong roof height '+name)
  if name=='Library_historic_shell' and hits:check(max(hits)>15.38,'Library roof missing above occupied floors')
  if name=='Wiklund_department_store_and_hotel':
   tower=shape(r['wiklund']['tower_footprint']);expected=r['wiklund']['tower_roof_y'] if tower.contains(Point(q)) else r['wiklund']['podium_roof_y']
   check(any(abs(a-expected)<.025 for a in hits),'Wiklund upper roof hole')
  roof_count+=1
checks['landmark_roof_samples']=roof_count
historic=Surface([MESH/'Detail042_Library_historic_shell.asset'],min_ny=.05)
for p in r['library']['historic_small_parts']:
 for q in grid(shape(p['footprint']),1.1):
  hits=historic.hits(q);check(any(p['roof_min_y']-.02<=h<=p['roof_max_y']+.02 for h in hits),'Missing historic library side wing')
checks['historic_library_side_parts']=len(r['library']['historic_small_parts'])
station=r['station'];cut=shape(station['cutting']);wall=shape(station['retaining_wall']);bedpath=MESH/'Detail042_Station_rail_cutting.asset';bed=Surface([bedpath]);v,idx=readmesh(bedpath)
ground=Surface([MESH/('Collision_Terrain_'+c['chunk']+'.asset') for c in station['replaced_ground_chunks']]);wall_samples=0
for a,b in zip(orient(cut,1).exterior.coords,list(orient(cut,1).exterior.coords)[1:]):
 a=np.array(a);b=np.array(b);L=np.linalg.norm(b-a);u=(b-a)/L;n=np.array([u[1],-u[0]])
 for t in np.arange(3,L-2,4):
  q=a+u*t;p=q-n*.8;top=ground.hits(q);low=bed.hits(p)
  if not top or not low or max(top)-min(low)<.5:continue
  y=(max(top)+min(low))/2;hits=ray(v,idx,[p[0],y,p[1]],[n[0],0,n[1]],1.3)
  check(len(hits)>0,'Open rail retaining wall');wall_samples+=1
check(wall_samples>50,'Insufficient retaining wall samples');checks['rail_retaining_wall_rays']=wall_samples
structure=Surface([MESH/'Detail042_Kupittaa_station_structure.asset']);v,idx=readmesh(MESH/'Detail042_Kupittaa_station_structure.asset');stair_samples=0
for st in station['stairs']:
 a=np.array(st['start']);b=np.array(st['end']);previous=None
 for t in np.linspace(.01,.99,220):
  q=a+(b-a)*t;hits=structure.hits(q);expected=st['bottom_y']+(st['top_y']-st['bottom_y'])*t
  low=[h for h in hits if expected-.03<h<expected+.23]
  check(bool(low),'Gap or high step on platform staircase')
  if low and previous is not None:check(abs(min(low)-previous)<.19,'Stair riser too high')
  if low:previous=min(low)
  stair_samples+=1
for e in station['platform_entries']:
 q=np.array(e['center']);n=np.array(e['normal']);p=q-n*.4
 for h in [.6,1.2,1.9]:check(len(ray(v,idx,[p[0],station['concourse_floor_y']+h,p[1]],[n[0],0,n[1]],.8))==0,'Platform entrance blocked by wall collision')
checks['saved_stair_tread_samples']=stair_samples;checks['open_platform_entrances']=len(station['platform_entries'])
check(len(station['platform_entries'])==2,'Missing station door opening')
# Cut-out terrain must actually be absent; retained ground must stay continuous.
for c in station['replaced_ground_chunks']:
 path=MESH/('Detail042_Station_ground_collision_'+c['chunk']+'.asset');s=Surface([path])
 for t in s.tri[::5]:check(not cut.buffer(-.01).contains(Point(t[:,[0,2]].mean(0))),'Old ground blocks rail cutting')
checks['clipped_ground_chunks']=len(station['replaced_ground_chunks'])
source={f['id']:f['tags'] for f in json.loads((DATA/'city-enrichment-source.json').read_text())['features']};shops=r['shops'];placed=shops['exteriors']
check(len(shops['coverage'])==shops['named_source_count'],'Unaccounted source shop');check(len({p['source'] for p in shops['coverage']})==len(shops['coverage']),'Duplicate coverage record')
check(sum(p['status']=='placed exterior' for p in shops['coverage'])==len(placed),'Coverage count mismatch')
for s in placed:check(s['name']==source[s['source']].get('name'),'Fictional/changed business name '+s['source'])
checks['real_exterior_storefronts']=len(placed);checks['store_coverage']=dict(Counter(s['status'] for s in shops['coverage']))
check(r['market_details']['pavilion_names']==["TORI'O",'TORIGRILLI  /  BAGERI Å','AGNES'],'Incorrect pavilion businesses')
checks['planted_market_beds']=len(r['market_details']['planted_beds']);check(checks['planted_market_beds']==8,'Missing mapped market planting')
check(len(r['market_details']['fountain']['jets'])==11,'Wrong fountain nozzle count')
checks['bushes']=r['bushes']['total']+sum(p['count'] for p in r['market_details']['planted_beds'])
# Bank points are independently checked against data polygons and saved ground.
bank=json.loads((DATA/'shore-recovery.json').read_text());features=json.loads((DATA/'map.geojson').read_text())['features']
water=unary_union([shape(f['geometry']) for f in features if f['properties']['kind']=='water']);buildings=unary_union([shape(f['geometry']) for f in features if f['properties']['kind']=='buildings' and f['properties']['tags'].get('building') not in ['roof','ship']])
shore_ground=Surface(MESH.glob('Collision_Terrain_*.asset'));points=[];max_error=0
for p in bank['landings']:
 q=Point(p['x'],p['z']);check(water.distance(q)>1.84,'Unsafe landing in/at water');check(buildings.distance(q)>.89,'Landing inside building clearance')
 hits=shore_ground.hits((p['x'],p['z']));check(bool(hits),'Landing without ground mesh')
 if hits:max_error=max(max_error,abs(p['y']-max(hits)-.2))
 points.append([p['x'],p['z']])
check(max_error<.002,'Bank heights do not match saved ground');checks['safe_bank_samples']=len(points);checks['maximum_bank_height_error_m']=max_error
check(hashlib.sha256((DATA/'shore-recovery.json').read_bytes()).hexdigest()==r['shore_recovery']['data_sha256'],'Shore data hash mismatch')
script=(ROOT/'Assets/Turku/Scripts/ExplorerController.cs').read_text();recovery=(ROOT/'Assets/Turku/Scripts/ShoreRecovery.cs').read_text()
check('keyboard?.spaceKey.isPressed == true' in script and 'spaceKey.wasPressedThisFrame' not in script,'Hold-to-repeat jump not configured')
check('TryFindLanding(transform.position, body' in script and 'Teleport(shore)' in script,'Shore recovery not wired into walking')
check('Array.Sort(distances, order)' in recovery and 'Physics.CheckCapsule' in recovery and 'Physics.Raycast' in recovery,'Nearest clear bank selection checks missing')
shore_guid=re.search(r'^guid: (\w+)',(DATA/'shore-recovery.json.meta').read_text(),re.M)[1];check('shoreData: {fileID: 4900000, guid: '+shore_guid in scene,'Shore data is not saved in scene')
checks['input_and_recovery']='Static wiring only; hold jump, nearest clear bank; Unity Play Mode not run'
removed=np.array(r['trees_removed_from_landmarks'])
if len(removed):
 tree=STRtree([Point(p).buffer(.64) for p in removed[:,[0,2]]]);hits=0
 for path in MESH.glob('TreeTrunks_*.asset'):
  v,idx=readmesh(path)
  for p in v[np.unique(idx)][:,[0,2]]:hits+=len(tree.query(Point(p),predicate='intersects'))
 check(hits==0,'Removed landmark tree retains trunk collision')
checks['obstructing_trees_and_trunks_removed']=len(removed)
check(not list(ROOT.rglob('*.regenerated')),'Unreviewed regeneration proposal')
report=dict(status='FAIL' if errors else 'PASS',scope='Saved scene/mesh and source-data checks; not Unity, PhysX or URP execution',checks=checks,errors=errors,not_run=['Unity Editor import and C# compilation','URP shader compilation','Interactive walking, stairs, repeat jump or water teleport','Exact facade/logo/Street View survey of every business','Target-hardware FPS'])
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));sys.exit(bool(errors))
