"""Check the packed berth, hull footprints, shore clearance and travelling swell.

Run with Blender in background mode on outputs/Takao-1930.blend with
automatic scripts disabled. All distances below refer to this model.
"""
from itertools import combinations
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import swell
import hawser
import hull_lines
import wheelhouse
import vessel
import quay

scene=bpy.context.scene
scene.frame_set(1052)
graph=bpy.context.evaluated_depsgraph_get()
by={o['group_index']:o for o in scene.objects if o.get('group_index') is not None}
assert set(range(177,262)).issubset(by)
names=[by[i].get('source_name') for i in range(177,262)]
assert names[:17]==[f'碼頭・貨棧 {j}' for j in range(-8,9)]
assert names[29:32]==[f'繫泊貨輪 {j}' for j in range(3)]
assert names[32:44]==[f'小船 {j}' for j in range(12)]
assert names[44:49]==['錨地']*5


def points(obj):
    ev=obj.evaluated_get(graph)
    mesh=ev.data
    coords=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',coords.ravel())
    transform=np.asarray(ev.matrix_world)
    return coords@transform[:3,:3].T+transform[:3,3]


def mesh_data(i):
    obj=by[i]
    mesh=obj.evaluated_get(graph).data
    xyz=points(obj)
    tri=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    return xyz,tri


def bvh(p,t):
    return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)


def shed_attachments():
    """Inspect the actual scaled rafters and the two stays at each door."""
    from shed_sizes import SHED_SCALE
    count=leaders=0
    for i,scale in SHED_SCALE.items():
        idx=194+i
        ob=by[idx]
        # The shell pivots at its bounding-box centre, which can shift
        # as the shutters slide. The fittings use the door line datum.
        fittings=scene.objects['附屬・'+ob.get('source_name')]
        origin=np.array(fittings.location[:])
        coords,ids=mesh_data(idx)
        local=(coords-origin)/scale
        tri=local[ids]
        lo,hi=tri.min(1),tri.max(1)
        rafters=((hi[:,1]-lo[:,1]>6.87)&(hi[:,1]-lo[:,1]<7.)&
                 (lo[:,2]>7.93)&(lo[:,2]<8.23)&(hi[:,2]>9.52)&(hi[:,2]<9.73))
        assert rafters.sum()==80,('missing rafters',i,rafters.sum())
        top=tri[rafters].reshape(-1,3)
        gap=9.71-.221*abs(top[:,1]-7.)-top[:,2]
        assert min(gap)>.0026 and np.sum(abs(gap-.003)<.0002)==120,('roof clash',i,min(gap))
        hardware=(points(fittings)-origin)/scale
        for side in (-1.,1.):
            for x,y,z in ((12.746,-2.118,3.996),(12.932,-1.844,3.809),
                          (12.932,-.504,3.72),(12.932,-.249,3.613)):
                radii=np.linalg.norm(hardware-(side*x,y,z),axis=1)
                assert np.count_nonzero(abs(radii-.05)<.0001)>=18,('rain leader',i,side,z)
            leaders+=1
        wall=bvh(local,ids)
        for j in (-1.5,-.5,.5,1.5):
            for sign in (-1.,1.):
                x=j*6.425+sign*2.39
                for end in ((x,-1.845,4.32),(x,-.171,4.755)):
                    radii=np.linalg.norm(hardware-end,axis=1)
                    assert np.count_nonzero(abs(radii-.018)<.0001)>=9,('missing tie end',idx,end)
                # Probe the true shell below and behind both pivot plates.
                foot=wall.ray_cast((x,-1.845,4.32),(0.,0.,-1.),.15)[0]
                head=wall.ray_cast((x,-.171,4.755),(0.,1.,0.),.3)[0]
                assert foot and abs(foot.z-4.243)<.002 and head and head.y<.080,(idx,x,foot,head)
                count+=1
    print('PASS',count,'canopy ties, 80 rafters and',leaders,'swept rain leaders.')


def post_grain():
    """UV continuity at the cap, split, eased corners and the rear rebate."""
    for i in range(177,194):
        obj=by[i]
        mesh=obj.data
        slot=mesh.materials.find('護舷・整根木材')
        assert slot>=0
        material=np.empty(len(mesh.polygons),'i')
        mesh.polygons.foreach_get('material_index',material)
        mask=material==slot
        assert mask.sum()==550
        loops=np.empty(len(mesh.loops),'i')
        mesh.loops.foreach_get('vertex_index',loops)
        tex=np.empty((len(mesh.loops),2),'f')
        mesh.uv_layers.active.uv.foreach_get('vector',tex.ravel())
        uv=tex.reshape(-1,3,2)[mask].reshape(-1,2)
        points0=points(obj)[loops.reshape(-1,3)[mask].ravel()]
        for bay in np.unique(np.floor(points0[:,0]/5.)):
            pick=np.floor(points0[:,0]/5.)==bay
            xy=points0[pick,:2]
            assert len(xy)==330
            matrix=np.column_stack((xy-xy.mean(0),np.ones(len(xy))))
            m=np.linalg.lstsq(matrix,uv[pick],rcond=None)[0]
            assert np.min(np.diag(m[:2]))>.9
            assert np.max(abs(matrix@m-uv[pick]))<.00001,('wood seam',i,bay)
    print('PASS single grain field on cap and sides of all 85 rubbing posts.')


def mooring_bases():
    """Check upper post caps, cast flanges, crane bases and material wiring."""
    posts=feet=flanges=0
    for i in range(177,194):
        v,f=mesh_data(i)
        p=v-((i-185)*25.,-65.,0.)
        tri=p[f]
        keep=(abs(tri[:,:,1]+.149)<.00002).any(axis=1)&(tri[:,:,1].max(1)<-.079)&(tri[:,:,2].min(1)>-.01)
        cap=tri[keep]
        normals=np.cross(cap[:,1]-cap[:,0],cap[:,2]-cap[:,0])
        assert len(cap)==55 and min(normals[:,2])>.00005,('timber top',i,len(cap))
        posts+=5
        for side in (-1.,1.):
            pick=(abs(p[:,0]-6.25*side)<.356)&(abs(p[:,1]-.48)<.322)&(abs(p[:,2]+.009)<.0001)
            assert pick.sum()==16,('missing cast base',i,side,pick.sum())
            flanges+=1
        x0={178:0.,183:0.,186:12.5,191:0.}.get(i)
        if x0 is None:continue
        assert by[i].data.materials.find('岸吊・基腳與流痕')>=0
        for side in (-1.,1.):
            x=x0+side*1.23
            for y in (1.39,9.37):
                near=(abs(p[:,0]-x)<.45)&(abs(p[:,1]-y)<.435)
                assert (near&(abs(p[:,2]+.014)<.0001)).sum()==8,('foot above apron',i,x,y)
                assert (near&(abs(p[:,2]-.527)<.0001)).sum()==36,('anchor bolts',i,x,y)
                feet+=1
    for name in ('豆餅・纖維','抬箱・磨舊杉板','上屋・鋅板潮痕','岸吊・基腳與流痕'):
        out=bpy.data.materials[name].node_tree.nodes.get('Material Output')
        src=out.inputs['Surface'].links[0].from_node
        assert src.type=='GROUP' and 'Aerial perspective' in src.node_tree.name,('missing haze',name)
    print('PASS',posts,'rebated rubbing posts,',flanges,'cast bases and',feet,'crane shoes. Aerial wash connected.')


