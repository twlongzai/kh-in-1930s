"""Verify the packed freight vehicles, running surfaces and quay sightlines.

Use Blender without automatic scripts on the rebuilt scene. Positions are
measured on the mesh, including both lips of the iron tyres.
"""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


scene=bpy.context.scene
scene.frame_set(1205)
dg=bpy.context.evaluated_depsgraph_get()
by={o['group_index']:o for o in scene.objects if o.get('group_index') is not None}


def mesh_data(o):
    ev=o.evaluated_get(dg)
    mesh=ev.data
    xyz=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',xyz.ravel())
    m=np.asarray(ev.matrix_world)
    xyz=xyz@m[:3,:3].T+m[:3,3]
    faces=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',faces.ravel())
    return xyz,faces


def bvh(xyz,faces):
    return BVHTree.FromPolygons(xyz.tolist(),faces.tolist(),all_triangles=True)


def loose_grit():
    """Leaves rest on the actual surface and fragments are partly embedded."""
    surfaces=[]
    ties=[]
    aggregate=[]
    for obj in scene.objects:
        label=obj.get('source_name','')
        if not label.startswith(('岸線・地被','雨溝與石緣','碼頭・貨棧 ')):continue
        yard=label.startswith('碼頭・貨棧 ')
        if yard and abs(int(label.split()[-1]))>1:continue
        p,f=mesh_data(obj)
        h=p[f,2]
        good=(h.min(1)>-.14)&(h.max(1)<(.025 if yard else .16))
        if yard:good&=np.max(abs(p[f,1]+60.),axis=1)<1.08
        surfaces.append(p[f[good]])
        if yard:
            m=np.empty(len(obj.data.polygons),'i')
            obj.data.polygons.foreach_get('material_index',m)
            if len(m)==len(f):
                tie=(m==obj.data.materials.find('鐵道・枕木端紋'))
                if tie.any():ties.append(p[f[tie]])
                chips=(m==obj.data.materials.find('05  Stone'))&good
                if chips.any():aggregate.append(p[np.unique(f[chips])])
    timber=np.concatenate(ties).reshape(-1,3)
    wood=bvh(timber,np.arange(len(timber)).reshape(-1,3))
    points=np.concatenate(surfaces).reshape(-1,3)
    soil=bvh(points,np.arange(len(points)).reshape(-1,3))
    obj=scene.objects['散石・風落葉']
    assert all(slot.material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value[0]<.66
               for slot in obj.material_slots)
    p,_=mesh_data(obj)
    mats=np.empty(len(obj.data.polygons),'i')
    obj.data.polygons.foreach_get('material_index',mats)
    sizes=np.empty(len(mats),'i')
    obj.data.polygons.foreach_get('loop_total',sizes)
    top=[]
    edge=[]
    shoulder=[]
    leaf=[]
    i=v=0
    while i<len(mats):
        if mats[i]>=5:
            assert np.count_nonzero(mats[i:i+41]>=8)==9
            leaf.append(v+26)
            i+=41
            v+=56
        else:
            n=15 if sizes[i+5]==4 else 10
            assert np.all(sizes[i:i+n-5]==4) and np.all(sizes[i+n-5:i+n-2]==3)
            assert np.all(mats[i:i+n-2]==mats[i])
            top.append(v+n-5)
            edge.append(v)
            if n==15:shoulder.append(v+5)
            i+=n-2
            v+=n
    assert v==len(p) and i==len(mats)
    def heights(ids):
        for x,y,z in p[ids]:
            hit=soil.ray_cast((x,y,.199),(0.,0.,-1.),.37)[0]
            assert hit is not None,('missing support',x,y,z)
            yield z-hit.z
    assert len(leaf)==970 and len(top)==18940
    leaf=np.asarray(leaf)
    gaps=np.array(list(heights(leaf)))
    edge_gap=np.minimum(list(heights(leaf-2)),list(heights(leaf+3)))
    assert edge_gap.max()<.00006,edge_gap.max()
    assert gaps.max()<=.0001 and gaps.min()>=-.00031,gaps
    def ring(group):
        return (np.array(group)[:,None]+np.arange(5)).ravel()
    assert min(heights(ring(top)))>.0004
    assert min(heights(ring(shoulder)))>.00017
    assert max(heights(ring(edge)))<-.00018
    y=p[p[:,1]<-50.,1]
    assert np.min(abs(abs(y+60.)-.5335))>.058
    # Avoid even the plan projection of the timber. For every vertex
    # on the central apron, include the chipped shoulders of the ties.
    for label,arr in (('loose',p[np.r_[ring(edge),ring(shoulder),ring(top)]]),
                      ('shoulder',np.concatenate(aggregate))):
        x,y,z=arr.T
        near=abs(y+60.)<.96
        margin=abs((x[near]*36/25)%1.-.5)*25/36
        assert margin.min()>.094,(label,'over tie centre',margin.min())
        for u,w in arr[near,:2]:
            assert wood.ray_cast((u,w,.085),(0.,0.,-1.),.163)[0] is None,(label,'grit on tie',u,w)
    print('PASS',len(leaf),'leaves and',len(top),'stones with embedded skirts, clear of timber.')


