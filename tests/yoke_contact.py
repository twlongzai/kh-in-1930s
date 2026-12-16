"""Confirm pole fit throughout the cycle, with the surfaces as packed."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
import performers,grasp
scene=bpy.context.scene
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
records=performers.parts_data()
finger_ids=[ids[(w>.70)&(s>.015)] for ids,w,s,*_ in grasp.bind()[1]]
def probe(obj,groups,actions):
    m=obj.data
    triangles=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',triangles.ravel())
    parts=[]
    for start,end in groups:
        mask=(triangles.min(1)>=start)&(triangles.max(1)<end)
        assert mask.sum()>600,(obj.name,start,end,mask.sum())
        parts.append((slice(start,end),(triangles[mask]-start).tolist()))
    scratch=np.empty((len(m.vertices),3),'f')
    def read(k):
        k.data.foreach_get('co',scratch.ravel())
        return [scratch[active].copy() for active,_ in parts]
    keys=m.shape_keys.key_blocks
    # Relative street keys close the walking loop. The quay actor starts
    # on "Gait 00" and ends on "Gait 12". The initial Rest is a bind pose.
    if actions:
        assert len(keys)==29 and keys[-1].name=='Step 28'
    else:
        assert len(keys)==14 and keys[1].name=='Gait 00' and keys[-1].name=='Gait 12'
    previous=read(keys[-1] if actions else keys[1])
    largest=np.zeros(5)
    count=0
    first=1 if actions else 2
    for j,key in enumerate(list(keys)[first:],first):
        now=read(key)
        for alpha in (.10,.50,.90,1.):
            posed=[a*(1.-alpha)+b*alpha for a,b in zip(previous,now)]
            pole,arm=[BVHTree.FromPolygons(v.tolist(),t,all_triangles=True)
                      for v,(_,t) in zip(posed,parts)]
            assert not pole.overlap(arm),(obj.name,j,alpha,'bamboo collision',pole.overlap(arm)[:2])
            tri=parts[1][1]
            for a,b in arm.overlap(arm):
                if a<b:
                    assert set(tri[a])&set(tri[b]),(obj.name,j,alpha,'elbow or fingers',a,b)
            # The pads are position samples on each distinct ray. Their
            # actual clearance is bounded above by the nearest sample.
            for k,ids in enumerate(finger_ids):
                gap=min(pole.find_nearest(Vector(v))[3] for v in posed[1][ids])
                largest[k]=max(largest[k],gap)
            count+=1
        previous=now
    print(obj.name,count,'samples, largest finger distances (mm)',(largest*1000).round(3),flush=True)
    assert max(largest)<.004
    return count

total=0
if '--dock' not in sys.argv:
    carried=[]
    for key,data in records.items():
        if not data['carrier']:
            continue
        obj=next(o for o in scene.objects if o.get('actor_id')==int(key))
        assert obj.data.shape_keys.use_relative
        layout=data
        regs=layout['regions']+[['end',layout['tris']]]
        tri=np.empty(len(obj.data.loops),'i')
        obj.data.loops.foreach_get('vertex_index',tri)
        ids={tag:np.unique(tri[3*a:3*b]) for (tag,a),(_,b) in zip(regs,regs[1:])}
        start=int(ids['cargo'][0])
        arm=ids['hand1']
        assert not len(ids['fore1'])
        total+=probe(obj,[(start,start+16*35),(arm[0],arm[-1]+1)],True)
        carried.append(key)
    assert len(carried)==5 and total==560
if '--street' not in sys.argv:
    obj=next(o for o in scene.objects if o.get('group_index')==235)
    assert not obj.data.shape_keys.use_relative
    total+=probe(obj,[obj['pole_vertices'],obj['pole_arm']],False)
    # The porter's flexed forearm must stay outside the turned cloth,
    # including the reverse stitching under the visible fold.
    m=obj.data
    faces=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',faces.ravel())
    co=np.empty((len(m.vertices),3),'f')
    blocks=[]
    for key in ('pole_arm','pole_cuff'):
        a,b=obj[key]
        tri=faces[(faces.min(1)>=a)&(faces.max(1)<b)]-a
        assert len(tri)>8000,(key,len(tri))
        blocks.append((slice(a,b),tri.tolist()))
    for key in m.shape_keys.key_blocks:
        key.data.foreach_get('co',co.ravel())
        arm,cuff=[BVHTree.FromPolygons(co[r].tolist(),t,all_triangles=True) for r,t in blocks]
        assert not arm.overlap(cuff),(obj.name,key.name,'arm through folded cuff')
    print('PASS dock porter sleeve clearance at all',len(m.shape_keys.key_blocks),'keys')
if '--street' not in sys.argv and '--dock' not in sys.argv:
    assert total==608
print('PASS',total,'pole and arm samples')
