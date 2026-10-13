"""Editable exterior meshes and smooth, offline, licensed type outlines."""
from citykit import *
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from functools import lru_cache

def bounded(mesh):
 """Clip triangles at the exact project rectangle, interpolating UVs and colours."""
 if not mesh.vertices:return mesh
 vv=np.asarray(mesh.vertices);xmin,_,xmax,zmax=BOUND.bounds
 if vv[:,0].min()>=xmin and vv[:,0].max()<=xmax and vv[:,2].min()>=0 and vv[:,2].max()<=zmax:return mesh
 out=Mesh()
 for ids in np.asarray(mesh.indices).reshape(-1,3):
  points=list(vv[ids])
  for axis,value,positive in [(0,xmin,True),(0,xmax,False),(2,0,True),(2,zmax,False)]:
   clipped=[]
   for a,b in zip(points,points[1:]+points[:1]):
    ina=a[axis]>=value if positive else a[axis]<=value;inb=b[axis]>=value if positive else b[axis]<=value
    if ina:clipped.append(a)
    if ina!=inb:clipped.append(a+(b-a)*((value-a[axis])/(b[axis]-a[axis])))
   points=clipped
   if not points:break
  for j in range(1,len(points)-1):
   tri=[points[0],points[j],points[j+1]]
   if np.linalg.norm(np.cross(tri[1][:3]-tri[0][:3],tri[2][:3]-tri[0][:3]))<1e-7:continue
   k=len(out.vertices);out.vertices.extend([p.tolist() for p in tri]);out.indices.extend([k,k+1,k+2])
 return out

class CityPatch(Patch):
 def emit(self,m,*args,**kwargs):
  if len(args)>1 and args[1]=='Real_storefronts' and 'detail_distance' not in kwargs:kwargs['detail_distance']=240
  return super().emit(bounded(m),*args,**kwargs)

