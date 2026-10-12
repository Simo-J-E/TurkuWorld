"""Repair Wiklund grounding, library entrance steps and every mapped bus stop.

Run on the saved 043/044 scene. Preserve all unrelated city and player objects.
"""
from facade_tools import *
from landmark_geometry_042 import wiklund, SPEC
from street_geometry_040 import Streets

LANDMARK_RECORD = DATA / 'city-update-042.json'


def update_mesh(patch, landmark, mesh, name):
    path = 'Assets/Turku/Meshes/Detail042_' + name + '.asset'
    old = next(a for a in landmark['assets'] if a['path'] == path)
    before = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    if before != old['sha256']:
        raise RuntimeError('Preserve manually edited asset before repair: ' + path)
    rec = mesh.save(path, name)
    if (ROOT / (path + '.regenerated')).exists():
        raise RuntimeError('Manual mesh change requires review: ' + path)
    old.update(rec)
    old['sha256'] = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    patch.report.setdefault('revised_landmark_assets', []).append(
        dict(path=path, before_sha256=before, after_sha256=old['sha256']))
    # Update only this renderer's LOD bounds if the new geometry changed them.
    gos = {int(re.search(r'm_GameObject: \{fileID: (\d+)', b)[1])
           for t, b in patch.docs.values() if t == '33' and rec['guid'] in b}
    from unity_serialization import vec
    low, high = np.array(rec['bounds'])
    for i, (kind, body) in list(patch.docs.items()):
        if kind != '205':
            continue
        go = int(re.search(r'm_GameObject: \{fileID: (\d+)', body)[1])
        if go not in gos:
            continue
        body = re.sub(r'm_LocalReferencePoint: \{[^}]+\}',
                      'm_LocalReferencePoint: ' + vec((low + high) / 2), body)
        body = re.sub(r'  m_Size: [^\n]+', f'  m_Size: {float(max(high-low)):.6f}', body)
        patch.docs[i] = (kind, body)
        patch.allowed_documents.add(i)


def ground_wiklund(patch, landmark):
    class ExistingLandmark:
        def __init__(self):
            self.docs = patch.docs
            self.report = {}

        def disable(self, *names):
            pass  # The generic Wiklund building parents are already retired.

        def emit(self, mesh, name, *args, **kwargs):
            update_mesh(patch, landmark, mesh, name)

    target = ExistingLandmark()
    wiklund(target)
    landmark['wiklund'] = target.report['wiklund']
    samples = []
    footprint = shape(landmark['wiklund']['footprint'])
    for a, b, u, n, length in edges(footprint):
        for distance in np.linspace(.02, max(.02, length-.02), max(2, math.ceil(length))):
            p = a + u * distance
            samples.append(dict(position=list(p), ground_y=height(*p), outward=list(n)))
    patch.report['wiklund'] = dict(footprint=mapping(footprint), perimeter_samples=samples,
        old_flat_bottom_y=landmark['wiklund']['base_y']-.15,
        minimum_ground_y=min(s['ground_y'] for s in samples),
        maximum_ground_y=max(s['ground_y'] for s in samples),
        embed_m=.25, roofs_unchanged=True,
        fix='Continuous terrain-following solid walls and street-level shop glazing; lift threshold grounded.')


