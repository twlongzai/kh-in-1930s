"""Fit the project's HM08 hand surface to the existing metric wrist poses.

The finger guides in base.obj locate the palm axis and the knuckles. Only
faces from the body are emitted. Helper cubes never enter the render mesh.
"""
from collections import Counter
from functools import lru_cache
import numpy as np
from headmesh import base


def unit(x):
    return x / max(1.e-12, np.linalg.norm(x))


@lru_cache(None)
def palm():
    mesh, uv, faces, groups = base()
    def anchor(label):
        return mesh[groups["joint-l-"+label]].mean(axis=0)
    wrist = anchor("hand")
    finger = np.array([[anchor(f"finger-{d}-{n}") for n in range(1,5)] for d in range(1,6)])
    roots = finger[1:,0]
    along = unit(roots.mean(axis=0)-wrist)
    side = roots[3]-roots[0]
    side = unit(side-along*along.dot(side))
    frame = np.stack((side, along, np.cross(side, along)),axis=1)
    local = (mesh-wrist)@frame*.1
    joints = (finger-wrist)@frame*.1
    inside = (np.linalg.norm(local, axis=1)<.235) & (local[:,1]>-.035)
    selected = [row for row in faces if all(inside[i] for i,_ in row)]
    assert all(len(row)==4 for row in selected)
    raw = np.asarray(selected, dtype=np.int32)
    indices, inv = np.unique(raw[:,:,0], return_inverse=True)
    quads = inv.reshape((-1,4))
    # A single 20-vertex ring inside the cuff. No holes at the webs.
    edges = Counter(tuple(sorted((int(i),int(j)))) for row in quads for i,j in zip(row,np.roll(row,-1)))
    border = np.unique([edge for edge,n in edges.items() if n==1])
    assert len(border)==20 and np.max(local[indices[border],1])<-.019
    pts,tri,coords=tip_surface(local[indices],quads,uv[raw[:,:,1]],joints)
    return pts,tri,coords,joints,border


def tip_surface(p,quads,uv,guides):
    """One local Catmull-Clark pass around the nail folds and distal pads.

    The first ring of unselected neighbours shares the same new edge
    midpoints. Split their remaining edges at the face centre so there
    are no T joints, and retain the original wrist boundary.
    """
    tips=guides[:,-1]
    d=np.linalg.norm(p[:,None]-tips[None],axis=-1).min(axis=1)
    active=(d[quads].min(axis=1)<.0122)
    centre=p[quads].mean(axis=1)
    mid=uv.mean(axis=1)
    edges={}
    side_faces={}
    adjacent={}
    for j,face in enumerate(quads):
        for k,a in enumerate(face):
            b=face[k-1]
            edge=tuple(sorted((a,b)))
            side_faces.setdefault(edge,[]).append(j)
            adjacent.setdefault(a,[]).append(b)
            if active[j]:
                edges[edge]=None
    weights=np.clip((.017-d)/.009,0.,1.)
    pts=p.copy().tolist()
    for idx in np.flatnonzero(weights):
        around=adjacent[idx]
        n=len(around)
        # Use all incident face centres, independent of edge order.
        f=np.flatnonzero((quads==idx).any(axis=1))
        assert n==len(f)
        target=(centre[f].mean(axis=0)+p[around].mean(axis=0)+(n-2)*p[idx])/n
        pts[idx]=p[idx]+weights[idx]*(target-p[idx])
    for edge in edges:
        i,j=edge
        l,r=side_faces[edge]
        edges[edge]=len(pts)
        avg=.5*(p[i]+p[j])
        smooth=.25*(p[i]+p[j]+centre[l]+centre[r])
        pts.append(avg+.5*(weights[i]+weights[j])*(smooth-avg))
    faces=[]
    coords=[]
    for j,q in enumerate(quads):
        tex=uv[j]
        vertices=[]
        corners=[]
        for k,v in enumerate(q):
            vertices.append(v)
            corners.append(tex[k])
            nxt=(k+1)%4
            e=edges.get(tuple(sorted((v,q[nxt]))))
            if e is not None:
                vertices.append(e)
                corners.append(.5*(tex[k]+tex[nxt]))
        if len(vertices)==4:
            faces.extend(((q[0],q[1],q[2]),(q[0],q[2],q[3])))
            coords.extend((tex[[0,1,2]],tex[[0,2,3]]))
            continue
        idx=len(pts)
        pts.append(centre[j])
        for k,v in enumerate(vertices):
            faces.append((vertices[k-1],v,idx))
            coords.append((corners[k-1],corners[k],mid[j]))
    return np.array(pts),np.asarray(faces,dtype='i'),np.asarray(coords)


