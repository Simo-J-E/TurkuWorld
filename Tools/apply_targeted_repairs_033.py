import sys, json, math, re
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, '/mnt/data/earcut_shim')
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import mapbox_earcut
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from shapely.geometry import shape, Point, Polygon, LineString, box
from shapely.ops import unary_union
from shapely import segmentize
from shapely.strtree import STRtree

from unity_serialization import ROOT, Mesh, Scene, guid, meta, finish
from ground_surface import GroundSurface

SCENE = ROOT/'Assets/Turku/Scenes/TurkuWorld.unity'
MARKER = 'TURKU_TARGETED_REPAIRS_033'
if MARKER in SCENE.read_text():
    raise SystemExit('Targeted repairs 0.3.3 are already present in this scene.')

# -----------------------------------------------------------------------------
# data
# -----------------------------------------------------------------------------
base_text = SCENE.read_text()
data = json.loads((ROOT/'Assets/Turku/Data/map.geojson').read_text())
reg = json.loads((ROOT/'Assets/Turku/Data/registration.json').read_text())
elev = json.loads((ROOT/'Assets/Turku/Data/elevation.json').read_text())
XMIN = reg.get('x_min_m',0); W = reg.get('x_max_m', reg['width_m']); D = reg['depth_m']
boundary = box(XMIN,0,W,D)

features=[]; bykind=defaultdict(list); byid={}
for raw in data['features']:
    p=raw['properties']
    f={'id':p['id'],'tags':dict(p['tags']),'kind':p['kind'],'g':shape(raw['geometry'])}
    features.append(f); bykind[f['kind']].append(f); byid[f['id']]=f

water = unary_union([f['g'] for f in bykind['water']])
all_buildings = [f['g'] for f in bykind['buildings']]
building_union = unary_union(all_buildings) if all_buildings else Polygon()

heights=np.array(elev['heights']).reshape(elev['nz'],elev['nx'])
smoothed=gaussian_filter(heights,.6)
sampler=RegularGridInterpolator((np.linspace(0,D,elev['nz']),np.array(elev.get('x_coordinates_m',np.linspace(XMIN,W,elev['nx'])))),smoothed,bounds_error=False,fill_value=None)
def elevation_height(x,z): return max(2.8,float(sampler((np.clip(z,0,D),np.clip(x,XMIN,W)))))
ground=GroundSurface(XMIN,W,D,elevation_height)
def height(x,z): return ground.height(x,z)

# -----------------------------------------------------------------------------
# helpers
# -----------------------------------------------------------------------------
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
    h=hexcode.lstrip('#'); return (*[int(h[i:i+2],16)/255 for i in (0,2,4)],a)
def col(hexcode,surface_id=0):
    return (*color(hexcode)[:3],surface_id/32)
def surface(mesh,g,h,c,spacing=0):
    for poly in polygons(g):
        if poly.area<.01: continue
        if spacing: poly=segmentize(poly,spacing)
        rings=[np.array(poly.exterior.coords)[:-1]]+[np.array(i.coords)[:-1] for i in poly.interiors]
        if any(len(r)<3 for r in rings): continue
        pts=np.concatenate(rings).astype(np.float64); ends=np.cumsum([len(r) for r in rings]).astype(np.uint32)
        ids=mapbox_earcut.triangulate_float64(pts,ends).reshape(-1,3)
        verts=[(float(p[0]),float(h(*p) if callable(h) else h),float(p[1])) for p in pts]
        for a,b,cid in ids:
            va,vb,vc=verts[a],verts[b],verts[cid]
            if np.cross(np.subtract(vb,va),np.subtract(vc,va))[1]<0: vb,vc=vc,vb
            mesh.tri(va,vb,vc,c)
def sides(mesh,g,bottom,top,c):
    from shapely.geometry.polygon import orient
    for poly in polygons(g):
        poly=orient(poly,sign=1)
        for ring in [poly.exterior,*poly.interiors]:
            pts=list(ring.coords)
            for a,b in zip(pts,pts[1:]):
                h0=bottom(*a) if callable(bottom) else bottom; h1=bottom(*b) if callable(bottom) else bottom
                t0=top(*a) if callable(top) else top; t1=top(*b) if callable(top) else top
                L=math.dist(a,b)
                mesh.quad((a[0],h0,a[1]),(a[0],t0,a[1]),(b[0],t1,b[1]),(b[0],h1,b[1]),c,[(0,0),(0,t0-h0),(L,t1-h1),(L,0)])
