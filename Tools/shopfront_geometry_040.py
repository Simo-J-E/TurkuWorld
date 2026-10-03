"""Storefront exteriors at mapped businesses, with entirely fictional display names."""
from citykit import *
from street_geometry_040 import lettering
from landmark_geometry_040 import table,parasol

FAKES={'Sokos Wiklund':('WIKHOLM','1e514b'),'Prisma Wiklund':('PRIMO MARKET','376f39'),'Stockmann':('STENHOLM','263937'),'K-Supermarket Kivikukkaro':('KIVIKORI MARKET','be5931'),'K-Supermarket Centrum':('RANTA MARKET','b55729'),'S-market':('ARKI MARKET','3b7553'),'Lidl':('LIDO','184d81'),'Sale':('SADE','a93c3b'),'K-Market':('KULMA MARKET','c1662e'),'Centrum':('KESKUS','454c51'),'Hansakortteli':('HANSATORI','ae9b71'),'Forum':('AGORA','4b596a'),'KOP-kolmio':('KULMIO','736f54')}
KINDS={'supermarket','department_store','mall','convenience','bakery','clothes','shoes','electronics','books','chemist','optician','hairdresser','florist','bicycle','charity','kiosk','sports','second_hand','jewelry'}
DEFAULT={'bakery':('PULLAPAIKKA','a06f44'),'clothes':('NORD VAATE','424755'),'shoes':('ASKEL','6c4542'),'electronics':('PIIRI','236480'),'books':('SIVU','6a6448'),'chemist':('HYVA OLO','476e61'),'optician':('KATSE','5b677b'),'hairdresser':('LEIKKAUS','796071'),'florist':('KUKKAKULMA','697a4d'),'bicycle':('POLJIN','4d646d'),'charity':('UUDELLEEN','45655f'),'kiosk':('PIKKU KIOSKI','bba443'),'sports':('VAUHTI','4c6690'),'second_hand':('TOINEN KIERROS','697156'),'jewelry':('KULTAPISTE','9a8456'),'convenience':('KULMAKAUPPA','a95d3b'),'supermarket':('ARKIKORI','42684e'),'mall':('KAUPPAPIHA','5b6b72'),'department_store':('KAUPPAHUONE','415b66')}

def storefronts(P,streets):
 bt=STRtree([b['g'] for b in BUILDINGS]);records=[];taken=[]
 # Large stores first. Indoor mall tenants are excluded unless a street-facing wall is close.
 fs=[f for f in SOURCE if f['tags'].get('shop') in KINDS and f['tags'].get('level','0') in ['0','0;1']]
 fs.sort(key=lambda f:(f['tags'].get('shop') not in ['department_store','supermarket','mall'],f['id']))
 for f in fs:
  # Centrum has a surveyed wraparound frontage in update_city_041.py.
  if f['id']=='node/8796031305':continue
  t=f['tags'];q=f['g'].representative_point();large=t['shop'] in ['department_store','supermarket','mall'];radius=20 if large else 9
  candidates=bt.query(q.buffer(radius),predicate='intersects');buildings=[BUILDINGS[i] for i in candidates if BUILDINGS[i]['g'].area>80 and BUILDINGS[i]['tags'].get('building') not in ['roof','shed','garage']]
  if not buildings:continue
  b=min(buildings,key=lambda b:(not b['g'].covers(q),b['g'].distance(q),b['g'].area));poly=max(polygons(b['g']),key=lambda a:a.area);poly=orient(poly,1)
  edges=[]
  for aa,bb in zip(poly.exterior.coords,list(poly.exterior.coords)[1:]):
   a=np.array(aa);z=np.array(bb);L=np.linalg.norm(z-a)
   if L<4:continue
   u=(z-a)/L;n=np.array([u[1],-u[0]]);ll=LineString([a,z]);point=ll.interpolate(ll.project(q));c=np.array(point.coords[0]);r=streets.nearest(point,40)
   if not r:continue
   # A wall must face accessible outdoor space. No overlays on a neighbouring building.
   if BUILDING_UNION.contains(Point(c+n*.45)):continue
   rd=r['l'].distance(point);qd=q.distance(point)
   if (not large and (rd>17 or qd>14)) or large and rd>27:continue
   edges.append((qd*.6+rd*.8,a,z,u,n,L))
  if not edges:continue
  _,a,b1,u,n,L=min(edges,key=lambda e:e[0]);length=min(L-1.2,25 if large else 7.5)
  d=np.clip(LineString([a,b1]).project(q),length/2+.4,L-length/2-.4);c=a+u*d+n*.09
  if any(np.linalg.norm(c-r)<length*.58 for r in taken):continue
  if not BOUND.buffer(-2).contains(Point(c)):continue
  name,tint=FAKES.get(t.get('name'),DEFAULT.get(t['shop'],('KULMAKAUPPA','557062')))
  y=max(height(*(c+u*s)) for s in [-length/2,length/2])+ .055
  m=P.batch('Shopfronts',*c)
  # Frame, glazing, door handles, fascia and canopy are separate geometry; no copied logos.
  panel(m,[c[0],y+1.65,c[1]],u,length,3.3,col('292f33',19))
  bays=max(2,int(length/2.2));bw=length/bays
  for i in range(bays):
   q0=c+u*((i+.5)*bw-length/2)+n*.035
   panel(m,[q0[0],y+1.57,q0[1]],u,bw-.15,2.72,GLASS)
   if i==bays//2:
    for dx in [-.17,.17]:q1=q0+u*dx+n*.03;beam(m,[q1[0],y+.85,q1[1]],[q1[0],y+1.25,q1[1]],.018,WHITE)
   else:
    # Muted displays visible behind opaque reflective glass, not hollow interiors.
    panel(m,[q0[0]+n[0]*.008,y+.72,q0[1]+n[1]*.008],u,bw*.70,.32,col('9ca899',19))
  band=c+n*.11;panel(m,[band[0],y+3.6,band[1]],u,length,.65,col(tint,19));lettering(m,name,[band[0]+n[0]*.015,y+3.6,band[1]+n[1]*.015],u,length*.9,.45,WHITE)
  if not large:
   canopy=Polygon([c+u*x+n*z for x,z in [(-length/2,0),(length/2,0),(length/2,.8),(-length/2,.8)]]);slab(m,canopy,y+3.07,y+3.17,col(tint,29))
  else:
   ent=c+n*.55;prism(m,ent,u,4.2,1.2,y+3.1,y+3.28,col(tint,5))
  taken.append(c);records.append(dict(source=f['id'],building=b['id'],fictional_name=name,category=t['shop'],position=[float(c[0]),y,float(c[1])],length_m=length,basis='Mapped business location; estimated street-facing facade, fictional brand and display layout'))
 P.report['shopfronts']=records;print('Shopfronts:',len(records),flush=True)
 # Small pavement terraces at selected mapped cafes/restaurants, where a clear paved area exists.
 cafes=[f for f in SOURCE if f['tags'].get('amenity') in ['cafe','restaurant'] and f['g'].geom_type=='Point'];terraces=[]
 paving=unary_union([shape(f['geometry']) for f in json.loads((DATA/'road-surfaces.geojson').read_text())['features'] if f['properties']['class']!='asphalt'])
 for f in cafes:
  q=f['g'];near=bt.query(q.buffer(8),predicate='intersects')
  if not len(near):continue
  b=min((BUILDINGS[i] for i in near),key=lambda b:b['g'].distance(q));p=max(polygons(b['g']),key=lambda x:x.area);a=np.array(nearest_points(p.exterior,q)[0].coords[0]);r=streets.nearest(Point(a),25)
  if not r:continue
  roadpt=np.array(nearest_points(r['l'],Point(a))[0].coords[0]);n=roadpt-a
  if np.linalg.norm(n)<5:continue
  n/=np.linalg.norm(n);u=np.array([-n[1],n[0]]);c=a+n*2
  area=Point(c).buffer(1.7)
  if not BOUND.contains(area) or area.intersects(streets.mask) or area.intersects(BUILDING_UNION) or not paving.buffer(.4).covers(area):continue
  if any(np.linalg.norm(c-o)<8 for o in terraces):continue
  m=P.batch('Terraces',*c);y=height(*c)+.055
  for dx in [-.8,.8]:table(m,c+u*dx,y,n)
  parasol(m,c,y,1.55,col('c6b388',29));terraces.append(c)
 P.report['pavement_terraces']=len(terraces)