def hull_paint():
    """The saved ship material must read the same coordinates after reopening."""
    for i in range(3):
        obj=by[206+i]
        attribute=obj.data.attributes[hull_lines.ATTRIBUTE]
        assert attribute.domain=='POINT' and attribute.data_type=='FLOAT_VECTOR'
        values=np.empty((len(obj.data.vertices),3),'f')
        attribute.data.foreach_get('vector',values.ravel())
        want=hull_lines.surface_coordinates(i,points(obj))
        assert np.allclose(values,want,rtol=1e-5,atol=.0001),i
        finish=obj.data.attributes[vessel.FINISH]
        assert finish.domain=='POINT' and finish.data_type=='FLOAT_VECTOR'
        finish.data.foreach_get('vector',values.ravel())
        expected=vessel.berth_coordinates(i,points(obj))
        assert np.allclose(values,expected,rtol=1e-5,atol=.0001),i
        assert np.all(values[:,2]==.25*(i+1)) and values[:,0].min()<0.<values[:,0].max()
        assert obj.data.materials.find('貨輪・油漆鋼板與乾濕水線')>=0
        assert obj.data.materials.find('錨與錨鏈孔・鑄鐵')>=0
    for name in ('貨輪・油漆鋼板與乾濕水線','錨與錨鏈孔・鑄鐵'):
        nodes=bpy.data.materials[name].node_tree.nodes
        paint=nodes.get('Principled BSDF').inputs['Base Color']
        seen=set()
        todo=[link.from_node for link in paint.links]
        while todo:
            node=todo.pop()
            if node in seen:continue
            seen.add(node)
            todo.extend(link.from_node for socket in node.inputs for link in socket.links)
        active={n.attribute_name for n in seen if n.type=='ATTRIBUTE'}
        assert {hull_lines.ATTRIBUTE,vessel.FINISH}<=active,name
    print('PASS three separate hull paint coordinate sets and two linked materials.')


def shed_finishes():
    """Do not accept empty material slots or recycled town finishes."""
    def assigned(idx):
        data=by[idx].data
        slots=np.empty(len(data.polygons),'i')
        data.polygons.foreach_get('material_index',slots)
        return {data.materials[k].name for k in np.unique(slots)}
    glass='上屋・窗面煤塵'
    zinc='上屋・鋅板潮痕'
    for idx in range(194,206):
        names=assigned(idx)
        assert {zinc,'港棧・門扇與屋架'}<=names,('shed finish',idx,names)
        assert (glass in names)==(idx not in (195,200,204)),('side windows',idx,names)
        assert ('上屋・斜天窗' in names)==(idx not in (195,200,204,205)),('skylights',idx,names)
    for idx in (178,183,186,191):
        names=assigned(idx)
        assert {zinc,'岸吊・駕駛窗','岸吊・鐵架舊漆','岸吊・機房面漆','鐵車・磨耗與舊油'}<=names,(idx,names)
    print('PASS 11 transit sheds, 1 works and 4 cranes with per-part materials.')


def lattice():
    """Measure all four crane tracks and check the working opening."""
    wheels=0
    for idx,x,reach,trolley,hook in (
            (178,-175.,8.20,-4.81,6.18),(183,-50.,6.71,2.88,4.17),
            (186,37.5,6.31,-4.54,5.74),(191,150.,7.84,5.19,7.33)):
        p,faces=mesh_data(idx)
        local=p-np.array((x,-65.,0.))
        tri=local[faces]
        lo,hi=tri.min(1),tri.max(1)
        # The working opening below the flange is clear from the
        # trolley to each end stop, including the seaward pair of legs.
        inside=((hi[:,0]>-.87)&(lo[:,0]<.87)&(hi[:,1]>-reach+.35)&(lo[:,1]<8.11)&
                (hi[:,2]>2.97)&(lo[:,2]<9.16))
        assert inside.any() and np.max(abs(tri[inside,:,1]-trolley))<.76,('blocked hoist',idx)
        # Check the whole approach on the ladder side, including the
        # part under the long incline. Test a passage 600 mm wide up
        # to a height of 1.77 m, from the sill to the handrail.
        entry={178:.3454,183:3.6868,186:.4197,191:2.4622}[idx]
        door=((hi[:,0]>1.177)&(lo[:,0]<1.694)&(hi[:,1]>entry-.30)&(lo[:,1]<entry+.30)&
              (hi[:,2]>11.676)&(lo[:,2]<13.446))
        if door.any():
            # Long inclined struts extend far beyond the entrance.
            # Clip each face to the opening before deciding it blocks it.
            for face in tri[door]:
                poly=list(face)
                for axis,start,end in ((0,1.177,1.694),(1,entry-.30,entry+.30),(2,11.676,13.446)):
                    for sign,value in ((1.,start),(-1.,end)):
                        clipped=[]
                        for a,b in zip(poly,poly[1:]+poly[:1]):
                            inside_a=sign*(a[axis]-value)>0.
                            inside_b=sign*(b[axis]-value)>0.
                            if inside_a:clipped.append(a)
                            if inside_a!=inside_b:
                                clipped.append(a+(b-a)*(value-a[axis])/(b[axis]-a[axis]))
                        poly=clipped
                assert not poly,('blocked side door',idx,face)
        top=(hi[:,1]-lo[:,1]>13.)&(abs(tri[:,:,2]-9.321)<.0001).all(axis=1)
        assert top.sum()==4,('missing runway',idx,top.sum())
        rail=bvh(local,faces[top])
        # Straight return runs through the truss, below the cabin floor.
        longitudinal=((abs((hi[:,1]-lo[:,1])-(9.81+reach-.574)/9)<.001)&(hi[:,0]-lo[:,0]<.043)&
                      (abs(abs(tri[:,:,0].mean(1))-.769)<.023)&(hi[:,2]>10.))
        assert longitudinal.sum()>204 and hi[longitudinal,2].max()<11.05,('haul line into cabin',idx)
        for side in (-1.,1.):
            for end in (-1.,1.):
                u,v=.75*side,trolley+end*.479
                radius=np.hypot(local[:,1]-v,local[:,2]-9.499)
                tread=local[(abs(radius-.178)<.0001)&(abs(local[:,0]-u)<.064)]
                assert len(tread)>=48,('roller',idx,side,end,len(tread))
                hit=rail.ray_cast((u,v,9.381),(0.,0.,-1.),.16)[0]
                bottom=tread[tread[:,2]<9.3211]
                assert hit and len(bottom)==2 and np.max(abs(bottom[:,2]-hit.z))<.0002
                assert min(bottom[:,0])<u<max(bottom[:,0])
                wheels+=1
                # Each of the four cables is tangent to the upper drum
                # and runs straight down to the corresponding sheave.
                rope=np.hypot(local[:,0]-.236*.56*side,local[:,1]-trolley-.236*.833*end)
                for z in (9.478,hook+.464):
                    assert np.count_nonzero((abs(rope-.023)<.0001)&(abs(local[:,2]-z)<.0001))>=8
    print('PASS',wheels,'crane rollers seated. Four portal openings and 600 by 1770 mm entries clear.')