def library_entry(patch, landmark, streets):
    # Remove the misplaced, reversed 042 sign without touching the facade bays.
    path = ROOT / 'Assets/Turku/Meshes/Detail042_Library_modern_glazing_and_fins.asset'
    v, idx = mesh_arrays(path)
    centers = v[idx, :3].mean(axis=1)
    old_center = np.array([433.5, 741.8])
    old_u = np.array([.824, .567]); old_n = np.array([-.567, .824])
    delta = centers[:, [0, 2]] - old_center
    depth = delta @ old_n
    remove = ((abs(depth-.15) < .004) | (abs(depth-.162) < .004)) & \
        (abs(delta @ old_u) < 5.15) & (abs(centers[:, 1]-6.1) < .40)
    if remove.any():
        used, inverse = np.unique(idx[~remove].reshape(-1), return_inverse=True)
        cleaned = Mesh(); cleaned.vertices = v[used].tolist(); cleaned.indices = inverse.tolist()
        update_mesh(patch, landmark, cleaned, 'Library_modern_glazing_and_fins')

    # The doorway is on the short recessed face of the mapped street corner.
    a = np.array([434.3503308076937, 742.8628520144646])
    b = np.array([437.10580674128533, 738.6328379997534])
    u = (b-a) / np.linalg.norm(b-a); n = np.array([u[1], -u[0]])
    center = (a+b)/2 + n*.045
    bottom = height(*center) + .08
    top = bottom + .64
    width, landing_depth, run, count = 3.65, 1.15, 1.52, 4
    stair_start = center + n*(landing_depth+run)
    solid, detail = Mesh(), Mesh()
    tread = run/count
    step_records = []
    for k in range(count):
        c = stair_start - n*(k+.5)*tread
        y = bottom + (k+1)*.16
        shape0 = prism(solid, c, u, width, tread+.002,
                       lambda x,z:height(x,z)-.15, y, col('b8b7ac',15))
        # A narrow contrasting stone nosing makes each real tread visible.
        lip = c + n*(tread/2-.025)
        prism(detail, lip, u, width-.08, .035, y, y+.002, col('7f827e',15))
        step_records.append(dict(footprint=mapping(shape0), height_y=y))
    landing = prism(solid, center+n*landing_depth/2, u, width, landing_depth+.03,
                    lambda x,z:height(x,z)-.15, top, col('b5b5ac',15))
    for side in (-1,1):
        line = LineString([stair_start+u*side*(width/2-.10),
                           center+n*.10+u*side*(width/2-.10)])
        def rail_height(x,z):
            distance = np.dot(stair_start-np.array([x,z]), n)
            return bottom + .64*np.clip(distance/run,0,1)
        handrail(detail,line,rail_height,colour=col('777f7e',19))
    # Closed entrance doors are decorative; the city remains an exterior world.
    door = center + n*.10
    window(detail,door,u,n,top+1.28,3.25,2.56,col('78817e',19),col('35515b',21),1)
    for side in (-1,1):
        p = door+u*side*.16+n*.092
        beam(detail,[p[0],top+.93,p[1]],[p[0],top+1.38,p[1]],.023,WHITE,6)
    sign(detail,center,u,n,'KIRJASTO / BIBLIOTEK',top+2.97,4.4,.30,'d2d3cb','3e4a4b')
    stair_area = unary_union([shape(s['footprint']) for s in step_records] + [landing])
    if stair_area.intersection(streets.mask).area > .02:
        raise RuntimeError('Library stairs would enter the carriageway')
    patch.emit(solid,'Library_entrance_stairs_and_landing','Library entrance',True)
    patch.emit(detail,'Library_entrance_doors_and_handrails','Library entrance',detail_distance=230)
    patch.report['library_entry'] = dict(center=list(center),right=list(u),outward=list(n),
        start=list(stair_start),end=list(center),bottom_y=bottom,top_y=top,
        width_m=width,tread_depth_m=tread,riser_m=.16,steps=step_records,
        landing=mapping(landing),road_overlap_m2=stair_area.intersection(streets.mask).area,
        removed_old_sign_triangles=int(remove.sum()) or patch.old_record.get('library_entry',{}).get('removed_old_sign_triangles',0),
        basis='Mapped recessed entrance at Linnankatu/Kauppiaskatu; exterior entrance steps are documented in the reference collection. Four shallow risers and rail dimensions are estimates.')


def road_direction(road, point):
    line=road['l']; d=line.project(point); p=np.array(line.interpolate(d).coords[0])
    u=tangent(line,d); away=np.array([-u[1],u[0]])
    if np.dot(np.array(point.coords[0])-p,away)<0:
        away=-away
    return p,u,away