def slab(mesh,p,b,t,c):
    sides(mesh,p,b,t,c); surface(mesh,p,t,c)
    under=Mesh(); surface(under,p,b,c)
    for k in range(0,len(under.indices),3): under.indices[k+1],under.indices[k+2]=under.indices[k+2],under.indices[k+1]
    for v in under.vertices: v[3:6]=[-x for x in v[3:6]]
    mesh.append(under)
def cylinder(mesh,x,y,z,r,h,c,n=8):
    p=Polygon([(x+math.cos(i*math.tau/n)*r,z+math.sin(i*math.tau/n)*r) for i in range(n)])
    sides(mesh,p,y,y+h,c); surface(mesh,p,y+h,c)
def rotated_box(center,u,v,hl,hw):
    return Polygon([center+u*dx+v*dz for dx,dz in [(-hl,-hw),(hl,-hw),(hl,hw),(-hl,hw)]])
def doublequad(mesh,a,b,c,d,colour):
    mesh.quad(a,b,c,d,colour); mesh.quad(d,c,b,a,colour)
def boxmesh(mesh, center, size, c):
    x,y,z=center; sx,sy,sz=size[0]/2,size[1]/2,size[2]/2
    pts=[(x-sx,y-sy,z-sz),(x+sx,y-sy,z-sz),(x+sx,y+sy,z-sz),(x-sx,y+sy,z-sz),
         (x-sx,y-sy,z+sz),(x+sx,y-sy,z+sz),(x+sx,y+sy,z+sz),(x-sx,y+sy,z+sz)]
    faces=[(0,1,2,3),(5,4,7,6),(4,0,3,7),(1,5,6,2),(3,2,6,7),(4,5,1,0)]
    for a,b,cid,d in faces: mesh.quad(pts[a],pts[b],pts[cid],pts[d],c)
def line_prism(mesh, a, b, radius, y0, y1, c):
    a=np.array(a,float); b=np.array(b,float)
    d=b-a; L=np.linalg.norm(d)
    if L<1e-6: return
    u=d/L; v=np.array([-u[1],u[0]])
    poly=Polygon([a-v*radius,b-v*radius,b+v*radius,a+v*radius])
    sides(mesh,poly,y0,y1,c); surface(mesh,poly,y1,c)

# scene patch
ids=[int(x) for x in re.findall(r'^--- !u!\d+ &(\d+)',base_text,re.M) if int(x)<2_000_000_000]
patch=Scene(); patch.nextid=(max(ids) if ids else 100000)+12000
root=patch.go(MARKER)
matguid=guid('Assets/Turku/Materials/TurkuShared.mat')
records=[]
def emit(mesh,name,collider=False,shadow=True):
    if not mesh.vertices:return None
    path=f'Assets/Turku/Meshes/Repair033_{name}.asset'
    rec=mesh.save(path,name)
    go=patch.go(name,root); patch.renderer(go,rec['guid'],matguid,collider,shadow)
    records.append({'name':name,'path':path,'triangles':rec['triangles'],'vertices':rec['vertices']})
    return rec

# roads tree for lamps
widths={'trunk':13,'trunk_link':6,'secondary':9,'tertiary':8,'residential':6.7,'unclassified':6,'service':3.4,'living_street':4.5,'pedestrian':5,'footway':1.9,'cycleway':3,'path':1.6,'steps':1.8}
roads=[]
for f in bykind['roads']:
    t=f['tags']; typ=t.get('highway')
    if typ not in widths or t.get('indoor')=='yes': continue
    w=float(np.clip(number(t,'width',widths[typ]),.9,24)); roads.append((f,w))
road_geoms=[f['g'] for f,w in roads]
road_tree=STRtree(road_geoms)

def nearest_road(qpt, radius=16):
    cand=list(road_tree.query(qpt.buffer(radius),predicate='intersects'))
    if not cand:return None,None
    return min((roads[int(i)] for i in cand),key=lambda rw: rw[0]['g'].distance(qpt))

