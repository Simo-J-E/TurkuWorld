"""Build all native meshes and the ready-to-open Unity scene from the bundled clipped database.
Run: python Tools/build_world.py. Existing edited outputs are preserved with .regenerated proposals.
"""
import json,math,re,hashlib
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
import mapbox_earcut
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from shapely.geometry import shape,Point,Polygon,LineString,box
from shapely.ops import unary_union,split
from shapely import contains_xy,segmentize,make_valid
from shapely.strtree import STRtree
from unity_serialization import ROOT,Mesh,Scene,write,meta,guid,ref,vec,finish

data=json.loads((ROOT/'Assets/Turku/Data/map.geojson').read_text())
reg=json.loads((ROOT/'Assets/Turku/Data/registration.json').read_text())
elev=json.loads((ROOT/'Assets/Turku/Data/elevation.json').read_text())
XMIN=reg.get('x_min_m',0);W=reg.get('x_max_m',reg['width_m']);D=reg['depth_m'];boundary=box(XMIN,0,W,D);CHUNK=128
features=[];bykind=defaultdict(list)
for f in data['features']:
    f={'id':f['properties']['id'],'tags':f['properties']['tags'],'kind':f['properties']['kind'],'g':shape(f['geometry'])}
    features.append(f);bykind[f['kind']].append(f)
river=unary_union([f['g'] for f in bykind['water'] if f['tags'].get('water')=='river'])
park=unary_union([f['g'] for f in bykind['parks'] if f['tags'].get('leisure')!='swimming_pool'])
water=unary_union([f['g'] for f in bykind['water']])
heights=np.array(elev['heights']).reshape(elev['nz'],elev['nx'])
smoothed=gaussian_filter(heights,.6)
heightSampler=RegularGridInterpolator((np.linspace(0,D,elev['nz']),np.array(elev.get('x_coordinates_m',np.linspace(XMIN,W,elev['nx'])))),smoothed,bounds_error=False,fill_value=None)
def elevation_height(x,z):
    return max(2.8,float(heightSampler((np.clip(z,0,D),np.clip(x,XMIN,W)))))
from ground_surface import GroundSurface,close_surface_edges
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
def surface(mesh,g,h,col,spacing=0):
    for poly in polygons(g):
        if poly.area<.025:continue
        if spacing:poly=segmentize(poly,spacing)
        rings=[np.array(poly.exterior.coords)[:-1]]+[np.array(i.coords)[:-1] for i in poly.interiors]
        if any(len(r)<3 for r in rings):continue
        pts=np.concatenate(rings).astype(np.float64)
        ends=np.cumsum([len(r) for r in rings]).astype(np.uint32)
        ids=mapbox_earcut.triangulate_float64(pts,ends).reshape(-1,3)
        verts=[(float(p[0]),float(h(*p) if callable(h) else h),float(p[1])) for p in pts]
        for a,b,c in ids:
            va,vb,vc=verts[a],verts[b],verts[c]
            if np.cross(np.subtract(vb,va),np.subtract(vc,va))[1]<0:vb,vc=vc,vb
            mesh.tri(va,vb,vc,col)
def sides(mesh,g,bottom,top,col):
    from shapely.geometry.polygon import orient
    for poly in polygons(g):
        poly=orient(poly,sign=1)
        for ring in [poly.exterior,*poly.interiors]:
            pts=list(ring.coords)
            for a,b in zip(pts,pts[1:]):
                h0=bottom(*a) if callable(bottom) else bottom;h1=bottom(*b) if callable(bottom) else bottom
                t0=top(*a) if callable(top) else top;t1=top(*b) if callable(top) else top
                length=math.dist(a,b)
                # CCW footprint, outward wall normals.
                mesh.quad((a[0],h0,a[1]),(a[0],t0,a[1]),(b[0],t1,b[1]),(b[0],h1,b[1]),col,[(0,0),(0,t0-h0),(length,t1-h1),(length,0)])
def boxmesh(mesh,center,size,col):
    x,y,z=center;w,h,d=size;g=box(x-w/2,z-d/2,x+w/2,z+d/2)
    sides(mesh,g,y-h/2,y+h/2,col);surface(mesh,g,y+h/2,col)
def cylinder(mesh,x,y,z,r,h,col,n=6):
    ps=[(x+math.cos(i*math.tau/n)*r,z+math.sin(i*math.tau/n)*r) for i in range(n)]
    p=Polygon(ps);sides(mesh,p,y,y+h,col);surface(mesh,p,y+h,col)
