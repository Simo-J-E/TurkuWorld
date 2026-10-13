"""Clear both instanced trees and saved trunks from rebuilt open structures."""
from facade_tools import *
from unity_serialization import OLD
from scipy.spatial import cKDTree

def clear_landmark_trees(P):
 path=DATA/'trees.csv';rows=np.loadtxt(path,delimiter=',')
 areas=[shape(P.report['station']['cutting'])]
 areas.extend(shape(f['footprint']) for f in P.report['fuel_stations'])
 area=unary_union(areas)
 tree_vertices,_=mesh_arrays(ROOT/'Assets/Turku/Meshes/Tree_LOD0.asset')
 radius=np.linalg.norm(tree_vertices[:,[0,2]],axis=1).max()
 remove=np.array([area.distance(Point(r[0],r[2]))<max(.8,r[3]*radius) for r in rows])
 removed=rows[remove]
 P.report['trees_removed_from_landmarks']=P.old_record.get('trees_removed_from_landmarks',[])+removed.tolist()
 if not len(removed):return
 expected=OLD.get(str(path.relative_to(ROOT)))
 if expected and hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise RuntimeError('Tree CSV has manual edits; refusing to overwrite.')
 tree=cKDTree(removed[:,[0,2]]);changes=[]
 for p in (ROOT/'Assets/Turku/Meshes').glob('TreeTrunks_*.asset'):
  v,idx=mesh_arrays(p);distance,_=tree.query(v[:,[0,2]]);keep=~np.any(distance[idx]<.7,axis=1)
  if keep.all():continue
  expected=OLD.get(str(p.relative_to(ROOT)))
  if expected and hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise RuntimeError('Trunk collision has manual edits: '+str(p))
  if not keep.any():raise RuntimeError('Whole collision chunk would disappear; explicit scene change required: '+str(p))
  m=Mesh();m.vertices=v.tolist();m.indices=idx[keep].reshape(-1).tolist();changes.append((p,m))
 backup=ROOT/'Tools/Resources/trees-before-landmark-clearance.csv'
 if not backup.exists():backup.write_bytes(path.read_bytes())
 write(path.relative_to(ROOT),'# x,y,z,scale,rotation_degrees\n'+''.join(','.join(f'{v:.3f}' for v in r)+'\n' for r in rows[~remove]))
 for p,m in changes:m.save(str(p.relative_to(ROOT)),p.stem)
 print('Cleared landmark trees and trunk colliders:',len(removed),flush=True)