def hand(wrist, lateral, direction, dorsal, bias, size=1., elbow=None, curl=0., *, loose=False, broad_pads=False):
    xyz, triangles, uv, guides, border = palm()
    wrist = np.asarray(wrist, dtype=float)
    forward = unit(np.asarray(direction, dtype=float))
    if elbow is not None:
        elbow = np.asarray(elbow, dtype=float)
        forward = unit(.43*forward+.57*unit(wrist-elbow))
    edge = unit(np.asarray(lateral)-forward*np.dot(lateral, forward))
    inside = np.cross(forward, edge)
    if np.dot(inside, dorsal)>0:
        inside = -inside
    basis = np.vstack((edge, forward, inside))
    points = xyz.copy()
    x, z, y = xyz.T
    # Bias the thumb inwards and curl the fingers from the ulnar edge
    # first. The opening between index and thumb is kept free.
    def ease(f):
        t = np.clip(f,0.,1.)
        return t*t*(3.-2.*t)
    # Locate the thumb by its distance to the first ray, separately
    # from the forefinger. The broad first web tapers into both digits.
    distance=np.full((len(points),5),np.inf)
    axes=np.empty((len(points),5,3))
    for j,d in enumerate(guides):
        for a,b in zip(d,d[1:]):
            v=b-a
            t=np.clip((xyz-a)@v/(v@v),0.,1.)
            pivot=a+t[:,None]*v
            radius=np.linalg.norm(xyz-pivot,axis=1)
            sel=radius<distance[:,j]
            axes[sel,j]=pivot[sel]
            distance[sel,j]=radius[sel]
    thumb=ease(.5+(distance[:,1]-distance[:,0])/.033)*ease((z-.018)/.032)
    thumb*=ease((.004-x)/.026)*ease((.052-distance[:,0])/.022)
    digit=np.argmin(distance,axis=1)
    axis=axes[np.arange(len(points)),digit]
    beyond=ease((z-.089)/.061)
    # Bring fingers together without flattening the pulps of the tips.
    # Preserve the cross sections round the metacarpal heads.
    depth=np.where(digit==0,ease((z-.06)/.024),beyond)
    pad=depth*np.minimum(1.,np.exp(-np.min(distance,axis=1)**2/.021**2)*1.21)
    points+=pad[:,None]*(xyz-axis)*np.array([.103,.085,.23])
    # Preserve the pulp past each nail. A small recession at either
    # side follows the nail corners and leaves the pad itself convex.
    for k,d in enumerate(guides):
        ray=unit(d[-1]-d[-2])
        vec=xyz-d[-1]
        u=unit(np.array([1.,0.,0.])-ray*ray[0])
        v=np.cross(u,ray)
        width=vec@u
        deep=vec@v
        w=(digit==k)*ease((vec@ray+.017)/.014)*ease((.019-distance[:,k])/.007)
        cap=(.0085,.00686,.0072,.00674,.0061)[k]
        corners=.00128*(width/cap)**2+.0006*(deep/cap)**2
        # A blunt distal pad and raised knuckle make a broken silhouette.
        along=vec@ray
        ring=(digit==k)*ease((.016-distance[:,k])/.009)
        bulge=.094*np.exp(-((along+.024)/.005)**2)-.027*np.exp(-((along+.016)/.0046)**2)
        bulge+=.077*np.exp(-((along+.043)/.006)**2)
        points+=(bulge*ring)[:,None]*(u*width[:,None]+v*deep[:,None])
        pulp=(.033,.051,.063,.076,.041)[k]*ease((along+.024)/.012)
        points+=(pulp*ring)[:,None]*(u*width[:,None]+v*deep[:,None])
        points+=w[:,None]*(u*(.13*width)[:,None]+v*(.174*deep+.0006)[:,None]-ray*corners[:,None])
        # Round the leading contour where the thumb and finger pads
        # meet the end of each nail. Leave both side folds intact.
        pressure=(.00171,.00041,.00079,.00067,.00054)[k]
        release=ease((along+.011)/.011)
        pad=(.178,.034,.048,.058,.033)[k]*np.exp(-((along+.0034)/.0052)**2)
        points+=(w*pad)[:,None]*(u*width[:,None]+v*deep[:,None])
        points-=(pressure*w*release)[:,None]*ray
        if broad_pads:
            # A fingertip ends in a pad, with its greatest thickness just
            # behind the nail. Blunt the taper at the free margin, leave
            # the lateral nail walls and the flexion line in place.
            reach=along+(.0002,.0001,.0012,-.0005,-.0003)[k]
            pulp=w*np.exp(-((reach+.00393)/.0048)**2)
            volar=ease((deep+.0036)/.0074)
            widen=(.041,.069,.055,.078,.134)[k]
            support=(.00056,.00093,.00112,.00082,.00114)[k]
            points+=pulp[:,None]*(u*(widen*width)[:,None]+v*(volar*support)[:,None])
            tip=ease((reach+.0092)/.0105)
            setback=(.00091,.00142,.00111,.00183,.00237)[k]
            points-=(w*tip*setback*(1.-.34*volar))[:,None]*ray
    gap=np.array([0.,.0084,.0019,-.0046,-.0084])[digit]
    points[:,0]+=gap*beyond*(.94+.13*np.sin(bias))*(1.-thumb)
    if loose:
        # Let the ring and little fingers separate slightly as the empty
        # arm swings beside the basket or a full document case.
        drift=np.array([0.,-.00087,-.00145,.00132,.00306])[digit]
        points[:,0]+=loose*drift*beyond*(1.-thumb)
    # Oppose the thumb across the palm, then rotate the distal joint
    # towards the index. Keep the thumb off the fingers' bend field.
    def turn_thumb(pivot,i,j,arc):
        angle=arc*thumb
        c,s=np.cos(angle),np.sin(angle)
        a,b=points[:,i]-pivot[i],points[:,j]-pivot[j]
        points[:,i]=pivot[i]+a*c-b*s
        points[:,j]=pivot[j]+a*s+b*c
    turn_thumb(guides[0,2],0,1,-.133*ease((z-.063)/.017))
    turn_thumb(guides[0,1],0,2,-.177-.07*np.sin(bias))
    turn_thumb(guides[0,0],0,1,-.219+.096*np.sin(1.4*bias))
    turn_thumb(guides[0,0],1,2,-.142+.049*np.cos(1.89*bias))
    ulnar = np.clip((x+.034)/.068,0.,1.)
    for j in (2,1,0):
        # Smooth the hinge weight across one joint width. Use the
        # unposed guide positions while accumulating distal rotations.
        cx = np.interp(x,guides[1:,j,0],guides[1:,j,1])
        cy = np.interp(x,guides[1:,j,0],guides[1:,j,2])
        # Close the ring and little fingers more than the index.
        turn = (.148,.276,.091)[j]+(.147,.212,.089)[j]*ulnar
        turn += .039*np.sin(bias+.83*j+ulnar*1.4)
        turn += curl*(.26,.49,.25)[j]*(.42+.72*ulnar)
        if loose:
            # The last joint relaxes first. Stagger the curl near the
            # two outer knuckles without making a fan of straight fingers.
            fall=np.clip((x-.004)/.023,0.,1.)
            turn-=(.033,.107,.041)[j]*fall*loose
            turn+=(.026,-.014,.017)[j]*np.sin(122*x+.47*bias)*loose
        angle = turn*ease((z-cx+.011)/.022)*(1.-thumb)
        t, s = np.cos(angle),np.sin(angle)
        pts=points[:,1]-cx
        height=points[:,2]-cy
        points[:,1]=cx+pts*t-height*s
        points[:,2]=cy+pts*s+height*t
    # Ease displacement over the thumb web only. The palm and its
    # neighbour across the air gap never share a smoothing stencil.
    a=triangles.ravel()
    b=np.roll(triangles,-1,axis=1).ravel()
    count=np.bincount(a,minlength=len(points)).clip(1)[:,None]
    blend=ease((.001-x)/.017)*ease((z-.015)/.024)*ease((.096-z)/.033)
    shift=points-xyz
    for _ in range(5):
        mean=np.stack([np.bincount(a,weights=v[b],minlength=len(points)) for v in shift.T],1)/count
        shift+=.57*blend[:,None]*(mean-shift)
    points=xyz+shift
    # At the wrist match the radius of the sleeve, easing into the palm.
    w = 1.-ease((z+.015)/.057)
    points[:,2] -= .011*w
    points[:,0] *= 1.+.232*w
    points[:,2] *= 1.+.298*w
    # The source UVs are kept for the secondary microrelief. Redder
    # joints and nail beds are broad changes in diffuse response.
    heat=np.zeros(len(points))
    nails=np.zeros_like(heat)
    for digit in guides:
        for joint in digit[:3]:
            heat+=np.exp(-np.sum(((xyz-joint)/.013)**2,axis=1))
        centre=.69*digit[-1]+.31*digit[-2]
        plate=unit(np.cross(unit(digit[-1]-digit[-2]), np.array([1.,0.,0.])))
        if plate[2]>0:plate=-plate
        region=xyz-centre
        nails+=np.exp(-np.sum((region/.010)**2,axis=1))*ease((region@plate-.001)/.0038)
    tone=np.ones((len(points),3))
    tone+=np.minimum(heat,1.)[:,None]*np.array((.047,-.053,-.061))
    tone+=np.minimum(nails*1.63,1.)[:,None]*np.array((.137,.171,.193))
    if broad_pads:
        from grasp import bind, nail_field
        # Fit a warmer bed, a narrow pale margin and a slight fold shadow
        # to the distal phalanx rather than brightening the whole pad.
        tone-=np.minimum(nails*1.63,1.)[:,None]*np.array((.095,.117,.117))
        for j,(ids,weight,travel,lat,inward,st) in enumerate(bind()[1]):
            bed,root,free=nail_field(j,travel,lat,inward,st[-1])
            # Through the thin nail the flushed bed is visible. The distal
            # edge scatters more light than the pink portion over the pad.
            tone[ids]+=(weight*bed)[:,None]*np.array([.069,.096,.157])
            tone[ids]-=(weight*root)[:,None]*np.array([.148,.196,.195])
            tone[ids]+=(weight*free)[:,None]*np.array([.071,.129,.147])
            # The side of the distal pad, straddling the fold below the nail,
            # is cooler than the finger pulp. The pad itself remains warm.
            distance=travel-st[-1]
            bulb=np.exp(-((distance+.0036)/.0071)**2)*ease((inward+.003)/.008)
            tone[ids]+=(weight*bulb*(1.-bed))[:,None]*np.array([.021,-.023,-.016])
            # Transverse flexion lines taper over the two sides of the joint.
            # Preserve the large separation between the thumb creases.
            for k in ((2,) if not j else (1,2)):
                arc=.00147*np.sin(229.*lat+.81*j-.27*k)+.00036*np.cos(442.*lat-.73*j)
                d=travel-st[k]+arc
                fold=np.exp(-(d/.00255)**2)+.34*np.exp(-((d+.00445)/.00136)**2)
                field=weight*fold*ease((.0027-inward)/.007)
                field*=.81+.184*np.cos(lat*276.+j+.071*bias)
                tone[ids]-=field[:,None]*np.array([.063,.105,.109])
            end=ease((travel-st[-1]+.015)/.006)
            side=ease((abs(lat)-.0023)/.0037)*ease((-inward+.0008)/.0038)
            tone[ids]-=(weight*end*side*(1.-bed))[:,None]*np.array([.058,.098,.114])
        assert elbow is None
        points,triangles,tone,uv=relaxed_dorsum(points,tone,bias)
    if np.linalg.det(basis)<0:
        triangles=triangles[:,::-1]
        uv=uv[:,::-1]
    points=wrist+(points@basis)*size
    if elbow is not None:
        return forearm(points,triangles,tone,uv,border,elbow,wrist,edge,bias,size)
    return points, triangles, tone, uv, border