def bus_stops(patch, streets):
    # Private driveways and foot/cycle paths cannot determine a bus shelter's face.
    roads=[r for r in streets.roads if
           (r['f']['tags'].get('access') != 'private' and
            r['f']['tags'].get('service') not in ('driveway','parking_aisle','drive-through')) or
           r['f']['tags'].get('bus') in ('yes','designated') or r['f']['tags'].get('psv')=='yes']
    tree=STRtree([r['l'] for r in roads])
    legacy_types={'trunk','trunk_link','secondary','tertiary','residential','unclassified','service','living_street','pedestrian','footway','cycleway','path','steps'}
    legacy=[f for f in FEATURES if f['kind']=='roads' and f['tags'].get('highway') in legacy_types and f['tags'].get('indoor')!='yes']
    legacy_tree=STRtree([f['g'] for f in legacy])
    # Match the saved ground-floor solids: parent shells have mapped parts
    # removed, and elevated parts leave open arcades below. An upper-floor
    # footprint alone is not an obstacle at bus-shelter height.
    arcades=json.loads((DATA/'city-update-041.json').read_text())
    centrum=arcades['centrum']
    centrum_ids=set(centrum['replaced_parts'])
    parts=unary_union([f['g'] for f in BUILDINGS if 'building:part' in f['tags'] or
        f['id'] in SPEC and SPEC[f['id']]['parent_id']!=f['id']])
    passages=unary_union([f['g'].buffer(number(f['tags'],'width',1.9)/2+.35) for f in FEATURES
        if f['kind']=='roads' and f['tags'].get('tunnel')=='building_passage'])
    obstacles=[]
    for oid,b in SPEC.items():
        if oid not in BYID or oid in centrum_ids or b['min_height']>=2.6:continue
        f=BYID[oid];g=f['g']
        if oid==b['parent_id'] and 'building:part' not in f['tags']:g=g.difference(parts)
        obstacles.append(g.difference(passages))
    obstacles+=[shape(centrum['retail_core'])]+[shape(c['footprint']) for c in centrum['columns']]
    obstacles+=[shape(c['footprint']) for c in arcades['arcade_audit']['columns']]
    building_clearance=unary_union(obstacles).buffer(.12)
    map_clearance=BOUND.buffer(.03)
    records=[]
    for f in STREET:
        tags=f['tags']; point=f['g']
        if tags.get('highway')!='bus_stop' or point.geom_type!='Point' or not BOUND.buffer(-.2).contains(point):
            continue
        candidates=[roads[i] for i in tree.query(point.buffer(65),predicate='intersects')]
        if not candidates:raise RuntimeError('No mapped carriageway for '+f['id'])
        road=min(candidates,key=lambda r:r['l'].distance(point)+(4 if r['f']['tags'].get('highway')=='service' and r['f']['tags'].get('bus') not in ('yes','designated') else 0))
        road_point,u,away=road_direction(road,point)
        origin=np.array(point.coords[0]); q=origin.copy()
        # Keep the sign pole outside the saved roadway, including its thin edge.
        lateral=float(np.dot(q-road_point,away))
        q+=away*max(0,road['w']/2+.36-lateral)
        q[0]=np.clip(q[0],BOUND.bounds[0]+.32,BOUND.bounds[2]-.32)
        q[1]=np.clip(q[1],.32,BOUND.bounds[3]-.32)
        front=-away; right=np.array([-front[1],front[0]])
        y=streets.y(*q); m=Mesh()
        cylinder(m,q[0],y-.07,q[1],.045,2.52,METAL,8)
        prism(m,q,right,.54,.075,y+2.07,y+2.49,col('d3db3e',19))
        face=q+front*.043
        label(m,'FÖLI',[face[0],y+2.34,face[1]],right,.46,.125,col('283431'))
        label(m,tags.get('ref','BUS'),[face[0],y+2.15,face[1]],right,.46,.10,col('283431'))
        supports=[dict(position=list(q),bottom_y=y-.07,surface_y=y)]
        shelter=None
        covered_parts=[(oid,b) for oid,b in SPEC.items() if
                       tags.get('covered')=='yes' and oid in BYID and
                       b['min_height']>=2.6 and BYID[oid]['g'].covers(Point(q)) and
                       b['base']+b['min_height']-.10>y+2.6]
        if tags.get('shelter')=='yes' and covered_parts:
            # Käsityöläiskatu is a covered stop in the existing open arcade.
            # Its mapped shelter is the building itself, not an extra glass box.
            oid,b=min(covered_parts,key=lambda item:item[1]['base']+item[1]['min_height'])
            shelter=dict(kind='building_arcade',building_source=oid,center=list(q),
                         ceiling_y=b['base']+b['min_height']-.10,
                         existing_mesh='Assets/Turku/Meshes/Detail041_Arcade_support_'+oid.replace('/','_')+'.asset')
        elif tags.get('shelter')=='yes':
            search_area=Point(q).buffer(12)
            nearby_buildings=building_clearance.intersection(search_area)
            nearby_roads=streets.mask.intersection(search_area)
            sign_clearance=Polygon([q+right*x+front*z for x,z in
                [(-.31,-.09),(.31,-.09),(.31,.09),(-.31,.09)]])
            options=[]
            for length,depth in [(3.5,1.48),(3.1,1.32),(2.7,1.08)]:
                for shift in [0,1,-1,2,-2,3,-3,4,-4]:
                    for setback in [1.25,.95,.65]:
                        c=q+away*setback+u*shift
                        footprint=Polygon([c+u*x+away*z for x,z in [(-length/2,-depth/2),(length/2,-depth/2),(length/2,depth/2),(-length/2,depth/2)]])
                        if footprint.intersects(sign_clearance):continue
                        overlap=footprint.intersection(nearby_buildings).area+footprint.intersection(nearby_roads).area+footprint.difference(map_clearance).area
                        score=overlap*1000+abs(shift)*.10+(3.5-length)*.3+abs(1.25-setback)*.05
                        options.append((score,overlap,c,length,depth,footprint))
            _,overlap,c,length,depth,footprint=min(options,key=lambda x:x[0])
            if overlap>.015:raise RuntimeError('No clear shelter footprint for '+f['id']+': '+str(overlap))
            ys=[streets.y(*p) for p in footprint.exterior.coords]
            roof_y=max(ys)+2.22
            slab(m,footprint,roof_y,roof_y+.13,col('596465',19))
            back=c+away*(depth/2-.10)
            rear=[back-u*(length/2-.13),back+u*(length/2-.13)]
            # Back wall remains opposite the carriageway; front edge stays open.
            panel(m,[back[0],(max(ys)+.15+roof_y-.05)/2,back[1]],u,length-.24,roof_y-.05-(max(ys)+.15),col('65808a',21))
            for p in rear:
                py=streets.y(*p)
                cylinder(m,p[0],py-.07,p[1],.045,roof_y-py+.08,METAL,8)
                supports.append(dict(position=list(p),bottom_y=py-.07,surface_y=py))
            bench=c+away*.15; seat_y=max(streets.y(*(bench+u*s)) for s in [-.8,.8])+.48
            prism(m,bench,u,min(2.05,length-.5),.40,seat_y,seat_y+.10,col('887052',3))
            for off in [-.75,.75]:
                p=bench+u*off;py=streets.y(*p)
                prism(m,p,u,.06,.28,py-.06,seat_y,METAL)
                supports.append(dict(position=list(p),bottom_y=py-.06,surface_y=py))
            shelter=dict(kind='freestanding',center=list(c),back_center=list(back),front_center=list(c-away*depth/2),
                         footprint=mapping(footprint),length_m=length,depth_m=depth,roof_y=roof_y,
                         obstacle_overlap_m2=overlap)
        old_candidates=[legacy[i] for i in legacy_tree.query(point.buffer(18),predicate='intersects')]
        old=min(old_candidates,key=lambda a:a['g'].distance(point),default=None)
        old_front=None
        if old:
            ll=min(lines(old['g']),key=lambda a:a.distance(point))
            _,_,old_away=road_direction({'l':ll},point);old_front=-old_away
        angle=math.degrees(math.acos(float(np.clip(np.dot(front,old_front),-1,1)))) if old_front is not None else None
        name='Bus_stop_'+f['id'].replace('/','_')
        patch.emit(m,name,'Bus stops',detail_distance=190)
        records.append(dict(source=f['id'],name=tags.get('name'),ref=tags.get('ref'),
            source_position=list(origin),position=list(q),ground_y=y,front=list(front),right=list(right),
            road_source=road['f']['id'],road_name=road['f']['tags'].get('name'),road_point=list(road_point),
            road_width_m=road['w'],road_highway=road['f']['tags'].get('highway'),
            road_distance_m=road['l'].distance(Point(q)),shelter=shelter,supports=supports,
            legacy_road_source=old['id'] if old else None,legacy_road_type=old['tags'].get('highway') if old else None,
            orientation_change_degrees=angle,mesh='Assets/Turku/Meshes/Detail045_'+name+'.asset'))
        if len(records)%10==0:print('Checked bus stops:',len(records),flush=True)
    patch.disable('Bus_stops_oriented','Grounded_bus_stops')
    patch.report['bus_stops']=dict(count=len(records),shelters=sum(r['shelter'] is not None for r in records),
        freestanding_shelters=sum(r['shelter'] is not None and r['shelter']['kind']=='freestanding' for r in records),
        covered_arcade_stops=sum(r['shelter'] is not None and r['shelter']['kind']=='building_arcade' for r in records),
        road_assignment_changes=sum(r['legacy_road_source']!=r['road_source'] for r in records),
        rotations_over_30_degrees=sum((r['orientation_change_degrees'] or 0)>30 for r in records),stops=records,
        basis='All bundled mapped stop nodes; fronts point toward the adjacent motor/bus carriageway. Private driveways and foot/cycle paths are excluded. No live route or stop-service claim.')
    print('Bus stops aligned:',len(records),flush=True)