def tyre_contact():
    shore=next(o for o in scene.objects if o.get('source_name')=='岸線・地被')
    p,f=mesh_data(shore)
    table=bvh(p,f[np.all((p[f,1]>-65.2)&(p[f,1]<-49.),axis=1)])
    worst=0.
    for i in range(255,262):
        cart=by[i]
        pts,_=mesh_data(cart)
        low=pts[pts[:,2]<pts[:,2].min()+.00021]
        patches=[]
        while len(low):
            sel=np.linalg.norm(low-low[0],axis=1)<.119
            patch=low[sel]
            assert len(patch)>=2,('single-point contact',i,patch)
            patches.append((patch.min(0)+patch.max(0))*.5)
            low=low[~sel]
        assert len(patches)==4,('both supports and tyres must touch',i,patches)
        patches=np.asarray(patches)
        distance=np.linalg.norm(patches[:,None]-patches,axis=2)
        a,b=np.unravel_index(np.argmax(distance),distance.shape)
        assert abs(distance[a,b]-1.054)<.0002,(i,distance[a,b])
        centre=(patches[a]+patches[b])*.5
        side=(patches[a]-patches[b])/distance[a,b]
        fore=np.array([side[1],-side[0],0.])
        local=(pts-centre)@np.stack((fore,side,np.array([0.,0.,1.]))).T
        rad=np.hypot(local[:,0],local[:,2]-.39)
        for sign in (-1,1):
            wheel=(abs(sign*local[:,1]-.527)<.033)&(abs(rad-.39)<.0001)
            assert wheel.sum()>=96,('incomplete tyre',i,sign,wheel.sum())
            spindle=(abs(sign*local[:,1]-.619)<.0001)&(abs(rad-.034)<.0001)
            assert spindle.sum()>=14,('missing axle',i,sign,spindle.sum())
        for patch in patches:
            hit=table.ray_cast(Vector(patch)+(Vector((0.,0.,.064))),(0.,0.,-1.),.17)[0]
            assert hit is not None,('no ground',i,patch)
            worst=max(worst,abs(hit.z-patch[2]))
    assert worst<.001,('iron tyre or strut off apron',worst)
    print('PASS 14 wooden wheels, 7 axles and 14 supports. Maximum contact error',round(worst*1000,3),'mm.')


