"""Create a clipped, redistributable ODbL geometry database; source OSM XML is read-only."""
import sys,json,math
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET
import numpy as np
from pyproj import Transformer
from shapely.geometry import Point,LineString,Polygon,box,mapping
from shapely.ops import polygonize,unary_union
from shapely import make_valid

root=Path(__file__).resolve().parents[1]
reg=json.loads((root/'Assets/Turku/Data/registration.json').read_text())
rot=np.array(reg['rotation']);trans=np.array(reg['translation_epsg3067']);depth=reg['depth_m'];width=reg['width_m']
project=Transformer.from_crs(4326,3067,always_xy=True)
boundary=box(reg.get('x_min_m',0),0,reg.get('x_max_m',width),depth)
source=Path(sys.argv[1])
if source.is_dir():
 objects={}
 for source_file in list(source.glob('*.osm'))+[source.parent/'river-full.osm']:
  if not source_file.exists():continue
  for e in ET.parse(source_file).getroot():
   if e.tag in ('node','way','relation'):objects[(e.tag,e.attrib['id'])]=e
 xml=list(objects.values())
else:xml=ET.parse(source).getroot()
nodes={};ways={};relations=[]
def tags(e):return {t.attrib['k']:t.attrib['v'] for t in e.findall('tag')}
for e in xml:
 if e.tag=='node':
  p=(np.array(project.transform(float(e.attrib['lon']),float(e.attrib['lat'])))-trans)@rot.T
  nodes[e.attrib['id']]={'p':(float(p[0]),float(p[1]+depth)),'tags':tags(e)}
 elif e.tag=='way':ways[e.attrib['id']]={'refs':[x.attrib['ref'] for x in e.findall('nd')],'tags':tags(e)}
 elif e.tag=='relation':relations.append(e)
features=[];excluded=set();counter=Counter()
def classify(t,closed):
 if t.get('building') not in [None,'no'] or t.get('building:part') not in [None,'no']:return 'buildings' if closed else None
 if (t.get('natural')=='water' or t.get('waterway')=='riverbank') and closed:return 'water'
 if t.get('man_made')=='bridge' and closed:return 'bridge_areas'
 if t.get('highway') not in [None,'proposed','construction','platform','bus_stop','traffic_signals','crossing','street_lamp'] and not closed:return 'roads'
 if closed and t.get('highway') in ['pedestrian','footway'] and t.get('area')=='yes':return 'paving'
 if closed and (t.get('leisure') in ['park','garden','playground','pitch','sports_centre','swimming_pool'] or t.get('landuse') in ['grass','forest','recreation_ground','village_green'] or t.get('natural') in ['wood','scrub','grassland']):return 'parks'
 if t.get('barrier') in ['wall','retaining_wall','fence','hedge']:return 'walls'
 if t.get('railway') in ['rail','tram']:return 'railway'
 if t.get('natural')=='tree':return 'trees'
 if t.get('highway')=='street_lamp':return 'lamps'
 if t.get('waterway')=='river':return 'river_axis'
 return None
def add(oid,t,g,kind):
 if not g.is_valid:g=make_valid(g)
 if not g.intersects(boundary):return
 g=g.intersection(boundary)
 if g.is_empty:return
 if kind in ['buildings','parks','water','bridge_areas','paving'] and g.area<1:return
 props={'id':oid,'kind':kind,'source':'OpenStreetMap','tags':t}
 features.append({'type':'Feature','properties':props,'geometry':mapping(g)});counter[kind]+=1
for e in relations:
 t=tags(e)
 if t.get('type')!='multipolygon':continue
 kind=classify(t,True)
 if not kind:continue
 outers=[];inners=[];members=[]
 for m in e.findall('member'):
  if m.attrib['type']!='way' or m.attrib['ref'] not in ways:continue
  w=ways[m.attrib['ref']];ps=[nodes[n]['p'] for n in w['refs'] if n in nodes]
  if len(ps)<2:continue
  (inners if m.attrib.get('role')=='inner' else outers).append(LineString(ps));members.append(m.attrib['ref'])
 outer=unary_union(list(polygonize(outers)));inner=unary_union(list(polygonize(inners)))
 if not outer.is_empty:
  g=outer.difference(inner);add('relation/'+e.attrib['id'],t,g,kind);excluded.update(members)
for oid,w in ways.items():
 if oid in excluded:continue
 ps=[nodes[n]['p'] for n in w['refs'] if n in nodes]
 if len(ps)<2:continue
 closed=w['refs'][0]==w['refs'][-1] and len(ps)>=4
 t=w['tags'];kind=classify(t,closed)
 # Most road loops remain lines, except explicitly mapped areas.
 if not kind and 'highway' in t and t.get('area')!='yes':kind=classify(t,False)
 if not kind:continue
 g=Polygon(ps) if closed and kind not in ['roads','railway','river_axis','walls'] else LineString(ps)
 try:add('way/'+oid,t,g,kind)
 except Exception as err:print('Skip invalid source feature',oid,err)
for oid,n in nodes.items():
 kind=classify(n['tags'],False)
 if kind in ['trees','lamps']:add('node/'+oid,n['tags'],Point(n['p']),kind)
out={'type':'FeatureCollection','name':'Turku screenshot plus authorised 200m western strip','coordinateSystem':'Local metre coordinates, x=image right, y=image up; Unity uses x,z. See registration.json.','license':'ODbL-1.0','attribution':'© OpenStreetMap contributors','features':features}
(root/'Assets/Turku/Data/map.geojson').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))
print('FEATURES',counter)
for kind in ['buildings','roads','water','parks','bridge_areas']:
 fs=[f for f in features if f['properties']['kind']==kind]
 print(kind,'heights',sum('height' in f['properties']['tags'] for f in fs),'levels',sum('building:levels' in f['properties']['tags'] for f in fs))
 if kind in ['water','bridge_areas']:print([(f['properties']['id'],f['properties']['tags'].get('name')) for f in fs])
