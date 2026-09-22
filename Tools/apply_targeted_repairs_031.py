"""Targeted repair pass for the existing TurkuWorld scene.

This does not rebuild the whole city. It adds corrected replacement meshes for the
reviewed problem areas and disables only clearly bad generated objects.
Run from the project root with the dependencies in Tools/requirements.txt installed.
"""
import json, math, re
from pathlib import Path
from collections import defaultdict
import numpy as np
import mapbox_earcut
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from shapely.geometry import shape, Point, Polygon, LineString, box, mapping
from shapely.ops import unary_union
from shapely import segmentize
from shapely.strtree import STRtree
from unity_serialization import ROOT, Mesh, Scene, guid, meta
from ground_surface import GroundSurface

SCENE = ROOT/'Assets/Turku/Scenes/TurkuWorld.unity'
MARKER = 'TURKU_TARGETED_REPAIRS_031'
if MARKER in SCENE.read_text():
    raise SystemExit('Targeted repairs 0.3.1 are already present in this scene.')

data=json.loads((ROOT/'Assets/Turku/Data/map.geojson').read_text())
source=json.loads((ROOT/'Assets/Turku/Data/street-details-source.json').read_text())['features']
reg=json.loads((ROOT/'Assets/Turku/Data/registration.json').read_text())
elev=json.loads((ROOT/'Assets/Turku/Data/elevation.json').read_text())
XMIN=reg.get('x_min_m',0);W=reg.get('x_max_m',reg['width_m']);D=reg['depth_m'];boundary=box(XMIN,0,W,D)
features=[];bykind=defaultdict(list);byid={}
for raw in data['features']:
    p=raw['properties']; f={'id':p['id'],'tags':dict(p['tags']),'kind':p['kind'],'g':shape(raw['geometry'])}
    features.append(f);bykind[f['kind']].append(f);byid[f['id']]=f
water=unary_union([f['g'] for f in bykind['water']])

heights=np.array(elev['heights']).reshape(elev['nz'],elev['nx'])
smoothed=gaussian_filter(heights,.6)
sampler=RegularGridInterpolator((np.linspace(0,D,elev['nz']),np.array(elev.get('x_coordinates_m',np.linspace(XMIN,W,elev['nx'])))),smoothed,bounds_error=False,fill_value=None)
def elevation_height(x,z):return max(2.8,float(sampler((np.clip(z,0,D),np.clip(x,XMIN,W)))))
ground=GroundSurface(XMIN,W,D,elevation_height)
def height(x,z):return ground.height(x,z)

def polygons(g):
    if g.is_empty:return []
    if g.geom_type=='Polygon':return [g]
    if hasattr(g,'geoms'):return [p for sub in g.geoms for p in polygons(sub)]
    return []
def lines(g):
    if g.is_empty:return []
    if g.geom_type in ('LineString','LinearRing'):return [g]
    if hasattr(g,'geoms'):return [p for sub in g.geoms for p in lines(sub)]
    return []
def number(t,k,default):
    try:return float(re.search(r'-?\d+(?:\.\d+)?',str(t.get(k,''))).group())
    except (AttributeError,ValueError):return default
def color(hexcode,a=0):
    h=hexcode.lstrip('#');return (*[int(h[i:i+2],16)/255 for i in (0,2,4)],a)
def col(hexcode,surface_id=0):return (*color(hexcode)[:3],surface_id/32)
def surface(mesh,g,h,c,spacing=0):
    for poly in polygons(g):
        if poly.area<.01:continue
        if spacing:poly=segmentize(poly,spacing)
        rings=[np.array(poly.exterior.coords)[:-1]]+[np.array(i.coords)[:-1] for i in poly.interiors]
        if any(len(r)<3 for r in rings):continue
        pts=np.concatenate(rings).astype(np.float64);ends=np.cumsum([len(r) for r in rings]).astype(np.uint32)
        ids=mapbox_earcut.triangulate_float64(pts,ends).reshape(-1,3)
        verts=[(float(p[0]),float(h(*p) if callable(h) else h),float(p[1])) for p in pts]
        for a,b,cid in ids:
            va,vb,vc=verts[a],verts[b],verts[cid]
            if np.cross(np.subtract(vb,va),np.subtract(vc,va))[1]<0:vb,vc=vc,vb
            mesh.tri(va,vb,vc,c)
