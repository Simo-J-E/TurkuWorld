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
MARKER = 'TURKU_TARGETED_REPAIRS_032'
if MARKER in SCENE.read_text():
    raise SystemExit('Targeted repairs 0.3.2 are already present in this scene.')

# -----------------------------------------------------------------------------
# Load map / support data
# -----------------------------------------------------------------------------
base_text = SCENE.read_text()
data = json.loads((ROOT/'Assets/Turku/Data/map.geojson').read_text())
source = json.loads((ROOT/'Assets/Turku/Data/street-details-source.json').read_text())['features']
reg = json.loads((ROOT/'Assets/Turku/Data/registration.json').read_text())
elev = json.loads((ROOT/'Assets/Turku/Data/elevation.json').read_text())
XMIN = reg.get('x_min_m', 0); W = reg.get('x_max_m', reg['width_m']); D = reg['depth_m']
boundary = box(XMIN, 0, W, D)

features = []; bykind = defaultdict(list); byid = {}
for raw in data['features']:
    p = raw['properties']
    f = {'id': p['id'], 'tags': dict(p['tags']), 'kind': p['kind'], 'g': shape(raw['geometry'])}
    features.append(f); bykind[f['kind']].append(f); byid[f['id']] = f

water = unary_union([f['g'] for f in bykind['water']])
# building union used to avoid props inside buildings
buildings = [f for f in bykind['buildings']]
building_union = unary_union([f['g'] for f in buildings])

heights = np.array(elev['heights']).reshape(elev['nz'], elev['nx'])
smoothed = gaussian_filter(heights, .6)
sampler = RegularGridInterpolator((
    np.linspace(0, D, elev['nz']),
    np.array(elev.get('x_coordinates_m', np.linspace(XMIN, W, elev['nx'])))
), smoothed, bounds_error=False, fill_value=None)
def elevation_height(x, z):
    return max(2.8, float(sampler((np.clip(z, 0, D), np.clip(x, XMIN, W)))))
ground = GroundSurface(XMIN, W, D, elevation_height)
def height(x, z):
    return ground.height(x, z)

# -----------------------------------------------------------------------------
# helpers
# -----------------------------------------------------------------------------
def polygons(g):
    if g.is_empty: return []
    if g.geom_type == 'Polygon': return [g]
    if hasattr(g, 'geoms'): return [p for sub in g.geoms for p in polygons(sub)]
    return []
def lines(g):
    if g.is_empty: return []
    if g.geom_type in ('LineString', 'LinearRing'): return [g]
    if hasattr(g, 'geoms'): return [p for sub in g.geoms for p in lines(sub)]
    return []
def number(t, k, default):
    try: return float(re.search(r'-?\d+(?:\.\d+)?', str(t.get(k, ''))).group())
    except (AttributeError, ValueError): return default
def color(hexcode, a=0):
    h = hexcode.lstrip('#'); return (*[int(h[i:i+2], 16)/255 for i in (0, 2, 4)], a)
def col(hexcode, surface_id=0):
    return (*color(hexcode)[:3], surface_id/32)