def forearm(points,triangles,tone,uv,border,elbow,wrist,edge,bias,size):
    """Continue the carpal boundary along the posed forearm to the elbow.

    The order is taken from directed triangle edges. No angular sorting or
    hidden cap is needed at the wrist. Both sides of every edge deform on
    the same forearm transform, including during a long arm swing.
    """
    loop=set(border)
    next_edge={}
    for tri in triangles:
        if sum(i in loop for i in tri)<2:
            continue
        for a,b in zip(tri,(*tri[1:],tri[0])):
            if a in loop and b in loop:
                next_edge[a]=b
    ring=[border[0]]
    for _ in range(1,len(border)):
        ring.append(next_edge[ring[-1]])
    assert next_edge[ring[-1]]==ring[0] and len(set(ring))==20
    n=len(ring)
    forward=unit(wrist-elbow)
    v=unit(np.cross(forward,edge))
    u=np.cross(v,forward)
    cut=points[ring]
    pos=cut.mean(axis=0)
    angle=np.unwrap(np.arctan2((cut-pos)@v,(cut-pos)@u))
    assert np.all(np.diff(angle)>0.)
    step=2*np.pi*np.arange(n)/n
    along=pos-elbow
    start=len(points)
    sections=[]
    gains=[]
    table=[(-.16,.037,.038),(-.045,.040,.042),(.01,.042,.045),
           (.08,.044,.047),(.18,.044,.049),(.26,.043,.048),(.35,.042,.046),
           (.45,.040,.044),(.55,.038,.040),(.65,.035,.035),(.73,.032,.032),
           (.815,.030,.029),(.87,.0298,.027),(.912,.0302,.026),(.955,.030,.0255)]
    for t,width,height in table:
        h=np.clip((t-.63)/.37,0.,1.)**2
        a=angle*h+(1.-h)*(step+angle[0])
        co,si=np.cos(a),np.sin(a)
        lift=np.exp(-((t-.322)/.217)**2)*np.maximum(0.,np.cos(a+bias*.19))**5
        lift=lift*.0033-.00193*np.exp(-((t-.645)/.25)**2)*np.maximum(0.,np.sin(a+1.6*t))**8
        lift+=.0028*np.exp(-((t-.85)/.121)**2)*np.maximum(0.,co)**8
        lift+=.00137*np.exp(-((t-.705)/.226)**2)*np.maximum(0.,np.sin(2.*a+.6*t))**6
        xyz=elbow+along*t+size*((width+lift)[:,None]*co[:,None]*u+
                               (height+lift)[:,None]*si[:,None]*v)
        xyz+=h*.39*(cut+along*(t-1.)-xyz)
        sections.append(xyz)
        gain=np.clip(1.+lift[:,None]*8.,.98,1.04)*np.ones((1,3))
        gains.append(gain*np.array([.985,.984,.967]))
    bands=start+np.arange(n*len(table)).reshape(-1,n)
    bands=np.vstack((bands,ring))
    a,b=bands[:-1],np.roll(bands[:-1],-1,axis=1)
    d,c=bands[1:],np.roll(bands[1:],-1,axis=1)
    bridge=np.stack((a,b,c,a,c,d),axis=-1).reshape(-1,3)
    cap=np.column_stack((np.full(n-2,start),start+np.arange(2,n),start+np.arange(1,n-1)))
    faces=np.vstack((bridge,cap))
    points=np.vstack((points,*sections))
    tone=np.vstack((tone,*gains))
    projected=(points-elbow)@np.stack((u,forward)).T
    uv=np.vstack((uv,projected[faces]))
    return points,np.vstack((triangles,faces)),tone,uv,np.empty(0,dtype='i')

