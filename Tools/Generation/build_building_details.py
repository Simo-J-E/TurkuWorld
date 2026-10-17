"""Add registered facade depth and repair gaps in the saved landmark exteriors.

Existing meshes, signs, player and street objects are preserved. Window outlines
are recovered from the saved glass, not placed on a second guessed facade grid.
Details are architectural approximations, not a survey or copied photo textures.
"""
from facade_tools import *
from shapely import set_precision
from tori_geometry import plane

TORI = json.loads((DATA/'tori-facades.json').read_text())
LANDMARKS = json.loads((DATA/'landmarks.json').read_text())
STREETS = json.loads((DATA/'street-details.json').read_text())
PREFIX = 'Assets/Turku/Meshes/DetailBuildings_'


def panes(path, footprint):
    """Merge coplanar saved glass cells while retaining gaps between windows."""
    v, idx = mesh_arrays(ROOT/path)
    glass = np.all(abs(v[idx, 9]*32-21)<.01, axis=1)
    groups = {}
    for tri in v[idx[glass]].astype(float):
        n3 = tri[:, 3:6].mean(0)
        if abs(n3[1])>.005: continue
        n = n3[[0, 2]]; n /= np.linalg.norm(n)
        center = tri[:, [0, 2]].mean(0)
        outline = footprint(float(tri[:, 1].mean())) if callable(footprint) else footprint
        # Keep only the exterior side of the original double-sided cards.
        if outline.distance(Point(center+n*.7)) <= outline.distance(Point(center-n*.7))+.01:
            continue
        key = tuple(np.round(n, 4))+(round(float(center@n), 2),)
        groups.setdefault(key, []).append(tri[:, :3])
    result = []
    for key, triangles in sorted(groups.items()):
        n = np.array(key[:2]); n /= np.linalg.norm(n)
        u = np.array([-n[1], n[0]])
        verts = np.concatenate(triangles)
        origin = verts[:, [0, 2]].mean(0)
        polys = [Polygon(np.c_[(t[:, [0, 2]]-origin)@u, t[:, 1]]) for t in triangles]
        # Local coordinates avoid precision loss at world coordinates ~2 km.
        joined = unary_union([set_precision(p, .0005) for p in polys])
        joined = joined.buffer(.031, join_style=2).buffer(-.031, join_style=2)
        for p in polygons(joined):
            x0, y0, x1, y1 = p.bounds; w, h = x1-x0, y1-y0
            if w<.3 or h<.4 or p.area/(w*h)<.985: continue
            c = origin+u*(x0+x1)/2
            result.append(dict(center=c.tolist(), right=u.tolist(), outward=n.tolist(),
                               bottom_y=y0, top_y=y1, width_m=w))
    return result


def quad_facing(mesh, points, normal, tint):
    a, b, c, d = [np.array(p) for p in points]
    if np.dot(np.cross(b-a,c-a), normal)<0: b,d=d,b
    mesh.quad(a,b,c,d,tint)


def frame(mesh, pane, tint, historic=False):
    """An open-backed solid reveal: 24 triangles, no face over the glass."""
    c=np.array(pane['center']);u=np.array(pane['right']);n=np.array(pane['outward'])
    w=pane['width_m'];lo=pane['bottom_y'];hi=pane['top_y']
    rim=.065 if historic else .035;depth=.16 if historic else .10
    def point(x,y,d):
        p=c+u*x+n*d;return np.array([p[0],y,p[1]])
    outer=[(-w/2-rim,lo-rim),(w/2+rim,lo-rim),(w/2+rim,hi+rim),(-w/2-rim,hi+rim)]
    inner=[(-w/2,lo),(w/2,lo),(w/2,hi),(-w/2,hi)]
    outward=np.array([n[0],0,n[1]])
    for i in range(4):
        j=(i+1)%4
        of=[point(*outer[k],depth) for k in (i,j)]
        inf=[point(*inner[k],depth) for k in (i,j)]
        ob=[point(*outer[k],-.015) for k in (i,j)]
        ib=[point(*inner[k],-.015) for k in (i,j)]
        side=np.array([0,-1,0]) if i==0 else np.array([u[0],0,u[1]]) if i==1 else np.array([0,1,0]) if i==2 else np.array([-u[0],0,-u[1]])
        quad_facing(mesh,[of[0],of[1],inf[1],inf[0]],outward,tint)
        quad_facing(mesh,[ob[0],ob[1],of[1],of[0]],side,tint)
        quad_facing(mesh,[ib[0],ib[1],inf[1],inf[0]],-side,tint)
    # A projecting sill has an exposed leading edge and returns into the reveal.
    if historic and hi-lo>1:
        prism(mesh,c+n*.10,u,w+.21,.37,lo-.14,lo-.065,tint)
    pane.update(reveal_m=depth,rim_m=rim)


