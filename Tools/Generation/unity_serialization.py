"""Deterministic native Unity mesh/scene writer. No Unity installation required to generate assets."""
import hashlib,json,struct,math,re
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
WRITTEN={};OLD={}
manifest=ROOT/'Tools/Resources/generated-files.json'
if manifest.exists():OLD=json.loads(manifest.read_text())
def guid(path):
    metadata=ROOT/(str(path)+'.meta')
    if metadata.is_file():
        match=re.search(r'^guid: ([a-f0-9]{32})$',metadata.read_text(),re.M)
        if match:return match[1]
    return hashlib.md5(str(path).replace('\\','/').encode()).hexdigest()
def write(path,content):
    p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True)
    data=content.encode('utf-8') if isinstance(content,str) else content
    digest=hashlib.sha256(data).hexdigest()
    if p.exists() and str(path) in OLD and hashlib.sha256(p.read_bytes()).hexdigest() not in (OLD[str(path)],digest):
        # Preserve hand edits. Put the proposed regeneration alongside the modified file.
        (p.parent/(p.name+'.regenerated')).write_bytes(data)
        WRITTEN[str(path)]=OLD[str(path)]
        print('PRESERVED MANUAL EDIT:',path)
        return guid(path)
    p.write_bytes(data);WRITTEN[str(path)]=digest;return guid(path)
