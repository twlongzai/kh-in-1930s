"""Measured packed poses, per-frame bounds and contact checks shared by both locations."""
from collections import defaultdict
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
    def __init__(self,i,o,ground=0.):
        self.i=i
        self.ground=ground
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
        if o.get('motion')=='Walk':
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
        if o.get('motion')=='Walk':
            self.check_walk(o)
        elif 'dock_id' in o:
            # Check both support patches throughout the weight shift.
            floor=self.xyz[1:,:,2].min(axis=0)
            keep=floor<.009
            co=self.xyz[:,keep]
            patches=co[0,:,1]>np.median(co[0,:,1])
            for side in (patches,~patches):
                height=(self.w@co[:,side,2]).min(axis=1)+self.loc[:,2]
                assert np.max(np.abs(height-self.ground))<.001,(i,height.min(),height.max())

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
        period=(active.sum()-1)/(turns[-1]-turns[0])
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
        self.height=abs(np.minimum(*floor)-self.ground).max()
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