# -----------------------------------------------------------------------------
# 1. Aura boats v3
# -----------------------------------------------------------------------------
boats=Mesh(); boat_count=0
for f in bykind['buildings']:
    if f['tags'].get('building')!='ship': continue
    for p0 in polygons(f['g']):
        p=Polygon(p0.exterior).simplify(.03)
        r=np.array(p.minimum_rotated_rectangle.exterior.coords)[:4]
        edges=np.roll(r,-1,axis=0)-r; lens=np.linalg.norm(edges,axis=1)
        u=edges[int(np.argmax(lens))]
        if np.linalg.norm(u)<1e-6: continue
        u/=np.linalg.norm(u); v=np.array([-u[1],u[0]])
        c=np.array(p.centroid.coords[0])
        local=(r-c)@np.array([u,v]).T
        L=max(local[:,0])-min(local[:,0]); B=max(local[:,1])-min(local[:,1])
        hull=Polygon([
            c+u*(-L*.50)+v*(-B*.42),
            c+u*(-L*.18)+v*(-B*.48),
            c+u*(L*.30)+v*(-B*.45),
            c+u*(L*.50),
            c+u*(L*.30)+v*(B*.45),
            c+u*(-L*.18)+v*(B*.48),
            c+u*(-L*.50)+v*(B*.42),
        ]).intersection(p.buffer(.9))
        if hull.is_empty: continue
        # hull bottom and upper side
        sides(boats,hull,-.82,.15,col('31393c',19))
        sideband=hull.buffer(-.02)
        if not sideband.is_empty:
            sides(boats,sideband,.15,.95,col('ece9df',5))
            surface(boats,sideband,.95,col('8c7459',3))
        # aft open deck
        aft=Polygon([c+u*dx+v*dz for dx,dz in [(-L*.46,-B*.34),(-L*.20,-B*.34),(-L*.20,B*.34),(-L*.46,B*.34)]]).intersection(hull.buffer(-.18))
        if not aft.is_empty:
            surface(boats,aft,1.00,col('9a8065',3))
        # long cabin base
        cabin=Polygon([c+u*dx+v*dz for dx,dz in [(-L*.18,-B*.31),(L*.31,-B*.31),(L*.31,B*.31),(-L*.18,B*.31)]]).intersection(hull.buffer(-.28))
        if not cabin.is_empty and cabin.area>4:
            # low solid side wall
            sides(boats,cabin,.96,1.22,col('faf8f0',5))
            # sloped glazed roof greenhouse style
            ring=np.array(cabin.minimum_rotated_rectangle.exterior.coords)[:4]
            # take long axis from hull
            x0,x1=-L*.18,L*.31; z0,z1=-B*.31,B*.31
            a1=c+u*x0+v*z0; a2=c+u*x1+v*z0; b1=c+u*x0+v*z1; b2=c+u*x1+v*z1
            left_eave0=(a1[0],1.22,a1[1]); left_eave1=(a2[0],1.22,a2[1])
            right_eave0=(b1[0],1.22,b1[1]); right_eave1=(b2[0],1.22,b2[1])
            ridge0=((c+u*x0)[0],2.78,(c+u*x0)[1]); ridge1=((c+u*x1)[0],2.78,(c+u*x1)[1])
            # side glazing with purple-lit top band
            boats.quad(left_eave0,ridge0,ridge1,left_eave1,col('90a7b7',21))
            boats.quad(right_eave1,ridge1,ridge0,right_eave0,col('90a7b7',21))
            # small roof caps
            boats.quad(ridge0,(ridge0[0]+v[0]*.10,ridge0[1],ridge0[2]+v[1]*.10),(ridge1[0]+v[0]*.10,ridge1[1],ridge1[2]+v[1]*.10),ridge1,col('41484a',19))
            boats.quad(ridge1,(ridge1[0]-v[0]*.10,ridge1[1],ridge1[2]-v[1]*.10),(ridge0[0]-v[0]*.10,ridge0[1],ridge0[2]-v[1]*.10),ridge0,col('41484a',19))
            # glowing lower window ribbons
            for sgn in (-1,1):
                za=sgn*B*.28; zb=sgn*B*.28
                p1=c+u*(-L*.14)+v*za; p2=c+u*(L*.24)+v*zb
                n=v*sgn*.04
                doublequad(boats,(p1[0],1.28,p1[1]),(p1[0],2.18,p1[1]),(p2[0],2.18,p2[1]),(p2[0],1.28,p2[1]),col('b34ac6',27))
            # fore canopy / terrace
            terr=Polygon([c+u*(L*.31)+v*(-B*.25),c+u*(L*.48)+v*(-B*.25),c+u*(L*.48)+v*(B*.25),c+u*(L*.31)+v*(B*.25)]).intersection(hull.buffer(-.12))
            if not terr.is_empty:
                surface(boats,terr,1.00,col('9c8166',3))
                rails=terr.boundary.buffer(.025,cap_style=2).intersection(terr.buffer(.06))
                sides(boats,rails,1.10,1.24,col('c6c5bc',19))
        # outer rails + mast
        rails=hull.boundary.buffer(.03,cap_style=2).intersection(hull.buffer(.08))
        sides(boats,rails,1.12,1.25,col('d6d3ca',19))
        cylinder(boats,c[0]-u[0]*L*.10,1.0,c[1]-u[1]*L*.10,.05,3.2,col('5b6061',19),7)
        boat_count+=1
