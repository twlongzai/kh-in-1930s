"""Check the actual sleeve-cap stitches through the walk and standing poses."""
from collections import Counter
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
sys.path.insert(0,str(root/'src'))
import performers
data=performers.parts_data()
actors={str(o['actor_id']):o for o in bpy.context.scene.objects if 'actor_id' in o}
total=joins=0
for key,d in data.items():
    if not d['manual'] and d['role'] not in performers.street_cloth.SUITS and d['role'] not in ('lady','merchant','student','police'):
        continue
    mesh=actors[key].data
    triangles=np.empty((len(mesh.polygons),3),'i')
    mesh.loops.foreach_get('vertex_index',triangles.ravel())
    regions=d['regions']+[['end',len(triangles)]]
    pieces={name:triangles[a:b] for (name,a),(_,b) in zip(regions,regions[1:])}
    coords=np.empty((len(mesh.vertices),3),'f')
    for side in ('-1','1'):
        joins+=1
        patch=pieces['seam'+side]
        boundary=np.unique(patch)
        ring=len(patch)//32
        assert 2*ring*16==len(patch) and 17*ring==len(boundary)
        surroundings=[]
        for name in ['body','arm'+side]:
            edges=pieces[name]
            common=edges[np.isin(edges,boundary).any(axis=1)]
            assert len(np.intersect1d(common,boundary))==ring
            surroundings.append(common)
        ids,index=np.unique(np.vstack([*surroundings,patch]),return_inverse=True)
        cells=index.reshape(-1,3).tolist()
        # Both the side seam and every interior stitch must face the opposite
        # way on the neighbouring triangle, including the underarm return.
        directed=Counter((a,b) for tri in cells for a,b in zip(tri,(*tri[1:],tri[0])))
        for tri in cells[-len(patch):]:
            for a,b in zip(tri,(*tri[1:],tri[0])):
                assert directed[a,b]==directed[b,a]==1,(key,side,a,b)
        arrays=[]
        for pose in mesh.shape_keys.key_blocks[1:]:
            pose.data.foreach_get('co',coords.ravel())
            arrays.append(coords[ids].copy())
        for j,t in enumerate(arrays):
            for u in (.25,.5,.75,1.):
                trial=arrays[j-1]*(1.-u)+u*t
                tree=BVHTree.FromPolygons(trial.tolist(),cells,all_triangles=True)
                for a,b in tree.overlap(tree):
                    if a<b:
                        assert set(cells[a]).intersection(cells[b]),(key,side,j,u,a,b)
                total+=1
    print(key,d['role'],2*len(arrays)*4,'sleeve poses',flush=True)
assert joins==2*sum(v['manual'] or v['role'] in (performers.street_cloth.SUITS|{'lady','merchant','student','police'}) for v in data.values()) and total>=2880,(joins,total)
print('PASS',joins,'sleeve caps,',total,'poses including both underarms')