def shore_masonry():
    """Inspect the dressed face and both halves of each stone bevel."""
    wall=scene.objects['岸壁・錯縫與潮痕']
    xyz=points(wall)
    triangles=np.empty((len(wall.data.loop_triangles),3),'i')
    wall.data.loop_triangles.foreach_get('vertices',triangles.ravel())
    # The rough far bank follows the built courses in the same mesh.
    stop=np.flatnonzero(xyz[triangles[:,0],0]<-300.)[0]
    assert stop>200000 and stop%5==0,stop
    face=xyz[triangles[:stop].reshape(-1,5,3)[:,:3]].reshape(-1,3,3)
    outward=-np.cross(face[:,1]-face[:,0],face[:,2]-face[:,0])[:,1]
    assert min(outward)>.00001,('inverted stone face',min(outward))
    apron=by[0].data
    tag=apron.materials.find('岸壁・笠石磨損')
    assert tag>=0
    coords=apron.uv_layers.active.uv
    uv=np.array([tuple(coords[i].vector) for f in apron.polygons
                 if f.material_index==tag for i in f.loop_indices])
    assert len(uv)>5000,('missing cap stones',len(uv))
    assert np.all(uv.min(0)>(.25,.39)) and np.all(uv.max(0)<(.72,.616)),(uv.min(0),uv.max(0))
    print('PASS',len(face),'outward stone and bevel triangles. Concrete map clear of mould lines.')


def surface_motion():
    """Read the stored waterline field and its actual animated material."""
    water=scene.objects['高雄港  •  Sea level']
    mesh=water.data
    offset=np.empty(len(mesh.vertices),'f')
    mesh.attributes['泊地距離'].data.foreach_get('value',offset)
    assert np.all(np.isfinite(offset)) and 0<=offset.min()<.05 and offset.max()<=5.00001
    xyz=points(water)
    signed=np.empty(len(xyz),'f')
    mesh.attributes['泊船舷距'].data.foreach_get('value',signed)
    assert np.all(np.isfinite(signed)) and np.max(abs(signed))<=5.00001
    # At the rest section, each of the six hulls must include a band
    # of negative distances, bracketed by open water on either side.
    for x,y in ((-137.5,-72.),(12.5,-72.),(162.5,-72.),(-65.,-68.),(58.,-68.),(75.,-72.)):
        col=(abs(xyz[:,0]-x)<.21)&(abs(xyz[:,1]-y)<7.)
        line=signed[col]
        assert min(line)<-.87 and line[0]>.4 and line[-1]>.4,(x,y,line)
        assert np.count_nonzero(np.diff(line<0))==2,('multiple crossings',x,y)
    # Check the signed field on every edge. A lost sign in a ship's
    # interior would introduce a spurious second crossing underwater.
    row=np.unique(xyz[:,1])
    grid=signed.reshape(len(row),-1)
    x=xyz[:,0].reshape(grid.shape)[0]
    for line,axis in ((row,0),(x,1)):
        gaps=np.diff(line.astype(float))
        delta=abs(np.diff(grid,axis=axis))
        assert np.max(delta-(gaps[:,None] if axis==0 else gaps))<.0001
    print('PASS continuous signed waterline field at six tied hulls.')
    # On the quay between mooring positions the straight wall is nearest.
    open_gap=(abs(xyz[:,0]+40.)<4.)&(abs(xyz[:,1]+65.036)<1.61)
    assert open_gap.sum()>50
    np.testing.assert_allclose(offset[open_gap],abs(xyz[open_gap,1]+65.036),atol=.0002,rtol=0)
    for idx in (206,207,208):
        p,faces=mesh_data(idx)
        # Horizontal rays sample the waterline itself. A 3D nearest
        # point can land well below the datum on a raked forefoot.
        faces=faces[np.ptp(p[faces,2],axis=1)>.14]
        at=p[faces,2]
        hull=faces[(at.min(1)<swell.DATUM)&(at.max(1)>swell.DATUM)]
        plate=bvh(p,hull)
        lo=p[hull.reshape(-1),0].min()
        hi=p[hull.reshape(-1),0].max()
        close=np.flatnonzero((offset<.97)&(xyz[:,0]>lo)&(xyz[:,0]<hi)&(xyz[:,1]<-72.))
        assert len(close)>370,('missing hull influence',idx)
        angles=np.arange(192)*(np.pi/96.)
        rays=np.column_stack((np.cos(angles),np.sin(angles),np.zeros_like(angles))).tolist()
        for j in close[::41]:
            at=(xyz[j,0],xyz[j,1],swell.DATUM)
            distances=(plate.ray_cast(at,ray,1.2)[3] for ray in rays)
            near=min(d for d in distances if d is not None)
            assert near-.012<=offset[j]<=near+.0002,(idx,j,near,offset[j])
            assert abs(abs(signed[j])-offset[j])<.0002
    nt=mesh.materials[0].node_tree
    action=nt.animation_data
    assert action and not action.drivers
    curves=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    signals=[n.inputs[1].path_from_id('default_value') for n in nt.nodes if n.label=='風浪平移']
    assert len(signals)==2
    speeds=[]
    for path in signals:
        flow=sorted([c for c in curves if c.data_path==path],key=lambda c:c.array_index)
        assert len(flow)==3
        assert all(p.interpolation=='LINEAR' for c in flow for p in c.keyframe_points)
        speeds.append(np.linalg.norm([c.evaluate(25.)-c.evaluate(1.) for c in flow]))
    np.testing.assert_allclose(sorted(speeds),(.134,.318),atol=.00002,rtol=0)
    print('PASS animated surface on three hull sections and quay. Local flow in m/s',
          *np.round(sorted(speeds),3))


