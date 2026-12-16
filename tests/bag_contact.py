"""Measure the five digits at the handle and check clearance around a swaying bag."""
from pathlib import Path
import bpy
import sys
import numpy as np
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
import performers,grasp
from street_cloth import topology
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
data=performers.parts_data()
actors={str(o['actor_id']):o for o in bpy.context.scene.objects if 'actor_id' in o}
pads=[ids[(w>.69)&(s>.025)] for ids,w,s,*_ in grasp.bind()[1]]
assert len(pads)==5 and min(map(len,pads))>5

def crop(faces):
    vertices,remap=np.unique(faces,return_inverse=True)
    triangles=remap.reshape(-1,3).tolist()
    def build(xyz):
        return BVHTree.FromPolygons(xyz[vertices].tolist(),triangles,all_triangles=True)
    return build

total=count=0
worst=np.zeros(5)
for n,d in data.items():
    if not d['bag']:
        continue
    count+=1
    mesh=actors[n].data
    tri=np.empty((len(mesh.polygons),3),'i')
    mesh.loops.foreach_get('vertex_index',tri.ravel())
    cuts=d['regions']+[['end',len(tri)]]
    pieces={name:tri[a:b] for (name,a),(_,b) in zip(cuts,cuts[1:])}
    body=crop(np.vstack([pieces[key] for key in ('body','thigh1','shin1') if key in pieces]))
    bag=crop(pieces['bag'])
    hand=crop(pieces['hand1'])
    digits=np.unique(pieces['hand1'])[:len(grasp.palm()[0])]
    grip=crop(pieces['bag'][-len(topology(10,32,True,True)):])
    poses=[]
    for key in mesh.shape_keys.key_blocks[1:]:
        co=np.empty((len(mesh.vertices),3),'f')
        key.data.foreach_get('co',co.ravel())
        poses.append(co)
    peak=np.zeros(5)
    for j,current in enumerate(poses):
        for t in (.25,.50,.75,1.):
            xyz=poses[j-1]*(1.-t)+current*t
            case=bag(xyz)
            assert not case.overlap(body(xyz)),(n,j,t,'legs or coat')
            assert not hand(xyz).overlap(case),(n,j,t,'handle or fasteners')
            roll=grip(xyz)
            for k,ids in enumerate(pads):
                gap=min(roll.find_nearest(p)[3] for p in xyz[digits[ids]])
                peak[k]=max(peak[k],gap)
            total+=1
    print(n,d['role'],4*len(poses),'samples, five digit gaps mm',(peak*1000).round(3),flush=True)
    worst=np.maximum(peak,worst)
    assert peak.max()<.003,(n,d['role'],peak)
assert count==20 and total>=960
print('PASS',total,'poses for',count,'bags, largest sampled fingertip gap mm',round(1000*max(worst),4))
