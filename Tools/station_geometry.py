"""Kupittaa rail cutting, elevated concourse, stairs and mapped platform canopies."""
from facade_tools import *
from landmark_geometry_042 import SPEC

def clipped_mesh(path,mask):
 v,idx=mesh_arrays(path);m=Mesh();removed=0
 for ids in idx:
  tri=v[ids];xz=tri[:,[0,2]];poly=Polygon(xz)
  if not poly.intersects(mask):
   start=len(m.vertices);m.vertices.extend(tri.tolist());m.indices.extend([start,start+1,start+2]);continue
  if poly.area<1e-8:
   if not mask.covers(poly.centroid):
    start=len(m.vertices);m.vertices.extend(tri.tolist());m.indices.extend([start,start+1,start+2])
   continue
  cut=poly.difference(mask);removed+=poly.area-cut.area
  if cut.is_empty:continue
  mat=np.c_[xz,np.ones(3)];values=np.linalg.solve(mat,tri)
  temp=Mesh();surface(temp,cut,lambda x,z:float(np.array([x,z,1])@values[:,1]),tri[0,6:10])
  for k,row in enumerate(temp.vertices):
   sample=np.array([row[0],row[2],1])@values;temp.vertices[k]=sample.tolist()
  m.append(temp)
 return m,removed