def bicycle(m,c,u,y,paint):
 v=np.array([-u[1],u[0]]);up=np.array([0,1,0]);u3=np.array([u[0],0,u[1]]);v3=np.array([v[0],0,v[1]]);base=np.array([c[0],y,c[1]])
 for s in [-1,1]:
  wc=base+u3*s*.53+up*.34
  for k in range(16):
   a=k*math.tau/16;b=(k+1)*math.tau/16;beam(m,wc+u3*math.cos(a)*.31+up*math.sin(a)*.31,wc+u3*math.cos(b)*.31+up*math.sin(b)*.31,.026,col('292e30'),4)
  for a in [0,math.pi/2]:beam(m,wc-(u3*math.cos(a)+up*math.sin(a))*.28,wc+(u3*math.cos(a)+up*math.sin(a))*.28,.007,METAL,4)
 a=base-u3*.53+up*.34;b=base+u3*.53+up*.34;saddle=base-u3*.12+up*.87;head=base+u3*.36+up*.9;crank=base+up*.35
 for aa,bb in [(a,saddle),(saddle,crank),(crank,a),(crank,head),(head,saddle),(head,b)]:beam(m,aa,bb,.024,paint,5)
 beam(m,head+up*.10-v3*.22,head+up*.10+v3*.22,.019,METAL);prism(m,c-u*.12,u,.28,.15,y+.9,y+.94,col('35383a'))

def ambience(P,streets):
 placed=[]
 for f in SOURCE:
  if f['tags'].get('amenity')!='bicycle_parking':continue
  q=f['g'].representative_point();c=np.array(q.coords[0]);r=streets.nearest(q,40)
  if not r or streets.mask.buffer(.15).contains(q) or BUILDING_UNION.contains(q) or not BOUND.buffer(-3).contains(q):continue
  u=tangent(r['l'],r['l'].project(q));n=np.array([-u[1],u[0]]);m=P.batch('Bicycles',*c);numb=min(4,int(number(f['tags'],'capacity',4)));count=0
  for i in range(numb):
   pp=c+u*(i-(numb-1)/2)*.75
   if BUILDING_UNION.distance(Point(pp))<1 or streets.mask.distance(Point(pp))<1:continue
   bicycle(m,pp,n,height(*pp)+.07,col(['4e6c79','984e44','6d7755','b19971'][i%4],19));count+=1
  if count:placed.append(dict(source=f['id'],count=count,position=c.tolist()))
 P.report['parked_bicycles']=placed
 print('Bicycle racks:',len(placed),flush=True)
