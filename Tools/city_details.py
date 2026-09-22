"""Saved city details. Footprints are OSM; furniture dimensions/layout are estimates.
No source photographs or proprietary map tiles are copied into assets.
"""
import json,math
import numpy as np
from shapely.geometry import shape,Polygon,Point,LineString,box,mapping
from shapely.ops import unary_union
from shapely.affinity import rotate,translate
from unity_serialization import ROOT,Mesh,write,meta
SOURCE=json.loads((ROOT/'Assets/Turku/Data/street-details-source.json').read_text())['features']
MARKET=shape(next(f['geometry'] for f in SOURCE if f['id']=='way/621404185'))
PARKING=unary_union([shape(f['geometry']) for f in SOURCE if f['tags'].get('amenity')=='parking'])
PAVILIONS={'relation/14465618','relation/14465620','way/1086675770','way/991888495','way/1103210429','way/1136104931','way/1156832454'}
# Reference-informed finishes. Geometry dimensions remain estimates unless an OSM tag says otherwise.
BUILDING_TAGS={
 'way/1212766524':{'name':'EduCity main volume','building:levels':'7','height':'28','roof:shape':'flat','building:material':'brick','building:colour':'#58534d','roof:colour':'#454b4d'},
 'way/1091291379':{'name':'CivilCity - Wartsila offices','height':'32.8','building:colour':'#aa6947','building:material':'concrete'},
 'way/731925812':{'height':'28','name':'EduCity - Turku AMK','building:material':'brick','building:colour':'#58534d','roof:shape':'flat','roof:colour':'#454b4d'},
 'way/9166256':{'height':'23.8','building:colour':'#b5c2c8','building:material':'metal','roof:colour':'#48535b'},
 'way/315992675':{'name':'Lemminkaisenkatu 30 - Turku AMK','building:levels':'3','building:material':'brick','building:colour':'#985f49','roof:shape':'flat'},
}

