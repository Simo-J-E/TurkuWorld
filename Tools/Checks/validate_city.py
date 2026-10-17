"""Regression checks of delivered 0.4 scene data and saved triangle buffers.
No Unity licence required; this does not run Unity, PhysX, URP or the player.
"""
import argparse,json,re,sys,hashlib
from pathlib import Path
from collections import Counter
import numpy as np
from shapely.geometry import Point,Polygon,shape
from shapely.ops import unary_union
from shapely.strtree import STRtree
ROOT=Path(__file__).resolve().parents[2];DATA=ROOT/'Assets/Turku/Data';MESH=ROOT/'Assets/Turku/Meshes'
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=ROOT/'Documentation/Reports/city-validation.json');args=parser.parse_args()
errors=[];checks={}
def check(ok,msg):
 if not ok:errors.append(msg)
def mesh(p):
 s=p.read_text();v=np.frombuffer(bytes.fromhex(re.search(r'_typelessdata: ([a-f0-9]+)',s)[1]),'<f4').reshape(-1,12);idx=np.frombuffer(bytes.fromhex(re.search(r'm_IndexBuffer: ([a-f0-9]+)',s)[1]),('<u2' if re.search(r'm_IndexFormat: 0', s) else '<u4')).reshape(-1,3);return v,idx
class Surface:
 def __init__(self,paths,min_ny=.65):
  self.tris=[];polys=[]
  for p in paths:
   v,idx=mesh(p)
   for tri in v[idx]:
    if tri[:,4].mean()<min_ny:continue
    poly=Polygon(tri[:,[0,2]])
    if poly.area>1e-7:self.tris.append(tri[:,:3]);polys.append(poly)
  self.polys=polys;self.tree=STRtree(polys)
 def hits(self,q):
  result=[]
  for k in self.tree.query(Point(q).buffer(.0002),predicate='intersects'):
   t=self.tris[k];a,b,c=np.linalg.solve(np.c_[t[:,[0,2]],np.ones(3)],t[:,1]);result.append(a*q[0]+b*q[1]+c)
  return result
r=json.loads((DATA/'city-details.json').read_text());scene=(ROOT/'Assets/Turku/Scenes/TurkuWorld.unity').read_text()
docs={int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',scene,re.M|re.S)}
go={};parents={};bygo={}
for id,(typ,b) in docs.items():
 if typ=='1':
  value=re.search(r'^  m_Name: (.*)$',b,re.M)[1]
  try:name=json.loads(value)
  except ValueError:name=value
  go[id]=(name,'m_IsActive: 1' in b)
 if typ=='4':
  gid=int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1]);parent=int(re.search(r'm_Father: \{fileID: (\d+)',b)[1]);parents[id]=(gid,parent);bygo[gid]=id
check(any(n=='Turku - city details' and active for n,active in go.values()),'Update root missing/inactive')
for name in r['disabled_objects']:
 found=[active for n,active in go.values() if n==name]
 if found:check(not any(found),'Superseded geometry still enabled: '+name)
checks['disabled_superseded_objects']=sum(n in r['disabled_objects'] for n,a in go.values())
check(all(id in docs for id in r['scene_ids']),'Missing placed scene object from city update')
for a in r['assets']:
 p=ROOT/a['path'];check(p.exists(),'Missing new mesh '+a['path'])
 check(a['guid'] in scene,'Unreferenced new mesh '+a['path'])
 if a['collision']:check(re.search(r'MeshCollider:.*?m_Mesh: \{fileID: \d+, guid: '+a['guid'],scene,re.S) is not None,'New collision not saved '+a['path'])
checks['new_saved_meshes']=len(r['assets'])
mask=shape(json.loads((DATA/'city-road-surfaces.geojson').read_text())['features'][0]['geometry'])
sign_exclusion=mask.buffer(.2)
for sign in r['road_signs']:
 x,y,z=sign['position'];check(not sign_exclusion.contains(Point(x,z)),'Sign inside driving surface: '+sign['source'])
check(len(r['road_signs'])>200,'Road sign network missing')
checks['sign_counts']=dict(Counter(s['kind'] for s in r['road_signs']))
paint=Surface(MESH.glob('Detail040_Road_markings_*.asset'));cross_samples=0
for c in r['crossings']:
 g=shape(c['geometry']);check(g.difference(mask.buffer(.002)).area<.005,'Crossing paint outside carriageway: '+c['source'])
 for p in ([g] if g.geom_type=='Polygon' else g.geoms):
  if p.area<.01:continue
  q=p.representative_point();check(bool(paint.hits((q.x,q.y))),'Crossing not present in saved mesh: '+c['source']);cross_samples+=1
