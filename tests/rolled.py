"""Test the arm that supports the carrying pole inside its rolled shirt sleeve."""
from collections import Counter
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
sys.path.insert(0,str(root/'src'))
import performers as P
from grasp import palm


def subset(faces):
    indices,reindex=np.unique(faces,return_inverse=True)
    local=reindex.reshape(-1,3).tolist()
    return lambda points:BVHTree.FromPolygons(points[indices].tolist(),local,all_triangles=True)


def check_fold(parts,mesh,start):
    """One continuous sleeve and a closed arm below the holding palm."""
    upper,cuff=parts['arm1'],parts['cuff1']
    count=len(np.intersect1d(upper,parts['seam1']))
    assert count==94 and len(np.intersect1d(upper,cuff))==count
    assert not len(parts['fore1'])
    # The fold reuses the last course of the upper sleeve, including
    # the texture coordinates on both sides of the angular UV cut.
    n=2*count
    assert np.array_equal(upper[-n+1::2,2:0:-1],cuff[:n:2,:2])
    uv=np.empty((len(mesh.loops)//3,3,2),'f')
    mesh.uv_layers.active.uv.foreach_get('vector',uv.ravel())
    assert np.array_equal(uv[start-n+1:start:2,2:0:-1],uv[start:start+n:2,:2])
    # Only the shoulder and the edge of the hidden lining may be open.
    for piece,open_edges in ((np.vstack((upper,cuff)),2*count),(parts['hand1'],0)):
        edges=Counter((a,b) for row in piece.tolist() for a,b in zip(row,(*row[1:],row[0])))
        assert max(edges.values())==1
        assert sum((b,a) not in edges for a,b in edges)==open_edges
        if not open_edges:
            assert len(np.unique(piece))-len(edges)//2+len(piece)==2
    # Each wrist edge has a triangle from the palm and one from the arm.
    hand=parts['hand1']-parts['hand1'].min()
    points,_,_,_,wrist=palm()
    join=hand[np.isin(hand,wrist).sum(1)==2]
    assert len(join)==2*len(wrist) and (join.max(1)>=len(points)).sum()==len(wrist)


def check_grip(pattern,arm,xyz):
    """The fitted hand can change shape away from the pole and wrist."""
    from grasp import bind,pole_frame,yoke_skin
    data=pattern.d
    hold=data['arm1']
    origin=P.street_cloth.yoke_origin(data)
    direction=(0.,-1.,0.)
    template=yoke_skin(hold['shoulder'],hold['elbow'],origin,direction,pattern.seed,rolled=True)[0]
    raw,_,_,_,wrist=palm()
    # Register the unchanged carpal ring in actor space. The support
    # pads at the bamboo should match the common fitted grip exactly.
    fitted=template[:len(raw)]
    held=xyz[arm.min():arm.min()+len(raw)].astype(float)
    a=fitted-fitted[wrist].mean(axis=0)
    b=held-held[wrist].mean(axis=0)
    u,_,v=np.linalg.svd(a[wrist].T@b[wrist])
    assert np.linalg.det(u@v)>0.
    offset=np.linalg.norm(a@u@v-b,axis=1)
    up,_,side=pole_frame(direction)
    section=(fitted-origin)@np.array((up,side)).T
    gap=np.linalg.norm(np.maximum(np.abs(section)-[.0116,.0284],0.),axis=1)
    pads=gap<.0055
    assert pads.sum()>500 and max(offset[pads].max(),offset[wrist].max())<3.e-6
    assert offset.max()<.0045
    for digit,(ids,w,s,_,d,joints) in enumerate(bind()[1][1:],1):
        back=ids[(w>.7)&(d<-.003)&(s>.001)&(s<joints[2]+.001)]
        assert np.median(offset[back])>.00015,('flat knuckles',digit)
    # The narrow triangles between adjacent fingers must stay open.
    a,b,c=xyz[arm].transpose(1,0,2)
    normal=np.cross(b-a,c-a)
    size=np.linalg.norm(normal,axis=1)
    assert size.min()>1.e-9
    normal/=size[:,None]
    edges=np.stack((arm,np.roll(arm,-1,axis=1)),axis=2).reshape(-1,2)
    key=edges.min(1).astype('int64')*len(xyz)+edges.max(1)
    order=np.argsort(key)
    assert np.array_equal(key[order[::2]],key[order[1::2]])
    pair=(order//3).reshape(-1,2)
    first,second=normal[pair].transpose(1,0,2)
    assert (first*second).sum(1).min()>np.cos(np.radians(135.)), 'folded back into hand'


def inspect(obj,actor,data):
    pattern=P.street_cloth.Pattern(actor,data,None)
    entry=pattern.make()
    faces=np.empty(len(obj.data.loops),'i')
    obj.data.loops.foreach_get('vertex_index',faces)
    faces=faces.reshape(-1,3)
    starts=entry['regions']+[['end',len(faces)]]
    parts={key:faces[start:end] for (key,start),(_,end) in zip(starts,starts[1:])}
    arm=parts['hand1']
    fabric=np.vstack([parts[k] for k in ('seam1','arm1','cuff1')])
    assert len(arm)>6000 and len(fabric)>5000
    if actor==72:
        check_fold(parts,obj.data,dict(starts)['cuff1'])
        cells=list(map(set,fabric.tolist()))
    # Only triangles near the sleeve can intersect. The entire bent elbow,
    # hand and cuff lining are retained, including the double fold.
    hand=subset(arm)
    sleeve=subset(fabric)
    keys=obj.data.shape_keys.key_blocks[1:]
    assert len(keys)==28
    def points(k):
        a=np.empty((len(k.data),3),'f')
        k.data.foreach_get('co',a.ravel())
        return a
    if actor==72:
        check_grip(pattern,arm,points(obj.data.shape_keys.key_blocks[0]))
    previous=points(keys[-1])
    samples=0
    for j,key in enumerate(keys):
        now=points(key)
        for fraction in (.25,.5,.75,1.):
            q=previous*(1.-fraction)+now*fraction
            cloth=sleeve(q)
            overlap=hand(q).overlap(cloth)
            assert not overlap,(actor,j,fraction,'skin through the rolled sleeve',overlap[:4])
            if actor==72:
                for a,b in cloth.overlap(cloth):
                    if a<b:
                        assert not cells[a].isdisjoint(cells[b]),(actor,j,fraction,'crossed fold',a,b)
            samples+=1
        previous=now
    return samples


data=P.cast()
actors={o.get('actor_id',o.get('dock_id')):o for o in bpy.context.scene.objects
        if 'actor_id' in o or 'dock_id' in o}
ids=sorted(i for i in actors if data[str(i)]['carrier'])
assert ids==[66,72,84,85,145,227,243,251]
total=0
for i in ids:
    total+=inspect(actors[i],i,data[str(i)])
    print('Clear',i,total,'poses',flush=True)
print('PASS',len(ids),'carriers,',total,'poses including three intermediate positions per sample')