def cargo_cloth(xyz,faces,pigment,fabric):
    centre=xyz[faces].mean(1)
    x,y,z=centre.T
    van=fabric&(pigment!=0xab9d7c)&(abs(x+25.203)<.59)&(abs(y+60.391)<.38)&(z>.996)&(z<1.59)
    # Each cell writes the two triangles of its upper and lower skins.
    assert van.sum()==2*36*24*4,('van sack cloth',van.sum())
    sacks=faces[van].reshape(2,-1,4,3)
    under=bvh(xyz,sacks[0,:,:2].reshape(-1,3))
    upper=xyz[np.unique(sacks[1,:,2:])]
    floor=xyz[np.unique(sacks[0,:,2:])]
    assert np.min(floor[:,2])>.9999 and np.mean(floor[:,2]<1.002)>.41
    gaps=[]
    for a,b,c in upper:
        hit=under.ray_cast((a,b,1.35),(0.,0.,-1.),.41)[0]
        if hit:gaps.append(c-hit.z)
    assert min(gaps)>-.0002 and sum(abs(g)<.002 for g in gaps)>.4*len(upper),('unsupported sack',min(gaps))
    top=fabric&(abs(x+17.84)<2.59)&(abs(y+60.)<1.17)&(z>1.43)
    cover=bvh(xyz,faces[top])
    tie=np.flatnonzero(pigment==0x897253)
    bands=np.split(tie,np.flatnonzero(np.diff(tie)>1)+1)
    assert len(bands)==3,('missing rope across wagon',len(bands))
    for band in bands:
        # Twelve vertices per continuous cross-section. At either end, ten
        # faces close the two small ends tucked into the splices.
        strips=xyz[faces[band[10:-10]]].reshape(-1,12,2,3,3)
        points=np.concatenate((strips[:1,:,0,1],strips[:,:,0,2]),axis=0).mean(axis=1)
        for sign in (-1.,1.):
            radii=np.hypot(points[:,1]+60.-sign*.997,points[:,2]-1.853)
            turn=points[abs(radii-.035)<.0001]
            assert len(turn)==17 and turn[:,2].min()<1.819,('tie misses the underside',sign,len(turn))
            pin=(abs(xyz[:,0]-turn[:,0].mean(0))<.086)&(abs(xyz[:,1]+60.-sign*.997)<.025)
            stud=np.hypot(xyz[pin,1]+60.-sign*.997,xyz[pin,2]-1.853)
            assert np.sum(abs(stud-.022)<.0001)>=28,('missing pin',sign)
        # All three ropes run continuously from one drop side to the other.
        flat=points[abs(points[:,1]+60.)<.8191]
        assert len(flat)>28 and np.ptp(flat[:,1])>1.54
        for a,b,c in flat:
            hit=cover.ray_cast((a,b,c+.07),(0.,0.,-1.),.162)[0]
            assert hit and abs((c-hit.z)-.014)<.0003,('lost contact with cover',a,b,c,hit)
    print('PASS two sacks in contact, three continuous ties over the canvas and six pins.')


def cargo_support(xyz,faces,colours,textile):
    """Check the canvas, its ties, and the much narrower upper crate."""
    tri=xyz[faces]
    x,y,z=tri.mean(1).T
    # Distinguish the tarp from the small labels tacked to the crates.
    pick=textile&(abs(x+17.84)<2.58)&(abs(y+60)<1.12)&(z>1.43)
    tones,count=np.unique(colours[pick],return_counts=True)
    sheet=faces[pick&(colours==tones[count.argmax()])]
    cover=bvh(xyz,sheet)
    # Three lashings must clear both the iron side and the cloth.
    cord=colours==0x897253
    assert not cover.overlap(bvh(xyz,faces[cord])), 'tie cuts through sheet'
    # Face winding has to continue across all four edges, including the
    # high-contrast turn nearest the inspection camera.
    from collections import Counter
    edges=Counter((int(a),int(b)) for f in sheet for a,b in zip(f,(f[1],f[2],f[0])))
    boundary=[(a,b) for a,b in edges if (b,a) not in edges]
    assert max(edges.values())==1 and len(boundary)==2*(148+34),('split hem',len(boundary))
    assert xyz[np.unique(sheet),2].min()>1.811,'low corner in rail'
    # The top crate stands on two transverse battens. Test both faces of
    # each joint separately, so a floating foot cannot pass as its seat.
    local=tri-(-25.,-60.,0.)
    bases=(abs(x+25.)<2.)&(abs(y+60.)<.97)
    checked=0
    def bearing(x0,y0,z0):
        nonlocal checked
        low=bases&(abs(local[:,:,2]-z0)<.0001).all(1)
        normals=np.cross(local[:,1]-local[:,0],local[:,2]-local[:,0])
        down=bvh(xyz,faces[low&(normals[:,2]<0.)])
        up=bvh(xyz,faces[low&(normals[:,2]>0.)])
        for xi in x0:
            for yi in y0:
                for target,dz in ((up,-1.),(down,1.)):
                    contact=target.ray_cast((xi-25.,yi-60.,z0-dz*.01),(0.,0.,dz),.012)[0]
                    assert contact and abs(contact.z-z0)<.0002,('missing support',xi,yi,z0,dz)
                checked+=1
    for u,y0 in ((-1.348,-.248),(0.,.427),(1.247,-.417)):
        bearing((u-.456,u+.461),(y0-.167,y0+.17),1.593)
    bearing((-.4535,.4695),(.2556,.6376),2.186)
    bearing((-.4255,.1215),(.2556,.6376),2.225)
    assert checked==20
    print('PASS continuous canvas around four edges, clear ropes and',checked,'bearing points in van.')