def mooring_leads():
    """Find the complete laid ropes by the packed fibre material.

    Each runs continuously from the bitt or capstan, through the fairlead,
    to the landward eye. Exclude the finer seizing at the eye itself.
    """
    excluded=(0x5a5143,0x49433a,0x655a49,0x483e35,0x514a42,0x60513f,
              0x494441,0x3d3937,0x5f503e)
    for idx in (206,207,208):
        xyz,faces=mesh_data(idx)
        ev=by[idx].evaluated_get(graph).data
        tint=np.empty((len(ev.loops),4),'f')
        ev.color_attributes['Tint'].data.foreach_get('color_srgb',tint.ravel())
        pigment=np.rint(255*tint[::3,:3]).astype('i')@np.array([65536,256,1])
        rope_slot=ev.materials.find('貨輪・繫船索')
        assert rope_slot>=0,('missing hemp lay',idx)
        data=np.empty(len(ev.polygons),'i')
        ev.polygons.foreach_get('material_index',data)
        rope=data==rope_slot
        spans=np.flatnonzero(np.diff(np.r_[False,rope,False])).reshape(-1,2)
        spans=[(a,b) for a,b in spans if b-a>4000]
        assert len(spans)==6,('discontinuous hawsers',idx,spans)
        def tree(f):
            used,refs=np.unique(f.ravel(),return_inverse=True)
            return bvh(xyz[used],refs.reshape(-1,3))
        guides=tree(faces[np.isin(pigment,excluded)])
        spindle=tree(faces[pigment==0x60513d])
        stopper=tree(faces[pigment==0x514236])
        if idx==207:
            # The six bow bitts sit on a rising foredeck. Probe the actual
            # plate corners over the caulked planks, not just their centres.
            timber=ev.materials.find('蒸船・錯縫甲板')
            assert timber>=0
            deck=tree(faces[data==timber])
            pads=np.unique(xyz[faces[pigment==0x52473c].ravel()],axis=0)
            support=[]
            for x in (30.07,30.93,33.43):
                for side in (-1,1):
                    y=side*(2.56 if x<33 else 1.62)
                    plate=pads[(abs(pads[:,0]-12.5-x)<.316)&(abs(pads[:,1]+72-y)<.241)]
                    assert len(plate)==16,('missing or displaced pad',x,y,len(plate))
                    plate=plate[np.argsort(plate[:,2])[:8]]
                    for u,v,h in plate:
                        hit=deck.ray_cast((u,v,h+.083),(0.,0.,-1.),.18)[0]
                        assert hit is not None,('no planking below bow bitt',x,y,u,v)
                        support.append(hit.z-h)
            assert .002<min(support) and max(support)<.021,(min(support),max(support))
            print('PASS six bow bitt pads seated on the planked deck at',len(support),'corners.')
        plank=tree(faces[data==ev.materials.find('蒸船・錯縫甲板')])
        prior=[]
        for j,(a,b) in enumerate(spans):
            surface=faces[a:b]
            lead=tree(surface)
            assert not guides.overlap(lead),('fairlead cheek, rail or bitt cap',idx,j)
            if j in (0,3):
                assert spindle.overlap(lead),('free turn around drum',idx,j)
                assert stopper.overlap(lead),('free tail at the stopper',idx,j)
                # The first eight cross-sections belong to the slack
                # tail. Probe their lower vertices over the actual
                # deck, omitting rays through gaps between the planks.
                tail=xyz[np.unique(surface[:16*hawser.FACETS])]
                gaps=[]
                for u,v,h in tail:
                    hit=plank.ray_cast((u,v,h+.007),(0.,0.,-1.),.019)[0]
                    if hit:gaps.append(h-hit.z)
                assert gaps and min(gaps)>-.0002 and min(gaps)<.001,('loose end off planks',idx,j,min(gaps,default=None))
            for prev in prior:
                assert not lead.overlap(prev),('crossed spring lines',idx,j)
            prior.append(lead)
            p=xyz[surface.ravel()]
            assert p[:,1].max()>-64.4 and p[:,1].min()<-67.,('short line',idx,j)
    print('PASS 18 hawsers clear of cheek plates and rail. Six lines bear on capstan drums with ends on deck.')


def flue_surface(pts,faces,paint,seed):
    """Check both sides of the lip and shell, including the dark throat."""
    foot=np.flatnonzero(paint==0x372f27)
    bottom=np.flatnonzero(paint==0x12110f)
    n=48 if seed<3 else 28
    assert len(foot)==len(bottom)==n,('missing mouth',seed,len(foot),len(bottom))
    lo,hi=foot[0],bottom[-1]+1
    shell=faces[lo:hi]
    # Closed orientable skin. Every edge occurs twice in opposite directions.
    edges=np.concatenate([shell[:,(0,1)],shell[:,(1,2)],shell[:,(2,0)]])
    canon=np.sort(edges,axis=1)
    _,rows,counts=np.unique(canon,axis=0,return_inverse=True,return_counts=True)
    assert np.all(counts==2),('open flue',seed)
    balance=np.bincount(rows.ravel(),weights=np.sign(edges[:,0]-edges[:,1]))
    assert np.all(balance==0) and len(np.unique(shell))-len(counts)+len(shell)==2,('flue skin',seed)
    rim=shell[paint[lo:hi]==0x37322b]
    assert len(rim)==2*n,('missing flange',seed)
    xyz=pts[np.unique(rim)]
    centre=xyz.mean(axis=0)
    throat=pts[np.unique(faces[bottom])].mean(axis=0)
    axis=centre-throat
    span=np.linalg.norm(axis)
    axis=axis/span
    gap=abs((xyz-centre)@axis)
    assert .846<span<.867 and gap.max()<.0005,('misaligned lip',seed,span,gap.max())
    assert abs(axis[2]-1.)<.00001 if seed==1 else .973<axis[2]<.999,('rake',seed,axis)
    base=pts[np.unique(faces[foot])]
    assert np.ptp(base[:,2])<.0001,('foot cut',seed)
    return gap.max()


def funnels():
    errors=[]
    for seed,i in enumerate((206,207,208,221,222,223,224,225)):
        p,faces=mesh_data(i)
        mesh=by[i].evaluated_get(graph).data
        rgba=np.empty((len(mesh.loops),4),'f')
        mesh.color_attributes['Tint'].data.foreach_get('color_srgb',rgba.ravel())
        pigment=np.rint(rgba[::3,:3]*255).astype('i')@np.array((65536,256,1))
        errors.append(flue_surface(p,faces,pigment,seed))
    print('PASS 8 closed flues. Recess to rim misalignment at most',round(max(errors)*1000,3),'mm.')


