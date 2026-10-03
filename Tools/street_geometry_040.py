"""Mapped road markings and Finnish-style signs. Inferred pole positions are recorded."""
from citykit import *

# Original pixel lettering, kept as geometry so signs need no font/package downloads.
FONT={}
rows={
'A':'01110 10001 10001 11111 10001 10001 10001','B':'11110 10001 10001 11110 10001 10001 11110','C':'01111 10000 10000 10000 10000 10000 01111','D':'11110 10001 10001 10001 10001 10001 11110','E':'11111 10000 10000 11110 10000 10000 11111','F':'11111 10000 10000 11110 10000 10000 10000','G':'01111 10000 10000 10111 10001 10001 01111','H':'10001 10001 10001 11111 10001 10001 10001','I':'11111 00100 00100 00100 00100 00100 11111','J':'00111 00010 00010 00010 10010 10010 01100','K':'10001 10010 10100 11000 10100 10010 10001','L':'10000 10000 10000 10000 10000 10000 11111','M':'10001 11011 10101 10101 10001 10001 10001','N':'10001 11001 11001 10101 10011 10011 10001','O':'01110 10001 10001 10001 10001 10001 01110','P':'11110 10001 10001 11110 10000 10000 10000','Q':'01110 10001 10001 10001 10101 10010 01101','R':'11110 10001 10001 11110 10100 10010 10001','S':'01111 10000 10000 01110 00001 00001 11110','T':'11111 00100 00100 00100 00100 00100 00100','U':'10001 10001 10001 10001 10001 10001 01110','V':'10001 10001 10001 10001 01010 01010 00100','W':'10001 10001 10001 10101 10101 11011 10001','X':'10001 01010 01010 00100 01010 01010 10001','Y':'10001 01010 01010 00100 00100 00100 00100','Z':'11111 00001 00010 00100 01000 10000 11111','0':'01110 10011 10101 10101 11001 10001 01110','1':'00100 01100 00100 00100 00100 00100 01110','2':'01110 10001 00001 00010 00100 01000 11111','3':'11110 00001 00001 01110 00001 00001 11110','4':'00010 00110 01010 10010 11111 00010 00010','5':'11111 10000 10000 11110 00001 00001 11110','6':'01110 10000 10000 11110 10001 10001 01110','7':'11111 00001 00010 00100 01000 01000 01000','8':'01110 10001 10001 01110 10001 10001 01110','9':'01110 10001 10001 01111 00001 00001 01110','-':'00000 00000 00000 11111 00000 00000 00000',' ':'00000 00000 00000 00000 00000 00000 00000'}
FONT={k:v.split() for k,v in rows.items()}
def lettering(m,text,c,u,width,height0,colour):
 text=text.upper().translate(str.maketrans({'Ä':'A','Ö':'O','Å':'A','É':'E'}));unit=min(width/max(1,len(text)*6-1),height0/7);total=(len(text)*6-1)*unit;c=np.array(c);u=np.array(u)
 for a,ch in enumerate(text):
  for j,row in enumerate(FONT.get(ch,FONT[' '])):
   for k,bit in enumerate(row):
    if bit=='1':
     q=c+np.array([u[0],0,u[1]])*((a*6+k+.5)*unit-total/2)+[0,(3-j)*unit,0]
     panel(m,q,u,unit*1.02,unit*1.02,colour)

def facepoly(m,coords,c,u,colour,offset=0):
 u=np.array([u[0],0,u[1]]);up=np.array([0,1,0]);normal=np.cross(up,u);c=np.array(c)+normal*offset
 p=Polygon(coords);a=np.array(p.exterior.coords)[:-1].astype(float)
 for ids in mapbox_earcut.triangulate_float64(a,np.array([len(a)],np.uint32)).reshape(-1,3):
  pts=[c+u*a[i,0]+up*a[i,1] for i in ids];m.tri(*pts,colour);m.tri(*reversed(pts),colour)
def disc(m,c,u,r,colour,offset=0,n=32):facepoly(m,[(math.cos(i*math.tau/n)*r,math.sin(i*math.tau/n)*r) for i in range(n)],c,u,colour,offset)

