"""Geometry helpers for additive, editable city updates. All positions are metres."""
import json, re, math, hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
import mapbox_earcut
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from shapely.geometry import shape, Polygon, Point, LineString, box, mapping
from shapely.geometry.polygon import orient
from shapely.ops import unary_union, nearest_points
from shapely import segmentize
from shapely.strtree import STRtree
from unity_serialization import ROOT, Mesh, Scene, guid, meta, finish, write
from ground_surface import GroundSurface, close_surface_edges

DATA=ROOT/'Assets/Turku/Data'
REG=json.loads((DATA/'registration.json').read_text())
BOUND=box(REG['x_min_m'],0,REG['x_max_m'],REG['depth_m'])
FEATURES=[dict(id=f['properties']['id'],tags=f['properties']['tags'],kind=f['properties']['kind'],g=shape(f['geometry'])) for f in json.loads((DATA/'map.geojson').read_text())['features']]
BYID={f['id']:f for f in FEATURES}
SOURCE=[dict(f,g=shape(f['geometry'])) for f in json.loads((DATA/'city-enrichment-source.json').read_text())['features']]
STREET=[dict(f,g=shape(f['geometry'])) for f in json.loads((DATA/'street-details-source.json').read_text())['features']]
BUILDINGS=[f for f in FEATURES if f['kind']=='buildings' and f['tags'].get('building')!='ship' and f['tags'].get('building')!='roof']
BUILDING_UNION=unary_union([f['g'] for f in BUILDINGS])
WATER=unary_union([f['g'] for f in FEATURES if f['kind']=='water'])
ELEV=json.loads((DATA/'elevation.json').read_text())
_sampler=RegularGridInterpolator((np.linspace(0,REG['depth_m'],ELEV['nz']),np.array(ELEV['x_coordinates_m'])),gaussian_filter(np.array(ELEV['heights']).reshape(ELEV['nz'],ELEV['nx']),.6),bounds_error=False,fill_value=None)
ground=GroundSurface(REG['x_min_m'],REG['x_max_m'],REG['depth_m'],lambda x,z:max(2.8,float(_sampler((z,x)))))
height=ground.height

def polygons(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for sub in getattr(g,'geoms',[]) for p in polygons(sub)]
def lines(g):
 if g.is_empty:return []
 if g.geom_type in ('LineString','LinearRing'):return [g]
 return [p for sub in getattr(g,'geoms',[]) for p in lines(sub)]
def number(t,k,d):
 try:return float(re.search(r'-?\d+(?:\.\d+)?',str(t.get(k,'')))[0])
 except (TypeError,ValueError):return d

def col(s,id=0):return (*[int(s[i:i+2],16)/255 for i in (0,2,4)],id/32)
WHITE=col('ebe9df');METAL=col('566169',19);GLASS=col('304b59',21)
def surface(m,g,h,c,spacing=0):
 for p in polygons(g):
  if p.area<1e-7:continue
  if spacing:p=segmentize(p,spacing)
  rings=[np.array(p.exterior.coords)[:-1]]+[np.array(r.coords)[:-1] for r in p.interiors]
  pts=np.concatenate(rings).astype(np.float64);ends=np.cumsum([len(r) for r in rings]).astype(np.uint32)
  for a,b,d in mapbox_earcut.triangulate_float64(pts,ends).reshape(-1,3):
   vs=[(x,float(h(x,z) if callable(h) else h),z) for x,z in pts[[a,b,d]]]
   if np.cross(np.subtract(vs[1],vs[0]),np.subtract(vs[2],vs[0]))[1]<0:vs[1],vs[2]=vs[2],vs[1]
   m.tri(*vs,c,uv=[(p[0],p[2]) for p in vs])
def sides(m,g,bottom,top,c):
 for p in polygons(g):
  p=orient(p,1)
  for r in [p.exterior,*p.interiors]:
   for a,b in zip(r.coords,list(r.coords)[1:]):
    lo=[bottom(*q) if callable(bottom) else bottom for q in (a,b)];hi=[top(*q) if callable(top) else top for q in (a,b)]
    m.quad((a[0],lo[0],a[1]),(a[0],hi[0],a[1]),(b[0],hi[1],b[1]),(b[0],lo[1],b[1]),c,uv=[(0,lo[0]),(0,hi[0]),(math.dist(a,b),hi[1]),(math.dist(a,b),lo[1])])
