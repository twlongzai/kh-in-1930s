"""Nominal geometry checks of contact on the packed action, including optional exposure samples."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import freight
s=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
crate=s.objects['榫板貨箱・雙耳鐵把']


def inspect_grips(mesh):
    xyz=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',xyz.ravel())
    corners=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',corners)
    uv=np.empty((len(corners),2),'f')
    mesh.uv_layers['Quay rest UV'].data.foreach_get('uv',uv.ravel())
    assert len(corners)==3*len(mesh.polygons)
    uv=uv.reshape(-1,3,2)
    points=xyz[corners].reshape(-1,3,3)
    x,y,z=points.transpose(2,0,1)
    slots=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',slots)
    timber=mesh.materials.find('抬箱・磨舊杉板')
    assert timber>=0
    for end in (-1,1):
        for hand in (-1,1):
            grip=(slots==timber) & ((x*end).min(axis=1)>.58) & ((y*hand).min(axis=1)>.08)
            side=grip & (np.ptp(y,axis=1)>1e-6)
            span=side & (np.ptp(y,axis=1)>.15)
            # The straight load surface and the board's grain run along Y.
            radius=np.hypot(x[span]-end*.605,z[span]-freight.GRIP)
            assert span.any() and np.allclose(radius,.017,rtol=0.,atol=2e-7)
            assert np.allclose(np.ptp(uv[span,:,0],axis=1),.161*1.17,atol=2e-7)
            assert np.ptp(uv[side,:,1],axis=1).max()<.0031
            # A single cut surface at either end, with no raised growth rings.
            planes=points[grip & ~side,0,1]*hand
            assert np.allclose(np.unique(planes),[.089,.2853],atol=2e-7)
            for cut,radius in ((.089,.012),(.2853,.011)):
                a,b,c=points[grip & ~side & np.isclose(y[:,0]*hand,cut)].transpose(1,0,2)
                projected=np.cross(b-a,c-a)[:,1]*hand
                assert (projected<0.).all() if cut<.1 else (projected>0.).all()
                assert abs(abs(projected.sum())/2-np.pi*radius**2)<.000003
    print('PASS 4 wooden grips, continuous shafts and eight flush ends')


inspect_grips(crate.data)
porter=next(o for o in s.objects if o.get('group_index')==235)
anim=porter.animation_data
channels=anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
curves=[fc for fc in channels if fc.data_path=='location']
assert len(curves)==3 and all(k.interpolation=='LINEAR' for fc in curves for k in fc.keyframe_points)
def bvh(o):
    ev=o.evaluated_get(dg)
    me=ev.data
    xyz=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',xyz.ravel())
    m=np.asarray(ev.matrix_world)
    tri=np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',tri.ravel())
    return BVHTree.FromPolygons((xyz@m[:3,:3].T+m[:3,3]).tolist(),tri.tolist(),all_triangles=True)

root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
subframes='--subframes' in sys.argv
act=crate.animation_data
track=act.action.layers[0].strips[0].channelbag(act.action_slot).fcurves
paths=[fc for fc in track if fc.data_path=='location']
assert len(paths)==3 and all(len(fc.keyframe_points)==144 and all(
    k.interpolation=='LINEAR' for k in fc.keyframe_points) for fc in paths)
floor=bvh(s.objects['卸貨墊木'])
piles=bvh(s.objects['米糖麻袋與豆餅・候運'])
largest=0
worst=None
times=[f+t for f in range(985,1128) for t in (.10,.50,.90)] if subframes else range(985,1129)
for f in times:
    s.frame_set(int(f),subframe=f-int(f))
    case=bvh(crate)
    shoulder=bvh(porter)
    assert not shoulder.overlap(piles), ('suspended load against pile',f)
    for side,n in [(-1,'東向搬運工'),(1,'西向搬運工')]:
        walker=s.objects[n]
        man=bvh(walker)
        assert len(walker.data.shape_keys.key_blocks)==144
        assert not man.overlap(shoulder),(n,'porter',f)
        assert not man.overlap(floor),(n,'skid',f)
        assert not man.overlap(case),(n,'crate',f)
        if 1007<=f<=1112:
            for hand in (-1,1):
                # Distance from axis to the nearest hand surface across the middle
                # 60 mm of the wooden cylinder. This is a proximity test only.
                dist=min(man.find_nearest(crate.matrix_world@Vector((side*.605,hand*y,freight.GRIP)))[3]
                         for y in (.158,.173,.188,.203,.218))
                gap=dist-.017
                if gap>largest:
                    largest=gap
                    worst=(n,f,hand)
print('Largest sampled clearance, m',largest,worst)
assert largest<.006, (largest,worst)
print('PASS',len(times),'subframes' if subframes else 'integer frames',
      'porter, piles, case and skids,',4*sum(1007<=f<=1112 for f in times),'grip proximity samples.')
