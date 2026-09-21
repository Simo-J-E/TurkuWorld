"""Baked window/door placements: one combined mesh per building, no runtime generation.
Landmark profiles are hand-tuned from references. Other facades are estimates.
Edit Assets/Turku/Data/facade-overrides.json to override a building's placement list.
"""
import math,json
import numpy as np
from shapely.geometry import Point
from shapely.geometry.polygon import orient
from unity_serialization import Mesh,ROOT

OVERRIDE_PATH=ROOT/'Assets/Turku/Data/facade-overrides.json'
OVERRIDES=json.loads(OVERRIDE_PATH.read_text()).get('buildings',{}) if OVERRIDE_PATH.exists() else {}

def rectangles(poly):
    for ring in [orient(poly,1).exterior,*orient(poly,1).interiors]:
        p=list(ring.coords)
        yield from zip(p,p[1:])

def placements(feature,g,base,minh,walltop,levels,parent_id,exposed,bounds):
    oid=feature['id']; t=feature['tags'];out=[]
    if oid in OVERRIDES:return inside_boundary(OVERRIDES[oid],bounds)
    profile={'way/9166256':'ict','way/731925812':'educity','way/1212766524':'educity','way/1091291379':'civilcity'}.get(oid)
    if profile:return inside_boundary(landmark_placements(g,base,walltop,levels,profile,exposed),bounds)
    cathedral=parent_id=='way/437169589' or oid=='way/437169589'
    observatory=parent_id=='way/17037200' or oid=='way/17037200'
    tower=oid=='way/364752058';belfry=oid=='way/364975062'
    wallheight=walltop-base-minh
    if wallheight<2 or t.get('building') in ['roof','carport','shed','garage','garages']:return out
    if cathedral:
        if belfry:rows=[(base+56,6.5,2.4,'louver')];spacing=12
        elif tower:rows=[(base+35,1.8,1.0,'arch'),(base+44,5.2,5.2,'clock')];spacing=80
        else:
            wh=min(7,max(2.8,wallheight*.40));bottom=base+minh+max(1.8,wallheight*.30)
            rows=[(bottom,wh,min(2.4,wh*.38),'arch')];spacing=6.8
    elif observatory:
        rows=[(base+1.5,2.5,1.25,'rect')]
        if oid=='way/317221112':rows=[(base+8.5,2.2,1.25,'arch')]
        spacing=4.3
    else:
        count=max(1,min(int(levels),int(wallheight/2.3)))
        floorheight=wallheight/count;spacing=3.3 if floorheight<3.8 else 4.1
        rows=[(base+minh+k*floorheight+max(.85,floorheight*.25),min(1.85,floorheight*.54),1.25,'rect') for k in range(count)]
    if oid=='way/317221112':
        # Curved rotunda: wall-node spacing is shorter than a window, so place by arc
        # length instead of treating each mapping segment as a separate facade.
        ring=orient(g,1).exterior
        for i in range(12):
            d=ring.length*(i+.5)/12;point=ring.interpolate(d)
            aa=ring.interpolate(max(0,d-.15));bb=ring.interpolate(min(ring.length,d+.15))
            u=np.array([bb.x-aa.x,bb.y-aa.y]);u/=np.linalg.norm(u);n=np.array([u[1],-u[0]])
            q=np.array([point.x,point.y])+n*.07
            out.append({'key':f'rotunda:{i}','center':[float(q[0]),base+8.5,float(q[1])],'right':u.tolist(),'width':1.25,'height':2.2,'kind':'arch','basis':'hand-tuned rotunda estimate; exact count/positions unverified'})
        return inside_boundary(out,bounds)
    for pi,p in enumerate([g] if g.geom_type=='Polygon' else list(g.geoms)):
        if p.geom_type!='Polygon':continue
        walls=list(rectangles(p))
        longest=max(range(len(walls)),key=lambda j:math.dist(*walls[j]))
        for wi,(aa,bb) in enumerate(walls):
            a=np.array(aa);b=np.array(bb);length=np.linalg.norm(b-a)
            if length<2.2:continue
            u=(b-a)/length;n=np.array([u[1],-u[0]])
            # Cut faces at the map boundary are not invented street facades.
            if any(abs(a[k]-value)<.01 and abs(b[k]-value)<.01 for k,value in [(0,bounds[0]),(0,bounds[2]),(1,0),(1,bounds[3])]):continue
            count=max(1,int((length-1.3)/spacing))
            for ri,(y,h,w,kind) in enumerate(rows):
                if y+h>walltop-.25:continue
                for col in range(count):
                    distance=length*(col+.5)/count
                    if distance-w/2<.45 or distance+w/2>length-.45:continue
                    q=a+u*distance+n*.04
                    if not bounds[0]+.04<q[0]<bounds[2]-.04 or not .04<q[1]<bounds[3]-.04:continue
                    if not exposed(q,y+h*.5):continue
                    if not cathedral and wi==longest and ri==0 and col==count//2 and minh<.1:continue
                    out.append({'key':f'{pi}:{wi}:{ri}:{col}','center':[round(q[0],4),round(y,4),round(q[1],4)],'right':[round(u[0],7),round(u[1],7)],'width':w,'height':round(h,4),'kind':kind,'basis':'reference-informed landmark estimate' if cathedral or observatory else 'estimated from footprint and storeys'})
            if wi==longest and minh<.1 and not tower and not belfry:
                q=(a+b)/2+n*.04
                if exposed(q,base+1):out.append({'key':f'{pi}:{wi}:door','center':[round(q[0],4),round(base+.03,4),round(q[1],4)],'right':[round(u[0],7),round(u[1],7)],'width':1.25 if not cathedral else 2.2,'height':2.25 if not cathedral else 3.5,'kind':'door','basis':'estimated entrance'})
    return inside_boundary(out,bounds)

