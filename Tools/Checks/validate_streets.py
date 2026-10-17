"""Independent saved-mesh checks for grounding, entrance treads and bus fronts."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon, shape
from shapely.strtree import STRtree

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'Assets/Turku/Data'
MESH=ROOT/'Assets/Turku/Meshes'


def readmesh(path):
    text=path.read_text()
    vertices=np.frombuffer(bytes.fromhex(re.search(r'_typelessdata: ([a-f0-9]+)',text)[1]),'<f4').reshape(-1,12)
    indices=np.frombuffer(bytes.fromhex(re.search(r'm_IndexBuffer: ([a-f0-9]+)',text)[1]),('<u2' if re.search(r'm_IndexFormat: 0', text) else '<u4')).reshape(-1,3)
    return vertices,indices


class Surface:
    def __init__(self,paths):
        self.tri=[];polygons=[]
        for path in paths:
            v,idx=readmesh(path)
            for tri in v[idx]:
                if tri[:,4].mean()<.05:continue
                p=Polygon(tri[:,[0,2]])
                if p.area>1e-7:
                    polygons.append(p);self.tri.append(tri[:,:3].astype(float))
        self.tree=STRtree(polygons)

    def hits(self,p):
        result=[]
        for i in self.tree.query(Point(p).buffer(.0001),predicate='intersects'):
            t=self.tri[i];a,b,c=np.linalg.solve(np.c_[t[:,[0,2]],np.ones(3)],t[:,1])
            result.append(a*p[0]+b*p[1]+c)
        return result


def ray(v,idx,origin,direction,limit):
    t=v[idx,:3].astype(float);e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0]
    d=np.array(direction);p=np.cross(d,e2);det=(e1*p).sum(1)
    valid=abs(det)>1e-8;inv=np.zeros(len(det));inv[valid]=1/det[valid]
    delta=np.array(origin)-t[:,0];u=(delta*p).sum(1)*inv;q=np.cross(delta,e1)
    w=(q*d).sum(1)*inv;distance=(e2*q).sum(1)*inv
    return distance[valid&(u>=-1e-5)&(w>=-1e-5)&(u+w<=1.00001)&(distance>.0001)&(distance<limit)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'.artifacts/street-fixes-validation.json')
    args=parser.parse_args()
    r=json.loads((DATA/'street-details.json').read_text());errors=[];checks={}
    def check(ok,message):
        if not ok and message not in errors:errors.append(message)
    text=(ROOT/'Assets/Turku/Scenes/TurkuWorld.unity').read_text()
    docs={int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',text,re.M|re.S)}
    gos={};trans={};gotr={};refs={};colliders=set();lods=set()
    for i,(kind,body) in docs.items():
        if kind=='1':gos[i]=(json.loads(re.search(r'm_Name: (.*)',body)[1]),'m_IsActive: 1' in body)
        if kind=='4':
            go=int(re.search(r'm_GameObject: \{fileID: (\d+)',body)[1]);parent=int(re.search(r'm_Father: \{fileID: (\d+)',body)[1])
            trans[i]=(go,parent);gotr[go]=i
        if kind in ('33','64'):
            m=re.search(r'm_Mesh: \{fileID: \d+, guid: (\w+)',body)
            if m:
                go=int(re.search(r'm_GameObject: \{fileID: (\d+)',body)[1]);refs.setdefault(m[1],set()).add(go)
                if kind=='64' and 'm_Enabled: 1' in body:colliders.add((m[1],go))
        if kind=='205':lods.add(int(re.search(r'm_GameObject: \{fileID: (\d+)',body)[1]))
    def active(go):
        t=gotr[go]
        while t:
            go,t=trans[t]
            if not gos[go][1]:return False
        return True
    for asset in r['assets']:
        path=ROOT/asset['path'];v,idx=readmesh(path)
        check(hashlib.sha256(path.read_bytes()).hexdigest()==asset['sha256'],'Unrecorded mesh edit: '+path.name)
        check(np.isfinite(v).all() and idx.max()<len(v),'Invalid mesh buffer: '+path.name)
        cross=np.cross(v[idx[:,1],:3]-v[idx[:,0],:3],v[idx[:,2],:3]-v[idx[:,0],:3])
        check((np.linalg.norm(cross,axis=1)>1e-8).all(),'Degenerate mesh: '+path.name)
        check(any(active(go) for go in refs.get(asset['guid'],[])),'Inactive repair: '+path.name)
        if asset['collision']:
            check(any(gu==asset['guid'] and active(go) for gu,go in colliders),'Missing stair collision')
        else:check(any(go in lods for go in refs.get(asset['guid'],[])),'Missing detail culling: '+path.name)
    for name in r['disabled_objects']:
        check(not any(active(go) for go,(n,on) in gos.items() if n==name),'Legacy bus-stop batch still active')
    fragment=''.join(f'--- !u!{docs[i][0]} &{i}\n{docs[i][1]}' for i in r['scene_ids'])
    check(hashlib.sha256(fragment.encode()).hexdigest()==r['fragment_sha256'],'Repair scene fragment changed')
    check(r['preservation']['unexpected_changes']==[],'Unrelated scene changes recorded')

    terrain={}
    bridges=Surface(list(MESH.glob('Bridge_*.asset'))+list(MESH.glob('Approach_*.asset')))
    def ground(p):
        x,z=p;key=(math.floor(x/128),math.floor(z/128))
        if key not in terrain:
            path=MESH/f'Collision_Terrain_{key[0]:02d}_{key[1]:02d}.asset'
            terrain[key]=Surface([path])
        hits=terrain[key].hits(p)
        deck=bridges.hits(p)
        return max([h+.081 for h in hits]+deck) if hits or deck else None

    v,idx=readmesh(MESH/'Detail042_Wiklund_department_store_and_hotel.asset')
    perimeter_count=0
    for sample in r['wiklund']['perimeter_samples']:
        p=np.array(sample['position']);n=np.array(sample['outward']);outside=p+n*.14
        y=ground(outside)
        check(y is not None,'No saved ground next to Wiklund')
        if y is None:continue
        hits=ray(v,idx,[outside[0],y+.03,outside[1]],[-n[0],0,-n[1]],.38)
        check(len(hits)>0,'Gap under Wiklund near '+str(np.round(p,2).tolist()))
        perimeter_count+=1
    checks['wiklund_ground_contact_rays']=perimeter_count

    stair=Surface([MESH/'Detail045_Library_entrance_stairs_and_landing.asset'])
    entry=r['library_entry'];u=np.array(entry['right']);n=np.array(entry['outward'])
    previous=entry['bottom_y'];stair_samples=0
    for step in entry['steps']:
        p=shape(step['footprint']);center=np.array(p.centroid.coords[0])
        for cross in [-.37,0,.37]:
            for along in [-.3,0,.3]:
                q=center+u*entry['width_m']*cross+n*entry['tread_depth_m']*along
                hits=stair.hits(q)
                check(any(abs(y-step['height_y'])<.008 for y in hits),'Missing saved library tread')
                stair_samples+=1
        check(0<step['height_y']-previous<=.18,'Library riser too high or reversed')
        previous=step['height_y']
    landing=shape(entry['landing']);check(any(abs(y-entry['top_y'])<.008 for y in stair.hits(landing.centroid.coords[0])),'Library landing missing')
    check(entry['road_overlap_m2']<.02,'Library steps enter road')
    features={f['properties']['id']:f for f in json.loads((DATA/'map.geojson').read_text())['features']}
    building=shape(features['way/1390420511']['geometry'])
    for step in entry['steps']:
        check(shape(step['footprint']).intersection(building).area<.02,'Library tread buried in wall')
    check(landing.intersection(building).area<.02,'Library landing buried in wall')
    checks['library_stair_tread_samples']=stair_samples;checks['library_risers']=len(entry['steps'])

    source=json.loads((DATA/'street-details-source.json').read_text())['features']
    stop_ids={f['id'] for f in source if f.get('tags',{}).get('highway')=='bus_stop'}
    stops=r['bus_stops']['stops'];check({s['source'] for s in stops}==stop_ids,'Not every mapped bus stop was checked')
    supports=0
    for stop in stops:
        road=features[stop['road_source']];tags=road['properties']['tags'];line=shape(road['geometry'])
        check(tags.get('highway') not in ('footway','cycleway','path','steps','pedestrian'),'Bus stop aligned to a non-carriageway')
        q=np.array(stop['position']);front=np.array(stop['front']);p=np.array(line.interpolate(line.project(Point(q))).coords[0])
        check(np.dot(front,p-q)>0,'Bus front points away from road: '+stop['source'])
        d=line.project(Point(q));t=np.array(line.interpolate(min(line.length,d+.6)).coords[0])-np.array(line.interpolate(max(0,d-.6)).coords[0])
        t/=np.linalg.norm(t)
        check(abs(np.dot(front,t))<.04,'Bus stop not parallel to adjacent road: '+stop['source'])
        v,idx=readmesh(ROOT/stop['mesh'])
        yellow=np.linalg.norm(v[:,6:9]-np.array([211,219,62])/255,axis=1)<.005
        normals=v[yellow,3:6][:,[0,2]]
        check((normals@front>.995).any(),'Saved stop plate has wrong orientation: '+stop['source'])
        for support in stop['supports']:
            p=np.array(support['position']);y=ground(p)
            check(y is not None,'No saved ground under bus stop: '+stop['source'])
            if y is not None:
                hits=ray(v,idx,[p[0],y-.5,p[1]],[0,1,0],.65)
                foot=y-.5+hits.min() if len(hits) else float('inf')
                check(abs(foot-y)<.15,'Floating/buried bus support: '+stop['source'])
            supports+=1
        if stop['shelter'] and stop['shelter']['kind']=='building_arcade':
            shelter=stop['shelter'];v0,i0=readmesh(ROOT/shelter['existing_mesh'])
            hits=ray(v0,i0,[q[0],stop['ground_y']+2.55,q[1]],[0,1,0],5)
            check(len(hits)>0,'Covered stop has no saved arcade ceiling: '+stop['source'])
            check(shelter['ceiling_y']-stop['ground_y']>2.6,'Covered stop lacks headroom')
        elif stop['shelter']:
            shelter=stop['shelter'];c=np.array(shelter['center']);glass=np.linalg.norm(v[:,6:9]-np.array([101,128,138])/255,axis=1)<.005
            check(glass.any(),'Missing shelter back: '+stop['source'])
            if glass.any():
                depths=(v[glass][:,[0,2]]-c)@front
                check(depths.max()<-.25,'Saved shelter back faces the road: '+stop['source'])
            check(shelter['obstacle_overlap_m2']<.015,'Shelter overlaps road/building')
            check(shape(shelter['footprint']).distance(Point(q))>.08,'Shelter roof intersects the stop sign')
    checks.update(bus_stops=len(stops),shelters=sum(s['shelter'] is not None for s in stops),
                  freestanding_shelters=r['bus_stops']['freestanding_shelters'],covered_arcade_stops=r['bus_stops']['covered_arcade_stops'],grounded_stop_supports=supports,
                  changed_road_assignments=r['bus_stops']['road_assignment_changes'],rotations_over_30_degrees=r['bus_stops']['rotations_over_30_degrees'])
    result=dict(status='FAIL' if errors else 'PASS',checks=checks,errors=errors,
                not_run=['Unity import, PhysX traversal and URP rendering','Live verification of bus routes or services'])
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2));raise SystemExit(bool(errors))


if __name__=='__main__':main()
