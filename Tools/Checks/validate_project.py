"""Static asset and geometry checks. This is not a Unity import or Play Mode test."""
import argparse,json,re,sys,math,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from shapely.geometry import shape,Point
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, default=ROOT/'Documentation/Reports/validation.json', help='Where to save this run; CI uses .artifacts/validation.json.')
args=parser.parse_args()
errors=[];warnings=[];stats={}
def check(condition,message):
    if not condition:errors.append(message)
def loadmesh(p):
    text=p.read_text()
    n=int(re.search(r'm_VertexCount: (\d+)',text).group(1))
    raw=bytes.fromhex(re.search(r'_typelessdata: ([a-f0-9]+)',text).group(1))
    v=np.frombuffer(raw,dtype='<f4').reshape(n,12)
    indices=np.frombuffer(bytes.fromhex(re.search(r'm_IndexBuffer: ([a-f0-9]+)',text).group(1)),dtype=('<u2' if re.search(r'm_IndexFormat: 0', text) else '<u4')).reshape(-1,3)
    return v,indices
guids={}
for p in (ROOT/'Assets').rglob('*.meta'):
    match=re.search(r'^guid: ([a-f0-9]{32})',p.read_text(),re.M)
    check(bool(match),'Invalid meta '+str(p))
    if match:
        check(match[1] not in guids,'Duplicate asset GUID '+match[1]);guids[match[1]]=str(p)[:-5]
        check(Path(str(p)[:-5]).exists(),'Meta has no asset: '+str(p))
scene=(ROOT/'Assets/Turku/Scenes/TurkuWorld.unity').read_text()
ids=re.findall(r'^--- !u!\d+ &(\d+)',scene,re.M)
idset=set(ids)
check(len(ids)==len(set(ids)),'Duplicate scene object IDs')
external_refs=re.findall(r'\{fileID: (\d+), guid: ([a-f0-9]{32}), type: (\d+)\}',scene)
for fid,g,typ in external_refs:check(g in guids,'Missing asset reference '+g)
localrefs=re.findall(r'\{fileID: (\d+)\}',scene)
for fid in localrefs:check(fid=='0' or fid in idset,'Missing local scene object '+fid)
stats['scene_objects_and_components']=len(ids);stats['resolved_external_references']=len(external_refs)
# Check saved placement, not just whether referenced IDs exist. Disconnected transforms
# can produce a valid-looking text scene whose objects never belong to the visible world.
transforms={}
for match in re.finditer(r'^--- !u!4 &(\d+)\n(.*?)(?=^--- !u!|\Z)',scene,re.M|re.S):
    block=match[2]
    father=re.search(r'm_Father: \{fileID: (\d+)\}',block)
    check(bool(father),'Transform has no parent field '+match[1])
    if father:transforms[match[1]]=father[1]
roots_block=scene.split('SceneRoots:',1)[-1]
roots=set(re.findall(r'fileID: (\d+)',roots_block))
check(roots=={key for key,parent in transforms.items() if parent=='0'},'Scene roots do not match root transforms')
for key in transforms:
    current=key;visited=set()
    while current!='0':
        if current in visited or current not in transforms:
            errors.append('Broken/cyclic transform hierarchy at '+key);break
        visited.add(current);current=transforms[current]
check(scene.count('MeshRenderer:')>1000,'Saved city renderers missing')
stats['saved_transform_count']=len(transforms)
stats['saved_mesh_renderers']=scene.count('MeshRenderer:')
pipeline_path=ROOT/'Assets/Turku/Settings/TurkuURP.asset'
renderer_path=ROOT/'Assets/Turku/Settings/TurkuRenderer.asset'
graphics_path=ROOT/'ProjectSettings/GraphicsSettings.asset'
for p in (pipeline_path,renderer_path,graphics_path):check(p.exists(),'Missing preconfigured rendering asset '+str(p))
if pipeline_path.exists() and renderer_path.exists() and graphics_path.exists():
    pipeline_guid=re.search(r'guid: ([0-9a-f]{32})',Path(str(pipeline_path)+'.meta').read_text())[1]
    renderer_guid=re.search(r'guid: ([0-9a-f]{32})',Path(str(renderer_path)+'.meta').read_text())[1]
    check(pipeline_guid in graphics_path.read_text(),'GraphicsSettings does not select the delivered pipeline')
    check(renderer_guid in pipeline_path.read_text(),'Delivered pipeline does not select the delivered renderer')
    check('bf2edee5c58d82540a51f03df9d42094' in pipeline_path.read_text(),'Unexpected URP pipeline script GUID')
    check('de640fe3d0db1804a85f9fc8f5cadab6' in renderer_path.read_text(),'Unexpected URP renderer script GUID')
    stats['preconfigured_URP_references']='PASS'
