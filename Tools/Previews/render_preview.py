"""Independent OpenGL diagnostic of saved meshes, not a Unity/URP screenshot."""
import os,sys,re,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import moderngl
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'.artifacts/previews';OUT.mkdir(parents=True,exist_ok=True);scene=(ROOT/'Assets/Turku/Scenes/TurkuWorld.unity').read_text()
docs={int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',scene,re.M|re.S)}
gos={};trans={};mf={};enabled={}
for i,(t,b) in docs.items():
 if t=='1':gos[i]=('m_IsActive: 1' in b,re.search(r'm_Name: (.*)',b)[1])
 if t=='4':
  go=int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1]);par=int(re.search(r'm_Father: \{fileID: (\d+)',b)[1]);pos=np.array(list(map(float,re.search(r'm_LocalPosition: \{x: (.*?), y: (.*?), z: (.*?)\}',b).groups())));trans[i]=(go,par,pos)
 if t=='33':mf[int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1])]=re.search(r'm_Mesh: \{fileID: \d+, guid: (\w+)',b)[1]
 if t=='23':enabled[int(re.search(r'm_GameObject: \{fileID: (\d+)',b)[1])]='m_Enabled: 1' in b
bygo={v[0]:k for k,v in trans.items()}
def active(go):
 t=bygo[go]
 while t:
  g,t,p=trans[t]
  if not gos[g][0]:return False
 return True
def pos(go):
 t=bygo[go];p=np.zeros(3)
 while t:g,t,q=trans[t];p+=q
 return p
paths={re.search(r'guid: (\w+)',p.read_text())[1]:Path(str(p)[:-5]) for folder in ['Assets/Turku/Meshes','Assets/Game/Characters/Guests/Meshes'] for p in (ROOT/folder).glob('*.meta')}
def rotation(go):
 b=docs[bygo[go]][1]
 x,y,z,w=map(float,re.search(r'm_LocalRotation: \{x: (.*?), y: (.*?), z: (.*?), w: (.*?)\}',b).groups())
 return np.array([[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],[2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],[2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]])
objects=[(paths[g],pos(go),rotation(go),paths[g].name.startswith('Guest_')) for go,g in mf.items() if g in paths and (active(go) or paths[g].name.startswith('Guest_')) and enabled.get(go) and '_LOD1' not in paths[g].name]
ctx=moderngl.create_standalone_context(backend='egl');ctx.enable(moderngl.DEPTH_TEST);ctx.enable(moderngl.CULL_FACE);ctx.front_face="cw"
prog=ctx.program(vertex_shader='''#version 330
in vec3 p;in vec3 n;in vec4 c;in vec2 uv;uniform mat4 mvp;out vec3 pos;out vec3 norm;out vec4 color;out vec2 texuv;
void main(){pos=p;norm=n;color=c;texuv=uv;gl_Position=mvp*vec4(p,1);}''',fragment_shader='''#version 330
in vec3 pos;in vec3 norm;in vec4 color;in vec2 texuv;out vec4 frag;uniform sampler2DArray maps;uniform vec3 eye;uniform float night;uniform vec3 lamps[3];
void main(){vec3 n=normalize(norm);int id=int(round(color.a*32));vec3 base=pow(color.rgb,vec3(2.2));vec3 an=abs(n);vec2 pr=an.y>.5?pos.xz:(an.x>an.z?pos.zy:pos.xy);int t=-1;float fade=1-smoothstep(140,280,distance(pos,eye));
if(id==1||id==4||id==5||id==8)t=0;else if(id==2)t=1;else if(id==3||id==20)t=2;else if(id==10||id==11||id==13)t=3;else if(id==7||id==12||id==15)t=4;else if(id==14||id==18)t=5;else if(id==9)t=6;else if(id==17)t=7;
if(t>=0){vec3 tx=texture(maps,vec3(pr/2,float(t))).rgb;float lum=dot(tx,vec3(.2126,.7152,.0722));base*=mix(1.,clamp(lum*2.,.6,1.5),fade*.8);}
if(id==25){float pane=step(.06,texuv.x)*step(texuv.x,.94)*step(.045,texuv.y)*step(texuv.y,.955);float bars=step(.48,texuv.x)*step(texuv.x,.52)+step(.65,texuv.y)*step(texuv.y,.674);base=mix(base,mix(vec3(.045,.074,.09),vec3(.09,.145,.18),texuv.y),pane*(1-clamp(bars,0.,1.)));}
float lit=mix(.48,.045,night)+mix(.63,.12,night)*max(0.,dot(n,normalize(vec3(-.4,.9,.3))));
vec3 linear=base*lit;
if(id==30)linear+=base*night*3.5;
if(id==27)linear+=vec3(1.,.64,.24)*night*2.8;
if(id==28)linear+=base*(.65+night*1.2);
for(int i=0;i<3;i++){vec3 d=lamps[i]-pos;float dist=length(d);vec3 tint=i==0?vec3(1.,.12,.42):i==1?vec3(.12,.52,1.):vec3(1.,.67,.32);linear+=base*tint*night*max(0.,dot(n,normalize(d)))*max(0.,1.-dist/8.)*2.;}
vec3 rgb=pow(max(linear,vec3(0)),vec3(1/2.2));float fog=1-exp(-distance(pos,eye)*.00016);frag=vec4(mix(rgb,mix(vec3(.73,.82,.87),vec3(.06,.08,.14),night),fog),1);}
''')
texnames=['Plaster001','Bricks052','WoodSiding002','Asphalt012','PavingStones036','Grass001','RoofingTiles001','Bark001']
ims=np.stack([np.array(Image.open(ROOT/f'Assets/Turku/Textures/{n}_Color.jpg').convert('RGB').resize((512,512))) for n in texnames]);texture=ctx.texture_array((512,512,8),3,ims.tobytes());texture.build_mipmaps();texture.use(0);prog['maps']=0

