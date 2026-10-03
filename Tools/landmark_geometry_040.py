"""Distinct riverboat silhouettes, mapped skating route and Kupittaa sports hall."""
from citykit import *
from street_geometry_040 import lettering

def table(m,c,y,u,colour=WHITE):
 cylinder(m,c[0],y,c[1],.05,.72,METAL);cylinder(m,c[0],y+.72,c[1],.42,.045,colour,12)
 v=np.array([-u[1],u[0]])
 for s in [-1,1]:
  q=c+v*.7*s;prism(m,q,u,.45,.42,y+.43,y+.49,col('5c696e',19));prism(m,q+v*.19*s,u,.45,.05,y+.48,y+.92,col('5c696e',19))
  for dx in [-.17,.17]:
   for dz in [-.15,.15]:p=q+u*dx+v*dz;cylinder(m,*[p[0],y,p[1]],.018,.44,METAL,8)
def parasol(m,c,y,r,colour):
 cylinder(m,c[0],y,c[1],.028,2.6,METAL)
 for i in range(8):
  a=i*math.tau/8;b=(i+1)*math.tau/8
  pts=[(c[0],y+2.8,c[1]),(c[0]+r*math.cos(a),y+2.45,c[1]+r*math.sin(a)),(c[0]+r*math.cos(b),y+2.45,c[1]+r*math.sin(b))]
  m.tri(*pts,colour);m.tri(*reversed(pts),colour)
def rail(m,line,y,c,spacing=1.5):
 for l in lines(line):
  if l.length<.1:continue
  pts=[np.array(l.interpolate(d).coords[0]) for d in np.linspace(0,l.length,max(2,int(l.length/spacing)+1))]
  for q in pts:cylinder(m,q[0],y,q[1],.022,.98,c,8)
  for a,b in zip(pts,pts[1:]):
   for h in [.52,.98]:beam(m,(a[0],y+h,a[1]),(b[0],y+h,b[1]),.022,c)

