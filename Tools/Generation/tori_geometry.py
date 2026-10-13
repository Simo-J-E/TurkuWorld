"""Reference-led Kauppatori exteriors. Dimensions are estimates, in metres.

The two user street photographs control architectural form, not current tenants.
The bundled OSM polygons control placement. No photograph textures are embedded.
"""
from facade_tools import *

SPEC = {b['id']: b for b in json.loads((DATA/'building-estimates.json').read_text())}
THEATRE = 'way/1043097294'
HISTORIC = 'way/733547251'
ENTRY = 'way/1276135741'
GOLD = 'way/315581388'
STEEL = 'way/733557435'
FORUM = ['relation/19331675', 'way/687986080']
KOP = ['way/465777796', 'way/1097270937', 'way/1097270938',
       'way/465777793', 'way/465777791', 'way/465777794',
       'way/1097270932', 'way/1097270933', 'way/1097270934', 'way/1097270936']
TORI_IDS = [THEATRE, HISTORIC, ENTRY, GOLD, STEEL, *FORUM, *KOP]
STONE = col('ece7d9', 7)
PALE = col('e0e1dc', 19)
BRONZE = col('595547', 19)
PANE = col('526e7b', 21)


def window(m, c, u, n, y, w, h, frame=STONE, pane=PANE, bars=1):
    """Non-overlapping frame/glass cells; no full frame card behind the glazing.

    The earlier stacked cards z-fought at market-square viewing distances.
    """
    c = np.array(c)+n*.12
    rim = .07
    def cell(x0, x1, y0, y1, tint):
        if x1-x0 <= .001 or y1-y0 <= .001: return
        q = c+u*(x0+x1)/2
        panel(m, [q[0], y+(y0+y1)/2, q[1]], u, x1-x0, y1-y0, tint)
    cell(-w/2, -w/2+rim, -h/2, h/2, frame)
    cell(w/2-rim, w/2, -h/2, h/2, frame)
    cell(-w/2+rim, w/2-rim, -h/2, -h/2+rim, frame)
    cell(-w/2+rim, w/2-rim, h/2-rim, h/2, frame)
    xs = [-w/2+rim]+[-w/2+w*k/(bars+1) for k in range(1,bars+1)]+[w/2-rim]
    ys = [-h/2+rim, h*.14, h/2-rim] if h>2 else [-h/2+rim,h/2-rim]
    for j in range(1,len(xs)-1):cell(xs[j]-.028,xs[j]+.028,ys[0],ys[-1],frame)
    if len(ys)>2:cell(xs[0],xs[-1],ys[1]-.028,ys[1]+.028,frame)
    for i in range(len(xs)-1):
        for j in range(len(ys)-1):
            cell(xs[i]+(.028 if i else 0),xs[i+1]-(.028 if i<len(xs)-2 else 0),
                 ys[j]+(.028 if j else 0),ys[j+1]-(.028 if j<len(ys)-2 else 0),pane)


def plane(g, direction, min_length=4):
    """One uninterrupted, outward plane for a frontage with small mapped jogs."""
    es = list(facade_edges(g, min_length, .4))
    return max(es, key=lambda e: (float(np.dot(e[3], direction)) > .93, e[4]))


def exposed(g):
    return [e for e in facade_edges(g, 4, .3)
            if not BUILDING_UNION.contains(Point((e[0]+e[1])/2+e[3]*.85))]


def ribbon(m, edge, bottom, top, tint, depth=.20, offset=.08):
    a, b, u, n, length = edge
    prism(m, (a+b)/2+n*offset, u, length, depth, bottom, top, tint)


def letters(m, text, edge, y, width, h, tint=STONE, fraction=.5, offset=.2):
    a, b, u, n, length = edge
    c = a+u*length*fraction+n*offset
    label(m, text, [c[0], y, c[1]], u, min(width, length-.3), h, tint)


def glass_band(m, edge, bottom, top, bay=1.35, frame=PALE):
    a, b, u, n, length = edge
    count = max(1, round(length/bay))
    width = length/count
    for j in range(count):
        c = a+u*(j+.5)*width
        tint = col(['536f7a', '607b85', '486473', '6b838b'][j % 4], 21)
        window(m, c, u, n, (bottom+top)/2, width-.045, top-bottom,
               frame, tint, 0)