def relaxed_dorsum(points,tone,bias):
    """The clerk's empty hand. Model the four tendons over the metacarpals.

    Work in the rest frame before the elbow, forearm and each phalanx
    turn. Keep the carpal opening and the nail beds on the original mesh.
    """
    from grasp import dorsal_mesh, ease, lift_field
    xyz,_,_,guides,_=palm()
    faces,pairs,across,weight,uv=dorsal_mesh()
    q=lift_field(points)
    t=lift_field(tone)
    # Round the added dorsal edges without softening the nail folds.
    delta=points[across].mean(axis=1)-q[len(xyz):]
    q[len(xyz):]+=.183*weight[pairs].mean(axis=1)[:,None]*delta
    x,y,z=lift_field(xyz).T
    dorsal=ease((-z-.0008)/.008)*ease((y-.027)/.021)*ease((.110-y)/.013)
    arch=np.zeros(len(x))
    for i,finger in enumerate(guides[1:]):
        phase=.72*bias+2.76*i
        radial=finger[0,0]*(.484+.516*ease((y-.007)/.090))
        offset=x-radial-.00143*np.sin(phase+59.*y)
        anchor=y-finger[0,1]+.0036
        head=np.exp(-((offset/.0088)**2+(anchor/.0098)**2))*dorsal
        span=np.exp(-((y-.063)/.032)**2)*dorsal
        ridge=span*np.exp(-(offset/(.0044+.00051*np.cos(phase)))**2)
        hollow=span*np.exp(-((offset-.0073)/.0049)**2)
        arch+=.00183*head+(.00123+.00017*np.sin(phase))*ridge-.00059*hollow
        t+=head[:,None]*np.array((.042,-.025,-.034))
        t+=(.028*ridge-.061*hollow)[:,None]*np.array((.86,.95,1.))
    # Soft, crooked vein beneath the skin, fading short of the knuckles.
    u=x-.011*np.cos(bias)-.253*(y-.057)-.0036*np.sin(99*y+.65*bias)
    vein=dorsal*np.exp(-((u/.0039)**2+((y-.061)/.024)**2))
    q[:,2]-=arch+.00071*vein
    t+=vein[:,None]*np.array((-.074,-.021,.012))
    # More pigment on the sun-exposed back of the hand. Follow the
    # donor surface, including the oblique thumb, through the swing.
    back=ease((.010-z)/.021)
    wrist=ease((y+.002)/.034)
    thumb=ease((-x-.024)/.025)*ease((y-.028)/.037)
    field=wrist*(.33+.67*np.maximum(back,.64*thumb))
    mottling=.51*np.sin(x*181.+y*239.+bias)*np.cos(y*137.-z*157.)
    mottling+=.32*np.sin(x*401.-z*241.+y*382.-.61*bias)
    exposure=field*(1.+.19*mottling)
    t-=exposure[:,None]*np.array((.112,.084,.056))
    return q,faces,t,uv


