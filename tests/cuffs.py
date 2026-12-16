"""Check the returned sleeve edges, textile intervals and topology on the baked take."""
import bpy
from collections import Counter
from pathlib import Path
import sys
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
sys.path.insert(0,str(root/'src'))
import freight
freight._init()
total=0
for sign,name in ((-1,'西向搬運工'),(1,'東向搬運工')):
    actor=freight._body(0,sign,True)[0]
    rolls=[item for item in actor.panels if item[2:]==(80,52)]
    mesh=bpy.context.scene.objects[name].data
    assert len(rolls)==2 and len(actor.p)==len(mesh.vertices)
    poly=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',poly.ravel())
    co=np.empty((len(mesh.vertices),3),'f')
    keys=mesh.shape_keys.key_blocks
    assert len(keys)==144
    assert len(actor.hands)==len(rolls)
    for (_,begin,n,rings),(_,palm,_) in zip(rolls,actor.hands):
        # The elbow and 5 carpal courses share one forearm surface.
        # Check actual triangles after reopening the production mesh.
        elbow=palm-60*56
        skin=poly[(poly.min(1)>=elbow)&(poly.max(1)<palm)]-elbow
        assert len(skin)==59*56*2+54,(name,elbow,len(skin))
        arm_cells=skin.tolist()
        end=begin+n*rings
        # The next turned edge shares a hidden line of stitching with
        # the previous upper-arm shell. Test the two baked surfaces.
        _,start,count,rows=next(x for x in reversed(actor.panels) if x[1]<begin)
        assert count==44 and rows==58
        stop=start+count*rows
        sleeve=poly[(np.min(poly,1)>=start)&(np.max(poly,1)<stop)]-start
        facets=sleeve.tolist()
        anchors=[]
        tri=poly[(np.min(poly,1)>=begin)&(np.max(poly,1)<end)]-begin
        assert len(tri)==2*n*rings
        edges=Counter((i,j) for t in tri.tolist() for i,j in zip(t,(*t[1:],t[0])))
        assert all(edges[j,i]==1 and count==1 for (i,j),count in edges.items())
        cells=tri.tolist()
        seams=actor.reverse_seams[begin]
        assert len(seams)==2
        bands=[]
        for at,h,w in seams:
            strip_end=at+h*w
            strip=poly[(np.min(poly,1)>=at)&(np.max(poly,1)<strip_end)]-at
            assert len(strip)==2*h*w-4
            bands.append((at,h,w,strip.tolist()))
        widths=[]
        worst_elbow=worst_outer=0.
        poses=[]
        for key in keys:
            key.data.foreach_get('co',co.ravel())
            poses.append(co[begin:end].copy())
            anchors.append(co[start:stop].copy())
        for j,p in enumerate(poses):
            keys[j].data.foreach_get('co',co.ravel())
            arm_pts=co[elbow:palm].copy()
            skin_tree=BVHTree.FromPolygons(arm_pts.tolist(),arm_cells,all_triangles=True)
            for a,b in skin_tree.overlap(skin_tree):
                if a<b:
                    assert set(arm_cells[a]) & set(arm_cells[b]),(name,j,'elbow fold',a,b)
            if j%4==0 or j==len(poses)-1:
                tree=BVHTree.FromPolygons(p.tolist(),cells,all_triangles=True)
                assert not tree.overlap(skin_tree),(name,j,'skin crossing rolled cuff')
                shirt=BVHTree.FromPolygons(anchors[j].tolist(),facets,all_triangles=True)
                # Each return follows the outer roll without bridging
                # a hollow or exposing the tucked ends on the underside.
                keys[j].data.foreach_get('co',co.ravel())
                for at,h,w,patch in bands:
                    vertices=co[at:at+h*w]
                    hem=BVHTree.FromPolygons(vertices.tolist(),patch,all_triangles=True)
                    hits=tree.overlap(hem)
                    assert hits and all((tri[x]//n).max()<=32 for x,_ in hits),(name,j,at)
                    for x,y in hem.overlap(hem):
                        if x<y:
                            assert set(patch[x])&set(patch[y]),(name,j,at,x,y)
                    centres=vertices.reshape(h,w,3).mean(axis=1)
                    gap=max(tree.find_nearest(Vector(v))[3] for v in centres)
                    assert gap<.001,(name,j,at,gap)
                stitches=tree.overlap(shirt)
                assert stitches,(name,begin,j,'detached fold')
                for a,b in stitches:
                    u,v=tri[a]//n,sleeve[b]//count
                    assert u.min()>=44 and u.max()<=48 and v.min()>=53,(name,begin,j,u,v)
                for a,b in tree.overlap(tree):
                    if a<b:
                        assert set(cells[a])&set(cells[b]),(name,begin,j,a,b)
            if not j:
                previous=arm_pts
            for u in ((.25,.50,.75,1.) if j else (1.,)):
                # In profile the compressed inner crease may turn faster
                # than the exposed dorsal edge. Check angular continuity
                # through all 44 intervals of the bend, including subframes.
                strip=((1.-u)*previous+u*arm_pts).astype(float).reshape(60,56,3)[1:46]
                delta=np.diff(strip,axis=0)
                spacing=np.linalg.norm(delta,axis=-1)
                assert spacing.min()>.00032 and spacing.max()<.0051,(name,j,u,spacing.min(),spacing.max())
                tangent=delta/spacing[:,:,None]
                turn=np.degrees(np.arccos(np.clip((tangent[1:]*tangent[:-1]).sum(axis=2),-1.,1.)))
                worst_elbow=max(worst_elbow,turn.max())
                worst_outer=max(worst_outer,turn[:,32:53].max())
                assert turn.max()<18. and turn[:,32:53].max()<8.,(name,j,u,turn.max(),turn[:,32:53].max())
                xyz=(1.-u)*poses[j-1]+u*p
                shell=xyz.reshape(rings,n,3)
                arm=anchors[j-1]*(1.-u)+anchors[j]*u
                direction=shell[32].mean(0)-shell[3].mean(0)
                direction/=np.linalg.norm(direction)
                seam=(arm[-count:]-shell[3].mean(0))@direction
                outer=(shell[32]-shell[3].mean(0))@direction
                assert np.min(seam)>.004 and np.max(seam)+.002<np.min(outer),(name,j,u)
                chord=shell[32]-shell[3]
                widths.append(np.linalg.norm(chord,axis=1))
                delta=np.diff(shell,axis=0)
                around=np.roll(shell,-1,axis=1)-shell
                area=np.linalg.norm(np.cross(delta,around[:-1]),axis=-1)
                assert area.min()>1.e-8 and area.max()<.00013,(name,begin,j,u,area.min(),area.max())
                total+=1
            previous=arm_pts
        print(name,begin,'elbow turn degrees, all and exposed',round(worst_elbow,2),round(worst_outer,2))
        widths=np.array(widths)
        print(name,begin,'sleeve span mm',(1000*widths.min()).round(2),(1000*widths.max()).round(2))
        assert widths.min()>.019 and widths.max()<.054
        # The outer hem should change shape as the elbow lifts.
        # Measure across the turn so rigid motion cannot satisfy this.
        outside=n//2 if begin==rolls[0][1] else 0
        cols=(outside+np.arange(-n//8,n//8+1))%n
        travel=np.ptp(widths[:,cols],axis=0).max()
        assert travel>.003,(name,begin,'fixed sleeve edge',travel)
        if sign==1 and begin==rolls[-1][1]:
            # The blue sleeve takes up cotton in front and releases it
            # behind the seam during both squats and the loaded stride.
            keys_at=np.array([985,1007,1052,1112])-freight.BEGIN
            spans=widths[4*keys_at]
            bias=spans[:,-4]-spans[:,4]
            assert np.all(bias[1:]-bias[0]>.004),(name,'roll bias',bias)
            # Compare local relief across the outer sleeve. Subtract the
            # neighbouring radii to exclude the natural taper of the arm.
            cloth=np.stack([anchors[k] for k in keys_at]).reshape(-1,rows,count,3)
            radial=np.linalg.norm(cloth-cloth.mean(axis=2,keepdims=True),axis=3)
            relief=radial[:,17:29]-.5*(radial[:,13:25]+radial[:,21:33])
            outer=relief[:,:,np.arange(-3,4)]
            change=np.max(np.abs(outer[1:]-outer[0]),axis=(1,2))
            assert np.all(change>.004),(name,'upper sleeve folds',change)
assert total==2292
print('PASS',total,'turned sleeve poses, four closed surfaces and 576 forearm poses')
