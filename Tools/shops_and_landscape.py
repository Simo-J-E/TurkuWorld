"""Real mapped businesses and planting; explicit coverage and estimation records."""
from facade_tools import *
from landmark_geometry_042 import SPEC,LIBRARY_IDS,WIKLUND_IDS,elevator_front
from shapely.prepared import prep

def brand_colour(t):
 name=(t.get('brand','')+' '+t.get('name','')).lower()
 for s,h in [('k-supermarket','ce552a'),('k-market','ce552a'),('prisma','467e3e'),('s-market','3c726a'),('sokos','354b50'),('sale','a84343'),('hesburger','b3312b'),('lidl','244e91'),('alko','942e34'),('r-kioski','dbc439'),('nordea','18417a'),('subway','287c44'),('mcdonald','a4372b'),('tokmanni','c33832')]:
  if s in name:return h
 return ['374953','656054','6c5450','4c625c','585b68'][int(hashlib.sha256(t.get('name','').encode()).hexdigest()[:8],16)%5]

def shops(P,streets):
 # Remove the prior fictional storefront batches, keeping their provenance file.
 for _,(typ,body) in P.docs.items():
  if typ=='1':
   match=re.search(r'^  m_Name: "?(Shopfronts_-?\d+_\d+)"?$',body,re.M)
   if match:P.disable(match[1])
 ground_buildings=[b for b in BUILDINGS if b['id'] in SPEC and SPEC[b['id']]['min_height']<.3 and b['g'].area>45]
 bt=STRtree([b['g'] for b in ground_buildings]);records=[];coverage=[];occupied=[]
 custom=set(LIBRARY_IDS+WIKLUND_IDS+['way/81894007']+['way/1112703064','way/1112703065','way/1112701257','way/1112703050','way/1112703058'])
 businesses=[f for f in SOURCE if f['tags'].get('name') and (f['tags'].get('shop') not in [None,'no','vacant'] or f['tags'].get('amenity') in ['cafe','restaurant','bar','pub','fast_food','bank','pharmacy','nightclub','cinema'])]
 businesses.sort(key=lambda f:(f['tags'].get('shop') not in ['supermarket','mall','department_store'],f['id']))
 def omitted(f,reason):coverage.append(dict(source=f['id'],name=f['tags']['name'],status=reason))
 for f in businesses:
  t=f['tags'];q=f['g'].representative_point()
  if not BOUND.covers(q):omitted(f,'outside project boundary');continue
  if t.get('level','0') not in ['0','0;1','-1;0'] or t.get('indoor')=='yes':omitted(f,'interior or upper floor; exterior position not verified');continue
  radius=24 if t.get('shop') in ['supermarket','mall','department_store'] else 13
  candidates=[ground_buildings[i] for i in bt.query(q.buffer(radius),predicate='intersects')]
  if not candidates:omitted(f,'no reliable exterior building association');continue
  b=min(candidates,key=lambda b:(not b['g'].covers(q),b['g'].distance(q),b['g'].area))
  if b['id'] in custom:
   omitted(f,'custom landmark facade or directory');continue
  candidates=[]
  for a,z,u,n,L in edges(b['g'].simplify(.08),3.8):
   ll=LineString([a,z]);p=ll.interpolate(ll.project(q));r=streets.nearest(p,38)
   if not r:continue
   pp=np.array(p.coords[0]);qd=q.distance(p);rd=r['l'].distance(p)
   if qd>22 or rd>25 or BUILDING_UNION.contains(Point(pp+n*.5)):continue
   candidates.append((qd*.75+rd,a,z,u,n,L))
  if not candidates:omitted(f,'no verified outdoor frontage candidate');continue
  placed=False;large=t.get('shop') in ['department_store','supermarket','mall']
  for _,a,z,u,n,L in sorted(candidates,key=lambda v:v[0]):
   maxw=min(L-.6,28 if large else 9);minw=4.5 if large else 3.2
   if maxw<minw:continue
   length=maxw;ll=LineString([a,z]);ideal=ll.project(q)
   options=[float(np.clip(ideal,length/2+.15,L-length/2-.15))]+list(np.arange(length/2+.15,L-length/2,.6))
   options.sort(key=lambda d:abs(d-ideal))
   for d in options:
    c=a+u*d+n*.13;span=LineString([c-u*length/2,c+u*length/2]).buffer(.22)
    if any(span.distance(o)<.18 for o in occupied) or not BOUND.buffer(-.4).covers(span):continue
    if np.linalg.norm(c-np.array(q.coords[0]))>28:continue
    y=max(height(*(c+u*k)) for k in [-length/2,0,length/2])+.06
    top=SPEC[b['id']]['base']+SPEC[b['id']]['height']-SPEC[b['id']]['roof_height_m'];hh=min(3.7,top-y-.3)
    if hh<2.5:continue
    m=P.batch('Real_storefronts',*c);colour=brand_colour(t);bays=max(2,round(length/2.0));bw=length/bays
    # Fully sealed display glazing overlays the existing solid wall, with a real
    # ground-floor door. It never punches a hole into a hollow building mesh.
    for k in range(bays):
     pp=c+u*((k+.5)*bw-length/2);window(m,pp,u,n,y+(hh-.65)/2,bw-.035,hh-.65,col('3e4749',19),col('52666b',21),0)
     if k==bays//2:
      for dx in [-.12,.12]:
       p=pp+u*dx+n*.10;beam(m,[p[0],y+.9,p[1]],[p[0],y+1.3,p[1]],.018,WHITE)
     else:
      p=pp+n*.08;panel(m,[p[0],y+.63,p[1]],u,bw*.6,.4,col('9da69b',19))
    sign(m,c,u,n,t['name'],y+hh-.25,length,.43 if not large else .52,colour)
    if t.get('amenity') in ['cafe','restaurant','bar','pub']:
     prism(m,c+n*.40,u,length,.8,y+hh-.62,y+hh-.51,col(colour,29))
    rec=dict(source=f['id'],name=t['name'],building=b['id'],position=[c[0],y,c[1]],width_m=length,category=t.get('shop',t.get('amenity')),frontage=mapping(span),basis='Real OSM business name and location; facade bay and sign style inferred, not an exact logo or photo survey')
    records.append(rec);coverage.append(dict(source=f['id'],name=t['name'],status='placed exterior'));occupied.append(span);placed=True;break
   if placed:break
  if not placed:omitted(f,'frontage occupied or insufficient street-facing space')
 P.report['shops']=dict(exteriors=records,coverage=coverage,named_source_count=len(businesses),claim='All source businesses accounted for; only supported exterior candidates modelled. This is not every current store in Turku; exact logos and individual shop dimensions are not verified.')
 print('Real storefronts:',len(records),'/',len(businesses),'mapped named businesses',flush=True)