def shop_level(m, edge, base, top=3.65, bay=3.0, frame=BRONZE):
    a, b, u, n, length = edge
    count = max(1, round(length/bay))
    for j in range(count):
        c = a+u*(j+.5)*length/count
        # The paving slopes along Aurakatu; lower glazing follows the saved ground.
        bottom = max(base+.1, height(*c)+.10)
        upper = base+top
        if upper-bottom < .5:
            continue
        window(m, c, u, n, (bottom+upper)/2, length/count-.24, upper-bottom,
               frame, col('40575e', 21), 1 if j % 3 == 1 else 0)
        if j % 3 == 1:
            for off in [-.12, .12]:
                p = c+u*off+n*.105
                beam(m, [p[0], bottom+.80, p[1]],
                     [p[0], bottom+1.20, p[1]], .018, PALE, 6)


def emit_building(patch, name, ids, g, base, shell, detail, roofs, description):
    patch.emit(shell, name+'_shell', name, True)
    patch.emit(detail, name+'_facade', name, detail_distance=420)
    patch.report.setdefault('buildings', []).append(dict(
        name=name, source_ids=ids, footprint=mapping(g), base_y=base,
        shell='Assets/Turku/Meshes/Detail043_'+name+'_shell.asset',
        facade='Assets/Turku/Meshes/Detail043_'+name+'_facade.asset',
        roof_zones=[dict(footprint=mapping(poly), minimum_y=lo, maximum_y=hi)
                    for poly, lo, hi in roofs],
        description=description, basis='Bundled OSM footprint; supplied exterior references; estimated facade dimensions'))


def theatre(patch):
    g = BYID[THEATRE]['g']; base = SPEC[THEATRE]['base']
    m, d = Mesh(), Mesh()
    gold = col('ceb17a', 1)
    slab(m, g, base-.35, base+12.65, gold)
    hip(m, g, base+12.65, base+14.35, col('62655b', 8), 3.8)
    front = plane(g, [.82, .57])
    # Keep a continuous street elevation across the small mapped corner returns.
    u = np.array([-.568, .823]); n = np.array([u[1], -u[0]])
    coords = np.array(g.exterior.coords); facing = coords@n
    near = coords[facing > facing.max()-.85]; low, high = (near@u).min(), (near@u).max()
    a = u*low+n*(facing.max()+.03); b = u*high+n*(facing.max()+.03)
    front = (a, b, u, n, high-low)
    for edge in [front, plane(g, [.57, -.82])]:
        a, b, u, n, length = edge
        count = max(4, round(length/4.55)); bw = length/count
        for j in range(count):
            c = a+u*(j+.5)*bw
            # Tall paired windows on the main floor, smaller attic lights above.
            window(d, c, u, n, base+7.35, bw*.50, 4.1, STONE, PANE, 1)
            window(d, c, u, n, base+12.15, bw*.38, 1.20, STONE, PANE, 1)
            window(d, c, u, n, base+2.25, bw*.55, 3.05, STONE,
                   col('374e52', 21), 1)
            for y, w in [(base+5.07, bw*.65), (base+9.56, bw*.72)]:
                prism(d, c+n*.18, u, w, .42, y, y+.16, STONE)
        for j in range(count+1):
            c = a+u*j*bw+n*.17
            prism(d, c, u, .55, .35, base+4.65, base+10.18, STONE)
            for y in [base+4.55, base+9.98]:
                prism(d, c+n*.045, u, .91, .49, y, y+.29, STONE)
            # Simple fluting and a projecting capital give readable depth at street level.
            for dx in [-.13, .13]:
                pp = c+u*dx+n*.19
                panel(d, [pp[0], base+7.35, pp[1]], u, .035, 4.5, col('b6b6a8', 7))
        for lo, hi, depth in [(4.2, 4.55, .50), (10.25, 10.52, .65),
                               (10.65, 11.00, .92), (13.10, 13.42, .60),
                               (14.00, 14.28, .73)]:
            ribbon(d, edge, base+lo, base+hi, STONE, depth)
        for t in np.arange(.28, length-.15, .60):
            c = a+u*t+n*.35
            prism(d, c, u, .23, .32, base+10.35, base+10.65, STONE)
        # A low balustrade/attic silhouette replaces the old triangular gable.
        ribbon(d, edge, base+13.35, base+14.04, gold, .25)
        for t in np.arange(.45, length, 1.0):
            c = a+u*t+n*.19
            prism(d, c, u, .18, .32, base+13.35, base+14.04, STONE)
    letters(d, 'ÅBO SVENSKA TEATER', front, base+10.05, 18.0, .48)
    emit_building(patch, 'Abo_Svenska_Teater', [THEATRE], g, base, m, d,
                  [(g, base+12.65, base+14.35)],
                  'Ochre theatre, tall principal windows, white pilasters, cornices, attic and low hipped roof.')


