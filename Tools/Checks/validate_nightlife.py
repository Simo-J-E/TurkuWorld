"""Validate saved entrance geometry, ground contact, clearances and scene wiring."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import numpy as np
from shapely.geometry import Point, shape
from validate_streets import readmesh, Surface

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT/'Assets/Turku/Data'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'.artifacts/nightlife-validation.json')
    args=parser.parse_args(); errors=[]
    def check(ok,message):
        if not ok: errors.append(message)
    record=json.loads((DATA/'nightlife.json').read_text())
    scene=(ROOT/'Assets/Turku/Scenes/TurkuWorld.unity').read_text()
    docs={int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',scene,re.M|re.S)}
    fragment=''.join(f'--- !u!{docs[i][0]} &{i}\n{docs[i][1]}' for i in record['scene_ids'])
    check(hashlib.sha256(fragment.encode()).hexdigest()==record['fragment_sha256'],'Scene fragment has unrecorded changes')
    script=ROOT/'Assets/Turku/Scripts/MarilynNightlife.cs'
    script_guid=re.search(r'guid: (\w+)',Path(str(script)+'.meta').read_text())[1]
    controller=docs[record['component']][1]
    check(script_guid in controller,'Controller script missing')
    for field,kind in [('clock','114'),('playerCamera','20')]:
        ref=int(re.search(rf'  {field}: \{{fileID: (\d+)',controller)[1])
        check(ref in docs and docs[ref][0]==kind,field+' reference missing')
    old=[b for t,b in docs.values() if t=='1' and 'm_Name: "Centrum_nightclub_corner_v3"' in b]
    check(len(old)==1 and 'm_IsActive: 0' in old[0],'Old floating nightclub sign is still visible')
    market=json.loads((DATA/'market-and-arcades.json').read_text())
    columns=[shape(c['footprint']) for c in market['centrum']['columns']+market['arcade_audit']['columns']]
    stops=json.loads((DATA/'street-details.json').read_text())['bus_stops']['stops']
    stop=next(s for s in stops if s['source']==record['preserved_bus_stop'])
    shelter=shape(stop['shelter']['footprint'])
    meshes={}
    for item in record['assets']:
        path=ROOT/item['path']; v,idx=readmesh(path); meshes[item['path']]=(v,idx)
        check(hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256'],'Asset hash: '+path.name)
        check(np.isfinite(v).all() and idx.max()<len(v),'Mesh buffers: '+path.name)
        cross=np.cross(v[idx[:,1],:3]-v[idx[:,0],:3],v[idx[:,2],:3]-v[idx[:,0],:3])
        check((np.linalg.norm(cross,axis=1)>1e-8).all(),'Degenerate triangles: '+path.name)
        check(((cross*v[idx,3:6].mean(1)).sum(1)>0).all(),'Reversed normals: '+path.name)
        check(np.allclose(np.linalg.norm(v[:,3:6],axis=1),1,atol=.003),'Invalid normals: '+path.name)
    ground={}; maximum_gap=0
    check(len(record['guests'])==8,'Expected eight guests')
    check(len({g['mesh'] for g in record['guests']})==3,'Guests must reuse three shared meshes')
    for guest in record['guests']:
        go=guest['game_object']; trans=guest['transform']; body=docs[go][1]
        check('m_IsActive: 0' in body and 'm_StaticEditorFlags: 0' in body,'Guest is active by default or static')
        check(f'  - {{fileID: {trans}}}' in controller,'Guest is not controlled by schedule')
        own=[(t,b) for t,b in docs.values() if f'm_GameObject: {{fileID: {go}}}' in b]
        check(sum(t=='23' for t,b in own)==1 and not any(t in ('64','65','136') for t,b in own),'Guest renderer/collider budget')
        p=np.array(guest['position']); q=Point(p[[0,2]])
        check(min(c.distance(q) for c in columns)>.55,'Guest overlaps a column')
        check(shelter.distance(q)>.65,'Guest overlaps the bus shelter')
        key=(math.floor(p[0]/128),math.floor(p[2]/128))
        if key not in ground:
            ground[key]=Surface([ROOT/f'Assets/Turku/Meshes/Collision_Terrain_{key[0]:02d}_{key[1]:02d}.asset'])
        hits=ground[key].hits(p[[0,2]])
        check(bool(hits),'No ground below guest')
        if hits:
            gap=p[1]-(max(hits)+.081); maximum_gap=max(maximum_gap,abs(gap))
            check(-.025<=gap<=.08,'Floating or buried guest')
        mesh=meshes[guest['mesh']][0]
        check(abs(float(mesh[:,1].min()))<.001 and 1.7<mesh[:,1].max()<2.4,'Guest body scale or sole alignment')
    facade=next(v for path,(v,idx) in meshes.items() if path.endswith('Marilyn_grounded_frontage.asset'))
    check(facade[:,1].min()<5.6 and facade[:,1].max()<9.901,'Entrance base/overhang alignment')
    glow=next(v for path,(v,idx) in meshes.items() if path.endswith('Marilyn_evening_signs.asset'))
    check(np.allclose(glow[:,9]*32,30),'Nightclub glow must use its own material surface ID')
    check(len(record['lights'])==3 and record['maximum_lights']==3,'Three-light budget')
    check(record['schedule']==dict(timezone='Europe/Helsinki',open_hour=21,close_hour=5),'Wrong opening schedule')
    report=dict(status='FAIL' if errors else 'PASS',errors=errors,guests=8,shared_guest_meshes=3,
        maximum_lights=3,maximum_guest_ground_gap_m=maximum_gap,unchanged_stop=record['preserved_bus_stop'],
        not_run=['Unity C# and shader compilation, clock fixtures and Play Mode animation'])
    args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2)); return bool(errors)


if __name__=='__main__': raise SystemExit(main())