emit(boats,'Aura_river_boats_v3',False)

# -----------------------------------------------------------------------------
# 2. Kupittaa ice rink / skating track v3
# -----------------------------------------------------------------------------
ice=Mesh(); ice_count=0
island = byid.get('way/1234891558')
if island:
    g=island['g']
    rink=g.buffer(4.4,join_style=1).difference(g.buffer(.95,join_style=1)).intersection(boundary.buffer(-.4))
    if not rink.is_empty:
        # icy surface, much brighter than the old asphalt loop
        ground.surface(ice,rink,color('dcecf6'),surface,lift=.058)
        # edge boards
        outer = g.buffer(4.55,join_style=1).difference(g.buffer(4.10,join_style=1))
        inner = g.buffer(1.25,join_style=1).difference(g.buffer(.85,join_style=1))
        sides(ice,outer,.05,.55,col('f0f2f4',5)); surface(ice,outer,.55,col('c7d9e6',21))
        sides(ice,inner,.05,.55,col('f0f2f4',5)); surface(ice,inner,.55,col('c7d9e6',21))
        # pale centerline stripe to help it read as a maintained rink
        ring_line = g.boundary.buffer(.22).intersection(rink)
        ground.surface(ice,ring_line,color('c7d7e6'),surface,lift=.060)
        # small rental building enhancement
        hutf=byid.get('way/1255794554')
        if hutf:
            hp=hutf['g']; yy=max(height(x,z) for p in polygons(hp) for x,z in p.exterior.coords)
            sides(ice,hp.buffer(.15),yy,yy+2.8,col('d7dbe1',5)); surface(ice,hp.buffer(.15),yy+2.8,col('57656d',19))
        ice_count=1
emit(ice,'Kupittaa_ice_rink_v3',False)

# -----------------------------------------------------------------------------
# 3. Upgraded streetlights overlay at all existing light positions
# -----------------------------------------------------------------------------
positions=[]
for line in (ROOT/'Assets/Turku/Data/streetlights.csv').read_text().splitlines():
    line=line.strip()
    if not line or line.startswith('#'): continue
    try:
        x,y,z=map(float,line.split(',')[:3]); positions.append((x,y,z))
    except Exception:
        pass