def station(P):
 id='way/81894007';g=BYID[id]['g'];center=np.array(g.centroid.coords[0]);along=np.array([.565,-.825]);along/=np.linalg.norm(along);across=np.array([-along[1],along[0]])
 base=SPEC[id]['base']+.12;rail_y=base-5.8
 mask=Polygon([center+along*s+across*t for s,t in [(-34,-13),(-34,13),(260,13),(260,-13)]]).intersection(BOUND)
 # Clip ONLY the rail corridor. Its transition stops before the street bridge to
 # the north. Existing terrain outside it is copied byte-for-value, not resampled.
 replaced=[]
 for ix in [14,15]:
  for iz in [4,5,6]:
   tag=f'{ix:02}_{iz:02}';tpath=ROOT/f'Assets/Turku/Meshes/Terrain_{tag}.asset';cpath=ROOT/f'Assets/Turku/Meshes/Collision_Terrain_{tag}.asset'
   if not tpath.exists():continue
   m,area=clipped_mesh(tpath,mask)
   if area<.001:continue
   P.disable('Terrain_'+tag);P.emit(m,'Station_terrain_'+tag,'Station terrain',False,False)
   m,carea=clipped_mesh(cpath,mask);go=P.emit(m,'Station_ground_collision_'+tag,'Station terrain',True,False)
   go['components']=[(t,n,i,f.replace('  m_Enabled: 1','  m_Enabled: 0',1) if t==23 else f) for t,n,i,f in go['components']]
   sp=ROOT/f'Assets/Turku/Meshes/Streets_{tag}.asset'
   if sp.exists():
    m,sa=clipped_mesh(sp,mask)
    if sa>.001:P.disable('Streets_'+tag);P.emit(m,'Station_paths_'+tag,'Station terrain',True,False)
   replaced.append(dict(chunk=tag,removed_terrain_area_m2=area,removed_collision_area_m2=carea))
 m=Mesh();trim=Mesh()
 def railway_height(x,z):
  s=np.dot(np.array([x,z])-center,along)
  # 1:8-ish transition at the northwest end joins unmodified ground.
  drop=5.8*np.clip((s+34)/42,0,1)
  return height(x,z)-drop
 ground.surface(m,mask,col('797c77',13),lambda mesh,poly,h,c,spacing=0:surface(mesh,poly,railway_height,c,spacing=2))
 # Continuous retaining faces seal the lowered ground against the original terrain.
 retaining=mask.buffer(.32,join_style=2).difference(mask.buffer(-.08,join_style=2)).intersection(BOUND)
 slab(m,segmentize(retaining,2),lambda x,z:railway_height(x,z)-.12,lambda x,z:height(x,z)+.08,col('aaada7',4))
 # A solid ring exposes an inward wall to the tracks as well as an outward
 # face to the surrounding ground; one outward polygon was back-face culled.
 P.emit(m,'Station_rail_cutting','Station terrain',True);m=Mesh()
 for f in FEATURES:
  if f['tags'].get('railway')!='rail':continue
  for l in lines(f['g'].intersection(mask)):
   for d in np.arange(.2,l.length,.7):
    q=l.interpolate(d);u=tangent(l,d);pp=np.array(q.coords[0]);prism(trim,pp,np.array([-u[1],u[0]]),2.55,.23,railway_height(*pp)+.04,railway_height(*pp)+.14,col('60615a',15))
   for side in [-1,1]:
    rr=l.offset_curve(side*.762)
    for line in lines(rr):
     for a,b in zip(line.coords,list(line.coords)[1:]):beam(trim,[a[0],railway_height(*a)+.20,a[1]],[b[0],railway_height(*b)+.20,b[1]],.055,METAL,6)
 # Platform outline and canopy extents are the mapped OSM roof footprints.
 platform_records=[];stairs_records=[]
 retire(P,[id,'way/526090187','way/526090188']);P.disable('Kupittaa_station_v3','Kupittaa_station_landmark')
 for oid in ['way/526090187','way/526090188']:
  roof=BYID[oid]['g'];c,u,v,L,W=axes(roof);platform=roof.buffer(.18,join_style=2).intersection(mask)
  def platform_y(x,z):return railway_height(x,z)+.66
  slab(m,platform,lambda x,z:railway_height(x,z)-.12,platform_y,col('b4b5ae',15))
  # The butterfly canopy is low and thin, with red steel beneath its edges.
  def roof_y(x,z):return platform_y(x,z)+3.15+abs(np.dot(np.array([x,z])-c,v))*.07
  sides(m,roof,lambda x,z:roof_y(x,z)-.17,roof_y,col('a8adaa',8));surface(m,roof,roof_y,col('b7bbb6',8),spacing=2)
  under=Mesh();surface(under,roof,lambda x,z:roof_y(x,z)-.17,col('814e44',19),spacing=2)
  for j in range(0,len(under.indices),3):under.indices[j+1],under.indices[j+2]=under.indices[j+2],under.indices[j+1]
  m.append(under)
  for d in np.arange(-L/2+2,L/2-1,7):
   q=c+u*d
   if not roof.covers(Point(q)):continue
   cylinder(m,q[0],platform_y(*q),q[1],.11,roof_y(*q)-.17-platform_y(*q),col('754a42',19),8)
  for a,b,uu,n,ll in edges(platform,8):
   if abs(np.dot(uu,u))>.95:
    edge=LineString([a-n*.28,b-n*.28]).buffer(.055,cap_style=2)
    surface(trim,edge,lambda x,z:platform_y(x,z)+.013,col('ece2b7'))
  platform_records.append(dict(source=oid,footprint=mapping(platform),roof_footprint=mapping(roof)))
 # Elevated, hollow exterior structure; the tracks remain open under the floor.
 slab(m,g,base-.38,base,col('b5b9b5',15));slab(m,g.buffer(.18,join_style=2),base+3.3,base+3.53,col('bfc7c6',8))
 entries=[]
 for a,b,u,n,L in edges(g.simplify(.15),4):
  if abs(np.dot(u,across))>.85:
   # The covered platform stairs enter these long faces. Leave real openings
   # through both glass and spandrel, rather than a collider across the landing.
   sgn=1 if np.dot(n,along)>0 else -1
   head=center-across*sgn*4.0+along*sgn*7.6
   d=float(np.clip(np.dot(head-a,u),1.5,L-1.5));entry=a+u*d
   entries.append(dict(center=entry.tolist(),width_m=2.8,normal=n.tolist()))
   for aa,bb in [(a,a+u*(d-1.4)),(a+u*(d+1.4),b)]:
    wall=LineString([aa,bb]).buffer(.11,cap_style=2)
    slab(m,wall,base,base+.71,col('66747a',19))
    curtain(m,aa,bb,n,base+.70,base+3.18,1.45,'384f59')
   slab(m,LineString([a,b]).buffer(.11,cap_style=2),base+3.17,base+3.31,col('9aabae',19))
  else:
   # Entries are open at both short ends; metal-clad piers frame them.
   for aa,bb in [(a,a+u*max(.3,(L-2.8)/2)),(b-u*max(.3,(L-2.8)/2),b)]:
    wall=LineString([aa,bb]).buffer(.11,cap_style=2);slab(m,wall,base,base+3.3,col('c2c8c4',5))
  c=(a+b)/2
  if abs(np.dot(u,across))>.85:sign(trim,c,u,n,'KUPITTAA  /  KUPPIS',base+2.8,min(L-2,13),.6,'28414f')
 # Black paired legs support the concourse, with a visible air gap over the tracks.
 for s in [-1,1]:
  for t in [-8.5,8.5]:
   p=center+along*s*5.1+across*t;bottom=railway_height(*p)+.05
   beam(m,[p[0]-.32, bottom,p[1]],[p[0],base-.37,p[1]],.105,col('34454b',19),8)
   beam(m,[p[0]+.38, bottom,p[1]],[p[0],base-.37,p[1]],.105,col('34454b',19),8)
 # A covered flight reaches each platform; height comes from the lowered rail bed.
 for side,sgn in [(-1,1),(1,-1)]:
  end=center+across*side*4.0+along*sgn*7.6;start=end+along*sgn*15.5;rise=base-(railway_height(*start)+.66);bottom=base-rise
  stair=stairs(m,start,-along*sgn,2.25,15.5,bottom,base,trim)
  for k in range(10):
   t=k/9;p=start+(end-start)*t;y=bottom+rise*t
   for sd in [-1,1]:
    pp=p+across*sd*1.22;cylinder(trim,pp[0],y,pp[1],.045,2.6,METAL,6)
  # Metal sloped cover is closed on both sides; no paper-thin missing roof faces.
  ramp=Polygon([start-across*1.38,start+across*1.38,end+across*1.38,end-across*1.38])
  hh=lambda x,z:bottom+rise*np.clip(np.dot(np.array([x,z])-start,-along*sgn)/15.5,0,1)+2.65
  slab(m,ramp,lambda x,z:hh(x,z)-.15,hh,col('c0c8c7',8))
  stairs_records.append(dict(footprint=mapping(stair),bottom_y=bottom,top_y=base,start=start.tolist(),end=end.tolist()))
 # Accessible western forecourt connection, flush with terrain and the concourse.
 west=center-across*15.2;entry=center-across*11.8;land=Polygon([west-along*2,west+along*2,entry+along*2,entry-along*2]);slab(m,land,lambda x,z:min(height(x,z)-.1,base-.4),base,col('b4b5ad',15))
 for side in [-1,1]:handrail(trim,LineString([west+along*side*2,entry+along*side*2]),base)
 # Ticket/assistance signs and platform seating use actual names, not live schedules.
 for j,p in enumerate([center+along*23,center-along*20]):
  y=railway_height(*p)+.66;prism(m,p,across,2.6,.55,y+.42,y+.53,col('5a6260',19));sign(trim,p,across,-along,'RAIDE '+str(j+1),y+2.65,2.4,.3,'1d3e65')
 P.emit(m,'Kupittaa_station_structure','Kupittaa station',True);P.emit(trim,'Kupittaa_tracks_platform_fittings','Kupittaa station',False,detail_distance=350)
 P.report['station']=dict(footprint=mapping(g),concourse_floor_y=base,concourse_roof_y=base+3.53,cutting=mapping(mask),retaining_wall=mapping(retaining),cutting_depth_m=5.8,replaced_ground_chunks=replaced,platforms=platform_records,stairs=stairs_records,platform_entries=entries,basis='OSM station/roof/track footprints; VR 2024 photograph. Rail depression, facade, heights and stair alignments estimated because EU-DEM does not resolve the cutting. No live timetable or train simulation.')
 print('Station concourse, stairs, rail cutting and platforms placed',flush=True)