def sides(mesh,g,bottom,top,c):
    from shapely.geometry.polygon import orient
    for poly in polygons(g):
        poly=orient(poly,sign=1)
        for ring in [poly.exterior,*poly.interiors]:
            pts=list(ring.coords)
            for a,b in zip(pts,pts[1:]):
                h0=bottom(*a) if callable(bottom) else bottom;h1=bottom(*b) if callable(bottom) else bottom
                t0=top(*a) if callable(top) else top;t1=top(*b) if callable(top) else top
                L=math.dist(a,b)
                mesh.quad((a[0],h0,a[1]),(a[0],t0,a[1]),(b[0],t1,b[1]),(b[0],h1,b[1]),c,[(0,0),(0,t0-h0),(L,t1-h1),(L,0)])
def slab(mesh,p,b,t,c):
    sides(mesh,p,b,t,c);surface(mesh,p,t,c)
    under=Mesh();surface(under,p,b,c)
    for k in range(0,len(under.indices),3):under.indices[k+1],under.indices[k+2]=under.indices[k+2],under.indices[k+1]
    for v in under.vertices:v[3:6]=[-x for x in v[3:6]]
    mesh.append(under)
def cylinder(mesh,x,y,z,r,h,c,n=8):
    p=Polygon([(x+math.cos(i*math.tau/n)*r,z+math.sin(i*math.tau/n)*r) for i in range(n)])
    sides(mesh,p,y,y+h,c);surface(mesh,p,y+h,c)
def rotated_box(center,u,v,hl,hw):
    return Polygon([center+u*dx+v*dz for dx,dz in [(-hl,-hw),(hl,-hw),(hl,hw),(-hl,hw)]])
def doublequad(mesh,a,b,c,d,colour):
    mesh.quad(a,b,c,d,colour);mesh.quad(d,c,b,a,colour)

# Use IDs beyond the existing scene's normal object IDs.
base_text=SCENE.read_text()
ids=[int(x) for x in re.findall(r'^--- !u!\d+ &(\d+)',base_text,re.M) if int(x)<2_000_000_000]
patch=Scene();patch.nextid=(max(ids) if ids else 100000)+5000
root=patch.go(MARKER)
matguid=guid('Assets/Turku/Materials/TurkuShared.mat')
records=[]
def emit(mesh,name,collider=False,shadow=True):
    if not mesh.vertices:return None
    path=f'Assets/Turku/Meshes/Repair031_{name}.asset'
    rec=mesh.save(path,name)
    go=patch.go(name,root);patch.renderer(go,rec['guid'],matguid,collider,shadow)
    records.append({'name':name,'path':path,'triangles':rec['triangles'],'vertices':rec['vertices']})
    return rec

# 1. Replace OSM building=ship blocks with low boat hulls/cabins at the Aura waterline.
boats=Mesh();boat_ids=[]
for f in bykind['buildings']:
    if f['tags'].get('building')!='ship':continue
    for p0 in polygons(f['g']):
        p=Polygon(p0.exterior).simplify(.04);r=np.array(p.minimum_rotated_rectangle.exterior.coords)[:4]
        edges=np.roll(r,-1,axis=0)-r;lens=np.linalg.norm(edges,axis=1);u=edges[int(np.argmax(lens))];u/=max(np.linalg.norm(u),1e-6);v=np.array([-u[1],u[0]])
        c=np.array(p.centroid.coords[0]);local=(r-c)@np.array([u,v]).T;L=max(local[:,0])-min(local[:,0]);B=max(local[:,1])-min(local[:,1])
        hull=Polygon([c+u*(-L*.48)+v*(-B*.44),c+u*(L*.25)+v*(-B*.47),c+u*(L*.49),c+u*(L*.25)+v*(B*.47),c+u*(-L*.48)+v*(B*.44)]).intersection(p.buffer(.8))
        sides(boats,hull,-.42,.98,col('465054',19));surface(boats,hull,.98,col('8b765e',3))
        cabin=Polygon([c+u*dx+v*dz for dx,dz in [(-L*.28,-B*.29),(L*.06,-B*.29),(L*.06,B*.29),(-L*.28,B*.29)]]).intersection(hull.buffer(-.18))
        if not cabin.is_empty:
            sides(boats,cabin,.98,3.05,col('cec9bd',5));surface(boats,cabin,3.05,col('5e6667',19))
            sides(boats,cabin.buffer(.02),1.55,2.35,col('354950',21))
        rail=hull.boundary.buffer(.035,cap_style=2).intersection(hull.buffer(.07));sides(boats,rail,1.62,1.72,col('c8c8bd',19))
        cylinder(boats,c[0]-u[0]*L*.06,.98,c[1]-u[1]*L*.06,.065,3.2,col('555d5e',19),7)
        boat_ids.append(f['id'])