def boats(P):
 records=[]
 P.disable('Aura_river_boats','Aura_river_boats_v2','Aura_river_boats_v3')
 styles={'11':('open-blue','194777','e6e3db','e4e1d8'),'13':('passenger','26333d','eeece1','e1dfd2'),'15':('white-canopy','202d32','e9e8df','deded8'),'19':('blue-terrace','174e85','e8ece6','2670ab'),'23':('dark-lounge','293536','e0e2dd','38484c'),'25':('classic','20272c','e1e0d1','2c73ad')}
 for f in FEATURES:
  if f['tags'].get('building')!='ship':continue
  p=max(polygons(f['g']),key=lambda p:p.area);c,u,v,L,B=axes(p)
  # Set upstream bow to the north-east, unless a photographed stern tower dictates otherwise.
  if u[0]<0:u=-u;v=-v
  style,hullcol,cabincol,awning=styles[f['tags']['addr:housenumber']]
  m=Mesh();coll=Mesh();deck=2.25 if style=='blue-terrace' else 2.4 if style=='passenger' else 1.25
  # Hull sections taper below water, with a raised, pointed bow and rounded stern shoulders.
  ring=[]
  for x,z in [(-.5,-.30),(-.47,-.44),(-.3,-.5),(.28,-.48),(.42,-.32),(.51,0),(.42,.32),(.28,.48),(-.3,.5),(-.47,.44),(-.5,.30)]:ring.append(c+u*L*x+v*B*z)
  hull=orient(Polygon(ring).intersection(p.buffer(.6)),1)
  top=np.array(hull.exterior.coords)[:-1];keel=c+(top-c)*[.999,.999]
  # Use local-axis taper, not a house-shaped vertical box.
  keel=np.array([c+u*np.dot(q-c,u)*.91+v*np.dot(q-c,v)*.65 for q in top])
  for i in range(len(top)):
   j=(i+1)%len(top);a,b=top[i],top[j];ka,kb=keel[i],keel[j]
   m.quad((ka[0],-.85,ka[1]),(a[0],deck,a[1]),(b[0],deck,b[1]),(kb[0],-.85,kb[1]),col(hullcol,19))
  surface(m,hull,deck,col('8e3933' if style=='white-canopy' else '444c4d' if style=='dark-lounge' else '8f826b',3));surface(coll,hull,deck,WHITE)
  sides(m,hull.buffer(.008),deck-.22,deck-.10,col('ece4cd',19))
  # Solid cabin walls, separate glazed windows, flat/slightly cambered roofs.
  def cabin(x,frac,length,width,topheight,colour):
   center=c+u*(x*L);poly=prism(m,center,u,L*length,B*width,deck+frac,deck+topheight,col(colour,5));slab(coll,poly,deck+frac,deck+topheight,WHITE)
   for s in [-1,1]:
    for at in np.linspace(-L*length/2+.65,L*length/2-.65,max(2,int(L*length/1.4))):
     q=center+u*at+v*s*(B*width/2+.016);w=min(1.07,L*length/3);panel(m,[q[0],deck+frac+(topheight-frac)*.58,q[1]],u,w,min(1.25,(topheight-frac)*.58),GLASS)
   slab(m,poly.buffer(.12),deck+topheight,deck+topheight+.13,col('dedfd7',5));return poly
  if style=='open-blue':
   cp=cabin(-.30,0,.25,.82,2.45,cabincol);cabin(-.32,2.58,.21,.70,4.25,cabincol)
   for s in [-1,1]:q=c+u*(-L*.3)+v*s*B*.42;prism(m,q,u,L*.28,.06,deck+2.35,deck+3.1,WHITE)
   terrace=(-.12,.35);topdeck=False
  elif style=='blue-terrace':
   cp=cabin(-.28,0,.29,.81,2.3,cabincol);cabin(-.30,2.43,.15,.52,3.7,cabincol)
   terrace=(-.07,.35);topdeck=False
   sides(m,hull.buffer(.009),.5,deck,col('e5e7df',5))
   for sg in [-1,1]:
    for at in np.arange(-L*.32,L*.38,2.0):
     ww=c+u*at+v*sg*B*.485;panel(m,[ww[0],1.23,ww[1]],u,1.5,.68,GLASS)
   for sg in [-1,1]:
    aa=c-u*L*.4+v*sg*B*.36;bb=c+u*L*.4+v*sg*B*.36
    beam(m,[aa[0],deck+2.2,aa[1]],[bb[0],deck+2.2,bb[1]],.055,col('2670ab',19))
    for at in [-.35,.0,.35]:
     ww=c+u*L*at+v*sg*B*.36;cylinder(m,ww[0],deck,ww[1],.035,2.2,WHITE)
  elif style=='passenger':
   cp=cabin(-.28,0,.29,.83,2.18,cabincol)
   sides(m,hull.buffer(.009),.4,deck,col('e6e6dc',5))
   for sg in [-1,1]:
    for at in np.arange(-L*.35,L*.30,1.8):
     ww=c+u*at+v*sg*B*.487;panel(m,[ww[0],1.30,ww[1]],u,1.45,.66,GLASS)
   terrace=(-.08,.32);topdeck=False
  elif style=='white-canopy':
   cp=cabin(-.05,0,.65,.84,2.4,cabincol)
   cabin(-.34,2.53,.17,.69,4.6,cabincol)
   terrace=(-.20,.29);topdeck=True
  elif style=='classic':
   cp=cabin(-.31,0,.30,.87,3.7,cabincol);terrace=(-.07,.34);topdeck=False
   rail(m,cp.boundary,deck+3.84,WHITE)
   for sg in [-1,1]:
    ww=c-u*L*.31+v*sg*B*.438;panel(m,[ww[0],deck+1.12,ww[1]],u,L*.25,.16,col('20272c'))
  else:
   cp=cabin(-.3,0,.25,.80,2.3,cabincol);terrace=(-.08,.34);topdeck=False
  ty=deck+2.43 if topdeck else deck
  rail(m,cp.boundary,ty,WHITE) if topdeck else None
  # Supported canvas roofs/open frames observed on Papa Joe, Jenny and Katarina.
  if style in ['white-canopy','dark-lounge','classic']:
   x0,x1=terrace;canopy_y=ty+2.35;frame=col('334047',19) if style=='dark-lounge' else WHITE
   for at in np.linspace(x0,x1,4):
    aa=c+u*L*at-v*B*.36;bb=c+u*L*at+v*B*.36
    for q in [aa,bb]:cylinder(m,q[0],ty,q[1],.038,2.35,frame)
    beam(m,[aa[0],canopy_y,aa[1]],[bb[0],canopy_y,bb[1]],.045,frame)
   for sg in [-1,1]:
    aa=c+u*L*x0+v*sg*B*.36;bb=c+u*L*x1+v*sg*B*.36
    beam(m,[aa[0],canopy_y,aa[1]],[bb[0],canopy_y,bb[1]],.045,frame)
   if style!='dark-lounge':prism(m,c+u*L*(x0+x1)/2,u,L*(x1-x0),B*.75,canopy_y,canopy_y+.045,col(awning,29))
   if style=='white-canopy':
    q=c+u*L*.05;cylinder(m,q[0],ty,q[1],.32,1.04,col('d0ad32',19),12);cylinder(m,q[0],ty+1.04,q[1],.40,.05,METAL,12)
  # Real open seating replaces the old all-over triangular greenhouse roof.
  for a in np.arange(terrace[0]*L,terrace[1]*L,2.5):
   for s in [-1,1]:q=c+u*a+v*s*B*.21;table(m,q,ty,u,col('b4493d' if style=='open-blue' else 'd4d6cf',19))
  for a in ([] if style in ['white-canopy','dark-lounge','classic'] else np.arange(terrace[0]*L+1,terrace[1]*L-1,6)):
   q=c+u*a;parasol(m,q,ty,min(2.1,B*.38),col(awning,29))
  rail(m,hull.boundary,deck,WHITE)
  # Fenders, bollards, cabin mast, lifebuoy and mooring lines.
  for s in [-1,1]:
   for x in [-.35,-.12,.12,.33]:
    q=c+u*L*x+v*B*.49*s;cylinder(m,q[0],.4,q[1],.16,.52,col('25282b'),12)
  q=c+u*(-.1*L);beam(m,[q[0],deck,q[1]],[q[0],deck+7,q[1]],.055,WHITE)
  a=c-u*L*.35;beam(m,[q[0],deck+6.8,q[1]],[a[0],deck+1.2,a[1]],.009,METAL)
  # Gangway spans between the mapped hull and the closest existing land bank, with a walkable collision mesh.
  bank=nearest_points(hull,WATER.boundary)[1];bp=np.array(bank.coords[0]);hp=np.array(nearest_points(hull.boundary,bank)[0].coords[0]);delta=bp-hp;length=np.linalg.norm(delta)
  if .4<length<14:
   d=delta/length;side=np.array([-d[1],d[0]])*.68;end=bp+d*.65;yend=height(*end)+.10
   points=[(hp[0]-side[0],deck+.04,hp[1]-side[1]),(hp[0]+side[0],deck+.04,hp[1]+side[1]),(end[0]+side[0],yend,end[1]+side[1]),(end[0]-side[0],yend,end[1]-side[1])]
   for mm in [m,coll]:mm.quad(*points,col('777a76',19));mm.quad(*reversed(points),col('777a76',19))
   for s in [-1,1]:
    aa=hp+side*s;bb=end+side*s;beam(m,[aa[0],deck+1,aa[1]],[bb[0],yend+.95,bb[1]],.027,WHITE)
    for t in [0,.5,1]:qq=aa*(1-t)+bb*t;yy=deck*(1-t)+yend*t;cylinder(m,qq[0],yy,qq[1],.02,.95,WHITE)
  obj=P.emit(m,'Boat_'+f['id'].replace('/','_'),'Riverboats',False)
  path=f"Assets/Turku/Meshes/Detail040_Boat_collision_{f['id'].replace('/','_')}.asset";rec=coll.save(path,'BoatCollision');P.scene.mesh_collider(obj,rec['guid']);P.records.append(dict(path=path,collision=True,**rec))
  P.disable('Building_'+f['id'].replace('/','_'),'Detail_Aura_boat_'+f['id'].replace('/','_'))
  records.append(dict(source=f['id'],style=style,footprint_bounds=list(p.bounds),length_m=L,beam_m=B,deck_height_m=deck,dimensions_basis='OSM footprint; vertical dimensions and fittings estimated from reference photographs'))
 P.report['boats']=records
 print('Boats:',len(records),flush=True)