def decode(p):
 s=p.read_text();v=np.frombuffer(bytes.fromhex(re.search(r'_typelessdata: ([a-f0-9]+)',s)[1]),'<f4').reshape(-1,12).copy();idx=np.frombuffer(bytes.fromhex(re.search(r'm_IndexBuffer: ([a-f0-9]+)',s)[1]),('<u2' if re.search(r'm_IndexFormat: 0', s) else '<u4')).copy();return v,idx

def look(eye,target):
 f=np.array(target)-eye;f/=np.linalg.norm(f);s=np.cross([0,1,0],f);s/=np.linalg.norm(s);u=np.cross(f,s);mat=np.eye(4);mat[:3,:3]=[s,u,-f];mat[:3,3]=-mat[:3,:3]@eye;return mat

def render(name,eye,target,radius=280,ortho=None,night=False):
 eye=np.array(eye,float);target=np.array(target,float);w,h=1600,1000;fbo=ctx.simple_framebuffer((w,h));fbo.use();fbo.clear(*((.035,.045,.075,1) if night else (.73,.82,.87,1)),depth=1)
 prog['night'].value=float(night)
 nightlife=ROOT/'Assets/Turku/Data/nightlife.json'
 lamps=json.loads(nightlife.read_text())['lights'] if nightlife.exists() else [[0,0,0]]*3
 prog['lamps'].write(np.array(lamps,dtype='f4').tobytes())
 if ortho:
  a=ortho;b=a*h/w;proj=np.array([[1/a,0,0,0],[0,1/b,0,0],[0,0,-2/5000,-1],[0,0,0,1]],float)
 else:
  f=1/math.tan(math.radians(58)/2);near=.2;far=5000;proj=np.array([[f/(w/h),0,0,0],[0,f,0,0],[0,0,(far+near)/(near-far),2*far*near/(near-far)],[0,0,-1,0]],float)
 prog['mvp'].write((proj@look(eye,target)).T.astype('f4').tobytes());prog['eye'].value=tuple(eye)
 def draw(v,idx):
  vb=ctx.buffer(v.astype('f4').tobytes());ib=ctx.buffer(idx.astype('u4').tobytes());vao=ctx.vertex_array(prog,[(vb,'3f 3f 4f 2f','p','n','c','uv')],ib);vao.render();vao.release();ib.release();vb.release()
 n=0
 for p,off,rot,guest in objects:
  if guest and not night:continue
  with p.open() as fh:hdr=fh.read(1300)
  m=re.search(r'm_Center: \{x: (.*?), y: (.*?), z: (.*?)\}.*?m_Extent: \{x: (.*?), y: (.*?), z: (.*?)\}',hdr,re.S)
  if not m:continue
  v0=np.array(list(map(float,m.groups())));center=rot@v0[:3]+off;extent=v0[3:]
  if np.linalg.norm((center-target)[[0,2]])>radius+np.linalg.norm(extent[[0,2]]):continue
  v,idx=decode(p);v[:,:3]=v[:,:3]@rot.T+off;v[:,3:6]=v[:,3:6]@rot.T;draw(v,idx);n+=1
 v0,idx=decode(ROOT/'Assets/Turku/Meshes/Tree_LOD0.asset');trees=np.loadtxt(ROOT/'Assets/Turku/Data/trees.csv',delimiter=',');vs=[];ii=[];offset=0
 for x,y,z,s,rot in trees:
  if math.hypot(x-target[0],z-target[2])>radius:continue
  a=math.radians(rot);r=np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])
  v=v0.copy();v[:,:3]=v[:,:3]@r.T*s+[x,y,z];v[:,3:6]=v[:,3:6]@r.T;vs.append(v);ii.append(idx+offset);offset+=len(v)
 if vs:draw(np.concatenate(vs),np.concatenate(ii))
 im=Image.frombytes('RGB',(w,h),fbo.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM);ImageDraw.Draw(im).text((15,15),'SAVED GEOMETRY REVIEW - independent OpenGL render, not Unity / URP',fill='white' if night else 'black');im.save(OUT/(name+'.png'));fbo.release();print(name,n,flush=True)

