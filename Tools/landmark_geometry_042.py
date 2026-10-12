"""Reference-led library, Wiklund and station exterior reconstruction.
Footprints are OSM. Heights and facade divisions are estimates; no photos copied.
"""
from facade_tools import *
from street_geometry_040 import disc,facepoly
SPEC={b['id']:b for b in json.loads((DATA/'building-estimates.json').read_text())}
LIBRARY_IDS=['way/29900658','way/1068249738','way/1068249735','way/1068249736','way/1068249737','way/44173779','way/1390420511','way/1390420510','way/1390420509','way/1390420508','way/1313304694','way/1313304695','way/714092993']
WIKLUND_IDS=['way/465777801','way/674080354']

def library(P):
 retire(P,LIBRARY_IDS);m=Mesh();detail=Mesh();base=2.8;old=BYID['way/1068249738']['g'];top=base+12.6
 slab(m,old,base-.18,top,col('b16a55',2));slab(m,old.buffer(.16),base-.15,base+1.25,col('8f918d',7))
 hip(m,old.buffer(.20,join_style=2),top,top+3.65,col('986b60',8),1.9)
 # Two full-height window banks, stone pilasters, cornices and dentils distinguish
 # the historic building from the apartment-window generator it replaces.
 for a,b,u,n,L in facade_edges(old,5.5,.20):
  outward=Point((a+b)/2+n*.5)
  if old.contains(outward):continue
  bays=max(1,round(L/4.1));bw=L/bays
  for k in range(bays):
   c=a+u*(k+.5)*bw
   for yy in [base+3.35,base+8.5]:window(detail,c,u,n,yy,min(2.0,bw*.57),3.5,col('d1d3c5',22),col('587878',21),2)
   pp=a+u*k*bw+n*.17
   prism(detail,pp,u,.54,.26,base+1.25,top-.8,col('d1cec1',7))
   for yy in [base+1.2,top-.9]:prism(detail,pp,u,.80,.44,yy,yy+.20,col('c0c0b4',7))
  for yy,w in [(top-.75,.38),(top-.35,.54),(top-.10,.7)]:
   prism(detail,(a+b)/2+n*.08,u,L+.04,w,yy,yy+.16,col('d7d5c8',7))
  for d in np.arange(.15,L,.52):
   c=a+u*d+n*.35;prism(detail,c,u,.20,.32,top-.57,top-.33,col('c7c7bb',7))
  # The principal doorway faces the small square at the chamfered street corner.
  if n[0]>.55 and n[1]>.60 and L>10:
   c=(a+b)/2+n*.25;ped=8.6
   facepoly(detail,[(-ped/2,0),(ped/2,0),(0,2.6)],[c[0],top-.08,c[1]],u,col('cac9bb',7))
   facepoly(detail,[(-ped/2+.55,.26),(ped/2-.55,.26),(0,2.14)],[c[0]+n[0]*.04,top-.08,c[1]+n[1]*.04],u,col('999d93',7))
   label(detail,'BIBLIOTHECA',[c[0]+n[0]*.05,top-1.05,c[1]+n[1]*.05],u,9.8,.55,col('c6ad69'))
   window(detail,c,u,n,base+2.2,1.85,2.75,col('c7c4b5',7),col('624735',3),1)
   start=c+n*3.15;stairs(m,start,-n,3.2,2.7,height(*start)+.09,base+.95,detail)
   for off in [-6.5,6.5]:
    cc=c+u*off-n*.4;disc(detail,[cc[0],top+1.12,cc[1]],u,.48,col('dbd8c9'),.02)
    disc(detail,[cc[0]+n[0]*.04,top+1.12,cc[1]+n[1]*.04],u,.32,GLASS,.02)
 dome=BYID['way/1068249737']['g'];dc=np.array(dome.centroid.coords[0]);r=math.sqrt(dome.area/math.pi)
 slab(m,dome,base-.15,base+6.7,col('a96650',2))
 for a,b,u,n,L in edges(dome,1):
  c=(a+b)/2;window(detail,c,u,n,base+3.8,min(1.3,L*.65),3.1,WHITE,GLASS,1)
 for j in range(8):
  t0=j/8*math.pi/2;t1=(j+1)/8*math.pi/2
  for k in range(40):
   points=[]
   for t,a0 in [(t0,k),(t1,k),(t1,k+1),(t0,k+1)]:
    ang=a0*math.tau/40;points.append((dc[0]+r*math.cos(t)*math.cos(ang),base+6.7+3.8*math.sin(t),dc[1]+r*math.cos(t)*math.sin(ang)))
   m.quad(*points,col('a36a5b',8))
 # Retain the two smaller historic parts as well as the main L-shaped block.
 # The courtyard-side part has a mapped sloping roof, not an empty hole.
 historic_parts=[]
 for oid in ['way/1068249735','way/1068249736']:
  g=BYID[oid]['g'];spec=SPEC[oid];lo=spec['wall_top_m'];hi=spec['base']+spec['height']
  plaster=oid.endswith('735');slab(m,g,base-.10,lo,col('c9c9bc',1) if plaster else col('b16a55',2))
  if plaster:hip(m,g,lo,hi,col('9b7063',8),.7)
  else:
   direction=np.array([.93,-.37]);vertices=np.array(g.exterior.coords);proj=vertices@direction;p0,p1=proj.min(),proj.max()
   roof=lambda x,z:lo+(hi-lo)*np.clip((np.dot([x,z],direction)-p0)/(p1-p0),0,1)
   slab(m,g,lo,roof,col('9b6b5e',8))
   for a,b,u,n,L in facade_edges(g,4):
    for k in range(max(1,round(L/4))):
     c=a+u*(k+.5)*L/max(1,round(L/4));window(detail,c,u,n,base+2.9,1.55,2.65,col('d1cec1',7),GLASS,1)
  historic_parts.append(dict(source=oid,footprint=mapping(g),roof_min_y=lo,roof_max_y=hi))
 P.emit(m,'Library_historic_shell','Library',True);P.emit(detail,'Library_historic_stonework','Library',detail_distance=280)
 # JKMM white plaster and full-height glazing; low news wing retains the courtyard.
 m=Mesh();detail=Mesh();parts=[]
 for id,h in [('way/1390420511',14.3),('way/1390420510',11.3),('way/714092993',4.6)]:
  g=BYID[id]['g'];slab(m,g,base-.2,base+h,col('d9d9d1',1));slab(m,g.buffer(.07),base+h,base+h+.16,col('aeb7b8',8))
  for a,b,u,n,L in facade_edges(g,5,.2):
   if id=='way/714092993':curtain(detail,a+u*.16,b-u*.16,n,base+.22,base+h-.24,1.35,'768180')
   elif L>15:
    curtain(detail,a+u*.8,b-u*.8,n,base+.22,base+3.15,1.42,'b7bcb8')
    curtain(detail,a+u*1.1,b-u*1.1,n,base+4.8,base+h-1.5,1.25,'b6bab6',.50)
   else:
    # Narrow service faces intentionally remain mostly solid white plaster.
    for yy in [base+3.8,base+7.8]:
     c=(a+b)/2;window(detail,c,u,n,yy,min(1.4,L*.4),.55,METAL,GLASS,0)
  parts.append(dict(source=id,roof_y=base+h+.16,footprint=mapping(g)))
 # Saved roof/soffit pieces for the small mapped connections.
 for id in ['way/1390420509','way/1390420508','way/1313304694','way/1313304695']:
  g=BYID[id]['g'];minh=number(BYID[id]['tags'],'building:min_level',0)*3.05
  slab(m,g,base+minh,base+max(minh+.28,4.6),col('d2d3cb',1))
 entry=np.array([433.5,741.8]);u=np.array([.824,.567]);n=np.array([-.567,.824])
 sign(detail,entry,u,n,'KIRJASTO  /  BIBLIOTEK',base+3.3,10,.43,'d2d3cb','465354')
 P.emit(m,'Library_modern_shell','Library',True);P.emit(detail,'Library_modern_glazing_and_fins','Library',detail_distance=320)
 P.report['library']=dict(parts=parts,historic_small_parts=historic_parts,old_footprint=mapping(old),historic_roof_top=top+3.65,replaced_parts=LIBRARY_IDS,basis='OSM footprint, JKMM exterior photographs and site plan, Google library exterior photographs; facade and roof dimensions estimated')
 print('Library exteriors placed',flush=True)