def step_hangers(xyz,faces,colours):
    """Through-bolts enter the side sill. The hanging irons carry the treads."""
    framed=bvh(xyz,faces[colours==0x282927])
    count=0
    for centre,half in ((-25.,1.091),(-17.109,.925)):
        for side in (-1.,1.):
            x=centre+3.218*side
            for d in (-.197,.197):
                a=x+d
                def piece(tone,width):
                    p=xyz[np.unique(faces[colours==tone])]
                    return p[(abs(p[:,0]-a)<width)&(abs(p[:,1]+60.+half)<.235)]
                cheek=piece(0x473c33,.053)
                assert len(cheek)==8
                face=cheek[:,1].max()
                hit=framed.ray_cast((a,face-.061,.825),(0.,1.,0.),.089)[0]
                assert hit is not None and abs(hit.y-face)<.0001,('hanger off sill',a,hit,face)
                for z in (.786,.865):
                    pin=piece(0x71614d,.021)
                    pin=pin[abs(pin[:,2]-z)<.018]
                    assert len(pin)==24 and max(pin[:,1])>face+.018 and min(pin[:,1])<face-.1,('free bolt',a,z)
                bottom=piece(0x514436,.034)
                assert len(bottom)==8
                tread=xyz[np.unique(faces[colours==0x65584a])]
                tread=tread[abs(tread[:,0]-a)<.06]
                assert len(tread)==4 and abs(min(tread[:,2])-max(bottom[:,2]))<.001,('unsupported step',a)
                post=piece(0x484036,.034)
                assert min(post[:,2])<max(tread[:,2]) and max(post[:,2])>.896
                count+=1
    print('PASS',count,'steel hangers bearing on the two wagons, 16 bolts and four step plates.')


def barrow_bags():
    """All five laden barrows, including the two at the quay."""
    counts=0
    ratio=1.
    for idx in (92,95,151,257,260):
        obj=by[idx]
        xyz,faces=mesh_data(obj)
        mesh=obj.evaluated_get(dg).data
        col=np.empty((len(mesh.loops),4),'f')
        mesh.color_attributes['Tint'].data.foreach_get('color_srgb',col.ravel())
        tags=np.rint(col[::3,:3]*255).astype('i')@np.array((65536,256,1))
        covering=np.isin(tags,[0x846749,0x907344,0xaa8862,0x907851,0xa88864,0x987847])
        assert np.count_nonzero(covering)==5*38*34*4,('missing covering',idx)
        sacks=faces[covering].reshape(5,-1,4,3)
        # Both layers remain one continuous cloth with two distinct
        # faces per grid cell and no turned-over corners.
        tri=xyz[faces[covering]]
        signs=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2].reshape(-1,4)
        assert signs[:,:2].min()>0 and signs[:,2:].max()<0,('inverted panel',idx)
        for begin,end in ((0,3),(3,5)):
            surfaces=[bvh(xyz,sack.reshape(-1,3)) for sack in sacks[begin:end]]
            for j,ob in enumerate(surfaces):
                assert all(not ob.overlap(other) for other in surfaces[:j]),('same layer',idx,j)
        bottom=bvh(xyz,sacks[:3,:,:2].reshape(-1,3))
        board=.5485-(.006 if idx>=255 else 0.)
        for i,sack in enumerate(sacks):
            points=xyz[np.unique(sack[:,2:])]
            if i<3:gaps=points[:,2]-board
            else:
                gaps=[]
                for x,y,z in points:
                    pt=bottom.ray_cast((x,y,.89),(0.,0.,-1.),.51)[0]
                    gaps.append(z-(pt.z if pt else board))
                gaps=np.array(gaps)
            assert gaps.min()>-.00008,(idx,i,'bag through support',gaps.min())
            ratio=min(ratio,np.mean(abs(gaps)<.002))
            counts+=1
    assert ratio>.398,('bag support',ratio)
    print('PASS',counts,'sacks on the barrows. At least',round(100*ratio,1),'per cent of underside points supported.')