def signmesh(m,x,y,z,facing,kind,value=None):
 # Facing is the direction towards approaching users; poles stand on local ground.
 n=np.array(facing);u=np.array([-n[1],n[0]]);c=np.array([x,y+2.65,z]);c+=np.array([n[0],0,n[1]])*.065
 cylinder(m,x,y,z,.035,2.75,METAL)
 red=col('cc322f');blue=col('1765a1');yellow=col('f2cd36');black=col('1b2024')
 if kind=='speed':
  disc(m,c,u,.34,red);disc(m,c,u,.275,yellow,.004);lettering(m,str(value),c+np.array([n[0],0,n[1]])*.009,u,.47,.32,black)
 elif kind=='no_entry':
  disc(m,c,u,.34,red);panel(m,c+np.array([n[0],0,n[1]])*.008,u,.5,.12,yellow)
 elif kind=='yield':
  facepoly(m,[(-.39,.31),(.39,.31),(0,-.37)],c,u,red);facepoly(m,[(-.29,.255),(.29,.255),(0,-.265)],c,u,yellow,.005)
 elif kind=='stop':
  facepoly(m,[(math.cos(math.pi/8+i*math.tau/8)*.37,math.sin(math.pi/8+i*math.tau/8)*.37) for i in range(8)],c,u,red);lettering(m,'STOP',c+np.array([n[0],0,n[1]])*.01,u,.6,.19,WHITE)
 elif kind=='oneway':
  panel(m,c,u,.76,.43,blue);facepoly(m,[(-.28,-.06),(.13,-.06),(.13,-.15),(.3,0),(.13,.15),(.13,.06),(-.28,.06)],c,u,WHITE,.006)
 elif kind=='parking':panel(m,c,u,.6,.65,blue);lettering(m,'P',c+np.array([n[0],0,n[1]])*.008,u,.39,.43,WHITE)
 elif kind=='crossing':
  panel(m,c,u,.64,.64,blue);facepoly(m,[(-.29,-.25),(.29,-.25),(0,.26)],c,u,WHITE,.004)
  for off in [-.16,-.05,.06,.17]:facepoly(m,[(off-.033,-.215),(off+.022,-.215),(off+.065,-.172),(off+.01,-.172)],c,u,black,.009)
  disc(m,c+np.array([0,.095,0]),u,.035,black,.011,12)
  for a,b in [((0,.055),(-.025,-.06)),((-.025,-.055),(-.1,-.15)),((-.025,-.055),(.085,-.13)),((-.01,.03),(-.1,-.025)),((0,.015),(.10,-.04))]:
   v0=np.array(a);v1=np.array(b);d=v1-v0;perp=np.array([-d[1],d[0]])/np.linalg.norm(d)*.017;facepoly(m,[v0-perp,v1-perp,v1+perp,v0+perp],c,u,black,.013)