def add_windows(patch,name,source,footprint,tint,historic=False,extra=None):
    windows=panes(source,footprint);m=Mesh()
    for p in windows:frame(m,p,tint,historic)
    if extra:extra(m)
    patch.emit(m,name+'_facade_depth',name,detail_distance=220)
    patch.report.setdefault('facades',[]).append(dict(name=name,source_mesh=source,
        source_sha256=hashlib.sha256((ROOT/source).read_bytes()).hexdigest(),
        mesh=PREFIX+name+'_facade_depth.asset',windows=windows,
        description='Projecting stone reveals and sills' if historic else 'Slim projecting metal glazing frames'))
    print(name,len(windows),'registered window frames',flush=True)


def foundations(patch):
    fixes={'Hansa_historic_Aurakatu10','Kultatalo','Teraksenkulma','Affarscentrum_Forum_corner'}
    for b in TORI['buildings']:
        if b['name'] not in fixes:continue
        g=shape(b['footprint']);base=b['base_y'];m=Mesh()
        # 18 mm projection avoids coplanar flicker against the original flat base.
        # Sampling the skirt at <=1 m follows the saved piecewise-planar terrain.
        p=segmentize(g.buffer(.018,join_style=2),1)
        slab(m,p,lambda x,z:min(height(x,z)-.22,base-.5),base+.16,col('888b83',7))
        patch.emit(m,b['name']+'_foundation',b['name'],collision=True)
        patch.report.setdefault('foundations',[]).append(dict(name=b['name'],
            footprint=mapping(g),old_shell=b['shell'],mesh=PREFIX+b['name']+'_foundation.asset',
            top_y=base+.16,ground_embed_m=.22,projection_m=.018))


def theatre_attic(patch):
    b=next(b for b in TORI['buildings'] if b['name']=='Abo_Svenska_Teater')
    g=shape(b['footprint']);base=b['base_y'];m=Mesh()
    u=np.array([-.568,.823]);n=np.array([u[1],-u[0]])
    coords=np.array(g.exterior.coords);facing=coords@n
    near=coords[facing>facing.max()-.85];lo,hi=(near@u).min(),(near@u).max()
    a=u*lo+n*(facing.max()+.03);z=u*hi+n*(facing.max()+.03)
    fronts=[(a,z,u,n,hi-lo),plane(g,[.57,-.82])];records=[]
    for a,z,u,n,length in fronts:
        prism(m,(a+z)/2-n*.11,u,length+.05,.32,base+12.45,base+14.04,col('ceb17a',1))
        records.append(dict(start=a.tolist(),end=z.tolist(),outward=n.tolist(),bottom_y=base+12.45,top_y=base+14.04))
    patch.emit(m,'Abo_Svenska_Teater_attic_backing','Abo_Svenska_Teater',collision=True)
    patch.report['theatre_attic']=dict(mesh=PREFIX+'Abo_Svenska_Teater_attic_backing.asset',fronts=records,
        description='Close the open strip below the parapet; original cornices and attic windows remain in front.')


def library_entry_details(m):
    e=STREETS['library_entry'];c=np.array(e['center']);u=np.array(e['right']);n=np.array(e['outward']);y=e['top_y']
    prism(m,c+n*.14,u,4.50,.52,y+3.25,y+3.33,col('a8afa8',19))
    for side in (-1,1):
        q=c+u*side*2.02+n*.14
        prism(m,q,u,.15,.12,y+1.85,y+2.32,col('626d69',19))
        prism(m,q+n*.07,u,.085,.035,y+1.94,y+2.22,col('e6d8b5',27))


def wiklund_details(m):
    b=LANDMARKS['wiklund'];g=shape(b['footprint']);base=b['base_y']
    for a,z,u,n,L in facade_edges(g,7,.25):
        if n[0]>=-.2 and n[1]>=-.55:continue
        # Return the thin canopy lip and put the supporting ribs on its underside.
        prism(m,(a+z)/2+n*1.57,u,L,.055,base+3.79,base+4.0,col('a7ada7',19))
        for s in np.arange(.8,L-.4,2.4):
            prism(m,a+u*s+n*.79,n,1.53,.055,base+3.73,base+3.82,col('666e69',19))
    tower=shape(b['tower_footprint'])
    ring=tower.buffer(.06,join_style=2).difference(tower.buffer(-.12,join_style=2))
    slab(m,ring,b['tower_roof_y']+.005,b['tower_roof_y']+.065,col('bbc2bc',19))