def elevator_front(m,c,u,n,y,width=2.2):
 # Exterior of a closed lift, not an invented walkable building interior.
 c=np.array(c)+n*.08;window(m,c,u,n,y+1.28,width,2.56,col('9aa6a8',19),col('6b7c81',19),1)
 pp=c+u*(width/2+.19)+n*.09;panel(m,[pp[0],y+1.18,pp[1]],u,.13,.27,METAL)
 disc(m,[pp[0]+n[0]*.01,y+1.20,pp[1]+n[1]*.01],u,.025,col('e7e5bf',27),0,12)
 sign(m,c,u,n,'HISSI  /  LIFT',y+2.8,width,.18,'25333a')

def wiklund(P):
 retire(P,WIKLUND_IDS);g=BYID[WIKLUND_IDS[0]]['g'];tower=BYID[WIKLUND_IDS[1]]['g'];base=SPEC[WIKLUND_IDS[0]]['base'];m=Mesh();d=Mesh();cream=col('c4c0b1',5)
 # The block crosses a two-metre ground slope. A single flat bottom left an
 # open gap along Kauppiaskatu/Eerikinkatu. Keep the roofs level, but sink the
 # lower wall into the same piecewise-planar terrain used by the pavement.
 foundation=lambda x,z:height(x,z)-.25
 podium=g.difference(tower);slab(m,segmentize(podium,1.0),foundation,base+8.15,cream);slab(m,podium,base+8.15,base+8.4,col('5b6263',10))
 slab(m,segmentize(tower,1.0),foundation,base+25.7,cream);slab(m,tower,base+25.7,base+25.95,col('b6babb',8))
 def street_glazing(a,b,n,top,bay=2.4,frame='484d4f'):
  axis=(b-a)/np.linalg.norm(b-a);length=np.linalg.norm(b-a);count=max(1,math.ceil(length/bay));width=length/count
  for k in range(count):
   c=a+axis*(k+.5)*width;bottom=height(*(c+n*.1))+.14
   window(d,c+n*.06,axis,n,(bottom+top)/2,width,top-bottom,col(frame,19),GLASS,0)
 market=np.array([210,910]);fronts=[]
 # Strip cladding and glazed lower two storeys on the two exposed street faces.
 for a,b,u,n,L in facade_edges(g,5,.3):
  c=(a+b)/2
  if g.covers(Point(c+n*.25)):continue
  if n[0]<-.2 or n[1]<-.55:
   street_glazing(a+u*.22,b-u*.22,n,base+3.6)
   curtain(d,a+u*.25,b-u*.25,n,base+4.4,base+6.7,3.2,'d3d2c9')
   prism(d,c+n*.8,u,L,1.6,base+3.82,base+3.98,col('b5b8b3',19))
   fronts.append((a,b,u,n,L))
  for yy in np.arange(base+.15,base+8.1,.34):
   c1=c+n*.055;panel(d,[c1[0],yy,c1[1]],u,L,.022,col('a9aa9f',19))
 for a,b,u,n,L in facade_edges(tower,6,.3):
  c=(a+b)/2
  for yy in np.arange(base+8.8,base+25.2,.32):
   cc=c+n*.045;panel(d,[cc[0],yy,cc[1]],u,L,.020,col('a3a79f',19))
  if L>20:
   for level in range(2,8):curtain(d,a+u*.30,b-u*.30,n,base+level*3.05+.35,base+level*3.05+1.84,1.45,'bcc6c6')
  else:
   street_glazing(a+u*L*.42,a+u*L*.63,n,base+25.5,1.0,'bbc5c6')
   if np.dot(n,market-c)>0:
    cc=a+u*L*.21
    label(d,'W',[cc[0]+n[0]*.16+.05*u[0],base+21.63,cc[1]+n[1]*.16+.05*u[1]],u,3.05,2.55,col('676d67',19))
    label(d,'W',[cc[0]+n[0]*.19,base+21.7,cc[1]+n[1]*.19],u,2.8,2.3,col('e0e3dd',27))
    label(d,'WIKLUND',[cc[0]+n[0]*.18,base+19.95,cc[1]+n[1]*.18],u,4.3,.55,WHITE)
    screen=a+u*L*.79+n*.14;panel(d,[screen[0],base+11.3,screen[1]],u,L*.27,7.0,col('182b35',28))
    label(d,'WIKLUND',[screen[0]+n[0]*.015,base+13.8,screen[1]+n[1]*.015],u,L*.25,.37,WHITE)
    for j,(txt,hx) in enumerate([('SOKOS','faf9ec'),('PRISMA','74a64b'),('ELIXIA','e1e4db')]):
     label(d,txt,[screen[0]+n[0]*.016,base+12.5-j*1.0,screen[1]+n[1]*.016],u,L*.23,.43,col(hx,27))
    sign(d,screen,u,n,'TERVETULOA',base+8.6,L*.26,.25,'182b35')
    lift=a+u*L*.52;elevator_front(d,lift,u,n,height(*lift)+.10,1.95)
  curtain(d,a+u*.12,b-u*.12,n,base+23.7,base+25.5,1.8,'939e9f')
 # Wordmarks remain real brand names, re-drawn with licensed outline typography.
 for a,b,u,n,L in fronts:
  if L<35:continue
  c=(a+b)/2
  sign(d,c-u*L*.25,u,n,'SOKOS',base+7.5,min(12,L*.35),.75,'c4c0b1','e8e8dd')
  sign(d,c+u*L*.22,u,n,'WIKLUND',base+7.5,min(14,L*.36),.70,'c4c0b1','e8e8dd')
  for k,(txt,hx) in enumerate([('PRISMA','3d823b'),('HESBURGER','b2332e'),('COFFEE HOUSE','eee9dc')]):
   p=a+u*(.2+.3*k)*L;sign(d,p,u,n,txt,base+3.57,min(10,L*.25),.42,hx,'27363a' if txt=='COFFEE HOUSE' else 'f9f6e9')
 # Walo roof terrace has a glass balustrade and a light roof-line sign.
 for a,b,u,n,L in edges(tower.simplify(.3),8):
  handrail(d,LineString([a,b]),base+25.96)
  if L>20 and n[1]<0:label(d,'WALO',[(a[0]+b[0])/2+n[0]*.15,base+27.0,(a[1]+b[1])/2+n[1]*.15],u,5.2,.8,WHITE)
 P.emit(m,'Wiklund_department_store_and_hotel','Wiklund',True);P.emit(d,'Wiklund_facades_signs_and_information','Wiklund',detail_distance=380)
 P.report['wiklund']=dict(footprint=mapping(g),tower_footprint=mapping(tower),base_y=base,podium_roof_y=base+8.4,tower_roof_y=base+25.95,foundation='Terrain-following lower wall, embedded 0.25 m; ground-floor glazing follows the street',real_names=['Sokos','Wiklund','Prisma','Hesburger','Coffee House','ELIXIA','Walo'],basis='OSM footprint and hotel part; Sokos Hotels exterior photograph and 2026 renovation page; heights and sign divisions estimated; exterior lift doors only; info board is static, not live advertising')
 print('Wiklund department store and hotel placed',flush=True)

