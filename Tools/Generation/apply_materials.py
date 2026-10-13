"""Update original surface colours/IDs and tree meshes without rewriting the scene.

Already styled meshes are skipped. Edited files use the normal .regenerated guard.
Do not run this to apply the ZIP in Unity: all outputs are already included.
"""
import hashlib
import json
from pathlib import Path
import re
import numpy as np
from unity_serialization import ROOT,write,meta,finish
from surface_style import style_vertices,texture_material_properties,texture_mean_properties,SURFACES
from tree_geometry import tree_mesh


def run():
    changed=0
    for p in sorted((ROOT/'Assets/Turku/Meshes').glob('*.asset')):
        if p.stem.startswith(('Collision_','TreeTrunks_','Tree_LOD')):continue
        text=p.read_text();m=re.search(r'_typelessdata: ([a-f0-9]+)',text)
        vertices=np.frombuffer(bytes.fromhex(m[1]),dtype='<f4').reshape(-1,12)
        if np.any((vertices[:,9]>0)&(vertices[:,9]<.99)):continue
        v=style_vertices(vertices,p)
        if not np.array_equal(v,vertices):
            replacement=v.astype('<f4').tobytes().hex()
            write(p.relative_to(ROOT).as_posix(),text[:m.start(1)]+replacement+text[m.end(1):])
            changed+=1
    trees=[]
    for lod,detail in [(0,True),(1,False)]:
        path=f'Assets/Turku/Meshes/Tree_LOD{lod}.asset'
        record=tree_mesh(detail).save(path,Path(path).stem)
        trees.append(dict(path=path,**record))
    p=ROOT/'Assets/Turku/Materials/TurkuShared.mat';s=p.read_text()
    s=re.sub(r'    m_TexEnvs:.*?(?=    m_Ints:)',texture_material_properties()+'\n',s,flags=re.S)
    s=s.replace('- _WindowDistance: 180','- _WindowDistance: 220')
    if '_DetailStrength:' not in s:s=s.replace('    m_Colors:','    - _DetailStrength: 0.7\n    m_Colors:')
    s=re.sub(r'    - _MapMeans[AB]:.*\n','',s)
    s=s.replace('  m_BuildTextureStacks:',texture_mean_properties()+'\n  m_BuildTextureStacks:')
    write(p.relative_to(ROOT).as_posix(),s)
    for p in (ROOT/'Assets/Turku/Textures').glob('*.jpg'):
        path=p.relative_to(ROOT).as_posix();g=hashlib.md5(path.encode()).hexdigest()
        write(path+'.meta',f'''fileFormatVersion: 2
guid: {g}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 13
  mipmaps:
    mipMapMode: 0
    enableMipMap: 1
    sRGBTexture: 1
    linearTexture: 0
    fadeOut: 0
    borderMipMap: 0
    mipMapsPreserveCoverage: 0
    alphaTestReferenceValue: 0.5
  isReadable: 0
  streamingMipmaps: 1
  streamingMipmapsPriority: 0
  maxTextureSize: 1024
  textureSettings:
    serializedVersion: 2
    filterMode: 2
    aniso: 4
    mipBias: 0
    wrapU: 0
    wrapV: 0
    wrapW: 0
  nPOTScale: 1
  compressionQuality: 50
  alphaSource: 0
  alphaIsTransparency: 0
  textureType: 0
  textureShape: 1
  platformSettings:
  - serializedVersion: 3
    buildTarget: DefaultTexturePlatform
    maxTextureSize: 1024
    resizeAlgorithm: 0
    textureFormat: -1
    textureCompression: 1
    compressionQuality: 50
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 0
  userData: CC0-1.0 / ambientCG / see Documentation/Sources/texture-sources.json
  assetBundleName:
  assetBundleVariant:
''')
    meta('Assets/Turku/Materials/TurkuSurfaceProperties.hlsl','ShaderIncludeImporter')
    # Save stable directory metadata so a Git clone does not create different GUIDs.
    p='Assets/Turku/Textures';g=hashlib.md5(p.encode()).hexdigest()
    write(p+'.meta',f'fileFormatVersion: 2\nguid: {g}\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')
    finish()
    report=dict(version='1.0.0',styled_meshes_this_run=changed,tree_meshes=trees,surface_ids=SURFACES,
                scene_rewritten=False,unity_execution='NOT RUN',texture_import_max_size=1024)
    (ROOT/'Documentation/Sources/materials.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':run()
