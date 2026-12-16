"""Check the palms of empty hands during the complete step or standing cycle."""
from pathlib import Path
import sys
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

root=Path(__file__).resolve().parents[1]
assert root.joinpath('outputs/Takao-1930.blend').samefile(bpy.data.filepath)
sys.path.insert(0,str(root/'src'))
import performers as P
from handmesh import palm
from grasp import bind, dorsal_mesh, lift_field
from knuckles import creases
import ledger


def surface(tri):
    indices,simple=np.unique(tri,return_inverse=True)
    faces=simple.reshape(-1,3).tolist()
    def evaluate(points):
        return BVHTree.FromPolygons(points[indices].tolist(),faces,all_triangles=True)
    return indices,evaluate


def regions(i,d,mesh):
    if i in (172,173) or (d['y']<-50 and i not in P.quay_routes
                         and d['role'] not in ('clerk','merchant')):
        d=P.waiting_pose(d)
    if d['y'] < -50:
        d=dict(d,quay=True)
    info=P.street_cloth.Pattern(i,d,None).make()
    tri=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',tri)
    tri=tri.reshape(-1,3)
    assert info['tris']==len(tri),(i,'pattern differs from packed mesh')
    regs=info['regions']+[['end',len(tri)]]
    return {key:tri[a:b] for (key,a),(_,b) in zip(regs,regs[1:])}


def palm_faces(d):
    if d['role']=='clerk' and d['seed']==3474:
        return len(dorsal_mesh()[0])
    return len(palm()[1])


def empty_hands(d,parts):
    count=palm_faces(d)
    for side in ('-1','1'):
        # Contact checks for books, bags and poles live with the held object.
        if side=='-1' and ledger.held(d):continue
        if side=='1' and (d['bag'] or d['carrier']):continue
        palm_mesh=parts['hand'+side][:count]
        assert len(palm_mesh)==count
        indices,test=surface(palm_mesh)
        opposite='hand'+str(-int(side))
        nearby={k:surface(parts[k]) for k in ['body','thigh1','thigh-1','cargo','bag',opposite]
                if k in parts and len(parts[k])}
        yield side,indices,test,nearby,palm_mesh


def hand_length(side,rest,samples):
    """Follow the middle ray from the wrist through all three joints.

    A straight wrist-to-tip chord shortens when the finger curls. The
    sum along the joints can detect inherited forearm stretch even on
    the returning portion of the stride when the hand points away.
    """
    x,z,_=palm()[0].T
    wrist=np.flatnonzero((abs(x)<.032)&(abs(z)<.006))
    ids,w,s,_,_,stations=bind()[1][2]
    joints=[ids[(w>.49)&(abs(s-t)<.004)] for t in stations[:3]]
    tip=ids[(w>.42)&(s>stations[-1]-.006)]
    markers=[wrist,*joints,tip]
    def centers(points):
        return np.stack([points[k].mean(0) for k in markers])
    def span(p):
        return np.linalg.norm(np.diff(p,axis=-2),axis=-1).sum(axis=-1)
    template=span(centers(rest))
    knots=np.stack([centers(p) for p in samples])
    previous=np.roll(knots,1,axis=0)
    lengths=np.concatenate([span(knots+(previous-knots)*t) for t in (0.,.25,.5,.75)])
    print('Clerk wrist through middle finger mm',side,1000*template,
          1000*lengths.min(),1000*lengths.max())
    assert np.max(abs(lengths-template))<.006, (side,'hand follows forearm stretch')
    return lengths