def kupittaa(P):
 P.disable('Kupittaa_skating_loop','Kupittaa_skating_loop_v2','Kupittaa_ice_rink_v3','Kupittaa_traffic_town')
 record={};track=next(f for f in SOURCE if f['id']=='way/49802890');l=track['g'];width=float(track['tags']['width']);route=l.buffer(width/2,join_style=1).intersection(BOUND)
 m=Mesh();ground.surface(m,route,col('4e5960',11),surface,lift=.09);close_surface_edges(m,.09);P.emit(m,'Kupittaa_skating_route','Kupittaa',False)
 # Low flush edging, not hockey boards. Grass stays visible within the winding track.
 edge=route.buffer(.12).difference(route);m=Mesh();ground.surface(m,edge,col('aaa99c',15),surface,lift=.105);P.emit(m,'Skating_route_edging','Kupittaa',False)
 record.update(skating_source=track['id'],centerline_length_m=l.length,width_m=width,surface='summer asphalt; no permanent ice or hockey boards',centerline_geometry=mapping(l),surface_geometry=mapping(route))
 # Add the actual mapped traffic-town lanes that older updates guessed between crossing nodes.
 traffic=[f for f in SOURCE if f['tags'].get('sport')=='bicycle_car'];network=unary_union([f['g'].buffer(number(f['tags'],'width',2.5)/2,join_style=1) for f in traffic]).intersection(BOUND)
 m=Mesh();ground.surface(m,network,col('555e63',11),surface,lift=.093)
 for f in traffic:
  for line in lines(f['g']):
   for d in np.arange(1,line.length-1,3):a=line.interpolate(d);b=line.interpolate(min(line.length,d+1));p=LineString([a,b]).buffer(.035,cap_style=2);ground.surface(m,p,WHITE,surface,lift=.102)
 P.emit(m,'Traffic_town_mapped_lanes','Kupittaa',False)
 record['traffic_town_source_ways']=[f['id'] for f in traffic]
 # Reconstruct the existing hall part. Its OSM footprint, not a freehand rectangle, clips the curved roof.
 part=BYID['way/1384102179']['g'];parent=BYID['way/48381043']['g'];c,u,v,L,B=axes(part)
 yy=max(height(x,z) for x,z in segmentize(part.exterior,5).coords);samples=np.array(part.exterior.coords);extent=((samples-c)@u);xmin,xmax=extent.min(),extent.max();mid=(xmin+xmax)/2;half=(xmax-xmin)/2
 def roof(x,z):
  q=np.clip((np.dot(np.array([x,z])-c,u)-mid)/half,-1,1);return yy+2.8+15.2*max(0,1-q*q)**.62
 m=Mesh();cp=segmentize(part,1.5);sides(m,cp,lambda x,z:height(x,z)-.1,yy+2.8,col('aaa9a0',4));sides(m,cp,yy+2.8,roof,col('567180',6))
 for a,b in zip(np.linspace(xmin,xmax,65),np.linspace(xmin,xmax,65)[1:]):
  poly=Polygon([c+u*x+v*z for x,z in [(a,-B),(b,-B),(b,B),(a,B)]]).intersection(part)
  surface(m,poly,roof,col('8b9697',8),1.5)
 # Mullions follow actual boundary segments, including the inset glazed facade.
 for ring in [orient(part,1).exterior]:
  for aa,bb in zip(ring.coords,list(ring.coords)[1:]):
   aa=np.array(aa);bb=np.array(bb);dd=bb-aa;ln=np.linalg.norm(dd);du0=dd/ln;normal=np.array([du0[1],-du0[0]])
   if abs(np.dot(du0,u))<.7:continue
   edgepts=[aa+dd*t+normal*.055 for t in np.linspace(0,1,max(2,int(ln/1.2)+1))]
   for q0 in edgepts:
    if roof(*q0)>yy+3:beam(m,[q0[0],yy+2.8,q0[1]],[q0[0],roof(*q0)-.05,q0[1]],.045,col('c7d0d0',19))
   for y0 in np.arange(yy+3.5,yy+17.5,1.15):
    for a0,b0 in zip(edgepts,edgepts[1:]):
     if min(roof(*a0),roof(*b0))>y0+.1:beam(m,[a0[0],y0,a0[1]],[b0[0],y0,b0[1]],.027,col('bec6c6',19))
 annex=parent.difference(part);slab(m,annex,lambda x,z:height(x,z)-.2,yy+3.4,col('a5a99f',4))
 # Entry faces the reviewed southwest Street View camera, with glazed vestibule and cylindrical vents.
 from pyproj import Transformer
 tr=Transformer.from_crs(4326,3067,always_xy=True);camera=(np.array(tr.transform(22.2919371,60.4464531))-REG['translation_epsg3067'])@np.array(REG['rotation']).T;camera[1]+=REG['depth_m']
 q=np.array(nearest_points(part.boundary,Point(camera))[0].coords[0]);n=camera-q;n/=np.linalg.norm(n);du=np.array([-n[1],n[0]]);front=q+n*1.5
 slab(m,Polygon([q+du*x+n*z for x,z in [(-5,0),(5,0),(5,2.6),(-5,2.6)]]),yy,yy+3,col('344f5a',21))
 prism(m,q+n*1.4,du,10.6,3.1,yy+3,yy+3.24,col('c4c8c2',5))
 for x in np.arange(-4.8,5,.95):qq=front+n*1.13+du*x;beam(m,[qq[0],yy,qq[1]],[qq[0],yy+3,qq[1]],.045,col('d0d4cb',19))
 for x in [8,11,14,17]:qq=q+du*x+n*1.8;cylinder(m,qq[0],height(*qq),qq[1],1.18,4,col('969e9d',5),24);cylinder(m,qq[0],height(*qq)+4,qq[1],1.23,1.0,col('424d54',19),24)
 sign=q+n*2.88;panel(m,[sign[0],yy+3.7,sign[1]],du,10,.7,col('263b46',19));lettering(m,'KUPITTAA KEILAILU',[sign[0]+n[0]*.025,yy+3.7,sign[1]+n[1]*.025],du,9.4,.43,WHITE)
 P.emit(m,'Kupittaa_hall_and_bowling_entrance','Kupittaa',True)
 for f in BUILDINGS:
  if f['id']=='way/48381043' or f['g'].intersection(parent.buffer(.15)).area/f['g'].area>.95:P.disable('Building_'+f['id'].replace('/','_'))
 record['hall']=dict(source='way/1384102179',parent='way/48381043',height_m=18,height_basis='OSM height; estimated curved roof and glazing from Google Street View September 2020',base_y=yy,entry=q.tolist())
 P.report['kupittaa']=record
 print('Kupittaa:',round(l.length,1),'m track,',len(traffic),'traffic-town lanes',flush=True)