def station_details(m):
    b=LANDMARKS['station'];g=shape(b['footprint']);y=b['concourse_floor_y'];top=b['concourse_roof_y']
    # Cap the roof perimeter. Standing seams remain entirely within the roof.
    ring=g.buffer(.21,join_style=2).difference(g.buffer(.14,join_style=2))
    slab(m,ring,top-.16,top+.045,col('7c9196',19))
    c,u,v,L,W=axes(g)
    for d in np.arange(-W/2+.5,W/2,.85):
        line=LineString([c-u*L+v*d,c+u*L+v*d]).intersection(g.buffer(-.12))
        for ll in lines(line):
            for a,z in zip(ll.coords,list(ll.coords)[1:]):
                beam(m,[a[0],top+.019,a[1]],[z[0],top+.019,z[1]],.022,col('899b9e',19),4)
    for e in b['platform_entries']:
        c=np.array(e['center']);n=np.array(e['normal']);u=np.array([-n[1],n[0]])
        # Jambs stay outside the existing clear 2.8 m opening; no new colliders.
        for side in (-1,1):
            prism(m,c+u*side*1.48,u,.12,.24,y+.02,y+2.78,col('abb8b6',19))
        prism(m,c+n*.02,u,3.08,.25,y+2.78,y+2.9,col('536a73',19))
        prism(m,c+n*.03,u,2.58,.09,y+2.76,y+2.775,col('e5ddc4',27))


def main():
    patch=CityPatch('Buildings',date='2026-10-17')
    original_docs=dict(patch.docs)
    foundations(patch);theatre_attic(patch)
    for b in TORI['buildings']:
        name=b['name'];historic=name in {'Abo_Svenska_Teater','Hansa_historic_Aurakatu10','Affarscentrum_Forum_corner'}
        tint=col('e1ddce',7) if historic else col('6c6856' if name=='Kultatalo' else 'aab5b0' if name in {'Teraksenkulma','KOP_kolmio'} else '4b5a52',19)
        add_windows(patch,name,b['facade'],shape(b['footprint']),tint,historic)
    lib=LANDMARKS['library'];modern=unary_union([shape(p['footprint']) for p in lib['parts']])
    add_windows(patch,'Library_historic','Assets/Turku/Meshes/Detail042_Library_historic_stonework.asset',
                shape(lib['old_footprint']),col('c6c5b7',7),True)
    add_windows(patch,'Library_modern','Assets/Turku/Meshes/Detail042_Library_modern_glazing_and_fins.asset',
                modern,col('acb6b0',19),extra=library_entry_details)
    w=LANDMARKS['wiklund']
    add_windows(patch,'Wiklund','Assets/Turku/Meshes/Detail042_Wiklund_facades_signs_and_information.asset',
                lambda y:shape(w['tower_footprint'] if y>w['podium_roof_y'] else w['footprint']),
                col('a6b3b1',19),extra=wiklund_details)
    s=LANDMARKS['station']
    add_windows(patch,'Kupittaa_station','Assets/Turku/Meshes/Detail042_Kupittaa_station_structure.asset',
                shape(s['footprint']),col('67808a',19),extra=station_details)
    patch.report.update(basis='Saved OSM-derived footprints and glass; estimated exterior construction details. No new survey, interiors, current tenant audit, photo assets or runtime lights.',
        references=[
            'https://jkmm.fi/work/turku-library/',
            'https://hansakortteli.fi/liike/abo-svenska-teater/',
            'https://www.sokoshotels.fi/en/hotels/turku/original-sokos-hotel-wiklund/wiklund-will-be-renovated-in-2026',
            'https://kop-kolmio.fi/historia/',
            'https://www.vr.fi/rautatieasemat-ja-reitit/kupittaa'],
        original_scene_documents_sha256=hashlib.sha256(''.join(
            f'--- !u!{kind} &{i}\n{body}' for i,(kind,body) in sorted(original_docs.items())
            if kind!='1660057539').encode()).hexdigest(),
        detail_distance_m=220,additional_materials=0,additional_textures=0,additional_runtime_lights=0)
    patch.save()
    print('Saved',len(patch.records),'batched building meshes;',
          sum(len(f['windows']) for f in patch.report['facades']),'window frames',flush=True)


if __name__=='__main__':main()
