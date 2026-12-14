"""Read-only audit of the packed animated scene, no build or render.

From project root run
  env OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 nice -n 17 /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec -t 1 outputs/Takao-1930.blend --python-exit-code 1 -P tests/gait_final.py >logs/gait-final.log 2>&1
This check reads the active scene directly and requires no render cache or GPU.
"""
from collections import Counter, defaultdict
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

scene=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
first,last=scene.frame_start,scene.frame_end
fps=scene.render.fps / scene.render.fps_base
assert (first,last,fps)==(1,1440,24)
frames=np.arange(first,last+1)
n=len(frames)
loaded=Path(bpy.data.filepath)
print("Packing audit",loaded.name,"bytes",loaded.stat().st_size,"Blender",bpy.app.version_string)
print("CPU inspection only. Render visibility and evaluated modifiers. Integer frames",first,"through",last)
print("Excludes gravel, fallen foliage and ground-level surface triangles below 8 mm.")
print("Flat-foot measurement excludes toe roll, heel strike and swing; Z is relative to datum.")
actors={int(o["actor_id"]):o for o in scene.objects if 'actor_id' in o}
walk={i for i,o in actors.items() if o.get('motion')=='Walk'}
assert len(actors)==51 and len(walk)==34

def coordinates(verts):
    a=np.empty((len(verts),3),'f')
    verts.foreach_get('co',a.ravel())
    return a

def triangles(m):
    a=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',a.ravel())
    return a

def channels(data):
    ad=data.animation_data
    assert not ad.drivers and len(ad.action.layers)==1
    ch=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    assert all(k.interpolation=='LINEAR' for fc in ch for k in fc.keyframe_points)
    return ch

def samples(fc):
    return np.fromiter(map(fc.evaluate,range(first,last+1)),dtype=float,count=n)

def make_bvh(verts,faces):
    return BVHTree.FromPolygons(verts.tolist(),faces.tolist(),all_triangles=True)

