"""Place exterior landmarks, real storefronts, planted shrubs and safe river recovery.
Run after build_market.py. The delivered scene already contains these meshes.
"""
from facade_tools import *
from landmark_geometry import library,wiklund,fuel
from station_geometry import station
from landmark_tree_clearance import clear_landmark_trees
from shops_and_landscape import shops,bushes,market_extras
from street_geometry import Streets
from unity_serialization import ref

def shore(P):
 land=[];exclusion=BUILDING_UNION.buffer(.9)
 # Each safe point sits two metres inland. Obstacles added by hand are also
 # checked by the runtime capsule query before teleporting.
 for line in lines(WATER.buffer(2.0).boundary):
  for d in np.arange(0,line.length,1.0):
   q=line.interpolate(d)
   if not BOUND.buffer(-2).contains(q) or WATER.distance(q)<1.85 or exclusion.contains(q):continue
   h=height(q.x,q.y)
   if max(abs(h-height(q.x+dx,q.y+dz)) for dx,dz in [(.7,0),(-.7,0),(0,.7),(0,-.7)])>.3:continue
   land.append(dict(x=round(q.x,4),y=round(h+.20,4),z=round(q.y,4)))
 rings=[]
 for p in polygons(WATER):
  for r in [p.exterior,*p.interiors]:rings.append(dict(points=[dict(x=x,y=z) for x,z in list(r.coords)[:-1]]))
 p=DATA/'shore-recovery.json';p.write_text(json.dumps(dict(rings=rings,landings=land),separators=(',',':'))+'\n');meta(p.relative_to(ROOT),'TextScriptImporter')
 script='Assets/Turku/Scripts/ShoreRecovery.cs';meta(script,'MonoImporter');go=P.scene.go('River recovery',P.root,static=False)
 P.scene.mono(go,script,f'  shoreData: {ref(guid(p.relative_to(ROOT)),4900000)}\n  waterLevel: 0.35\n')
 P.report['shore_recovery']=dict(landing_count=len(land),spacing_m=1.0,inland_offset_m=2.0,water_level_m=.35,data_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),selection='Nearest horizontal safe shore sample; runtime ground ray and capsule clearance required; not a promise of an exact mathematical shoreline point')
 print('Safe bank landings:',len(land),flush=True)

def main():
 p=CityPatch('042','city','2026-10-04');p.root['name']='Turku - landmarks and streetscape'
 streets=Streets(p);library(p);wiklund(p);fuel(p);station(p);clear_landmark_trees(p);shops(p,streets);bushes(p,streets);market_extras(p);shore(p)
 p.report['reference_access']=dict(city_model=dict(url='https://turku.kunta3d.fi/Map.html?locale=en',status='Blank page in research browser on 2026-10-04; not used as measured 3D data'),google='Library exterior photo and panorama inspected; no map or Street View imagery redistributed',geometry='OpenStreetMap ODbL; all new geometry original and editable',licensing='CC0 surface images retained byte-identical; DejaVu font outline output, licence included in Tools/Resources/Fonts; business names/brand references are not a trademark licence or affiliation')
 p.report['player']=dict(hold_space_repeats_jump=True,shift_speed_m_s=35,water_recovery='nearest verified-clear bank sample',unity_runtime_tested=False)
 p.save();print('Saved Turku world with placed landmarks and streetscape.',flush=True)
if __name__=='__main__':main()