def main():
    patch=CityPatch('045','0.4.5','2026-10-11')
    patch.root['name']='Turku - grounded Wiklund, library steps and road-facing stops'
    patch.allowed_documents=set()
    before=dict(patch.docs)
    landmark=json.loads(LANDMARK_RECORD.read_text())
    streets=Streets(patch)
    ground_wiklund(patch,landmark)
    library_entry(patch,landmark,streets)
    bus_stops(patch,streets)
    patch.report['references']=dict(supplied_screenshots=['image(20261011-173406).png','image(20261011-173442).png'],
        library=['https://jkmm.fi/work/turku-library/','https://www.flickr.com/photos/psulibscollections/45472992815/'],
        notes='Reference photographs are not embedded or redistributed. Entrance dimensions are estimated; stairs have real saved treads and collision.')
    patch.save()
    current={int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',patch.scene_path.read_text(),re.M|re.S)}
    changed=[]
    for i,(kind,body) in before.items():
        if kind=='1660057539' or i in patch.allowed_documents:continue
        if kind=='1':
            name=json.loads(re.search(r'm_Name: (.*)',body)[1])
            if name in patch.disabled:body=body.replace('  m_IsActive: 1','  m_IsActive: 0',1)
        if current.get(i)!=(kind,body):changed.append(i)
    if changed:raise RuntimeError('Unrelated scene edits: '+str(changed))
    fragment=''.join(f'--- !u!{current[i][0]} &{i}\n{current[i][1]}' for i in landmark['scene_ids'])
    landmark['fragment_sha256']=hashlib.sha256(fragment.encode()).hexdigest()
    landmark['ground_and_entrance_revision']=dict(update='045',changed_assets=patch.report['revised_landmark_assets'])
    LANDMARK_RECORD.write_text(json.dumps(landmark,ensure_ascii=False,indent=2)+'\n')
    patch.report['preservation']=dict(checked_existing_documents=len(before),unexpected_changes=changed,
        allowed_lod_documents=sorted(patch.allowed_documents),student_and_tori_unchanged=True)
    patch.record_path.write_text(json.dumps(patch.report,ensure_ascii=False,indent=2)+'\n')
    print('Saved repair 045; unrelated scene objects preserved.',flush=True)


if __name__=='__main__':
    main()