emit(boats,'Aura_river_boats',False)

# Shared road geometry for stop orientation and crossing repairs.
widths={'trunk':13,'trunk_link':6,'secondary':9,'tertiary':8,'residential':6.7,'unclassified':6,'service':3.4,'living_street':4.5,'pedestrian':5,'footway':1.9,'cycleway':3,'path':1.6,'steps':1.8}
roads=[]
for f in bykind['roads']:
    t=f['tags'];typ=t.get('highway')
    if typ not in widths or t.get('indoor')=='yes':continue
    w=float(np.clip(number(t,'width',widths[typ]),.9,24));roads.append((f,w))
road_geoms=[f['g'] for f,w in roads];road_tree=STRtree(road_geoms)

# 2. Grounded bus-stop signs/shelters.
busstops=Mesh();stop_count=0
for raw in source:
    t=raw['properties']['tags'] if 'properties' in raw else raw.get('tags',{})
    ident=raw['properties']['id'] if 'properties' in raw else raw.get('id')
    geom=shape(raw['geometry'])
    if t.get('highway')!='bus_stop' or geom.geom_type!='Point' or not boundary.buffer(-.2).contains(geom):continue
    q=np.array([geom.x,geom.y]);cand=list(road_tree.query(geom.buffer(18),predicate='intersects'))
    nearest=min((roads[int(i)][0]['g'] for i in cand),key=lambda l:l.distance(geom),default=None)
    if nearest is not None:
        ll=min(lines(nearest),key=lambda l:l.distance(geom));d=ll.project(geom);aa=np.array(ll.interpolate(max(0,d-.6)).coords[0]);bb=np.array(ll.interpolate(min(ll.length,d+.6)).coords[0]);u=bb-aa
        if np.linalg.norm(u)<.01:u=np.array([1.,0.])
        u/=np.linalg.norm(u)
    else:u=np.array([1.,0.])
    v=np.array([-u[1],u[0]]);y=height(*q)
    cylinder(busstops,q[0],y,q[1],.045,2.45,col('4c5554',19),7)
    plate=rotated_box(q,u,v,.26,.055);slab(busstops,plate,y+2.07,y+2.46,col('d3db3e',19))
    if t.get('shelter')=='yes':
        sc=q+v*1.25;roof=rotated_box(sc,u,v,1.65,.70);slab(busstops,roof,y+2.25,y+2.37,col('5f696a',19))
        back=LineString([sc-u*1.58+v*.62,sc+u*1.58+v*.62]).buffer(.035,cap_style=2);sides(busstops,back,y+.04,y+2.2,col('617a82',21))
        for off in (-1.5,1.5):
            pp=sc+u*off+v*.58;cylinder(busstops,pp[0],y,pp[1],.05,2.27,col('535b5c',19),6)
        seat=rotated_box(sc-v*.04,u,v,1.0,.20);slab(busstops,seat,y+.45,y+.56,col('8a735b',3))
    stop_count+=1
emit(busstops,'Grounded_bus_stops',False)

