"""Validate the folded fingers, book covers and sleeves in every carrying pose."""
from pathlib import Path
import sys
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
sys.path.insert(0,str(root/'src'))
import performers as P
from ledger import held
from handmesh import palm
from grasp import bind


def subset(tri):
    idx,mapping=np.unique(tri,return_inverse=True)
    faces=mapping.reshape(-1,3).tolist()
    return lambda q:BVHTree.FromPolygons(q[idx].tolist(),faces,all_triangles=True)


data=P.cast()
actors={o.get('actor_id',o.get('dock_id')):o for o in bpy.context.scene.objects
        if 'actor_id' in o or 'dock_id' in o}
expected=[74,78,138,148,167,171,231,247]
assert sorted(i for i in actors if held(data[str(i)]))==expected
total=0
largest=np.zeros(5)
palm_faces=len(palm()[1])
for i in expected:
    d=data[str(i)]
    pattern=P.street_cloth.Pattern(i,d,None).make()
    obj=actors[i]
    mesh=obj.data
    faces=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',faces)
    faces=faces.reshape(-1,3)
    regs=pattern['regions']+[['end',len(faces)]]
    parts={k:faces[a:b] for (k,a),(_,b) in zip(regs,regs[1:])}
    group=parts['hand-1']
    skin=group[:palm_faces]
    book=group[palm_faces:]
    assert len(book)>120 and book.min()>skin.max()
    fingers=subset(skin)
    covers=subset(book)
    near=np.vstack([x for k,x in parts.items() if k!='hand-1' and k!='head'])
    pads=[skin.min()+idx[(w>.80)&(s>.022)] for idx,w,s,*_ in bind()[1]]
    keys=mesh.shape_keys.key_blocks[1:]
    sample_count=0
    def positions(key):
        q=np.empty((len(mesh.vertices),3),'f')
        key.data.foreach_get('co',q.ravel())
        return q
    prev=positions(keys[-1])
    for j,k in enumerate(keys):
        curr=positions(k)
        for fraction in (.25,.5,.75,1.):
            q=prev*(1.-fraction)+curr*fraction
            hand=fingers(q)
            case=covers(q)
            assert not hand.overlap(case),(i,j,fraction,'paper intersects fingers')
            local=q[book.reshape(-1)]
            lo=local.min(0)-.002
            hi=local.max(0)+.002
            # Bound each triangle before testing the garment surfaces.
            here=q[near]
            seen=(here.max(1)>=lo).all(1)&(here.min(1)<=hi).all(1)
            if seen.any():
                assert not case.overlap(subset(near[seen])(q)),(i,j,fraction,'garment')
            for a,b in hand.overlap(hand):
                if a<b:
                    assert set(skin[a])&set(skin[b]),(i,j,fraction,a,b)
            gaps=np.array([min(case.find_nearest(Vector(v))[3] for v in q[p]) for p in pads])
            assert gaps[:4].max()<.002 and gaps[4]<.009,(i,j,fraction,'pads',gaps)
            largest=np.maximum(largest,gaps)
            sample_count+=1
        prev=curr
    print(i,d['role'],sample_count,'poses',flush=True)
    total+=sample_count
print('PASS',len(expected),'ledger grips,',total,'poses. Max gaps by digit in mm',np.round(largest*1000,3))