def harbor():
    indexed={i:mesh_data(i) for i in range(206,262)}
    hulls=(206,207,208,221,222,223,224,225)
    heights=set()
    for i in hulls:
        p,_=indexed[i]
        heights.add(round(p[:,2].max(),3))
    assert len(heights)==8,('duplicate mast height',heights)
    for i,length in zip(hulls[:3],(57.8,75.,82.9)):
        p,_=indexed[i]
        # Restrict the measurement to the unmoored flank of the
        # upper waterline. The breast lines extend beyond both ends.
        belt=p[(p[:,2]>swell.DATUM+.02)&(p[:,2]<1.50)&(p[:,1]<-71.8)]
        assert abs(np.ptp(belt[:,0])-length)<.61,(i,np.ptp(belt[:,0]))
    bounds={i:(p.min(0),p.max(0)) for i,(p,_) in indexed.items()}
    trees={}
    def target(i):
        if i not in trees:trees[i]=bvh(*indexed[i])
        return trees[i]
    def near(p,q,i):
        lo,hi=bounds[i]
        return np.all(p<=hi) and np.all(q>=lo)
    for i,j in combinations(range(206,226),2):
        if near(*bounds[i],j):
            assert not target(i).overlap(target(j)),('vessel collision',i,j)
    for i in range(255,262):
        p,_=indexed[i]
        # The camera follows two porters on the track. Each unattended cart
        # is parked completely outside the rail and sleeper zone.
        assert np.min(abs(p[:,1]+60.))>1.,('cart on track',i)
        assert abs(p[:,2].min()+.006)<.007,('cart off ground',i)
        for j in range(226,i):
            if near(*bounds[i],j):
                assert not target(i).overlap(target(j)),('cart collision',i,j)
    bollards=set()
    necks={i:set() for i in hulls[:3]}
    painters=set()
    for i in range(177,194):
        xyz,tri=mesh_data(i)
        tree=bvh(xyz,tri)
        lo,hi=xyz.min(0),xyz.max(0)
        for j in indexed:
            if not near(lo,hi,j):continue
            overlap=tree.overlap(target(j))
            if not overlap:continue
            # Exempt actual rope turns around the low bollards only.
            pts=xyz[tri[[a for a,b in overlap]]]
            if j in hulls[:3]:
                # Keep contact on the neck below the cap, away from
                # cargo, stonework, cranes and the upper flange.
                x,y,z=pts.reshape(-1,3).T
                heads=6.25+12.5*np.rint((x-6.25)/12.5)
                radius=np.hypot(x-heads,y-hawser.QUAY_Y)
                assert radius.min()>.168 and radius.max()<.204,('outside bollard neck',i,j,radius.max())
                assert z.min()>.18 and z.max()<.399,('contact at bollard cap',i,j,z.min(),z.max())
                necks[j].update(heads)
                bollards.add(j)
            elif j-209 in hawser.INSHORE:
                fixed=np.asarray(by[j]['painter_eye'])
                contact=pts.reshape((-1,3))
                assert np.linalg.norm(contact[:,:2]-fixed[:2],axis=1).max()<.33,('painter hits wall',i,j)
                assert contact[:,2].min()>.05 and contact[:,2].max()<.55,('painter hits apron',i,j)
                painters.add(j-209)
            else:
                raise AssertionError(('apron collision',i,j,by[j].name,pts.min((0,1)),pts.max((0,1))))
        if i==184:
            # Open wagon lower than the covered van, each seated on its own axles.
            for x,low,high in ((-25.,3.35,3.51),(-17.109,2.28,2.765)):
                mid=xyz[(abs(xyz[:,0]-x)<3.7)&(abs(xyz[:,1]+60)<1.27)]
                assert low<mid[:,2].max()<high,(x,mid[:,2].max())
    assert bollards==set(hulls[:3])
    assert all(len(v)==4 for v in necks.values()) and len(set.union(*necks.values()))==12,necks
    print('PASS 12 bollards in contact with the three moored ships, clear of caps.')
    assert painters==set(hawser.INSHORE),('untied boat',painters)
    print('PASS 17 apron sections, 3 berthed and 5 anchored steamers, 12 small craft, 29 figures, 7 carts.')


def fixed_eyes():
    result={}
    for seed in hawser.INSHORE:
        o=by[209+seed]
        keys=o.data.shape_keys
        assert keys.use_relative and not keys.animation_data.drivers
        p=np.empty((len(o.data.vertices),3),'f')
        q=p.copy()
        keys.reference_key.data.foreach_get('co',p.ravel())
        keys.key_blocks['岸繫・X'].data.foreach_get('co',q.ravel())
        pinned=np.flatnonzero(q[:,0]-p[:,0]>.99999)
        assert len(pinned)>100
        result[209+seed]=(pinned,None)
    return result


def painter_motion(eyes):
    """Read the saved curves at quarter frames, including shutter margins.

    Transform every pinned vertex in short batches. The ten independent
    scene samples in water() also check the dependency graph's result.
    """
    def sample(owner):
        ad=owner.animation_data
        curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
        return {(c.data_path,c.array_index):np.fromiter((c.evaluate(t) for t in times),float)
                for c in curves}
    times=np.arange(.75,1440.26,.25)
    peak=0.
    for idx,(pinned,stationary) in eyes.items():
        obj=by[idx]
        assert not obj.parent and obj.rotation_mode=='XYZ' and not obj.rotation_euler.z
        assert tuple(obj.scale)==(1.,1.,1.)
        keys=obj.data.shape_keys
        def read(k):
            p=np.empty((len(obj.data.vertices),3),'f')
            k.data.foreach_get('co',p.ravel())
            return p[pinned].astype(float)
        origin=read(keys.reference_key)
        shift=np.stack([read(k)-origin for k in list(keys.key_blocks)[1:]])
        morph=sample(keys)
        weights=np.stack([morph[k.path_from_id('value'),0] for k in list(keys.key_blocks)[1:]],axis=1)
        rigid=sample(obj)
        assert len(rigid)==3 and len(morph)==6
        rise=rigid['location',2]
        roll=rigid['rotation_euler',0]
        pitch=rigid['rotation_euler',1]
        for i in range(0,len(times),32):
            batch=slice(i,i+32)
            a,b=roll[batch,None],pitch[batch,None]
            x,y,z=np.moveaxis(origin+np.einsum('ij,jkl->ikl',weights[batch],shift),-1,0)
            lift=np.sin(a)*y+np.cos(a)*z
            dx=np.cos(b)*x+np.sin(b)*lift+obj.location.x-stationary[:,0]
            dy=np.cos(a)*y-np.sin(a)*z+obj.location.y-stationary[:,1]
            dz=np.cos(b)*lift-np.sin(b)*x+rise[batch,None]-stationary[:,2]
            peak=max(peak,np.sqrt((dx*dx+dy*dy+dz*dz).max()))
    assert peak<.002,('moving bollard attachment',peak)
    print('PASS bow painter curves at',len(times),'times. Peak drift',round(1000*peak,3),'mm.')