def meta(path,importer='NativeFormatImporter',fileid=4300000):
    fields=''
    if importer=='NativeFormatImporter':fields=f'  mainObjectFileID: {fileid}\n'
    elif importer=='MonoImporter':fields='  serializedVersion: 2\n  defaultReferences: []\n  executionOrder: 0\n  icon: {instanceID: 0}\n'
    return write(str(path)+'.meta',f'fileFormatVersion: 2\nguid: {guid(path)}\n{importer}:\n  externalObjects: {{}}\n'+fields+'  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
def vec(v):return '{x: '+f'{v[0]:.6f}, y: {v[1]:.6f}, z: {v[2]:.6f}'+'}'
def ref(g,fileid=4300000):
    asset_type=3 if fileid in [11500000,4800000,4900000] else 2
    return f'{{fileID: {fileid}, guid: {g}, type: {asset_type}}}'

class Mesh:
    def __init__(self):self.vertices=[];self.indices=[]
    def tri(self,a,b,c,color=(.7,.7,.7,0),uv=None):
        a=np.array(a,float);b=np.array(b,float);c=np.array(c,float)
        n=np.cross(b-a,c-a);norm=np.linalg.norm(n)
        if norm<1e-7:return
        n/=norm
        start=len(self.vertices)
        uv=uv or [(0,0),(0,0),(0,0)]
        for p,tex in zip([a,b,c],uv):self.vertices.append([*p,*n,*color,*tex])
        self.indices.extend([start,start+1,start+2])
    def quad(self,a,b,c,d,color=(.7,.7,.7,0),uv=None):
        uv=uv or [(0,0),(1,0),(1,1),(0,1)]
        self.tri(a,b,c,color,[uv[0],uv[1],uv[2]]);self.tri(a,c,d,color,[uv[0],uv[2],uv[3]])
    def append(self,other):
        start=len(self.vertices);self.vertices.extend(other.vertices);self.indices.extend([i+start for i in other.indices])
    def save(self,path,name,origin=(0,0,0)):
        if not self.vertices:return None
        name=Path(path).stem  # Native main-object name must match its asset filename.
        from surface_style import style_vertices
        v=style_vertices(np.array(self.vertices,dtype='<f4'),path);v[:,:3]-=np.array(origin,dtype=np.float32)
        # Index reversals used for underside caps must reverse their normals as well.
        tri=np.array(self.indices).reshape(-1,3)
        n=np.cross(v[tri[:,1],:3]-v[tri[:,0],:3],v[tri[:,2],:3]-v[tri[:,0],:3])
        inverted=(n*v[tri,3:6].mean(1)).sum(1)<-1e-7
        if inverted.any():
            unit=n[inverted]/np.linalg.norm(n[inverted],axis=1,keepdims=True)
            for corner in range(3):v[tri[inverted,corner],3:6]=unit
        # Deduplicate the flat-normal vertices; facade UV seams remain intentionally separate.
        v,inv=np.unique(v,axis=0,return_inverse=True);idx=inv[np.array(self.indices)]
        # First-use vertex order improves locality and ZIP compression, without quantization.
        used,first=np.unique(idx,return_index=True)
        order=np.concatenate((used[np.argsort(first)],np.setdiff1d(np.arange(len(v)),used)))
        remap=np.empty(len(v),dtype=np.uint32);remap[order]=np.arange(len(v))
        v=v[order];idx=remap[idx].astype('<u2' if len(v)<=65535 else '<u4')
        low=v[:,:3].min(0);high=v[:,:3].max(0);center=(low+high)/2;extent=(high-low)/2
        channels=[]
        for i in range(14):
            offset,dim={0:(0,3),1:(12,3),3:(24,4),4:(40,2)}.get(i,(0,0))
            channels.append(f'    - stream: 0\n      offset: {offset}\n      format: 0\n      dimension: {dim}')
        text=f'''%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!43 &4300000
Mesh:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: {name}
  serializedVersion: 11
  m_SubMeshes:
  - serializedVersion: 2
    firstByte: 0
    indexCount: {len(idx)}
    topology: 0
    baseVertex: 0
    firstVertex: 0
    vertexCount: {len(v)}
    localAABB:
      m_Center: {vec(center)}
      m_Extent: {vec(extent)}
  m_Shapes:
    vertices: []
    shapes: []
    channels: []
    fullWeights: []
  m_BindPose: []
  m_BoneNameHashes: 
  m_RootBoneNameHash: 0
  m_BonesAABB: []
  m_VariableBoneCountWeights:
    m_Data: 
  m_MeshCompression: 0
  m_IsReadable: 1
  m_KeepVertices: 1
  m_KeepIndices: 1
  m_IndexFormat: {0 if idx.dtype.itemsize==2 else 1}
  m_IndexBuffer: {idx.tobytes().hex()}
  m_VertexData:
    serializedVersion: 3
    m_VertexCount: {len(v)}
    m_Channels:
{chr(10).join(channels)}
    m_DataSize: {v.nbytes}
    _typelessdata: {v.tobytes().hex()}
  m_CompressedMesh:
    m_Vertices:
      m_NumItems: 0
      m_Range: 0
      m_Start: 0
      m_Data: 
      m_BitSize: 0
    m_UV:
      m_NumItems: 0
      m_Range: 0
      m_Start: 0
      m_Data: 
      m_BitSize: 0
    m_Normals:
      m_NumItems: 0
      m_Range: 0
      m_Start: 0
      m_Data: 
      m_BitSize: 0
    m_Tangents:
      m_NumItems: 0
      m_Range: 0
      m_Start: 0
      m_Data: 
      m_BitSize: 0
    m_Weights:
      m_NumItems: 0
      m_Data: 
      m_BitSize: 0
    m_NormalSigns:
      m_NumItems: 0
      m_Data: 
      m_BitSize: 0
    m_TangentSigns:
      m_NumItems: 0
      m_Data: 
      m_BitSize: 0
    m_FloatColors:
      m_NumItems: 0
      m_Range: 0
      m_Start: 0
      m_Data: 
      m_BitSize: 0
    m_BoneIndices:
      m_NumItems: 0
      m_Data: 
      m_BitSize: 0
    m_Triangles:
      m_NumItems: 0
      m_Data: 
      m_BitSize: 0
    m_UVInfo: 0
  m_LocalAABB:
    m_Center: {vec(center)}
    m_Extent: {vec(extent)}
  m_MeshUsageFlags: 0
  m_CookingOptions: 30
  m_BakedConvexCollisionMesh: 
  m_BakedTriangleCollisionMesh: 
  m_MeshMetrics[0]: 1
  m_MeshMetrics[1]: 1
  m_MeshOptimizationFlags: -1
  m_StreamData:
    serializedVersion: 2
    offset: 0
    size: 0
    path: 
'''
        g=write(path,text);meta(path)
        return {'guid':g,'triangles':len(idx)//3,'vertices':len(v),'bounds':[low.tolist(),high.tolist()]}

class Scene:
    def __init__(self):self.objects=[];self.nextid=1000
    def id(self):self.nextid+=1;return self.nextid
    def go(self,name,parent=None,pos=(0,0,0),rotation=(0,0,0,1),scale=(1,1,1),static=True):
        length=math.sqrt(sum(float(v)*float(v) for v in rotation))
        if length<1e-12:raise ValueError('Zero-length scene rotation')
        rotation=tuple(float(v)/length for v in rotation)
        g={'id':self.id(),'transform':self.id(),'name':name,'parent':parent,'position':pos,'rotation':rotation,'scale':scale,'children':[],'components':[],'static':static}
        self.objects.append(g)
        if parent:parent['children'].append(g)
        return g
    def component(self,go,typ,name,fields):
        id=self.id();go['components'].append((typ,name,id,fields));return id
    def renderer(self,go,mesh,mat,collider=False,shadow=True):
        self.component(go,33,'MeshFilter',f'  m_Mesh: {ref(mesh)}\n')
        rid=self.component(go,23,'MeshRenderer',f'''  m_Enabled: 1
  m_CastShadows: {int(shadow)}
  m_ReceiveShadows: 1
  m_DynamicOccludee: 1
  m_StaticShadowCaster: 0
  m_MotionVectors: 1
  m_LightProbeUsage: 0
  m_ReflectionProbeUsage: 0
  m_RenderingLayerMask: 1
  m_RendererPriority: 0
  m_Materials:
  - {ref(mat,2100000)}
  m_StaticBatchInfo:
    firstSubMesh: 0
    subMeshCount: 0
  m_StaticBatchRoot: {{fileID: 0}}
  m_ProbeAnchor: {{fileID: 0}}
  m_LightProbeVolumeOverride: {{fileID: 0}}
  m_ScaleInLightmap: 1
  m_ReceiveGI: 1
  m_PreserveUVs: 0
  m_IgnoreNormalsForChartDetection: 0
  m_ImportantGI: 0
  m_StitchLightmapSeams: 1
  m_SelectedEditorRenderState: 3
  m_MinimumChartSize: 4
  m_AutoUVMaxDistance: 0.5
  m_AutoUVMaxAngle: 89
  m_LightmapParameters: {{fileID: 0}}
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
  m_AdditionalVertexStreams: {{fileID: 0}}
''')
        if collider:self.mesh_collider(go,mesh)
        return rid
    def mesh_collider(self,go,mesh):
        return self.component(go,64,'MeshCollider',f'''  m_Material: {{fileID: 0}}
  m_IncludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_ExcludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_LayerOverridePriority: 0
  m_IsTrigger: 0
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 5
  m_Convex: 0
  m_CookingOptions: 30
  m_Mesh: {ref(mesh)}
''')
    def box(self,go,size,center=(0,0,0)):
        return self.component(go,65,'BoxCollider',f'''  m_Material: {{fileID: 0}}
  m_IsTrigger: 0
  m_Enabled: 1
  serializedVersion: 3
  m_Size: {vec(size)}
  m_Center: {vec(center)}
''')
    def mono(self,go,script,fields):
        return self.component(go,114,'MonoBehaviour',f'  m_Enabled: 1\n  m_EditorHideFlags: 0\n  m_Script: {ref(guid(script),11500000)}\n  m_Name: \n  m_EditorClassIdentifier: \n'+fields)
    def camera(self,go,ortho=False,size=500,enabled=True):
        return self.component(go,20,'Camera',f'''  m_Enabled: {int(enabled)}
  serializedVersion: 2
  m_ClearFlags: {2 if ortho else 1}
  m_BackGroundColor: {{r: 0.64, g: 0.75, b: 0.8, a: 1}}
  m_projectionMatrixMode: 1
  m_GateFitMode: 2
  m_FOVAxisMode: 0
  m_Iso: 200
  m_ShutterSpeed: 0.005
  m_Aperture: 16
  m_FocusDistance: 10
  m_FocalLength: 50
  m_BladeCount: 5
  m_Curvature: {{x: 2, y: 11}}
  m_BarrelClipping: 0.25
  m_Anamorphism: 0
  m_SensorSize: {{x: 36, y: 24}}
  m_LensShift: {{x: 0, y: 0}}
  m_NormalizedViewPortRect:
    serializedVersion: 2
    x: 0
    y: 0
    width: 1
    height: 1
  near clip plane: {0.1 if not ortho else 1}
  far clip plane: {3500 if ortho else 1600}
  field of view: 72
  orthographic: {int(ortho)}
  orthographic size: {size}
  m_Depth: 0
  m_CullingMask:
    serializedVersion: 2
    m_Bits: 4294967295
  m_RenderingPath: -1
  m_TargetTexture: {{fileID: 0}}
  m_TargetDisplay: 0
  m_TargetEye: 3
  m_HDR: 0
  m_AllowMSAA: 1
  m_AllowDynamicResolution: 0
  m_ForceIntoRT: 0
  m_OcclusionCulling: 1
  m_StereoConvergence: 10
  m_StereoSeparation: 0.022
''')
    def save(self,path):
        text='%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n'
        text+='''--- !u!104 &1
RenderSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 10
  m_Fog: 1
  m_FogColor: {r: 0.64, g: 0.75, b: 0.8, a: 1}
  m_FogMode: 3
  m_FogDensity: 0.00065
  m_LinearFogStart: 800
  m_LinearFogEnd: 1800
  m_AmbientSkyColor: {r: 0.55, g: 0.62, b: 0.7, a: 1}
  m_AmbientEquatorColor: {r: 0.48, g: 0.5, b: 0.48, a: 1}
  m_AmbientGroundColor: {r: 0.35, g: 0.36, b: 0.32, a: 1}
  m_AmbientIntensity: 1
  m_AmbientMode: 3
  m_SubtractiveShadowColor: {r: 0.42, g: 0.47, b: 0.55, a: 1}
  m_SkyboxMaterial: {fileID: 0}
  m_HaloStrength: 0.5
  m_FlareStrength: 1
  m_FlareFadeSpeed: 3
  m_HaloTexture: {fileID: 0}
  m_SpotCookie: {fileID: 0}
  m_DefaultReflectionMode: 0
  m_DefaultReflectionResolution: 128
  m_ReflectionBounces: 1
  m_ReflectionIntensity: 0.4
  m_CustomReflection: {fileID: 0}
  m_Sun: {fileID: 0}
'''
        for g in self.objects:
            text+=f'''--- !u!1 &{g['id']}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {g['transform']}}}
'''
            for typ,name,id,fields in g['components']:text+=f'  - component: {{fileID: {id}}}\n'
            text+=f'''  m_Layer: 0
  m_Name: {json.dumps(g['name'],ensure_ascii=False)}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: {4 if g['static'] else 0}
  m_IsActive: {int(g.get('active', True))}
--- !u!4 &{g['transform']}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {g['id']}}}
  serializedVersion: 2
  m_LocalRotation: {{x: {g['rotation'][0]}, y: {g['rotation'][1]}, z: {g['rotation'][2]}, w: {g['rotation'][3]}}}
  m_LocalPosition: {vec(g['position'])}
  m_LocalScale: {vec(g['scale'])}
  m_ConstrainProportionsScale: 0
'''
            text+='  m_Children:\n' if g['children'] else '  m_Children: []\n'
            for c in g['children']:text+=f'  - {{fileID: {c["transform"]}}}\n'
            text+=f'  m_Father: {{fileID: {g["parent"]["transform"] if g["parent"] else 0}}}\n  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}\n'
            for typ,name,id,fields in g['components']:
                text+=f'''--- !u!{typ} &{id}
{name}:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {g['id']}}}
{fields}'''
        text+='--- !u!1660057539 &9223372036854775807\nSceneRoots:\n  m_ObjectHideFlags: 0\n  m_Roots:\n'
        for g in self.objects:
            if not g['parent']:text+=f'  - {{fileID: {g["transform"]}}}\n'
        write(path,text);meta(path,'DefaultImporter')

def finish():
    # Include unchanged generated-file hashes too; never replace hand-authored source scripts.
    old=OLD.copy();old.update(WRITTEN);manifest.write_text(json.dumps(old,indent=2))
