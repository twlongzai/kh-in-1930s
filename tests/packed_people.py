"""Check the packed render source with auto-execution disabled. Does not render."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path

scene = bpy.context.scene
root = Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root / 'outputs/Takao-1930.blend')
dg = bpy.context.evaluated_depsgraph_get()
ids = {77, 142, 149, 169, 174}
actors = [o for o in scene.objects if o.get('actor_id') in ids]
assert len(actors) == 5
for o in actors:
    assert o.data.shape_keys.name.endswith('police')
    head = o.vertex_groups['Head'].index
    replaced = o.vertex_groups['Replaced skin'].index
    groups = [set(i.group for i in v.groups) for v in o.data.vertices]
    eye_count = 0
    visor = 0
    for p in o.data.polygons:
        if not o.data.materials[p.material_index].name.startswith('06 '):
            continue
        if not all(head in groups[i] for i in p.vertices):
            continue
        if .075 < p.center.z-o["chin"][2] < .14:
            assert all(replaced in groups[i] for i in p.vertices), o.name
            eye_count += 1
        else:
            assert all(replaced not in groups[i] for i in p.vertices), o.name
            visor += 1
    assert (eye_count, visor) == (384,76), (o.name, eye_count, visor)
    print(o.name,'hidden rim triangles',eye_count,'retained visor hardware triangles',visor)

def surfaces(o):
    obj=o.evaluated_get(dg)
    mesh=obj.data
    xyz=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',xyz.ravel())
    m=np.asarray(obj.matrix_world)
    points=xyz@m[:3,:3].T+m[:3,3]
    tris=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',tris.ravel())
    return points,tris

def bvh(xyz,faces):
    return BVHTree.FromPolygons(xyz.tolist(),faces.tolist(),all_triangles=True)

head=bpy.data.objects['西向搬運工・頭']
body=bpy.data.objects['西向搬運工']
face,=head.children
# The outer hat mesh is straw. Its upper binding is already checked on
# the authoring mesh. Exclude that narrow trim from these overlap tests.
h=head.evaluated_get(dg).data
indices=np.array([i for i,t in enumerate(h.loop_triangles) if h.materials[t.material_index].name.startswith('18 ')])
assert len(indices)>100
for f in range(985,1129):
    scene.frame_set(f)
    xyz,tri=surfaces(head)
    hat_tri=tri[indices]
    hat=bvh(xyz,hat_tri)
    for actor in (body,face):
        points,faces=surfaces(actor)
        if points[:,2].max()<xyz[hat_tri,2].min():continue
        intersections=hat.overlap(bvh(points,faces))
        assert not intersections,(actor.name,f,len(intersections))
print('No evaluated hat/body or hat/face intersections in frames 985-1128.')
print('PASS')