def bush(m,c,r,h,colour,seed):
 rng=np.random.default_rng(seed)
 # Three overlapping smooth foliage lobes make a dense shrub without leaf cards,
 # alpha sorting, separate materials, rigidbodies or a collider per leaf.
 for off,scale in [((0,0),1),((r*.42,r*.2),.67),((-r*.4,-r*.24),.75)]:
  mid=np.array([c[0]+off[0],c[1]+h*.47,c[2]+off[1]]);rr=r*scale;hh=h*.55*scale
  for ring in range(5):
   t0=-math.pi/2+ring*math.pi/5;t1=-math.pi/2+(ring+1)*math.pi/5
   for k in range(8):
    quad=[];norm=[]
    for th,ang in [(t0,k),(t1,k),(t1,k+1),(t0,k+1)]:
     a=ang*math.tau/8;normal=np.array([math.cos(th)*math.cos(a),math.sin(th),math.cos(th)*math.sin(a)])
     quad.append(mid+normal*[rr,hh,rr*.8]);nn=normal/[rr,hh,rr*.8];norm.append(nn/np.linalg.norm(nn))
    for inds in [(0,1,2),(0,2,3)]:
     pts=[quad[j] for j in inds]
     if np.linalg.norm(np.cross(pts[1]-pts[0],pts[2]-pts[0]))<1e-7:continue
     # Reverse to outward winding and retain analytical smooth normals.
     if np.dot(np.cross(pts[1]-pts[0],pts[2]-pts[0]),sum(norm[j] for j in inds))<0:inds=tuple(reversed(inds))
     first=len(m.vertices)
     for j in inds:m.vertices.append([*quad[j],*norm[j],*colour,quad[j][0],quad[j][2]])
     m.indices.extend([first,first+1,first+2])

