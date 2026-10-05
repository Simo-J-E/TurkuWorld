"""Saved 0.4.1 market, Centrum and arcade geometry; no runtime generation needed.
City's 2025 market diagram is registered to three OSM pavilion centroids. It is
schematic, not a survey: stall dimensions, occupancy, facade heights and columns
are explicitly estimates. See Documentation/UPDATE_041.md for visual references.
"""
from citykit import *
from street_geometry_040 import lettering
from landmark_geometry_040 import table

SPEC={b['id']:b for b in json.loads((DATA/'building-estimates.json').read_text())}
CENTRUM=['way/1112703064','way/1112703065','way/1112701257','way/1112703050','way/1112703058']
PAV=['relation/14465620','relation/14465618','way/1086675770']

def glazed(m,g,y0,y1,spacing=1.5,tint=GLASS):
 """Opaque sealed glazing with dimensional aluminium mullions, no missing walls."""
 sides(m,g,y0,y1,tint)
 for p in polygons(g):
  for ring in [p.exterior,*p.interiors]:
   for d in np.arange(0,ring.length,spacing):
    q=ring.interpolate(d);cylinder(m,q.x,y0,q.y,.045,y1-y0,col('242e33',19),4)
 sides(m,g.buffer(.018),y0,y0+.075,col('2f373a',19));sides(m,g.buffer(.018),y1-.075,y1,col('2f373a',19))