def fuel(P):
 ids=[f['id'] for f in FEATURES if f['tags'].get('amenity')=='fuel'];records=[]
 for id in ids:
  f=BYID[id];g=f['g'];retire(P,[id]);c,u,v,L,W=axes(g);base=max(height(*p) for p in g.exterior.coords)+.08;m=Mesh();d=Mesh()
  slab(m,g,base+4.5,base+4.83,col('e8e7df',19));sides(d,g.buffer(.04),base+4.44,base+4.65,col('da352f',19))
  # A roof has no opaque side walls. The two refuelling islands remain accessible.
  for side in [-1,1]:
   pc=c+u*side*L*.22;prism(m,pc,v,W*.63,1.15,base-.06,base+.14,col('b4b5ae',15))
   cylinder(m,pc[0],base+.13,pc[1],.13,4.4,WHITE,8)
   for off in [-W*.20,W*.20]:
    q=pc+v*off;prism(m,q,u,.70,.60,base+.13,base+1.85,col('d8dcd8',19))
    for n in [u,-u]:
     pp=q+n*.36;panel(d,[pp[0],base+1.44,pp[1]],v,.45,.42,col('182e35',28));label(d,'95  98',[pp[0]+n[0]*.013,base+1.46,pp[1]+n[1]*.013],v,.38,.085,WHITE)
     hose=[q+v*.33+n*.25,q+v*.53+n*.4,q+v*.63+n*.33]
     for j in range(2):beam(d,[hose[j][0],base+1.65-j*.5,hose[j][1]],[hose[j+1][0],base+1.15-j*.5,hose[j+1][1]],.022,col('24292b'),6)
   for off in [-W*.30,W*.30]:
    q=pc+v*off;cylinder(m,q[0],base,q[1],.055,.9,col('ce3e32'),8)
  for a,b,axis,n,length in edges(g,5):sign(d,(a+b)/2,axis,n,'St1',base+4.63,min(3.3,length*.30),.38,'efeee5','d72b29')
  P.emit(m,'Fuel_station_'+id.replace('/','_'),'Fuel stations',True);P.emit(d,'Fuel_details_'+id.replace('/','_'),'Fuel stations',detail_distance=220)
  records.append(dict(source=id,brand=f['tags'].get('brand'),footprint=mapping(g),base_y=base,roof_y=base+4.83,pump_count=4,basis='Mapped St1 canopy and brand; pumps, finish and fittings estimated'))
 P.report['fuel_stations']=records;print('Fuel stations:',len(records),flush=True)
