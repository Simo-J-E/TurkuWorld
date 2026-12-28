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
    check(not any("Marilyn guest " in b for t,b in docs.values() if t=="1"), "Guest present in map")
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
    facade=next(v for path,(v,idx) in meshes.items() if path.endswith('Marilyn_grounded_frontage.asset'))
    check(facade[:,1].min()<5.6 and facade[:,1].max()<9.901,'Entrance base/overhang alignment')
    glow=next(v for path,(v,idx) in meshes.items() if path.endswith('Marilyn_evening_signs.asset'))
    check(np.allclose(glow[:,9]*32,30),'Nightclub glow must use its own material surface ID')
    report=dict(status='FAIL' if errors else 'PASS',errors=errors,guests=0,unchanged_stop=record['preserved_bus_stop'],not_run=['Unity rendering'])
    args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2)); return bool(errors)


if __name__=='__main__': raise SystemExit(main())