def inside_boundary(records,bounds):
    result=[]
    for rec in records:
        c=np.array(rec["center"])[[0,2]];u=np.array(rec["right"]);n=np.array([u[1],-u[0]])
        points=[c+u*t*(rec["width"]/2+.08)+n*d for t in [-1,1] for d in [0,.18]]
        if all(bounds[0]+.005<p[0]<bounds[2]-.005 and .005<p[1]<bounds[3]-.005 for p in points):result.append(rec)
    return result

def landmark_placements(g,base,top,levels,profile,exposed):
    """Reference-informed facade rhythms; NOT measured individual window positions."""
    result=[];floors=max(1,int(levels));fh=(top-base)/floors
    for p in [g] if g.geom_type=='Polygon' else g.geoms:
      for wi,(aa,bb) in enumerate(rectangles(p)):
        a=np.array(aa);b=np.array(bb);length=np.linalg.norm(b-a)
        if length<2:continue
        u=(b-a)/length;n=np.array([u[1],-u[0]])
        spacing=1.65 if profile=='ict' else 2.6 if profile=='educity' else 3.8
        cols=max(1,int(length/spacing));cell=length/cols
        for row in range(floors):
          for col in range(cols):
            q=a+u*(col+.5)*cell+n*.065
            y=base+row*fh+.25;h=fh-.5
            if not exposed(q,y+h*.5):continue
            result.append({'key':f'{profile}:{wi}:{row}:{col}', 'center':[float(q[0]),y,float(q[1])], 'right':u.tolist(), 'width':cell*.96,'height':h,'kind':profile,'row':row,'column':col,'basis':'reference-informed estimated facade, exact openings unverified'})
    return result