reg=json.loads((ROOT/'Assets/Turku/Data/registration.json').read_text());XMIN=reg.get('x_min_m',0);W=reg.get('x_max_m',reg['width_m']);D=reg['depth_m']
meshes={};tris=0;verts=0;outside=[]
for p in (ROOT/'Assets/Turku/Meshes').glob('*.asset'):
    name_match=re.search(r'^  m_Name: (.*)$',p.read_text(),re.M)
    check(bool(name_match) and name_match[1]==p.stem,'Mesh main-object name differs from filename: '+p.name)
    try:v,idx=loadmesh(p)
    except Exception as e:errors.append('Cannot decode mesh '+p.name+': '+str(e));continue
    check(np.isfinite(v).all(),'Non-finite geometry '+p.name)
    check(len(idx)>0 and idx.min()>=0 and idx.max()<len(v),'Invalid indices '+p.name)
    check(np.allclose(np.linalg.norm(v[:,3:6],axis=1),1,atol=.003),'Invalid normals '+p.name)
    check(v.shape[1]*4==48,'Unexpected vertex stride '+p.name)
    if not p.name.startswith(('TreeTrunks_','Collision_')):
        surface=v[:,9]*32
        check(np.allclose(surface,np.round(surface),atol=.001) and surface.min()>=0 and surface.max()<=30,'Invalid surface texture IDs: '+p.name)
    if p.name.startswith('Tree_LOD'):
        check(np.linalg.norm(v[:,[0,2]],axis=1).max()<3.2,'Tree crown exceeds original exclusion radius: '+p.name)
        triangles=v[idx,:3]
        face_normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
        check(((face_normals*v[idx,3:6].mean(1)).sum(1)>0).all(),'Tree triangle winding disagrees with outward normals: '+p.name)
    if not p.name.startswith('Tree_LOD'):
        x=v[:,0];z=v[:,2]
        mask=(x<XMIN-.002)|(x>W+.002)|(z<-.002)|(z>D+.002)
        if mask.any():outside.append((p.name,int(mask.sum()),float(x.min()),float(x.max()),float(z.min()),float(z.max())))
    meshes[p.stem]=(v,idx);tris+=len(idx);verts+=len(v)
stats['decoded_meshes']=len(meshes);stats['mesh_triangles_including_LODs_and_colliders']=tris;stats['mesh_vertices_including_LODs_and_colliders']=verts
texture_sources=json.loads((ROOT/'Documentation/Sources/texture-sources.json').read_text())
material=(ROOT/'Assets/Turku/Materials/TurkuShared.mat').read_text()
check(len(texture_sources)==8,'Expected eight delivered surface textures')
for source in texture_sources:
    p=ROOT/'Assets/Turku/Textures'/source['file']
    check(p.exists(),'Missing texture '+source['file'])
    if not p.exists():continue
    check(hashlib.sha256(p.read_bytes()).hexdigest()==source['sha256'],'Texture differs from credited source: '+source['file'])
    check(not p.read_bytes().startswith(b'version https://git-lfs.github.com/spec/'),'Texture is a Git LFS pointer instead of image bytes: '+source['file'])
    try:
        with Image.open(p) as im: im.verify()
        with Image.open(p) as im: check(min(im.size)>=512,'Texture too small: '+source['file'])
    except Exception as e: check(False,'Texture cannot decode: '+source['file']+': '+str(e))
    metadata=Path(str(p)+'.meta').read_text()
    g=re.search(r'^guid: ([0-9a-f]{32})',metadata,re.M)[1]
    check(g in material,'Texture is not assigned to shared material: '+source['file'])
    check('maxTextureSize: 1024' in metadata and 'enableMipMap: 1' in metadata,'Texture import size/mipmaps missing: '+source['file'])
stats['surface_texture_checks']='8 credited texture files and shared-material references; mipmaps and 1024px import limit'
stats['mesh_asset_name_checks']='All main-object names match filenames'
check(not outside,'Geometry outside screenshot boundary: '+str(outside[:12]))
features=json.loads((ROOT/'Assets/Turku/Data/map.geojson').read_text())['features']
for f in features:
    g=shape(f['geometry']);check(g.is_valid,'Invalid source geometry '+f['properties']['id'])
    b=g.bounds
    check(b[0]>=XMIN-.001 and b[1]>=-.001 and b[2]<=W+.001 and b[3]<=D+.001,'Unclipped source '+f['properties']['id'])
