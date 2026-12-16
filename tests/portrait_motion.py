"""Audit the clerk, fifteen pedestrians, six carriers and the two lifters.

Run in a fresh Blender background process on the packed scene. Checks the
evaluated mesh in its instantaneous scalp frame, without camera assumptions.
"""
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


def read(elements,field,width=3,dtype='f'):
    data=np.empty((len(elements),width),dtype=dtype)
    elements.foreach_get(field,data.ravel())
    assert np.isfinite(data).all(),field
    return data[:,0] if width==1 else data


def has_lip_surface(socket):
    """Trace through the final skin transfer to the lip's rest coordinates."""
    pending=[link.from_node for link in socket.links]
    seen=set()
    while pending:
        node=pending.pop()
        if node in seen:
            continue
        seen.add(node)
        if node.type=='ATTRIBUTE' and node.attribute_name=='Lip surface':
            return True
        pending.extend(link.from_node for pin in node.inputs for link in pin.links)
    return False


def axes(triangle):
    a,b,c=triangle
    u=b-a
    u/=np.linalg.norm(u)
    w=np.cross(u,c-a)
    w/=np.linalg.norm(w)
    return np.column_stack((u,np.cross(w,u),w))


def neck_cut(rest,t):
    """Open edges of the head must lie beneath the shirt opening."""
    edges=np.sort(np.stack((t,np.roll(t,-1,axis=1)),axis=-1).reshape(-1,2),axis=1)
    boundary,counts=np.unique(edges,axis=0,return_counts=True)
    v=np.unique(boundary[counts==1])
    throat=v[rest[v,2]<.015]
    assert len(throat)>20 and rest[throat,2].max()<-.05,(len(throat),rest[throat,2].max())
    return throat


def check_skin(section,points,frame):
    """Contact is allowed along shared edges, never through distant faces."""
    for name,(index,faces) in section.items():
        tree=BVHTree.FromPolygons(points[index],faces,all_triangles=True)
        for a,b in tree.overlap(tree):
            if a<b and not set(faces[a]).intersection(faces[b]):
                raise AssertionError((name,frame,index[faces[a]],index[faces[b]]))


def check_alar_rim(rest,skin):
    """Both openings need a curved free edge and a connected outer fold."""
    x,y,z=rest.T
    patch=(abs(x)<.024)&(y<-.089)&(abs(z-.0586)<.010)
    edges=np.stack((skin,np.roll(skin,-1,axis=1)),axis=-1).reshape(-1,2)
    edges=edges[patch[edges].any(axis=1)]
    _,counts=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert len(counts) and (counts==2).all()
    surface=BVHTree.FromPolygons(rest,skin,all_triangles=True)
    for sign in (-1,1):
        h=[surface.ray_cast((sign*x,-.09875,.0465),(0.,0.,1.))[0].z
           for x in (.006,.010,.014)]
        arch=1000.*(h[1]-.5*(h[0]+h[2]))
        print('Alar arch (mm)',sign,round(arch,3))
        assert .52<arch<2.1


def lid_opening(tree,slots,frame):
    """Measure the eyelid gap at the optical centre, not in camera pixels."""
    gaps=[]
    lower=[]
    for side in (-1,1):
        rays=[tree.ray_cast((side*.0304,-.13,height),(0,1,0))[2]
              for height in np.arange(.096,.114,.0001)]
        assert None not in rays
        open_rows=np.flatnonzero(slots[rays]!=0)
        assert len(open_rows) and np.all(np.diff(open_rows)==1)
        gaps.append(len(open_rows)*.1)
        lower.append(96.+open_rows[0]*.1)
    print('Lid opening (mm)',frame,np.round(gaps,1))
    assert 5.<min(gaps)<=max(gaps)<10.5
    return np.array(gaps),np.array(lower)


def lower_lash_roots(tri,slots):
    # Every fibre uses consecutive vertices. A cut between two numbers
    # belongs to a strand if a triangle spans it. The lower lashes have
    # four triangular cross sections followed by their tapered tip.
    ids,faces=np.unique(tri[slots==4],return_inverse=True)
    faces=faces.reshape(-1,3)
    spans=np.zeros(len(ids),int)
    np.add.at(spans,faces.min(1),1)
    np.add.at(spans,faces.max(1),-1)
    ends=np.flatnonzero(np.cumsum(spans)==0)
    fibres=np.split(ids,ends[:-1]+1)
    roots=np.asarray([f[:3] for f in fibres if len(f)==13])
    assert roots.shape==(48,3)
    return roots


def skin_sections(rest,tri,slots):
    x,y,z=rest[tri].mean(1).T
    sections={}
    for name,mask in (
        ('outer ear',(abs(x)>.071)&(y>-.014)&(y<.034)&(z>.057)&(z<.122)),
        ('lips',(abs(x)<.034)&(y<-.07)&(z>.014)&(z<.044)),
        ('jaw and throat',(abs(x)<.071)&(y<.01)&(z>-.04)&(z<.041)),
        ('lids',(abs(x)<.052)&(y<-.055)&(z>.086)&(z<.119)),
        ('nose',(abs(x)<.027)&(y<-.072)&(z>.043)&(z<.077))):
        ids,group=np.unique(tri[(slots==0)&mask],return_inverse=True)
        assert len(ids)>1000
        sections[name]=(ids,group.reshape(-1,3))
    if np.any((slots==6)&(z<.046)):
        # Test the whole opening as well as the skin. The tip of the
        # tongue and the eight upper crowns are separate closed solids.
        assert len(np.unique(tri[slots==6]))>1000
        assert len(np.unique(tri[slots==7]))>500
        mouth=((slots==0)&(abs(x)<.034)&(y<-.041)&(z>.012)&(z<.046))
        ids,group=np.unique(tri[mouth|(slots==6)|(slots==7)],return_inverse=True)
        sections['mouth']=(ids,group.reshape(-1,3))
    return sections


def covered_mouth(section,points,frame):
    """No open sightline through the lip corners or behind the incisors."""
    ids,faces=section['mouth']
    tree=BVHTree.FromPolygons(points[ids],faces,all_triangles=True)
    for x in np.arange(-.023,.0231,.001):
        for z in np.arange(.024,.0312,.0002):
            hit=tree.ray_cast((x,-.138,z),(0.,1.,0.))[0]
            assert hit is not None and hit.y<-.045,(frame,x,z)