def add_details(api):
 A=api;scene=A['scene'];height=A['height'];ground=A['ground'];surface=A['surface'];sides=A['sides'];boxmesh=A['boxmesh'];cylinder=A['cylinder'];save=A['save_mesh'];bounds=A['boundary'];polygons=A['polygons'];stats=A['stats'];buildings=A['building_union'];roadunion=A['roadunion']
 group=scene.go('Kauppatori - pavilions stalls and furniture',A['categories']['Props'])
 record={'basis':'OSM footprints; dimensions and stall/furniture arrangement estimated; pavilion form informed by architect photographs','market_osm_id':'way/621404185','pavilions':[],'stalls':[],'parking':[],'crossings':[]}
 def col(h,s):return (*A['color'](h)[:3],s/32)
 def emit(mesh,name,parent=group,collision=True):return save(mesh,'Detail_'+name,parent,collider=collision)
 def slab(mesh,p,b,t,c):
  sides(mesh,p,b,t,c);surface(mesh,p,t,c)
  under=Mesh();surface(under,p,b,c)
  for k in range(0,len(under.indices),3):under.indices[k+1],under.indices[k+2]=under.indices[k+2],under.indices[k+1]
  for v in under.vertices:v[3:6]=[-x for x in v[3:6]]
  mesh.append(under)
 # Three rounded pavilions: low metal canopy, timber core and glazed retail wall.
 allp=[]
 for oid in ['relation/14465618','relation/14465620','way/1086675770']:
  f=next(f for f in A['bykind']['buildings'] if f['id']==oid)
  for j,p0 in enumerate(polygons(f['g'])):
   p=Polygon(p0.exterior).simplify(.05);allp.append(p);base=max(height(x,z) for x,z in p.exterior.coords)+.08
   core=p.buffer(-2,join_style=1);m=Mesh()
   slab(m,p,base+3.85,base+4.15,col('d2d5d3',5))
   slab(m,p.buffer(-4),base+4.15,base+5.05,col('afb5b3',5))
   surface(m,core,base+.06,col('8c8c83',15))
   # Timber cladding covers the rear third; glass mullions around the remainder.
   for pp in polygons(core):
    ring=pp.exterior;N=max(12,int(ring.length/1.1))
    for k in range(N):
     q=ring.interpolate(k/N,normalized=True)
     cylinder(m,q.x,base,q.y,.035,3.85,col('3d4445',19),4)
    cc=pp.centroid
    wood=pp.intersection(box(cc.x,-1e5,1e5,1e5))
    sides(m,pp.difference(wood),base,base+3.86,col('566c74',6))
    sides(m,wood,base,base+3.86,col('b48654',3))
   emit(m,'Kauppatori_Pavilion_'+oid.replace('/','_')+'_'+str(j))
   record['pavilions'].append({'source':oid,'base':base,'canopy_top':base+4.15,'maximum_height_m':5.05,'footprint':mapping(p)})
 # Preserve the mapped stage outline; open space below its canopy.
 stage=next(f['g'] for f in A['bykind']['buildings'] if f['id']=='way/1136104931');m=Mesh();base=height(stage.centroid.x,stage.centroid.y)
 slab(m,stage,base,base+.24,col('ab855f',3));slab(m,stage,base+3.5,base+3.72,col('b49570',3))
 for p in polygons(stage):
  for x,z in list(p.minimum_rotated_rectangle.exterior.coords)[:4]:
   if stage.buffer(.05).contains(Point(x,z)):cylinder(m,x,base+.24,z,.12,3.3,col('8c6949',3),6)
 emit(m,'Market_stage')
 # Stalls run along the square's own street grid. Broad central and perimeter aisles stay clear.
 angle=34.5;center=np.array(MARKET.centroid.coords[0]);a=math.radians(angle);u=np.array([math.cos(a),math.sin(a)]);v=np.array([-u[1],u[0]])
 forbidden=unary_union(allp+[stage,buildings]).buffer(3)
 for row in [-22,-8,8,22]:
  for column in [-30,-18,-6,6,18,30]:
   c=center+u*column+v*row;p=rotate(box(-2.5,-1.7,2.5,1.7),angle,origin=(0,0));p=translate(p,*c)
   if not MARKET.buffer(-12).contains(p) or p.intersects(forbidden):continue
   y=max(height(x,z) for x,z in p.exterior.coords)+.08;m=Mesh();i=len(record['stalls']);tint=col(['e5dfca','d8b258','9b4a40','597b66'][i%4],29)
   ps=list(p.exterior.coords)[:4]
   ridgeA=c-u*2.6;ridgeB=c+u*2.6
   # Canopy top triangulation uses the ridge line, then a reversed underside.
   roof=Mesh()
   for sign in [-1,1]:
    aa=c-u*2.6+v*1.8*sign;bb=c+u*2.6+v*1.8*sign
    roof.quad((aa[0],y+2.45,aa[1]),(ridgeA[0],y+3.05,ridgeA[1]),(ridgeB[0],y+3.05,ridgeB[1]),(bb[0],y+2.45,bb[1]),tint)
   for k in range(0,len(roof.indices),3):
    ii=roof.indices[k:k+3];vv=[roof.vertices[q] for q in ii]
    if vv[0][4]<0:roof.indices[k+1],roof.indices[k+2]=roof.indices[k+2],roof.indices[k+1]
   m.append(roof)
   for k in range(0,len(roof.indices),3):
    vv=[roof.vertices[q] for q in roof.indices[k:k+3]];m.tri(vv[2][:3],vv[1][:3],vv[0][:3],tint)
   for x,z in ps:cylinder(m,x,y,z,.045,2.45,col('464f4b',19),4)
   table=translate(rotate(box(-2.2,-.45,2.2,.45),angle,origin=(0,0)),*(c-v*.7));slab(m,table,y+.86,y+1,col('957450',3))
   for offset in [-1.5,-.5,.5,1.5]:
    q=c+u*offset-v*.7;crate=translate(rotate(box(-.43,-.35,.43,.35),angle,origin=(0,0)),*q)
    slab(m,crate,y+1,y+1.22,col('ad8459',3));surface(m,crate.buffer(-.07),y+1.24,col(['b95336','8a9a42','cbaf53'][i%3],0))
   emit(m,f'Market_stall_{i:02}');record['stalls'].append({'center':[float(c[0]),y,float(c[1])],'footprint':mapping(p),'estimated':True})
 # Existing mapped planters and benches; do not insert walls through routes.
 furniture=Mesh()
 for f in SOURCE:
  g=shape(f['geometry']);t=f['tags']
  if not g.intersects(MARKET.buffer(8)):continue
  if t.get('man_made')=='planter' and g.area>1:
   y=height(g.centroid.x,g.centroid.y);slab(furniture,g,y,y+.48,col('6c7070',15));surface(furniture,g.buffer(-.3),y+.49,col('506d3e',14))
  if t.get('amenity')=='bench' and g.geom_type=='Point' and not forbidden.contains(g):
   y=height(g.x,g.y);boxmesh(furniture,(g.x,y+.46,g.y),(1.7,.12,.5),col('a78662',3));boxmesh(furniture,(g.x,y+.78,g.y+.23),(1.7,.55,.08),col('a78662',3))
   for off in [-.6,.6]:boxmesh(furniture,(g.x+off,y+.23,g.y),(.09,.46,.46),col('42494a',19))
 emit(furniture,'Market_benches_planters')
 # Parking polygons get an asphalt skin and individual bay marks. All markings are estimates.
 marking=Mesh();car_meshes={};park_count=0
 for f in SOURCE:
  t=f['tags'];g=shape(f['geometry'])
  if t.get('amenity')!='parking' or g.area<65:continue
  g=g.difference(buildings.buffer(.4)).difference(A['water']).intersection(bounds.buffer(-.3))
  if g.is_empty:continue
  for p in polygons(g):
   if p.area<65:continue
   r=np.array(p.minimum_rotated_rectangle.exterior.coords)[:4];d=np.roll(r,-1,axis=0)-r;u=d[np.argmax(np.linalg.norm(d,axis=1))];u/=np.linalg.norm(u);v=np.array([-u[1],u[0]]);c=np.array(p.centroid.coords[0]);local=(r-c)@np.array([u,v]).T
   bays=0
   for yy in np.arange(local[:,1].min()+3,local[:,1].max()-2,16):
    for xx in np.arange(local[:,0].min()+1.5,local[:,0].max()-1.5,2.65):
     q=c+u*xx+v*yy;bay=Polygon([q+u*dx+v*dz for dx,dz in [(-1.2,-2.4),(1.2,-2.4),(1.2,2.4),(-1.2,2.4)]])
     if not p.buffer(-.2).contains(bay) or bay.intersects(roadunion):continue
     for side in [-1,1]:
      ll=LineString([q+u*1.25*side-v*2.5,q+u*1.25*side+v*2.5]).buffer(.045,cap_style=2);ground.surface(marking,ll,col('dfdfcf',0),surface,lift=.055)
     bays+=1
     # Sparse parked cars, outside circulation aisles, grouped into small spatial chunks.
     if bays%5==1:
      key=(int(q[0]//128),int(q[1]//128));cm=car_meshes.setdefault(key,Mesh());y=height(*q)+.06
      body=Polygon([q+u*dx+v*dz for dx,dz in [(-.85,-2),(.85,-2),(.85,2),(-.85,2)]]);slab(cm,body,y+.3,y+.95,col(['8a4140','697c82','b9bcb5','363e46'][bays%4],19));cabin=Polygon([q+u*dx+v*dz for dx,dz in [(-.73,-1.05),(.73,-1.05),(.73,.95),(-.73,.95)]]);slab(cm,cabin,y+.95,y+1.5,col('536672',6))
      # Four visible low-poly tires support the body; no floating car boxes.
      for longitudinal in [-1.3,1.3]:
       for side in [-1,1]:
        hub=q+v*longitudinal+u*.84*side;wc=np.array([hub[0],y+.31,hub[1]])
        axle=np.array([u[0],0,u[1]])*.14;forward=np.array([v[0],0,v[1]])
        for k in range(10):
         aa=k*math.tau/10;bb=(k+1)*math.tau/10
         va=forward*math.cos(aa)*.31+np.array([0,math.sin(aa)*.31,0]);vb=forward*math.cos(bb)*.31+np.array([0,math.sin(bb)*.31,0])
         cm.quad(wc-axle+va,wc+axle+va,wc+axle+vb,wc-axle+vb,col('292c2b',0))
         cm.tri(wc+axle,wc+axle+vb,wc+axle+va,col('414745',19));cm.tri(wc-axle,wc-axle+va,wc-axle+vb,col('414745',19))
   if bays:record['parking'].append({'source':f['id'],'estimated_bays':bays});park_count+=bays
 emit(marking,'Parking_bay_paint',A['categories']['Streets'],False)
 for key,m in car_meshes.items():emit(m,f'Parked_cars_{key[0]}_{key[1]}',A['chunk_parent']('Props',key[0]*128,key[1]*128))
 # Center lines follow mapped road axes; crossings only at mapped crossing nodes.
 markings=Mesh();road_candidates=[(f,w,p) for f,w,p in A['roads'] if f['tags']['highway'] in ['trunk','secondary','tertiary','residential','unclassified'] and w>=6]
 asphalt=next(g for cls,g,t in A['road_layers'] if cls=='asphalt')
 for f,w,p in road_candidates:
  if f['tags'].get('oneway')=='yes':continue
  for l in A['lines'](f['g']):
   if l.length<18:continue
   for d in np.arange(7,l.length-5,8):
    aa=l.interpolate(d);bb=l.interpolate(min(d+3,l.length));line=LineString([aa,bb]).buffer(.06,cap_style=2).intersection(asphalt)
    ground.surface(markings,line,col('d5d7d0',0),surface,lift=.053)
 for f in SOURCE:
  if f['tags'].get('highway')!='crossing':continue
  q=shape(f['geometry']);near=[(r,w,p) for r,w,p in road_candidates if r['g'].distance(q)<2.2]
  if not near:continue
  r,w,p=min(near,key=lambda a:a[0]['g'].distance(q));l=min(A['lines'](r['g']),key=lambda l:l.distance(q));d=l.project(q);c=np.array(l.interpolate(d).coords[0]);a=np.array(l.interpolate(max(0,d-.6)).coords[0]);b=np.array(l.interpolate(min(l.length,d+.6)).coords[0]);u=b-a
  if np.linalg.norm(u)<.01:continue
  u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
  # Zebra bands run ACROSS the carriageway and repeat along travel direction.
  # The previous version did the opposite, so crossings looked like lane markings.
  for along in np.arange(-1.65,1.66,.75):
   mid=c+u*along
   stripe=Polygon([mid+u*dx+v*dz for dx,dz in [(-.24,-w/2+.18),(.24,-w/2+.18),(.24,w/2-.18),(-.24,w/2-.18)]]).intersection(asphalt)
   ground.surface(markings,stripe,col('e2e3d9',0),surface,lift=.055)
  record['crossings'].append(f['id'])
 emit(markings,'Street_lane_and_crossing_paint',A['categories']['Streets'],False)
 stats['market_stalls']=len(record['stalls']);stats['market_pavilions']=len(record['pavilions']);stats['marked_parking_bays']=park_count;stats['marked_crossings']=len(record['crossings'])

 # --- Focused 0.3.1 fixes requested from the in-game review -----------------
 # 1) Aura river boats: OSM maps these as building=ship polygons. They must sit
 # at the waterline and read as hulls, not as little houses on the terrain.
 boats=[]
 for f in A['bykind']['buildings']:
  if f['tags'].get('building')!='ship':continue
  for p0 in polygons(f['g']):
   p=Polygon(p0.exterior).simplify(.03);r=np.array(p.minimum_rotated_rectangle.exterior.coords)[:4]
   edges=np.roll(r,-1,axis=0)-r;lens=np.linalg.norm(edges,axis=1);u=edges[int(np.argmax(lens))];u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
   c=np.array(p.centroid.coords[0]);local=(r-c)@np.array([u,v]).T;L=max(local[:,0])-min(local[:,0]);B=max(local[:,1])-min(local[:,1])
   # Tapered five-point hull, low cabin and open restaurant deck.
   pts=[c+u*(-L*.48)+v*(-B*.45),c+u*(L*.25)+v*(-B*.47),c+u*(L*.49),c+u*(L*.25)+v*(B*.47),c+u*(-L*.48)+v*(B*.45)]
   hull=Polygon(pts).intersection(p.buffer(.9));waterline=.35;deck=1.05;m=Mesh()
   sides(m,hull,-.55,deck,col('4d5557',19));surface(m,hull,deck,col('8b7862',3))
   cabin=Polygon([c+u*dx+v*dz for dx,dz in [(-L*.28,-B*.30),(L*.08,-B*.30),(L*.08,B*.30),(-L*.28,B*.30)]]).intersection(hull.buffer(-.25))
   if not cabin.is_empty:
    sides(m,cabin,deck,deck+2.25,col('d5d0c3',5));surface(m,cabin,deck+2.25,col('656b6a',19))
    # Dark window band keeps the cabin visually low instead of house-like.
    sides(m,cabin.buffer(.025),deck+.7,deck+1.65,col('40545c',21))
   # Simple railing and mast. The bow remains open so the silhouette is boat-like.
   rail=hull.boundary.buffer(.035,cap_style=2).intersection(hull.buffer(.06))
   sides(m,rail,deck+.72,deck+.80,col('c8c8bd',19))
   cylinder(m,c[0]-u[0]*L*.08,deck,c[1]-u[1]*L*.08,.07,3.3,col('5b6261',19),7)
   emit(m,'Aura_boat_'+f['id'].replace('/','_'),A['categories']['Water'])
   boats.append({'source':f['id'],'center':[float(c[0]),waterline,float(c[1])],'length_estimate_m':float(L),'beam_estimate_m':float(B)})
 record['river_boats']=boats;stats['river_boats']=len(boats)

 # 2) Grounded Föli bus stops. All posts and shelter supports start at the sampled
 # walking surface (or a bridge deck), preventing the floating-stop problem.
 def stop_y(x,z):
  y=height(x,z)
  for bd in A.get('bridge_defs',[]):
   if bd['full_polygon'].contains(Point(x,z)):y=bd['deck'](x,z)
  return y
 def rotated_box(center,u,v,hl,hw):
  return Polygon([center+u*dx+v*dz for dx,dz in [(-hl,-hw),(hl,-hw),(hl,hw),(-hl,hw)]])
 stop_records=[]
 road_lines=[]
 for rf,w,rp in A['roads']:
  for ll in A['lines'](rf['g']):road_lines.append(ll)
 for f in SOURCE:
  t=f['tags'];g=shape(f['geometry'])
  if t.get('highway')!='bus_stop' or g.geom_type!='Point' or not bounds.buffer(-.15).contains(g):continue
  q=np.array([g.x,g.y]);nearest=min(road_lines,key=lambda ll:ll.distance(g)) if road_lines else None
  if nearest and nearest.length>.3:
   d=nearest.project(g);aa=np.array(nearest.interpolate(max(0,d-.5)).coords[0]);bb=np.array(nearest.interpolate(min(nearest.length,d+.5)).coords[0]);u=bb-aa
   if np.linalg.norm(u)<.01:u=np.array([1.,0.])
   u/=np.linalg.norm(u)
  else:u=np.array([1.,0.])
  v=np.array([-u[1],u[0]]);y=stop_y(*q);m=Mesh()
  cylinder(m,q[0],y,q[1],.045,2.45,col('4c5554',19),7)
  # Föli-style bright yellow-green stop plate, kept simple and readable from distance.
  boxmesh(m,(q[0],y+2.28,q[1]),(.48,.38,.08),col('d3db3e',5))
  has_shelter=t.get('shelter')=='yes'
  if has_shelter:
   # Put the shelter just behind the stop point. Low slab walls are anchored at y.
   sc=q+v*1.25;roof=rotated_box(sc,u,v,1.7,.72);slab(m,roof,y+2.25,y+2.38,col('5f696a',19))
   back=LineString([sc-u*1.62+v*.62,sc+u*1.62+v*.62]).buffer(.035,cap_style=2);sides(m,back,y+.05,y+2.2,col('617a82',21))
   for off in [-1.55,1.55]:
    pp=sc+u*off+v*.58;cylinder(m,pp[0],y,pp[1],.055,2.28,col('535b5c',19),6)
   if t.get('bench')=='yes':
    seat=rotated_box(sc-v*.05,u,v,1.05,.22);slab(m,seat,y+.46,y+.57,col('8a735b',3))
  emit(m,'Bus_stop_'+f['id'].replace('/','_'),A['categories']['Props'])
  stop_records.append({'source':f['id'],'name':t.get('name'),'ground_y':float(y),'shelter':has_shelter})
 record['bus_stops']=stop_records;stats['bus_stops']=len(stop_records)

 # 3) Kupittaanpuisto traffic town. The source has the actual traffic-town outline,
 # miniature houses and crossing nodes, but the tiny internal streets are not tagged
 # as ordinary roads. Add a restrained asphalt loop/network instead of a blank lawn.
 traffic_feature=next((f for f in A['bykind']['parks'] if f['id']=='way/524659900'),None)
 traffic_record={}
 if traffic_feature:
  traffic=traffic_feature['g'];tm=Mesh();mini=[]
  inner=traffic.buffer(-5.0)
  lane=inner.boundary.buffer(1.22,cap_style=1,join_style=1).intersection(traffic) if not inner.is_empty else traffic.boundary.buffer(1.22)
  crossing_pts=[shape(f['geometry']) for f in SOURCE if f['tags'].get('highway')=='crossing' and traffic.contains(shape(f['geometry']))]
  # Connect each crossing to its two nearest neighbours; keep only short links so the
  # result stays street-like rather than becoming a dense spider web.
  links=[]
  for i,q in enumerate(crossing_pts):
   near=sorted(((q.distance(r),j,r) for j,r in enumerate(crossing_pts) if j!=i),key=lambda x:x[0])[:2]
   for dist,j,r in near:
    if dist<=19:
     a,b=sorted((i,j));links.append((a,b))
  for a,b in sorted(set(links)):
   lane=lane.union(LineString([crossing_pts[a],crossing_pts[b]]).buffer(1.18,cap_style=1,join_style=1))
  lane=lane.intersection(traffic)
  ground.surface(tm,lane,col('5f6769',0),surface,lift=.052)
  # Tiny wooden houses shown in the real traffic park are kept low and simple.
  for bf in A['bykind']['buildings']:
   if bf['tags'].get('building')!='miniature' or not bf['g'].intersects(traffic):continue
   bp=bf['g'];yy=max(height(x,z) for p0 in polygons(bp) for x,z in p0.exterior.coords);sides(tm,bp,yy,yy+1.75,col('9b684c',3));surface(tm,bp,yy+1.75,col('404747',19));mini.append(bf['id'])
  emit(tm,'Kupittaa_traffic_town',A['categories']['Props'])
  traffic_record={'outline':'way/524659900','crossing_nodes':len(crossing_pts),'miniature_houses':mini}
 record['kupittaa_traffic_town']=traffic_record

 # 3b) Kupittaa skating loop. OSM's long narrow grass island way/1234891558 has a
 # perimeter of about 494 m and sits beside the mapped skating-rink facilities, matching
 # the city's roughly 500 m skating loop. Render a simple asphalt loop around that island.
 skate_feature=next((f for f in A['bykind']['parks'] if f['id']=='way/1234891558'),None)
 if skate_feature:
  skate=skate_feature['g'].boundary.buffer(2.0,cap_style=1,join_style=1).intersection(bounds.buffer(-.3))
  sm=Mesh();ground.surface(sm,skate,col('5b6264',0),surface,lift=.054)
  emit(sm,'Kupittaa_skating_loop',A['categories']['Streets'],False)
  record['kupittaa_skating_loop']={'source':'way/1234891558','centerline_estimate_m':float(skate_feature['g'].length),'surface':'asphalt'}
  stats['kupittaa_skating_loop_m']=round(float(skate_feature['g'].length),1)

 # 4) Marilyn/Vegas at Eerikinkatu 19 are in the Centrum block. Keep the mass simple,
 # but make the street corner read as a real commercial/nightclub frontage: flat dark
 # ground floor, glazing, two recessed-looking portals and canopies instead of a generic house.
 centrum=next((f for f in A['bykind']['buildings'] if f['id']=='way/90088627'),None)
 if centrum:
  from shapely.geometry.polygon import orient
  cm=Mesh();poly=max(polygons(centrum['g']),key=lambda p:p.area);pc=np.array(poly.centroid.coords[0]);base=max(height(x,z) for x,z in segmentize(poly.exterior,8).coords)
  named=[rf['g'] for rf,w,rp in A['roads'] if rf['tags'].get('name') in ['Eerikinkatu','Kristiinankatu']]
  street=unary_union(named) if named else LineString()
  frontage=[]
  ring=orient(poly,1).exterior;pts=list(ring.coords)
  for aa,bb in zip(pts,pts[1:]):
   a=np.array(aa);b=np.array(bb);L=np.linalg.norm(b-a)
   if L<3:continue
   mid=(a+b)/2
   if street.is_empty or street.distance(Point(*mid))>15:continue
   u=(b-a)/L;n=np.array([u[1],-u[0]]);a2=a+n*.10;b2=b+n*.10
   cm.quad((a2[0],base+.05,a2[1]),(a2[0],base+4.05,a2[1]),(b2[0],base+4.05,b2[1]),(b2[0],base+.05,b2[1]),col('25292a',19))
   # Continuous horizontal glazing band, matching the low modern frontage feel.
   cm.quad((a2[0],base+1.0,a2[1]),(a2[0],base+2.85,a2[1]),(b2[0],base+2.85,b2[1]),(b2[0],base+1.0,b2[1]),col('33464f',21))
   frontage.append((a,b,u,n,L))
  # Address reference from Eerikinkatu 19; project to nearest authored street frontage.
  target=np.array([-21.53,625.28])
  if frontage:
   a,b,u,n,L=min(frontage,key=lambda e:LineString([e[0],e[1]]).distance(Point(*target)))
   line=LineString([a,b]);d=line.project(Point(*target));center=np.array(line.interpolate(d).coords[0])+n*.16
   for idx,shift in enumerate([-2.4,2.4]):
    cc=center+u*shift;w=2.6
    left=cc-u*w/2;right=cc+u*w/2
    cm.quad((left[0],base+.02,left[1]),(left[0],base+3.0,left[1]),(right[0],base+3.0,right[1]),(right[0],base+.02,right[1]),col('16191a',23))
    # Small projecting canopy and a distinct sign panel for the two entrances.
    y=base+3.15;p1=cc-u*1.6;p2=cc+u*1.6
    cm.quad((p1[0],y,p1[1]),(p1[0]+n[0]*1.0,y,p1[1]+n[1]*1.0),(p2[0]+n[0]*1.0,y,p2[1]+n[1]*1.0),(p2[0],y,p2[1]),col('555b5c',19))
    signcol=col('b5487b' if idx==0 else '7760a8',5)
    cm.quad((left[0],base+3.22,left[1]),(left[0],base+3.72,left[1]),(right[0],base+3.72,right[1]),(right[0],base+3.22,right[1]),signcol)
  emit(cm,'Marilyn_Vegas_Centrum_frontage',A['categories']['Props'])
  record['marilyn_vegas']={'building':'way/90088627','address':'Eerikinkatu 19','basis':'simplified reference-informed street frontage'}

 # Solid map-cut fascia and visible guard at the exact playable boundary; no outside landmarks.
 m=Mesh();edge=LineString(bounds.exterior.coords)
 for l in A['lines'](edge):
  ps=list(A['segmentize'](l,6).coords)
  for aa,bb in zip(ps,ps[1:]):
   ya=height(*aa);yb=height(*bb)
   m.quad((aa[0],-12,aa[1]),(aa[0],ya+.05,aa[1]),(bb[0],yb+.05,bb[1]),(bb[0],-12,bb[1]),col('565c56',15))
   m.quad((bb[0],-12,bb[1]),(bb[0],yb+.05,bb[1]),(aa[0],ya+.05,aa[1]),(aa[0],-12,aa[1]),col('565c56',15))
 # Thin, explicit parapet instead of an invisible walk-off; clipped buildings already cap at boundary.
 inner=bounds.buffer(-.12).difference(bounds.buffer(-.42));sides(m,inner,lambda x,z:height(x,z),lambda x,z:height(x,z)+1.15,col('6d7775',15));surface(m,inner,lambda x,z:height(x,z)+1.15,col('6d7775',15),spacing=6)
 emit(m,'Map_boundary_fascia',A['categories']['Boundary'])
 write('Assets/Turku/Data/city-detail-placements.json',json.dumps(record,ensure_ascii=False,indent=2));meta('Assets/Turku/Data/city-detail-placements.json','TextScriptImporter')
