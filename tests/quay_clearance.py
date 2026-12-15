"""Check the lift against both stock rails and newly added fastenings, on full frames."""
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
s = bpy.context.scene
assert '碼頭鐵道・抬運' in bpy.data.collections
assert '臨港線・抬運' not in bpy.data.collections
rail = next(o for o in s.objects if o.get('source_name') == '碼頭・貨棧 0')
walkers = [s.objects[n] for n in ('東向搬運工','西向搬運工')]
dg = bpy.context.evaluated_depsgraph_get()
def surface(o):
    ob=o.evaluated_get(dg)
    mesh=ob.data
    xyz=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',xyz.ravel())
    m=np.asarray(ob.matrix_world)
    points=xyz@m[:3,:3].T + m[:3,3]
    tri=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    return points,tri
def tree(x,f):
    return BVHTree.FromPolygons(x.tolist(),f.tolist(),all_triangles=True)
verts,tri=surface(rail)
coords=verts[tri]
selected=tri[(coords[:,:,2].max(axis=1)<.025)&(np.abs(coords[:,:,1]+60).max(axis=1)<1.0)]
assert len(selected)>100
track=tree(verts,selected)
gap=2
for f in range(985,1129):
    s.frame_set(f)
    for walker in walkers:
        xyz,t=surface(walker)
        gap=min(gap,.5335-.068-np.abs(xyz[xyz[:,2]<.07,1]+60).max())
        assert not track.overlap(tree(xyz,t)), (walker.name,f)
print('Rail and sleeper zone triangles',len(selected),'min foot to inside edge of rail base',round(gap,4),'m')
print('PASS 144 integer frames x 2 lifters, no overlap with track geometry')
