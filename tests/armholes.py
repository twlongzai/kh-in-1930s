"""Verify the sewn shoulder joins and detect intersections with the chest."""
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
sys.path.insert(0,str(root/'src'))
import freight

freight._init()
checked=0
for sign, name in ((-1,'西向搬運工'),(1,'東向搬運工')):
    source=freight._body(0,sign,True)[0]
    mesh=bpy.context.scene.objects[name].data
    assert len(mesh.vertices)==len(source.p)
    keys=mesh.shape_keys.key_blocks
    assert len(keys)==144 and len(source.seam_checks)==2
    owner=np.zeros(len(mesh.vertices),'i')
    for _,base,n,rows in source.panels:
        area={(68,58):1,(44,58):2,(80,52):3}.get((n,rows),0)
        owner[base:base+n*rows]=area
    polygons=[list(poly.vertices) for poly in mesh.polygons
              if len(poly.vertices)==4 and owner[poly.vertices[0]]]
    groups=np.array([[owner[i] for i in cell] for cell in polygons])
    assert groups.min()>0
    skin=[face for face,keep in zip(polygons,groups.max(1)<3) if keep]
    edges=Counter((v,w) for face in skin for v,w in zip(face,face[1:]+face[:1]))
    assert max(edges.values())==1
    # Two waist/neck boundaries, and the two edges inside the returned cuffs.
    assert sum((b,a) not in edges for a,b in edges)==2*68+2*44
    for rim,begin in source.seam_checks:
        assert len(rim)==44
        for a,b in zip(rim,np.roll(rim,-1)):
            assert edges[a,b]==edges[b,a]==1
        assert edges[rim[0],begin+44] or edges[begin+44,rim[0]]
    indices,local=np.unique(np.asarray(polygons,dtype='i').reshape(-1),return_inverse=True)
    cells=local.reshape(-1,4).tolist()
    shared=[set(quad) for quad in cells]
    group=groups.max(1)
    raw=np.empty((len(mesh.vertices),3),'f')
    previous=None
    for frame,key in enumerate(keys,985):
        key.data.foreach_get('co',raw.ravel())
        current=raw[indices]
        for fraction in ((.25,.5,.75,1.) if previous is not None else (1.,)):
            xyz=current if fraction==1. else previous*(1.-fraction)+current*fraction
            tree=BVHTree.FromPolygons(xyz.tolist(),cells)
            for i,j in tree.overlap(tree):
                if i>=j or not shared[i].isdisjoint(shared[j]):
                    continue
                # The roll intentionally meets the lower sleeve. cuffs.py
                # checks that interface including the hidden return edges.
                if max(group[i],group[j])==3 and min(group[i],group[j])>1:
                    continue
                raise AssertionError((name,frame,fraction,polygons[i],polygons[j]))
            checked+=2
        previous=current
    print(name, 'both shoulders', 573, 'samples',flush=True)
assert checked==2292
print('PASS', checked, 'sewn shoulder poses including three inter-key samples')
