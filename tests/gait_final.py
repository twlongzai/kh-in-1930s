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

import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from performer_bounds import (Performer, coordinates, triangles, make_bvh, overlapping,
                              unique_poses, samples, channels)

figures={i:Performer(i,o) for i,o in sorted(actors.items())}
movers=[figures[i] for i in sorted(walk)]
print(f"Bound actors {len(figures)} including {len(movers)} walkers, all 51 replacement heads included.")
print("Frame-one maximum evaluated geometry error %.4f mm"%(1000*max(x.err for x in figures.values())))
print(f"Walking frames summed across performers {sum(x.active for x in movers)}, "
      f"flat-foot intervals {sum(x.contacts for x in movers)}.")
print("Max flat-foot slip %.3f mm/frame, max support departure %.3f mm."%
      (1000*max(x.slip for x in movers),1000*max(x.height for x in movers)),flush=True)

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

# A clean BVH does not preclude an implausible near-miss. Measure space
# between conservative, moving world bounds for every walker/actor pair.
def horizontal_gap(x, y):
    separation = np.maximum(x.lo[:,:2]-y.hi[:,:2], y.lo[:,:2]-x.hi[:,:2])
    return np.linalg.norm(np.maximum(0.,separation),axis=1)

def check_crossings():
    # Body and animated face in the undistorted film gate, without blur.
    from mathutils import Quaternion
    from itertools import combinations
    min_gap = []
    for i,j in combinations(sorted(figures), 2):
        if i in walk or j in walk:
            gap = horizontal_gap(figures[i], figures[j])
            k = gap.argmin()
            min_gap.append((float(gap[k]), i, j, int(frames[k])))
    distance, i, j, at = min(min_gap)
    print(f"Walker/other bounds: {len(min_gap)} pairs, minimum XY gap "
          f"{distance:.3f} m, actors {i}/{j} at {at}")

    cam = scene.camera
    data = cam.data
    assert data.type=='PERSP' and data.sensor_fit=='HORIZONTAL' and not cam.parent
    assert cam.rotation_mode=='QUATERNION' and not cam.constraints
    assert data.shift_x==data.shift_y==0 and scene.render.pixel_aspect_x==scene.render.pixel_aspect_y
    width,height = scene.render.resolution_x,scene.render.resolution_y
    assert (width,height)==(3840,2160) and scene.render.resolution_percentage==100
    def track(target,name):
        lines = sorted((c for c in channels(target) if c.data_path==name),key=lambda c:c.array_index)
        return np.column_stack([samples(c) for c in lines])
    camera_pos=track(cam,'location')
    rotation=track(cam,'rotation_quaternion')
    focal=track(data,'lens')[:,0]*width/data.sensor_width
    pair=figures[140],figures[141]
    def bounds(fig,k,axes):
        active=np.flatnonzero(fig.w[k])
        world=np.einsum('i,ijk->jk',fig.w[k,active],fig.xyz[active])+fig.loc[k]
        view=(world-camera_pos[k])@axes
        assert np.all(-view[:,2]>data.clip_start)
        uv=np.array([width*.5,height*.5])-view[:,:2]*focal[k]/view[:,2:]
        assert (uv.min(axis=0)>0).all() and (uv.max(axis=0)<(width,height)).all()
        return uv[:,0].min(),uv[:,0].max()
    # Both the first visible frame and the last approach matter. The
    # actors' Y ordering must reverse before the cut, with no overlap.
    shot=np.flatnonzero((frames>=553)&(frames<=744))
    pixels=[]
    for k in shot:
        axes=np.asarray(Quaternion(rotation[k]).normalized().to_matrix())
        left,right=(bounds(fig,k,axes) for fig in pair)
        pixels.append(right[0]-left[1])
    world_gap=horizontal_gap(*pair)[shot]
    forward=pair[0].loc[shot,1]-pair[1].loc[shot,1]
    print("Pass 140/141: %d frames, min XY bounds %.3f m at %d, min screen gap %.1f px at %d, "
          "end relative Y %.3f m"%(len(shot),min(world_gap),frames[shot[world_gap.argmin()]],
                                  min(pixels),frames[shot[np.argmin(pixels)]],forward[-1]),flush=True)
    for f in (721,735,737,744):
        k=f-553
        print("    f%d XY gap %.3f m, screen gap %.1f px"%(f,world_gap[k],pixels[k]))
    # Pose-specific clearances for this scene, not a general traffic model.
    assert forward[0]<0 and forward[-1]>.25 and np.all(np.diff(forward)>0)
    assert min(world_gap)>.65 and min(pixels)>190
    assert distance>.40, (i,j,at,distance)

check_crossings()

print("PASS — packed 34 walkers against people, buildings, street fixtures and trees at integer frames.")