lamps=Mesh(); lamp_count=0; major_count=0
for x,yhead,z in positions:
    q=np.array([x,z]); base_y=yhead-5.32
    pt=Point(float(x),float(z))
    rf, rw = nearest_road(pt, 18)
    typ = rf['tags'].get('highway') if rf else ''
    major = typ in {'trunk','trunk_link','secondary','tertiary'}
    if major:
        major_count += 1
        # orient arm over the road center
        ll=min(lines(rf['g']), key=lambda l: l.distance(pt))
        d=ll.project(pt); a=np.array(ll.interpolate(max(0,d-.8)).coords[0]); b=np.array(ll.interpolate(min(ll.length,d+.8)).coords[0])
        u=b-a
        if np.linalg.norm(u)<.01: u=np.array([1.,0.])
        u/=np.linalg.norm(u); v=np.array([-u[1],u[0]])
        road_center=np.array(ll.interpolate(d).coords[0])
        if np.dot(road_center-q, v) < 0: v=-v
        h=6.9; arm=2.2
        cylinder(lamps,x,base_y,z,.085,h,col('596062',19),8)
        # angled outreach + head
        a0=q; a1=q+v*arm
        line_prism(lamps,a0,a1,.035,base_y+h-.12,base_y+h,col('687072',19))
        # slim head with warm underside
        head_center=(a1+v*.18)
        boxmesh(lamps,(head_center[0],base_y+h-.03,head_center[1]),(.62,.12,.18),col('62696b',19))
        boxmesh(lamps,(head_center[0],base_y+h-.10,head_center[1]),(.44,.04,.14),col('ffca78',27))
    else:
        h=5.4
        cylinder(lamps,x,base_y,z,.075,h,col('51595b',19),7)
        # short side arm for park/path lamps
        if rf:
            ll=min(lines(rf['g']), key=lambda l: l.distance(pt))
            d=ll.project(pt); a=np.array(ll.interpolate(max(0,d-.8)).coords[0]); b=np.array(ll.interpolate(min(ll.length,d+.8)).coords[0])
            u=b-a
            if np.linalg.norm(u)<.01: u=np.array([1.,0.])
            u/=np.linalg.norm(u); v=np.array([-u[1],u[0]])
        else:
            u=np.array([1.,0.]); v=np.array([0.,1.])
        a0=q; a1=q+v*.55
        line_prism(lamps,a0,a1,.03,base_y+h-.10,base_y+h-.02,col('677072',19))
        boxmesh(lamps,(a1[0],base_y+h-.05,a1[1]),(.34,.11,.17),col('666c6e',19))
        boxmesh(lamps,(a1[0],base_y+h-.11,a1[1]),(.22,.04,.12),col('ffd286',27))
    lamp_count+=1
emit(lamps,'Upgraded_streetlights_v3',False)

# -----------------------------------------------------------------------------
# 4. Better Vegas / Marilyn corner
# -----------------------------------------------------------------------------
club=Mesh(); club_ok=False
centrum=byid.get('way/90088627')
if centrum:
    poly=max(polygons(centrum['g']),key=lambda p:p.area)
    base=max(height(x,z) for x,z in segmentize(poly.exterior,8).coords)
    pts=list(poly.exterior.coords)[:-1]
    target=np.array([-21.53,625.28])
    corner_idx=min(range(len(pts)), key=lambda i: np.linalg.norm(np.array(pts[i])-target))
    corner=np.array(pts[corner_idx]); prev=np.array(pts[corner_idx-1]); nxt=np.array(pts[(corner_idx+1)%len(pts)])
    u1=prev-corner; u2=nxt-corner
    L1=np.linalg.norm(u1); L2=np.linalg.norm(u2)
    if L1>1 and L2>1:
        u1/=L1; u2/=L2
        cent=np.array(poly.centroid.coords[0]); bis=cent-corner
        if np.linalg.norm(bis)<.1: bis=(u1+u2)
        bis/=np.linalg.norm(bis)
        faces=[(u1,min(23,L1), '#202426'), (u2,min(20,L2), '#202426')]
        for idx,(u,L,_) in enumerate(faces):
            n=bis
            a=corner+u*.4+n*.12; b=corner+u*L+n*.12
            # continuous club frontage band
            doublequad(club,(a[0],base+.03,a[1]),(a[0],base+4.35,a[1]),(b[0],base+4.35,b[1]),(b[0],base+.03,b[1]),col('202426',19))
            doublequad(club,(a[0],base+1.0,a[1]),(a[0],base+3.0,a[1]),(b[0],base+3.0,b[1]),(b[0],base+1.0,b[1]),col('2e4048',21))
            # stronger upper fascia and canopy strip
            doublequad(club,(a[0],base+3.25,a[1]),(a[0],base+3.95,a[1]),(b[0],base+3.95,b[1]),(b[0],base+3.25,b[1]),col('2a2f31',19))
            can=Polygon([a+u*1.6,b-u*1.6,b-u*1.6+n*1.05,a+u*1.6+n*1.05]).intersection(poly.buffer(.4))
            if not can.is_empty:
                slab(club,can,base+3.06,base+3.18,col('585f61',19))
            # doorway groups + neon signage
            for shift, tint in [(.26,'c73f7c'), (.62,'6b58b6'), (.82,'d35d91')]:
                cc=a*(1-shift)+b*shift
                left=cc-u*1.45; right=cc+u*1.45
                doublequad(club,(left[0],base+.08,left[1]),(left[0],base+2.9,left[1]),(right[0],base+2.9,right[1]),(right[0],base+.08,right[1]),col('15181a',23))
                doublequad(club,(left[0],base+3.28,left[1]),(left[0],base+3.76,left[1]),(right[0],base+3.76,right[1]),(right[0],base+3.28,right[1]),col(tint,27))
            # vertical sign near the corner
            if idx==0:
                cc=corner+u*4.8+n*.22
                boxmesh(club,(cc[0],base+5.3,cc[1]),(.65,3.8,.22),col('d24a84',27))
            else:
                cc=corner+u*3.8+n*.22
                boxmesh(club,(cc[0],base+5.0,cc[1]),(.55,3.2,.22),col('6e5ab5',27))
        club_ok=True