def idname(f):return f['id'].replace('/','_')
scene=Scene();world=scene.go('TURKU - original map + 200m west - metres')
categories={k:scene.go(k,world) for k in ['Terrain','Buildings','Streets','Bridges','Water','Vegetation','Props','Boundary','ManualEdits']}
groups={};stats=Counter();inventory=[];chunkmeshes={}
def chunk_parent(category,x,z):
    key=(category,int(x//CHUNK),int(z//CHUNK))
    if key not in groups:groups[key]=scene.go(f'Chunk_{key[1]:02}_{key[2]:02}',categories[category])
    return groups[key]
def batched(category,x,z):
    key=(category,int(x//CHUNK),int(z//CHUNK))
    if key not in chunkmeshes:chunkmeshes[key]=Mesh()
    return chunkmeshes[key]
from surface_style import texture_material_properties,texture_mean_properties
shaderpath='Assets/Turku/Materials/TurkuSurface.shader';meta(shaderpath,'ShaderImporter')
matpath='Assets/Turku/Materials/TurkuShared.mat';matguid=guid(matpath)
write(matpath,f'''%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!21 &2100000
Material:
  serializedVersion: 8
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: TurkuShared
  m_Shader: {ref(guid(shaderpath),4800000)}
  m_Parent: {{fileID: 0}}
  m_ModifiedSerializedProperties: 0
  m_ValidKeywords: []
  m_InvalidKeywords: []
  m_LightmapFlags: 4
  m_EnableInstancingVariants: 1
  m_DoubleSidedGI: 0
  m_CustomRenderQueue: -1
  stringTagMap: {{}}
  disabledShaderPasses: []
  m_LockedProperties: 
  m_SavedProperties:
    serializedVersion: 3
{texture_material_properties()}
    m_Ints: []
    m_Floats:
    - _WindowDistance: 220
    - _DetailStrength: 0.7
    m_Colors:
    - _BaseColor: {{r: 1, g: 1, b: 1, a: 1}}
    - _WindowColor: {{r: 0.15, g: 0.23, b: 0.27, a: 1}}
{texture_mean_properties()}
  m_BuildTextureStacks: []
''');meta(matpath,'NativeFormatImporter',2100000)
def save_mesh(mesh,name,parent,collider=True,pos=(0,0,0),shadow=True,path=None):
    path=path or f'Assets/Turku/Meshes/{name}.asset'
    record=mesh.save(path,name,pos)
    if not record:return None
    go=scene.go(name,parent,pos=pos)
    rend=scene.renderer(go,record['guid'],matguid,collider,shadow)
    stats['triangles']+=record['triangles'];stats['vertices']+=record['vertices'];stats['mesh_assets']+=1
    if collider:stats['mesh_colliders']+=1
    inventory.append({'path':path,**record,'collision':collider})
    return go,rend,record

print('Building terrain collision...',flush=True)
terrain_colliders={}
# Terrain, roads and paving share an identical 8m triangulation and exact river cut.
for cx in range(math.floor(XMIN/CHUNK),math.ceil(W/CHUNK)):
 for cz in range(math.ceil(D/CHUNK)):
    x0=max(XMIN,cx*CHUNK);z0=cz*CHUNK;x1=min((cx+1)*CHUNK,W);z1=min(z0+CHUNK,D)
    cell=box(x0,z0,x1,z1);land=cell.difference(water);m=Mesh()
    ground.surface(m,land.intersection(park),color('71845b'),surface)
    ground.surface(m,land.difference(park),color('b1b0a1'),surface)
    # River bed is separate; no shoreline triangle stretches from land to the bed.
    surface(m,cell.intersection(river),-3.2,color('817c67'))
    terrain_colliders[cx,cz]=m.save(f'Assets/Turku/Meshes/Collision_Terrain_{cx:02}_{cz:02}.asset',f'Collision_Terrain_{cx:02}_{cz:02}')

print('Building bridges and river...',flush=True)
bridge_defs=[];bridge_tests=[];bridge_masks=[]
for f in bykind['bridge_areas']:
 for p in polygons(f['g']):
    if p.area<8:continue
    rect=np.array(p.minimum_rotated_rectangle.exterior.coords)[:4];lengths=[np.linalg.norm(rect[(i+1)%4]-rect[i]) for i in range(4)]
    short=int(np.argmin(lengths));a=(rect[short]+rect[(short+1)%4])/2;b=(rect[(short+2)%4]+rect[(short+3)%4])/2
    axis=b-a;length=np.linalg.norm(axis);unit=axis/length
    # Find road-bearing long direction from the bridge footprint.
    overwater=p.intersects(river)
    ha=max(4.0 if overwater else 3,height(*(a-unit*7)))+.15
    hb=max(4.0 if overwater else 3,height(*(b+unit*7)))+.15
    arch=1.0 if overwater else 1.5
    def deck(x,z,a=a,axis=axis,L=length,ha=ha,hb=hb,arch=arch):
        t=float(np.clip(np.dot(np.array([x,z])-a,axis)/(L*L),0,1));return ha+(hb-ha)*t+arch*math.sin(math.pi*t)
    fdef={'polygon':p,'a':a,'b':b,'unit':unit,'length':length,'deck':deck,'id':f['id'],'name':f['tags'].get('name',idname(f)),'overwater':overwater}
    bridge_defs.append(fdef);bridge_masks.append(p)
    deck_colour='697278' if f['id'] in ['way/526219736','way/529165089','way/526095387','way/530667438'] else 'bbb6a5'
    m=Mesh();surface(m,p,deck,color(deck_colour),spacing=2);sides(m,segmentize(p,2),lambda x,z:deck(x,z)-.8,deck,color('85867c'))
    colmesh=Mesh();colmesh.append(m)
    # Continuous invisible railing collision, with visible posts and two narrow rails.
    for ring in [p.exterior,*p.interiors]:
      ps=list(ring.coords)
      for aa,bb in zip(ps,ps[1:]):
        v=np.array(bb)-aa;seglen=np.linalg.norm(v)
        if seglen<.2 or abs(np.dot(v/seglen,unit))<.65:continue
        line=LineString([aa,bb]);rail=line.buffer(.055,cap_style=2).intersection(boundary)
        sides(m,rail,lambda x,z:deck(x,z)+1.03,lambda x,z:deck(x,z)+1.12,color('46535a'));surface(m,rail,lambda x,z:deck(x,z)+1.12,color('46535a'))
        sides(m,rail,lambda x,z:deck(x,z)+.54,lambda x,z:deck(x,z)+.61,color('46535a'))
        sides(colmesh,line.buffer(.12,cap_style=2).intersection(boundary),deck,lambda x,z:deck(x,z)+1.15,color('46535a'))
        for dist in np.linspace(0,seglen,max(2,int(seglen/3)+1)):
            q=line.interpolate(float(dist))
            if XMIN+.07 <= q.x <= W-.07 and .07 <= q.y <= D-.07:
                cylinder(m,q.x,deck(q.x,q.y),q.y,.065,1.12,color('46535a'))
    result=save_mesh(m,'Bridge_'+idname(f),categories['Bridges'],collider=False)
    if result:
        cg=colmesh.save(f'Assets/Turku/Meshes/Collision_Bridge_{idname(f)}.asset','BridgeCollision');scene.mesh_collider(result[0],cg['guid']);stats['bridge_count']+=1
    # Modest approach slabs join the deck to the surrounding ground; widths follow the source deck.
    halfwidth=max(1.5,min(12,p.area/length/2));normal=np.array([-unit[1],unit[0]])
    for end,direction,hend in [(a,-unit,ha),(b,unit,hb)]:
        outer=end+direction*12;approach=Polygon([end-normal*halfwidth,end+normal*halfwidth,outer+normal*halfwidth,outer-normal*halfwidth]).intersection(boundary)
        if approach.is_empty:continue
        bridge_masks.append(approach)
        def ramp(x,z,end=end,direction=direction,hend=hend):
            t=float(np.clip(np.dot(np.array([x,z])-end,direction)/12,0,1));return max(hend*(1-t)+(height(x,z)+.045)*t,height(x,z)+.045)
        rm=Mesh();ground.surface(rm,approach,color('697278'),surface,height_override=ramp)
        save_mesh(rm,f'Approach_{idname(f)}_{len(bridge_tests)}',categories['Bridges'])
        bridge_tests.append({'bridge':fdef['name'],'position':[float(end[0]),hend,float(end[1])],'outer':[float(outer[0]),ramp(*outer),float(outer[1])],'approach_width':halfwidth*2,'slope':abs(hend-ramp(*outer))/12})
for f in bykind['water']:
    m=Mesh();g=f['g'];isriver=f['tags'].get('water')=='river'
    level=.35 if isriver else height(g.centroid.x,g.centroid.y)+.07
    surface(m,g,level,color('4c828b'));save_mesh(m,'Water_'+idname(f),categories['Water'],collider=False,shadow=False)

print('Building streets, stairs and paths...',flush=True)
roads=[];passages=[];roadpolys=[]
widths={'trunk':13,'trunk_link':6,'secondary':9,'tertiary':8,'residential':6.7,'unclassified':6,'service':3.4,'living_street':4.5,'pedestrian':5,'footway':1.9,'cycleway':3,'path':1.6,'steps':1.8}
for f in bykind['roads']:
    t=f['tags'];typ=t.get('highway')
    if typ not in widths or t.get('indoor')=='yes' or 'level' in t and t.get('tunnel')!='building_passage':continue
    if t.get('tunnel')=='yes' and t.get('layer')=='-1':continue
    width=number(t,'width',widths[typ]);width=float(np.clip(width,.9,24))
    g=f['g'];roadpoly=g.buffer(width/2,cap_style=1,join_style=2).intersection(boundary)
    if t.get('tunnel')=='building_passage':passages.append(roadpoly.buffer(.35))
    roads.append((f,width,roadpoly));roadpolys.append(roadpoly)
roadunion=unary_union(roadpolys);passage_union=unary_union(passages)
# Union overlapping segments and subtract higher-priority surfaces. One skin per point.
road_classes=defaultdict(list)
for f,width,poly in roads:
    typ=f['tags']['highway'];surf=f['tags'].get('surface','')
    cls='paving' if surf in ['sett','cobblestone','paving_stones','unhewn_cobblestone'] else 'gravel' if surf in ['gravel','fine_gravel','ground','dirt','compacted'] or typ=='path' else 'paving' if typ in ['footway','pedestrian','steps'] else 'asphalt'
    road_classes[cls].append(poly);stats['road_segments']+=1
    if typ=='steps':stats['step_routes']+=1
bridge_mask=unary_union(bridge_masks)
exclusion=water.union(bridge_mask)
# Inferred sidewalks only along vehicular routes; OSM widths and paving take priority.
vehicular=unary_union([poly for f,width,poly in roads if f['tags']['highway'] in ['trunk','secondary','tertiary','residential','unclassified','living_street']])
paved_areas=unary_union([f['g'] for f in bykind['paving']]+[vehicular.buffer(1.25).difference(roadunion)])
road_layers=[];occupied=exclusion
for cls,tint in [('asphalt','697278'),('paving','a9a79a'),('gravel','c1b698')]:
    g=unary_union(road_classes[cls]).difference(occupied)
    road_layers.append((cls,g,color(tint)));occupied=occupied.union(g)
road_layers.append(('squares_sidewalks',paved_areas.difference(occupied),color('bbb6a5')))
for cx in range(math.floor(XMIN/CHUNK),math.ceil(W/CHUNK)):
 for cz in range(math.ceil(D/CHUNK)):
    cell=box(max(XMIN,cx*CHUNK),cz*CHUNK,min(W,(cx+1)*CHUNK),min(D,(cz+1)*CHUNK))
    m=batched('Streets',max(XMIN,cx*CHUNK),cz*CHUNK)
    for cls,g,tint in road_layers:
        piece=g.intersection(cell)
        ground.surface(m,piece,tint,surface,lift=.045)
# Save the exact drivable/walkable surface masks for reproducible geometric validation.
from shapely.geometry import mapping
write('Assets/Turku/Data/road-surfaces.geojson',json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','properties':{'class':cls,'ground_clearance_m':.045},'geometry':mapping(g)} for cls,g,tint in road_layers]},separators=(',',':')))
meta('Assets/Turku/Data/road-surfaces.geojson','DefaultImporter')

print('Building visible ground with road cut-outs...',flush=True)
# The supporting collision surface stays continuous. Visible ground is removed below
# paved skins and bridge approaches, eliminating distant depth-buffer flicker too.
walk_mask=unary_union([g for cls,g,tint in road_layers]+[bridge_mask]+[f['g'].difference(roadunion) for f in bykind['parks'] if f['tags'].get('leisure') in ['pitch','swimming_pool']])
for (cx,cz),collision in terrain_colliders.items():
    x0=max(XMIN,cx*CHUNK);z0=cz*CHUNK;x1=min(W,(cx+1)*CHUNK);z1=min(D,(cz+1)*CHUNK)
    land=box(x0,z0,x1,z1).difference(water).difference(walk_mask);m=Mesh()
    ground.surface(m,land.intersection(park),color('71845b'),surface)
    ground.surface(m,land.difference(park),color('b1b0a1'),surface)
    result=save_mesh(m,f'Terrain_{cx:02}_{cz:02}',chunk_parent('Terrain',x0,z0),collider=False,shadow=False)
    go=result[0] if result else scene.go(f'Terrain_{cx:02}_{cz:02}',chunk_parent('Terrain',x0,z0))
    scene.mesh_collider(go,collision['guid']);stats['mesh_colliders']+=1

print('Building exterior shells and preserving passages...',flush=True)
from facade_geometry import placements,mesh_from_records
parents=[f for f in bykind['buildings'] if 'building:part' not in f['tags']]
parent_tree=STRtree([f['g'] for f in parents]);base_cache={}
parts_union=unary_union([f['g'] for f in bykind['buildings'] if 'building:part' in f['tags']])
building_polys=[];building_records=[];facade_records={};specs=[]
palette=['ded8c4','cfb995','c6c5b9','bd8770','d8c89e','e4ddcb','b7c4c3','b4a79a']
for f in bykind['buildings']:
    t=dict(f['tags']);g=f['g'];parent=f
    if t.get('building')=='miniature':continue
    if 'building:part' in t:
        possible=[parents[i] for i in parent_tree.query(g,predicate='intersects') if parents[i]['g'].intersection(g).area>g.area*.85]
        if possible:parent=min(possible,key=lambda p:p['g'].area)
    elif g.intersects(parts_union):g=g.difference(parts_union)
    if g.is_empty or g.area<2:continue
    g=make_valid(g).simplify(.08,preserve_topology=True)
    if parent['id'] not in base_cache:
        samples=[height(x,z) for p in polygons(parent['g']) for x,z in segmentize(p.exterior,8).coords]
        base_cache[parent['id']]=(float(np.percentile(samples,80)),float(min(samples)))
    base,minimum=base_cache[parent['id']]
    kind=t.get('building',parent['tags'].get('building','yes'))
    levels=number(t,'building:levels',1 if g.area<140 or kind in ['house','shed','garages','garage','roof','carport'] else 4)
    roofshape=t.get('roof:shape','gabled' if levels<4 and g.area<600 else 'flat')
    rect=np.array(g.minimum_rotated_rectangle.exterior.coords)[:4];edges=np.roll(rect,-1,axis=0)-rect
    lengths=np.linalg.norm(edges,axis=1);axis=edges[int(np.argmax(lengths))]/max(lengths)
    if t.get('roof:orientation')=='across':axis=np.array([-axis[1],axis[0]])
    perp=np.array([-axis[1],axis[0]])
    if 'roof:direction' in t:
        compass={'N':0,'NE':45,'E':90,'SE':135,'S':180,'SW':225,'W':270,'NW':315}
        direction=number(t,'roof:direction',compass.get(t['roof:direction'],0));angle=math.radians(direction)
        perp=np.array([math.sin(angle),math.cos(angle)])@np.array(reg['rotation']).T
        axis=np.array([perp[1],-perp[0]])
    coords=np.concatenate([np.array(p.exterior.coords) for p in polygons(g)]);values=coords@perp
    vmin,vmax=values.min(),values.max();span=max(.1,vmax-vmin);mid=(vmin+vmax)/2
    rh=0 if roofshape=='flat' else number(t,'roof:height',min(3.0,span*.24))
    if 'roof:angle' in t and 'roof:height' not in t:rh=math.tan(math.radians(number(t,'roof:angle',25)))*span*(1 if roofshape=='skillion' else .5)
    minH=number(t,'min_height',number(t,'building:min_level',0)*3.05)
    if f['id']=='way/364975062':minH=55;roofshape='flat';rh=0 # upper belfry; inferred stacking datum
    if f['id']=='way/993455686':roofshape='flat';rh=0
    H=number(t,'height',max(2.8,levels*3.05+.6)+rh)
    if kind in ['roof','carport']:minH=max(2.5,minH);H=max(minH+.3,H)
    H=max(minH+.05,H);rh=min(rh,H-minH);top=base+H-rh
    low=(minimum-.6 if minH==0 else base+minH)
    specs.append(dict(f=f,t=t,g=g,parent=parent,base=base,minimum=minimum,levels=levels,roofshape=roofshape,rh=rh,minH=minH,H=H,top=top,low=low,axis=axis,perp=perp,span=span,mid=mid))
spec_tree=STRtree([p['g'] for p in specs])
for si,sp in enumerate(specs):
    f=sp['f'];t=sp['t'];g=sp['g'];base=sp['base'];levels=sp['levels'];roofshape=sp['roofshape'];rh=sp['rh'];minH=sp['minH'];H=sp['H'];top=sp['top'];low=sp['low'];axis=sp['axis'];perp=sp['perp'];span=sp['span'];mid=sp['mid']
    seed=int(hashlib.md5(f['id'].encode()).hexdigest()[:8],16)
    col=color(palette[seed%len(palette)],1);roofcol=color(['6f7777','816c5e','9a6955','788481'][seed%4])
    m=Mesh();lod=Mesh();cut=g.intersection(passage_union)
    if not cut.is_empty and minH<3.2 and top>base+3.2:
        lower=g.difference(passage_union);sides(m,lower,low,base+3.2,col);surface(m,lower,base+3.2,col)
        sides(m,g,base+3.2,top,col)
        underside=Mesh();surface(underside,cut,base+3.2,col)
        for k in range(0,len(underside.indices),3):underside.indices[k+1],underside.indices[k+2]=underside.indices[k+2],underside.indices[k+1]
        m.append(underside);stats['building_passages']+=1
    elif top>low+.001:sides(m,g,low,top,col)
    if rh<=.001:surface(m,g,top,roofcol)
    elif roofshape in ['pyramidal','dome','onion','cone']:
        for p in polygons(g):
            center=np.array(p.representative_point().coords[0]);coords=list(p.exterior.coords)
            for aa,bb in zip(coords,coords[1:]):
                va=(aa[0],top,aa[1]);vb=(center[0],base+H,center[1]);vc=(bb[0],top,bb[1])
                if np.cross(np.subtract(vb,va),np.subtract(vc,va))[1]<0:vb,vc=vc,vb
                m.tri(va,vb,vc,roofcol)
    else:
        def roofheight(x,z,perp=perp,mid=mid,span=span,top=top,rh=rh,style=roofshape):
            v=np.dot([x,z],perp)
            factor=(1-float(np.clip((v-(mid-span/2))/span,0,1))) if style=='skillion' else max(0,1-abs(v-mid)/(span/2))
            return top+rh*factor
        for p in polygons(g):
            center=np.array(p.centroid.coords[0]);center+=perp*(mid-np.dot(center,perp))
            ridge=LineString([center-axis*500,center+axis*500])
            try:pieces=split(p,ridge) if roofshape!='skillion' else p
            except Exception:pieces=p
            surface(m,pieces,roofheight,roofcol);sides(m,p,top,roofheight,col)
    simple=g.simplify(.4,preserve_topology=True)
    if top>low+.001:sides(lod,simple,low,top,col)
    # Keep actual roof silhouette in the far mesh, but drop all facade details.
    roof_vertices=[k for k,v in enumerate(m.vertices) if v[9]<.99 or v[1]>=top-.001]
    roof_set=set(roof_vertices)
    for k in range(0,len(m.indices),3):
        ii=m.indices[k:k+3]
        if all(j in roof_set for j in ii):
            v=[m.vertices[j] for j in ii];lod.tri(v[0][:3],v[1][:3],v[2][:3],v[0][6:10])
    c=g.centroid;group=scene.go('Building_'+idname(f)+((' - '+t['name']) if 'name' in t else ''),chunk_parent('Buildings',c.x,c.y))
    name='Building_'+idname(f);res=save_mesh(m,name+'_LOD0',group,collider=True);far=save_mesh(lod,name+'_LOD1',group,collider=False,shadow=False)
    def exposed(q,y):
        if passage_union.contains(Point(*q)) and y<base+3.2:return False
        for j in spec_tree.query(Point(*q),predicate='intersects'):
            if j==si:continue
            other=specs[j]
            if other['low']-.02<=y<=other['top']+.02:return False
        return True
    records=placements(f,g,base,minH,top,levels,sp['parent']['id'],exposed,(XMIN,0,W,D))
    facade_records[f['id']]=records
    detail=save_mesh(mesh_from_records(records),'Facade_'+idname(f),group,collider=False,shadow=False)
    stats['facade_openings']+=len(records)
    if res and far:
        size=max(g.bounds[2]-g.bounds[0],g.bounds[3]-g.bounds[1],H)
        detailref=('    - renderer: {fileID: '+str(detail[1])+'}\n') if detail else ''
        scene.component(group,205,'LODGroup',f'''  serializedVersion: 2
  m_LocalReferencePoint: {vec((c.x,base+H/2,c.y))}
  m_Size: {size}
  m_FadeMode: 0
  m_AnimateCrossFading: 0
  m_LastLODIsBillboard: 0
  m_LODs:
  - screenRelativeHeight: {max(.02,min(.45,size/300)):.6f}
    fadeTransitionWidth: 0
    renderers:
    - renderer: {{fileID: {res[1]}}}
{detailref}  - screenRelativeHeight: 0.0001
    fadeTransitionWidth: 0
    renderers:
    - renderer: {{fileID: {far[1]}}}
  m_Enabled: 1
''')
    building_polys.append(g if minH<2.0 else Polygon())
    building_records.append({'id':f['id'],'parent_id':sp['parent']['id'],'base':base,'height':H,'wall_top_m':top,'roof_height_m':rh,'min_height':minH,'height_basis':'OSM height tag, includes roof' if 'height' in t else 'OSM floor count x estimated 3.05m plus estimated roof' if 'building:levels' in t else 'estimated','roof_basis':'OSM tag, simplified shape' if 'roof:shape' in t else 'estimated','roof':roofshape,'area':g.area,'facade_openings':len(records)})
    stats['building_shells']+=1
    if stats['building_shells']%250==0:print('Buildings',stats['building_shells'],flush=True)
write('Assets/Turku/Data/facade-placements.json',json.dumps({'schema':1,'units':'metres','notes':'Baked individual records. Most are estimated; reference-informed landmarks are identified. Copy a building list into facade-overrides.json to retain manual placement edits.','buildings':facade_records},separators=(',',':')))
meta('Assets/Turku/Data/facade-placements.json','TextScriptImporter')

print('Building walls, trees and street furniture...',flush=True)
building_union=unary_union(building_polys)
road_wall_exclusion=roadunion.buffer(.35)
for f in bykind['walls']:
    t=f['tags'];kind=t['barrier'];wide=.22 if kind=='fence' else .6 if kind=='hedge' else .4
    H=number(t,'height',1.1 if kind=='fence' else 1.4 if kind=='hedge' else 1.2)
    # Open mapped road and path crossings; no invented closed gates across playable routes.
    g=f['g'].difference(road_wall_exclusion)
    for l in lines(g):
        if l.length<.4:continue
        geom=l.buffer(wide/2,cap_style=2,join_style=2).intersection(boundary)
        col=color('587152' if kind=='hedge' else '737b79' if kind=='fence' else '98968a')
        m=batched('Props',l.centroid.x,l.centroid.y)
        sides(m,segmentize(geom,3),lambda x,z:height(x,z)-.1,lambda x,z:height(x,z)+H,col);surface(m,geom,lambda x,z:height(x,z)+H,col,spacing=3)
        stats['wall_sections']+=1
# Map-supported waterfront embankment, clipped before extrusion.
bankm=Mesh()
for p in polygons(river):
    for ring in [p.exterior,*p.interiors]:
        pts=list(segmentize(ring,5).coords)
        for a,b in zip(pts,pts[1:]):
            if min(a[0],b[0])<XMIN+.1 or max(a[0],b[0])>W-.1 or min(a[1],b[1])<.1 or max(a[1],b[1])>D-.1:continue
            # Keep deck approaches open across banks.
            midpoint=Point((a[0]+b[0])/2,(a[1]+b[1])/2)
            if any(d['polygon'].buffer(3).contains(midpoint) for d in bridge_defs):continue
            top=max(2.8,height(midpoint.x,midpoint.y))
            bankm.quad((a[0],-3.2,a[1]),(b[0],-3.2,b[1]),(b[0],top,b[1]),(a[0],top,a[1]),color('918f83'))
            bankm.quad((b[0],-3.2,b[1]),(a[0],-3.2,a[1]),(a[0],top,a[1]),(b[0],top,b[1]),color('918f83'))
save_mesh(bankm,'River_Embankments',categories['Water'])

from tree_geometry import tree_mesh
near=tree_mesh(True).save('Assets/Turku/Meshes/Tree_LOD0.asset','Tree_LOD0')
far=tree_mesh(False).save('Assets/Turku/Meshes/Tree_LOD1.asset','Tree_LOD1')
treecsv='# x,y,z,scale,rotation_degrees\n';treepositions=[];trunkmeshes={}
building_tree_exclusion=building_union.buffer(.5)
for f in bykind['trees']:
    x,z=f['g'].x,f['g'].y;seed=int(hashlib.md5(f['id'].encode()).hexdigest()[:8],16)
    scale=number(f['tags'],'height',8.0+(seed%60)/10)/9;scale=float(np.clip(scale,.5,2.8))
    # Avoid duplicate source trees in road corridors, building interiors or beyond the visible cut.
    if building_tree_exclusion.contains(f['g']) or river.contains(f['g']):continue
    if x<XMIN+3.2*scale or x>W-3.2*scale or z<3.2*scale or z>D-3.2*scale:continue
    if roadunion.contains(f['g']):continue
    y=height(x,z);treecsv+=f'{x:.3f},{y:.3f},{z:.3f},{scale:.3f},{seed%360}\n';treepositions.append((x,y,z,scale))
    # Only trunks collide; foliage remains cheap shared instanced geometry.
    key=(int(x//CHUNK),int(z//CHUNK))
    if key not in trunkmeshes:trunkmeshes[key]=Mesh()
    cylinder(trunkmeshes[key],x,y,z,.20*scale,2.4*scale,color('766551'),5)
stats['trees']=len(treepositions)
write('Assets/Turku/Data/trees.csv',treecsv);meta('Assets/Turku/Data/trees.csv','TextScriptImporter')
tg=scene.go('Instanced trees - edit Data trees.csv',categories['Vegetation'])
scene.mono(tg,'Assets/Turku/Scripts/TreeInstances.cs',f'''  instances: {ref(guid('Assets/Turku/Data/trees.csv'),4900000)}
  nearMesh: {ref(near['guid'])}
  farMesh: {ref(far['guid'])}
  material: {ref(matguid,2100000)}
  farDistance: 220
  cullDistance: 900
''')
for (cx,cz),m in trunkmeshes.items():
    rec=m.save(f'Assets/Turku/Meshes/TreeTrunks_{cx}_{cz}.asset','TreeTrunkCollision')
    go=scene.go(f'TrunkCollision_{cx}_{cz}',chunk_parent('Vegetation',cx*CHUNK,cz*CHUNK));scene.mesh_collider(go,rec['guid'])
for f in bykind['lamps']:
    x,z=f['g'].x,f['g'].y
    if x<XMIN+.5 or x>W-.5 or z<.5 or z>D-.5 or building_union.contains(f['g']) or river.contains(f['g']):continue
    y=height(x,z);m=batched('Props',x,z);cylinder(m,x,y,z,.09,5.4,color('4f5958'));boxmesh(m,(x,y+5.4,z),(.48,.2,.48),color('dbd8bd'));stats['streetlights']+=1
for f in bykind['parks']:
    t=f['tags']
    if t.get('leisure') in ['pitch','swimming_pool']:
        tint=color('748f5b' if t.get('leisure')=='pitch' else '548f9b')
        ground.surface(batched('Props',f['g'].centroid.x,f['g'].centroid.y),f['g'].difference(roadunion),tint,surface,lift=.02)

print('Saving chunk geometry and player scene...',flush=True)
for (cat,cx,cz),m in chunkmeshes.items():
    if cat=='Streets':close_surface_edges(m)
    save_mesh(m,f'{cat}_{cx:02}_{cz:02}',chunk_parent(cat,cx*CHUNK,cz*CHUNK),shadow=cat!='Streets')
# Invisible collision edge lies wholly inside the screenshot rectangle.
for name,pos,size in [('West',(XMIN+.25,80,D/2),(.5,180,D)),('East',(W-.25,80,D/2),(.5,180,D)),('South',((W+XMIN)/2,80,.25),(W-XMIN,180,.5)),('North',((W+XMIN)/2,80,D-.25),(W-XMIN,180,.5))]:
    go=scene.go('Map edge '+name,categories['Boundary'],pos=pos);scene.box(go,size)
# Start on a mapped riverside walking route, away from trees and buildings.
candidates=[]
for f,width,poly in roads:
    if f['tags']['highway'] not in ['footway','pedestrian','cycleway'] or f['tags'].get('bridge'):continue
    for l in lines(f['g']):
        p=l.interpolate(.5,normalized=True)
        if river.distance(p)<45 and 200<p.x<W-100 and 100<p.y<D-100 and not building_union.buffer(2).contains(p):
            if all(math.hypot(p.x-x,p.y-z)>1.5 for x,y,z,s in treepositions):candidates.append(p)
target=Point(480,540);spawn=min(candidates,key=lambda p:p.distance(target))
spawnpos=(spawn.x,height(spawn.x,spawn.y)+.6,spawn.y)
player=scene.go('Player - WASD Space Shift F M',pos=spawnpos,static=False)
scene.component(player,143,'CharacterController','''  m_Material: {fileID: 0}
  m_IsTrigger: 0
  m_Enabled: 1
  serializedVersion: 3
  m_Height: 1.8
  m_Radius: 0.3
  m_SlopeLimit: 48
  m_StepOffset: 0.32
  m_SkinWidth: 0.045
  m_MinMoveDistance: 0
  m_Center: {x: 0, y: 0.9, z: 0}
''')
eye=scene.go('Player Camera',player,pos=(0,1.67,0),static=False);eyeid=scene.camera(eye)
scene.component(eye,81,'AudioListener','  m_Enabled: 1\n')
overhead=scene.go('Overhead - aligned to screenshot',pos=((W+XMIN)/2,2200,D/2),rotation=(.70710678,0,0,.70710678),static=False)
overheadid=scene.camera(overhead,True,max(D*.53,(W-XMIN)/3.555*1.06),False)
scene.mono(player,'Assets/Turku/Scripts/ExplorerController.cs',f'''  viewCamera: {{fileID: {eyeid}}}
  overheadCamera: {{fileID: {overheadid}}}
  walkSpeed: 4.5
  sprintSpeed: 8
  flySpeed: 35
  mouseSensitivity: 2
  worldWidth: {W-XMIN}
  worldDepth: {D}
  spawnPosition: {vec(spawnpos)}
''')
sun=scene.go('Sun',rotation=(.3826834,-.3314136,.1913417,.8446232),static=False)
scene.component(sun,108,'Light','''  m_Enabled: 1
  serializedVersion: 11
  m_Type: 1
  m_Shape: 0
  m_Color: {r: 1, g: 0.956, b: 0.86, a: 1}
  m_Intensity: 1.1
  m_Range: 10
  m_SpotAngle: 30
  m_InnerSpotAngle: 21.8
  m_CookieSize: 10
  m_Shadows:
    m_Type: 2
    m_Resolution: -1
    m_CustomResolution: -1
    m_Strength: 0.75
    m_Bias: 0.05
    m_NormalBias: 0.4
    m_NearPlane: 0.2
    m_CullingMatrixOverride:
      e00: 1
      e01: 0
      e02: 0
      e03: 0
      e10: 0
      e11: 1
      e12: 0
      e13: 0
      e20: 0
      e21: 0
      e22: 1
      e23: 0
      e30: 0
      e31: 0
      e32: 0
      e33: 1
    m_UseCullingMatrixOverride: 0
  m_Cookie: {fileID: 0}
  m_DrawHalo: 0
  m_Flare: {fileID: 0}
  m_RenderMode: 0
  m_CullingMask:
    serializedVersion: 2
    m_Bits: 4294967295
  m_RenderingLayerMask: 1
  m_Lightmapping: 4
  m_LightShadowCasterMode: 0
  m_AreaSize: {x: 1, y: 1}
  m_BounceIntensity: 1
  m_ColorTemperature: 6570
  m_UseColorTemperature: 0
  m_BoundingSphereOverride: {x: 0, y: 0, z: 0, w: 0}
  m_UseBoundingSphereOverride: 0
  m_UseViewFrustumForShadowCasterCull: 1
  m_ShadowRadius: 0
  m_ShadowAngle: 0
''')
for p in (ROOT/'Assets').rglob('*.cs'):meta(p.relative_to(ROOT).as_posix(),'MonoImporter')
for p in (ROOT/'Assets/Turku/Data').glob('*.json'):meta(p.relative_to(ROOT).as_posix(),'TextScriptImporter')
meta('Assets/Turku/Data/map.geojson','DefaultImporter')
scene.save('Assets/Turku/Scenes/TurkuWorld.unity')
write('Assets/Turku/Data/building-estimates.json',json.dumps(building_records,indent=2));meta('Assets/Turku/Data/building-estimates.json','TextScriptImporter')
report={'world_size_m':[W-XMIN,D],'world_bounds_xz_m':[XMIN,0,W,D],'spawn':spawnpos,'stats':dict(stats),'source_counts':dict(Counter(f['kind'] for f in features)),'bridge_approaches':bridge_tests,'terrain':'EU-DEM25m sampled on ~50m grid, smoothed then resampled to a shared 8m ground/road triangulation; land minimum 2.8m, riverbed -3.2m, river surface +0.35m. These river/ground adjustments are gameplay estimates.','unity_execution':'NOT RUN: no Unity editor or licence in the build environment.'}
write('Documentation/build-report.json',json.dumps(report,indent=2));write('Documentation/mesh-inventory.json',json.dumps(inventory,separators=(',',':')))
finish();print(json.dumps(report,indent=2),flush=True)