class Performer:
    def __init__(self,i,o):
        self.i=i
        assert not o.hide_render and not o.parent and not o.constraints
        face,=o.children
        assert 'MakeHuman' in face.get('base','') and not face.hide_render
        assert np.allclose(face.matrix_basis,np.eye(4)) and np.allclose(face.matrix_parent_inverse,np.eye(4))
        sk=o.data.shape_keys
        make=face.data.shape_keys
        for target in (sk,make):
            assert target.use_relative and all(k.relative_key==target.reference_key for k in target.key_blocks)
            assert target.animation_data.action==sk.animation_data.action
            assert target.animation_data.action_slot==sk.animation_data.action_slot
            assert list(target.key_blocks.keys())==list(sk.key_blocks.keys())
        keycurves={f.data_path:f for f in channels(sk)}
        w=np.column_stack([samples(keycurves[k.path_from_id('value')]) for k in sk.key_blocks[1:]])
        assert abs(1.-w.sum(axis=1)).max()<.001 and w.min()>-.0001
        self.w=np.column_stack([1-w.sum(axis=1),w])
        self.loc=np.tile(np.array(o.location,dtype=float),(n,1))
        if i in walk:
            for fc in channels(o):
                assert fc.data_path=='location'
                self.loc[:,fc.array_index]=samples(fc)
        # Use evaluated mask topology and append the attached, animated HM08
        # portrait. Validate that retained vertices follow Blender's mask order.
        mod,=o.modifiers
        assert mod.type=='MASK' and mod.invert_vertex_group and mod.show_render
        group=o.vertex_groups[mod.vertex_group].index
        keep=np.array([not any(g.group==group and g.weight>mod.threshold for g in v.groups) for v in o.data.vertices])
        body=o.evaluated_get(dg).data
        head=face.evaluated_get(dg).data
        assert keep.sum()==len(body.vertices)
        self.faces=np.vstack((triangles(body),triangles(head)+len(body.vertices)))
        xyz=np.stack([np.vstack([coordinates(a.data)[keep],coordinates(b.data)])
                      for a,b in zip(sk.key_blocks,make.key_blocks)])
        assert np.isfinite(xyz).all()
        self.err=np.max(abs(np.einsum('i,ijk->jk',self.w[scene.frame_current-first],xyz)-
                            np.vstack([coordinates(body.vertices),coordinates(head.vertices)])))
        assert self.err<.00002,(i,self.err)
        self.xyz=xyz@np.asarray(o.matrix_world,dtype='f')[:3,:3].T
        # Conservative world-space bounds for each frame, including tiny negative
        # residual weights from floating-point interpolation at the Basis key.
        mini=self.xyz.min(axis=1);maxi=self.xyz.max(axis=1)
        self.lo=self.loc+self.w.clip(min=0)@mini+self.w.clip(max=0)@maxi-.00002
        self.hi=self.loc+self.w.clip(min=0)@maxi+self.w.clip(max=0)@mini+.00002
        if i in walk:self.check_walk(o)

    def check_walk(self,o):
        start,end=int(o['first_frame']),int(o['last_frame'])
        active=(frames>=start)&(frames<=end)
        dp=np.diff(self.loc[active],axis=0)
        speed=np.linalg.norm(dp,axis=1)*fps
        assert speed.min()>.5 and speed.max()<1.6 and np.ptp(speed)<.0015
        direction=dp.mean(axis=0)
        lateral=np.cross((0,0,1),direction);lateral/=np.linalg.norm(lateral)
        # Find the two sole patches from the packed mesh only. Their transverse
        # separation does not depend on step phase.
        sole=self.xyz[1:,:,2].min(axis=0)<.012
        q=self.xyz[:,sole]
        cross=q[1]@lateral
        sides=cross>(cross.max()+cross.min())*.5
        assert sides.any() and not sides.all()
        phase=self.w[:,1:]@np.exp(2j*np.pi*np.arange(self.w.shape[1]-1)/(self.w.shape[1]-1))
        turns=np.unwrap(np.angle(phase[active]))/(2*np.pi)
        period=(end-start)/(turns[-1]-turns[0])
        assert abs(period*speed.mean()/fps-o['stride_metres'])<.00025
        slip=[];high=[];floor=[];contacts=0
        for right in (True,False):
            step=(np.angle(phase)/(2*np.pi)+(0 if right else .5))%1.
            flat=(step>.145)&(step<.38)&active
            plant=flat[1:]&flat[:-1]
            assert plant.sum()>10
            contacts+=plant.sum()
            solepts=q[:,sides==right]
            centre=self.w@solepts.mean(axis=1)+self.loc
            slip.append(np.linalg.norm(np.diff(centre,axis=0)[plant],axis=1).max())
            low=(self.w@solepts[:,:,2]).min(axis=1)+self.loc[:,2]
            floor.append(low[active])
            high.append(low[active].max())
        assert min(high)>.05
        self.height=abs(np.minimum(*floor)).max()
        self.slip=max(slip)
        self.active=int(active.sum())
        self.contacts=int(contacts)
        print(f"actor {self.i:3} {o.get('source_name'):<14} frames {start:3}-{end:3} "
              f"speed {speed.mean():5.3f} m/s  cycle {period:5.2f} frames  "
              f"flat slip {self.slip*1000:6.3f} mm/frame  support {self.height*1000:5.3f} mm")
        assert self.height<.004 and self.slip<.0002,(self.i,self.height,self.slip)

    def mesh(self,k):
        w=self.w[k]
        idx=np.flatnonzero(w)
        p=np.einsum('i,ijk->jk',w[idx],self.xyz[idx])+self.loc[k]
        return make_bvh(p,self.faces)

figures={i:Performer(i,o) for i,o in sorted(actors.items())}
movers=[figures[i] for i in sorted(walk)]
print(f"Bound actors {len(figures)} including {len(movers)} walkers, all 51 replacement heads included.")
print("Frame-one maximum evaluated geometry error %.4f mm"%(1000*max(x.err for x in figures.values())))
print(f"Walking frames summed across performers {sum(x.active for x in movers)}, "
      f"flat-foot intervals {sum(x.contacts for x in movers)}.")
print("Max flat-foot slip %.3f mm/frame, max support departure %.3f mm."%
      (1000*max(x.slip for x in movers),1000*max(x.height for x in movers)),flush=True)

