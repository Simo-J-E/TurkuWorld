"""Replace the photographed Tori frontages in the saved scene. Run after 042.

This local patch preserves unrelated scene objects, roads, trees and market stalls.
"""
from tori_geometry import *
from shapely import contains_xy


def clean_shopfronts(patch):
    """Remove only old storefront triangles on the replaced building footprints.

    Keep other shops in the same combined draw batch. Update the owning layer's
    mesh hashes and business coverage explicitly so its validator stays meaningful.
    """
    path = DATA/'city-update-042.json'
    record = json.loads(path.read_text())
    target = set(TORI_IDS)
    removed = [s for s in record['shops']['exteriors'] if s['building'] in target]
    if not removed:
        patch.report['storefront_cleanup'] = patch.old_record.get('storefront_cleanup',
            dict(removed_exteriors=[],changed_assets=[]))
        patch.disable(*patch.old_record.get('disabled_objects',[]))
        return
    masks = unary_union([BYID[i]['g'].buffer(1.15) for i in TORI_IDS])
    changed = []; empty = []
    for r in record['assets']:
        if 'Real_storefronts_' not in r['path']:
            continue
        p = ROOT/r['path']; before = hashlib.sha256(p.read_bytes()).hexdigest()
        if before != r['sha256']:
            raise RuntimeError('Preserve manually edited storefront mesh before rebuilding: '+r['path'])
        v, idx = mesh_arrays(p); centers = v[idx,:3].mean(1)
        keep = ~contains_xy(masks, centers[:,0], centers[:,2])
        if keep.all(): continue
        if not keep.any():
            name = p.stem.replace('Detail042_','',1)
            patch.disable(name); record['disabled_objects'].append(name)
            empty.append(r['path'])
            changed.append(dict(path=r['path'],before_sha256=before,
                                after_sha256=before,removed_triangles=len(idx),
                                disabled_whole_batch=True))
            continue
        mesh = Mesh(); mesh.vertices = v.tolist(); mesh.indices = idx[keep].reshape(-1).tolist()
        # Drop unused vertices as well; bounds/LOD must describe only retained shops.
        used, inverse = np.unique(np.array(mesh.indices), return_inverse=True)
        mesh.vertices = v[used].tolist(); mesh.indices = inverse.tolist()
        rec = mesh.save(r['path'], p.stem)
        if Path(str(p)+'.regenerated').exists():
            raise RuntimeError('Storefront regeneration needs manual review: '+r['path'])
        after = hashlib.sha256(p.read_bytes()).hexdigest()
        r.update(rec); r['sha256'] = after
        changed.append(dict(path=r['path'], before_sha256=before, after_sha256=after,
                            removed_triangles=int((~keep).sum())))
    ids = {s['source'] for s in removed}
    record['assets'] = [a for a in record['assets'] if a['path'] not in empty]
    record['shops']['exteriors'] = [s for s in record['shops']['exteriors'] if s['source'] not in ids]
    for s in record['shops']['coverage']:
        if s['source'] in ids: s['status'] = 'replaced by reference-led Tori facade in update 043'
    record['tori_frontage_revision'] = dict(update='043',changed_assets=changed,
                                           removed_exterior_sources=sorted(ids))
    path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    patch.report['storefront_cleanup'] = dict(removed_exteriors=removed,changed_assets=changed)


def main():
    p = CityPatch('043','0.4.3','2026-10-10')
    p.root['name'] = 'Turku - Tori reference facades'
    before = dict(p.docs)
    build(p)
    clean_shopfronts(p)
    p.report['references'] = dict(
        supplied_images=['image(20261010-192713).png','image(20261010-192809).png',
                         'image(20261010-192824).png','image(20261010-192845).png'],
        notes='Two game screenshots and two street photographs; corner photograph shows July 2012. Architecture is interpreted from these views. Old shop advertisements are not treated as current tenant data.',
        sources=['https://kop-kolmio.fi/historia/','https://hansakortteli.fi/liike/abo-svenska-teater/',
                 'https://rhg.fi/toimitilat/turku/aurakatu-12a','https://rhg.fi/toimitilat/turku/aurakatu-5-2'],
        exactness='Footprints and KOP stepped parts from bundled OSM; heights, colours, window dimensions and decorative details estimated; no measured facade survey.')
    p.save()
    # Check every earlier Unity document: only named target GameObjects can change.
    current = {int(i):(t,b) for t,i,b in re.findall(r'^--- !u!(\d+) &(\d+)\n(.*?)(?=^--- !u!|\Z)',p.scene_path.read_text(),re.M|re.S)}
    # Any fully replaced storefront batch is now inactive in the 042 subtree.
    # Record this intentional, narrow revision, retaining the same scene IDs.
    previous_path = DATA/'city-update-042.json'
    previous = json.loads(previous_path.read_text())
    fragment = ''.join(f'--- !u!{current[i][0]} &{i}\n{current[i][1]}' for i in previous['scene_ids'])
    previous['fragment_sha256'] = hashlib.sha256(fragment.encode()).hexdigest()
    previous_path.write_text(json.dumps(previous,ensure_ascii=False,indent=2)+'\n')
    altered = []
    for i,(typ,body) in before.items():
        if typ=='1660057539': continue
        expected = body
        if typ=='1':
            match = re.search(r'^  m_Name: (.+)$',body,re.M)
            if match:
                try: name=json.loads(match[1])
                except ValueError: name=match[1]
                if name in p.disabled: expected=body.replace('  m_IsActive: 1','  m_IsActive: 0',1)
        if current.get(i)!=(typ,expected): altered.append(i)
    if altered: raise RuntimeError('Unrelated scene documents changed: '+str(altered))
    p.report['preservation'] = dict(checked_existing_documents=len(before),
                                  unexpected_changes=altered,
                                  allowed_changes='Disable listed replaced building parents; append one scene root.')
    p.record_path.write_text(json.dumps(p.report,ensure_ascii=False,indent=2)+'\n')
    print('Saved 7 Tori building groups; unrelated scene documents preserved.',flush=True)


if __name__=='__main__':
    main()