def market(P):
 market=next(f['g'] for f in STREET if f['id']=='way/621404185')
 controls=np.array([[241,545,1],[790,1280,1],[1348,548,1]],float)
 world=np.array([BYID[i]['g'].centroid.coords[0] for i in PAV])
 affine=np.linalg.solve(controls,world)
 def q(x,y):return np.array([x,y,1.])@affine
 u=affine[0]/np.linalg.norm(affine[0]);v=affine[1]/np.linalg.norm(affine[1])
 def pixpoly(coords):return Polygon([q(*p) for p in coords])
 def rect(x,y,w,h):return pixpoly([(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)])
 for i in range(24):P.disable(f'Detail_Market_stall_{i:02}')
 pavilions=[];exclusions=[]
 for oid in PAV:
  f=BYID[oid];original=f['g'];outer=Polygon(original.exterior);cores=[Polygon(r) for r in original.interiors]
  if not cores:cores=[BYID['way/991888495']['g']]
  P.disable('Detail_Kauppatori_Pavilion_'+oid.replace('/','_')+'_0')
  y=max(height(*a) for a in outer.exterior.coords)+.075;m=Mesh();solid=Mesh()
  # A thin continuous canopy spans separate service cores and the open passage.
  slab(solid,outer,y+3.45,y+3.66,col('b5b9b4',8))
  underside=outer.difference(unary_union(cores));surface(m,underside,y+3.43,col('ac8a57',3))
  core_records=[]
  for core in cores:
   slab(solid,core,min(height(*a) for a in core.exterior.coords)-.10,y+4.40,col('a4a8a3',8))
   # Timber ribs curve outward towards the canopy, as in the architect's photos.
   cc=np.array(core.centroid.coords[0]);ring=core.exterior
   for d in np.arange(0,ring.length,.32):
    p=np.array(ring.interpolate(d).coords[0]);n=p-cc;n/=max(np.linalg.norm(n),1e-6)
    path=[]
    for t in np.linspace(0,1,7):
     out=.06+1.3*t**4;pp=p+n*out
     if not outer.buffer(-.08).covers(Point(pp)):pp=p+n*.06
     path.append([pp[0],y+.17+t*3.22,pp[1]])
    for a,b in zip(path,path[1:]):beam(m,a,b,.055,col('bb965e',3),4)
   # Modest roof upstand, rather than the previous large pill-shaped upper slab.
   sides(m,core.buffer(.03),y+3.7,y+4.4,col('b9bcb5',8))
   core_records.append(mapping(core))
  # Glazed ends terminate before the middle passage of pavilion B.
  c,long,side,L,W=axes(outer);available=outer.buffer(-.45).difference(unary_union(cores).buffer(.20))
  endmask=unary_union([Polygon([c+long*a+side*b for a,b in [(s*(L/2-8),-W),(s*(L/2),-W),(s*(L/2),W),(s*(L/2-8),W)]]) for s in [-1,1]])
  for glass in polygons(available.intersection(endmask)):
   if glass.area<1:continue
   slab(solid,glass,y-.06,y+.12,col('969895',7));glazed(solid,glass,y+.12,y+3.43,1.3)
  supports=[]
  for d in np.arange(0,outer.exterior.length,4.0):
   p=np.array(outer.exterior.interpolate(d).coords[0]);p+=(np.array(outer.centroid.coords[0])-p)*.012
   if unary_union(cores).distance(Point(p))<.4:continue
   bottom=height(*p)+.06;cylinder(solid,p[0],bottom,p[1],.065,y+3.46-bottom,METAL,8);supports.append([*p,bottom,y+3.46])
  tag=oid.replace('/','_');P.emit(solid,'Market_pavilion_'+tag,'Market pavilions',True);P.emit(m,'Market_timber_'+tag,'Market pavilions',False,detail_distance=240)
  pavilions.append(dict(source=oid,footprint=mapping(outer),cores=core_records,base_y=y,roof_top_y=y+3.66,columns=supports));exclusions.append(outer.buffer(2))
 # The official diagram has two diagonal aisles meeting at a circular junction.
 intersection=q(801,819)
 corridors=unary_union([LineString([q(465,483),intersection,q(1137,1155)]).buffer(2.0,cap_style=2),LineString([q(1137,483),intersection,q(465,1155)]).buffer(2.0,cap_style=2),Point(intersection).buffer(3)])
 trading=rect(801,819,672,672)
 paving=Mesh();ground.surface(paving,market,col('b6b2a4',12),surface,lift=.105)
 ground.surface(paving,corridors.intersection(market),col('989995',7),surface,lift=.112)
 # Dark granite bands distinguish the trading grid and the broad circulation zone.
 lines0=[]
 for x in np.linspace(465,1137,9):lines0.append(LineString([q(x,483),q(x,1155)]).buffer(.035))
 for yy in np.linspace(483,1155,9):lines0.append(LineString([q(465,yy),q(1137,yy)]).buffer(.035))
 bands=unary_union(lines0).difference(corridors).intersection(market)
 ground.surface(paving,bands,col('737978',7),surface,lift=.119)
 P.emit(paving,'Market_granite_square','Market paving',False)
 specs=[]
 # Pixel centres digitised from the city's 2025 schematic; occupancy is a representative day.
 for xy in [(500,1068),(548,1020),(593,971),(638,920),(683,870),(728,828)]:specs.append((*xy,48,35,'flowers',-45))
 for xy in [(970,935),(1022,987),(1075,1040)]:specs.append((*xy,54,39,'produce',45))
 for xy in [(570,1125),(649,1125),(728,1125),(848,1125),(927,1125),(1007,1125),(649,1042),(726,1042)]:specs.append((*xy,60,36,'produce',0))
 for xy in [(688,998),(762,998),(841,998),(918,998),(726,974),(800,974),(875,974),(756,915),(840,915),(805,890),(812,1058),(891,1058),(970,1058)]:specs.append((*xy,62,13,'grower',0))
 for xy in [(591,693),(844,693),(674,777),(927,779),(1007,776),(592,455),(844,455),(1028,455)]:specs.append((*xy,51,36,'cafe',0))
 for xy in [(674,610),(845,610),(1060,690)]:specs.append((*xy,58,34,'daily',0))
 occupied=[];stalls=[]
 def free(p):return market.buffer(-.4).covers(p) and not any(p.intersects(e) for e in exclusions) and p.intersection(corridors.buffer(.15)).area<.02 and not any(p.distance(e)<.75 for e in occupied)
 for x,yy,w,h,kind,angle in specs:
  c=q(x,yy);a=math.radians(angle);axis=u*math.cos(a)+v*math.sin(a);axis/=np.linalg.norm(axis);cross=np.array([-axis[1],axis[0]])
  L=w*np.linalg.norm(affine[0]);W=h*np.linalg.norm(affine[1]);p=Polygon([c+axis*dx+cross*dz for dx,dz in [(-L/2,-W/2),(L/2,-W/2),(L/2,W/2),(-L/2,W/2)]])
  if not free(p):continue
  occupied.append(p);y=max(height(*a) for a in p.exterior.coords)+.13;m=Mesh();structure=Mesh();index=len(stalls)
  cloth=col({'flowers':'e7d6ad','produce':'c9b884','grower':'688360','cafe':'aa5947','daily':'7a8e9c'}[kind],29)
  # Low tables remain open to the aisles; canopies have collision only on their frames.
  prism(structure,c,axis,L-.3,min(W*.52,1.0),y+.73,y+.86,col('957449',3))
  for dx in [-L/2+.15,L/2-.15]:
   for dz in [-W/2+.10,W/2-.10]:
    pp=c+axis*dx+cross*dz;cylinder(structure,pp[0],height(*pp)+.105,pp[1],.035,y+(2.28 if kind!='grower' else .76)-height(*pp)-.105,METAL,4)
  if kind!='grower':
   for side in [-1,1]:
    a0=c-axis*L/2;b0=c+axis*L/2;a1=a0+cross*side*W/2;b1=b0+cross*side*W/2
    quad=[(a0[0],y+2.65,a0[1]),(b0[0],y+2.65,b0[1]),(b1[0],y+2.25,b1[1]),(a1[0],y+2.25,a1[1])];m.quad(*quad,cloth);m.quad(*reversed(quad),cloth)
   front=c+cross*(W/2+.015);panel(m,[front[0],y+2.15,front[1]],axis,L,.20,cloth)
   label={'flowers':'KUKKIA','produce':'TORIN SATO','cafe':'TORIKAHVI','daily':'TORIPUOTI'}[kind];lettering(m,label,[front[0],y+2.15,front[1]],axis,L*.75,.15,col('f1ead9'))
  for d in np.linspace(-L*.38,L*.38,max(3,int(L/.7))):
   pp=c+axis*d;prism(m,pp,axis,.55,.45,y+.86,y+1.04,col('937349',3))
   for dx in [-.14,.13]:
    aa=pp+axis*dx
    if kind=='flowers':
     cylinder(m,aa[0],y+1.0,aa[1],.12,.21,col('675c4d'),6);cylinder(m,aa[0],y+1.21,aa[1],.16,.18,col(['b86178','ddd092','cd7270'][index%3]),6)
    else:cylinder(m,aa[0],y+1.02,aa[1],.14,.12,col(['a48f35','b4593a','85964a'][index%3]),6)
  P.emit(structure,f'Market_stand_{index:02}_solid','Market stalls',True);P.emit(m,f'Market_stand_{index:02}_display','Market stalls')
  stalls.append(dict(kind=kind,diagram_pixel=[x,yy],center=[c[0],y,c[1]],footprint=mapping(p),estimated=True))
 # Cafe seats in the upper and side blocks shown in the diagram, outside every aisle.
 furniture=Mesh();seats=[]
 candidates=[(x,y) for x in range(510,1100,53) for y in [500,546]]+[(x,y) for x in [484,536,588] for y in [604,744,794]]+[(x,y) for x in [875,928,981,1034] for y in [836,877]]
 for x,y in candidates:
  c=q(x,y);p=Point(c).buffer(1.25)
  if not free(p):continue
  table(furniture,c,height(*c)+.12,u);occupied.append(p);seats.append(c.tolist())
 P.emit(furniture,'Market_cafe_furniture','Market furniture')
 P.report['market']=dict(outline=mapping(market),outline_source='way/621404185',diagram_to_world_affine=affine.tolist(),control_pixels=controls[:,:2].tolist(),control_world=world.tolist(),pavilions=pavilions,stalls=stalls,cafe_tables=seats,clear_diagonal_aisles=mapping(corridors),trading_area=mapping(trading),minimum_stall_gap_m=.75,basis='City 2025 schematic registered to OSM pavilion centres; stalls and occupancy are approximate, not surveyed')
 print('Market:',len(stalls),'stands,',len(seats),'cafe tables',flush=True)