font=TTFont(ROOT/'Tools/Resources/Fonts/DejaVuSans-Bold.ttf');glyphs=font.getGlyphSet();cmap=font.getBestCmap()
class Outline(BasePen):
 def __init__(self):super().__init__(glyphs);self.rings=[];self.points=[]
 def _moveTo(self,p):self.points=[np.array(p)]
 def _lineTo(self,p):self.points.append(np.array(p))
 def _qCurveToOne(self,p1,p2):
  a=self.points[-1];b=np.array(p1);c=np.array(p2)
  for t in np.linspace(0,1,7)[1:]:self.points.append((1-t)**2*a+2*t*(1-t)*b+t*t*c)
 def _curveToOne(self,p1,p2,p3):
  a=self.points[-1];b=np.array(p1);c=np.array(p2);d=np.array(p3)
  for t in np.linspace(0,1,9)[1:]:self.points.append((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d)
 def _closePath(self):
  if len(self.points)>2:self.rings.append(Polygon(self.points).buffer(0))
 def _endPath(self):self._closePath()
@lru_cache(None)
def glyph(ch):
 name=cmap.get(ord(ch),'space');p=Outline();glyphs[name].draw(p);g=Polygon()
 for r in p.rings:g=g.symmetric_difference(r)
 return g,font['hmtx'][name][0]
def label(m,text,c,u,width,h,colour):
 shapes=[glyph(ch) for ch in text];total=sum(w for g,w in shapes);scale=min(width/max(1,total),h/1493);offset=-total*scale/2
 u=np.array([u[0],0,u[1]],float);c=np.array(c,float)-[0,h/2,0]
 for g,w in shapes:
  for p in polygons(g):
   rings=[np.array(p.exterior.coords)[:-1]]+[np.array(r.coords)[:-1] for r in p.interiors];pts=np.concatenate(rings);ends=np.cumsum([len(r) for r in rings]).astype(np.uint32)
   for ids in mapbox_earcut.triangulate_float64(pts,ends).reshape(-1,3):
    vs=[c+u*(offset+pts[i,0]*scale)+[0,pts[i,1]*scale,0] for i in ids];m.tri(*vs,colour);m.tri(*reversed(vs),colour)
  offset+=w*scale

def edges(g,min_length=0):
 for p in polygons(g):
  p=orient(p,1)
  for a,b in zip(p.exterior.coords,list(p.exterior.coords)[1:]):
   a=np.array(a);b=np.array(b);L=np.linalg.norm(b-a)
   if L<max(.001,min_length):continue
   u=(b-a)/L;n=np.array([u[1],-u[0]])
   yield a,b,u,n,L

def facade_edges(g,min_length=0,tolerance=.3):
 """Straight facade planes outside small mapped wall jogs, avoiding buried signs."""
 vertices=np.concatenate([np.array(p.exterior.coords) for p in polygons(g)])
 for a,b,u,n,L in edges(g.simplify(tolerance),min_length):
  rel=vertices-a;along=rel@u;out=rel@n
  nearby=(along>=-.01)&(along<=L+.01)&(abs(out)<=tolerance+.05)
  offset=max(0,float(out[nearby].max()))+.025 if nearby.any() else .025
  yield a+n*offset,b+n*offset,u,n,L

def retire(P,ids):
 for i,(typ,body) in P.docs.items():
  if typ!='1':continue
  match=re.search(r'^  m_Name: (.+)$',body,re.M)
  if not match:continue
  try:n=json.loads(match[1])
  except ValueError:n=match[1]
  if any(n=='Building_'+id.replace('/','_') or n.startswith('Building_'+id.replace('/','_')+' -') for id in ids):P.disable(n)

def window(m,c,u,n,y,w,h,frame=WHITE,pane=GLASS,bars=1):
 c=np.array(c)+n*.04
 panel(m,[c[0],y,c[1]],u,w,h,frame);c+=n*.015
 panel(m,[c[0],y,c[1]],u,w-.12,h-.12,pane)
 for k in range(1,bars+1):
  pp=c+u*w*(k/(bars+1)-.5)+n*.012;panel(m,[pp[0],y,pp[1]],u,.055,h-.1,frame)
 if h>2:
  pp=c+n*.012;panel(m,[pp[0],y+h*.14,pp[1]],u,w-.1,.06,frame)

def curtain(m,a,b,n,y0,y1,bay=1.35,frame='6f7b7e',fins=0):
 a=np.array(a);b=np.array(b);u=(b-a)/np.linalg.norm(b-a);L=np.linalg.norm(b-a);a=a+n*.06;b=b+n*.06
 count=max(1,math.ceil(L/bay));bay=L/count
 for j in range(count):
  c=a+u*(j+.5)*bay
  window(m,c,u,n,(y0+y1)/2,bay,y1-y0,col(frame,19),col(['526a72','415c67','5a747b'][j%3],21),0)
  if fins:
   cc=a+u*j*bay+n*fins/2;prism(m,cc,u,.07,fins,y0,y1,col('c1c5c3',19))

def sign(m,c,u,n,text,y,width=8,h=.65,tint='26343a',ink='f3f1e5'):
 c=np.array(c)+n*.15
 panel(m,[c[0],y,c[1]],u,width,h*1.5,col(tint,19));c+=n*.012
 label(m,text,[c[0],y,c[1]],u,width*.93,h,col(ink,27 if tint=='142e39' else 0))

def hip(m,g,eave,top,colour,inset=2.4):
 # Erosion distance creates a closed roof, including concave wings and holes.
 topg=g.buffer(-inset,join_style=2)
 if topg.is_empty:slab(m,g,eave,eave+.25,colour);return
 band=g.difference(topg);s=Mesh()
 surface(s,segmentize(band,.8),lambda x,z:eave+(top-eave)*min(1,g.boundary.distance(Point(x,z))/inset),colour)
 m.append(s);surface(m,topg,top,colour)
 under=Mesh();surface(under,g,eave,colour)
 for i in range(0,len(under.indices),3):under.indices[i+1],under.indices[i+2]=under.indices[i+2],under.indices[i+1]
 m.append(under)

def handrail(m,line,y,offset=0,colour=METAL):
 for ll in lines(line):
  last=None
  for d in np.linspace(0,ll.length,max(2,math.ceil(ll.length/1.6)+1)):
   p=np.array(ll.interpolate(d).coords[0]);h=y(*p) if callable(y) else y
   cylinder(m,p[0],h,p[1],.026,1.05,colour,6)
   if last is not None:
    for up in [.48,1.02]:beam(m,[last[0],last[1]+up,last[2]],[p[0],h+up,p[1]],.023,colour,6)
   last=[p[0],h,p[1]]

def stairs(m,start,u,width,length,bottom,top,trim=None):
 n=np.array([-u[1],u[0]]);count=max(1,math.ceil((top-bottom)/.16));step=length/count
 for k in range(count):prism(m,start+u*(k+.5)*step,n,width,step+.002,bottom-.12,bottom+(k+1)/count*(top-bottom),col('a1a29d',15))
 if trim is not None:
  for side in [-1,1]:handrail(trim,LineString([start+n*side*(width/2-.08),start+u*length+n*side*(width/2-.08)]),lambda x,z:bottom+(top-bottom)*np.clip(np.dot(np.array([x,z])-start,u)/length,0,1))
 return Polygon([start-n*width/2,start+n*width/2,start+u*length+n*width/2,start+u*length-n*width/2])