def overlapping(x,lo,hi):
    return np.flatnonzero((x.lo<=hi).all(axis=1)&(x.hi>=lo).all(axis=1))
def unique_poses(ids,*participants):
    # Every frame has been bounded. Identical poses before/after entrances and
    # exits share a triangle test. Report full ranges if a pose fails.
    if len(ids)<2:return [(k,[k]) for k in ids]
    tags=np.column_stack([a[ids] for fig in participants for a in (fig.loc,fig.w)])
    result=defaultdict(list)
    for k,row in zip(ids,tags):result[row.tobytes()].append(k)
    return [(v[0],v) for v in result.values()]

collision=defaultdict(list)
counts=Counter()
for i,x in sorted(figures.items()):
    for j,y in sorted(figures.items()):
        if i>=j or not (i in walk or j in walk):continue
        counts['person pairs']+=1
        ids=overlapping(x,y.lo,y.hi)
        for k,matching in unique_poses(ids,x,y):
            counts['person BVH checks']+=1
            if x.mesh(k).overlap(y.mesh(k)):
                collision[i,str(j)].extend(frames[matching])

# Evaluate the packed meshes including bevels, storefront fittings and tree
# instances. Bounding boxes reject distant scenery before mesh expansion.
for obj in scene.objects:
    if obj.type!='MESH' or obj.hide_render or 'actor_id' in obj:continue
    if obj.parent and 'actor_id' in obj.parent:continue
    if obj.name.startswith('散石・風落葉'):continue
    name=obj.get('source_name',obj.name)
    if name.startswith('附屬・'):counts['new architectural attachments']+=1
    if name.startswith('後院・榕樹'):counts['new garden trees']+=1
    if name.startswith(('椰樹','行道樹')):counts['original trees']+=1
    if any(m.type=='BEVEL' and m.show_render for m in obj.modifiers):counts['bevelled objects']+=1
    counts['environment objects']+=1
    ob=obj.evaluated_get(dg)
    mat=np.asarray(ob.matrix_world)
    def world(p):return np.asarray(p)@mat[:3,:3].T+mat[:3,3]
    corners=world(ob.bound_box)
    low=corners.min(axis=0);high=corners.max(axis=0)
    if high[2]<.008:continue
    nearby=[(x,overlapping(x,low,high)) for x in movers]
    nearby=[(x,ix) for x,ix in nearby if len(ix)]
    if not nearby:continue
    assert not obj.animation_data,(obj.name,'unexpected animated object in the street corridor')
    assert all(m.show_viewport==m.show_render for m in obj.modifiers)
    counts['set meshes inside swept bounds']+=1
    vertices=world(coordinates(ob.data.vertices))
    polygons=triangles(ob.data)
    tri=vertices[polygons]
    mini=tri.min(axis=1)
    maxi=tri.max(axis=1)
    for x,ix in nearby:
        select=((maxi[:,2]>.008)&(maxi>=x.lo[ix].min(axis=0)).all(axis=1)&(mini<=x.hi[ix].max(axis=0)).all(axis=1))
        if not select.any():continue
        lo=mini[select];hi=maxi[select]
        selected=polygons[select]
        tree=None
        for k,matching in unique_poses(ix,x):
            if not ((hi>=x.lo[k]).all(axis=1)&(lo<=x.hi[k]).all(axis=1)).any():continue
            if tree is None:tree=make_bvh(vertices,selected)
            counts['set BVH checks']+=1
            if x.mesh(k).overlap(tree):
                collision[x.i,obj.name].extend(frames[matching])
for name,c in sorted(counts.items()):print(name,c)
assert counts['new garden trees']==34 and counts['new architectural attachments']>100
assert counts['bevelled objects'] and counts['person pairs']==len(walk)*(len(figures)-len(walk)) + len(walk)*(len(walk)-1)//2
for (i,j),ff in collision.items():
    print(f"INTERSECTION actor {i} versus {j}: {len(ff)} frames, first {min(ff)}, last {max(ff)}")
print("Intersecting pairs",len(collision))
assert not collision, "Intersections found"
print("PASS — packed 34 walkers against people, buildings, street fixtures and trees at integer frames.")