def mesh_from_records(records):
    mesh=Mesh()
    for rec in records:
        c=np.array(rec['center']);u=np.array([rec['right'][0],0,rec['right'][1]])
        u/=np.linalg.norm(u);n=np.array([u[2],0,-u[0]]);up=np.array([0,1,0])
        w=rec['width'];h=rec['height'];kind=rec['kind']
        def point(x,y,d):return c+u*x+up*y+n*d
        def quad(x0,y0,x1,y1,col,depth):
            mesh.quad(point(x0,y0,depth),point(x0,y1,depth),point(x1,y1,depth),point(x1,y0,depth),col,[(0,0),(0,1),(1,1),(1,0)])
        frame=(.79,.77,.70,22/32);glass=(.20,.29,.34,21/32);door=(.28,.23,.18,23/32)
        if kind in ['ict','educity','civilcity']:
            row=rec.get('row',0);column=rec.get('column',0)
            if kind=='ict':
                # Copper-toned screens, horizontal glass bands and silver structural ribs.
                quad(-w/2,0,w/2,h,(.48,.36,.30,5/32),.01)
                quad(-w/2+.06,h*.40,w/2-.06,h*.75,(.33,.47,.52,21/32),.04)
                quad(-w/2-.03,0,-w/2+.04,h,(.65,.71,.73,19/32),.07)
            elif kind=='educity':
                # Exterior reference: dark masonry and staggered square windows.
                quad(-w/2,0,w/2,h,(.34,.32,.29,2/32),.01)
                factor=[.40,.76,.57,.85][(row*3+column)%4]
                ww=min(w*.84,h*.76)*factor
                yy=.3+((column+row)%3)*.32
                xx=((column+row)%2-.5)*w*.12
                quad(xx-ww/2,yy,xx+ww/2,yy+ww,(.29,.42,.48,21/32),.045)
            else:
                copper=[(.70,.43,.26),(.54,.33,.23),(.77,.54,.37)][(row+column)%3]
                quad(-w/2,0,w/2,h,(*copper,4/32),.015)
                quad(-w*.2,.05,w*.1,h-.04,(.31,.43,.49,21/32),.045)
                quad(w*.16,0,w*.34,h,(.30,.26,.22,5/32),.03)
            continue
        if kind=='clock':
            center=point(0,h/2,.03);r=w/2
            for i in range(32):
                a=i*math.tau/32;b=(i+1)*math.tau/32
                mesh.tri(center,point(math.cos(b)*r,h/2+math.sin(b)*r,.03),point(math.cos(a)*r,h/2+math.sin(a)*r,.03),(.16,.20,.21,24/32),[(.5,.5),(.5+math.cos(b)*.5,.5+math.sin(b)*.5),(.5+math.cos(a)*.5,.5+math.sin(a)*.5)])
        elif kind in ['arch','louver']:
            from shapely.geometry import Polygon,box
            from shapely.ops import unary_union
            import mapbox_earcut
            def arch(scale):
                ww=w*scale;hh=h*scale;yy=(h-hh)/2
                pts=[(-ww/2,yy),(-ww/2,yy+hh*.68)]
                pts += [(-ww/2*(1-t)**.7,yy+hh*(.68+.32*t)) for t in np.linspace(0,1,5)[1:]]
                pts += [(ww/2*(t)**.7,yy+hh*(1-.32*t)) for t in np.linspace(0,1,5)[1:]]
                pts += [(ww/2,yy)]
                return Polygon(pts)
            outer=arch(1);inner=arch(.88)
            bars=box(-.035,0,.035,h) if kind=='arch' else unary_union([box(-w,yy,w,yy+.075) for yy in np.arange(.25,h*.67,.32)])
            frame_shape=outer.difference(inner).union(inner.intersection(bars))
            pane_shape=inner.difference(bars)
            def emit_shape(g,col):
                for poly in [g] if g.geom_type=='Polygon' else g.geoms:
                    if poly.geom_type!='Polygon' or poly.area<1e-7:continue
                    rings=[np.array(poly.exterior.coords)[:-1]]+[np.array(r.coords)[:-1] for r in poly.interiors]
                    pts=np.concatenate(rings);ends=np.cumsum([len(r) for r in rings]).astype('uint32')
                    for ii in mapbox_earcut.triangulate_float64(pts.astype('float64'),ends).reshape(-1,3):
                        pp=pts[ii];aa,bb,cc=[point(x,y,.03) for x,y in pp]
                        if np.dot(np.cross(bb-aa,cc-aa),n)<0:bb,cc=cc,bb
                        mesh.tri(aa,bb,cc,col)
            emit_shape(frame_shape,(.62,.58,.49,22/32))
            emit_shape(pane_shape,glass if kind=='arch' else (.17,.20,.20,23/32))
        else:
            # One explicitly placed panel per opening. Its UV-local glass/frame pattern
            # never repeats across the wall, uses two triangles and cannot depth-fight.
            quad(-w/2,0,w/2,h,door[:3]+(26/32,) if kind=='door' else frame[:3]+(25/32,),.03)
        # Subtle projecting sill, two faces only; no per-opening collision.
        if kind not in ['clock','door']:
            mesh.quad(point(-w/2-.075,-.05,.0),point(-w/2-.075,-.05,.13),point(w/2+.075,-.05,.13),point(w/2+.075,-.05,.0),frame)
    return mesh