def deck_passages(i,local,faces):
    """A clear path from lower deck to each stair and through the upper gate."""
    # Coordinates from the model, after rotating each ship to its own local axes.
    # The forward and after stair positions on the outer ships are asymmetric.
    specs=(
        ((-16.762,-18.602,2.3107,2.93,5.088,10),(-5.207,-3.367,-2.3107,2.93,5.088,10)),
        tuple((a,b,s*y,z,6.2575,11) for a,b,y,z in
              ((-10.934,-12.841,3.71,3.668),(5.953,7.979,3.664,3.681)) for s in (-1.,1.)),
        ((-1.738,-3.578,-3.4642,4.06,6.487,10),(10.075,11.915,3.4642,4.06,6.487,10)),
    )[i]
    tree=bvh(local,faces)
    probes=0
    for head,foot,y,deck,top,n in specs:
        outward=1. if foot>head else -1.
        for offset in (-.295,0.,.295):
            def sample(x,z,kind):
                nonlocal probes
                if kind=='foot':
                    hit=tree.ray_cast((x,y+offset,z+.26),(0.,0.,-1.),.55)[0]
                    assert hit,('missing foot',i,x,y+offset)
                    z=hit.z
                above=tree.ray_cast((x,y+offset,z+.052),(0.,0.,1.),1.796)[0]
                assert above is None,('blocked access',i,kind,x,y+offset,z,above)
                if kind=='flight':
                    below=tree.ray_cast((x,y+offset,z+.033),(0.,0.,-1.),.081)[0]
                    assert below is not None,('missing step',i,x,y+offset,z)
                probes+=1
            for j in range(1,n+1):
                sample(foot+(head-foot)*j/n,deck+(top-deck)*j/n,'flight')
            # Check a clear landing beyond each handrail and two more
            # steps of space in front of the lower tread.
            for d in (.043,.146,.309,.478):
                sample(head-d*outward,top,'upper deck')
            for d in (.071,.284,.519,.772):
                sample(foot+d*outward,deck+.165,'foot')
    if i==1:
        # The two front stairs share a path across the white bridge.
        for x in (5.279,5.522,5.784):
            for y in np.linspace(-3.738,3.738,31):
                low=tree.ray_cast((x,y,6.274),(0.,0.,-1.),.075)[0]
                roof=tree.ray_cast((x,y,6.274),(0.,0.,1.),1.819)[0]
                assert low is not None and roof is None,('no pilothouse access',x,y,low,roof)
                probes+=1
    return len(specs),probes


def cargo_gear(i,xyz,faces,shade,hemp,tree,continuous):
    """Check each independent wire, the full runner and both grooves."""
    if i not in (206,207,208):raise ValueError(i)
    line=hemp&np.isin(shade,[0x3e3934,0x41382f,0x4c4035,0x51493b,
                             0x494441,0x4e4539,0x69573d,0x4d483f])
    # These are closed tubes. A loose end touching another line in the
    # mast cap, or an intersection in mid-air, also fails continuity.
    _,twice=continuous(faces[line],True)
    assert twice==2*(19,46,27)[i-206],('standing or topping rigging',i,twice)
    runners=hemp&(shade==0x614e37)
    spans=np.flatnonzero(np.diff(np.r_[False,runners,False])).reshape(-1,2)
    assert len(spans)==(2,4,4)[i-206],('winch count',i,len(spans))
    machinery=(~runners)&(xyz[faces,2].max(axis=1)>.98)
    fittings=tree(faces[machinery])
    paints=shade[machinery]
    for a,b in spans:
        tri=faces[a:b]
        runner,n=continuous(tri,True)
        assert n==2,('broken hoist',i,a)
        assert len(tri)==6716,('runner samples',i,a,len(tri))
        # Ten corners per cross section, two triangles per panel.
        # The eight triangles at each free end close the section.
        skin=xyz[tri[8:-8]].reshape(-1,10,2,3,3)
        centres=np.vstack((skin[0,:,0,1].mean(0),skin[:,:,0,2].mean(1)))
        first=centres[:271]
        dx,dz=(first[:,[0,2]]-first[:-1,[0,2]].mean(0)).T
        angles=np.unwrap(np.arctan2(dz,dx))
        turns=abs((angles[-1]-angles[0])/(2*np.pi))
        assert abs(turns-9.)<.0001 and abs(np.ptp(first[:,1])-.358)<.0001,('drum winding',i,a,turns)
        up=centres[311]
        down=centres[312]
        assert up[2]-down[2]>.86 and np.linalg.norm(up[:2]-down[:2])<.0001,('block gap',i,a)
        assert abs(centres[-1,0]-centres[-2,0])<.0001,('return eye',i,a)
        hits=np.asarray(runner.overlap(fittings),dtype='i')
        assert len(hits),('disconnected runner',i,a)
        colors=paints[hits[:,1]]
        # Axle drums, both grooves, becket and pin. No timber,
        # cheek plate, side stay, shroud or hatch should be hit.
        assert set(colors)=={0x403b34,0x403934,0x6a5948,0x79644e},('fouled runner',i,a,set(colors))
        rows=(hits[:,0]-8)//20
        assert np.any((colors==0x403934)&(rows>288)&(rows<311)),('top groove',i,a)
        assert np.any((colors==0x403934)&(rows>312)&(rows<334)),('hook groove',i,a)
        assert rows[colors==0x403b34].max()<271,('loose drum wrap',i,a)
        assert rows[colors==0x79644e].min()>=334,('missed becket',i,a)
    return twice//2,len(spans)


def boat_interiors(i,xyz,faces,slots,tags,mesh,tree):
    """Check where the ribs, floor and thwarts bear on the packed boats."""
    # A tender has two triangular end sections per plank, so check the
    # full skin on both sides. Include the diagonal of each bilge cut.
    transverse=slots==mesh.materials.find('貨艙・橫向蓋板')
    if i==207:
        frames=np.isin(tags,[0x685038,0x77583d,0x695137,0x715038,0x9c7c55,0x8a6442,
                            0x5c4531,0x816447,0x77553a,0x9d7a4f,0x997249])|transverse
        shell=np.isin(tags,[0x733629,0x7c382f,0x813a2e,0x883a2f,0x8c3f32,0xc8bda8,
                           0xd2c7b4,0xc9c1af,0xd5c8b2])
        boats=[(-5.9,side*4.62,7.309,3.323) for side in (-1.,1.)]
    else:
        shell=slots==mesh.materials.find('小船・重疊外板')
        frames=np.isin(tags,[0x57442d,0x917358,0x705339,0x624a33,0x5c5349,
                            0x62503d,0x765d43,0x705537])|transverse
        # The boat on the opposite side of each engine room is covered.
        boats=[(-13.873,-(9.4*.611/2+.321+.666),2.93+2.097+.34-.22,2.37)] if i==206 else [
                (1.287,11.6*.694/2+.321+.74,4.06+2.366+.34-.09,2.66)]
    centres=xyz[faces].mean(1)
    for u,v,w,length in boats:
        x,y,z=(centres-(u,v,w)).T
        where=(abs(x)<length)&(abs(y)<1.04)&(z>-.247)&(z<1.47)
        inside=where&frames
        outside=where&shell
        assert inside.sum()>900 and outside.sum()>1240,('missing boat',i,v,inside.sum(),outside.sum())
        assert np.count_nonzero(where&transverse)>=60,('missing thwarts',i,v)
        pairs=tree(faces[inside]).overlap(tree(faces[outside]))
        assert not pairs,('boat hull penetrated',i,v,len(pairs))
    print('PASS',i,len(boats),'open boats. Transverse seats, frames and sole clear of the shell.')


