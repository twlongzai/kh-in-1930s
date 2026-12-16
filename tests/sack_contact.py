"""Check the packed foreground cloth. Run under Blender with scripts disabled.

The build stores two top and two underside triangles per cloth cell, in
tier order. The diagnostic checks actual positions, not the generator.
"""
from itertools import combinations
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from loaded_freight import GROUND,N,M,TIERS

obj=bpy.context.scene.objects['米糖麻袋與豆餅・候運']
mesh=obj.data
points=np.empty((len(mesh.vertices),3),'f')
mesh.vertices.foreach_get('co',points.ravel())
transform=np.asarray(obj.matrix_world)
points=points@transform[:3,:3].T+transform[:3,3]
tri=np.empty(len(mesh.loops),'i')
mesh.loops.foreach_get('vertex_index',tri.ravel())
attrs=np.empty(len(mesh.polygons),'i')
mesh.polygons.foreach_get('material_index',attrs.ravel())
index=mesh.materials.find('粗麻・縫袋')
assert index>=0
cloth=tri.reshape(-1,3)[attrs==index]
assert len(cloth)==4*N*M*13
cloth=cloth.reshape(-1,N*M,4,3)


def tree(t):
    ids,rev=np.unique(t.ravel(),return_inverse=True)
    faces=rev.reshape(-1,3).tolist()
    return BVHTree.FromPolygons(points[ids].tolist(),faces,all_triangles=True)


def manifold(t,layer,j):
    # Each directed edge appears once, with the reverse on the next face.
    cells=t.reshape(-1,3)
    a,b=cells.ravel().astype(np.int64),np.roll(cells,1,axis=1).ravel().astype(np.int64)
    f=np.sort(a*len(points)+b)
    r=np.sort(b*len(points)+a)
    assert np.array_equal(f,r) and np.all(f[1:]>f[:-1]),('open or duplicate cloth',layer,j)
    face=points[cells]
    normals=np.cross(face[:,1]-face[:,0],face[:,2]-face[:,0])[:,2].reshape(-1,4)
    assert normals[:,:2].min()>0 and normals[:,2:].max()<0,('folded cell',layer,j)


start=0
contacts=[]
for layer,tier in enumerate(TIERS):
    group=cloth[start:start+len(tier)]
    trees=[tree(t) for t in group]
    for a,b in combinations(range(len(group)),2):
        assert not trees[a].overlap(trees[b]),('sacks intersect on same tier',layer,a,b)
    for j,t in enumerate(group):
        manifold(t,layer,j)
        # Evaluate the sagged underside vertices against the actual upper
        # triangles. Allow 0.5 mm for the thickness of the coarse fibres.
        coords=points[np.unique(t[:,2:,:])]
        if not layer:
            gaps=coords[:,2]-GROUND
        else:
            gaps=[]
            for x,y,z in coords:
                hit=support.ray_cast((x,y,1.1),(0.,0.,-1.),1.3)[0]
                gaps.append(z-(hit.z if hit is not None else GROUND))
            gaps=np.asarray(gaps)
        ratio=float(np.mean(gaps<.002))
        assert gaps.min()>-.0005 and ratio>.20,('underside clearance',layer,j,gaps.min(),ratio)
        contacts.append(ratio)
    support=tree(group[:,:,:2,:])
    start+=len(tier)
assert start==13
print('PASS',start,'closed sacks in',len(TIERS),'tiers.',round(min(contacts)*100,1),
      'per cent or more underside vertices within 2 mm of support.')
