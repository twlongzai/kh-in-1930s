"""Check each active actor against the street meshes, and the actual baked F-curves.

From project root run in an ephemeral Blender instance:
  blender -b --factory-startup outputs/Takao-1930.blend --python-exit-code 1 -P tests/gait.py

Reads Blender mesh data directly. No external scene caches, saves or renders.
Stance slip is measured on the flat-foot part of the stride, between rolling
off the heel and beginning to roll onto the toes. Distances are in metres.
"""
import bpy
import sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import performers as P

s=bpy.context.scene
s.frame_set(1)
actors={int(o['actor_id']):o for o in s.objects if 'actor_id' in o}
D=P.parts_data()
assert len(actors)==51 and len(P.routes)==34
# These walkers are seen beyond the wires before the cut to the hall.
for i in (145,146,147,148,175,176):
    assert actors[i]['first_frame']<553 and actors[i]['last_frame']>=864
fmax=984
frames=np.arange(fmax+1)
static={}
names={}
def aabb(p):
    return np.min(p,axis=0),np.max(p,axis=0)
def corners(m):
    r=np.empty(len(m.loops),dtype='i')
    m.loops.foreach_get('vertex_index',r)
    return r.reshape((-1,3))
for o in s.objects:
    if o.type!='MESH' or 'group_index' not in o:continue
    i=int(o['group_index'])
    name=names[i]=o.get('source_name',o.name)
    if name.startswith(('人物','岸線')):continue
    mat=np.asarray(o.matrix_world)
    lo,hi=aabb(np.asarray(o.bound_box)@mat[:3,:3].T+mat[:3,3])
    if hi[1]<-48 or lo[0]>100 or lo[2]>2.2 or hi[2]<.008:continue
    m=o.data
    xyz=np.empty(3*len(m.vertices),'f')
    m.vertices.foreach_get('co',xyz)
    tri=(xyz.reshape((-1,3))@mat[:3,:3].T+mat[:3,3])[corners(m)]
    tri=tri[tri[:,:,2].max(axis=1)>.008]
    if len(tri):static[i]=(tri,lo,hi,tri.min(axis=1),tri.max(axis=1))
ids=np.asarray(list(static))
lows=np.asarray([static[i][1] for i in ids])
highs=np.asarray([static[i][2] for i in ids])

def curves(block):
    ad=block.animation_data
    return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves

def evaluate(fc):
    return np.fromiter(map(fc.evaluate,range(fmax+1)),dtype=float)
prepared={}
slips=[];heights=[]
for i,o in actors.items():
    d=D[str(i)];m=o.data
    assert len(m.polygons)==d['tris']
    assert 'Head' in o.vertex_groups and len(o['chin'])==3
    keys=m.shape_keys
    blocks=keys.key_blocks[1:]
    xyz=np.empty((len(blocks),3*len(m.vertices)),dtype='f')
    weights=np.zeros((fmax+1,len(blocks)))
    fc={f.data_path:f for f in curves(keys)}
    for j,k in enumerate(blocks):
        k.data.foreach_get('co',xyz[j])
        weights[:,j]=evaluate(fc[k.path_from_id('value')])
    assert np.max(abs(weights.sum(axis=1)-1))<.001,i
    assert np.isfinite(xyz).all()
    xyz=xyz.reshape((len(blocks),-1,3))@np.asarray(o.matrix_world)[:3,:3].T
    loc=np.tile(o.location,(fmax+1,1))
    polys=corners(m)
    regs=d['regions']+[['end',len(polys)]]
    parts={k:np.unique(polys[a:b]) for (k,a),(_,b) in zip(regs,regs[1:])}
    if i in P.routes:
        _,_,_,_,speed,duration,start,end=P.routes[i]
        for f in curves(o):
            if f.data_path=='location':loc[:,f.array_index]=evaluate(f)
        delta=np.linalg.norm(np.diff(loc[start:end+1,:2],axis=0),axis=1)
        assert abs(delta-speed/24).max()<.00004,i
        feet=[]
        for side,lag in [('1',0.),('-1',.5)]:
            verts=xyz[:,parts['foot'+side]]
            phase=((frames-start)/duration+d['seed']*.637+lag)%1
            flat=(phase>.145)&(phase<.38)&(frames>=start)&(frames<=end)
            # The boot opening follows the shin as the tibia pivots.
            # Track every point on the outsole that comes within 12 mm
            # of the street during support, including heel and toe.
            contact=flat[:-1]&flat[1:]
            sole=(weights[flat]@verts[:,:,2]+loc[flat,2,None]).min(axis=0)<.012
            assert sole.sum()>=8,(i,side,int(sole.sum()))
            delta_w=np.diff(weights,axis=0)[contact]
            step=(delta_w@verts[:,sole].reshape((len(verts),-1))).reshape(len(delta_w),-1,3)
            step+=np.diff(loc,axis=0)[contact,None,:]
            slips.append(np.linalg.norm(step,axis=2).max())
            floor=(weights@verts[:,:,2]).min(axis=1)+loc[:,2]
            feet.append(floor)
        both=np.minimum(*feet)[start:end+1]
        heights.append(abs(both).max())
    prepared[i]=(xyz,weights,loc,polys.tolist())
