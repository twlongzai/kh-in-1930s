"""Integer-frame camera lines to the load, grip ends and both sets of feet."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

s=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
crate=s.objects['榫板貨箱・雙耳鐵把']
lifters=[s.objects[n] for n in ('東向搬運工','西向搬運工')]
def tree(o):
    obj=o.evaluated_get(dg)
    mesh=obj.data
    return BVHTree.FromPolygons([obj.matrix_world@v.co for v in mesh.vertices],
                                 [tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)
floor=tree(s.objects['卸貨墊木'])
blockers=[tree(o) for o in s.objects if o.get('source_name')=='碼頭・貨棧 0' or o.name=='米糖麻袋與豆餅・候運' or o.get('group_index')==257]
assert len(blockers)==3
total=0
for f in range(985,1129):
    s.frame_set(f)
    eye=s.camera.matrix_world.translation
    points=[crate.matrix_world@Vector(p) for p in ((0,0,.22),(-.605,0,.332),(.605,0,.332))]
    for obj in lifters:
        assert not floor.overlap(tree(obj)),('foot on skid',f,obj.name)
        ev=obj.evaluated_get(dg)
        xyz=np.empty((len(ev.data.vertices),3),'f')
        ev.data.vertices.foreach_get('co',xyz.ravel())
        m=np.asarray(ev.matrix_world)
        xyz=xyz@m[:3,:3].T+m[:3,3]
        low=xyz[xyz[:,2]<.17]
        for h in (-1,1):
            pts=low[(low[:,1]+60)*h>0]
            assert len(pts)
            points.append(Vector(pts.mean(axis=0)))
    for p in points:
        x,y,z=world_to_camera_view(s,s.camera,p)
        assert .01<x<.99 and .01<y<.99 and z>0,(f,x,y,z)
        for index,ob in enumerate(blockers):
            ray=p-eye
            assert ob.ray_cast(eye,ray.normalized(),ray.length-.02)[0] is None,('intervening object',f,index,p)
        total+=1
print('PASS: 144 frames, no skid collisions,',total,'screen and sightline samples against quay cargo and cart.')
