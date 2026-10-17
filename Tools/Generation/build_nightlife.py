"""Build the saved Marilyn entrance and a small scheduled student crowd.

Decorative layout is an estimate, registered to the existing Centrum wall.
Does not regenerate the city, the player, bus stops or the building shells.
"""
from facade_tools import *
from unity_serialization import vec


def folder(path):
    (ROOT/path).mkdir(parents=True, exist_ok=True)
    if not (ROOT/(path+'.meta')).exists():
        write(path+'.meta', f'fileFormatVersion: 2\nguid: {guid(path)}\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n')


def guest_mesh(pose):
    """Bake an existing student into one shared, posed mesh; never modify the player."""
    text = (ROOT/'Assets/Game/Characters/Student/Student.prefab').read_text()
    docs = [(t, int(i), b) for t, i, b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)', text, re.M|re.S)]
    transforms, bygo = {}, {}
    for typ, ident, body in docs:
        if typ != '4': continue
        pos = np.array([float(x) for x in re.search(r'm_LocalPosition: \{x: (.*?), y: (.*?), z: (.*?)\}', body).groups()])
        parent = int(re.search(r'm_Father: \{fileID: (\d+)', body)[1])
        go = int(re.search(r'm_GameObject: \{fileID: (\d+)', body)[1])
        rotation = np.eye(3)
        angle = ({1016:-48, 1032:52, 1018:-24, 1034:28} if pose == 1 else
                 {1016:-8, 1032:110, 1034:20} if pose == 2 else {1016:-8, 1032:8}).get(ident, 0)
        a = math.radians(angle)
        rotation = np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])
        matrix = np.eye(4); matrix[:3,:3] = rotation; matrix[:3,3] = pos
        transforms[ident] = (parent, matrix); bygo[go] = ident
    def world(ident):
        parent, matrix = transforms[ident]
        return world(parent) @ matrix if parent else matrix
    records = json.loads((ROOT/'Assets/Game/Characters/Student/student-character.json').read_text())['assets']
    paths = {r['guid']:ROOT/r['path'] for r in records.values()}
    mesh = Mesh()
    for typ, ident, body in docs:
        if typ != '33': continue
        go = int(re.search(r'm_GameObject: \{fileID: (\d+)', body)[1])
        g = re.search(r'm_Mesh: \{fileID: \d+, guid: (\w+)', body)[1]
        v, idx = mesh_arrays(paths[g]); v = v.copy(); mat = world(bygo[go])
        v[:,:3] = v[:,:3] @ mat[:3,:3].T + mat[:3,3]
        v[:,3:6] = v[:,3:6] @ mat[:3,:3].T
        # Colour variations retain the black T-shirt and the visible overall patches.
        purple = (v[:,6]>.16)&(v[:,8]>v[:,7]*1.5)&(v[:,8]>v[:,6]*1.1)
        if pose == 1: v[purple,6:9] = [.15,.35,.55]
        if pose == 2: v[purple,6:9] = [.55,.22,.18]
        offset = len(mesh.vertices); mesh.vertices.extend(v.tolist()); mesh.indices.extend((idx.ravel()+offset).tolist())
    # Align shoe soles with the local origin for a consistent ground placement.
    minimum = min(v[1] for v in mesh.vertices)
    for v in mesh.vertices: v[1] -= minimum
    return mesh