def case_slips(xyz,faces,colours,planks):
    u,v,z=xyz[faces].mean(1).T
    panel=(colours==0xab9d7c)&(abs(v+60.)<1.)&(u>-29.)&(u< -13.)&(z>1.)
    rows=np.flatnonzero(panel)
    assert len(rows)==18*12,('paper slips',len(rows))
    wood=bvh(xyz,faces[planks])
    for row in rows.reshape(-1,12):
        samples=xyz[np.unique(faces[row])]
        x=samples[:,0]
        assert np.ptp(x)<.0036,('thick paper',np.ptp(x))
        gaps=[]
        for p in samples:
            gaps.append(wood.find_nearest(p)[3])
        assert max(gaps)<.0036 and np.median(gaps)<.00032,('slip off the wood',gaps)
    print('PASS 18 paper slips touch the planked ends of the wagon loads.')


def freight_cloth():
    xyz,faces=mesh_data(by[184])
    mesh=by[184].evaluated_get(dg).data
    colours=np.empty((len(mesh.loops),4),'f')
    mesh.color_attributes['Tint'].data.foreach_get('color_srgb',colours.ravel())
    pigment=np.rint(colours[::3,:3]*255).astype('i')@np.array((65536,256,1))
    slots=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',slots)
    indices=[mesh.materials.find(k) for k in ('粗麻・縫袋','艙蓋與遮篷・風化帆布')]
    assert min(indices)>=0 and np.all(np.isin(indices,np.unique(slots)))
    step_hangers(xyz,faces,pigment)
    case_slips(xyz,faces,pigment,slots==mesh.materials.find("港棧・杉板與橫撐"))
    panel=mesh.materials.find('鐵車・拉門直板')
    assert panel>=0 and np.sum(slots==panel)>=276
    for check in (cargo_cloth,cargo_support):
        check(xyz,faces,pigment,np.isin(slots,indices))


