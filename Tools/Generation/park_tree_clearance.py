"""Remove generated trees and their matching collision trunks from the new skating route."""
from citykit import *
from unity_serialization import OLD

def clear_skating_trees(P):
 track=next(f for f in SOURCE if f['id']=='way/49802890')['g']
 path=DATA/'trees.csv';rows=np.loadtxt(path,delimiter=',')
 tree_vertices,_=mesh_arrays(ROOT/'Assets/Turku/Meshes/Tree_LOD0.asset')
 crown_radius=np.linalg.norm(tree_vertices[:,[0,2]],axis=1).max()
 remove=np.array([track.distance(Point(r[0],r[2]))<2.75+max(.6,r[3]*crown_radius) for r in rows])
 removed=rows[remove];old=P.old_record.get('trees_removed_from_skating_route',[])
 P.report['trees_removed_from_skating_route']=old+removed.tolist()
 if not len(removed):return
 original=path.read_text();backup=ROOT/'Tools/Resources/trees-before-park-clearance.csv';backup.parent.mkdir(exist_ok=True)
 if not backup.exists():backup.write_text(original)
 expected=OLD.get(str(path.relative_to(ROOT)))
 if expected and hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise RuntimeError('Tree CSV has manual edits; refusing to overwrite it.')
 write(path.relative_to(ROOT),'# x,y,z,scale,rotation_degrees\n'+''.join(','.join(f'{v:.3f}' for v in r)+'\n' for r in rows[~remove]))
 from scipy.spatial import cKDTree
 tree=cKDTree(removed[:,[0,2]])
 for p in (ROOT/'Assets/Turku/Meshes').glob('TreeTrunks_*.asset'):
  v,idx=mesh_arrays(p);distance,_=tree.query(v[:,[0,2]])
  keep=~np.any(distance[idx]<.7,axis=1)
  if keep.all():continue
  if not keep.any():raise RuntimeError('An entire trunk batch was removed; needs explicit scene removal: '+str(p))
  m=Mesh();m.vertices=v.tolist();m.indices=idx[keep].reshape(-1).tolist();m.save(str(p.relative_to(ROOT)),p.stem)
 print('Removed trees/colliders from skating route:',len(removed),flush=True)