def hansa_historic(patch):
    g = BYID[HISTORIC]['g']; base = SPEC[HISTORIC]['base']
    m, d = Mesh(), Mesh(); plaster = col('d7dcce', 1)
    slab(m, g, base-.3, base+12.55, plaster)
    hip(m, g, base+12.55, base+14.45, col('616e63', 8), 3.4)
    front = plane(g, [.82, .57]); a, b, u, n, length = front
    count = 7; bw = length/count
    shop_level(d, front, base, 3.6, 3.6)
    for j in range(count):
        c = a+u*(j+.5)*bw
        for y, h in [(6.1, 3.05), (10.05, 2.65)]:
            window(d, c, u, n, base+y, bw*.48, h, STONE, PANE, 1)
            prism(d, c+n*.17, u, bw*.68, .37, base+y+h/2+.14, base+y+h/2+.31, STONE)
    for j in range(count+1):
        c = a+u*j*bw+n*.14
        prism(d, c, u, .34, .29, base+4.1, base+12.25, STONE)
    for lo, hi, dep in [(3.95, 4.2, .46), (7.94, 8.12, .34), (12.22, 12.60, .70)]:
        ribbon(d, front, base+lo, base+hi, STONE, dep)
    letters(d, 'HANSA', front, base+14.10, 6.2, .85, STONE)
    emit_building(patch, 'Hansa_historic_Aurakatu10', [HISTORIC], g, base, m, d,
                  [(g, base+12.55, base+14.45)],
                  'Pale three-storey historic frontage with tall trimmed windows and cornices.')
    g = BYID[ENTRY]['g']; base = SPEC[ENTRY]['base']; m, d = Mesh(), Mesh()
    slab(m, g, base-.3, base+8.05, col('293835', 19))
    front = plane(g, [.82, .57]); a, b, u, n, length = front
    glass_band(d, front, base+.15, base+6.60, 1.22, col('3b4845', 19))
    ribbon(d, front, base+3.1, base+3.30, col('404d46', 19), .8, .23)
    letters(d, 'HANSA', front, base+7.28, length-.45, .53)
    emit_building(patch, 'Hansa_glazed_entrance', [ENTRY], g, base, m, d,
                  [(g, base+8.05, base+8.05)], 'Dark glazed entrance between the theatre and the historic Hansa frontage.')