print('Baked F-curves OK. Walkers:',len(P.routes),'idle:',len(actors)-len(P.routes),
      'max flat-foot slip/frame %.3f mm, support height abs maximum %.3f mm'%(1000*max(slips),1000*max(heights)),flush=True)
assert max(slips)<.0002 and max(heights)<.004, (max(slips),max(heights))
# Avoid scanning all the distant mountain triangles for every actor in
# every frame. A triangle can only overlap if its enclosing block does.
# Keep exact original triangle bounds for the second (narrower) test.
blocks={}
for j,(tri,_,_,mins,maxs) in static.items():
    starts=np.arange(0,len(tri),512)
    blocks[j]=(starts,np.minimum.reduceat(mins,starts,axis=0),
                      np.maximum.reduceat(maxs,starts,axis=0))

collision={}
def report(i,j,f,pairs):
    if pairs:collision.setdefault((i,j),[]).append((f,len(pairs)))
def mesh(p,polys):
    return BVHTree.FromPolygons(p.tolist(),polys,all_triangles=True)
for f in range(1,fmax+1):
    objects={};trees={}
    for i,(xyz,w,loc,polys) in prepared.items():
        start,end=((1,384) if i<=78 else (193,552) if i<=90 else (553,864) if i<150 else (865,984) if i<172 else (745,864))
        if not start<=f<=end:continue
        js=np.flatnonzero(w[f])
        pp=sum(xyz[j]*w[f,j] for j in js)+loc[f]
        low,high=aabb(pp)
        objects[i]=(pp,polys,low,high)
    for i,(p,polys,lo,hi) in objects.items():
        for j,(q,po,a,b) in objects.items():
            if j<=i or np.any(lo>b) or np.any(hi<a):continue
            if i not in trees:trees[i]=mesh(p,polys)
            if j not in trees:trees[j]=mesh(q,po)
            report(i,j,f,trees[i].overlap(trees[j]))
        for j in ids[(highs>=lo).all(axis=1)&(lows<=hi).all(axis=1)]:
            tri,_,_,mins,maxs=static[j]
            starts,lower,upper=blocks[j]
            candidates=starts[(upper>=lo).all(axis=1)&(lower<=hi).all(axis=1)]
            pieces=[]
            for offset in candidates:
                part=slice(offset,offset+512)
                idx=(maxs[part]>=lo).all(axis=1)&(mins[part]<=hi).all(axis=1)
                if idx.any():pieces.append(tri[part][idx])
            if not pieces:continue
            if i not in trees:trees[i]=mesh(p,polys)
            small=np.concatenate(pieces).reshape(-1,3)
            tree=mesh(small,np.arange(len(small)).reshape(-1,3).tolist())
            report(i,j,f,trees[i].overlap(tree))
for (a,b),detail in collision.items():
    print('Collision',a,names[a],b,names[b],len(detail),detail[0],detail[-1])
print('Frames checked:',fmax,'obstacles:',len(static),'intersecting pairs:',len(collision))
assert not collision
