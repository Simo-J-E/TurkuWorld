"""Surface IDs encoded in vertex colour alpha; geometry and UVs are unchanged.

OSM material/colour tags take priority. Missing tags use documented estimates.
IDs match TurkuSurface.shader. One shared material keeps draw-call overhead low.
"""
import json
import re
from pathlib import Path
import numpy as np
from PIL import ImageColor

ROOT = Path(__file__).resolve().parents[2]
TAGS = {f['properties']['id'].replace('/', '_'): f['properties']['tags']
        for f in json.loads((ROOT/'Assets/Turku/Data/map.geojson').read_text())['features']
        if f['properties']['kind'] == 'buildings'}
SURFACES = {0:'plain',1:'plaster facade',2:'brick facade',3:'wood facade',
            4:'concrete facade',5:'metal facade',6:'glass facade',7:'stone facade',
            8:'standing-seam metal roof',9:'tile roof',10:'felt roof',11:'asphalt',
            12:'paving',13:'gravel',14:'grass',15:'stone/concrete props',
            16:'water',17:'bark',18:'foliage',19:'painted metal',20:'wood roof',21:'window glass',22:'window frame',23:'door/louver',24:'clock face',25:'placed window panel',26:'placed door panel',27:'emissive streetlight head',29:'canopy fabric'}
WALL = {'plaster':1,'brick':2,'bricks':2,'wood':3,'timber':3,'concrete':4,
        'metal':5,'glass':6,'stone':7,'tiles':7}
ROOF = {'metal':8,'metal sheet':8,'copper':8,'roof_tiles':9,'tiles':9,'tile':9,
        'tar_paper':10,'asphalt':10,'eternit':10,'glass':8,'grass':14,'plants':14,
        'gravel':13,'stone':15,'wood':20,'concrete':15}


def tag_colour(value):
    try:
        # Named tags indicate a colour family, not an exact paint sample.
        named={'yellow':'d3bd78','orange':'bf8753','gold':'c5aa6e','red':'985543',
               'white':'e6e3d9','black':'282d30','blue':'718598','green':'75855e','brown':'746052'}
        value=value.lower()
        if value in named: value='#'+named[value]
        return np.clip(np.array(ImageColor.getrgb(value))[:3] / 255., .035, .96)
    except (AttributeError, ValueError):
        return None


def building_style(name):
    match = re.match(r'Building_(.+)_LOD[01]$', name)
    t = TAGS.get(match[1], {}) if match else {}
    from city_details import BUILDING_TAGS
    t=dict(t); t.update(BUILDING_TAGS.get(match[1].replace('_','/'),{}) if match else {})
    wall = WALL.get(t.get('building:material'), 1)
    default_roof = 10 if t.get('roof:shape') == 'flat' else 8
    roof = ROOF.get(t.get('roof:material'), default_roof)
    wc = tag_colour(t.get('building:colour'))
    rc = tag_colour(t.get('roof:colour'))
    if wc is None:
        if wall == 2: wc = np.array([.61,.36,.26])
        elif wall == 6: wc = np.array([.38,.49,.52])
    if rc is None:
        if t.get('roof:material') == 'copper': rc = np.array([.32,.48,.43])
        elif roof == 9: rc = np.array([.57,.29,.19])
        elif roof == 10: rc = np.array([.22,.24,.25])
        elif roof == 14: rc = np.array([.32,.43,.23])
    if rc is not None and roof==8: rc=np.maximum(rc,.16)
    return wall, roof, wc, rc


def style_vertices(vertices, path):
    name = Path(path).stem
    if name.startswith(('Collision_', 'TreeTrunks_', 'Facade_', 'Detail_', 'Detail040_', 'Detail041_', 'Detail042_', 'Detail043_', 'Detail045_', 'Student_','DetailNightlife_','DetailBuildings_','Guest_')):
        return vertices
    v = vertices.copy()
    ids = np.zeros(len(v), dtype=int)
    rgb = v[:,6:9]
    if name.startswith('Building_'):
        wall,roof,wc,rc = building_style(name)
        facade = v[:,9] > .99
        ids[facade] = wall
        ids[~facade] = roof
        if wc is not None: rgb[facade] = wc
        if rc is not None: rgb[~facade] = rc
    elif name.startswith('Tree_LOD'):
        ids[:] = np.where(rgb[:,1] > rgb[:,0], 18, 17)
    elif name.startswith('Terrain_'):
        ids[:] = np.where(rgb[:,1] > rgb[:,0] * 1.06, 14, 13)
    elif name.startswith('Water_'):
        ids[:] = 16
    elif name == 'River_Embankments':
        ids[:] = 15
    else:
        ids[:] = 15
        def exact(hexcode, surface):
            c = np.array([int(hexcode[i:i+2],16)/255 for i in (0,2,4)])
            ids[np.max(np.abs(rgb-c),axis=1) < .004] = surface
        for hx,idx in [('697278',11),('c1b698',13),('a9a79a',12),('bbb6a5',12),
                       ('46535a',19),('737b79',19),('4f5958',19),('587152',18),
                       ('748f5b',14),('548f9b',16),('dbd8bd',27)]:
            exact(hx,idx)
    rgb[ids==11]*=.72  # Asphalt remains distinct from pale granite sidewalks.
    v[:,9] = ids / 32.
    return v


TEXTURES = {'_PlasterMap':'Plaster001', '_BrickMap':'Bricks052', '_WoodMap':'WoodSiding002',
            '_AsphaltMap':'Asphalt012', '_PavingMap':'PavingStones036', '_GrassMap':'Grass001',
            '_RoofMap':'RoofingTiles001', '_BarkMap':'Bark001'}


def texture_material_properties():
    import hashlib
    text = '    m_TexEnvs:\n'
    for prop,asset in TEXTURES.items():
        path = 'Assets/Turku/Textures/'+asset+'_Color.jpg'
        guid = hashlib.md5(path.encode()).hexdigest()
        text += f'    - {prop}:\n        m_Texture: {{fileID: 2800000, guid: {guid}, type: 3}}\n        m_Scale: {{x: 1, y: 1}}\n        m_Offset: {{x: 0, y: 0}}\n'
    return text.rstrip()


def texture_mean_properties():
    from PIL import Image
    means=[]
    for asset in TEXTURES.values():
        image=np.array(Image.open(ROOT/('Assets/Turku/Textures/'+asset+'_Color.jpg')).convert('RGB').resize((128,128)),dtype=float)/255
        linear=np.where(image<=.04045,image/12.92,((image+.055)/1.055)**2.4)
        means.append(float((linear@np.array([.2126,.7152,.0722])).mean()))
    return '\n'.join(f'    - _MapMeans{label}: {{r: {a:.7f}, g: {b:.7f}, b: {c:.7f}, a: {d:.7f}}}'
        for label,(a,b,c,d) in zip('AB',[means[:4],means[4:]]))