def wagon_contact():
    xyz,faces=mesh_data(by[184])
    triangles=xyz[faces]
    # Two 12.5 m rails per side with a narrow break over the joint.
    rail_faces=(np.ptp(triangles[:,:,0],axis=1)>12.49)&(abs(triangles[:,:,2]-.0235)<.0001).all(axis=1)
    rail=bvh(xyz,faces[rail_faces])
    assert int(rail_faces.sum())==8
    for side in (-1,1):
        y=-60.+side*.5335
        for dx in (-.008,.008):
            assert rail.ray_cast((-25.+dx,y,.12),(0.,0.,-1.),.2)[0] is not None
        assert rail.ray_cast((-25.,y,.12),(0.,0.,-1.),.2)[0] is None
        for dx in (-.172,-.061,.061,.172):
            distance=np.hypot(xyz[:,0]+25.-dx,xyz[:,2]+.029)
            ring=xyz[abs(distance-.0105)<.00005]
            for sign in (-1,1):
                assert np.count_nonzero(abs(ring[:,1]-y-sign*.028)<.00005)>=8,('bolt',side,dx,sign)
    print('PASS two 4 mm rail joints and eight transverse bolts under the freight cars.')
    worst=0.
    for centre in (-25.,-17.109):
        for sign in (-1,1):
            x=centre+sign*2.02
            for side in (-1,1):
                y=-60.+side*.5335
                radius=np.hypot(xyz[:,0]-x,xyz[:,2]-.4035)
                tread=(abs(radius-.38)<.0001)&(abs(xyz[:,1]-y)<.04)
                band=xyz[tread]
                assert len(band)>=96,('incomplete running circle',x,y,len(band))
                hit=rail.ray_cast((x,y,.1),(0.,0.,-1.),.16)[0]
                assert hit is not None,('rail missing',x,y)
                bottom=band[band[:,2]<.024]
                assert bottom[:,1].min()<y<bottom[:,1].max()
                worst=max(worst,abs(hit.z-bottom[:,2].min()))
                flange=xyz[(abs(radius-.394)<.0001)&(abs(xyz[:,1]-y)<.074)]
                assert len(flange)>=96 and (side*(y-flange[:,1])>.046).all(),('flange',x,y)
    assert worst<.0002,('rail gap',worst)
    # The timber case has two continuous bindings. Each one bears on
    # the lid battens and turns underneath a pin at both ends.
    for dx in (-.6005,.6005):
        centre=-17.109+2.536+dx
        cord=xyz[(abs(xyz[:,0]-centre)<.0001)&(xyz[:,2]>1.77)]
        for edge in (-.79,-.024):
            corner=cord[abs(cord[:,1]+60.-edge)<.00015]
            assert np.min(abs(corner[:,2]-2.478))<.00015,('off the lid',centre,edge)
        for sign in (-1,1):
            radius=np.hypot(cord[:,1]+60.-1.037*sign,cord[:,2]-1.846)
            around=cord[abs(radius-.056)<.00013]
            assert len(around)>=10 and around[:,2].min()<1.793,('missing turn',centre,sign)
    print('PASS two cargo bindings bear on the lid and loop under all four pins.')
    # The two opposing centre knuckles meet at three different depths.
    for lateral,offset in ((0.,0.),(.044,-.0435),(.077,-.0705)):
        target=(-21.0545+offset,-60.+lateral,.899)
        assert np.linalg.norm(xyz-target,axis=1).min()<.0012,('coupler gap',target)
    # The two unconnected ends keep a real opening between the
    # pivoting knuckle and the fixed cheek. Sight into the mouth
    # and then across it, just above and below its mid-height.
    cars=bvh(xyz,faces)
    for sign,centre in ((-1,-25.),(1,-17.109)):
        for z in (.784,.833):
            start=(centre+4.14*sign,-60.,z)
            end=cars.ray_cast(start,(-sign,0,0),.5)
            assert end[0] is not None and .245<end[3]<.334,('coupler throat',sign,z,end)
            opening=(centre+3.955*sign,-60.,z)
            widths=[]
            for d in (-1,1):
                ray=cars.ray_cast(opening,(0,d,0),.25)
                assert ray[0] is not None and ray[3]>.057,('coupler mouth',sign,z,ray)
                widths.append(ray[3])
            assert .157<sum(widths)<.299,(sign,z,widths)
    print('PASS both outer couplers open between their knuckles and cheeks.')
    print('PASS two coupled wagons, 8 wheels on both rail heads. Maximum gap',round(worst*1000,3),'mm.')


def works_view():
    # Camera 08 looks over the waiting consignments towards the carrier.
    # A projection-only overlap still reads as standing on the sacks.
    apron=bvh(*mesh_data(by[190]))
    worker=by[251]
    count=0
    for f in range(1129,1273):
        scene.frame_set(f)
        eye=scene.camera.matrix_world.translation
        p,_=mesh_data(worker)
        feet=p[p[:,2]<.128]
        assert len(feet)>4,('missing feet',f)
        # Test the nearest and farthest edges as well as the middle.
        for q in (feet.mean(0),feet[feet[:,0].argmin()],feet[feet[:,0].argmax()]):
            ray=Vector(q)-eye
            assert apron.ray_cast(eye,ray.normalized(),ray.length-.03)[0] is None,('feet obscured by cargo',f,q)
            count+=1
    print('PASS factory berth. Clear sight to the carrier’s feet at',count,'samples.')


loose_grit()
tyre_contact()
barrow_bags()
wagon_contact()
freight_cloth()
works_view()
