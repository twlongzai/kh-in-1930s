"""Verify the packed branches and trunks clear the tiled roof surfaces."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy
import numpy as np
import sys

def surface(ob,label):
    indices=[i for i,material in enumerate(ob.data.materials) if label in material.name]
    if not indices:
        return None
    mesh=ob.data
    pts=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',pts.ravel())
    tris=mesh.loop_triangles
    panels=np.empty((len(tris),3),'i')
    materials=np.empty(len(tris),'i')
    tris.foreach_get('material_index',materials)
    tris.foreach_get('vertices',panels.ravel())
    subset=panels[np.isin(materials,indices)]
    frame=np.array(ob.matrix_world)
    world=pts@frame[:3,:3].T+frame[:3,3]
    return world[subset]

def index(xyz):
    poly=np.arange(xyz.size//3).reshape(-1,3).tolist()
    return BVHTree.FromPolygons(xyz.reshape(-1,3).tolist(),poly,all_triangles=True)

def runs():
    planted=0
    roofs=[]
    trees=[]
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.hide_render:continue
        if ob.get('source_name') in ('椰樹','行道樹','近郊行道樹','郊外・果林') or ob.name.startswith('後院・榕樹'):
            points=surface(ob,'03  Wood')
            assert points is not None and len(points)>0,ob.name
            trees.append((ob,points))
            if ob.name.startswith('後院・榕樹'):
                # Verify against the ground of each original tree, not a
                # guessed depth at its lowest vertex or its mesh centroid.
                plane=ob.matrix_world.translation.z+ob['planting_plane']*ob.scale.z
                assert -.027<plane<-.023,(ob.name,plane)
                z=points[:,:,2]
                assert z.min()<plane and (z>0).any(),(ob.name,z.min())
                assert ((z.min(1)<0)&(z.max(1)>0)).sum()>=5,ob.name
                planted+=1
        elif 'group_index' in ob:
            facets=surface(ob,'04  Roof')
            if facets is not None and len(facets):
                roofs.append((ob,facets))
    assert planted==34,planted
    print('CHECKED',planted,'garden root crowns at the local ground plane')
    assert len(roofs)>=219 and len(trees)>=193,(len(roofs),len(trees))
    all_roofs=np.concatenate([pts for _,pts in roofs])
    names=np.repeat([o.name for o,_ in roofs],[len(pts) for _,pts in roofs])
    obstacle=index(all_roofs)
    collisions=[]
    for ob,trunk in trees:
        hits=index(trunk).overlap(obstacle)
        if hits:
            other=sorted(set(names[j] for i,j in hits))
            collisions.append((ob.name,other,len(hits)))
            bottom=trunk.reshape(-1,3)
            base=bottom[bottom[:,2]<bottom[:,2].min()+.22].mean(axis=0)
            print('HIT',ob.name,ob.get('group_index',''),base[:2].round(2),','.join(other),len(hits),flush=True)
    print('CHECKED',len(trees),'trees',len(roofs),'roof groups',len(all_roofs),'roof faces',len(collisions),'conflicts')
    assert not collisions,collisions[:6]
    print('PASS trunks and branches clear of roof panels')
runs()