# 3. Correct crossing orientation and hide the old reversed zebra stripes with a thin asphalt patch.
crossing_base=Mesh();crossing_white=Mesh();cross_count=0
veh={'trunk','trunk_link','secondary','tertiary','residential','unclassified','service','living_street'}
veh_roads=[(f,w) for f,w in roads if f['tags'].get('highway') in veh]
veh_tree=STRtree([f['g'] for f,w in veh_roads])
for raw in source:
    t=raw['properties']['tags'] if 'properties' in raw else raw.get('tags',{})
    if t.get('highway')!='crossing':continue
    q=shape(raw['geometry'])
    if q.geom_type!='Point':continue
    cand=list(veh_tree.query(q.buffer(4),predicate='intersects'))
    if not cand:continue
    f,w=min((veh_roads[int(i)] for i in cand),key=lambda rw:rw[0]['g'].distance(q))
    if f['g'].distance(q)>2.4:continue
    ll=min(lines(f['g']),key=lambda l:l.distance(q));d=ll.project(q);c=np.array(ll.interpolate(d).coords[0]);a=np.array(ll.interpolate(max(0,d-.7)).coords[0]);b=np.array(ll.interpolate(min(ll.length,d+.7)).coords[0]);u=b-a
    if np.linalg.norm(u)<.01:continue
    u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
    patchpoly=Polygon([c+u*dx+v*dz for dx,dz in [(-2.25,-w/2),(2.25,-w/2),(2.25,w/2),(-2.25,w/2)]])
    roadpoly=f['g'].buffer(w/2,cap_style=1,join_style=2);patchpoly=patchpoly.intersection(roadpoly)
    ground.surface(crossing_base,patchpoly,color('697278'),surface,lift=.062)
    for along in np.arange(-1.55,1.56,.72):
        mid=c+u*along
        stripe=Polygon([mid+u*dx+v*dz for dx,dz in [(-.23,-w/2+.18),(.23,-w/2+.18),(.23,w/2-.18),(-.23,w/2-.18)]]).intersection(roadpoly)
        ground.surface(crossing_white,stripe,color('e2e3d9'),surface,lift=.070)
    cross_count+=1
emit(crossing_base,'Crossing_asphalt_corrections',False);emit(crossing_white,'Correct_zebra_crossings',False)

# 4. Kupittaanpuisto: preserve mapped road layout, make explicitly asphalt paths asphalt,
# add the missing traffic-town lane network and the ~500 m skating loop.
kupittaa=byid.get('relation/16891154')
parkroads=Mesh();park_road_count=0
if kupittaa:
    kg=kupittaa['g']
    for f,w in roads:
        t=f['tags'];typ=t.get('highway');surf=t.get('surface','')
        if surf not in ('asphalt','concrete','concrete:plates'):continue
        rp=f['g'].buffer(w/2,cap_style=1,join_style=2).intersection(kg)
        if rp.is_empty:continue
        ground.surface(parkroads,rp,color('697278'),surface,lift=.064);park_road_count+=1
emit(parkroads,'Kupittaa_mapped_asphalt_paths',False)

traffic=byid.get('way/524659900');traffic_crossings=0;mini_count=0
if traffic:
    tg=traffic['g'];tm=Mesh();inner=tg.buffer(-5.0)
    lane=(inner.boundary.buffer(1.2,cap_style=1,join_style=1).intersection(tg) if not inner.is_empty else tg.boundary.buffer(1.2))
    cps=[]
    for raw in source:
        t=raw['properties']['tags'] if 'properties' in raw else raw.get('tags',{})
        if t.get('highway')!='crossing':continue
        g=shape(raw['geometry'])
        if g.geom_type=='Point' and tg.contains(g):cps.append(g)
    links=set()
    for i,q in enumerate(cps):
        for dist,j,r in sorted(((q.distance(r),j,r) for j,r in enumerate(cps) if j!=i),key=lambda x:x[0])[:2]:
            if dist<=19:links.add(tuple(sorted((i,j))))
    for a,b in links:lane=lane.union(LineString([cps[a],cps[b]]).buffer(1.15,cap_style=1,join_style=1))
    lane=lane.intersection(tg);ground.surface(tm,lane,color('697278'),surface,lift=.066)
    for bf in bykind['buildings']:
        if bf['tags'].get('building')!='miniature' or not bf['g'].intersects(tg):continue
        bp=bf['g'];yy=max(height(x,z) for p in polygons(bp) for x,z in p.exterior.coords);sides(tm,bp,yy,yy+1.75,col('9b684c',3));surface(tm,bp,yy+1.75,col('404747',19));mini_count+=1
    # Tiny local zebra markings make the traffic-town crossings readable.
    for q in cps:
        x,z=q.x,q.y;y=height(x,z)+.073
        for off in (-.65,-.22,.22,.65):
            stripe=box(x+off-.11,z-.75,x+off+.11,z+.75);surface(tm,stripe,y,col('e2e3d9',0))
    traffic_crossings=len(cps);emit(tm,'Kupittaa_traffic_town',False)