def commercial(patch, oid, name, grid=False):
    g = BYID[oid]['g']; base = SPEC[oid]['base']; m, d = Mesh(), Mesh()
    top = base+21.25
    body = col('d8dddb', 19) if grid else col('454841', 19)
    slab(m, g, base-.32, top, body)
    slab(m, g, top, top+.18, col('6b716b', 10))
    for edge in exposed(g):
        a, b, u, n, length = edge
        shop_level(d, edge, base, 3.78, 3.1)
        ribbon(d, edge, base+3.95, base+4.55, PALE if grid else BRONZE, .25)
        count = max(2, round(length/(1.85 if grid else 1.36))); bw = length/count
        for row in range(5):
            y = base+4.60+row*3.25
            for j in range(count):
                c = a+u*(j+.5)*bw+n*.045
                if grid:
                    # Square glazing in a pale metal grid, not apartment-sized openings.
                    panel(d, [c[0], y+.48, c[1]], u, bw-.095, .94,
                          col('c1cbd0' if j % 3 else 'd5dcd9', 19))
                    window(d, c, u, n, y+2.01, bw-.12, 1.86, PALE,
                           col(['536575', '637382', '70818e'][j % 3], 21), 0)
                else:
                    panel(d, [c[0], y+.44, c[1]], u, bw-.10, .84,
                          col('44504c' if row % 2 else '525b52', 19))
                    window(d, c, u, n, y+1.99, bw-.085, 2.11, BRONZE,
                           col(['4c697a', '59798a', '81918c'][j % 3], 21), 0)
            ribbon(d, edge, y+3.14, y+3.25, PALE if grid else col('ada68d', 19), .12)
        for j in range(count+1):
            c = a+u*j*bw+n*.14
            prism(d, c, u, .095 if grid else .085, .15,
                  base+4.5, top, PALE if grid else BRONZE)
        if np.dot(n, [.82, .57]) > .9:
            letters(d, 'TERÄKSENKULMA' if grid else 'KULTATALO  GULDHUSET',
                    edge, base+4.22 if grid else top+1.30,
                    min(17, length*.80), .48 if grid else .60,
                    col('414d52', 19) if grid else STONE)
            if not grid:
                letters(d, 'HANSA', edge, top+2.10, 5.2, .83, STONE,
                        fraction=.20, offset=-2.25)
    roofs = [(g, top+.18, top+.18)]
    if not grid:
        pent = g.buffer(-2.5, join_style=2)
        slab(m, pent, top+.18, top+2.23, col('686b5d', 19))
        for edge in facade_edges(pent, 4, .25):
            glass_band(d, edge, top+.35, top+1.85, 1.50, BRONZE)
        slab(m, pent, top+2.23, top+2.40, col('6f736b', 10))
        roofs = [(g.difference(pent), top+.18, top+.18), (pent, top+2.40, top+2.40)]
    emit_building(patch, name, [oid], g, base, m, d, roofs,
                  'Light square metal/window grid and flat roof.' if grid else
                  'Bronze mullions, blue curtain-wall glazing, dark spandrels and a setback glazed roof storey.')


def kop(patch):
    base = SPEC[KOP[0]]['base']; m, d = Mesh(), Mesh()
    full = unary_union([BYID[i]['g'] for i in KOP])
    # Match the existing mapped setbacks and overhang clearance, including their supports.
    roofs = []
    for oid in KOP:
        spec = SPEC[oid]; g = BYID[oid]['g']
        lo, hi = base+spec['min_height'], base+spec['height']
        slab(m, g, lo-.04 if spec['min_height']==0 else lo, hi, col('dadbd2', 19))
        slab(m, g, hi, hi+.09, col('aeb5b0', 10))
        roofs.append((g, hi, base+31.20))
    triangle = unary_union([BYID[i]['g'] for i in KOP[:3]])
    for edge in facade_edges(triangle, 4, .35):
        a, b, u, n, length = edge
        # The hypotenuse facing the service yard is mostly solid in the real building.
        if n[1] < -.75:
            for y in [base+7.45, base+13.55, base+19.65]:
                for frac in [.28, .50, .72]:
                    window(d, a+u*length*frac, u, n, y, 1.7, 1.2, PALE, PANE, 0)
            continue
    for floor in range(1, 7):
        y = base+floor*3.05
        level_outline = unary_union([BYID[i]['g'] for i in KOP[:3]
                                     if SPEC[i]['min_height'] <= floor*3.05+.01])
        for edge in facade_edges(level_outline,4,.35):
            if edge[3][1] < -.75: continue
            glass_band(d, edge, y+.18, y+1.48, 1.45, col('9ba8aa', 19))
            ribbon(d, edge, y+1.50, min(y+3.04, base+21.95),
                   PALE, .26, .105)
    # Ground-floor glazing stays on the recessed retail core below the overhang.
    for edge in facade_edges(BYID[KOP[0]]['g'],4,.3):
        if edge[3][1]>-.75:
            shop_level(d,edge,base,3.15,2.6)
            ribbon(d,edge,base+3.16,base+3.43,col('c8cbc3',19),.72,.21)
            letters(d,'KOP KOLMIO',edge,base+3.02,min(10,edge[4]*.45),.48,STONE,offset=.25)
    for oid, y in [(KOP[3], base+21.95), (KOP[4], base+25.0)]:
        g = BYID[oid]['g']
        for edge in facade_edges(g, 4, .3):
            glass_band(d, edge, y+.20, y+1.44, 1.45, col('a1adb0', 19))
            ribbon(d, edge, y+1.48, y+3.05, PALE, .23, .085)
    # The small mapped top part is a roof sign/plant enclosure, not an apartment box.
    signpoly = BYID[KOP[5]]['g']
    for edge in facade_edges(signpoly, 3, .12):
        ribbon(d, edge, base+28.14, base+31.18, PALE, .14, .08)
        letters(d, 'KOP', edge, base+30.17, edge[4]-.4, .73, col('485558', 19))
        letters(d, 'KOLMIO', edge, base+29.22, edge[4]-.4, .45, col('485558', 19))
    emit_building(patch, 'KOP_kolmio', KOP, full, base, m, d, roofs,
                  'Mapped triangular stepped mass, continuous horizontal glazing, pale spandrel bands and rooftop sign.')