def bridge_panes(mesh,xyz,faces,slots):
    """Look through every sash. The opening behind each pane must be clear."""
    position=mesh.materials.find(wheelhouse.GLAZING)
    assert position>=0
    panel=slots==position
    assert panel.sum()==72
    assert wheelhouse.panes(xyz[faces[panel]]).all()
    seen=xyz[faces].mean(axis=1)
    area=(seen[:,0]>0.)&(seen[:,0]<5.2)&(abs(seen[:,1])<3.9)&(seen[:,2]>9.1)&(seen[:,2]<10.8)
    glass=bvh(xyz,faces[panel])
    walls=bvh(xyz,faces[area&~panel])
    n=openings=0
    for wall in wheelhouse.WALLS:
        base,angle=wall[:2]
        u=np.array([np.cos(angle),np.sin(angle),0.])
        v=np.array([-u[1],u[0],0.])
        for x,sill,width,height,travel,entrance in wheelhouse.bays(wall):
            if entrance:continue
            origin=np.array(base)+.16*v+(sill+.61*height)*np.array([0.,0.,1.])
            for centre,depth,span in wheelhouse.panels(x,width,travel):
                point=origin+centre*u+v*(depth-.146)
                hit=glass.ray_cast(point,-v,.027)[0]
                assert hit is not None,(x,centre,'missing glass')
                # Check immediately behind this pane, independent of
                # overlapping sashes on the other slide.
                assert walls.ray_cast(point,-v,.026)[0] is None,(x,centre,'backing')
                n+=1
            if travel:
                gap=x+width/2-width*travel/4
                ray=origin+gap*u
                for obj in (walls,glass):
                    assert obj.ray_cast(ray,-v,.32)[0] is None,(wall,x,'closed aperture')
                openings+=1
            else:
                assert walls.ray_cast(origin+(x-.21*width)*u-.055*v,-v,.239)[0] is None,(x,'sealed window')
    assert (n,openings)==(36,5)
    print('PASS',n,'panes and',openings,'open sashes on the central wheelhouse')


def hatch_fastening():
    """Inspect the packed sheets, including the bends at both ends of each lashing."""
    sheets=rolls=lines=passages=probes=stays=runners=0
    for i,pivot,cuts,exposed,name in (
            (206,-137.5,(-8.,6.5),0,'西船・棉帆布'),
            (207,12.5,(-18.,2.,18.),1,'近船・防水帆布'),
            (208,162.5,(-24.,1.,20.),2,'東船・舊帆布')):
        xyz,faces=mesh_data(i)
        n,rays=deck_passages(i-206,xyz-(pivot,-72.,-1.65),faces)
        passages+=n
        probes+=rays
        mesh=by[i].data
        for slot in ('船橋・門板與框','貨艙・橫向蓋板'):
            assert mesh.materials.find(slot)>=0,(i,slot)
        slots=np.empty(len(mesh.polygons),'i')
        mesh.polygons.foreach_get('material_index',slots)
        if i==207:bridge_panes(mesh,xyz-(pivot,-72.,-1.65),faces,slots)
        cloth=slots==mesh.materials.find(name)
        assert cloth.sum()>1000
        wear=mesh.attributes[quay.CLOTH_WEAR]
        assert wear.domain=='POINT' and wear.data_type=='FLOAT_VECTOR'
        gain=np.empty((len(mesh.vertices),3),'f')
        wear.data.foreach_get('vector',gain.ravel())
        assert np.isfinite(gain).all() and gain.min()>0.
        shade=bpy.data.materials[name].node_tree.nodes.get('Principled BSDF')
        fold=shade.inputs['Base Color'].links[0].from_node
        assert fold.operation=='MULTIPLY'
        assert fold.inputs[1].links[0].from_node.attribute_name==quay.CLOTH_WEAR
        col=np.empty((len(mesh.loops),4),'f')
        mesh.color_attributes['Tint'].data.foreach_get('color_srgb',col.ravel())
        tags=np.rint(col[::3,:3]*255).astype('i')@np.array([65536,256,1])
        rope=np.isin(tags,[0x816b4c,0x675337])
        station=np.searchsorted(cuts,xyz[faces,0].mean(1)-pivot)
        def tree(tri):
            ids,f=np.unique(tri.ravel(),return_inverse=True)
            return bvh(xyz[ids],f.reshape(-1,3))
        boat_interiors(i,xyz-(pivot,-72.,-1.65),faces,slots,tags,mesh,tree)
        def continuous(tri,closed):
            # Unique directed edges and one true rim on each open sheet.
            k=len(xyz)
            f=tri.astype('i8')
            reverse=np.roll(f,-1,axis=1)
            doubled=(k*f+reverse).ravel()
            assert len(np.unique(doubled))==len(doubled),('reversed face',i,j)
            free=~np.isin(doubled,(k*reverse+f).ravel(),assume_unique=True)
            ends=doubled[free]//k
            if closed:assert len(ends)==0,('open seam',i,j,len(ends))
            else:assert len(ends)==len(np.unique(ends))>150,('broken hem',i,j,len(ends))
            # A closed roll or strand has Euler characteristic 2.
            n=len(np.unique(tri))-(len(doubled)+len(ends))//2+len(tri)
            obj=tree(tri)
            for a,b in obj.overlap(obj):
                if a<b:assert not set(tri[a]).isdisjoint(tri[b]),('crossing faces',i,j,a,b)
            return obj,n
        for j in range(len(cuts)+1):
            where=station==j
            covered=j!=exposed
            fabric,n=continuous(faces[where&cloth],not covered)
            region=gain[np.unique(faces[where&cloth])]
            if covered:
                assert np.ptp(region,axis=0).min()>.03,(i,j,'uniform sheet')
            else:
                assert np.all(region==1.),(i,j,'unexpected wear on a rolled sheet')
            assert n==(1 if covered else 2),('sheet components',i,j,n)
            if not covered:
                assert not np.any(where&rope),('strap over an exposed board',i,j)
                rolls+=1
                continue
            sheets+=1
            lineset,n=continuous(faces[where&rope],True)
            assert n>=6 and n%2==0
            assert not lineset.overlap(fabric),('buried rope',i,j)
            near=where&np.isin(tags,[0x705e44,0x75604c])
            hits=np.asarray(lineset.overlap(tree(faces[near])))
            assert len(hits),('unfastened sheet',i,j)
            pins=np.unique(hits[:,1])
            assert set(tags[near][pins])=={0x705e44,0x75604c}
            # Each side should have as many transverse pins in contact
            # as there are ropes crossing the cover.
            x,y,_=xyz[faces[near][pins]].mean(axis=1).T
            metal=xyz[faces[where&(tags==0x75604c)]].reshape(-1,3)
            touch=tags[near][pins]
            for side in (-1.,1.):
                ends=np.unique(metal[(metal[:,1]+72.)*side>0.,0])
                assert len(ends)==n,('missing transverse pin',i,j,side)
                for start,end in ends.reshape(-1,2):
                    assert abs(end-start-.194)<.0001
                    region=((y+72.)*side>0.)&(x>start)&(x<end)
                    assert set(touch[region])=={0x705e44,0x75604c},('missing return',i,j,start)
            lines+=n//2
        hemp=slots==mesh.materials.find('岸纜・三股撚麻')
        wires,hoists=cargo_gear(i,xyz,faces,tags,hemp,tree,continuous)
        stays+=wires
        runners+=hoists
    assert stays==92 and runners==10
    print('PASS',stays,'separate stays and lifts. All',runners,'runners on drums, upper and lower blocks.')
    assert passages==8 and probes==537
    print('PASS',passages,'stair openings and',probes,'checks on treads, deck and upper landing.')
    assert sheets==8 and rolls==3 and lines==48
    print('PASS',sheets,'continuous hatch covers,',rolls,'closed canvas rolls and',lines,'secured lines.')