if club_ok:
    emit(club,'Centrum_nightclub_corner_v3',False)

# -----------------------------------------------------------------------------
# 5. Better station building + platforms
# -----------------------------------------------------------------------------
station=Mesh(); station_ok=False
st=byid.get('way/81894007')
if st:
    poly=max(polygons(st['g']),key=lambda p:p.area)
    base=max(height(x,z) for x,z in segmentize(poly.exterior,8).coords)
    body=poly.buffer(-.28)
    if not body.is_empty:
        # beige brick body
        sides(station,body,base+.03,base+7.3,col('c9ba94',5)); surface(station,body,base+7.3,col('6d6353',19))
        # largest edge for main glass facade
        ring=list(body.exterior.coords)
        longest=None
        for a0,b0 in zip(ring,ring[1:]):
            a=np.array(a0); b=np.array(b0); L=np.linalg.norm(b-a)
            if longest is None or L>longest[0]: longest=(L,a,b)
        if longest:
            _, a, b = longest
            u=b-a; L=np.linalg.norm(u)
            if L>1:
                u/=L; mid=(a+b)/2
                cent=np.array(body.centroid.coords[0]); n=cent-mid
                if np.linalg.norm(n)<.1: n=np.array([-u[1],u[0]])
                n/=np.linalg.norm(n)
                # recessed glass wall
                fa=a+u*1.8+n*.04; fb=b-u*1.8+n*.04
                doublequad(station,(fa[0],base+1.0,fa[1]),(fa[0],base+6.2,fa[1]),(fb[0],base+6.2,fb[1]),(fb[0],base+1.0,fb[1]),col('8fa2aa',21))
                # entry portal + canopy
                cc=(fa+fb)/2
                left=cc-u*3.0; right=cc+u*3.0
                doublequad(station,(left[0],base+.15,left[1]),(left[0],base+3.0,left[1]),(right[0],base+3.0,right[1]),(right[0],base+.15,right[1]),col('7d4d3e',23))
                can=Polygon([left-u*.3,right+u*.3,right+u*.3+n*1.55,left-u*.3+n*1.55]).intersection(poly.buffer(.7))
                if not can.is_empty:
                    slab(station,can,base+3.06,base+3.24,col('6e4035',19))
                # stairs and forecourt landing
                fore=Polygon([left-u*1.2+n*1.7,right+u*1.2+n*1.7,right+u*1.2+n*4.9,left-u*1.2+n*4.9]).intersection(boundary)
                if not fore.is_empty:
                    slab(station,fore,base+.02,base+.30,col('cdc5b6',5))
                # clock
                clock_center = cc + n*.06
                disk = Point(float(clock_center[0]), float(clock_center[1])).buffer(.72, resolution=28)
                slab(station,disk,base+5.05,base+5.16,col('f7f8f5',5))
                inner = Point(float(clock_center[0]), float(clock_center[1])).buffer(.53, resolution=24)
                slab(station,inner,base+5.17,base+5.20,col('1c1d1d',24))
                station_ok=True
    # platform canopies next to station along rail direction
    track_lines=[]
    for raw in data['features']:
        p=raw['properties']; tags=dict(p['tags'])
        if tags.get('railway')=='rail' and shape(raw['geometry']).distance(poly)<90:
            g=shape(raw['geometry'])
            for ll in lines(g): track_lines.append(ll)
    if track_lines:
        cent=np.array(poly.centroid.coords[0])
        ll=min(track_lines,key=lambda l:l.distance(Point(*cent)))
        d=ll.project(Point(*cent))
        a=np.array(ll.interpolate(max(0,d-4)).coords[0]); b=np.array(ll.interpolate(min(ll.length,d+4)).coords[0])
        u=b-a
        if np.linalg.norm(u)>.1:
            u/=np.linalg.norm(u); v=np.array([-u[1],u[0]])
            for off in (-7.5, 7.5):
                c=cent+v*off-u*8
                roof=rotated_box(c,u,v,26,1.85)
                slab(station,roof,base+2.95,base+3.12,col('d5d8da',5))
                # supports
                for along in (-22,-11,0,11,22):
                    pp=c+u*along
                    cylinder(station,pp[0],base+.05,pp[1],.07,2.92,col('6d7275',19),7)