root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
import sys
sys.path.insert(0,str(root/'src'))
from portrait_views import requests as portrait_requests

def check_requests():
    defaults=portrait_requests((193,475,709,827,1128))
    assert defaults==[(66,193),(83,475),(141,709),(173,827),(202,1128)]
    assert portrait_requests((263,),68)==[(68,263)]
    assert portrait_requests((),add=('73:340,384','74:340,384'))==[
        (73,340),(73,384),(74,340),(74,384)]
    assert portrait_requests((744,),add=('143:744','146:737,744'))==[
        (141,744),(143,744),(146,737),(146,744)]
    together=portrait_requests((193,709,1128),add=('68:263','71:340','83:475,496','235:1112,1116,1128'))
    assert together==[(66,193),(141,709),(202,1128),(68,263),(71,340),
                     (83,475),(83,496),(235,1112),(235,1116),(235,1128)]
    for invalid in ((),('71:1001',),('71:333,333',),('0:709',),('83:475,',),('75',)):
        try:
            portrait_requests((),add=invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    print('PASS multi-actor camera selection and duplicate checks')


check_requests()
scene=bpy.context.scene
face,=[o for o in scene.objects if o.get('actor')==141]
passer,=[o for o in scene.objects if o.get('actor')==140]
merchant,=[o for o in scene.objects if o.get('actor')==139]
merchant_triangles=read(merchant.data.loop_triangles,'vertices',3,'i')
merchant_slots=read(merchant.data.loop_triangles,'material_index',1,'i')
merchant_pupils=np.unique(merchant_triangles[merchant_slots==3])
other_triangles=read(passer.data.loop_triangles,'vertices',3,'i')
other_slots=read(passer.data.loop_triangles,'material_index',1,'i')
other_pupils=np.unique(other_triangles[other_slots==3])
assert face.parent['actor_id']==141 and not face.hide_render
modifier,=[m for m in face.modifiers if m.type=='NODES']
assert modifier.show_render and modifier.show_viewport
animated=modifier.node_group.animation_data
assert animated and animated.action and not animated.drivers and not animated.nla_tracks
assert tuple(face['expression_blinks'])==(603,728)
mesh=face.data
anchors=np.asarray(face['expression_basis'])
hair,=[o for o in face.children if o.get('scalp_binding')]
assert tuple(hair.parent_vertices)==tuple(anchors)
rest=read(mesh.attributes['HeadRest'].data,'vector')
basis=axes(rest[anchors])
tri=read(mesh.loop_triangles,'vertices',3,'i')
slots=read(mesh.loop_triangles,'material_index',1,'i')
skin=np.unique(tri[slots==0])
teeth=np.unique(tri[slots==6])
tongue=np.unique(tri[slots==7])
colour,=[n for n in mesh.materials[4].node_tree.nodes if n.type=='VALTORGB']
assert all(max(e.color[:3])<.10 for e in colour.color_ramp.elements)
zones=read(mesh.attributes['Lid lip moisture'].data,'vector')
assert not zones[tri[slots!=0]].any() and zones.min()>=0. and zones.max()<=1.
lip=read(mesh.attributes['Lip surface'].data,'vector')
assert not lip[tri[slots!=0]].any()
rolled=zones[:,1]>.10
assert rolled.sum()>100 and np.max(abs(rest[rolled,0]))<.023
assert np.ptp(lip[rolled,0])>.030 and np.max(abs(lip[rolled,2]))<.010
assert lip[rolled,2].min()<-.006 and lip[rolled,2].max()>.004
assert .03<zones[rolled,2].max()<.08
shader=mesh.materials[0].node_tree.nodes.get('Principled BSDF')
for channel in ('Base Color','Normal','Coat Normal','Roughness'):
    assert has_lip_surface(shader.inputs[channel]),channel
grain=read(mesh.attributes['Skin rest'].data,'vector')
assert np.max(np.linalg.norm(grain[zones[:,0]>.5]-rest[zones[:,0]>.5],axis=1))>.004
scatter=read(mesh.attributes['Translucent skin'].data,'value',1)
assert scatter.min()>=0. and .8<scatter.max()<=1. and not scatter[tri[slots!=0]].any()
regions=read(mesh.attributes['Skin regions'].data,'vector')
assert not regions[tri[slots!=0]].any() and regions.min()>=0. and regions.max()<=1.
assert (regions.max(axis=0)>[.65,.61,.56]).all()
fields=read(mesh.attributes['Facial regions'].data,'vector')
assert not fields[tri[slots!=0]].any() and fields.min()>=0. and fields.max()<=1.
assert (fields.max(axis=0)>[.64,.5,.49]).all()
exposure=read(mesh.attributes['Exposed skin'].data,'vector')
assert not exposure[tri[slots!=0]].any() and exposure.min()>=0. and exposure.max()<=1.
assert (exposure.max(axis=0)>[.6,.44,.65]).all()
detail=read(mesh.attributes['Lower lid and cheek'].data,'vector')
assert not detail[tri[slots!=0]].any()
assert detail[:,:2].min()>=0. and detail[:,:2].max()<=1.
assert (detail[:,:2].max(axis=0)>.84).all()
assert any(n.type=='ATTRIBUTE' and n.attribute_name=='Lower lid and cheek'
           and n.outputs['Vector'].is_linked for n in mesh.materials[0].node_tree.nodes)
stubble=read(mesh.attributes['Shaved skin'].data,'value',1)
assert not stubble[tri[slots!=0]].any() and stubble.min()>=0. and .95<stubble.max()<=1.
# The lower cut belongs inside the collar. Verify open boundary edges on
# the entire source skin, excluding the mouth, eyelids and other geometry.
throat=neck_cut(rest,tri[slots==0])
check_alar_rim(rest,tri[slots==0])
pupil=np.unique(tri[slots==3])
sides=[pupil[rest[pupil,0]*s>0.] for s in (-1,1)]
assert all(len(side)>70 for side in sides)
# The optically active surface now lies in front of both irises. Test it
# separately so the transparent layer cannot hide missing iris geometry.
glass=mesh.materials[8].node_tree
lens,=[n for n in glass.nodes if n.type=='BSDF_GLASS']
assert 1.32<lens.inputs['IOR'].default_value<1.39 and lens.outputs[0].is_linked
film_node=lens.inputs['Normal'].links[0].from_node
assert film_node.type=='BUMP' and film_node.inputs['Height'].is_linked
assert lens.inputs['Roughness'].is_linked
roughness=lens.inputs['Roughness'].links[0].from_node
assert roughness.inputs[0].is_linked
assert roughness.inputs[0].links[0].from_socket==film_node.inputs['Height'].links[0].from_socket
iris=mesh.materials[2].node_tree
assert any(n.type=='ATTRIBUTE' and n.attribute_name=='HeadRest'
           and n.outputs['Vector'].is_linked for n in iris.nodes)
for side in sides:
    pole=np.c_[rest[side,0]-np.sign(rest[side,0])*.0304,rest[side,2]-.1058]
    radius=np.linalg.norm(pole/[.01525,.01465],axis=1)
    edge=radius[radius>.122]
    assert len(edge)>60 and .003<np.ptp(edge)<.011
cap,outer=np.unique(tri[slots==8],return_inverse=True)
disk,inner=np.unique(tri[(slots==2)|(slots==3)],return_inverse=True)
assert not np.intersect1d(cap,disk).size
hemispheres=[cap[rest[cap,0]*s>0.] for s in (-1,1)]
assert all(len(v)>800 for v in hemispheres)
# Use the geometric pole of the aperture. On an aspheric surface the
# most forward vertex need not lie on the optical axis.
poles=[v[np.hypot(rest[v,0]-.0304*s,rest[v,2]-.1058).argmin()]
       for s,v in zip((-1.,1.),hemispheres)]
down=np.unique(tri[slots==9])
lower_lashes=lower_lash_roots(tri,slots)
face_hair=tri[slots==4]
whiskers=np.unique(face_hair[rest[face_hair,2].max(1)<.060]).reshape(-1,7)
assert len(whiskers)>1700
assert len(down)>11000 and not len(down)%7
assert any(n.type=='BSDF_TRANSLUCENT' for n in mesh.materials[9].node_tree.nodes)
strands=read(hair.data.attributes['position'].data,'vector').reshape(-1,8,3)
segment=np.diff(strands,axis=1)
assert len(strands)==hair['root_count']
assert (np.sum(segment[:,:-1]*segment[:,1:],axis=2)>=0.).all()
print('Clerk, tapered hairs without a reversed tip',len(strands))
x,y,z=rest[tri].mean(1).T
sections=skin_sections(rest,tri,slots)
region=(slots<=3)&(z>.08)&(z<.125)&(abs(x)>.008)&(abs(x)<.061)&(y<-.061)
indices,inverse=np.unique(tri[region],return_inverse=True)
clipped=inverse.reshape(-1,3).tolist()
types=slots[region]
mouth=((slots==0)|(slots==6)|(slots==7))&(abs(x)<.034)&(z>.006)&(z<.049)&(y<-.041)
oral_index,components=np.unique(tri[mouth],return_inverse=True)
oral_faces=components.reshape(-1,3).tolist()
oral_slots=slots[mouth]
mouth_step=.00004
mouth_rays=[(x,-.138,z) for x in (-.006,-.003,.0,.003,.006)
            for z in np.arange(.0236,.0308,mouth_step)]
separation={}
openings={}
lower_margin={}
origins=[[(side*float(x),-.128,float(z))
          for x in np.arange(.018,.044,.0016)
          for z in np.arange(.098,.111,.0008)] for side in (-1,1)]
dense=[(.001*side*x,-.132,.001*z) for side in (-1.,1.)
       for x in np.arange(16.125,44.9,.125)
       for z in np.arange(97.55,107.55,.1)]
corners=[skin[np.linalg.norm(rest[skin]-[s*.020,-.086,.029],axis=1).argmin()] for s in (-1,1)]
alae=[skin[np.linalg.norm(rest[skin]-[s*.017,-.096,.058],axis=1).argmin()] for s in (-1,1)]
features=[skin[np.linalg.norm(rest[skin]-m,axis=1).argmin()] for m in
          ((-.016,-.085,.121),(.016,-.085,.121),(.0,-.091,.023),(.0,-.091,.031))]
cheeks=[skin[np.linalg.norm(rest[skin]-[s*.032,-.081,.057],axis=1).argmin()] for s in (-1,1)]
graphs=bpy.context.evaluated_depsgraph_get()
film=range(553,745)
counts=np.zeros((len(film),2,5),dtype='i')
look=[]
lips=[]
muscles=[]
cheek_motion=[]
headings=[]
errors=[]
early={139:[],140:[]}
directions=[]
binocular=[]
road_errors=[]
after_blink=[]
contacts=(553,568,575,582,602,603,604,621,628,636,665,695,
          706,709,715,718,721,727,728,729,730,737,740,744)
for i,f in enumerate(film):
    scene.frame_set(f)
    posed=face.evaluated_get(graphs)
    p=read(posed.data.vertices,'co')
    transform=axes(p[anchors])@basis.T
    world=np.array(face.matrix_world.to_3x3())@transform
    headings.append(np.arctan2(-world[0,1],world[1,1]))
    local=(p-p[anchors[0]])@transform+rest[anchors[0]]
    assert np.max(np.abs(rest[anchors]-local[anchors]))<.0004,f
    assert np.max(np.abs(rest[teeth]-local[teeth]))<.0001,f
    if f in contacts:
        check_skin(sections,local,f)
        covered_mouth(sections,local,f)
        if f in (602,603,604,715,727,728,729,730,744):
            outer_skin=BVHTree.FromPolygons(local,tri[slots==0],all_triangles=True)
            roots=local[lower_lashes].mean(1)
            gap=max(outer_skin.find_nearest(pt)[3] for pt in roots)
            assert gap<.0002,(f,gap)
            print('Lower lashes',f,len(roots),'roots, gap (mm)',round(gap*1000.,3))
        if f in (715,728,744):
            # A glance, a blink and the turn back all stretch the
            # mouth. The pigment and relief stay on their vertices.
            coords=read(posed.data.attributes['Lip surface'].data,'vector')
            assert np.array_equal(coords[rolled],lip[rolled]),f
            # Each fine hair has two three-point sections and a tip.
            fibres=local[down].reshape(-1,7,3)
            roots=fibres[:,:3].mean(1)
            gap=max(outer_skin.find_nearest(pt)[3] for pt in roots)
            assert gap<.00022,(f,gap)
            assert np.max(np.linalg.norm(fibres[:,-1]-roots,axis=1))<.0022
            print('Fine hairs',f,len(roots),'roots, gap (mm)',round(gap*1000.,3))
            # Check short shaved hairs separately from the softer down.
            # A follicle at the upper lip follows the muscle as he opens
            # his mouth, including the connected upper lip contact mask.
            roots=local[whiskers[:,:3]].mean(1)
            distance=max(outer_skin.find_nearest(pt)[3] for pt in roots)
            length=np.linalg.norm(local[whiskers[:,-1]]-roots,axis=1)
            assert distance<.00015 and length.max()<.00083,(f,distance,length.max())
            print('Shaved hairs',f,len(roots),'roots, gap (mm)',round(distance*1000.,3))
        exterior=BVHTree.FromPolygons(local[cap],outer.reshape(-1,3),all_triangles=True)
        interior=BVHTree.FromPolygons(local[disk],inner.reshape(-1,3),all_triangles=True)
        assert not exterior.overlap(interior),f
        for sign,v,pole in zip((-1.,1.),sides,poles):
            centre=np.array([.0304*sign,-.066,.1058])
            pupil_centre=local[v].mean(0)
            distance=np.linalg.norm(pupil_centre-local[pole])
            axis=Vector(local[pole]-centre)
            assert .0024<distance<.0032,(f,sign,distance)
            assert axis.angle(Vector(pupil_centre-centre))<.007,(f,sign)
    if f==718:
        assert np.mean(local[tongue,2]-rest[tongue,2])<-.00031
    if f>=696:
        # At the centre of the lips, measure the aperture in the rest
        # frame of the moving head. No ray may leave the rear of the face.
        oral=BVHTree.FromPolygons(local[oral_index].tolist(),oral_faces,all_triangles=True)
        hits=[oral.ray_cast(pt,(0.,1.,0.)) for pt in mouth_rays]
        assert all(h[2] is not None for h in hits),f
        opening=np.array([h[0].y>-.082 for h in hits]).reshape(5,-1)
        separation[f]=float(1000.*mouth_step*opening.sum(axis=1).max())
        if f in (715,718,721):
            assert sum(oral_slots[h[2]]==6 for h in hits)>4,f
    tree=BVHTree.FromPolygons(local[indices].tolist(),clipped,all_triangles=True)
    if f in (715,721,737,740,744):
        openings[f],lower_margin[f]=lid_opening(tree,types,f)
    if f in (603,728):
        for origin in dense:
            _,_,hit,skin_depth=tree.ray_cast(origin,(0,1,0))
            assert hit is not None and types[hit]==0,(f,origin,hit)
            gap=exterior.ray_cast(origin,(0,1,0))[3]
            assert gap is None or skin_depth<gap,(f,origin,gap)
    for eye,grid in enumerate(origins):
        for origin in grid:
            hit=tree.ray_cast(origin,(0,1,0))[2]
            counts[i,eye,4 if hit is None else types[hit]]+=1
    look.append([local[s,0].mean() for s in sides])
    lips.append(local[corners,2])
    muscles.append(local[features,2])
    cheek_motion.append(local[cheeks,2])
    # Compare the dynamic optical axis with all three fixations in the
    # shot, using each actual pedestrian's moving pupil centres.
    centre=np.array([0.,-.066,.1058])
    actual=Vector(world@(local[pupil].mean(0)-centre))
    directions.append(actual.normalized())
    if f>=730:
        after_blink.append(local[alae,2])
    if 738<=f<=744:
        # His second fixation is on the crossing beyond the walker.
        # Check each eye against that same place in the street.
        target=Vector((-64.,1.,0.))
        for side,ids in zip((-1.,1.),sides):
            origin=centre+[.0304*side,0.,0.]
            eye=posed.matrix_world@Vector((origin-rest[anchors[0]])@transform.T+p[anchors[0]])
            axis=Vector(world@(local[ids].mean(0)-origin))
            road_errors.append(np.rad2deg(axis.angle(target-eye)))
            assert axis.angle(scene.camera.matrix_world.translation-eye)>.17
    if 568<=f<=582 or 620<=f<=636 or 709<=f<=716:
        actor,ids=(merchant,merchant_pupils) if f<600 else (passer,other_pupils)
        q=actor.evaluated_get(graphs)
        target=q.matrix_world@Vector(read(q.data.vertices,'co')[ids].mean(0))
        eye=posed.matrix_world@Vector((centre-rest[anchors[0]])@transform.T+p[anchors[0]])
        if f<700:
            early[actor['actor']].append(np.rad2deg(actual.angle(target-eye)))
            continue
        errors.append(np.rad2deg(actual.angle(target-eye)))
        angles=[]
        for side,ids in zip((-1.,1.),sides):
            origin=centre+[.0304*side,0.,0.]
            eye=posed.matrix_world@Vector((origin-rest[anchors[0]])@transform.T+p[anchors[0]])
            axis=Vector(world@(local[ids].mean(0)-origin))
            angles.append(np.rad2deg(axis.angle(target-eye)))
        binocular.append(angles)
visible=counts[:,:,1:4].sum(axis=2)
shut=np.flatnonzero(visible.max(axis=1)==0)+film.start
print('Clerk, fully shut:',shut.tolist(),'missed:',counts[:,:,4].sum(),
      'rays:',counts.sum(),'neck cut z (mm):',(1000*rest[throat,2].max()).round(2))
print('Gaze excursion (mm):',np.ptp(look,axis=0)*1000,
      'mouth corners (mm):',np.ptp(lips,axis=0)*1000,
      'head turn (deg):',np.rad2deg(np.ptp(headings)))
assert not counts[:,:,4].any()
assert shut.tolist()==[603,728],[(f,visible[f-film.start].tolist()) for f in (603,728)]
active=[f-film.start for f in film if min(abs(f-t) for t in shut)>2]
assert np.all(counts[active,:,1]>0)
assert np.all(counts[active,:,2:4].sum(axis=2)>0)
assert np.ptp(look,axis=0).min()>.002 and np.ptp(lips,axis=0).max()>.0015
tips=1000.*np.asarray(lips)[737-film.start:].T
release=tips[0]-tips[1]
print('Lateral lip height difference, 737–744 (mm)',np.round(release,2))
assert .72<release[0]-release[-1]<3.1
assert np.max(abs(np.diff(release)))<.83
assert .21<np.ptp(headings)<.57
assert len(early[139])==15 and len(early[140])==17
assert max(early[139]+early[140])<2.
steps=np.rad2deg([a.angle(b) for a,b in zip(directions,directions[1:])])
assert max(steps)<10.
print('Merchant and first look, peak gaze error (degrees):',
      round(max(early[139]),2),round(max(early[140]),2),
      'largest inter-frame change (degrees):',round(max(steps),2))
print('Frames 709–716, optical axis to other walker (degrees):',np.round(errors,2))
assert max(errors)<6. and np.median(errors)<3.5
print('Individual eyes, peak angle (degrees):',np.round(np.max(binocular,axis=0),2))
assert np.max(binocular)<6. and np.max(np.median(binocular,axis=0))<3.5
assert len(road_errors)==14 and max(road_errors)<1.,road_errors
breath=1000.*np.ptp(after_blink,axis=0)
assert breath.min()>.35 and breath.max()<2.5,breath
print('Across the road, peak error (degrees):',round(max(road_errors),2),
      'alar movement (mm):',np.round(breath,2))
left,right,lower,upper=np.asarray(muscles).T*1000.
attention=slice(699-film.start,729-film.start)
lift=np.ptp((left-right)[attention])
release=np.ptp((upper-lower)[attention])
print('Frames 699–728, brow asymmetry and lip excursion (mm):',round(lift,2),round(release,2))
assert lift>.35 and release>.35
reaction=slice(709-film.start,745-film.start)
response=1000.*np.asarray(cheek_motion)[reaction]
peak_brow=np.argmax((left-right)[attention])+699
peak_cheek=np.argmax(response[:,0])+709
print('Inner brow and near cheek peak frames',peak_brow,peak_cheek)
assert 709<=peak_brow<724 and 730<peak_cheek<741
assert 1.<lift<3.5 and .4<np.ptp(response[:,0]-response[:,1])<3.
assert np.max(abs(np.diff(response,axis=0)))<.82
# Through the last step, the mouth and cheek lift together and the lower
# rim follows them. Check both sides in the moving head frame so a change
# in camera angle or an upper lid alone cannot supply the whole effect.
rise=1000.*(lips[737-film.start]-lips[721-film.start])
cheek_rise=response[737-709]-response[721-709]
lid_rise=lower_margin[737]-lower_margin[721]
print('Smile, rise at corners, cheeks and lower lids (mm)',
      np.round(rise,2),np.round(cheek_rise,2),np.round(lid_rise,2))
assert rise.min()>1.25 and cheek_rise.min()>1.25 and lid_rise.min()>.68
assert (openings[721]-openings[737]).min()>1.6
assert (lower_margin[737]-lower_margin[744]).min()>.35
assert .9<separation[718]<1.45 and separation[744]<.45
assert .4<separation[740]<.92
assert max(abs(np.diff(list(separation.values()))))<.34
print('Lip opening near the midline (mm):',
      {f:round(separation[f],2) for f in (709,715,718,721,728,737,740,744)})
print('PASS ear, lip, jaw, throat, lid and nose intersections at',len(contacts),'poses')
print('PASS',len(dense)*2,'additional lid probes at complete closure')
print('PASS 192 evaluated frames, two independently timed blinks, gaze, lips and head')

# A surface can pass through the other lid between two integer frames.
# Sample both the closing and opening strokes, including motion-blur times.
around=[blink+offset/16. for blink in (603,728) for offset in range(-20,25)]
for f in around:
    scene.frame_set(int(f),subframe=f%1.)
    posed=face.evaluated_get(graphs)
    check_skin({'lids':sections['lids']},read(posed.data.vertices,'co'),f)
print('PASS',len(around),'lid positions sampled at 1/16 frame')


def check_spectacles(actor,frames):
    """Audit the actual paired optical surfaces, attachment and clearances."""
    face,=[o for o in scene.objects if o.get('actor')==actor]
    body=face.parent
    head=body.vertex_groups['Head'].index
    masked=body.vertex_groups['Replaced skin'].index
    groups=[{g.group for g in v.groups} for v in body.data.vertices]
    hidden=[p for p in body.data.polygons if body.data.materials[p.material_index].name.startswith('06 ')
            and all(head in groups[i] for i in p.vertices)]
    assert len(hidden)==384 and all(masked in groups[i] for p in hidden for i in p.vertices)
    m=face.data
    glass=m.materials[7].node_tree
    shader=glass.nodes.get('Principled BSDF')
    assert abs(shader.inputs['IOR'].default_value-1.514)<.001
    assert shader.inputs['Transmission Weight'].default_value==1.
    assert glass.nodes.get('Material Output').inputs['Surface'].is_linked
    rest=read(m.attributes['HeadRest'].data,'vector')
    anchors=np.asarray(face['expression_basis'])
    basis=axes(rest[anchors])
    tri=read(m.loop_triangles,'vertices',3,'i')
    slots=read(m.loop_triangles,'material_index',1,'i')
    parts={}
    for slot in (0,6,7,8,9):
        t=tri[slots==slot]
        ids,inverse=np.unique(t,return_inverse=True)
        parts[slot]=ids,inverse.reshape(-1,3)
        if slot:
            assert len(ids)>400
            edges=np.stack((t,np.roll(t,-1,axis=1)),axis=-1).reshape(-1,2)
            _,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
            assert (count==2).all(),(actor,slot)
    pads=[]
    ears=[]
    for f in frames:
        scene.frame_set(f)
        p=read(face.evaluated_get(graphs).data.vertices,'co')
        local=1000.*((p-p[anchors[0]])@(axes(p[anchors])@basis.T)+rest[anchors[0]])
        trees={slot:BVHTree.FromPolygons(local[ids],t,all_triangles=True)
               for slot,(ids,t) in parts.items()}
        for slot in (6,7,8,9):
            assert not trees[slot].overlap(trees[0]),(actor,f,slot)
        for side in (-1.,1.):
            for offset in (-19.,0.,19.):
                ray=(side*31.9+offset,-132.,105.3)
                front,n,_,_=trees[7].ray_cast(ray,(0,1,0))
                assert front is not None and n.y<-.8
                rear,n,_,_=trees[7].ray_cast(front+Vector((0.,.04,0.)),(0,1,0))
                assert rear is not None and n.y>.8
                assert 1.4<rear.y-front.y<2.2,(actor,f,side,rear.y-front.y)
            for slot,distances in ((8,pads),(9,ears)):
                sites=local[parts[slot][0]]
                sites=sites[sites[:,0]*side>0.]
                if slot==9:
                    sites=sites[(sites[:,1]>2.)&(sites[:,1]<19.)]
                distances.append(min(trees[0].find_nearest(p)[3] for p in sites))
    print('Spectacles',actor,'maximum pad and ear clearance (mm)',round(max(pads),3),round(max(ears),3))
    assert max(pads)<.16 and max(ears)<.24


def check_walker(actor,blinks):
    face,=[o for o in scene.objects if o.get('actor')==actor]
    assert face.parent['actor_id']==actor and tuple(face['expression_blinks'])==blinks
    m=face.data
    rest=read(m.attributes['HeadRest'].data,'vector')
    anchors=np.asarray(face['expression_basis'])
    basis=axes(rest[anchors])
    tri=read(m.loop_triangles,'vertices',3,'i')
    slots=read(m.loop_triangles,'material_index',1,'i')
    cut=neck_cut(rest,tri[slots==0])
    market=actor in (67,68,69,70,71,73,74,75,83,138,140,143,146,172,173)
    if market:
        regions=skin_sections(rest,tri,slots)
        assert ('mouth' in regions)==(actor==69)
    x,y,z=rest[tri].mean(1).T
    region=(slots<=3)&(z>.08)&(z<.125)&(abs(x)>.008)&(abs(x)<.061)&(y<-.061)
    indices,inverse=np.unique(tri[region],return_inverse=True)
    clipped=inverse.reshape(-1,3).tolist()
    types=slots[region]
    for blink in blinks:
        for f in (blink-3,blink,blink+5):
            scene.frame_set(f)
            posed=face.evaluated_get(graphs)
            p=read(posed.data.vertices,'co')
            transform=axes(p[anchors])@basis.T
            local=(p-p[anchors[0]])@transform+rest[anchors[0]]
            tree=BVHTree.FromPolygons(local[indices].tolist(),clipped,all_triangles=True)
            if market:
                check_skin(regions,local,(actor,f))
                if f==blink:
                    for origin in dense:
                        hit=tree.ray_cast(origin,(0,1,0))[2]
                        assert hit is not None and types[hit]==0,(actor,f,origin,hit)
            for grid in origins:
                hits=[tree.ray_cast(origin,(0,1,0))[2] for origin in grid]
                assert None not in hits,(actor,f)
                visible=types[hits]
                if f==blink:
                    assert not np.any(visible),(actor,f,np.bincount(visible))
                else:
                    assert np.any(visible>1) and np.any(visible==1),(actor,f)
    if actor==69:
        pupils=np.unique(tri[slots==3])
        skin=np.unique(tri[slots==0])
        corner=skin[np.linalg.norm(rest[skin]-[-.021,-.083,.029],axis=1).argmin()]
        brow=skin[np.linalg.norm(rest[skin]-[-.022,-.08,.119],axis=1).argmin()]
        pose=[]
        for f in (300,304,307,309,311,313,315,318):
            scene.frame_set(f)
            p=read(face.evaluated_get(graphs).data.vertices,'co')
            local=(p-p[anchors[0]])@(axes(p[anchors])@basis.T)+rest[anchors[0]]
            check_skin(regions,local,(actor,f))
            covered_mouth(regions,local,(actor,f))
            pose.append([local[pupils,0].mean(),local[corner,2],local[brow,2]])
        motion=np.ptp(pose,axis=0)*1000.
        print('Second walker, gaze, lip corner and brow (mm)',motion.round(2))
        assert (motion>[1.5,.85,1.35]).all()
    if actor in (73,74,143,146):
        # A round patch of neck was visible from behind the student's
        # stand. Look for contact on every side, including the hidden one.
        neck=tri[slots==0]
        neck=neck[rest[neck,2].mean(1)<.019]
        samples=(335,340,351,384) if actor in (73,74) else (715,737,744)
        for f in samples:
            scene.frame_set(f)
            posed=face.evaluated_get(graphs)
            body=face.parent.evaluated_get(graphs)
            p=read(posed.data.vertices,'co')
            t=axes(p[anchors])@basis.T
            local=(p-p[anchors[0]])@t+rest[anchors[0]]
            T=np.asarray(posed.matrix_world.inverted()@body.matrix_world)
            q=read(body.data.vertices,'co')@T[:3,:3].T+T[:3,3]
            q=(q-p[anchors[0]])@t+rest[anchors[0]]
            cloth=read(body.data.loop_triangles,'vertices',3,'i')
            x,y,z=q[cloth].mean(1).T
            cloth=cloth[(abs(x)<.093)&(abs(y)<.13)&(z>-.085)&(z<.015)]
            a=BVHTree.FromPolygons(local,neck,all_triangles=True)
            b=BVHTree.FromPolygons(q,cloth,all_triangles=True)
            hits=[i for i,j in a.overlap(b)]
            assert hits and local[neck[hits],2].mean(1).max()<-.032,(actor,f)
    print('Walker',actor,'closed lids at',blinks,'neck cut z (mm)',round(1000*rest[cut,2].max(),2))


for actor,blinks in ((66,(213,322)),(72,(241,345)),(84,(438,527)),(85,(406,498)),(145,(588,705))):
    check_walker(actor,blinks)
print('PASS five carriers and ten independently timed blinks')
for actor,blinks in ((67,(205,303)),(68,(258,331)),(69,(216,289)),(70,(228,326)),
                     (71,(236,333)),(73,(245,351)),(74,(211,335)),(75,(242,344)),(83,(422,488)),
                     (138,(581,659)),(140,(617,713)),(143,(602,714)),(146,(591,708)),
                     (172,(758,817)),(173,(771,832))):
    check_walker(actor,blinks)
print('PASS fifteen actors, thirty blinks, skin intersections and',30*len(dense),'closure rays')
check_spectacles(138,(640,650,659,660))
check_spectacles(140,(713,728,741))
check_spectacles(172,(804,817,827,859))
print('PASS six solid lenses and paired nose and ear supports in eleven poses')


def check_conversation():
    """Check each speaker's converging eyes in the other man's face frame."""
    pair=[]
    for actor in (73,74):
        face,=[o for o in scene.objects if o.get('actor')==actor]
        m=face.data
        rest=read(m.attributes['HeadRest'].data,'vector')
        anchors=np.asarray(face['expression_basis'])
        tri=read(m.loop_triangles,'vertices',3,'i')
        slots=read(m.loop_triangles,'material_index',1,'i')
        pupil=np.unique(tri[slots==3])
        poles=[]
        for side in (-1.,1.):
            eye=pupil[rest[pupil,0]*side>0.]
            poles.append(eye[np.argmin(rest[eye,1])])
        pair.append((face,anchors,axes(rest[anchors]),rest[anchors[0]],poles))
    centres=np.asarray([[-.0304,-.066,.1058],[.0304,-.066,.1058]])
    errors=[]
    for frame in (193,234,282,302,327,340,345,356,364,377,384):
        gaze=[]
        scene.frame_set(frame)
        for face,anchors,basis,origin,poles in pair:
            posed=face.evaluated_get(graphs)
            p=read(posed.data.vertices,'co')
            transform=axes(p[anchors])@basis.T
            eyes=(centres-origin)@transform.T+p[anchors[0]]
            m=np.asarray(posed.matrix_world)
            d=(p[poles]-eyes)@m[:3,:3].T
            d/=np.linalg.norm(d,axis=1)[:,None]
            gaze.append((eyes@m[:3,:3].T+m[:3,3],d))
        for (p,d),(q,_) in (gaze,gaze[::-1]):
            direction=q.mean(0)-p
            distance=np.linalg.norm(direction,axis=1)
            assert .5<min(distance) and max(distance)<.74,(frame,distance)
            cosines=(direction*d).sum(1)/distance
            error=np.degrees(np.arccos(np.clip(cosines,-1.,1.)))
            assert max(error)<8.,(frame,error)
            errors.extend(error)
    print('PASS two listeners, peak error (degrees)',round(max(errors),2))


check_conversation()


def check_dock_carrier():
    """Check the head carried by the same mesh as the pole and hands."""
    obj,=[o for o in scene.objects if o.get('group_index')==235]
    assert tuple(obj['expression_blinks'])==(1026,1116)
    m=obj.data
    first,end=obj['porter_skin']
    eye_a,eye_b=obj['porter_eyes']
    rest=read(m.vertices,'co')-np.asarray(obj['porter_chin'])
    rest=rest[:,[1,0,2]]*[-1.,1.,1.]
    anchors=np.asarray(obj['expression_basis'])
    basis=axes(rest[anchors])
    tri=read(m.loop_triangles,'vertices',3,'i')
    skin=(tri.min(1)>=first)&(tri.max(1)<end)
    eyes=(tri.min(1)>=eye_a)&(tri.max(1)<eye_b)
    cut=neck_cut(rest,tri[skin])
    assert len(cut)>150 and rest[cut,2].max()<-.075
    pose=tri[skin|eyes]
    types=eyes[skin|eyes].astype('i')
    regions=skin_sections(rest,pose,types)
    x,y,z=rest[pose].mean(1).T
    region=(z>.08)&(z<.125)&(np.abs(x)<.06)&(y<-.061)
    ids,idx=np.unique(pose[region],return_inverse=True)
    clipped=idx.reshape(-1,3).tolist()
    tags=types[region]
    # No expression vector can move the hand contacts, sash, pole or load.
    for name in ('Blink under the brim','Check the path','Steady the load'):
        a=read(m.attributes[name].data,'vector')
        assert np.max(np.abs(a[:first]))<1.e-8 and np.max(np.abs(a[eye_b:]))<1.e-8
    wet=read(m.attributes['Eye moisture'].data,'value',1)
    assert wet[eye_a:eye_b].min()>.99 and wet[:first].max()==0.
    outside=(np.arange(len(rest))<first)|(np.arange(len(rest))>=eye_b)
    keys=m.shape_keys.key_blocks
    assert len(keys)==14 and not m.shape_keys.use_relative
    for f in (1023,1026,1031,1112,1115,1116,1117,1120,1128):
        scene.frame_set(f)
        p=read(obj.evaluated_get(graphs).data.vertices,'co')
        # Thirteen absolute gait keys describe one 24-frame cycle. The
        # face modifier must leave all vertices outside the head alone.
        step=(f-960)%24
        j=1+step//2
        gait=read(keys[j].data,'co')
        if step%2:
            gait=.5*(gait+read(keys[j+1].data,'co'))
        assert np.max(np.abs(p[outside]-gait[outside]))<1.e-5,(235,f)
        local=(p-p[anchors[0]])@(axes(p[anchors])@basis.T)+rest[anchors[0]]
        check_skin(regions,local,(235,f))
        tree=BVHTree.FromPolygons(local[ids],clipped,all_triangles=True)
        if f in obj['expression_blinks']:
            for origin in dense:
                hit=tree.ray_cast(origin,(0,1,0))[2]
                assert hit is not None and tags[hit]==0,(235,f,origin,hit)
        else:
            for grid in origins:
                hits=[tree.ray_cast(origin,(0,1,0))[2] for origin in grid]
                assert None not in hits and tags[hits].any(),(235,f)
    print('PASS dock carrier neck, arms, eyes and',2*len(dense),'closure rays')


check_dock_carrier()


def worker(actor):
    face,=[o for o in scene.objects if o.get('actor')==actor]
    assert face.parent.get('freight_head')
    mod,=[m for m in face.modifiers if m.type=='NODES']
    target,=[node for node in mod.node_group.nodes if node.type=='OBJECT_INFO']
    assert target.inputs['Object'].default_value==scene.objects[face.parent.name.split('・')[0]]
    assert mod.show_render and mod.show_viewport
    normal,=[m for m in face.modifiers if m.type=='DATA_TRANSFER']
    field,=[m for m in face.modifiers if m.type=='VERTEX_WEIGHT_PROXIMITY']
    assert field.target==normal.object==target.inputs['Object'].default_value
    assert normal.vertex_group==field.vertex_group and field.mask_vertex_group
    assert normal.loop_mapping=='POLYINTERP_NEAREST' and field.min_dist>field.max_dist
    m=face.data
    rest=read(m.attributes['HeadRest'].data,'vector')
    mask=read(m.attributes['Nape fit'].data,'value',1)
    tri=read(m.loop_triangles,'vertices',3,'i')
    slots=read(m.loop_triangles,'material_index',1,'i')
    assert mask.min()>=0. and mask.max()<=1.
    assert not mask[tri[slots!=0]].any()
    assert not mask[(rest[:,2]>.061)|(rest[:,1]<-.018)].any()
    basis=read(m.shape_keys.reference_key.data,'co')
    offsets=[read(k.data,'co')-basis for k in list(m.shape_keys.key_blocks)[1:]]
    return face,mask,basis,offsets


def check_stubble(mesh,frame,actor):
    """Short whiskers must still meet the cheek as the jaw tightens."""
    p=read(mesh.vertices,'co')
    tri=read(mesh.loop_triangles,'vertices',3,'i')
    slots=read(mesh.loop_triangles,'material_index',1,'i')
    beard=(slots==4)&(p[tri,2].max(1)<.065)
    ids=np.unique(tri[beard])
    # Five circular sections, each represented by three points.
    line=p[ids].reshape(-1,5,3,3).mean(2)
    assert len(line)>(1400 if actor==201 else 650)
    rest=read(mesh.attributes['HeadRest'].data,'vector')
    roots=rest[ids].reshape(-1,5,3,3)[:,0].mean(1)
    x,_,z=roots.T
    assert not np.any((z>.0155+.0063*(x/.018)**2)&(z<.033)),frame
    length=np.linalg.norm(np.diff(line,axis=1),axis=2).sum(1)
    assert np.percentile(length,95)<(.0027 if actor==201 else .0019),(frame,length.max())
    skin=BVHTree.FromPolygons(p,tri[slots==0],all_triangles=True)
    gap=max(skin.find_nearest(root)[3] for root in line[:,0])
    assert gap<.0003,(frame,gap)
    if actor==202:
        # Inspect the profile in head space. In the film the carrier
        # looks downward, so the upper lip projects farther on screen.
        def depth(lo,hi):
            return max(-1000.*skin.ray_cast((0.,-.138,z*.001),(0,1,0))[0].y
                       for z in np.arange(lo,hi,.25))
        upper,lower,chin=depth(30.,39.),depth(17.,24.),depth(0.,7.)
        assert abs(upper-lower)<2. and 1.<lower-chin<6.,(frame,upper,lower,chin)
        print('Lips and chin',frame,np.round((upper,lower,chin),2))
    print('Stubble',actor,frame,len(line),'roots, gap (mm)',round(gap*1000.,3))


def check_lifted_lips(mesh,actor,frame):
    """The rolled corners must meet without crossing when the jaw moves."""
    p=read(mesh.vertices,'co')
    tri=read(mesh.loop_triangles,'vertices',3,'i')
    slots=read(mesh.loop_triangles,'material_index',1,'i')
    x,y,z=p[tri].mean(1).T
    region=(slots==0)&(np.abs(x)<.032)&(y<-.061)&(z>.013)&(z<.042)
    ids,faces=np.unique(tri[region],return_inverse=True)
    assert len(ids)>1000
    faces=faces.reshape(-1,3)
    check_skin({'lip corners':(ids,faces)},p,(actor,frame))
    tree=BVHTree.FromPolygons(p[ids],faces,all_triangles=True)
    openings=[]
    for lateral in (-.021,0.,.021):
        gap=0
        for height in np.arange(.020,.034,.00005):
            hit=tree.ray_cast((lateral,-.126,height),(0.,1.,0.))[0]
            gap+=int(hit is None or hit.y>-.071)
        openings.append(gap*.05)
    a,centre,b=openings
    assert max(a,b)<.45 and max(a,b)<centre<1.6,(actor,frame,openings)
    print('Lips',actor,frame,'opening (mm)',np.round(openings,2))
    return centre


lifters=[worker(201),worker(202)]
excursion=[]
breath={}
for f in range(985,1129):
    scene.frame_set(f)
    for face,mask,basis,offsets in lifters:
        posed=face.evaluated_get(graphs)
        if f in (1007,1052,1116,1128):
            breath[face['actor'],f]=check_lifted_lips(posed.data,face['actor'],f)
            check_stubble(posed.data,f,face['actor'])
        keys=list(posed.data.shape_keys.key_blocks)[1:]
        unmodified=basis.copy()
        for k,d in zip(keys,offsets,strict=True):
            unmodified+=k.value*d
        shift=np.linalg.norm(read(posed.data.vertices,'co')-unmodified,axis=1)
        assert shift[mask==0].max()<.000001,(f,face.name,shift[mask==0].max())
        assert .0005<shift.max()<.010,(f,face.name,shift.max())
        excursion.append(shift.max())
for actor in (201,202):
    assert breath[actor,1116]>breath[actor,1007]+.2,breath
print('PASS 288 evaluated heads, peak nape fit (mm):',round(max(excursion)*1000.,3))