import argparse
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--only',choices=['bridges','market','city','tori','streets','nightlife','buildings','all'],default='all');args=parser.parse_args()
if args.only=='buildings':
 render('theatre-detail',[205,11,803],[165,14,780],100)
 render('wiklund-frontage',[310,11,845],[336,14,875],115)
 render('library-entrance',[425,5.5,739],[435.4,4.7,740.7],65)
 render('station-platform',[1886,24,700],[1872,29,738],120)
 render('tori-west-frontages',[258,30,908],[142,18,821],170)
 sys.exit(0)
if args.only=='nightlife':
 render('marilyn-day',[-7,8,613],[-15,7.8,633],105)
 render('marilyn-night',[-7,8,613],[-15,7.8,633],105,night=True)
 sys.exit(0)
if args.only=='streets':
 render('wiklund-ground',[303,8.15,849],[336,8.65,875],115)
 render('wiklund-frontage',[267,9.0,882],[310,9.5,896],130)
 render('library-entrance',[425,5.5,739],[435.4,4.7,740.7],65)
 report=json.loads((ROOT/'Assets/Turku/Data/street-details.json').read_text())
 stop=next(s for s in report['bus_stops']['stops'] if s['shelter'] and s['name']=='Kauppatori C3')
 c=np.array(stop['shelter']['center']);n=np.array(stop['front']);right=np.array(stop['right']);y=stop['ground_y']
 render('bus-stop',[c[0]+n[0]*10+right[0]*4,y+3.2,c[1]+n[1]*10+right[1]*4],[c[0],y+1.1,c[1]],75)
 for oid,name in [('node/344931372','bus-arcade'),('node/2739591938','bus-centrum')]:
  stop=next(s for s in report['bus_stops']['stops'] if s['source']==oid)
  c=np.array(stop['shelter']['center']);n=np.array(stop['front']);right=np.array(stop['right']);y=stop['ground_y']
  render(name,[c[0]+n[0]*10+right[0]*3,y+2.2,c[1]+n[1]*10+right[1]*3],[c[0],y+1.4,c[1]],65)
 sys.exit(0)
if args.only=='tori':
 render('tori-west-frontages',[258,30,908],[142,18,821],170)
 render('tori-south-corner',[202,15,812],[202,20,742],165)
 render('tori-overview',[312,116,936],[170,15,809],225)
 sys.exit(0)
if args.only=='city':
 render('library',[565,29,859],[491,11,767],180)
 render('library-street',[411,5,700],[437,10,724],180)
 render('wiklund',[261,19,850],[332,21,881],230)
 render('market',[170,87,1009],[224,10,888],260)
 render('station',[1928,56,806],[1878,27,724],210)
 render('station-platform',[1886,24,700],[1872,29,738],120)
 render('fuel-station',[1150,23,167],[1166,22,187],130)
 render('city-overhead',[898,2400,523],[898,0,524],2400,ortho=1160)
 sys.exit(0)
if args.only=='market':
 render('market',[275,125,760],[213,9,880],230)
 render('market-street',[236,11,861],[218,10,903],200)
 render('centrum',[58,9,635],[8,11,668],180)
 render('arcade',[30,8.0,651],[0,8.6,638],180)
 render('overhead',[898,2400,523],[898,0,524],2400,ortho=1160)
 sys.exit(0)
if args.only=='bridges':
 render('bridge',[412,24,483],[381,8,512],210)
 sys.exit(0)
report=json.loads((ROOT/'Assets/Turku/Data/city-details.json').read_text());hall=report['kupittaa']['hall'];e=hall['entry'];y=hall['base_y']
render('boats',[245,29,475],[284,3,450],180)
render('hall',[e[0]-75,y+22,e[1]-80],[e[0]+12,y+8,e[1]+15],180)
track=np.array(report['kupittaa']['centerline_geometry']['coordinates']);c=track.mean(0)
render('rink',[c[0],210,c[1]-100],[c[0],10,c[1]],290)
shop=next(r for r in report['shopfronts'] if r['fictional_name']=='WIKHOLM');c=np.array(shop['position'])

from shapely.geometry import shape,Point
from shapely.ops import nearest_points
f=next(f for f in json.loads((ROOT/'Assets/Turku/Data/map.geojson').read_text())['features'] if f['properties']['id']==shop['building'])
b=shape(f['geometry']);q=nearest_points(b.boundary,Point(c[0],c[2]))[0];n=c[[0,2]]-np.array([q.x,q.y]);n/=np.linalg.norm(n)
render('shops',c+[n[0]*30,9,n[1]*30],c+[0,3.2,0],230)
render('overhead',[898,2400,523],[898,0,524],2400,ortho=1160)