checks['crossing_saved_stripe_samples']=cross_samples;checks['crossings']=len(r['crossings'])
# Sample new road surfaces against the ACTUAL saved terrain, independent of the terrain generator.
terrain=Surface([*MESH.glob('Collision_Terrain_*.asset'),MESH/'Detail040_Ground_collision_seams.asset']);roads=Surface(MESH.glob('Detail040_Road_surface_*.asset'));deltas=[]
for tri in roads.tris[::13]:
 q=tri.mean(0);hits=terrain.hits(q[[0,2]])
 check(bool(hits),'New road lacks saved terrain support')
 if hits:
  delta=q[1]-max(hits);deltas.append(delta);check(.075<delta<.087,'New road overlaps/floats above terrain: '+str(delta))
checks['new_road_terrain_samples']=len(deltas);checks['road_clearance_m']=[min(deltas),max(deltas)] if deltas else []
checks['ground_collision_seams_repaired']=r['ground_collision_repair']
track=r['kupittaa'];line=shape(track['centerline_geometry']);surface=Surface([MESH/'Detail040_Kupittaa_skating_route.asset']);track_samples=0
check(490<line.length<510 and line.is_closed,'Mapped approximately 500 m closed skating route missing')
for d in np.arange(0,line.length,2):
 q=line.interpolate(d);q0=line.interpolate(max(0,d-.1));q1=line.interpolate(min(line.length,d+.1));vec=np.array([q1.x-q0.x,q1.y-q0.y]);vec/=max(1e-9,np.linalg.norm(vec));n=np.array([-vec[1],vec[0]])
 for off in [-2.4,0,2.4]:
  p=np.array([q.x,q.y])+n*off;check(bool(surface.hits(p)),'Gap in saved skating surface');track_samples+=1
route=shape(track['surface_geometry']);trees=np.loadtxt(DATA/'trees.csv',delimiter=',');check(not any(route.buffer(.5).contains(Point(t[0],t[2])) for t in trees),'Tree trunk obstructs corrected skating route')
checks['skating_saved_surface_samples']=track_samples;checks['skating_length_m']=line.length;checks['remaining_trees']=len(trees)
# Trees removed from the visual data must also be absent from saved collision chunks.
removed=r.get('trees_removed_from_skating_route',[])
if removed:
 pts=np.array(removed)[:,[0,2]];tree=STRtree([Point(p).buffer(.65) for p in pts]);hits=0
 for path in MESH.glob('TreeTrunks_*.asset'):
  v,idx=mesh(path)
  for p in v[np.unique(idx),:][:,[0,2]]:
   if len(tree.query(Point(p),predicate='intersects')):hits+=1
 check(hits==0,'Removed tree still has trunk collision on skating route')
checks['removed_obstructing_trees']=len(removed)
boats=[]
for boat in r['boats']:
 base='Detail040_Boat_'+boat['source'].replace('/','_');collision=Surface([MESH/(base.replace('Boat_','Boat_collision_')+'.asset')]);v,idx=mesh(MESH/(base+'.asset'))
 check(len(collision.tris)>8,'Missing boat deck collision: '+base)
 check(v[:,1].min()<0 and v[:,1].max()>4,'Boat lacks hull/superstructure: '+base)
 boats.append(hashlib.sha256(v.tobytes()).hexdigest())
check(len(boats)==6 and len(set(boats))==6,'Six distinct riverboats missing');checks['distinct_boat_meshes_with_collision']=len(boats)
hall=Surface([MESH/'Detail040_Kupittaa_hall_and_bowling_entrance.asset'],min_ny=.01);features=json.loads((DATA/'map.geojson').read_text())['features'];hp=shape(next(f['geometry'] for f in features if f['properties']['id']==r['kupittaa']['hall']['source']));x0,z0,x1,z1=hp.bounds;roof_samples=0
for x in np.arange(x0,x1,2):
 for z in np.arange(z0,z1,2):
  if hp.buffer(-.1).contains(Point(x,z)):check(bool(hall.hits((x,z))),'Hole in saved bowling-hall roof');roof_samples+=1
checks['hall_roof_coverage_samples']=roof_samples
source={f['id']:f['tags'] for f in json.loads((DATA/'city-enrichment-source.json').read_text())['features']}
for name,on in go.values():
 if re.fullmatch(r'Shopfronts_-?\d+_\d+',name):check(not on,'Old fictional storefront still enabled: '+name)
real=json.loads((DATA/'landmarks.json').read_text())['shops']
for store in real['exteriors']:check(store['name']==source[store['source']].get('name'),'Store sign differs from mapped real name: '+store['source'])
checks['real_named_shopfronts']=len(real['exteriors']);checks['pavement_terraces']=r['pavement_terraces'];checks['parked_bicycles']=sum(x['count'] for x in r['parked_bicycles'])
check(not list(ROOT.rglob('*.regenerated')),'Unresolved generated proposals require manual review')
report={'status':'FAIL' if errors else 'PASS','scope':'Static saved-scene/mesh regression checks; not Unity execution','checks':checks,'errors':errors,'not_run':['Unity import and C# compilation','URP rendering','Interactive player/bridge traversal','Target-hardware FPS','Exhaustive Street View survey of every sign/store']}
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));sys.exit(bool(errors))