def launch_spacing():
    """Bound the east-west gap of the two superimposed launches in shot 09.

    The painter has its own shape keys and lies outside the hull. Use the
    actual timber extrema at each time. Roll and pitch matter near the stem.
    """
    times=np.arange(.75,1440.26,.25)
    extrema=[]
    for idx,side in ((212,1.),(213,-1.)):
        obj=by[idx]
        mesh=obj.data
        plain=mesh.materials.find('岸纜・三股撚麻')
        if plain<0:raise AssertionError('painter material missing')
        data=np.empty(len(mesh.polygons),'i')
        mesh.polygons.foreach_get('material_index',data)
        ids=np.empty(len(mesh.loops),'i')
        mesh.loops.foreach_get('vertex_index',ids)
        hull=np.unique(ids.reshape(-1,3)[data!=plain])
        raw=np.empty((len(mesh.vertices),3),'f')
        mesh.shape_keys.reference_key.data.foreach_get('co',raw.ravel())
        for key in list(mesh.shape_keys.key_blocks)[1:]:
            other=np.empty_like(raw)
            key.data.foreach_get('co',other.ravel())
            assert np.array_equal(raw[hull],other[hull]),('changing hull',idx)
        local=raw[hull].astype('d')
        ad=obj.animation_data
        curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
        axes={c.array_index:np.fromiter((c.evaluate(t) for t in times),float)
              for c in curves if c.data_path=='rotation_euler'}
        roll,pitch=axes[0],axes[1]
        assert len(axes)==2 and not obj.rotation_euler.z
        assert all(c.array_index==2 for c in curves if c.data_path=='location')
        # The maximum possible horizontal rotation component gives a
        # conservative limit on which vertices can ever be extremal.
        radius=np.linalg.norm(local,axis=1).max()
        bound=radius*np.max(np.abs(pitch))
        take=local[:,0]*side
        candidates=local[take>=take.max()-2*bound-.0001]
        direction=np.stack((np.cos(pitch),np.sin(pitch)*np.sin(roll),
                            np.sin(pitch)*np.cos(roll)),axis=1)
        band=np.empty(len(times))
        for j in range(0,len(times),64):
            xx=(direction[j:j+64]@candidates.T)*side
            band[j:j+64]=np.max(xx,axis=1)*side+obj.location.x
        extrema.append(band)
    gap=extrema[1]-extrema[0]
    assert gap.min()>4.70,('launch clearance',gap.min())
    print('PASS',len(times),'times. Minimum east-west hull separation',
          round(gap.min(),3),'m. At frame 1273',round(gap[times==1273][0],3),'m.')


def water():
    ocean=scene.objects['高雄港  •  Sea level']
    keys=ocean.data.shape_keys
    assert abs(ocean.location.z-swell.DATUM)<1e-6
    assert abs(ocean['wave_limit_m']-swell.LIMIT)<1e-7
    assert keys.use_relative and len(keys.key_blocks)==1+2*len(swell.WAVES)
    action=keys.animation_data
    assert action and not action.drivers
    curves=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    assert len(curves)==2*len(swell.WAVES)
    assert all(p.interpolation=='LINEAR' for c in curves for p in c.keyframe_points)
    xyz,_=swell.grid()
    signed=np.empty(len(xyz),'f')
    ocean.data.attributes['泊船舷距'].data.foreach_get('value',signed)
    near=abs(signed)<swell.REFLECTION_RANGE
    subset=np.union1d(np.arange(0,len(xyz),371),np.flatnonzero(near)[::13])
    assert 12000<near.sum()<38000,near.sum()
    before=np.empty_like(xyz)
    for i,(amplitude,*_) in enumerate(swell.WAVES):
        wave=[]
        for j,plain in enumerate(swell.shapes(xyz,i)):
            keys.key_blocks[1+2*i+j].data.foreach_get('co',before.ravel())
            wave.append(before[:,2].copy())
            # The quay and the rest of the basin keep the original waves.
            np.testing.assert_allclose(wave[j][~near],plain[~near],atol=1e-6,rtol=0)
            assert np.std(wave[j][near]-plain[near])>.00051
        assert np.max(np.hypot(*wave))<=amplitude+1.e-7
    print('PASS local waves within',swell.REFLECTION_RANGE,'m. Per-pair amplitude bounds verified.')
    p=xyz[subset]
    dz=[swell.shapes(p,i,signed[subset]) for i in range(len(swell.WAVES))]
    times=(1.,97.,192.,1052.,1205.,1273.,1377.,1377.5,1378.,1440.)
    samples=[]
    eyes=fixed_eyes()
    peak=0.
    for t in times:
        scene.frame_set(int(t),subframe=t-int(t))
        graph.update()
        evaluated=points(ocean)
        crest=np.max(abs(evaluated[:,2]-swell.DATUM))
        assert .018<crest<swell.LIMIT+1e-6,(t,crest)
        lo=3*int(t//3)
        alpha=(t-lo)/3
        expected=np.full(len(p),swell.DATUM,dtype=float)
        for i,pair in enumerate(dz):
            a=np.array(swell.weights(i,lo,24))
            b=np.array(swell.weights(i,lo+3,24))
            expected+=((1-alpha)*a+alpha*b)@np.array(pair)
        sample=evaluated[subset]
        np.testing.assert_allclose(sample[:,:2],p[:,:2],atol=.00001,rtol=0)
        np.testing.assert_allclose(sample[:,2],expected,atol=.00001,rtol=0)
        samples.append(sample[:,2])
        # All animated hulls span the envelope of even the largest possible
        # displacement. A dry, detached keel fails this test.
        for i in range(206,226):
            boat=points(by[i])
            if i in eyes:
                keep,rest=eyes[i]
                if rest is None:eyes[i]=(keep,boat[keep])
                else:peak=max(peak,np.linalg.norm(boat[keep]-rest,axis=1).max())
            hull=boat[:,2]
            assert hull.min()<swell.DATUM-swell.LIMIT and hull.max()>swell.DATUM+swell.LIMIT,(i,t)
    assert peak<.002,('moving anchor point',peak)
    painter_motion(eyes)
    print('PASS',len(eyes),'bow painters. Peak movement at the bollards',round(peak*1000,3),'mm.')
    assert np.max(np.ptp(samples,axis=0))>.029
    print('PASS travelling surface',len(xyz),'vertices at',len(times),'times. Bound',round(swell.LIMIT,4),'m.')


water()
scene.frame_set(1052)
hull_paint()
shed_finishes()
shed_attachments()
mooring_bases()
post_grain()
lattice()
shore_masonry()
mooring_leads()
surface_motion()
launch_spacing()
hatch_fastening()
funnels()
harbor()