def bushes(P,streets):
 paths=unary_union([f['g'].buffer(number(f['tags'],'width',1.6)/2+.55) for f in FEATURES if f['kind']=='roads' and f['tags'].get('highway') in ['footway','path','cycleway','steps'] and f['tags'].get('indoor')!='yes'])
 structures=[shape(P.report['station']['cutting']).buffer(.4)]+[shape(f['footprint']).buffer(1) for f in P.report['fuel_stations']]
 excluded=unary_union([paths,streets.mask.buffer(.8),BUILDING_UNION.buffer(.45),WATER.buffer(1),BOUND.boundary.buffer(.75),*structures])
 clear=prep(excluded.buffer(.70))
 plots=[f for f in FEATURES if f['tags'].get('natural') in ['scrub','shrubbery','shrub'] or f['tags'].get('barrier')=='hedge'];records=[];total=0;chunks={}
 for f in plots:
  g=f['g']
  if g.geom_type in ['LineString','MultiLineString']:g=g.buffer(.6)
  if g.geom_type=='Point':g=g.buffer(.6)
  area=g.intersection(BOUND).difference(excluded)
  if area.is_empty:continue
  safe=prep(area.buffer(-.30))
  rng=np.random.default_rng(int(hashlib.sha256(f['id'].encode()).hexdigest()[:8],16));count=0;x0,z0,x1,z1=area.bounds
  for x in np.arange(x0+.45,x1,1.75):
   for z in np.arange(z0+.45,z1,1.65):
    p=Point(x+rng.uniform(-.25,.25),z+rng.uniform(-.25,.25));r=rng.uniform(.55,.86)
    if not safe.contains(p) or clear.contains(p):continue
    y=height(p.x,p.y)+.05;h=rng.uniform(.55,1.25);key=(int(p.x//128),int(p.y//128));m=chunks.setdefault(key,Mesh())
    bush(m,[p.x,y,p.y],r,h,col(['567347','617d49','4c6941','708349'][count%4],18),count);count+=1
  if count:records.append(dict(source=f['id'],count=count,footprint=mapping(g.intersection(BOUND)),basis='OSM scrub/hedge footprint; individual shrub positions, species and height estimated'));total+=count
 for (x,z),m in chunks.items():P.emit(m,f'Bushes_{x}_{z}','Bushes and hedges',False,detail_distance=240)
 P.report['bushes']=dict(total=total,plots=records,draw_chunks=len(chunks),height_range_m=[.55,1.25],path_clearance_m=.55);print('Bushes:',total,'in',len(chunks),'culled chunks',flush=True)

def market_extras(P):
 data=json.loads((DATA/'city-update-041.json').read_text())['market'];m=Mesh();records=[]
 businesses={'relation/14465620':"TORI'O",'relation/14465618':'TORIGRILLI  /  BAGERI Å','way/1086675770':'AGNES'}
 for p in data['pavilions']:
  outer=shape(p['footprint']);c,u,v,L,W=axes(outer);base=p['base_y']
  # Signs at glazed pavilion ends and parking lift exteriors on the service cores.
  for s in [-1,1]:
   q=c+u*s*(L/2-.8);n=u*s;sign(m,q,v,n,businesses[p['source']],base+2.75,max(4,W-1.0),.35,'3b4a45')
  for core0 in p['cores'][:1]:
   core=shape(core0);available=list(edges(core.simplify(.12),3.8))
   if not available:continue
   a,b,uu,n,ll=max(available,key=lambda q:q[4]);cc=(a+b)/2+n*.22
   elevator_front(m,cc,uu,n,base+.04,2.3);sign(m,cc,uu,n,'P  TORIPARKKI',base+3.02,min(ll,4.0),.22,'235380')
   records.append(dict(pavilion=p['source'],position=[*cc],kind='exterior lift portal; interior outside project scope'))
  q=c+v*(W/2+.5)
  if BOUND.buffer(-1).covers(Point(q)):
   y=height(*q)+.1;prism(m,q,u,.82,.20,y,y+2.2,METAL);sign(m,q,u,v,'KAUPPATORI',y+1.94,.73,.09,'182b35')
   for j,txt in enumerate(['TURKU / ÅBO','TORIPARKKI','KIRJASTO','KUPITTAA']):sign(m,q,u,v,txt,y+1.63-j*.26,.70,.075,'182b35')
 P.emit(m,'Market_lifts_information_and_businesses','Market details',False,detail_distance=240)
 P.report['market_details']=dict(exterior_lifts=records,source='City of Turku Kauppatorin palvelut; exact door and screen positions estimated; static visitor information',pavilion_names=list(businesses.values()))
 planted=Mesh();plants=[];market=shape(data['outline'])
 for f in STREET:
  if f['tags'].get('man_made')!='planter' or not f['g'].intersects(market.buffer(8)):continue
  g=f['g'].buffer(-.75);count=0
  if g.is_empty:continue
  x0,z0,x1,z1=g.bounds;y=height(f['g'].centroid.x,f['g'].centroid.y)+.50
  for x in np.arange(x0+.15,x1,.85):
   for z in np.arange(z0+.15,z1,.85):
    if not g.covers(Point(x,z)):continue
    bush(planted,[x,y,z],.52,.56,col(['547348','69824f','7b8e59'][count%3],18),count);count+=1
  plants.append(dict(source=f['id'],count=count,footprint=mapping(f['g']),base_y=y))
 P.emit(planted,'Market_planter_shrubs','Market details',False,detail_distance=230)
 P.report['market_details']['planted_beds']=plants
 # The city's event diagram identifies the flush fountain at the church end.
 # Its registration matches the pavilion anchors used for the trading layout.
 # This is a simple original interpretation of the island inlay, not copied art.
 affine=np.array(data['diagram_to_world_affine']);center=np.array([790,255,1])@affine
 u=affine[0]/np.linalg.norm(affine[0]);v=affine[1]/np.linalg.norm(affine[1]);fountain=Mesh();jets=[]
 rng=np.random.default_rng(542)
 for j,(x,z) in enumerate([(-9,-1),(-5,-2),(0,-2),(5,-2),(9,-1),(-7,2),(-3,1),(1,2),(5,2),(-2,5),(3,5)]):
  p=center+u*x+v*z;radius=1.15+(j%3)*.32
  ring=[]
  for k in range(13):
   angle=k*math.tau/13;r=radius*rng.uniform(.72,1.25);ring.append(p+u*math.cos(angle)*r+v*math.sin(angle)*r)
  island=Polygon(ring).intersection(market);ground.surface(fountain,island,col('89999a',19),surface,lift=.131)
  y=height(*p)+.135;cylinder(fountain,p[0],y,p[1],.09,.025,METAL,12)
  cylinder(fountain,p[0],y+.025,p[1],.027,.65+(j%4)*.18,col('a0c2c6',16),6)
  jets.append([float(p[0]),y,float(p[1])])
 P.emit(fountain,'Market_Saaristohyppely_fountain','Market details',False,detail_distance=230)
 P.report['market_details']['fountain']=dict(center=center.tolist(),jets=jets,basis='City event-map location registered to pavilion anchors; 11 jets from City 2023 announcement; island outlines, nozzle positions and water heights estimated, no seasonal operation simulation')