def check(i,d,mesh):
    hands=list(empty_hands(d,regions(i,d,mesh)))
    if not hands:return 0,0
    def pose(key):
        q=np.empty((len(mesh.vertices),3),'f')
        key.data.foreach_get('co',q.ravel())
        return q
    keys=mesh.shape_keys.key_blocks[1:]
    assert len(keys) in (12,28)
    if i==141:
        # Pairwise distances remove hand and wrist rotation. A rigid group
        # of fingers would pass a check of the fingertips' world motion.
        tips=[ids[(w>.42)&(y>st[-1]-.006)] for ids,w,y,_,_,st in bind()[1]]
        assert len(keys)==28 and len(hands)==2 and len(tips)==5
        folds=np.empty((len(mesh.vertices),3),'f')
        mesh.attributes['FingerFold'].data.foreach_get('vector',folds.ravel())
        expected=lift_field(creases())
        assert len(expected)==4421
        rest=pose(mesh.shape_keys.key_blocks[0])
        lengths=[]
        for side,indices,*_ in hands:
            assert len(indices)==len(expected) and np.all(np.diff(indices)==1)
            assert np.allclose(folds[indices],expected,atol=1.e-6)
            samples=[pose(key)[indices] for key in keys]
            lengths.append(hand_length(side,rest[indices],samples))
            centers=np.array([[p[t].mean(axis=0) for t in tips] for p in samples])
            ds=np.linalg.norm(centers[:,None,:,:]-centers[:,:,None,:],axis=3)
            a,b=np.triu_indices(5,1)
            assert ds[:,a,b].min()>.015,(i,side,'tips converged')
            for u,v,amount in ((2,3,.0005),(1,4,.0005),(0,1,.001)):
                assert np.ptp(ds[:,u,v])>amount,(i,side,u,v,'rigid swing')
            print('PASS independent finger motion',i,side,len(samples),'poses')
        assert np.max(abs(lengths[0]-lengths[1]))<.009, 'left and right hand lengths diverged'
    previous=pose(keys[-1])
    checked=0
    for j,key in enumerate(keys):
        current=pose(key)
        for t in (.25,.5,.75,1.):
            q=previous*(1.-t)+current*t
            for side,indices,test,nearby,tri in hands:
                xyz=q[indices]
                lo,hi=xyz.min(0),xyz.max(0)
                tree=None
                # Sample both ends of the swing and the return of every
                # empty hand. Check all poses at the two closest passages.
                if i in (66,140,141) or (t==1. and j in (0,len(keys)//2,len(keys)-1)):
                    tree=test(q)
                    for a,b in tree.overlap(tree):
                        if a<b:
                            assert set(tri[a])&set(tri[b]),(i,side,j,t,"finger overlap",a,b)
                for name,(idx,other) in nearby.items():
                    surface_points=q[idx]
                    if np.any(surface_points.max(0)<lo) or np.any(hi<surface_points.min(0)):
                        continue
                    if tree is None:tree=test(q)
                    assert not tree.overlap(other(q)),(i,d['role'],side,j,t,name)
                checked+=1
        previous=current
    return len(hands),checked


data=P.cast()
actors={o.get('actor_id',o.get('dock_id')):o for o in bpy.context.scene.objects
        if 'actor_id' in o or 'dock_id' in o}
assert len(actors)==79
hands=poses=0
for i in sorted(actors):
    count,n=check(i,data[str(i)],actors[i].data)
    hands+=count
    poses+=n
    print(i,count,n,flush=True)
assert hands==122,hands
print('PASS',len(actors),'people,',hands,'empty hands,',poses,'positions including interpolation')


def open_cuffs(actor,info,mesh):
    """Check the lining against both moving wrists, including loaded hands."""
    parts=regions(actor,info,mesh)
    pairs=[]
    for side in ('-1','1'):
        sleeve=parts['fore'+side]
        hand=parts['hand'+side][:palm_faces(info)]
        # A doubled dress cuff has two open boundaries. A cap would
        # seal the visible wrist opening with a solid white disk.
        edges=np.sort(np.stack((sleeve,np.roll(sleeve,1,axis=1)),axis=-1).reshape(-1,2),axis=1)
        _,copies=np.unique(edges,axis=0,return_counts=True)
        assert copies.max()==2 and np.sum(copies==1) in (28,60),(actor,side)
        pairs.append((side,surface(sleeve)[1],surface(hand)[1]))
    def pose(key):
        v=np.empty((len(mesh.vertices),3),'f')
        key.data.foreach_get('co',v.ravel())
        return v
    keys=mesh.shape_keys.key_blocks[1:]
    prev=pose(keys[-1])
    for j,key in enumerate(keys):
        curr=pose(key)
        for t in (.25,.5,.75,1.):
            xyz=prev*(1.-t)+curr*t
            for side,cuff,wrist in pairs:
                assert not cuff(xyz).overlap(wrist(xyz)),(actor,side,j,t,'cuff lining')
        prev=curr
    return len(keys)*8


suits=[i for i in actors if data[str(i)]['role'] in P.street_cloth.SUITS]
samples=sum(open_cuffs(i,data[str(i)],actors[i].data) for i in suits)
assert len(suits)==20
print('PASS',2*len(suits),'open dress cuffs,',samples,'samples including held objects')