skate=byid.get('way/1234891558')
if skate:
    sm=Mesh();ring=skate['g'].boundary.buffer(2.0,cap_style=1,join_style=1).intersection(boundary.buffer(-.3));ground.surface(sm,ring,color('697278'),surface,lift=.065);emit(sm,'Kupittaa_skating_loop',False)

# 5. Fill only the old bridge approach cut-outs. The bridge decks stay untouched.
bridgefill=Mesh();bridge_count=0
for f in bykind['bridge_areas']:
    for p in polygons(f['g']):
        if p.area<8:continue
        r=np.array(p.minimum_rotated_rectangle.exterior.coords)[:4];lens=[np.linalg.norm(r[(i+1)%4]-r[i]) for i in range(4)];short=int(np.argmin(lens))
        a=(r[short]+r[(short+1)%4])/2;b=(r[(short+2)%4]+r[(short+3)%4])/2;axis=b-a;L=np.linalg.norm(axis)
        if L<1:continue
        u=axis/L;n=np.array([-u[1],u[0]]);half=lens[short]/2;aa=a-u*18;bb=b+u*18
        endzones=unary_union([Polygon([a+u*3-n*half,a+u*3+n*half,aa+n*half,aa-n*half]),Polygon([b-u*3-n*half,b-u*3+n*half,bb+n*half,bb-n*half])])
        filler=endzones.intersection(boundary).difference(water).difference(p.buffer(.08))
        ground.surface(bridgefill,filler,color('b1b0a1'),surface,lift=.002);bridge_count+=1
emit(bridgefill,'Bridge_approach_ground_fill',False)

# 6. Simplified but recognisable Marilyn/Vegas frontage in the Centrum block at Eerikinkatu 19.
centrum=byid.get('way/90088627')
if centrum:
    cm=Mesh();poly=max(polygons(centrum['g']),key=lambda p:p.area);base=max(height(x,z) for x,z in segmentize(poly.exterior,8).coords)
    named=[f['g'] for f,w in roads if f['tags'].get('name') in ('Eerikinkatu','Kristiinankatu')];street=unary_union(named)
    frontage=[];pts=list(poly.exterior.coords)
    for aa,bb in zip(pts,pts[1:]):
        a=np.array(aa);b=np.array(bb);L=np.linalg.norm(b-a)
        if L<3:continue
        mid=(a+b)/2
        if street.is_empty or street.distance(Point(*mid))>15:continue
        u=(b-a)/L;n=np.array([u[1],-u[0]]);a2=a+n*.11;b2=b+n*.11
        doublequad(cm,(a2[0],base+.05,a2[1]),(a2[0],base+4.05,a2[1]),(b2[0],base+4.05,b2[1]),(b2[0],base+.05,b2[1]),col('232728',19))
        doublequad(cm,(a2[0],base+1.00,a2[1]),(a2[0],base+2.82,a2[1]),(b2[0],base+2.82,b2[1]),(b2[0],base+1.00,b2[1]),col('33464f',21));frontage.append((a,b,u,n,L))
    target=np.array([-21.53,625.28])
    if frontage:
        a,b,u,n,L=min(frontage,key=lambda e:LineString([e[0],e[1]]).distance(Point(*target)));ln=LineString([a,b]);cc=np.array(ln.interpolate(ln.project(Point(*target))).coords[0])+n*.18
        for idx,shift in enumerate((-2.5,2.5)):
            c=cc+u*shift;w=2.7;left=c-u*w/2;right=c+u*w/2
            doublequad(cm,(left[0],base+.02,left[1]),(left[0],base+3.05,left[1]),(right[0],base+3.05,right[1]),(right[0],base+.02,right[1]),col('141719',23))
            y=base+3.16;p1=c-u*1.6;p2=c+u*1.6
            cm.quad((p1[0],y,p1[1]),(p1[0]+n[0]*1.05,y,p1[1]+n[1]*1.05),(p2[0]+n[0]*1.05,y,p2[1]+n[1]*1.05),(p2[0],y,p2[1]),col('555b5c',19))
            sc=col('c4467c' if idx==0 else '6d5aa0',27)
            doublequad(cm,(left[0],base+3.28,left[1]),(left[0],base+3.75,left[1]),(right[0],base+3.75,right[1]),(right[0],base+3.28,right[1]),sc)
    emit(cm,'Marilyn_Vegas_frontage',False)