def swing_fingers(points, side, phase, wrist, forearm, forearm_scale):
    """Relax the walking clerk's hands as his wrists pass the hips."""
    from grasp import bind, ease, lift_field
    rest=palm()[0]
    core=points[:len(rest)]
    posed=core.copy()
    rays=bind()[1]
    # Bend around the knuckle frame fitted to the posed surface. Use the
    # same stations that carry the nail, pad and crease in the rest mesh.
    def rotate(p,origin,axis,angle):
        tangent=np.cross(axis,p-origin)
        return p+tangent*np.sin(angle)+np.cross(axis,tangent)*(1.-np.cos(angle))

    for j,(ids,w,travel,lat,depth,stations) in enumerate(rays):
        swing=side*np.sin(phase-.78-.194*j)
        curl=(.042,.023,.036,.048,.009)[j]
        curl+=(.042,.055,.066,.088,.097)[j]*swing+.022*np.sin(2*phase+.61*j+.33*side)
        local=points[ids].copy()
        for k in (2,1):
            along=travel-stations[k]
            near=(abs(along)<.009)&(w>.5)
            basis=np.stack((lat,along,depth,np.ones_like(lat)),axis=1)
            width,distal,inside,pivot=np.linalg.lstsq(basis[near],core[ids[near]],rcond=None)[0]
            gate=ease((along+.008)/.016)[:,None]
            if j==0 and k==1:
                # Draw the thumb a little nearer the index as the arm
                # swings back. Turn the whole proximal phalanx.
                index,weight,s,_,_,st=rays[1]
                target=core[index[(abs(s-st[1])<.004)&(weight>.5)]].mean(0)
                axis=unit(np.cross(distal,target-pivot))
                local=rotate(local,pivot,axis,gate*(.236+.033*side+.039*swing))
            else:
                axis=unit(np.cross(distal,inside))
                local=rotate(local,pivot,axis,gate*curl*(.49 if k==2 else 1.))
        if j:
            # Follow the proximal phalanx back to its root. Curl from
            # the little finger inwards and keep the webs in place.
            axis=unit(np.cross(distal,width))
            root=pivot-stations[1]*distal
            gate=ease((travel+.001)/.014)[:,None]
            arc=(.088,.028,-.016,-.029)[j-1]*(.89+.23*swing)
            local=rotate(local,root,axis,gate*arc)
            flex=(.024,.033,.052,.056)[j-1]+.023*swing
            local=rotate(local,root,unit(np.cross(distal,inside)),gate*flex)
        posed[ids]+=(local-core[ids])*w[:,None]
    q=points+lift_field(posed-core)
    # Release the wrist a fraction later than the arm. Roll the palm
    # towards the thigh and let the fingers trail the walking arc.
    forward=unit(forearm)
    across=unit(np.cross(forward,[0.,1.,0.]))
    late=side*np.sin(phase-.58)
    ahead=-side*np.cos(phase-.15)
    pivot=wrist+.016*forward
    along=lift_field(rest[:,1])[:,None]
    weight=ease((along-.012)/.064)
    q=rotate(q,pivot,forward,side*(.079-.021*side-.029*ahead+.131*late))
    q=rotate(q,pivot,across,.067*late+.077*ahead-.031)
    q=rotate(q,pivot,np.cross(across,forward),side*(.136+.018*ahead-.032*side))
    q=points+weight*(q-points)
    # move_segment stretches along the elbow-to-wrist axis to reach the
    # animated joint. Invert the stretch beyond the shirt cuff, retaining
    # the original twenty-edge wrist ring and the first 12 mm of skin.
    release=ease((along-.012)/.026)
    stretch=((q-wrist)@forward[:,None]-.008)*(1./forearm_scale-1.)
    return q+release*stretch*forward