def slab(m,g,b,t,c):
 sides(m,g,b,t,c);surface(m,g,t,c)
 under=Mesh();surface(under,g,b,c)
 for i in range(0,len(under.indices),3):under.indices[i+1],under.indices[i+2]=under.indices[i+2],under.indices[i+1]
 m.append(under)
def prism(m,c,u,l,w,b,t,colour):
 u=np.array(u,float);v=np.array([-u[1],u[0]]);p=Polygon([c+u*x+v*z for x,z in [(-l/2,-w/2),(l/2,-w/2),(l/2,w/2),(-l/2,w/2)]])
 slab(m,p,b,t,colour);return p

def cylinder(m,x,y,z,r,h,c,n=8):
 p=Point(x,z).buffer(r,quad_segs=max(2,n//4));slab(m,p,y,y+h,c)
def beam(m,a,b,r,c,n=6):
 a=np.array(a,float);b=np.array(b,float);d=b-a;length=np.linalg.norm(d)
 if length<1e-5:return
 d/=length;u=np.cross(d,[0,1,0] if abs(d[1])<.9 else [1,0,0]);u/=np.linalg.norm(u);v=np.cross(d,u)
 aa=[a+r*(u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n)) for i in range(n)]
 bb=[q+b-a for q in aa]
 for i in range(n):j=(i+1)%n;m.quad(aa[i],aa[j],bb[j],bb[i],c);m.tri(a,aa[j],aa[i],c);m.tri(b,bb[i],bb[j],c)
def panel(m,c,u,w,h,colour):
 c=np.array(c);u=np.array([u[0],0,u[1]]);v=np.array([0,1,0]);a=c-u*w/2-v*h/2;b=c-u*w/2+v*h/2;d=c+u*w/2-v*h/2;e=c+u*w/2+v*h/2
 m.quad(a,b,e,d,colour);m.quad(d,e,b,a,colour)
def axes(g):
 r=np.array(g.minimum_rotated_rectangle.exterior.coords)[:4];edges=np.roll(r,-1,0)-r;lengths=np.linalg.norm(edges,axis=1);u=edges[lengths.argmax()]/max(lengths);v=np.array([-u[1],u[0]]);c=np.array(g.centroid.coords[0]);return c,u,v,float(max(lengths)),float(min(lengths))
def tangent(l,d):
 u=np.array(l.interpolate(min(l.length,d+.7)).coords[0])-np.array(l.interpolate(max(0,d-.7)).coords[0]);return u/max(1e-8,np.linalg.norm(u))

def mesh_arrays(p):
 s=p.read_text();v=np.frombuffer(bytes.fromhex(re.search(r'_typelessdata: ([a-f0-9]+)',s)[1]),dtype='<f4').reshape(-1,12);idx=np.frombuffer(bytes.fromhex(re.search(r'm_IndexBuffer: ([a-f0-9]+)',s)[1]),dtype=('<u2' if re.search(r'm_IndexFormat: 0', s) else '<u4')).reshape(-1,3);return v,idx

class Patch:
 def __init__(self,tag='040',version='1.0.0',date='2026-10-02'):
  self.tag=tag
  self.scene_path=ROOT/'Assets/Turku/Scenes/TurkuWorld.unity';self.text=self.scene_path.read_text();self.record_path=DATA/{'040':'city-details.json','041':'market-and-arcades.json','042':'landmarks.json','043':'tori-facades.json','045':'street-details.json','Nightlife':'nightlife.json','Buildings':'building-details.json'}[tag]
  self.old_record=json.loads(self.record_path.read_text()) if self.record_path.exists() else {}
  self.docs={int(id):(typ,body) for typ,id,body in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',self.text,re.M|re.S)}
  if self.old_record:
   own=self.old_record['scene_ids'];actual=''.join(f'--- !u!{self.docs[id][0]} &{id}\n{self.docs[id][1]}' for id in own)
   if hashlib.sha256(actual.encode()).hexdigest()!=self.old_record['fragment_sha256']:raise RuntimeError('City update objects were manually edited. Preserve/copy them before regeneration.')
   for id in own:self.docs.pop(id,None)
   for id,(typ,body) in list(self.docs.items()):
    if typ=='1660057539':self.docs[id]=(typ,body.replace(f"  - {{fileID: {self.old_record['root_transform']}}}\n",''))
  self.scene=Scene();self.scene.nextid=max(i for i in self.docs if i<2_000_000_000)+1000
  self.root=self.scene.go({'040':'Turku - city details','041':'Turku - market and arcades','042':'Turku - landmarks and streetscape','043':'Turku - Tori facades','045':'Turku - entrances and bus stops','Nightlife':'Turku - Marilyn nightlife','Buildings':'Turku - building details'}[tag]);self.groups={};self.records=[];self.disabled=set()
  self.batches={};self.batch_collisions={};self.report={'version':(ROOT/'VERSION').read_text().strip(),'date':date}
 def group(self,name):
  if name not in self.groups:self.groups[name]=self.scene.go(name,self.root)
  return self.groups[name]
 def emit(self,m,name,group='Details',collision=False,shadow=True,detail_distance=None):
  if not m.vertices:return
  # Geometry builders clip to BOUND; the saved-mesh validator enforces it.
  path=f'Assets/Turku/Meshes/Detail{self.tag}_{name}.asset';rec=m.save(path,name)
  obj=self.scene.go(name,self.group(group));rid=self.scene.renderer(obj,rec['guid'],guid('Assets/Turku/Materials/TurkuShared.mat'),collision,shadow)
  if detail_distance:
   from unity_serialization import vec
   lo,hi=np.array(rec['bounds']);center=(lo+hi)/2;size=float(max(hi-lo))
   self.scene.component(obj,205,'LODGroup',f'''  serializedVersion: 2
  m_LocalReferencePoint: {vec(center)}
  m_Size: {size:.6f}
  m_FadeMode: 0
  m_AnimateCrossFading: 0
  m_LastLODIsBillboard: 0
  m_LODs:
  - screenRelativeHeight: {min(.8,max(.003,size/(detail_distance*1.2))):.6f}
    fadeTransitionWidth: 0
    renderers:
    - renderer: {{fileID: {rid}}}
  m_Enabled: 1
''')
  self.records.append(dict(path=path,collision=collision,**rec));return obj
 def batch(self,group,x,z,collision=False):
  k=(group,int(x//128),int(z//128));self.batch_collisions[k]=collision
  if k not in self.batches:self.batches[k]=Mesh()
  return self.batches[k]
 def disable(self,*names):self.disabled.update(names)
 def save(self):
  for (g,x,z),m in self.batches.items():self.emit(m,f'{g}_{x}_{z}',g,self.batch_collisions[g,x,z])
  for id,(typ,body) in list(self.docs.items()):
   if typ!='1':continue
   name=re.search(r'^  m_Name: (.+)$',body,re.M)
   if not name:continue
   try:n=json.loads(name[1])
   except ValueError:n=name[1]
   if n in self.disabled:self.docs[id]=(typ,body.replace('  m_IsActive: 1','  m_IsActive: 0',1))
  fragment=f'Assets/Turku/Scenes/_City{self.tag}.unity';self.scene.save(fragment);p=ROOT/fragment;ft=p.read_text();start=ft.index('--- !u!1 &');end=ft.index('--- !u!1660057539');frag=ft[start:end];p.unlink();Path(str(p)+'.meta').unlink()
  new_ids=[int(i) for i in re.findall(r'^--- !u!\d+ &(\d+)',frag,re.M)]
  text='%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n'
  for id,(typ,body) in self.docs.items():
   if typ=='1660057539':continue
   text+=f'--- !u!{typ} &{id}\n{body}'
  text+=frag
  for id,(typ,body) in self.docs.items():
   if typ!='1660057539':continue
   body=body.replace('  m_Roots:\n',f"  m_Roots:\n  - {{fileID: {self.root['transform']}}}\n")
   text+=f'--- !u!{typ} &{id}\n{body}'
  self.scene_path.write_text(text)
  # Remove only unchanged assets from OUR previous update that are no longer referenced.
  for old in self.old_record.get('assets',[]):
   if old['path'] not in {r['path'] for r in self.records}:
    p=ROOT/old['path'];h=old.get('sha256')
    if p.exists() and h and hashlib.sha256(p.read_bytes()).hexdigest()==h:p.unlink();Path(str(p)+'.meta').unlink(missing_ok=True)
  for r in self.records:r['sha256']=hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()
  self.report.update(assets=self.records,scene_ids=new_ids,fragment_sha256=hashlib.sha256(frag.encode()).hexdigest(),root_transform=self.root['transform'],disabled_objects=sorted(self.disabled))
  self.record_path.write_text(json.dumps(self.report,ensure_ascii=False,indent=2)+'\n');meta(self.record_path.relative_to(ROOT),'TextScriptImporter')
  meta('Assets/Turku/Data/city-enrichment-source.json','TextScriptImporter');finish()