if station_ok:
    emit(station,'Kupittaa_station_v3',False)

# -----------------------------------------------------------------------------
# Merge into scene, disable superseded objects, patch lighting
# -----------------------------------------------------------------------------
fragment='Assets/Turku/Scenes/_Repair033Fragment.unity'; patch.save(fragment)
fragment_path=ROOT/fragment; frag=fragment_path.read_text(); start=frag.index('--- !u!1 &'); end=frag.index('--- !u!1660057539')
objdocs=frag[start:end]; root_transform=root['transform']
fragment_path.unlink(missing_ok=True); Path(str(fragment_path)+'.meta').unlink(missing_ok=True)

replace_names={
    'Aura_river_boats_v2','Kupittaa_skating_loop_v2','Major_road_streetlights',
    'Centrum_nightclub_corner_v2','Kupittaa_station_landmark'
}
def deactivate(match):
    block=match.group(0); m=re.search(r'^  m_Name: (.+)$',block,re.M)
    if not m:return block
    raw=m.group(1).strip()
    try:name=json.loads(raw)
    except Exception:name=raw.strip('"')
    if name in replace_names:
        block=block.replace('  m_IsActive: 1','  m_IsActive: 0',1)
    return block
base_text=re.sub(r'^--- !u!1 &\d+\nGameObject:\n.*?(?=^--- !u!|\Z)',deactivate,base_text,flags=re.M|re.S)
root_header='--- !u!1660057539 &9223372036854775807\nSceneRoots:'
pos=base_text.index(root_header)
base_text=base_text[:pos]+objdocs+base_text[pos:]
needle='SceneRoots:\n  m_ObjectHideFlags: 0\n  m_Roots:\n'
base_text=base_text.replace(needle,needle+f'  - {{fileID: {root_transform}}}\n',1)
base_text=base_text.replace('maximumStreetLights: 32','maximumStreetLights: 48')
base_text=base_text.replace('lampRange: 24','lampRange: 30')
SCENE.write_text(base_text)

lighting=ROOT/'Assets/Turku/Scripts/TurkuLighting.cs'
text=lighting.read_text()
text=text.replace('maximumStreetLights = Mathf.Clamp(maximumStreetLights,1,32);','maximumStreetLights = Mathf.Clamp(maximumStreetLights,1,48);')
text=text.replace('lamp.intensity=10.5f*night*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(85,145,Mathf.Sqrt(distance))));','lamp.intensity=16f*night*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(95,165,Mathf.Sqrt(distance))));')
lighting.write_text(text)

vd=ROOT/'Tools/validate_details.py'
vd_text=vd.read_text()
vd_text=vd_text.replace("check(any(f'maximumStreetLights: {n}' in scene for n in (24,32)),'Unbounded/missing streetlight pool')","check(any(f'maximumStreetLights: {n}' in scene for n in (24,32,48)),'Unbounded/missing streetlight pool')")
vd_text=vd_text.replace("checks['maximum_realtime_streetlights']=32 if 'maximumStreetLights: 32' in scene else 24","checks['maximum_realtime_streetlights']=48 if 'maximumStreetLights: 48' in scene else (32 if 'maximumStreetLights: 32' in scene else 24)")
vd.write_text(vd_text)

record={
    'version':'0.3.3-targeted-repairs',
    'river_boats':boat_count,
    'ice_rink':ice_count,
    'upgraded_streetlights':lamp_count,
    'major_style_streetlights':major_count,
    'assets':records,
    'replaced_parent_objects':sorted(replace_names)
}
out=ROOT/'Assets/Turku/Data/targeted-repairs-033.json'
out.write_text(json.dumps(record,ensure_ascii=False,indent=2)); meta('Assets/Turku/Data/targeted-repairs-033.json','TextScriptImporter')
finish()
print(json.dumps(record,ensure_ascii=False,indent=2))