def centrum(P):
 for id in CENTRUM:P.disable('Building_'+id.replace('/','_'))
 P.disable('Marilyn_Vegas_frontage')
 outer=unary_union([BYID[i]['g'] for i in CENTRUM]);main=BYID[CENTRUM[0]]['g'];base=SPEC[CENTRUM[0]]['base'];soffit=base+3.65;top=base+10.45
 roads=unary_union([f['g'] for f in FEATURES if f['kind']=='roads' and f['tags'].get('name') in ['Eerikinkatu','Kristiinankatu','Eerikinrinne']])
 other=unary_union([f['g'] for f in BUILDINGS if f['id'] not in CENTRUM and f['id']!='way/90088627'])
 exposed=[];recesses=[]
 for poly in polygons(outer):
  poly=orient(poly,1)
  for a,b in zip(poly.exterior.coords,list(poly.exterior.coords)[1:]):
   a=np.array(a);b=np.array(b);L=np.linalg.norm(b-a)
   if L<1.0:continue
   u=(b-a)/L;n=np.array([u[1],-u[0]]);c=(a+b)/2
   if roads.distance(Point(c))>19 or other.contains(Point(c+n*.15)):continue
   exposed.append((a,b,u,n,L))
   recesses.append(Polygon([a+n*.08,b+n*.08,b-n*2.15,a-n*2.15]))
 core=main.difference(unary_union(recesses)).buffer(0)
 solid=Mesh();trim=Mesh();columns=[];frontages=[]
 slab(solid,outer,soffit,top,col('deded4',5));surface(trim,outer,top+.012,col('626b6d',10))
 # Seal the main retail volume and put all glazing on its own recessed wall.
 slab(solid,core,lambda x,z:height(x,z)-.18,soffit,col('293b43',21))
 # Separate open walkway and slab above, with a timber soffit and square stone piers.
 surface(trim,outer.difference(core),soffit-.015,col('98744d',3))
 corner=np.array([26.02,655.58])
 for a,b,u,n,L in exposed:
  c=(a+b)/2
  for y in np.arange(soffit+.15,top,.58):
   panel(trim,[c[0]+n[0]*.014,y,c[1]+n[1]*.014],u,L,.018,col('a9aca8',5))
  # Large curtain-wall corner wraps both streets; elsewhere a low horizontal band.
  ll=LineString([a,b]);corner_near=ll.distance(Point(corner))<13
  if corner_near:
   width=min(L,18.5);d=np.clip(ll.project(Point(corner)),width/2,L-width/2);gc=a+u*d+n*.026;y0=soffit+.65;y1=top-.72
  else:width=max(0,L-3);gc=c+n*.026;y0=soffit+.7;y1=soffit+2.10
  if width>2:
   panel(trim,[gc[0],(y0+y1)/2,gc[1]],u,width,y1-y0,col('304956',21))
   for off in np.linspace(-width/2,width/2,max(2,math.ceil(width/1.5)+1)):
    q=gc+u*off+n*.03;prism(trim,q,u,.07,.075,y0,y1,col('30383b',19))
   for yy in [y0,y1]+([(y0+y1)/2] if corner_near else []):panel(trim,[gc[0]+n[0]*.045,yy,gc[1]+n[1]*.045],u,width,.075,col('2b3337',19))
  # Pierson the outside of the arcade; maintain an unobstructed inner walking strip.
  if L>4:
   for d in np.linspace(.6,L-.6,max(2,math.ceil(L/5.5)+1)):
    q=a+u*d-n*.42
    if core.distance(Point(q))<.65 or any(np.linalg.norm(q-np.array(c['xz']))<1 for c in columns):continue
    low=height(*q)+.08;foot=prism(solid,q,u,.46,.52,low-.06,soffit+.01,col('777c78',19));prism(trim,q,u,.53,.59,low,low+.15,col('5d6564',19))
    columns.append(dict(xz=q.tolist(),bottom_y=low-.06,top_y=soffit+.01,footprint=mapping(foot),source='Street View observed colonnade; estimated spacing and section'))
  if corner_near and L>12:
   label=c+n*.10;lettering(trim,'CENTRUM',[label[0],top+.65,label[1]],u,11.2,1.10,col('b75858',19))
 # Author the broad shopfront directly on the recessed wall, not an assumed setback
 # from the overhang. Its setback varies at the chamfer and along the mapped facade.
 for poly in polygons(core):
  ring=list(orient(poly,1).exterior.coords)
  for a,b in zip(ring,ring[1:]):
   a=np.array(a);b=np.array(b);L=np.linalg.norm(b-a)
   if L<3:continue
   u=(b-a)/L;n=np.array([u[1],-u[0]]);c=(a+b)/2+n*.035
   if roads.distance(Point(c))>21 or other.contains(Point(c+n*.1)):continue
   bottom=max(height(*a),height(*b))+.13;glass_top=soffit-.68
   panel(trim,[c[0],(bottom+glass_top)/2,c[1]],u,L,glass_top-bottom,col('4a6571',21))
   for d in np.arange(.10,L,1.65):
    q=a+u*d+n*.065;prism(trim,q,u,.075,.075,bottom,glass_top,col('2a3236',19))
    display=q+u*.55+n*.02
    if d+.7<L:
     panel(trim,[display[0],bottom+.75,display[1]],u,.55,.65,col(['84927e','bea483','9a6659'][int(d)%3],19))
   panel(trim,[c[0]+n[0]*.045,glass_top+.34,c[1]+n[1]*.045],u,L,.65,col('252f33',19))
   if L>9:
    cc=c+n*.06;lettering(trim,'K-SUPERMARKET',[cc[0],glass_top+.34,cc[1]],u,min(L-1,14),.47,WHITE)
    for dx in [-.56,.56]:
     q=c+u*dx+n*.04;panel(trim,[q[0],bottom+1.34,q[1]],u,1.05,2.65,col('37505c',21));beam(trim,[q[0]+n[0]*.05,bottom+1,q[1]+n[1]*.05],[q[0]+n[0]*.05,bottom+1.48,q[1]+n[1]*.05],.018,WHITE)
   for d in np.arange(.4,L-.4,.8):
    q=a+u*d+n*.086;panel(trim,[q[0],bottom+.4,q[1]],u,.58,.14,col('ced2c5',19))
   frontages.append(dict(a=a.tolist(),b=b.tolist(),length_m=L))
 P.emit(solid,'Centrum_shell_and_columns','Centrum architecture',True);P.emit(trim,'Centrum_shopfront_and_cladding','Centrum architecture',detail_distance=280)
 P.report['centrum']=dict(replaced_parts=CENTRUM,upper_outline=mapping(outer),retail_core=mapping(core),base_y=base,soffit_y=soffit,roof_y=top,columns=columns,frontages=frontages,store_name='K-Supermarket Centrum',basis='OSM footprint + Google Street View July 2026; facade heights, pier positions and cladding divisions estimated')
 print('Centrum:',len(columns),'columns,',round(sum(f['length_m'] for f in frontages),1),'m storefront',flush=True)

