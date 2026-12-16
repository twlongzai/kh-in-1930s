"""Closed skin and five separate toe pads on all baked steps and in-betweens."""
from collections import Counter
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
import footmesh
import freight

assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
freight._init()
tips=footmesh.sole()[-1]
assert len(tips)==5 and all(len(t)>1 for t in tips)
count=0
for sign,name in ((-1,'西向搬運工'),(1,'東向搬運工')):
    source=freight._body(0,sign,True)[0]
    mesh=bpy.context.scene.objects[name].data
    assert len(source.feet)==2 and len(mesh.vertices)==len(source.p)
    keys=mesh.shape_keys
    assert not keys.use_relative and len(keys.key_blocks)==144
    assert all(k.interpolation=='KEY_LINEAR' for k in keys.key_blocks)
    xyz=np.empty((len(mesh.vertices),3),'f')
    faces=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',faces.ravel())
    parts=[]
    for start,end,rings in source.feet:
        selected=faces[(faces.min(1)>=start)&(faces.max(1)<end)]-start
        triangles=selected.tolist()
        edges=Counter((u,v) for row in triangles for u,v in zip(row,(*row[1:],row[0])))
        assert all(edges[u,v]==edges[v,u]==1 for u,v in edges)
        assert end-start-len(edges)//2+len(triangles)==2
        assert np.array_equal(np.unique(selected),np.arange(end-start))
        parts.append((slice(start,end),triangles))
    closest=1.
    for j,k in enumerate(keys.key_blocks):
        k.data.foreach_get('co',xyz.ravel())
        current=[xyz[s].astype(float) for s,_ in parts]
        if not j:
            previous=current
        for side,(a,b,(_,tri)) in enumerate(zip(previous,current,parts)):
            for u in ((.10,.50,.90,1.) if j else (1.,)):
                points=a+u*(b-a)
                time=freight.BEGIN+j-1+u
                tree=BVHTree.FromPolygons(points.tolist(),tri,all_triangles=True)
                for p,q in tree.overlap(tree):
                    if p<q:
                        assert set(tri[p])&set(tri[q]),(name,side,time,'skin crossing',p,q)
                pads=np.stack([points[ids].mean(0) for ids in tips])
                closest=min(closest,np.linalg.norm(np.diff(pads,axis=0),axis=1).min())
                count+=1
        previous=current
    assert closest>.007,(name,'toe tips',closest)
    print(name,'minimum toe centre distance (mm)',round(closest*1000,3),flush=True)
assert count==2292
print('PASS',count,'packed foot surfaces, continuous toe webs and closed ankles')