class Streets:
 def __init__(self,patch):
  self.patch=patch;self.signs=[];self.markings=[];self.road_records=[]
  widths={'trunk':13,'trunk_link':6,'primary':10,'secondary':9,'tertiary':8,'residential':6.7,'unclassified':6,'service':3.4,'living_street':4.5}
  self.roads=[];old=[];building_road_clearance=BUILDING_UNION.buffer(.5)
  self.sign_buildings=BUILDING_UNION.buffer(.12);self.sign_bound=BOUND.buffer(-1)
  for f in FEATURES:
   t=f['tags'];typ=t.get('highway')
   if f['kind']!='roads' or typ not in widths or t.get('indoor')=='yes' or t.get('area')=='yes':continue
   ow=number(t,'width',widths[typ]);lanes=int(number(t,'lanes',0));nw=number(t,'width',max(3.2,lanes*3.05+.3) if lanes else ow)
   nw=float(np.clip(nw,2,24))
   for l in lines(f['g']):
    p=l.buffer(nw/2,cap_style=1,join_style=2).intersection(BOUND)
    if t.get('bridge')!='yes':p=p.difference(building_road_clearance)
    self.roads.append(dict(f=f,l=l,w=nw,p=p,oneway=t.get('oneway') in ['yes','1','-1'],lanes=lanes or (1 if t.get('oneway')=='yes' else 2)))
    old.append(l.buffer(ow/2,cap_style=1,join_style=2))
  self.tree=STRtree([r['l'] for r in self.roads]);self.mask=unary_union([r['p'] for r in self.roads]).intersection(BOUND)
  self.sign_exclusion=self.mask.buffer(.25)
  self.oldmask=unary_union(old).intersection(BOUND)
  self.bridge_polys=[];self.bridge_planes=[]
  for p in list((ROOT/'Assets/Turku/Meshes').glob('Bridge_*.asset'))+list((ROOT/'Assets/Turku/Meshes').glob('Approach_*.asset')):
   v,idx=mesh_arrays(p)
   for tri in v[idx]:
    if tri[:,4].mean()<.7:continue
    poly=Polygon(tri[:,[0,2]])
    if poly.area<.002:continue
    self.bridge_polys.append(poly);self.bridge_planes.append(np.linalg.solve(np.c_[tri[:,[0,2]],np.ones(3)],tri[:,1]))
  self.bt=STRtree(self.bridge_polys);self.bridge_mask=unary_union(self.bridge_polys)
 def nearest(self,q,limit=30):
  ids=self.tree.query(q.buffer(limit),predicate='intersects')
  return min((self.roads[int(i)] for i in ids),key=lambda r:r['l'].distance(q),default=None)
 def y(self,x,z):
  q=Point(x,z);ids=self.bt.query(q,predicate='intersects');return max([height(x,z)+.081]+[float(self.bridge_planes[i]@[x,z,1]) for i in ids])
 def paint(self,m,g,colour,lift=.009):
  g=g.intersection(self.mask).intersection(BOUND)
  if g.is_empty:return
  bridged=g.intersection(self.bridge_mask)
  for i in self.bt.query(bridged,predicate='intersects'):
   p=self.bridge_polys[i].intersection(bridged);a,b,c=self.bridge_planes[i];surface(m,p,lambda x,z:a*x+b*z+c+lift,colour)
  land=g.difference(self.bridge_mask).difference(WATER)
  ground.surface(m,land,colour,surface,lift=.081+lift)
 def place_sign(self,q,facing,kind,source,value=None,basis='inferred from mapped road/crossing; pole position estimated'):
  q=np.array(q);pt=Point(q)
  if self.sign_exclusion.contains(pt):return
  if not self.sign_bound.contains(pt) or WATER.contains(pt) and not self.bridge_mask.contains(pt) or self.sign_buildings.contains(pt):return
  if any(r['kind']==kind and math.dist(r['position'][::2],q)<(26 if kind=='parking' else 35 if kind=='speed' else 9) and r.get('value')==value for r in self.signs):return
  y=self.y(*q);m=self.patch.batch('Road_signs',*q);signmesh(m,*[q[0],y,q[1]],facing,kind,value)
  self.signs.append(dict(source=source,kind=kind,value=value,position=[float(q[0]),y,float(q[1])],facing=list(map(float,facing)),basis=basis))
 def repair_ground_seams(self,land):
  # Independent decoding exposes small holes from the base park/land split.
  # Fill only those holes at the existing ground plane, with a 3 cm seam overlap.
  from shapely import polygons as make_polygons, union_all
  triangles=[]
  for path in (ROOT/'Assets/Turku/Meshes').glob('Collision_Terrain_*.asset'):
   v,idx=mesh_arrays(path);t=v[idx];t=t[t[:,:,4].mean(1)>.05]
   triangles.extend(make_polygons(t[:,:,[0,2]]))
  gaps=[p for p in polygons(land.difference(union_all(triangles))) if p.area>.00001]
  m=Mesh()
  for gap in gaps:
   ground.surface(m,gap.buffer(.03).intersection(BOUND).difference(WATER),WHITE,surface)
  obj=self.patch.emit(m,'Ground_collision_seams','Terrain repairs',True,False)
  if obj:
   obj['components']=[(t,n,i,f.replace('  m_Enabled: 1','  m_Enabled: 0',1) if t==23 else f) for t,n,i,f in obj['components']]
  self.patch.report['ground_collision_repair']={'patch_count':len(gaps),'uncovered_area_m2':sum(p.area for p in gaps),'overlap_m':.03}
 def build(self):
  P=self.patch
  P.disable('Detail_Street_lane_and_crossing_paint','Crossing_asphalt_corrections','Correct_zebra_crossings')
  # Continuous resurfacing follows the exact existing terrain planes. Wider roads come from lane counts.
  land=self.mask.difference(self.bridge_mask).difference(WATER)
  self.repair_ground_seams(land)
  surplus=self.oldmask.difference(self.mask).difference(self.bridge_mask).difference(WATER).difference(BUILDING_UNION)
  for ix in range(-2,16):
   for iz in range(9):
    tile=box(ix*128,iz*128,(ix+1)*128,(iz+1)*128).intersection(BOUND)
    for name,g,c in [('Road_surface',land,col('505960',11)),('Road_shoulders',surplus,col('a7a69e',12))]:
     p=g.intersection(tile)
     if p.area<.01:continue
     m=Mesh();ground.surface(m,p,c,surface,lift=.081);close_surface_edges(m,.081);P.emit(m,f'{name}_{ix}_{iz}','Streets',False,False)
  # Crossing orientation follows the connected crossing footway, not road travel direction.
  paths=[f['g'] for f in FEATURES if f['kind']=='roads' and f['tags'].get('footway')=='crossing'];ptree=STRtree(paths)
  crosses=[];cross_polys=[]
  for f in STREET:
   t=f['tags'];q=f['g']
   if t.get('highway')!='crossing' or q.geom_type!='Point' or t.get('crossing') in ['unmarked','no'] or t.get('crossing:markings')=='no':continue
   r=self.nearest(q,3)
   if r is None or r['l'].distance(q)>2.5:continue
   l=r['l'];d=l.project(q);c=np.array(l.interpolate(d).coords[0]);u=tangent(l,d);v=np.array([-u[1],u[0]])
   candidates=ptree.query(q.buffer(2),predicate='intersects')
   if len(candidates):
    ll=min([li for i in candidates for li in lines(paths[i])],key=lambda a:a.distance(q));vv=tangent(ll,ll.project(q))
    if abs(np.dot(vv,u))<.8:v=vv
   if any(np.linalg.norm(c-a['center'])<3 and abs(np.dot(v,a['axis']))>.8 for a in crosses):continue
   # Bars run along vehicle travel, alternating paint/gaps along pedestrian travel.
   b=np.array([-v[1],v[0]]);span=r['w']/max(.65,abs(u[0]*v[1]-u[1]*v[0]));stripe_polys=[]
   for off in np.arange(-span/2+.45,span/2-.1,1.):
    mid=c+v*off;stripe=Polygon([mid+v*x+b*z for x,z in [(-.25,-1.7),(.25,-1.7),(.25,1.7),(-.25,1.7)]]).intersection(r['p'])
    self.paint(P.batch('Road_markings',*c),stripe,WHITE);stripe_polys.append(stripe)
   area=Polygon([c+v*x+b*z for x,z in [(-span/2,-2.6),(span/2,-2.6),(span/2,2.6),(-span/2,2.6)]])
   cross_polys.append(area)
   crosses.append(dict(source=f['id'],center=c.tolist(),axis=v.tolist(),width_m=span,stripes=len(stripe_polys),signals=t.get('crossing')=='traffic_signals',geometry=mapping(unary_union(stripe_polys))))
   for s in [-1,1]:
    # Opposite corners face approaching traffic; signed poles stand beside, never inside the carriageway.
    q0=c+v*s*(span/2+.7)+b*s*1.9;self.place_sign(q0,-u*s,'crossing',f['id'])
    if t.get('crossing')=='traffic_signals':
     if BOUND.buffer(-1).contains(Point(q0)) and not BUILDING_UNION.contains(Point(q0)) and not self.sign_exclusion.contains(Point(q0)):
      m=P.batch('Traffic_signals',*q0);y=self.y(*q0);cylinder(m,q0[0],y,q0[1],.045,3.2,METAL)
      vv=np.array([-u[1],u[0]]);prism(m,q0,vv,.27,.22,y+2.5,y+3.25,col('202829',19))
      for k in range(3):disc(m,[q0[0]-u[0]*s*.13,y+3.1-k*.23,q0[1]-u[1]*s*.13],vv,.078,col('b64f36' if k==0 else '283830'),n=12)
  exclusion=unary_union(cross_polys).buffer(.5)
  # Also keep longitudinal stripes out of actual intersections.
  ends=[]
  for r in self.roads:
   for p in [Point(r['l'].coords[0]),Point(r['l'].coords[-1])]:
    other=[self.roads[i] for i in self.tree.query(p.buffer(1.5),predicate='intersects') if self.roads[i] is not r]
    if any(abs(np.dot(tangent(r['l'],r['l'].project(p)),tangent(o['l'],o['l'].project(p))))<.85 for o in other):ends.append(p.buffer(min(7,r['w']/2+1)))
  exclusion=exclusion.union(unary_union(ends))
  linecount=0;arrows=[]
  for r in self.roads:
   l=r['l'];t=r['f']['tags'];w=r['w'];lanes=r['lanes']
   if l.length<14 or t.get('highway') in ['service','living_street']:continue
   offsets=[w*(i/lanes-.5) for i in range(1,lanes)] if lanes>1 else []
   if not offsets and not r['oneway'] and w>=5.8:offsets=[0]
   for off in offsets:
    for d in np.arange(4,l.length-4,9):
     a=l.interpolate(d);b=l.interpolate(min(d+3,l.length));u=tangent(l,d);v=np.array([-u[1],u[0]]);p=LineString([np.array(a.coords[0])+v*off,np.array(b.coords[0])+v*off]).buffer(.065,cap_style=2).difference(exclusion)
     self.paint(P.batch('Road_markings',a.x,a.y),p,WHITE);linecount+=1
   for key in ['turn:lanes','turn:lanes:forward','turn:lanes:backward']:
    if key not in t or l.length<14:continue
    values=t[key].split('|');back=key.endswith('backward');d=min(12,l.length/2) if back else max(l.length-12,l.length/2);c=np.array(l.interpolate(d).coords[0]);u=tangent(l,d)*(-1 if back else 1);v=np.array([-u[1],u[0]])
    for i,value in enumerate(values):
     cc=c+v*(w*(.5-(i+.5)/len(values)))
     for direction in value.split(';'):
      if direction not in ['left','through','right']:continue
      pts=[(-.09,-1.4),(.09,-1.4),(.09,.6),(.38,.6),(0,1.35),(-.38,.6),(-.09,.6)] if direction=='through' else [(-.09,-1.4),(.09,-1.4),(.09,.2),(.72,.2),(.72,-.08),(1.35,.3),(.72,.7),(.72,.39),(-.09,.39)]
      if direction=='left':pts=[(-x,z) for x,z in pts]
      poly=Polygon([cc+v*x+u*z for x,z in pts]).difference(exclusion)
      self.paint(P.batch('Road_markings',*cc),poly,WHITE);arrows.append(dict(source=r['f']['id'],direction=direction,position=cc.tolist()))
   # Speed values are source-tagged. Repeated segment poles are spatially deduplicated.
   speed=number(t,'maxspeed',0)
   if speed and l.length>=25:
    for d in [min(8,l.length/3)]:
     c=np.array(l.interpolate(d).coords[0]);u=tangent(l,d);v=np.array([u[1],-u[0]]);self.place_sign(c+v*(w/2+.7),-u,'speed',r['f']['id'],int(speed))
   if r['oneway'] and l.length>25:
    c=np.array(l.interpolate(7).coords[0]);u=tangent(l,7);v=np.array([u[1],-u[0]]);self.place_sign(c+v*(w/2+.8),-u,'oneway',r['f']['id'])
  for f in SOURCE:
   t=f['tags'];q=f['g']
   if q.geom_type!='Point' or t.get('highway') not in ['stop','give_way']:continue
   r=self.nearest(q,8)
   if r:
    d=r['l'].project(q);u=tangent(r['l'],d);v=np.array([u[1],-u[0]]);self.place_sign(np.array(q.coords[0])+v*(r['w']/2+.7),-u,'stop' if t['highway']=='stop' else 'yield',f['id'])
  for f in STREET:
   if f['tags'].get('amenity')!='parking' or f['g'].area<40:continue
   q=f['g'].representative_point();r=self.nearest(q,35)
   if not r:continue
   d=r['l'].project(q);c=np.array(r['l'].interpolate(d).coords[0]);u=tangent(r['l'],d);v=np.array(q.coords[0])-c;v/=max(np.linalg.norm(v),1e-5)
   self.place_sign(c+v*(r['w']/2+.8),-v,'parking',f['id'])
  P.report.update(road_signs=self.signs,crossings=crosses,turn_arrows=arrows,lane_dash_sections=linecount,road_sign_accuracy='Mapped road attributes/crossings; estimated pole offsets. Not a complete surveyed sign inventory.')
  p=DATA/'city-road-surfaces-040.geojson';p.write_text(json.dumps(dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(classification='vehicle carriageways',width_basis='explicit OSM width or estimated 3.05 m per tagged lane'),geometry=mapping(self.mask))]),separators=(',',':')));meta(p.relative_to(ROOT),'TextScriptImporter')
  print('Roads:',len(crosses),'crossings,',len(self.signs),'signs,',linecount,'dash segments',flush=True)