def supports(P):
 """Audit every low elevated building part; support only genuinely clear edges.
 High roof/balcony parts are not blindly treated as missing ground-floor columns.
 Generic results are estimates, separately recorded from the photographed corner.
 """
 records=[];audited=[];soffits=[]
 groundparts=[(b,BYID[b['id']]['g']) for b in SPEC.values() if b['min_height']<.2 and b['id'] in BYID and b['id']!=b['parent_id']]
 road=unary_union([shape(f['geometry']) for f in json.loads((DATA/'road-surfaces.geojson').read_text())['features'] if f['properties']['class']=='asphalt']).buffer(.35)
 wet=WATER.buffer(.3)
 walking=[l for f in FEATURES if f['kind']=='roads' and f['tags'].get('highway') in ['footway','pedestrian','path','steps','cycleway'] for l in lines(f['g'])]
 walking_tree=STRtree(walking)
 for id,b in SPEC.items():
  if id in CENTRUM or id in ['way/526090187','way/526090188','way/685818259'] or id not in BYID or not 2.6<=b['min_height']<=4.4:continue
  f=BYID[id];t=f['tags'];g=f['g'];low=b['base']+b['min_height']
  if t.get('building:part') in ['balcony','roof'] or t.get('building:material')=='glass' or g.area<8:continue
  audited.append(id);blocked=unary_union([p for s,p in groundparts if s['parent_id']==b['parent_id'] and s['id']!=id and p.intersects(g.buffer(.5))])
  openarea=g.difference(blocked.buffer(.25))
  if openarea.area<3:continue
  m=Mesh();added=[]
  # Close the underside at the actual min-height; the old shell only had a cap
  # at roof eaves, so columns could look detached when viewed from below.
  slab(m,g,low-.10,low+.015,col('aaa99e',5))
  soffits.append(dict(source=id,footprint=mapping(g),underside_y=low-.10))
  for p in polygons(openarea):
   ring=p.buffer(-.35).exterior if p.buffer(-.35).geom_type=='Polygon' and not p.buffer(-.35).is_empty else p.exterior
   for d in np.arange(.7,ring.length,5.5):
    q=np.array(ring.interpolate(d).coords[0]);bottom=height(*q)+.045
    if not 2.2<low-bottom<5.2 or not BOUND.buffer(-.5).covers(Point(q)) or road.covers(Point(q)) or wet.covers(Point(q)):continue
    # Preserve a 1.9 m centre corridor on mapped paths beneath the overhang.
    if len(walking_tree.query(Point(q).buffer(.95),predicate='intersects')):continue
    if blocked.distance(Point(q))<.65 or any(np.linalg.norm(q-np.array(r['xz']))<3.4 for r in records+added):continue
    c,u,v,L,W=axes(g);foot=prism(m,q,u,.40,.40,bottom-.035,low+.025,col('9b9b8f',5))
    added.append(dict(source=id,xz=q.tolist(),bottom_y=bottom-.035,top_y=low+.025,footprint=mapping(foot),basis='Estimated support for OSM-tagged low elevated part; not individually photo-surveyed'))
  P.emit(m,'Arcade_support_'+id.replace('/','_'),'Estimated arcade supports',True);records.extend(added)
 P.report['arcade_audit']=dict(candidate_parts=audited,columns=records,soffits=soffits,mapped_path_center_clearance_m=.95,excluded='High stacked storeys, balconies, glass parts, roads, mapped paths, water, supported footprints and tiny strips',coverage='All qualifying mapped parts inside the project, not every facade in Turku')
 print('Arcade audit:',len(audited),'parts,',len(records),'estimated columns',flush=True)

def main():
 p=Patch('041','0.4.1','2026-10-03');market(p);centrum(p);supports(p)
 # Both source defaults and the existing serialized scene must use the new speed.
 for id,(typ,body) in list(p.docs.items()):
  if typ=='114' and '  sprintSpeed: 8\n' in body:p.docs[id]=(typ,body.replace('  sprintSpeed: 8\n','  sprintSpeed: 35\n'))
 p.report['player']=dict(walk_speed_m_s=4.5,shift_speed_m_s=35,maximum_motion_step_m=.25,input='Input System; left or right Shift',runtime_verification='Not run: Unity Editor unavailable')
 p.save();print('Saved complete 0.4.1 scene.',flush=True)
if __name__=='__main__':main()
