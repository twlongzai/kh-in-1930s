"""Check the 28 additional quay cast members against each other and the wharf."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
sys.path[:0]=[str(root/'tests'),str(root/'src')]
from performer_bounds import Performer, coordinates, triangles, overlapping, unique_poses
from performers import quay_routes
scene=bpy.context.scene
actors={o['dock_id']:o for o in scene.objects if 'dock_id' in o}
assert set(actors)==set(range(226,255))-{235}
walkers={i for i,o in actors.items() if o['motion']=='Walk'}
assert walkers==set(quay_routes) and len(walkers)==13
figures={i:Performer(i,o,-.006) for i,o in sorted(actors.items())}
print('Reopened',len(figures),'quay figures. Ground -6 mm, active walking frames',
      sum(figures[i].active for i in walkers),flush=True)
collisions=defaultdict(list)
pairs=0
minimum=(1.e3,0,0,0)
for (i,x),(j,y) in combinations(figures.items(),2):
    pairs+=1
    vector=np.maximum(x.lo[:,:2]-y.hi[:,:2],y.lo[:,:2]-x.hi[:,:2])
    gap=np.linalg.norm(np.maximum(vector,0.),axis=1)
    minimum=min(minimum,(gap.min(),i,j,gap.argmin()+1))
    for k,group in unique_poses(overlapping(x,y.lo,y.hi),x,y):
        if x.mesh(k).overlap(y.mesh(k)):
            collisions[i,j].extend(frame+1 for frame in group)
print(pairs,'pairs, minimum gap',minimum,flush=True)
graph=bpy.context.evaluated_depsgraph_get()
seen=0
tests=0
for obj in scene.objects:
    if obj.type!='MESH' or obj.hide_render or 'dock_id' in obj:continue
    if obj.parent and 'dock_id' in obj.parent:continue
    if obj.name.startswith('散石・風落葉'):continue
    ob=obj.evaluated_get(graph)
    m=np.asarray(ob.matrix_world)
    def world(p):
        return np.asarray(p)@m[:3,:3].T+m[:3,3]
    box=world(ob.bound_box)
    low,high=box.min(axis=0),box.max(axis=0)
    if high[2]<.002 or high[1]<-64 or low[1]>-56:continue
    near=[(x,overlapping(x,low,high)) for x in figures.values()]
    near=[(x,idx) for x,idx in near if len(idx)]
    if not near:continue
    seen+=1
    assert not obj.animation_data,(obj.name,'moving lane needs a separate sweep')
    tri=world(coordinates(ob.data.vertices))[triangles(ob.data)]
    mini,maxi=tri.min(axis=1),tri.max(axis=1)
    for x,idx in near:
        use=(maxi[:,2]>.002)&(maxi>=x.lo[idx].min(axis=0)).all(axis=1)&(mini<=x.hi[idx].max(axis=0)).all(axis=1)
        if not use.any():continue
        lo,hi=mini[use],maxi[use]
        vertices=tri[use].reshape(-1,3)
        tree=BVHTree.FromPolygons(vertices.tolist(),np.arange(len(vertices)).reshape(-1,3).tolist(),all_triangles=True)
        for k,matching in unique_poses(idx,x):
            if not ((hi>=x.lo[k]).all(axis=1)&(lo<=x.hi[k]).all(axis=1)).any():continue
            tests+=1
            if x.mesh(k).overlap(tree):
                collisions[x.i,obj.name].extend(frame+1 for frame in matching)
                if len(collisions[x.i,obj.name])==1:
                    print('Intersection',x.i,obj.name,k+1,flush=True)
print('Static meshes in reach',seen,'triangle checks',tests,flush=True)
for key,frames in collisions.items():
    print(key,len(frames),'frames',min(frames),max(frames))
assert pairs==378 and minimum[0]>.35 and not collisions
print('PASS packed dock cast, planted feet and independent paths')