def mansard(m, d, g, eave, top):
    inner = g.buffer(-1.35, join_style=2)
    middle = eave+(top-eave)*.74
    band = g.difference(inner)
    surface(m, segmentize(band, .65), lambda x,z: eave+(middle-eave)*
            min(1, g.boundary.distance(Point(x,z))/1.35), col('4b5753', 8))
    hip(m, inner, middle, top, col('57645d', 8), 3.8)
    for edge in facade_edges(g, 7, .4):
        a, b, u, n, length = edge
        if BUILDING_UNION.contains(Point((a+b)/2+n*.75)):
            continue
        for t in np.arange(2.2, length-1.4, 4.6):
            c = a+u*t-n*.35
            prism(m, c-n*.48, u, 1.70, 1.32, eave+.25, eave+2.30, col('b6b8a4', 19))
            window(d, c+n*.20, u, n, eave+1.37, 1.28, 1.62,
                   col('747e75', 19), PANE, 0)
            prism(d, c-n*.43, u, 1.90, 1.60, eave+2.27, eave+2.42, col('56625c', 8))


def forum(patch):
    g = unary_union([BYID[i]['g'] for i in FORUM]); base = min(SPEC[i]['base'] for i in FORUM)
    m, d = Mesh(), Mesh(); eave = base+23.20; roof = base+27.30
    slab(m, g, base-.30, eave, col('d8c597', 1))
    mansard(m, d, g, eave, roof)
    for edge in exposed(g):
        a, b, u, n, length = edge
        shop_level(d, edge, base, 3.95, 3.20, col('8b8b70', 19))
        count = max(2, round(length/3.45)); bw = length/count
        for j in range(count):
            c = a+u*(j+.5)*bw
            for row in range(5):
                y = base+5.85+row*3.45
                h = 2.38 if row < 4 else 1.95
                window(d, c, u, n, y, min(1.75, bw*.56), h,
                       col('b8b296', 7), PANE, 0)
                if row < 3:
                    prism(d, c+n*.12, u, min(2.02, bw*.65), .24,
                          y-h/2-.18, y-h/2-.05, STONE)
            if j < count-1:
                pp = a+u*(j+1)*bw+n*.14
                prism(d, pp, u, .22, .24, base+4.35, base+16.5, col('c5b78e', 7))
        for lo, hi, dep in [(4.17, 4.40, .48), (16.52, 16.86, .56),
                               (20.05, 20.35, .48), (22.75, 23.22, .70)]:
            ribbon(d, edge, base+lo, base+hi, STONE, dep)
        for t in np.arange(.35, length, .58):
            pp = a+u*t+n*.30
            prism(d, pp, u, .18, .24, base+22.50, base+22.75, STONE)
    # Follow the small curved corner already in the map with continuous cornice segments.
    for edge in edges(g, .15):
        if edge[4] > 4: continue
        if BUILDING_UNION.contains(Point((edge[0]+edge[1])/2+edge[3]*.6)): continue
        for lo, hi in [(4.17,4.40), (16.52,16.86), (20.05,20.35), (22.75,23.22)]:
            ribbon(d, edge, base+lo, base+hi, STONE, .52)
    emit_building(patch, 'Affarscentrum_Forum_corner', FORUM, g, base, m, d,
                  [(g, eave, roof)],
                  'Joined Aurakatu/Eerikinkatu corner, warm stone facade, larger vertical windows, cornices, mansard roof and dormers.')


def build(patch):
    retire(patch, TORI_IDS)
    theatre(patch)
    hansa_historic(patch)
    commercial(patch, GOLD, 'Kultatalo', False)
    commercial(patch, STEEL, 'Teraksenkulma', True)
    kop(patch)
    forum(patch)
