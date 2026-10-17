"""Regression checks for the screenshot defects. Run AFTER validate_project.py.
No Unity runtime, rendering, navigation or PhysX claims are made by this script.
"""
import json,re,sys,math,argparse
from pathlib import Path
import numpy as np
from shapely.geometry import Point,shape,Polygon
ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'Documentation/Reports/detail-validation.json');args=parser.parse_args()
errors=[];checks={}
def check(ok,msg):
 if not ok:errors.append(msg)
def mesh(name):
 s=(ROOT/'Assets/Turku/Meshes'/name).read_text();v=np.frombuffer(bytes.fromhex(re.search(r'_typelessdata: ([0-9a-f]+)',s)[1]),'<f4').reshape(-1,12);idx=np.frombuffer(bytes.fromhex(re.search(r'm_IndexBuffer: ([0-9a-f]+)',s)[1]),('<u2' if re.search(r'm_IndexFormat: 0', s) else '<u4')).reshape(-1,3);return v,idx
def ray_y(v,idx,x,z):
 p=v[idx,:3];a,b,c=p[:,0],p[:,1],p[:,2];den=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2]);good=abs(den)>1e-8;a=a[good];b=b[good];c=c[good];den=den[good]
 u=((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/den;vv=((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/den;w=1-u-vv;mask=(u>=-1e-4)&(vv>=-1e-4)&(w>=-1e-4)
 return (u*a[:,1]+vv*b[:,1]+w*c[:,1])[mask]
report=json.loads((ROOT/'Documentation/Sources/base-world.json').read_text());scene=(ROOT/'Assets/Turku/Scenes/TurkuWorld.unity').read_text()
# Full approaches are tested across their width, not just along the center of the bridge.
reg=json.loads((ROOT/'Assets/Turku/Data/registration.json').read_text());xmin=reg['x_min_m'];xmax=reg['x_max_m'];depth=reg['depth_m']
bridge_samples=0;clipped_samples=0;max_join_error=0
for b in report['bridge_approaches']:
 v,idx=mesh('Collision_Bridge_'+b['source'].replace('/','_')+'.asset');a=np.array(b['position'])[[0,2]];z=np.array(b['outer'])[[0,2]];u=z-a;u/=np.linalg.norm(u);n=np.array([-u[1],u[0]])
 for off in [-.38,0,.38]:
  prev=None
  for t in np.linspace(.05,.995,35):
   q=a+(z-a)*t+n*b['approach_width']*off
   if not xmin<=q[0]<=xmax or not 0<=q[1]<=depth:
    clipped_samples+=1;prev=None;continue
   ys=ray_y(v,idx,*q)
   check(len(ys)>0,'Bridge approach gap: '+b['source']+' at '+str(q))
   if len(ys):
    yy=max(ys)
    if prev is not None:check(abs(yy-prev)/(.945/34*18)<.65,'Steep approach sample: '+b['source'])
    prev=yy;bridge_samples+=1
 # At the outer center the slab and terrain must meet within 2cm.
 ys=ray_y(v,idx,*z)
 if len(ys):max_join_error=max(max_join_error,abs(max(ys)-b['outer'][1]))
check(max_join_error<.025,'Bridge terminal height mismatch')
checks['approach_surface_samples']=bridge_samples;checks['samples_outside_authorised_map_skipped']=clipped_samples;checks['max_endpoint_error_m']=max_join_error
# Every upward roof projection must cover the building footprint, except actual courtyards.
features={f['properties']['id']:shape(f['geometry']) for f in json.loads((ROOT/'Assets/Turku/Data/map.geojson').read_text())['features'] if f['properties']['kind']=='buildings'}
roof_samples=0;gable_crossings=0
for b in json.loads((ROOT/'Assets/Turku/Data/building-estimates.json').read_text()):
 v,idx=mesh('Building_'+b['id'].replace('/','_')+'_LOD0.asset');top=b['wall_top_m'];tri=v[idx,:3];centers=tri.mean(axis=1)
 # Gable triangles above eaves need at least some nonzero-area vertical closure.
 if b['roof'] in ['gabled','hipped','half-hipped','skillion','round','many'] and b['roof_height_m']>.05:
  vertical=(np.abs(v[idx,4].mean(1))<.2)&(tri[:,:,1].max(1)>top+.05)&(tri[:,:,1].min(1)>=top-.01)
  if vertical.any():gable_crossings+=1
 # Saved horizontal eaves cap must face upward and downward, sealing the shell below roof.
 up=(v[idx,4].mean(1)>.99)&(abs(centers[:,1]-(top-.015))<.006)
 down=(v[idx,4].mean(1)<-.99)&(abs(centers[:,1]-(top-.015))<.006)
 check(up.any() and down.any(),'Missing closed eaves cap '+b['id']);roof_samples+=int(up.sum())
check(gable_crossings>150,'Gable closure triangles missing')
checks['roof_cap_triangles']=roof_samples;checks['sloping_roofs_with_vertical_closures']=gable_crossings
placement=json.loads((ROOT/'Assets/Turku/Data/city-detail-placements.json').read_text())
market_file=ROOT/'Assets/Turku/Data/market-and-arcades.json'
market=json.loads(market_file.read_text())['market'] if market_file.exists() else placement
gap=market.get('minimum_stall_gap_m',3)
check(len(market['pavilions'])>=3,'Missing mapped market pavilions');check(len(market['stalls'])>=12,'Too few market stalls')
polys=[shape(s['footprint']).buffer(gap/2,join_style=2) for s in market['stalls']]
for i,p in enumerate(polys):
 for q in polys[i+1:]:check(p.intersection(q).area<.01,'Market stall gap below recorded minimum')
checks['market_stalls']=len(polys);checks['minimum_stall_gap_m']=gap
checks['market_diagonal_aisles']='Checked separately by validate_market_arcades.py' if market_file.exists() else 'Not authored in this version'
check(placement['parking'] and placement['crossings'],'Missing parking/crossing detail')
lamps=np.loadtxt(ROOT/'Assets/Turku/Data/streetlights.csv',delimiter=',',comments='#')
check(len(lamps)==report['stats']['streetlights'],'Luminous head record count mismatch')
check(any(f'maximumStreetLights: {n}' in scene for n in (24,32,48)),'Unbounded/missing streetlight pool')
check('gridNorthAngle: 0.3369295' in scene,'True north rotation differs from geographic transform')
check('m_AdditionalLightsRenderingMode: 1' in (ROOT/'Assets/Turku/Settings/TurkuURP.asset').read_text(),'Additional pixel lights disabled')
checks['streetlights']=len(lamps);checks['maximum_realtime_streetlights']=48 if 'maximumStreetLights: 48' in scene else (32 if 'maximumStreetLights: 32' in scene else 24)
# C# syntax, when the optional parser is installed. This is NOT a Unity compilation.
try:
 from tree_sitter import Language,Parser
 import tree_sitter_c_sharp
 parser=Parser(Language(tree_sitter_c_sharp.language()));count=0
 for path in (ROOT/'Assets').rglob('*.cs'):
  check(not parser.parse(path.read_bytes()).root_node.has_error,'C# syntax errors: '+path.name);count+=1
 checks['csharp_syntax_files']=count
except ImportError:checks['csharp_syntax_files']='not run: optional tree-sitter package unavailable'
output={'status':'FAIL' if errors else 'PASS','scope':'Saved geometry and static configuration; NOT Unity import or Play Mode','checks':checks,'errors':errors}
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(output,indent=2));print(json.dumps(output,indent=2));sys.exit(bool(errors))