# Save the patch scene fragment, then merge its objects into the existing scene as one root.
fragment='Assets/Turku/Scenes/_Repair031Fragment.unity';patch.save(fragment)
fragment_path=ROOT/fragment;frag=fragment_path.read_text();start=frag.index('--- !u!1 &');end=frag.index('--- !u!1660057539')
objdocs=frag[start:end];root_transform=root['transform']
fragment_path.unlink(missing_ok=True);Path(str(fragment_path)+'.meta').unlink(missing_ok=True)

# Disable only the known bad parent objects: the six house-like boats and nested duplicate volumes.
disable_ids=set(boat_ids)
# Conservative nested full-footprint duplicates from this dataset.
parents=[f for f in bykind['buildings'] if 'building:part' not in f['tags'] and f['tags'].get('building') not in ('ship','miniature')]
tree=STRtree([f['g'] for f in parents])
for i,f in enumerate(parents):
    t=f['tags'];g=f['g']
    if t.get('name') or t.get('addr:housenumber') or t.get('addr:housename'):continue
    for j in tree.query(g,predicate='intersects'):
        if int(j)==i:continue
        p=parents[int(j)]
        if p['g'].area>g.area*1.08 and p['g'].intersection(g).area>=g.area*.985:
            disable_ids.add(f['id']);break
disable_names={'Building_'+i.replace('/','_') for i in disable_ids}

def deactivate(match):
    block=match.group(0);m=re.search(r'^  m_Name: (.+)$',block,re.M)
    if not m:return block
    raw=m.group(1).strip()
    try:name=json.loads(raw)
    except Exception:name=raw.strip('"')
    if name in disable_names:block=block.replace('  m_IsActive: 1','  m_IsActive: 0',1)
    return block
base_text=re.sub(r'^--- !u!1 &\d+\nGameObject:\n.*?(?=^--- !u!|\Z)',deactivate,base_text,flags=re.M|re.S)
root_header='--- !u!1660057539 &9223372036854775807\nSceneRoots:'
pos=base_text.index(root_header)
base_text=base_text[:pos]+objdocs+base_text[pos:]
needle='SceneRoots:\n  m_ObjectHideFlags: 0\n  m_Roots:\n'
base_text=base_text.replace(needle,needle+f'  - {{fileID: {root_transform}}}\n',1)
SCENE.write_text(base_text)

record={
 'version':'0.3.1-targeted-repairs','disabled_generated_objects':sorted(disable_names),
 'river_boats':len(boat_ids),'bus_stops':stop_count,'crossings_corrected':cross_count,
 'kupittaa_asphalt_path_features':park_road_count,'traffic_town_crossings':traffic_crossings,
 'traffic_town_miniature_buildings':mini_count,'skating_loop_centerline_m':round(skate['g'].length,1) if skate else None,
 'bridge_approaches_filled':bridge_count,'assets':records,
 'notes':['Repairs are additive so the full city does not need regeneration.','Google Street View itself is not embedded or copied into the project.']
}
out=ROOT/'Assets/Turku/Data/targeted-repairs-031.json';out.write_text(json.dumps(record,ensure_ascii=False,indent=2));meta('Assets/Turku/Data/targeted-repairs-031.json','TextScriptImporter')
print(json.dumps(record,ensure_ascii=False,indent=2))
