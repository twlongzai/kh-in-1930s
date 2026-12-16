"""Check both continuous palms, webbing and thumb opposition on the baked lift.

Run inside Blender with the packed scene open. Evaluate one quarter interval
at a time from the actual 144 absolute keys. No frame handlers are needed.
"""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
import freight
from handmesh import palm
from grasp import lift_topology,bind,nail_plates
from knuckles import creases

assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
freight._init()
xyz,donor,_,guides,rim=palm()
topology,added,across,weight=lift_topology()
assert len(added)==1757 and len(topology)==len(donor)+2*len(added)
assert not weight[rim].any() and not nail_plates()[added].any()
tips=[np.flatnonzero(np.linalg.norm(xyz-d[-1],axis=1)<.008) for d in guides]
assert len(tips)==5 and all(len(t)>1 for t in tips)
count=0
for sign,name in ((-1,'西向搬運工'),(1,'東向搬運工')):
    base=freight._body(0,sign,True)[0]
    assert len(base.hands)==2
    obj=bpy.context.scene.objects[name]
    mesh=obj.data
    assert len(mesh.vertices)==len(base.p)
    folds=np.empty((len(mesh.vertices),3),'f')
    mesh.attributes['FingerFold'].data.foreach_get('vector',folds.ravel())
    fields=np.empty(len(mesh.vertices),'f')
    mesh.attributes['NailPlate'].data.foreach_get('value',fields)
    for _,start,end in base.hands:
        plates=fields[start:end]
        # The refined dorsal edges must preserve the original twenty-edge
        # wrist and five nail beds. Interpolate the crease on both sides.
        assert end-start==len(xyz)+len(added)
        assert np.allclose(plates[:len(xyz)],nail_plates(),atol=1.e-6)
        assert not np.any(plates[len(xyz):])
        field=folds[start:end]
        assert np.allclose(field[:len(xyz)],creases(),atol=1.e-6)
        assert np.allclose(field[len(xyz):],field[added].mean(axis=1),atol=1.e-6)
        for ids,w,ax,lat,depth,stations in bind()[1]:
            dorsal=(depth<-.0025)&(ax>stations[-1]-.016)&(w>.8)
            assert np.sum(plates[ids[dorsal]]>.55)>=4
            assert np.max(plates[ids[(depth>.0)&(w>.82)]])<.01
    frames=mesh.shape_keys.key_blocks
    assert len(frames)==144 and not mesh.shape_keys.use_relative
    assert all(f.interpolation=='KEY_LINEAR' for f in frames)
    faces=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',faces.ravel())
    scratch=np.empty((len(mesh.vertices),3),'f')
    def read(frame):
        frame.data.foreach_get('co',scratch.ravel())
        return [scratch[start-5*56:stop].astype(float) for start,origin,stop in base.hands]
    sets=[]
    for start,origin,stop in base.hands:
        start-=5*56
        mask=(faces.min(axis=1)>=start)&(faces.max(axis=1)<stop)
        tri=faces[mask]-start
        assert len(tri)==len(topology)+len(rim)+56+10*56
        sets.append((tri.tolist(),origin-start))
    prev=read(frames[0])
    minarea=float('inf')
    smallest_tip=float('inf')
    for j,frame in enumerate(frames):
        posed=read(frame)
        for side,(a,b,(tri,offset)) in enumerate(zip(prev,posed,sets)):
            for alpha in ((.10,.5,.9,1.) if j else (1.,)):
                points=a+alpha*(b-a)
                f=freight.BEGIN+j-1+alpha
                tree=BVHTree.FromPolygons(points.tolist(),tri,all_triangles=True)
                for p,q in tree.overlap(tree):
                    if p>=q:
                        continue
                    assert set(tri[p])&set(tri[q]),(name,side,f,'self-intersection',p,q)
                # Check the entire wrist transition, including the six
                # posed sections leading to the hand's twenty-edge rim.
                band=points[:offset].reshape(6,56,3)
                chord=np.linalg.norm(np.diff(band,axis=0),axis=2)
                assert chord.min()>.001 and chord.max()<.023,(name,side,f,chord.min(),chord.max())
                corners=points[np.asarray(tri)]
                area=.5*np.linalg.norm(np.cross(corners[:,1]-corners[:,0],corners[:,2]-corners[:,0]),axis=1)
                minarea=min(minarea,area.min())
                assert np.isfinite(area).all() and area.min()>1.e-12,(name,side,f,'collapsed triangle')
                ends=np.stack([points[offset+idx].mean(axis=0) for idx in tips])
                distance=np.linalg.norm(ends[None,:,:]-ends[:,None,:],axis=2)
                smallest_tip=min(smallest_tip,np.min(distance[np.triu_indices(5,1)]))
                count+=1
        prev=posed
    print(name,'minimum triangle mm²',round(minarea*1.e6,6),
          'minimum tip centre clearance mm',round(smallest_tip*1000.,3),flush=True)
    assert smallest_tip>.009,(name,smallest_tip)
assert count==2292
print('PASS',count,'baked palm samples, five distinct tips, no self-intersection')