def main():
    P = CityPatch('Nightlife', date='2026-10-16')
    a = np.array([-21.2460503164,628.3134380343])
    b = np.array([-4.3469731126,639.9370550723])
    u = (b-a)/np.linalg.norm(b-a); n = np.array([u[1],-u[0]])
    def point(d, depth=.16): return a+u*d+n*depth
    def xyz(d, y, depth=.16):
        p=point(d,depth); return [p[0],y,p[1]]
    dark, frame = col('20202b',19), col('47434e',19)
    pink, cyan, warm = col('ff588f',30), col('56c9ed',30), col('ffca85',30)
    shell, detail, glow = Mesh(), Mesh(), Mesh()
    top = 9.84  # below the saved overhang underside at 9.901 m
    # Thin grounded cladding follows the original inner wall; no obstacle in the arcade.
    for j in range(14):
        lo=.7+j; hi=lo+1; c=point((lo+hi)/2,.065)
        footprint=prism(shell,c,u,1.002,.12,lambda x,z:height(x,z)-.08,top,dark)
    for d in [1.1,3.5,5.9,8.3,10.7,13.1]:
        c=point(d); y=height(*c)
        panel(detail,xyz(d,(y+8.65)/2,.15),u,2.15,8.65-y-.2,col('1f2b36',21))
        panel(detail,xyz(d,y+.13,.17),u,2.17,.15,frame)
    # A warm double doorway at the left side keeps the bus shelter's rear clear.
    door_d=4.7; door=point(door_d); door_y=height(*door)
    panel(detail,xyz(door_d,door_y+1.45,.19),u,2.3,2.9,frame)
    for offset in [-.56,.56]:
        panel(detail,xyz(door_d+offset,door_y+1.44,.205),u,1.04,2.72,col('39404c',21))
        panel(glow,xyz(door_d+offset,door_y+1.62,.22),u,.74,1.83,col('654e3b',30))
    for offset in [-.14,.14]:
        panel(detail,xyz(door_d+offset,door_y+1.28,.235),u,.035,.55,col('d7cabb',19))
    # Architectural accents, not flashing strobes. All glow is clock-controlled.
    for d, colour in [(1.0,pink),(7.0,pink),(14.2,cyan)]:
        c=point(d); y=height(*c)
        panel(glow,xyz(d,(y+8.65)/2,.20),u,.085,8.65-y-.28,colour)
    panel(glow,xyz(7.7,8.77,.20),u,13.7,.075,pink)
    panel(detail,xyz(7.7,9.27,.18),u,13.8,.87,col('161620',19))
    label(glow,'MARILYN',xyz(4.1,9.31,.21),u,5.4,.61,pink)
    label(glow,'VEGAS',xyz(10.5,9.28,.21),u,2.8,.40,cyan)
    label(detail,'SISAAN',xyz(door_d,8.58,.24),u,1.75,.19,col('ebcfaf'))
    # Small fixtures on the wall, with matching runtime light positions.
    light_positions=[xyz(2.2,8.55,1.1),xyz(12.0,8.55,1.1),xyz(door_d,8.25,.65)]
    for d,c in [(2.2,pink),(12.0,cyan),(door_d,warm)]:
        panel(glow,xyz(d,8.53,.25),u,.26,.13,c)
    P.emit(shell,'Marilyn_grounded_frontage','Entrance',collision=False)
    P.emit(detail,'Marilyn_door_and_signboard','Entrance',shadow=True)
    P.emit(glow,'Marilyn_evening_signs','Evening lights',shadow=False)
    P.disable('Centrum_nightclub_corner_v3')
    folder('Assets/Game/Characters/Guests'); folder('Assets/Game/Characters/Guests/Meshes')
    prototypes=[]
    for pose,name in enumerate(['Standing','Dancing','Greeting']):
        path=f'Assets/Game/Characters/Guests/Meshes/Guest_{name}.asset'
        rec=guest_mesh(pose).save(path,name)
        prototypes.append(dict(path=path,**rec)); P.records.append(dict(path=path,collision=False,**rec))
    market=json.loads((DATA/'market-and-arcades.json').read_text())
    columns=[shape(c['footprint']) for c in market['centrum']['columns']+market['arcade_audit']['columns']]
    stops=json.loads((DATA/'street-details.json').read_text())['bus_stops']['stops']
    stop=next(s for s in stops if s['source']=='node/2739591938')
    shelter=shape(stop['shelter']['footprint'])
    guests=[]
    # Chatting pairs and two dancing poses, close to the wall rather than the kerb.
    placements=[(1.6,1.00,16),(2.5,1.45,198),(7.0,1.05,40),(8.0,1.35,210),
                (10.4,.95,20),(11.5,1.45,205),(13.3,1.05,15),(14.3,1.55,220)]
    for i,(d,depth,turn) in enumerate(placements):
        p=point(d,depth); q=Point(p); clearance=min(c.distance(q) for c in columns)
        if clearance < .55 or shelter.distance(q)<.65:
            raise RuntimeError(f'Guest {i} obstructs an existing column or stop')
        y=height(*p)+.096  # visible paving sits 0.081 m above the supporting terrain
        yaw=math.atan2(n[0],n[1])+math.radians(turn)
        rotation=[0,math.sin(yaw/2),0,math.cos(yaw/2)]
        go=P.scene.go(f'Marilyn guest {i+1}',P.root,pos=(p[0],y,p[1]),rotation=rotation,static=False)
        go['active']=False
        P.scene.renderer(go,prototypes[i%3]['guid'],guid('Assets/Turku/Materials/TurkuShared.mat'),shadow=False)
        guests.append(dict(transform=go['transform'],game_object=go['id'],position=[p[0],y,p[1]],rotation=rotation,
                           mesh=prototypes[i%3]['path'],column_clearance_m=clearance,shelter_clearance_m=shelter.distance(q)))
    script='Assets/Turku/Scripts/MarilynNightlife.cs'
    meta(script,'MonoImporter'); meta('Assets/Turku/Scripts/TurkuClock.cs','MonoImporter')
    lighting_guid=guid('Assets/Turku/Scripts/TurkuLighting.cs')
    lighting_id,lighting_body=next((i,body) for i,(typ,body) in P.docs.items() if typ=='114' and lighting_guid in body)
    camera_id=int(re.search(r'  playerCamera: \{fileID: (\d+)',lighting_body)[1])
    fields=f'  clock: {{fileID: {lighting_id}}}\n  playerCamera: {{fileID: {camera_id}}}\n  guests:\n'
    fields+=''.join(f'  - {{fileID: {g["transform"]}}}\n' for g in guests)
    fields+='  lightPositions:\n'+''.join(f'  - {vec(p)}\n' for p in light_positions)
    fields+=f'  entrance: {vec(xyz(door_d,door_y))}\n  crowdDistance: 72\n  lightDistance: 95\n'
    component=P.scene.mono(P.root,script,fields)
    P.report.update(description='Estimated Marilyn / Vegas entrance on the existing Centrum inner wall; no claim of a surveyed nightclub interior.',
        schedule=dict(timezone='Europe/Helsinki',open_hour=21,close_hour=5),
        wall=dict(a=a.tolist(),b=b.tolist(),outward=n.tolist(),top_y=top),
        door=xyz(door_d,door_y),lights=light_positions,guests=guests,component=component,
        crowd_distance_m=72,light_distance_m=95,maximum_lights=3,
        preserved_bus_stop='node/2739591938')
    P.save()
    print('Saved Marilyn entrance, 8 guests / 3 shared meshes, 3 lights. Schedule: 21:00–05:00 Turku.')


if __name__=='__main__': main()
