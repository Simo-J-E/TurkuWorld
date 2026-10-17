"""Check saved facade depth, terrain contact, attic closure and entrance clearance."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import numpy as np
from shapely.geometry import shape
from shapely.geometry.polygon import orient
from validate_streets import readmesh, ray, Surface

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'Assets/Turku/Data'


class Rays:
    def __init__(self,path):
        self.v,self.idx=readmesh(path)
        tri=self.v[self.idx,:3]
        self.lo=tri.min(1);self.hi=tri.max(1)

    def cast(self,origin,direction,limit):
        origin=np.array(origin);end=origin+np.array(direction)*limit
        mask=np.all(self.hi>=np.minimum(origin,end)-.002,axis=1)&np.all(self.lo<=np.maximum(origin,end)+.002,axis=1)
        return ray(self.v,self.idx[mask],origin,direction,limit)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'.artifacts/building-details-validation.json')
    args=parser.parse_args();r=json.loads((DATA/'building-details.json').read_text());errors=[]
    def check(ok,message):
        if not ok and message not in errors:errors.append(message)
    text=(ROOT/'Assets/Turku/Scenes/TurkuWorld.unity').read_text()
    docs={int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',text,re.M|re.S)}
    own=set(r['scene_ids']);fragment=''.join(f'--- !u!{docs[i][0]} &{i}\n{docs[i][1]}' for i in r['scene_ids'])
    check(hashlib.sha256(fragment.encode()).hexdigest()==r['fragment_sha256'],'Building scene fragment changed')
    original=''.join(f'--- !u!{kind} &{i}\n{body}' for i,(kind,body) in sorted(docs.items()) if i not in own and kind!='1660057539')
    check(hashlib.sha256(original.encode()).hexdigest()==r['original_scene_documents_sha256'],'An unrelated original scene document changed')
    roots=next(b for t,b in docs.values() if t=='1660057539')
    check(f'  - {{fileID: {r["root_transform"]}}}' in roots,'Building details root is not in the scene')
    for i in own:
        kind,body=docs[i]
        if kind=='1':check('m_IsActive: 1' in body,'Inactive building detail object')
        if kind=='23':check('m_Enabled: 1' in body,'Disabled building detail renderer')
        check(kind not in {'108','114'},'Details unexpectedly add a light or script')
    meshes={};triangles=0;vertices=0
    for a in r['assets']:
        p=ROOT/a['path'];m=Rays(p);meshes[a['path']]=m;v,idx=m.v,m.idx
        triangles+=len(idx);vertices+=len(v)
        check(hashlib.sha256(p.read_bytes()).hexdigest()==a['sha256'],'Unrecorded asset edit: '+p.name)
        check(np.isfinite(v).all() and idx.max()<len(v),'Invalid buffer: '+p.name)
        cross=np.cross(v[idx[:,1],:3]-v[idx[:,0],:3],v[idx[:,2],:3]-v[idx[:,0],:3])
        check((np.linalg.norm(cross,axis=1)>1e-8).all(),'Degenerate triangles: '+p.name)
        check(((cross*v[idx,3:6].mean(1)).sum(1)>0).all(),'Reversed normals: '+p.name)
        check(np.allclose(np.linalg.norm(v[:,3:6],axis=1),1,atol=.003),'Non-unit normals: '+p.name)
        check('m_IndexFormat: 0' in p.read_text(),'Detail mesh was not packed with 16-bit indices')
        refs=[b for t,b in docs.values() if t=='33' and a['guid'] in b]
        check(len(refs)==1,'Expected one batched renderer per building asset')
        if not refs:continue
        go=int(re.search(r'm_GameObject: \{fileID: (\d+)',refs[0])[1])
        components=[(t,b) for t,b in docs.values() if f'm_GameObject: {{fileID: {go}}}' in b]
        if a['collision']:
            check(any(t=='64' and a['guid'] in b and 'm_Enabled: 1' in b for t,b in components),'Missing structural collision')
            check(not any(t=='205' for t,b in components),'Structural gap repair must not disappear at a distance')
        else:
            check(any(t=='205' for t,b in components),'Detail culling is absent')
            check(not any(t in {'64','65','136'} for t,b in components),'Decorative frame blocks movement')
    check(len(r['assets'])==16 and triangles<65000,'Batched mesh/triangle budget exceeded')
    check(r['additional_materials']==r['additional_textures']==r['additional_runtime_lights']==0,'Unexpected resource cost')
    window_count=0;frame_rays=0
    for facade in r['facades']:
        source=ROOT/facade['source_mesh'];old=Rays(source);new=meshes[facade['mesh']]
        check(hashlib.sha256(source.read_bytes()).hexdigest()==facade['source_sha256'],'Original window mesh changed')
        for p in facade['windows']:
            c=np.array(p['center']);u=np.array(p['right']);n=np.array(p['outward'])
            lo,hi=p['bottom_y'],p['top_y'];w=p['width_m'];rim=p['rim_m']
            q=c+n*.5;direction=[-n[0],0,-n[1]]
            hits=old.cast([q[0],(lo+hi)/2,q[1]],direction,.57)
            check(len(hits)>0,'Reveal is not registered to saved glazing: '+facade['name'])
            for x,y in [(-w/2-rim/2,(lo+hi)/2),(w/2+rim/2,(lo+hi)/2),(0,lo-rim/2),(0,hi+rim/2)]:
                q=c+u*x+n*.5
                hit=new.cast([q[0],y,q[1]],direction,.5-p['reveal_m']+.018)
                check(len(hit)>0,'Missing projecting frame side: '+facade['name'])
                frame_rays+=1
            window_count+=1
    check(window_count>=1800 and len(r['facades'])==11,'An important facade has been omitted')

    terrain={};ground_rays=0;original_gaps=0
    for b in r['foundations']:
        g=orient(shape(b['footprint']),1);old=Rays(ROOT/b['old_shell']);new=meshes[b['mesh']]
        coords=np.array(g.exterior.coords)
        for a,z in zip(coords,coords[1:]):
            u=z-a;L=np.linalg.norm(u)
            if L<3:continue
            u/=L;n=np.array([u[1],-u[0]])
            for t in np.arange(1,L,3):
                q=a+u*t+n*.15;key=math.floor(q[0]/128),math.floor(q[1]/128)
                if key not in terrain:terrain[key]=Surface([ROOT/f'Assets/Turku/Meshes/Collision_Terrain_{key[0]:02d}_{key[1]:02d}.asset'])
                ys=terrain[key].hits(q)
                check(bool(ys),'No saved terrain at foundation')
                if not ys:continue
                y=max(ys)+.081+.12;origin=[q[0],y,q[1]];direction=[-n[0],0,-n[1]]
                hit=old.cast(origin,direction,.7);repair=new.cast(origin,direction,.7)
                original_gaps+=not len(hit)
                check(len(hit)+len(repair)>0,'Gap at foundation: '+b['name']+' '+str(np.round(q,2)))
                ground_rays+=1
    check(len(r['foundations'])==4 and original_gaps>=60,'Ground regression fixtures did not cover original gaps')
    attic=meshes[r['theatre_attic']['mesh']];attic_rays=0
    for f in r['theatre_attic']['fronts']:
        a=np.array(f['start']);z=np.array(f['end']);n=np.array(f['outward'])
        for t in np.linspace(.03,.97,30):
            q=a+(z-a)*t+n*.6
            for y in [f['bottom_y']+.35,f['top_y']-.3]:
                check(len(attic.cast([q[0],y,q[1]],[-n[0],0,-n[1]],1))>0,'Open theatre attic backing')
                attic_rays+=1

    lm=json.loads((DATA/'landmarks.json').read_text());clearance=0
    station=meshes[next(f['mesh'] for f in r['facades'] if f['name']=='Kupittaa_station')]
    for e in lm['station']['platform_entries']:
        c=np.array(e['center']);n=np.array(e['normal']);u=np.array([-n[1],n[0]])
        for x in np.linspace(-1.3,1.3,7):
            q=c+u*x+n*.5
            for h in [.3,1.0,2.3,2.65]:
                hits=station.cast([q[0],lm['station']['concourse_floor_y']+h,q[1]],[-n[0],0,-n[1]],1)
                check(not len(hits),'New details obstruct a station opening')
                clearance+=1
    lib=meshes[next(f['mesh'] for f in r['facades'] if f['name']=='Library_modern')]
    entry=json.loads((DATA/'street-details.json').read_text())['library_entry'];u=np.array(entry['right'])
    for step in entry['steps']+[dict(footprint=entry['landing'],height_y=entry['top_y'])]:
        c=np.array(shape(step['footprint']).centroid.coords[0])
        for x in [-1.5,0,1.5]:
            q=c+u*x
            check(not len(lib.cast([q[0],step['height_y']+.05,q[1]],[0,1,0],2.1)),'Library stair or landing headroom obstructed')
            clearance+=1
    report=dict(status='FAIL' if errors else 'PASS',errors=errors,facades=len(r['facades']),
        window_frames=window_count,frame_side_rays=frame_rays,ground_contact_rays=ground_rays,
        former_ground_gaps_closed=int(original_gaps),attic_closure_rays=attic_rays,
        entrance_clearance_rays=clearance,batched_meshes=len(r['assets']),triangles=triangles,
        vertices=vertices,additional_textures=0,additional_materials=0,additional_runtime_lights=0,
        original_scene_documents_unchanged=True if not errors else None,
        not_run=['Unity import, C# or shader compilation, Play Mode and target-hardware FPS'])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    return bool(errors)


if __name__=='__main__':raise SystemExit(main())