stats['clipped_source_features']=len(features)
# Quaternions saved in the scene must be normalized; non-unit lights cause direction assertions.
rotations=re.findall(r'm_LocalRotation: \{x: ([^,]+), y: ([^,]+), z: ([^,]+), w: ([^}]+)\}',scene)
for q in rotations:check(abs(sum(float(v)**2 for v in q)-1)<1e-5,'Non-normalized saved rotation '+str(q))
stats['normalized_scene_rotations']=len(rotations)
check(abs(XMIN+200)<1e-6 and abs(W-reg['original_width_m'])<1e-6,'Western extension changed another boundary')
west_features=[f for f in features if shape(f['geometry']).bounds[0]<0]
stats['western_strip_source_features']=len(west_features)
check(len(west_features)>100,'Western strip missing mapped content')
# Ray sample the actual saved triangle meshes, not the generator's height function.
def ray_height(v,idx,x,z):
    a=v[idx[:,0],:3];b=v[idx[:,1],:3];c=v[idx[:,2],:3]
    xmin=np.minimum.reduce([a[:,0],b[:,0],c[:,0]]);xmax=np.maximum.reduce([a[:,0],b[:,0],c[:,0]])
    zmin=np.minimum.reduce([a[:,2],b[:,2],c[:,2]]);zmax=np.maximum.reduce([a[:,2],b[:,2],c[:,2]])
    choose=(x>=xmin-1e-5)&(x<=xmax+1e-5)&(z>=zmin-1e-5)&(z<=zmax+1e-5)
    a=a[choose];b=b[choose];c=c[choose]
    if not len(a):return []
    den=(b[:,2]-c[:,2])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,2]-c[:,2])
    good=abs(den)>1e-7;a=a[good];b=b[good];c=c[good];den=den[good]
    u=((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/den
    vv=((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/den;ww=1-u-vv
    inside=(u>=-.002)&(vv>=-.002)&(ww>=-.002)
    return (u*a[:,1]+vv*b[:,1]+ww*c[:,1])[inside].tolist()
report=json.loads((ROOT/'Documentation/Sources/base-world.json').read_text())
spawn=report['spawn'];terrainhits=[]
for name,(v,idx) in meshes.items():
    if name.startswith('Collision_Terrain_'):terrainhits+=ray_height(v,idx,spawn[0],spawn[2])
check(bool(terrainhits),'No terrain triangle below spawn')
if terrainhits:check(0<=spawn[1]-max(terrainhits)<1,'Spawn intersects terrain or is too high')
bridge_checks=[]
for f in features:
    if f['properties']['kind']!='bridge_areas':continue
    name=f['properties']['id'].replace('/','_');key='Collision_Bridge_'+name
    if key not in meshes:continue
    g=shape(f['geometry']);rect=np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]
    lengths=[np.linalg.norm(rect[(i+1)%4]-rect[i]) for i in range(4)];i=int(np.argmin(lengths))
    a=(rect[i]+rect[(i+1)%4])/2;b=(rect[(i+2)%4]+rect[(i+3)%4])/2
    samples=[]
    for t in np.linspace(.02,.98,60):
        p=a+(b-a)*t
        if not g.covers(Point(*p)):continue
        hs=ray_height(*meshes[key],*p)
        check(bool(hs),'Gap in bridge collision '+name+' at '+str(t))
        if hs:samples.append((p[0],max(hs),p[1]))
    slopes=[abs(b[1]-a[1])/math.hypot(b[0]-a[0],b[2]-a[2]) for a,b in zip(samples,samples[1:])]
    maximum=max(slopes,default=0);check(maximum<math.tan(math.radians(48)),'Bridge exceeds player slope limit '+name)
    bridge_checks.append({'id':name,'samples_hit':len(samples),'maximum_grade':maximum})
stats['bridge_surface_checks']=bridge_checks
for b in report['bridge_approaches']:check(b['slope']<math.tan(math.radians(48)),'Approach too steep '+b['bridge'])
# Sample saved street triangles against saved ground triangles. This detects the reported
# triangle cut-through bug, independent of the generator's ground interpolator.
road_clearances=[];road_samples=0
for name,(v,idx) in meshes.items():
    if not name.startswith('Streets_'):continue
    for tri in idx[::19]:
        if v[tri,4].mean()<.5:continue # vertical 4.5cm edge closures
        p=v[tri,:3].mean(0)
        key=f'Collision_Terrain_{int(math.floor(p[0]/128)):02}_{int(math.floor(p[2]/128)):02}'
        if key not in meshes:errors.append('No terrain chunk under street '+name);continue
        hs=ray_height(*meshes[key],p[0],p[2])
        if not hs:errors.append('Street triangle has no land support '+name+' '+str(p));continue
        clearance=float(p[1]-max(hs));road_clearances.append(clearance);road_samples+=1
        check(.041<clearance<.049,'Street/terrain mismatch '+name+' clearance '+str(clearance))
stats['road_ground_checks']={'saved_triangle_samples':road_samples,'minimum_clearance_m':min(road_clearances,default=0),'maximum_clearance_m':max(road_clearances,default=0),'target_clearance_m':.045}
check(road_samples>1000,'Too few actual street surface checks')
road_sources=json.loads((ROOT/'Assets/Turku/Data/road-surfaces.geojson').read_text())['features']
road_shapes=[shape(f['geometry']) for f in road_sources]
for i,a in enumerate(road_shapes):
    for b in road_shapes[i+1:]:check(a.intersection(b).area<1e-5,'Overlapping road/paving classes')
stats['nonoverlapping_road_classes']=len(road_shapes)
facades=json.loads((ROOT/'Assets/Turku/Data/facade-placements.json').read_text())['buildings']
opening_count=sum(len(v) for v in facades.values())
check(opening_count==report['stats']['facade_openings'],'Facade placement count differs from build report')
stats['baked_facade_openings']=opening_count
for b in json.loads((ROOT/'Assets/Turku/Data/building-estimates.json').read_text()):
    key='Building_'+b['id'].replace('/','_')+'_LOD0'
    if key in meshes:
        maximum=float(meshes[key][0][:,1].max())
        check(maximum<=b['base']+b['height']+.015,'Roof exceeds recorded total height: '+key)
    check(b['wall_top_m']>=b['base']+b['min_height']-.001,'Roof pushes wall below minimum height '+key)
stats['roof_height_bounds']='Total heights include roof; checked against saved meshes'

check('m_SlopeLimit: 48' in scene and 'm_Height: 1.8' in scene,'Player proportions/configuration missing')
object_names={i:re.search(r'^  m_Name: (.+)$',b,re.M)[1].strip('"') for i,b in re.findall(r'^--- !u!1 &(\d+)\n(.*?)(?=^--- !u!|\Z)',scene,re.M|re.S)}
building_lods=0;detail_lods=0
for body in re.findall(r'^--- !u!205 &\d+\n(.*?)(?=^--- !u!|\Z)',scene,re.M|re.S):
    owner=re.search(r'm_GameObject: \{fileID: (\d+)\}',body)[1]
    if object_names.get(owner,'').startswith('Building_'):building_lods+=1
    else:detail_lods+=1
    levels=[float(v) for v in re.findall(r'screenRelativeHeight: ([0-9.]+)',body)]
    check(bool(levels) and all(0<v<=1 for v in levels),'Invalid LOD thresholds on '+object_names.get(owner,owner))
    check(bool(re.search(r'renderer: \{fileID: [1-9]\d*\}',body)),'LOD group has no renderer')
check(building_lods==report['stats']['building_shells'],'Building LOD count mismatch')
stats['building_lod_groups']=building_lods;stats['additional_detail_lod_groups']=detail_lods
check('m_IsTrigger: 0' in scene and scene.count('MeshCollider:')>1000,'Expected collision not present')
check(json.loads((ROOT/'Packages/manifest.json').read_text())['dependencies']['com.unity.render-pipelines.universal']=='17.3.0','URP version mismatch')
check(json.loads((ROOT/'Packages/manifest.json').read_text())['dependencies'].get('com.unity.inputsystem')=='1.17.0','Input System package missing or changed')
settings=(ROOT/'ProjectSettings/ProjectSettings.asset').read_text()
check(bool(re.search(r'^  activeInputHandler: 1$',settings,re.M)),'New Input System must be the only active input backend')
for script in (ROOT/'Assets').rglob('*.cs'):
    check(not re.search(r'\b(?:UnityEngine\.)?Input\s*\.|\bKeyCode\b',script.read_text()),'Legacy input API in '+str(script.relative_to(ROOT)))
stats['input_configuration']='Input System 1.17.0 only; no legacy input API calls in project C# sources'
stats['registration_residual_rms_m']=reg['rms_control_residual_m']
output={'status':'PASS' if not errors else 'FAIL','scope':'Static file, source-boundary and saved-mesh geometric checks. Not a Unity import, shader compile, PhysX or Play Mode test.','checks':stats,'errors':errors,'warnings':warnings,'not_run':['Unity editor import/scene open','C# compilation against Unity assemblies','URP shader compilation','Interactive player or bridge traversal','Target-hardware FPS/profiling']}
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(output,indent=2)+'\n')
print(json.dumps(output,indent=2));sys.exit(1 if errors else 0)