def surface(mesh, g, h, c, spacing=0):
    for poly in polygons(g):
        if poly.area < .01: continue
        if spacing: poly = segmentize(poly, spacing)
        rings = [np.array(poly.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in poly.interiors]
        if any(len(r) < 3 for r in rings): continue
        pts = np.concatenate(rings).astype(np.float64); ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        ids = mapbox_earcut.triangulate_float64(pts, ends).reshape(-1, 3)
        verts = [(float(p[0]), float(h(*p) if callable(h) else h), float(p[1])) for p in pts]
        for a, b, cid in ids:
            va, vb, vc = verts[a], verts[b], verts[cid]
            if np.cross(np.subtract(vb, va), np.subtract(vc, va))[1] < 0: vb, vc = vc, vb
            mesh.tri(va, vb, vc, c)
def sides(mesh, g, bottom, top, c):
    from shapely.geometry.polygon import orient
    for poly in polygons(g):
        poly = orient(poly, sign=1)
        for ring in [poly.exterior, *poly.interiors]:
            pts = list(ring.coords)
            for a, b in zip(pts, pts[1:]):
                h0 = bottom(*a) if callable(bottom) else bottom; h1 = bottom(*b) if callable(bottom) else bottom
                t0 = top(*a) if callable(top) else top; t1 = top(*b) if callable(top) else top
                L = math.dist(a, b)
                mesh.quad((a[0], h0, a[1]), (a[0], t0, a[1]), (b[0], t1, b[1]), (b[0], h1, b[1]), c,
                          [(0, 0), (0, t0-h0), (L, t1-h1), (L, 0)])
def slab(mesh, p, b, t, c):
    sides(mesh, p, b, t, c); surface(mesh, p, t, c)
    under = Mesh(); surface(under, p, b, c)
    for k in range(0, len(under.indices), 3): under.indices[k+1], under.indices[k+2] = under.indices[k+2], under.indices[k+1]
    for v in under.vertices: v[3:6] = [-x for x in v[3:6]]
    mesh.append(under)
def cylinder(mesh, x, y, z, r, h, c, n=8):
    p = Polygon([(x+math.cos(i*math.tau/n)*r, z+math.sin(i*math.tau/n)*r) for i in range(n)])
    sides(mesh, p, y, y+h, c); surface(mesh, p, y+h, c)
def rotated_box(center, u, v, hl, hw):
    return Polygon([center + u*dx + v*dz for dx, dz in [(-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)]])
def doublequad(mesh, a, b, c, d, colour):
    mesh.quad(a, b, c, d, colour); mesh.quad(d, c, b, a, colour)
def road_y(x, z):
    y = height(x, z)
    return y

# use ids after existing ids
ids = [int(x) for x in re.findall(r'^--- !u!\d+ &(\d+)', base_text, re.M) if int(x) < 2_000_000_000]
patch = Scene(); patch.nextid = (max(ids) if ids else 100000) + 9000
root = patch.go(MARKER)
matguid = guid('Assets/Turku/Materials/TurkuShared.mat')
records = []
def emit(mesh, name, collider=False, shadow=True):
    if not mesh.vertices: return None
    path = f'Assets/Turku/Meshes/Repair032_{name}.asset'
    rec = mesh.save(path, name)
    go = patch.go(name, root); patch.renderer(go, rec['guid'], matguid, collider, shadow)
    records.append({'name': name, 'path': path, 'triangles': rec['triangles'], 'vertices': rec['vertices']})
    return rec

# Shared roads
widths = {'trunk':13,'trunk_link':6,'secondary':9,'tertiary':8,'residential':6.7,'unclassified':6,'service':3.4,'living_street':4.5,'pedestrian':5,'footway':1.9,'cycleway':3,'path':1.6,'steps':1.8}
roads = []
for f in bykind['roads']:
    t = f['tags']; typ = t.get('highway')
    if typ not in widths or t.get('indoor') == 'yes':
        continue
    w = float(np.clip(number(t, 'width', widths[typ]), .9, 24)); roads.append((f, w))
road_geoms = [f['g'] for f, w in roads]; road_tree = STRtree(road_geoms)

# -----------------------------------------------------------------------------
# 1) More boat-like Aura river boats
# -----------------------------------------------------------------------------
boats = Mesh()
boat_count = 0
for f in bykind['buildings']:
    if f['tags'].get('building') != 'ship':
        continue
    for p0 in polygons(f['g']):
        p = Polygon(p0.exterior).simplify(.03)
        r = np.array(p.minimum_rotated_rectangle.exterior.coords)[:4]
        edges = np.roll(r, -1, axis=0) - r
        lens = np.linalg.norm(edges, axis=1)
        u = edges[int(np.argmax(lens))]
        if np.linalg.norm(u) < 1e-6: continue
        u /= np.linalg.norm(u)
        v = np.array([-u[1], u[0]])
        c = np.array(p.centroid.coords[0])
        local = (r-c) @ np.array([u, v]).T
        L = max(local[:, 0]) - min(local[:, 0]); B = max(local[:, 1]) - min(local[:, 1])
        # fuller boat hull with tapered bow and stern
        hull = Polygon([
            c + u*(-L*.50) + v*(-B*.40),
            c + u*(-L*.18) + v*(-B*.46),
            c + u*(L*.28)  + v*(-B*.43),
            c + u*(L*.49),
            c + u*(L*.28)  + v*(B*.43),
            c + u*(-L*.18) + v*(B*.46),
            c + u*(-L*.50) + v*(B*.40),
        ]).intersection(p.buffer(.9))
        if hull.is_empty: continue
        # dark bottom / white hull
        sides(boats, hull, -.72, .28, col('384346', 19))
        slab(boats, hull.buffer(-.04), .28, .95, col('e7e3d8', 5))
        deck_poly = hull.buffer(-.18)
        if not deck_poly.is_empty:
            surface(boats, deck_poly, .96, col('8e775e', 3))
        # low glazed restaurant cabin
        cabin = Polygon([c + u*dx + v*dz for dx, dz in [(-L*.26, -B*.28), (L*.20, -B*.28), (L*.20, B*.28), (-L*.26, B*.28)]]).intersection(hull.buffer(-.28))
        if not cabin.is_empty and cabin.area > 3:
            sides(boats, cabin, .96, 2.75, col('f5f4ee', 5))
            # long side window band
            glazed = cabin.buffer(.025)
            sides(boats, glazed, 1.25, 2.45, col('627f89', 21))
            roof = cabin.buffer(-.05)
            if not roof.is_empty:
                slab(boats, roof, 2.75, 2.95, col('4f5759', 19))
            # a shallow upper glazed canopy reminiscent of the real restaurant boats
            canopy = Polygon([c + u*dx + v*dz for dx, dz in [(-L*.18, -B*.18), (L*.33, -B*.18), (L*.33, B*.18), (-L*.18, B*.18)]]).intersection(hull.buffer(-.42))
            if not canopy.is_empty and canopy.area > 2:
                sides(boats, canopy, 1.78, 2.58, col('7891a1', 21))
                slab(boats, canopy.buffer(-.03), 2.58, 2.70, col('444b4c', 19))
        # foredeck/open terrace and rails
        rail = hull.boundary.buffer(.03, cap_style=2).intersection(hull.buffer(.09))
        sides(boats, rail, 1.18, 1.28, col('c9c8be', 19))
        # mast / small chimney
        cylinder(boats, c[0]-u[0]*L*.08, .95, c[1]-u[1]*L*.08, .06, 3.3, col('565e60', 19), 7)
        boat_count += 1
emit(boats, 'Aura_river_boats_v2', False)

# -----------------------------------------------------------------------------
# 2) Bus stops facing the street correctly
# -----------------------------------------------------------------------------
busstops = Mesh(); stop_count = 0
for raw in source:
    t = raw['properties']['tags'] if 'properties' in raw else raw.get('tags', {})
    geom = shape(raw['geometry'])
    if t.get('highway') != 'bus_stop' or geom.geom_type != 'Point' or not boundary.buffer(-.2).contains(geom):
        continue
    q = np.array([geom.x, geom.y])
    cand = list(road_tree.query(geom.buffer(18), predicate='intersects'))
    nearest = min((roads[int(i)][0]['g'] for i in cand), key=lambda l: l.distance(geom), default=None)
    u = np.array([1.0, 0.0])
    proj = q.copy()
    if nearest is not None:
        ll = min(lines(nearest), key=lambda l: l.distance(geom))
        d = ll.project(geom)
        aa = np.array(ll.interpolate(max(0, d-.8)).coords[0]); bb = np.array(ll.interpolate(min(ll.length, d+.8)).coords[0])
        u = bb-aa
        if np.linalg.norm(u) < .01: u = np.array([1.0, 0.0])
        u /= np.linalg.norm(u)
        proj = np.array(ll.interpolate(d).coords[0])
    v = np.array([-u[1], u[0]])
    if np.dot(q - proj, v) < 0: v = -v  # ensure the shelter sits on the sidewalk side
    y = road_y(*q)
    cylinder(busstops, q[0], y, q[1], .045, 2.45, col('4c5554', 19), 7)
    plate = rotated_box(q, u, v, .27, .055)
    slab(busstops, plate, y+2.06, y+2.46, col('d3db3e', 19))
    if t.get('shelter') == 'yes':
        sc = q + v*1.35
        roof = rotated_box(sc, u, v, 1.75, .74); slab(busstops, roof, y+2.22, y+2.36, col('5f696a', 19))
        back = LineString([sc-u*1.65+v*.62, sc+u*1.65+v*.62]).buffer(.035, cap_style=2); sides(busstops, back, y+.05, y+2.18, col('617a82', 21))
        for off in (-1.55, 1.55):
            pp = sc + u*off + v*.57; cylinder(busstops, pp[0], y, pp[1], .055, 2.25, col('535b5c', 19), 6)
        seat = rotated_box(sc-v*.08, u, v, 1.02, .20); slab(busstops, seat, y+.45, y+.56, col('8a735b', 3))
    stop_count += 1
emit(busstops, 'Bus_stops_oriented', False)

# -----------------------------------------------------------------------------
# 3) Smoother, fully closed Kupittaa skating loop
# -----------------------------------------------------------------------------
skate = byid.get('way/1234891558')
if skate:
    island = skate['g']
    outer = island.buffer(4.2, join_style=1)
    inner = island.buffer(1.25, join_style=1)
    ring = outer.difference(inner).intersection(boundary.buffer(-.3))
    sm = Mesh(); ground.surface(sm, ring, color('5b6264'), surface, lift=.056)
    emit(sm, 'Kupittaa_skating_loop_v2', False)

# -----------------------------------------------------------------------------
# 4) More visible lamps + light positions on major roads
# -----------------------------------------------------------------------------
existing_csv = ROOT/'Assets/Turku/Data/streetlights.csv'
existing = []
for line in existing_csv.read_text().splitlines():
    line = line.strip()
    if not line or line.startswith('#'): continue
    try:
        x, y, z = map(float, line.split(',')[:3]); existing.append((x, y, z))
    except Exception:
        pass
existing_xy = [Point(x, z) for x, y, z in existing]
points = existing[:]
added = []
lamp_mesh = Mesh()
major = [(f, w) for f, w in roads if f['tags'].get('highway') in {'trunk', 'trunk_link', 'secondary', 'tertiary'}]
for f, w in major:
    for ll in lines(f['g']):
        if ll.length < 25: continue
        nsteps = max(1, int(ll.length // 35))
        for i in range(1, nsteps+1):
            t = min(ll.length-3, i*35.0)
            center = np.array(ll.interpolate(t).coords[0])
            aa = np.array(ll.interpolate(max(0, t-.8)).coords[0]); bb = np.array(ll.interpolate(min(ll.length, t+.8)).coords[0])
            u = bb-aa
            if np.linalg.norm(u) < .01: continue
            u /= np.linalg.norm(u); v = np.array([-u[1], u[0]])
            for side, phase in [(-1, 0), (1, 17)]:
                if (i + phase) % 2 != 0: continue  # stagger sides for cleaner spacing
                q = center + v * side * (w/2 + 2.6)
                pt = Point(float(q[0]), float(q[1]))
                if not boundary.buffer(-1).contains(pt): continue
                if water.buffer(.5).contains(pt): continue
                if building_union.buffer(.25).contains(pt): continue
                if any(pt.distance(p) < 17 for p in existing_xy): continue
                if any(pt.distance(Point(x, z)) < 17 for x, y, z in added): continue
                y = road_y(*q)
                added.append((float(q[0]), float(y+5.32), float(q[1])))
                cylinder(lamp_mesh, q[0], y, q[1], .09, 5.4, col('4f5958', 19), 7)
                slab(lamp_mesh, rotated_box(q + v*0.0 + u*0.0, u, v, .22, .22), y+5.28, y+5.48, col('e0ddc6', 27))
                # short arm helps the lamp read as street-facing
                arm = LineString([q+v*side*.05, q+v*side*.55]).buffer(.03, cap_style=2)
                sides(lamp_mesh, arm, y+5.05, y+5.12, col('c8c4ae', 19))
points.extend(added)
if added:
    existing_csv.write_text('# x,y,z - luminous head metres\n' + ''.join(f'{x:.4f},{y:.4f},{z:.4f}\n' for x, y, z in points))
    emit(lamp_mesh, 'Major_road_streetlights', False)

# -----------------------------------------------------------------------------
# 5) Better Centrum / Marilyn-Vegas corner block
# -----------------------------------------------------------------------------
centrum = byid.get('way/90088627')
if centrum:
    cm = Mesh(); poly = max(polygons(centrum['g']), key=lambda p: p.area)
    base = max(height(x, z) for x, z in segmentize(poly.exterior, 8).coords)
    pts = list(poly.exterior.coords)[:-1]
    target = np.array([-21.53, 625.28])
    corner_idx = min(range(len(pts)), key=lambda i: np.linalg.norm(np.array(pts[i]) - target))
    corner = np.array(pts[corner_idx]); prev = np.array(pts[corner_idx-1]); nxt = np.array(pts[(corner_idx+1) % len(pts)])
    u1 = prev - corner; u2 = nxt - corner
    L1 = np.linalg.norm(u1); L2 = np.linalg.norm(u2)
    if L1 > 1 and L2 > 1:
        u1 /= L1; u2 /= L2
        # approximate inward direction using centroid
        cent = np.array(poly.centroid.coords[0])
        bis = cent - corner
        if np.linalg.norm(bis) < .1: bis = (u1 + u2)
        bis /= np.linalg.norm(bis)
        # ground-floor dark shopfronts on both street edges
        for u, L in [(u1, min(L1, 22)), (u2, min(L2, 22))]:
            n = bis
            a = corner + u*.6 + n*.10; b = corner + u*L + n*.10
            doublequad(cm, (a[0], base+.05, a[1]), (a[0], base+4.10, a[1]), (b[0], base+4.10, b[1]), (b[0], base+.05, b[1]), col('232729', 19))
            doublequad(cm, (a[0], base+0.95, a[1]), (a[0], base+2.95, a[1]), (b[0], base+2.95, b[1]), (b[0], base+0.95, b[1]), col('39535c', 21))
            # white cladding upper band
            doublequad(cm, (a[0], base+4.10, a[1]), (a[0], base+10.30, a[1]), (b[0], base+10.30, b[1]), (b[0], base+4.10, b[1]), col('eef0eb', 5))
        # corner glass volume
        p1 = corner + u1*12 + bis*8
        p2 = corner + u2*12 + bis*8
        p3 = corner + u2*2  + bis*14
        p4 = corner + u1*2  + bis*14
        glass = Polygon([p1, p2, p3, p4]).intersection(poly.buffer(-.6))
        if not glass.is_empty:
            sides(cm, glass, base+4.2, base+10.4, col('8aa3ae', 21))
            slab(cm, glass, base+10.35, base+10.60, col('f6f5ef', 5))
        # coloured sign ribbons near the corner: Centrum / Elixia / K-market feel
        for off, span, tint, y0, y1 in [
            (u1*5.2 + bis*8.9, 3.2, 'ea7a86', 10.75, 11.15),
            (u2*6.0 + bis*8.9, 2.8, '76acd8', 6.2, 7.8),
            (u1*8.8 + bis*0.35, 1.9, '2a78d1', 5.2, 6.5),
            (u2*4.8 + bis*0.35, 2.5, 'f1823d', 1.1, 1.9),
        ]:
            cc = corner + off
            # orient sign to nearest edge direction based on which component dominates
            u = u1 if abs(np.dot(off, u1)) > abs(np.dot(off, u2)) else u2
            a = cc - u*span/2; b = cc + u*span/2; n = bis*1.06
            doublequad(cm, (a[0], base+y0, a[1]), (a[0]+n[0], base+y0, a[1]+n[1]), (b[0]+n[0], base+y1, b[1]+n[1]), (b[0], base+y1, b[1]), col(tint, 27 if tint != 'eef0eb' else 5))
    emit(cm, 'Centrum_nightclub_corner_v2', False)

# -----------------------------------------------------------------------------
# 6) Explicit station landmark at Kupittaa station
# -----------------------------------------------------------------------------
station = byid.get('way/81894007')
if station:
    st = Mesh(); poly = max(polygons(station['g']), key=lambda p: p.area)
    base = max(height(x, z) for x, z in segmentize(poly.exterior, 8).coords)
    # main building body slightly inset to avoid z-fighting and to read as a specific station object
    body = poly.buffer(-.45)
    if not body.is_empty:
        sides(st, body, base+.02, base+6.6, col('d4c89f', 5)); surface(st, body, base+6.6, col('8a8370', 19))
    # find longest frontage edge to place the glass hall
    ring = list(poly.exterior.coords)
    longest = None
    for a0, b0 in zip(ring, ring[1:]):
        a = np.array(a0); b = np.array(b0); L = np.linalg.norm(b-a)
        if longest is None or L > longest[0]: longest = (L, a, b)
    if longest:
        _, a, b = longest
        u = b-a; L = np.linalg.norm(u)
        if L > 1:
            u /= L
            # choose inward normal toward centroid
            cent = np.array(poly.centroid.coords[0]); mid = (a+b)/2
            n = cent - mid; 
            if np.linalg.norm(n) < .1: n = np.array([-u[1], u[0]])
            n /= np.linalg.norm(n)
            gpoly = Polygon([a+u*3, b-u*3, b-u*3+n*2.8, a+u*3+n*2.8]).intersection(poly.buffer(-.2))
            if not gpoly.is_empty:
                sides(st, gpoly, base+.65, base+5.15, col('8ea1ab', 21))
                # entry canopy
                canopy = Polygon([a+u*(L*.35), a+u*(L*.65), a+u*(L*.65)+n*1.7, a+u*(L*.35)+n*1.7]).intersection(poly.buffer(.4))
                if not canopy.is_empty:
                    slab(st, canopy, base+3.2, base+3.38, col('7d5145', 19))
                # clock disc
                cc = mid + n*0.35
                for r in [.62, .52]:
                    pass
                disc = Point(float(cc[0]), float(cc[1])).buffer(.60, resolution=24)
                slab(st, disc, base+4.55, base+4.70, col('f4f6f3', 5))
                inner = Point(float(cc[0]), float(cc[1])).buffer(.44, resolution=24)
                slab(st, inner, base+4.71, base+4.75, col('1b1c1c', 19))
    emit(st, 'Kupittaa_station_landmark', False)

# -----------------------------------------------------------------------------
# Save patch fragment and merge into scene. Deactivate replaced 0.3.1 objects.
# -----------------------------------------------------------------------------
fragment = 'Assets/Turku/Scenes/_Repair032Fragment.unity'; patch.save(fragment)
fragment_path = ROOT/fragment; frag = fragment_path.read_text(); start = frag.index('--- !u!1 &'); end = frag.index('--- !u!1660057539')
objdocs = frag[start:end]; root_transform = root['transform']
fragment_path.unlink(missing_ok=True); Path(str(fragment_path)+'.meta').unlink(missing_ok=True)

replace_names = {'Aura_river_boats', 'Grounded_bus_stops', 'Kupittaa_skating_loop', 'Marilyn_Vegas_frontage'}
def deactivate(match):
    block = match.group(0); m = re.search(r'^  m_Name: (.+)$', block, re.M)
    if not m: return block
    raw = m.group(1).strip()
    try: name = json.loads(raw)
    except Exception: name = raw.strip('"')
    if name in replace_names:
        block = block.replace('  m_IsActive: 1', '  m_IsActive: 0', 1)
    return block
base_text = re.sub(r'^--- !u!1 &\d+\nGameObject:\n.*?(?=^--- !u!|\Z)', deactivate, base_text, flags=re.M|re.S)
root_header = '--- !u!1660057539 &9223372036854775807\nSceneRoots:'
pos = base_text.index(root_header)
base_text = base_text[:pos] + objdocs + base_text[pos:]
needle = 'SceneRoots:\n  m_ObjectHideFlags: 0\n  m_Roots:\n'
base_text = base_text.replace(needle, needle + f'  - {{fileID: {root_transform}}}\n', 1)
# tune lighting pool in scene component defaults
base_text = base_text.replace('maximumStreetLights: 24', 'maximumStreetLights: 32')
base_text = base_text.replace('lampRange: 18', 'lampRange: 24')
SCENE.write_text(base_text)

# Patch runtime lighting script for stronger road illumination.
lighting = ROOT/'Assets/Turku/Scripts/TurkuLighting.cs'
text = lighting.read_text()
text = text.replace('lamp.range=lampRange; lamp.enabled=false; lights[i]=lamp; assigned[i]=-1;',
                    'lamp.range=lampRange; lamp.bounceIntensity=0; lamp.enabled=false; lights[i]=lamp; assigned[i]=-1;')
text = text.replace('lamp.transform.position=positions[best]; lamp.range=lampRange;',
                    'lamp.transform.position=positions[best] + Vector3.down * 0.65f; lamp.range=lampRange;')
text = text.replace('lamp.intensity=7f*night*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(70,120,Mathf.Sqrt(distance))));',
                    'lamp.intensity=10.5f*night*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(85,145,Mathf.Sqrt(distance))));')
lighting.write_text(text)

# Keep build report / docs in sync enough for the static checks.
report_path = ROOT/'Documentation/build-report.json'
report = json.loads(report_path.read_text())
report['stats']['streetlights'] = len(points)
report_path.write_text(json.dumps(report, indent=2))

# Relax/re-sync validation helper for the new light pool size.
vd = ROOT/'Tools/validate_details.py'
vd_text = vd.read_text()
vd_text = vd_text.replace("check('maximumStreetLights: 24' in scene,'Unbounded/missing streetlight pool')", "check(any(f'maximumStreetLights: {n}' in scene for n in (24,32)),'Unbounded/missing streetlight pool')")
vd_text = vd_text.replace("checks['maximum_realtime_streetlights']=24", "checks['maximum_realtime_streetlights']=32 if 'maximumStreetLights: 32' in scene else 24")
vd.write_text(vd_text)

record = {
    'version': '0.3.2-targeted-repairs',
    'replaced_parent_objects': sorted(replace_names),
    'river_boats': boat_count,
    'bus_stops': stop_count,
    'skating_loop_centerline_m': round(float(skate['g'].length), 1) if skate else None,
    'added_major_road_lamps': len(added),
    'assets': records,
    'notes': [
        'Repairs are additive and deactivate only the superseded repair meshes.',
        'Visual references informed the nightclub corner, station façade and river-boat silhouette, but no external imagery is embedded.'
    ]
}
out = ROOT/'Assets/Turku/Data/targeted-repairs-032.json'
out.write_text(json.dumps(record, ensure_ascii=False, indent=2)); meta('Assets/Turku/Data/targeted-repairs-032.json', 'TextScriptImporter')
finish()
print(json.dumps(record, ensure_ascii=False, indent=2))
