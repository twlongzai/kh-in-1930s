"""Independent expressions for the Yamashita clerk and other foreground actors.

His body and skull keep their linked gait action. The modifier samples the
moving scalp triangle, then rotates local skin offsets into that frame. Only
expression intensities are keyed. All inputs survive packing without scripts,
scene-time drivers, helper objects, textures or external animation caches.
"""
import bpy
import numpy as np

from face_relief import bell, soft, eyes, lower_lid, rim_curve

ACTOR=141
CARRIERS={
    66: (193,384,(213,322)),
    72: (193,384,(241,345)),
    84: (385,552,(438,527)),
    85: (385,552,(406,498)),
    145:(553,744,(588,705)),
    235:(985,1128,(1026,1116)),
}
MARKET={
    67:(193,384,(205,303)),
    68:(193,384,(258,331)),
    69:(193,384,(216,289)),
    70:(193,384,(228,326)),
    71:(193,384,(236,333)),
    73:(193,384,(245,351)),
    74:(193,384,(211,335)),
    75:(193,384,(242,344)),
    83:(385,552,(422,488)),
    138:(553,744,(581,659)),
    140:(553,744,(617,713)),
    143:(553,744,(602,714)),
    146:(553,744,(591,708)),
    172:(745,864,(758,817)),
    173:(745,864,(771,832)),
}
BLINKS=(603,728)


def collar_centre(points):
    """Centre of the shirt stand in the instantaneous plane of the neck."""
    # The top band is close to circular. Robustly discard the tips of
    # the collar, which point outwards near the front of the ring.
    x,y=points[:,:2].T
    for i in range(3):
        matrix=np.column_stack((2.*x,2.*y,np.ones(len(x))))
        cx,cy=np.linalg.lstsq(matrix,x*x+y*y,rcond=None)[0][:2]
        ring=np.abs(np.hypot(x-cx,y-cy)-.059)<.006
        x,y=x[ring],y[ring]
    assert len(x)>120,'shirt stand'
    return np.array((cx,cy,0.))


def seat_neck(local,centre):
    """Fit the lower neck to the shirt without moving the head."""
    x,y,z=local.T
    w=soft((.014-z)/.044)*soft((y+.069)/.032)
    axis=np.array((.0078,.0228,0.))
    p=local-axis
    # Keep the small longitudinal folds. Taper the trapezius within
    # the rolled upper seam and leave the projecting jaw clear.
    delta=centre-axis
    delta=delta[None,:]-p*np.array([.073,.078,0.])
    local+=w[:,None]*delta
    return w


def throat(points,carrying=False,actor=None):
    """Continue the same HM08 skin under the closed shirt stand.

    The generic source cut includes the tops of both shoulders. Refit those
    cross-sections to the neck. This removes the abrupt skin cylinder and
    lets the lower cut fall well *inside* the shirt even during a head turn.
    """
    x,y,z=points.T
    # Preserve the projecting chin. Continue the nape, including a subtle
    # muscle band travelling from behind the ear diagonally to the sternum.
    front=soft((-y-.025)/.038)
    blend=soft((.020-z)/.043)*(1.-front*soft((z+.028)/.018))
    a=np.arctan2(y-.020,x)
    side,depth=np.cos(a),np.sin(a)
    v=soft((.018-z)/.065)
    tendon=bell(depth,-.06-.59*v,.23)*bell(z,-.005,.038)
    hollow=bell(depth,.13-.55*v,.22)*bell(z,-.008,.029)
    muscle=.0042*tendon-.00245*hollow
    cx,cy=(.0019 if carrying else .0078)*v,.018+.0048*v
    larynx=.0044*bell(depth,-1.,.057)*bell(z,-.016,.012)
    trapezius=.009*soft((.007-z)/.057)**2*bell(depth,.38,.51)
    if carrying:
        # With one shoulder under the yoke, the neck is under tension.
        # A pair of bands below the occiput flank the central depression.
        trapezius*=1.24+.25*side
        rear=soft((depth-.16)/.67)*bell(z,.003,.043)
        muscle+=rear*(.0031*bell(np.abs(side),.41,.20)-.0023*bell(side,0.,.17))
        muscle+=.00194*bell(depth,-.06,.26)*bell(z,-.014,.025)*(.73+.25*side)
    hollow=.0028*bell(z,-.022,.016)*bell(depth,-.39,.27)
    points[:,0]+=blend*(cx+(.043+.008*v+muscle+trapezius-hollow)*side-x)
    points[:,1]+=blend*(cy+(.041+.009*v+muscle+larynx+trapezius)*depth-y)
    points[:,2]-=.014*soft((-.028-z)/.024)
    if actor==ACTOR:
        # Keep the back and the far shoulder under the turned collar,
        # including the bend of the head towards the other walker.
        collar=soft((-.011-z)/.026)*soft((y-.006)/.031)
        points[:,0]-=.0044*collar*side
        points[:,1]-=.0047*collar*depth
        # The sternomastoid widens just below the earlobe. Its margin
        # sweeps forward as it descends and fades inside the shirt.
        band=bell(depth,.14-.53*v,.70)*bell(z,-.005,.028)
        band*=soft((z+.035)/.018)*soft((.049-z)/.034)
        points[:,0]+=.0039*side*band
        points[:,1]+=.0014*depth*band
    elif actor==72:
        # Under the yoke the chin is to one side of the shirt opening.
        # Return the base of the neck to the centre of its folded stand.
        load=soft((.023-z)/.058)
        points[:,0]-=.0148*load
        points[:,1]+=.0034*load
    elif actor in MARKET:
        # Fit each nape separately. The worker and the merchant have
        # lower neck openings than the turned stand of the clerk's coat.
        edge=soft((-.04-z)/.028)
        taper=.92 if actor in (67,68,70,83) else .88
        points[:,0]*=1.-(1.-taper)*edge
        points[:,1]+=(.018-y)*(1.-taper)*edge
        if actor in (67,68,70,83):
            points[:,2]-=.035*edge
            # Ease the outline from behind the jaw to the trapezius.
            # The open collar exposes this transition at every step.
            rear=bell(depth,.46,.87)*bell(z,.001,.024)
            spread=bell(depth,.25,.84)*soft((-.027-z)/.059)
            points[:,0]+=side*(.0064*rear+.022*spread)
            points[:,1]+=depth*(.0048*rear+.0144*spread)
            if actor==68:
                # The white stand is offset towards the nearer shoulder.
                seated=soft((.014-z)/.050)
                points[:,0]-=.0095*seated
                points[:,1]+=.0032*seated
        elif actor==71:
            # A narrower throat, with a lower laryngeal ridge, leads
            # into the fitted dress below the turn of the jaw.
            lower=soft((.026-z)/.053)*soft((y+.069)/.033)
            points[:,0]-=.152*x*lower
            points[:,1]-=.12*(y-.017)*lower+larynx*depth*lower*.65
            points[:,2]-=.027*edge
            seated=soft((.014-z)/.062)
            points[:,0]-=.0094*seated
            points[:,1]+=.0054*seated
            # The neck meets a low neckline. Widen the base gently
            # around the sternomastoid before it disappears into cloth.
            spread=soft((-.015-z)/.051)
            points[:,0]+=.0108*side*spread*bell(depth,.37,.84)
            points[:,1]+=.0083*depth*spread*bell(depth,.51,.91)
        elif actor==75:
            seated=soft((.018-z)/.053)
            points[:,0]-=.0088*seated
            points[:,1]-=.0034*seated
        elif actor in (73,74,143):
            # Below the ear the neck returns to the axis of each turned
            # stand. Leave room at both ends of a stride.
            seated=soft((.021-z)/.043)*soft((y+.068)/.033)
            shift={73:.0073,74:.00785,143:.0107}[actor]
            taper=.113 if actor==74 else .088
            points[:,0]-=seated*(shift+taper*x)
            points[:,1]-=seated*(.0038+.079*(y-.021))
            centre=bell(x,-.005,.036)*soft((-y-.012)/.036)
            points[:,1]+=.0154*centre*soft((.005-z)/.023)


def mouth(pts,faces,uv,slots):
    """An upper arcade and the tip of the tongue behind the parted lips.

    Only the edges of the teeth can be glimpsed. Each crown is a separate
    rounded solid, recessed into the mouth and fixed to the upper jaw.
    """
    n=18
    angle=np.arange(n)*2.*np.pi/n
    u,v=np.cos(angle),np.sin(angle)
    u=np.sign(u)*np.abs(u)**.68
    v=np.sign(v)*np.abs(v)**.76
    for side in (-1.,1.):
        for centre,radius,drop in ((4.22,4.15,26.11+.17*side),(11.73,3.27,26.95-.21*side),
                                   (18.36,3.23,26.88+.11*side),(24.29,2.52,27.59)):
            start=len(pts)
            for j,(h,w,d) in enumerate(((0.,.65,.21),(.22,.9,.45),(.69,.975,.57),
                    (1.6,1.,.72),(3.4,1.,.91),(6.3,.92,1.),(8.1,.74,.91),(8.7,.42,.51))):
                x=side*centre+radius*u*w
                y=-79.1+.013*x*x+.38*h+2.49*v*d-.43*bell(h,1.5,2.)
                z=drop+h+.24*u*u+.11*side*u+.05*np.cos(x*2.)
                if 16.<centre<21.:
                    z+=.77*u*u*bell(h,.1,3.8)
                pts.extend(.001*np.stack((x,y,z),axis=1))
                if j:
                    for k in range(n):
                        a=start+(j-1)*n+k
                        b=start+(j-1)*n+(k+1)%n
                        faces.append((a,b,b+n,a+n))
                        uv.extend([(k/n,(j-1)/7.),((k+1)/n,(j-1)/7.),
                                   ((k+1)/n,j/7.),(k/n,j/7.)])
                        slots.append(6)
            faces.extend((tuple(reversed(range(start,start+n))),tuple(range(len(pts)-n,len(pts)))))
            slots.extend((6,6))
            uv.extend([(0.,0.)]*n+[(0.,1.)]*n)
    # A rounded, slightly cupped tip lies behind the interdental spaces.
    # The upper jaw is fixed and the tongue follows the lower jaw a little.
    start=len(pts)
    n=38
    angle=np.arange(n)*2.*np.pi/n
    for j,t in enumerate(np.linspace(-1.52,1.52,15)):
        x=28.1*np.cos(angle)*np.cos(t)
        y=-49.6+20.6*np.sin(angle)*np.cos(t)
        h=24.74+10.8*np.sin(t)+1.17*bell(y,-65.,8.)-.94*bell(x,.23,4.1)
        pts.extend(.001*np.stack((x,y,h),axis=1))
        if j:
            for k in range(n):
                a=start+(j-1)*n+k
                b=start+(j-1)*n+(k+1)%n
                faces.append((a,b,b+n,a+n))
                uv.extend([(k/n,(j-1)/14.),((k+1)/n,(j-1)/14.),
                           ((k+1)/n,j/14.),(k/n,j/14.)])
                slots.append(7)
    faces.extend((tuple(reversed(range(start,start+n))),tuple(range(len(pts)-n,len(pts)))))
    slots.extend((7,7))
    uv.extend([(0.,0.)]*n+[(0.,1.)]*n)


def tongue(mesh):
    """Indices for the soft dorsal surface, separate from the teeth."""
    vertices=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',vertices)
    slots=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',slots)
    lengths=np.empty_like(slots)
    mesh.polygons.foreach_get('loop_total',lengths)
    return np.unique(vertices[np.repeat(slots==7,lengths)])


def lip_contact(mesh,local,skin_end):
    """Separate the two rolled lip surfaces near the centre of the mouth.

    The contact zone can be narrower than the pitch of the source grid.
    Trace connectivity on each side of the slit so the opening does not
    stretch a pair of nearly coincident loops into a single hard edge.
    """
    x,y,z=local.T
    region=(np.abs(x)<.020)&(z>.011)&(z<.042)&(y<-.072)
    region[skin_end:]=False
    edges=np.empty((len(mesh.edges),2),'i')
    mesh.edges.foreach_get('vertices',edges.ravel())
    neighbours={}
    for i,j in edges[region[edges].all(1)]:
        neighbours.setdefault(i,[]).append(j)
        neighbours.setdefault(j,[]).append(i)
    upper=np.zeros(len(local),bool)
    stack=list(np.flatnonzero(region&(z>.035)))
    while stack:
        i=stack.pop()
        if not upper[i]:
            upper[i]=True
            stack.extend(neighbours.get(i,()))
    lower=region&~upper
    assert upper.any() and lower.any() and z[lower].max()<.030 and z[upper].min()>.024
    return upper,lower


def bind_stubble(mesh,local,shapes,falloff):
    """Follow the same skin triangle as the lips meet and part.

    The contact masks are defined on connected skin. Evaluating them on
    detached whisker geometry would leave the follicles behind when the
    upper lip rolls inward. Move each short shaft with its own follicle.
    """
    from mathutils.bvhtree import BVHTree
    mesh.calc_loop_triangles()
    faces=np.empty((len(mesh.loop_triangles),3),'i')
    slots=np.empty(len(faces),'i')
    mesh.loop_triangles.foreach_get('vertices',faces.ravel())
    mesh.loop_triangles.foreach_get('material_index',slots)
    shafts=faces[slots==4]
    bristles=np.unique(shafts[local[shafts,2].max(1)<.060]).reshape(-1,7)
    roots=local[bristles[:,:3]].mean(1)
    skin=faces[slots==0]
    tree=BVHTree.FromPolygons(local,skin,all_triangles=True)
    hits=[tree.find_nearest(p) for p in roots]
    triangles=skin[[hit[2] for hit in hits]]
    a,b,c=local[triangles].transpose(1,0,2)
    p=np.asarray([hit[0] for hit in hits])
    normal=np.cross(b-a,c-a)
    area=np.sum(normal*normal,axis=1)
    s=np.sum(np.cross(p-a,c-a)*normal,axis=1)/area
    t=np.sum(np.cross(b-a,p-a)*normal,axis=1)/area
    weights=np.column_stack((1.-s-t,s,t))
    # Hair tips near the jaw have the same neck rotation as their
    # roots. Sampling the field along a shaft would stretch the tip.
    falloff[bristles]=np.sum(falloff[triangles]*weights,axis=1)[:,None]
    for _,offset,_ in shapes:
        delta=np.einsum('ij,ijk->ik',weights,offset[triangles])
        offset[bristles]=delta[:,None,:]


def lip_profile(x,y,z):
    """Upper lip heights in the clerk's chin frame, shared by motion and skin."""
    seam=np.interp(x,[-24.,-15.,-9.,-2.,0.,6.,9.,12.,15.,18.,24.],
                     [27.5,27.5,27.5,27.2,27.,27.25,27.5,27.25,26.75,26.25,26.25])
    height=z-seam
    peaks=bell(x,-6.2,3.6)+.85*bell(x,5.2,3.4)
    bow=5.48+1.36*peaks-.94*bell(x,-.3,2.95)-.0084*x*x
    surface=soft((22.7-abs(x))/5.1)*soft((-y-78.5)/7.4)
    return height,bow,peaks,surface


def upper_lip(x,y,z):
    """Turn the vermilion forward and carry each peak into the philtrum."""
    height,bow,peaks,surface=lip_profile(x,y,z)
    edge=height-bow
    # The projecting middle and two flanks merge at the white roll.
    # Keep the inner contact loops free to separate with the jaw.
    front=surface*soft((height-.61)/1.85)
    roll=front*bell(edge,-1.05,2.03)*(.54+.46*peaks)
    tubercle=front*bell(x,-.72,5.05)*bell(height,2.95,1.96)
    groove=front*bell(edge,1.38,1.39)
    pillars=front*bell(abs(x+.39),5.3-.18*edge,2.03)*bell(edge,5.4,5.65)
    dip=front*bell(x,-.4,3.1)*bell(edge,5.6,5.9)
    return (.12*np.tanh(x/6.)*pillars,
            -.69*roll-.38*tubercle+.19*groove-.39*pillars+.22*dip,
            .32*roll*peaks-.18*tubercle)


def smiling_cheek(x,z):
    """Lift the corners toward the cheekbone and narrow the eyes after the blink."""
    a=abs(x)
    side=np.tanh(x/9.)
    near=.97-.093*side
    # The fold arcs from beside the ala to the depression just beyond
    # the mouth. Pull both contact edges together at each commissure.
    corner=bell(a,21.4,9.8)*bell(z,28.9,9.7)*soft((a-6.5)/7.)
    track=20.4+.41*(51.-z)-.0049*(51.-z)**2
    crease=bell(a,track,2.79)*bell(z,44.,12.6)
    pad=bell(a,track+6.9,7.4)*bell(z,44.8,14.1)
    hollow=bell(a,25.8+.13*(z-30.),3.86)*bell(z,29.8,4.9)
    malar=bell(a,35.9+.22*(z-66.),16.2)*bell(z,70.3,20.3)
    # Move the lower lashes and thin margin with the lid. The pad below
    # it bunches up against a shallow crease as the upper lid eases down.
    margin=lower_lid(a)+rim_curve(a,np.sign(x))
    lower=bell(a,30.9,11.9)*bell(z,margin-.74,4.58)
    upper=bell(a,30.45,11.6)*bell(z,109.6,4.76)
    line=94.1+.018*(a-31.9)**2+.31*side
    furrow=bell(a,34.5,11.3)*bell(z,line,1.36)
    shelf=bell(a,33.2,14.7)*bell(z,line+2.9,3.37)
    brow=bell(a,21.8,12.5)*bell(z,120.9,8.3)
    return (side*near*(.78*corner+.54*pad+.48*malar+.13*shelf),
            near*(.31*corner+.36*crease-.47*pad+.4*hollow-.63*malar+
                  .24*furrow-.44*shelf-.43*lower-.17*upper),
            near*(1.61*corner+.88*pad+1.14*malar+.36*shelf+
                  .71*lower-.61*upper-.32*brow))


def expression_shapes(mesh,local,blink,eye_ids,skin_end):
    """Local offsets in metres. The eye and the lash are separate surfaces."""
    x,y,z=local.T*1000.
    a=np.abs(x)
    side=np.tanh(x/9.)
    rim=bell(a,30.,17.)*bell(z,94.,6.5)
    cheek=bell(a,42.,18.)*bell(z,76.,19.)
    brow=bell(a,24.,20.)*bell(z,122.,9.)
    corner=bell(a,20.,9.5)*bell(z,28.,8.)
    lips=bell(a,0.,19.)*bell(z,30.,12.)
    nose=bell(a,16.,4.5)*bell(z,58.,5.6)
    fold=bell(a,25.+.33*(50.-z),6.)*bell(z,41.,15.)
    pad=bell(a,32.+.31*(50.-z),9.)*bell(z,45.,15.)
    # Move the hairs with the underlying muscles. No skin deformation is
    # applied to the cornea, sclera, scalp or rigid hair attachment.
    front=soft((-y-39.)/39.)*(np.arange(len(x))<eye_ids[0])
    def skin(dx,dy,dz):
        return .001*front[:,None]*np.stack((dx,dy,dz),axis=1)
    # A momentary tightening of the palpebral opening in bright light.
    brows=bell(a,16.,12.5)*bell(z,120.,9.)
    pressure=skin(-1.4*side*brow+side*1.04*nose,
                  -1.14*cheek-.82*rim-.56*brows,
                  (.77+.24*side)*(1.42*cheek+1.16*rim-2.57*brow-.7*brows))
    pressure+=.094*blink
    # The eyes move before the head and return to the road before it does.
    # The eyelids follow a little, softening the lower scleral edge.
    glance=-.132*blink
    # The two optical axes converge on the approaching walker, on top of
    # the small baseline convergence for a point farther down the street.
    glance[eye_ids]=eyes(local,eye_ids,-.117,-.346,.0079)-local[eye_ids]
    far=.015*blink
    far[:,2]+=.00104*(1.-side*.47)*brows*front
    far[eye_ids]=eyes(local,eye_ids,.042,.103)-local[eye_ids]
    # Earlier in the walk he glances across at the merchant, then
    # briefly notices the approaching man in a light jacket. The second
    # look is much smaller. The inner brow and lower lid follow each one.
    merchant=skin(.33*rim+.38*brow,-.34*rim-.41*brows,
                  (.73+.42*side)*brows-.18*rim)-.083*blink
    merchant[eye_ids]=eyes(local,eye_ids,-.137,.231,-.0024)-local[eye_ids]
    approach=skin(-.18*rim,-.22*brows,(.48-.31*side)*brow+.24*rim)-.048*blink
    approach[eye_ids]=eyes(local,eye_ids,-.109,-.118,-.0013)-local[eye_ids]
    # The inner end of one eyebrow rises briefly as the lips relax.
    notice=(1.-.69*side)*brows
    lift=skin(-.46*side*notice,-.52*notice,.92*notice+.56*brow)
    # As his attention returns to the road the brow on the side away
    # from the passer-by settles first. The lower lid follows the cheek.
    settle=bell(x,21.,12.8)*bell(z,120.,10.4)
    cheek_lift=bell(x,-32.,16.)*bell(z,95.,6.3)
    focus=skin(-.76*settle+.21*side*rim,-.49*settle-.52*cheek_lift,
               -1.97*settle-.38*brow+.68*cheek_lift+.16*rim)
    focus+=.025*blink*(.83+.17*side[:,None])
    # After the blink the eyes land a little farther along the street.
    # Recede toward a point on the road near (-64, 1) as the head turns
    # through the last step. The two axes converge from different origins.
    tail=bell(x,-38.,10.1)*bell(z,122.,8.5)
    ledge=bell(a,30.1+1.1*side,6.5)*bell(z,100.6,2.8)
    ahead=skin(.56*rim+.21*brow,-.24*rim+.12*tail,
               .64*settle-.41*tail-.29*rim)-.069*blink*(1.+.26*side[:,None])
    ahead[eye_ids]=eyes(local,eye_ids,0.,.15,-.00096)-local[eye_ids]
    follow=skin(.18*ledge,.22*ledge,-.71*ledge*(1.-.45*side)-.22*rim)
    # The upper lid follows the downward refixation a beat later. The
    # nearer lid releases a little farther as the brow comes to rest.
    follow+=.063*blink*(1.-.32*side[:,None])
    follow[eye_ids]=eyes(local,eye_ids,.061,0.,-.00062)-local[eye_ids]
    # Release the jaw a fraction before the cheek begins to lift. The lip
    # rolls away from its partner in the middle first. The corners stay
    # attached throughout the gesture, including the change in direction.
    chin=bell(x,1.,27.)*bell(z,6.,19.)
    upper,lower=lip_contact(mesh,local,skin_end)
    contact=soft((19.9-a)/11.3)*bell(z,27.,7.8)
    lip=bell(x,0.,16.)*bell(z,23.,6.)
    slack=skin(.98*side*corner+.49*side*lips,
               .39*lip+.51*chin-.18*corner+.86*upper*contact,
               -1.26*chin-.61*lip+.13*corner+(.14*upper-.82*lower)*contact)
    # The inside of the lower lip turns up a little as the jaw drops.
    inner=bell(y,-87.15+.0145*x*x,1.22)*bell(z,26.8,1.9)
    slack[:,2]+=lower*contact*inner*(.000415+.00032*bell(x,8.,6.)+.00014*bell(x,-9.,5.))
    slack[tongue(mesh)]=[0.,.00018,-.00054]
    # The lips unpurse before the jaw lowers. A small traction on the
    # corners releases the middle of the lower lip into the light.
    release=skin(.86*side*corner+.44*side*lips,
                 .65*upper*contact+.14*lower*contact+.36*lips-.24*pad,
                 .28*upper*contact-.21*lower*contact-.22*corner*side+.21*pad)
    # As the brief smile fades the lower lip and the tissue beside the
    # nostril settle at different speeds on either side of the face.
    exhale=skin(.52*side*corner+.44*nose*side,
                -.58*pad+.59*fold-.38*cheek-.31*nose+.31*upper*contact,
                .62*pad-.51*side*corner-.39*lip+.23*nose-.43*lower*contact)
    exhale[tongue(mesh)]=[0.,.00011,-.00028]
    strength=1.-.143*side
    greet=skin((1.86*corner+.57*fold)*side*strength,
               (.49*fold-.48*pad-.36*cheek)*strength-.18*lips,
               (1.82*corner+1.42*pad+1.79*cheek+.74*rim)*strength+
               (1.24-.54*side)*brow-.36*lips)
    set_lips=skin(-.59*lips*side,.46*corner-.71*lips,
                  -.72*lips*np.tanh((z-28.)/4.4)-.55*corner+.46*nose)
    # A breath through the nose lifts one ala before the other as the
    # clerk meets the passer's eye. Carry the motion across the cheek
    # and upper lip so the changing highlight follows the skin itself.
    wing=bell(a,14.7,6.1)*bell(z,56.8,6.9)
    muzzle=bell(a,12.6,11.9)*bell(z,40.1,9.3)
    breadth=1.-.34*side
    breath=skin(side*(.66*wing+.29*pad)*breadth,
                (-.49*wing-.36*cheek+.37*fold+.31*muzzle)*breadth,
                (.61*wing+.56*pad+.33*cheek+.39*muzzle)*breadth+.18*rim)
    # The corner farther from the passer relaxes later. Let the lip
    # roll back into a shallow arc instead of closing into a straight
    # line. The tongue and upper teeth do not move with the cheek.
    smile=bell(a,19.8,10.3)*bell(z,30.2,9.3)
    muscle=bell(a,32.8-.24*(z-43.),13.7)*bell(z,49.,20.7)
    linger=.92+.41*side
    seam=bell(z,27.,3.8)*(.32*bell(x,-.4,4.6)+.23*bell(x,13.4,4.1))
    part=skin((1.16*side*smile+.32*side*muscle)*linger,
              (.57*smile-.48*muscle-.33*cheek+.25*fold+.28*muzzle)*linger,
              (1.34*smile+.92*muscle+.48*cheek+.24*wing)*linger-.22*lip+seam)
    # The corner on the observer's left releases first. A moment later
    # the other cheek takes up the slack in the lower lip, rolling its
    # edge under the upper lip rather than stretching both sides straight.
    left=bell(x,-19.7,6.2)*bell(z,29.,7.7)
    right=bell(x,18.9,7.1)*bell(z,28.9,8.2)
    pull=bell(x,28.7+.21*(z-42.),8.6)*bell(z,42.,13.6)
    edge=bell(z,27.7,4.7)
    roll=.41*bell(x,-11.3,4.2)-.27*bell(x,8.7,4.2)
    outer=bell(x,-22.9,3.54)*bell(z,28.4,6.8)
    exhale+=skin(.31*left+.14*right,.34*left-.23*fold,
                 -.64*left-.22*right+roll*edge)
    part+=skin(.54*right+.28*pull+.21*left,
               .24*right-.37*pull+.23*left-.36*edge*roll,
               1.17*right-.42*left+.62*pull+.59*edge*roll-.46*outer)
    # He recognises the passer first with the near end of one brow.
    # The other arch barely responds. A short unequal fold follows just
    # above the lifted inner end, shallow enough to relax with the brow.
    medial=bell(x,-19.1,13.4)*bell(z,123.6,10.1)
    outer=bell(x,34.6,12.3)*bell(z,122.8,9.3)
    line=136.2-.009*(x+20.)**2+.33*np.sin(.51*x)
    frontalis=bell(x,-21.4,14.3)*(bell(z,line,1.18)-.46*bell(z,line-1.6,1.77))
    interest=skin(.48*medial+.23*outer,
                  -.41*medial+.17*frontalis+.28*outer,
                  1.41*medial-.55*outer+.23*cheek)
    # The upper cheek bunches after the eyes, increasing the fullness
    # below the lower rim while drawing the fold toward the cheekbone.
    mound=bell(a,32.+.24*(z-60.),12.4)*bell(z,61.5,18.4)
    groove=bell(a,23.86+.29*(52.-z),4.2)*bell(z,49.,13.9)
    lift_pad=bell(a,33.1,17.3)*bell(z,87.7,8.2)
    near=.81-.38*side
    response=skin((.76*mound+.54*pad+.29*groove)*side*near,
                  (-.89*mound-.36*pad+.37*groove-.43*lift_pad)*near,
                  (1.24*mound+.48*lift_pad+.55*pad+.19*corner)*near)
    # The short crease just outside the near corner forms as the cheek
    # lifts. Both lips rise together on the bow, leaving the aperture
    # free to open independently with the lower jaw.
    arc=bell(z,27.4,4.8)*soft((-y-80.5)/4.9)
    bow=.39*bell(x,-8.1,4.2)-.24*bell(x,.6,4.1)+.19*bell(x,9.3,3.6)
    dimple=bell(x,-24.8-.22*(z-30.),3.3)*bell(z,29.6,5.3)
    roll=bell(x,-25.2-.18*(z-35.),5.7)*bell(z,37.4,7.3)
    response+=skin(-.35*dimple,.61*dimple-.31*roll,.54*roll+arc*bow)
    bow_roll=skin(*upper_lip(x,y,z))
    smile_lift=skin(*smiling_cheek(x,z))
    # Blink shapes are measured on the source lids, including attached
    # lashes. Co-motion of the lower rim closes the last sliver of sclera.
    eyelid=blink*.976
    eyelid[:,2]+=.00033*front*rim
    closures=[]
    for f in BLINKS:
        closures.extend([(f-2,0.),(f-1,.41),(f,1.),(f+1,.66),(f+2,.19),(f+4,0.)])
    return [
        ('Clerk blink',eyelid,closures),
        ('Near-side glance',glance,[(560,0.),(615,.03),(618,.31),(645,.19),(648,.04),
            (695,.0),(699,.13),(702,.74),(706,.92),(709,.97),(713,.99),(715,1.),
            (718,1.),(721,.91),(724,.58),(726,.21),(728,.0),(732,.0),
            (734,.0),(742,.077),(744,.096)]),
        ('Beyond the crossing',far,[(525,.0),(555,.24),(615,.0),(651,.43),(685,.55),(695,.0),
            (724,.0),(729,.12),(731,.94),(734,1.),(736,.97),(738,.28),(741,.12),(744,.07)]),
        ('Passing merchant',merchant,[(562,.0),(564,.04),(566,.51),(568,1.06),
            (571,.99),(575,.97),(579,1.04),(582,1.075),(584,.38),(587,.0)]),
        ('First look across',approach,[(615,.0),(618,.24),(620,.66),(623,.84),
            (627,.994),(632,1.01),(636,1.02),(638,.73),(640,.0),
            (662,.0),(664,.4),(670,.44),(673,.42),(676,.0)]),
        ('Daylight squint',pressure,[(555,.0),(590,.39),(600,.49),(603,.0),(607,.59),
            (651,.37),(682,.83),(703,.86),(715,.48),(720,.32),(725,.27),
            (728,.0),(731,.23),(737,.46),(744,.64)]),
        ('Inner brow',lift,[(555,.0),(665,.0),(695,.08),(704,.43),(711,.76),
            (716,.98),(721,.46),(724,.25),(728,.0),(734,.16),(740,.0)]),
        ('Settle after the glance',focus,[(732,.0),(735,.08),(738,.36),(741,.81),(744,1.)]),
        ('Fix farther along the road',ahead,[(732,.0),(734,.05),(735,.15),
            (736,.39),(737,.76),(738,.99),(739,1.02),(741,.97),(744,.89)]),
        ('Follow the pavement',follow,[(735,.0),(736,.04),(737,.16),(738,.41),
            (740,.60),(742,.78),(744,.98)]),
        ('Press',set_lips,[(555,.0),(573,.32),(584,.1),(604,.43),(656,.16),(699,.53),(711,.18),
            (722,.08),(730,.21),(737,.08),(741,.11),(744,.18)]),
        ('Ease the jaw',slack,[(555,.0),(585,.45),(600,.05),(619,.15),(628,.58),
            (641,.12),(658,.23),(695,.0),(699,.04),
            (709,.26),(715,.93),(718,.98),(721,.78),(728,.17),(733,.39),(737,.15),(744,.06)]),
        ('Relax the lips',release,[(695,.0),(701,.13),(705,.31),(708,.52),
            (712,.94),(716,.87),(720,.59),(723,.28),(726,.08),(730,.0)]),
        ('Exhale after turning',exhale,[(728,.0),(732,.11),(735,.43),
            (738,.87),(740,.96),(742,.63),(744,.29)]),
        ('Nasal breath',breath,[(701,.0),(705,.14),(711,.71),(715,.97),(719,.62),
            (724,.19),(730,.0),(737,.14),(741,.58),(744,.73)]),
        ('Delayed release at the cheek',part,[(703,.0),(707,.11),(714,.36),
            (716,.46),(720,.31),(727,.0),(735,.18),(739,.46),(742,.86),(744,.77)]),
        ('Catch the eye',interest,[(701,.0),(706,.12),(711,.66),(715,1.),
            (718,.74),(723,.29),(728,.0),(731,.14),(735,.52),(739,.29),(744,.0)]),
        ('Lift the cheek after the glance',response,[(705,.0),(712,.14),(717,.59),
            (722,.72),(726,.38),(729,.25),(732,.7),(736,1.),(740,.59),(744,.14)]),
        ('Upper lip roll',bow_roll,[(553,.85),(695,.85),(713,.96),(719,1.),
            (728,.87),(734,.76),(740,.92),(744,.84)]),
        ('Smile reaching the lids',smile_lift,[(729,.0),(731,.21),(733,.59),
            (735,.89),(737,1.),(740,.88),(742,.74),(744,.56)]),
        ('Recognition',greet,[(555,.0),(686,.03),(713,.06),(719,.19),(724,.34),
            (730,.73),(736,1.),(740,.84),(744,.33)]),
    ]


def carry_shapes(actor,local,blink,eye_ids):
    """Glance at the path, squint under the brim and brace the lower lip.
    The crown and the fitted hat travel with the original gait throughout.
    """
    first,last,times=CARRIERS[actor]
    x,y,z=local.T*1000.
    a=np.abs(x)
    side=np.tanh(x/8.)
    front=soft((-y-47.)/28.)*(np.arange(len(x))<eye_ids[0])
    brow=bell(a,23.,16.)*bell(z,121.,9.)
    cheek=bell(a,39.,18.)*bell(z,81.,19.)
    lips=bell(a,9.,16.)*bell(z,28.,9.)
    nose=bell(a,16.,5.)*bell(z,57.,6.)
    corner=bell(a,18.,9.)*bell(z,28.,10.)
    brace=np.stack((side*(.81*nose-.68*corner-.95*brow),
                    -.64*cheek-.54*lips-.51*nose,
                    (1.+.27*side)*(.84*cheek-1.7*brow-.83*corner)-.61*lips*np.tanh((z-27.)/6.)),axis=1)
    brace*=.001*front[:,None]
    partial=.069*blink
    partial[eye_ids]=eyes(local,eye_ids,.031,.089 if actor%3 else -.078)-local[eye_ids]
    closure=.978*blink
    if actor==235:
        moving=soft((-blink[:,2]-.00039)/.0018)
        closure[:,1]-=.00041*moving*soft((-y-72.)/5.)*bell(a,29.,9.4)
        closure[:,2]-=.00020*moving*bell(a,41.4,3.3)
        brace[:,2]+=.00121*front*side*corner
    closures=[]
    for f in times:
        closures.extend([(f-2,0.),(f-1,.44),(f,1.),(f+1,.62),(f+2,.17),(f+4,0.)])
    lead,trail=times
    return [
        ('Blink under the brim',closure,closures),
        ('Check the path',partial,[(first,.24),(lead-7,.33),(lead,.07),(lead+3,.09),
            (lead+7,.92),(lead+20,.76),(lead+24,.17),(trail-12,.18),
            (trail-8,.64),(trail,.18),(min(last-2,trail+14),.36),(last,.17)]),
        ('Steady the load',brace,[(first,.3),(lead,.59),(lead+17,.21),(lead+39,.87),
            (trail-21,.38),(trail-12,.64),(trail+2,.26),(min(last-2,trail+15),.82),(last,.49)]),
    ]


def market_shapes(actor,local,blink,eye_ids,mesh,skin_end):
    """Gentle eye and mouth motion for the nearer pedestrians."""
    first,last,times=MARKET[actor]
    x,y,z=local.T*1000.
    a=np.abs(x)
    side=np.tanh(x/9.)
    front=soft((-y-42.)/31.)*(np.arange(len(x))<eye_ids[0])
    brow=bell(a,22.,16.)*bell(z,119.,9.)
    cheek=bell(a,37.,19.)*bell(z,79.,17.)
    pad=bell(a,22.,9.)*bell(z,29.,9.)
    lips=bell(a,5.,15.)*bell(z,28.,8.)
    notice=.001*front[:,None]*np.stack((
        (.91*pad-.63*brow)*side,
        -.88*cheek+.51*pad+.34*lips,
        (1.-.46*side)*(.92*brow+.70*pad)+.78*cheek-.71*lips),axis=1)
    gaze=-.035*blink
    turn={67:.106,68:-.082,69:.134,70:-.085,71:.096,73:.045,74:.057,75:.122,83:-.114,
          138:-.116,140:.143,143:.073,146:-.126,172:.099,173:-.171}[actor]
    pitch=.057 if actor in (73,74) else -.042
    gaze[eye_ids]=eyes(local,eye_ids,pitch,turn,.0036)-local[eye_ids]
    eyelid=.989*blink
    eyelid[:,2]+=.00047*front*bell(a,30.,17.)*bell(z,94.,6.5)
    moving=soft((-blink[:,2]-.00039)/.0018)
    if actor==67:
        eyelid[:,1]-=.00066*moving*bell(a,30.,6.)
    else:
        eyelid[:,1]-=.00027*moving*bell(a,39.,6.)
        eyelid[:,2]-=.00026*moving*bell(a,41.4,3.3)
    if actor==83:
        eyelid[:,1]-=.00077*moving*bell(a,30.9,6.8)
        outer=bell(a,41.67,2.7)*bell(z,104.1,3.6)*front
        eyelid[:,0]-=.0004*side*outer
        eyelid[:,1]-=.00073*outer
    if actor==73:
        eyelid[:,1]-=.00109*moving*bell(a,31.1,7.1)
        outer=bell(a,41.62,2.33)*bell(z,104.27,3.4)*front
        eyelid[:,0]-=.00039*side*outer
        eyelid[:,1]-=.00111*outer
        eyelid[:,2]-=.00062*outer*np.tanh((z-104.23)/1.04)
    if actor==74:
        # A small breath moves the middle of the lower lip. The crease of
        # the nearer cheek and the brow lift a fraction before release.
        centre=bell(x,-1.3,13.4)*bell(z,25.8,7.8)*front
        lower=.5+.5*np.tanh((29.-.022*x-z)*1.5)
        notice[:,2]-=.00108*centre*lower
        notice[:,2]+=.00051*front*side*(pad+.78*cheek)
        notice[:,1]+=.00028*lower*centre
    if actor in (73,74):
        # Both men look left towards the other speaker. Fit the outer
        # corner to this rotated globe for the last part of the blink.
        edge=bell(x,-41.82,2.33)*bell(z,104.51,3.5)*front
        eyelid[:,1]-=edge*(.00052 if actor==73 else .00107)
        eyelid[:,2]-=edge*(.000081 if actor==73 else .00032)*np.tanh((z-104.39)/1.24)
    if actor==71:
        # The outer roll is shallower on this head. Follow the corneal
        # surface as it rounds the rim and meet at the medial corner.
        notice+=.112*blink*(1.+.36*side[:,None])
        notice[:,2]+=.001*front*(.45*cheek-.9*brow-.94*side*pad)
        Y=y+1000.*eyelid[:,1]
        Z=z+1000.*eyelid[:,2]
        rim=bell(a,32.45,8.37)*bell(Z,99.4,4.18)
        outer=bell(a,40.7,3.64)*bell(Z,103.16,3.78)
        eyelid[:,1]-=.00158*(rim+.77*outer)*front*soft((-Y-72.)/4.9)
        inner=bell(a,20.06,2.29)*bell(Z,101.82,2.58)*moving
        eyelid[:,2]-=.00076*inner
        eyelid[:,1]-=.00058*inner
    if actor in (146,173):
        inner=bell(a,20.23,3.29)*bell(z+1000.*eyelid[:,2],101.5,3.69)*moving
        eyelid[:,2]-=.00097*inner
        eyelid[:,1]-=.00054*inner
    if actor in (138,140,143,172):
        # These men have a prominent lower orbital rim. Curve the mobile
        # edge over the rim in the final part of each closing stroke.
        reach={138:.00119,140:.00071,143:.00121,172:.00113}[actor]
        eyelid[:,1]-=reach*moving*soft((-y-72.)/5.)*bell(a,29.1,9.6)
    if actor==69:
        eyelid[:,2]-=.00021*moving*bell(a,32.,4.9)
        outer=bell(a,42.2,2.21)*bell(z,104.65,4.76)*front
        eyelid[:,0]-=.00032*side*outer
        eyelid[:,1]-=.00086*outer
        eyelid[:,2]-=.00048*outer*np.tanh((z-104.36)/1.25)
    closures=[]
    for f in times:
        closures.extend([(f-2,0.),(f-1,.42),(f,1.),(f+1,.63),(f+2,.12),(f+4,0.)])
    lead,trail=times
    shapes=[
        ('Market blink',eyelid,closures),
        ('Glance ahead',gaze,[(first,.45),(lead-3,.26),(lead,.0),(lead+6,.49),
            (lead+36,.27),(trail-8,.49),(trail,.0),(trail+6,.79),
            (trail+13,.86),(trail+19,.39),(trail+24,.03),(last,.16)]),
        ('Ease the cheek',notice,[(first,.14),(lead,.27),(lead+13,.69),
            (trail-7,.06),(trail+2,.19),(trail+14,.76),(trail+24,.43),(last,.23)]),
    ]
    if actor==69:
        # The approaching pedestrian looks briefly towards the awning
        # before returning to the pavement. A single brow lifts first.
        upper,lower=lip_contact(mesh,local,skin_end)
        centre=soft((19.9-a)/11.5)*bell(z,27.8,7.6)
        rim=bell(a,31.,12.)*bell(z,94.,7.)
        tilt=1.-.65*side
        response=.001*front[:,None]*np.stack((
            (1.35*pad+.67*lips)*side,
            .86*upper*centre-.43*lower*centre-.62*cheek,
            (1.23*pad+1.57*brow+.55*cheek+.76*rim)*tilt-.58*lips+
            (.31*upper-.44*lower)*centre),axis=1)
        response+=.183*blink*(1.-.48*side[:,None])
        response[tongue(mesh)]=[0.,.00011,-.00032]
        glance=-.067*blink
        glance[eye_ids]=eyes(local,eye_ids,-.091,-.19,.0039)-local[eye_ids]
        shapes.extend([
            ('Brow and lip corner',response,[(293,0.),(299,.31),(304,.59),
                (308,.96),(311,.87),(315,.19),(319,.04),(323,0.)]),
            ('Across the street',glance,[(294,0.),(302,.05),(305,.26),
                (307,.81),(309,1.),(311,.94),(313,.51),(315,.08),(318,0.)]),
        ])
    return shapes


def bind(obj,local,blink,eye_ids,skin_end,anchors):
    """Evaluate the local basis after each baked step, including subframes."""
    mesh=obj.data
    actor=obj.get('actor',obj.get('group_index'))
    carrier=actor in CARRIERS
    passer=actor in MARKET
    start,end,blinks=MARKET.get(actor,CARRIERS.get(actor,(553,744,BLINKS)))
    label=f'挑擔者 {actor}・看路與眨眼' if carrier else '山下町・職員的眼神與表情'
    if passer:
        label=f'市街行人 {actor}・顧盼與眨眼'
    group=bpy.data.node_groups.new(label,'GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    link=group.links.new

    def node(kind,name,x,y):
        n=group.nodes.new(kind)
        n.label=n.name=name
        n.location=x,y
        return n

    def vec(op,x,y,p,q=None):
        n=node('ShaderNodeVectorMath',op,x,y)
        n.operation=op
        link(p,n.inputs[0])
        if q is not None:
            link(q,n.inputs['Scale' if op=='SCALE' else 1])
        return n.outputs[0]

    def key(socket,curve):
        # Rest before arrival and after exit. The independent performance
        # belongs only to this shot. The linked walk remains valid outside.
        for f,v in [(start-35,0.),*curve,(end+11,0.)]:
            socket.default_value=v
            socket.keyframe_insert(data_path='default_value',frame=f)

    geo=node('NodeGroupInput','Walking pose',-1700,530).outputs['Geometry']
    pos=node('GeometryNodeInputPosition','Posed position',-1710,650).outputs['Position']
    triangle=[]
    for i,index in enumerate(anchors):
        sample=node('GeometryNodeSampleIndex',f'Scalp {i}',-1450,920-i*285)
        sample.data_type='FLOAT_VECTOR'
        sample.domain='POINT'
        link(geo,sample.inputs['Geometry'])
        link(pos,sample.inputs['Value'])
        sample.inputs['Index'].default_value=int(index)
        triangle.append(sample.outputs['Value'])

    a,b,c=triangle
    rotation=node('FunctionNodeAxesToRotation','Skull basis',-985,700)
    rotation.primary_axis='X'
    rotation.secondary_axis='Y'
    link(vec('SUBTRACT',-1210,780,b,a),rotation.inputs['Primary Axis'])
    link(vec('SUBTRACT',-1210,535,c,a),rotation.inputs['Secondary Axis'])
    def rotate(x,y,vector):
        n=node('FunctionNodeRotateVector','Follow the head',x,y)
        if isinstance(vector,np.ndarray):
            n.inputs['Vector'].default_value=vector.tolist()
        else:
            link(vector,n.inputs['Vector'])
        link(rotation.outputs['Rotation'],n.inputs['Rotation'])
        return n.outputs['Vector']

    # Match Blender's X-primary, Y-secondary orthonormalization.
    origin,right,back=local[anchors]
    u=right-origin
    u/=np.linalg.norm(u)
    normal=np.cross(u,back-origin)
    normal/=np.linalg.norm(normal)
    axes=np.column_stack((u,np.cross(normal,u),normal))
    offset=None
    shapes=(market_shapes(actor,local,blink,eye_ids,mesh,skin_end) if passer else
            carry_shapes(actor,local,blink,eye_ids) if carrier else
            expression_shapes(mesh,local,blink,eye_ids,skin_end))
    falloff=soft((local[:,2]+.036)/.057)
    if actor==ACTOR:
        bind_stubble(mesh,local,shapes,falloff)
    for i,(name,data,curve) in enumerate(shapes):
        attr=mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',(data@axes).astype('f').ravel())
        h=-i*240
        read=node('GeometryNodeInputNamedAttribute',name,-1470,h)
        read.data_type='FLOAT_VECTOR'
        read.inputs['Name'].default_value=name
        weight=node('ShaderNodeVectorMath',name+' intensity',-1190,h)
        weight.operation='SCALE'
        link(read.outputs['Attribute'],weight.inputs[0])
        key(weight.inputs['Scale'],curve)
        delta=weight.outputs[0]
        offset=delta if offset is None else vec('ADD',-965+(i-1)*190,h+60,offset,delta)
    moving=vec('ADD',85,100,pos,rotate(-150,-590,offset))
    # Turn at the upper cervical joint, keeping the neck inside the shirt.
    pivot=vec('ADD',-335,810,a,rotate(-550,885,(np.array([0.,.012,.005])-origin)@axes))
    axis=rotate(-535,525,np.array([0.,0.,1.])@axes)
    if actor==ACTOR:
        # During the last step the head catches up with the gaze. Share
        # one angle between the skull and the inverse turn of each globe.
        # This keeps the world-space fixation and vergence intact while
        # releasing the sideways pull against the lids after the blink.
        share=node('ShaderNodeValue','Turn with the gaze',-690,1550).outputs[0]
        key(share,[(729,0.),(731,.005),(734,.049),(737,.079),
                   (738,.081),(741,.070),(744,.043)])
        eyeloc=np.zeros_like(local)
        centres=np.tile([.0304,-.066,.1058],(len(eye_ids),1))
        centres[:,0]*=np.sign(local[eye_ids,0])
        eyeloc[eye_ids]=(centres-origin)@axes
        mesh.attributes.new('Globe centre','FLOAT_VECTOR','POINT').data.foreach_set(
            'vector',eyeloc.astype('f').ravel())
        field=node('GeometryNodeInputNamedAttribute','Globe centre',-1600,1580)
        field.data_type='FLOAT_VECTOR'
        field.inputs['Name'].default_value='Globe centre'
        rel=field.outputs['Attribute']
        centre=vec('ADD',-620,1870,a,rotate(-859,1860,rel))
        length=node('ShaderNodeVectorMath','Radius from scalp basis',-1330,1550)
        length.operation='LENGTH'
        link(rel,length.inputs[0])
        globe=node('ShaderNodeMath','Both eyes',-1130,1550)
        globe.operation='GREATER_THAN'
        globe.inputs[1].default_value=.001
        link(length.outputs['Value'],globe.inputs[0])
        correction=node('ShaderNodeMath','Turn eyes only',-445,1510)
        correction.operation='MULTIPLY'
        link(globe.outputs[0],correction.inputs[0])
        link(share,correction.inputs[1])
        counter=node('ShaderNodeVectorRotate','Hold the crossing in view',-174,1720)
        counter.rotation_type='AXIS_ANGLE'
        counter.invert=True
        link(moving,counter.inputs['Vector'])
        link(axis,counter.inputs['Axis'])
        link(centre,counter.inputs['Center'])
        link(correction.outputs[0],counter.inputs['Angle'])
        moving=counter.outputs[0]
    turn=node('ShaderNodeVectorRotate','Return to the road',320,580)
    turn.rotation_type='AXIS_ANGLE'
    link(moving,turn.inputs['Vector'])
    link(pivot,turn.inputs['Center'])
    link(axis,turn.inputs['Axis'])
    # During frames 709–716 the other walker is about 2–3 m away. The
    # eyes briefly follow him. Turn back before he crosses the shoulder.
    if passer:
        lead,trail=blinks
        # The merchant wears a stiff hat bound to the existing head keys.
        angle={67:.055,68:0.,69:.057,70:0.,71:0.,73:0.,74:0.,75:0.,83:-.063,
               138:0.,140:0.,143:0.,146:-.051,172:0.,173:-.106}[actor]
        key(turn.inputs['Angle'],[(start,.24*angle),(lead+4,.71*angle),
            (lead+16,.13*angle),(trail-1,.09*angle),(trail+12,angle),
            (trail+26,.24*angle),(end,0.)])
    elif not carrier:
        total=node('ShaderNodeMath','Look back down the street',75,1290)
        total.operation='ADD'
        link(share,total.inputs[1])
        link(total.outputs[0],turn.inputs['Angle'])
        key(total.inputs[0],[(555,-.129),(563,-.136),(568,-.122),(576,-.115),(582,-.11),
            (589,-.166),(596,-.186),(604,-.193),(633,-.197),(660,-.156),
            (689,-.159),(697,-.23),(701,-.314),(706,-.438),(709,-.463),
            (712,-.478),(715,-.492),(718,-.531),(721,-.515),(724,-.446),
            (727,-.355),(730,-.246),(733,-.203),(738,-.136),(742,-.087),(744,-.071)])
    smooth=mesh.attributes.new('Collar falloff','FLOAT','POINT')
    smooth.data.foreach_set('value',falloff.astype('f'))
    influence=node('GeometryNodeInputNamedAttribute','Collar falloff',355,160)
    influence.data_type='FLOAT'
    influence.inputs['Name'].default_value='Collar falloff'
    delta=vec('SUBTRACT',546,550,turn.outputs[0],pos)
    place=node('GeometryNodeSetPosition','Facial motion',1000,535)
    link(geo,place.inputs['Geometry'])
    link(vec('SCALE',780,467,delta,influence.outputs['Attribute']),place.inputs['Offset'])
    output=node('NodeGroupOutput','Performance',1230,535)
    link(place.outputs['Geometry'],output.inputs['Geometry'])
    action='Walk through the market' if passer else 'Balance the yoke' if carrier else 'Greeting at the crossing'
    modifier=obj.modifiers.new(action,'NODES')
    modifier.node_group=group
    obj['expression_blinks']=blinks
    obj['expression_basis']=anchors


def complexion(mesh,local,blink,skin_end,carrying=False,clerk=False):
    """Restrained pigmentation over the skin only, in the moving rest frame."""
    x,y,z=local.T*1000.
    a=np.abs(x)
    front=soft((-y-39.)/35.)
    orbit=bell(a,30.,16.)*bell(z,107.,12.)
    lid=bell(a,30.,15.)*bell(z,109.+.08*(a-27.),2.7)
    lower=bell(a,32.,18.)*bell(z,96.-.12*(a-29.),4.6)
    brown=bell(a,30.,21.)*bell(z,121.+3.4*np.sin((a-9.)*.077)-.09*(a-10.),4.1)
    shadow=bell(a,8.,18.)*bell(z,46.,5.)+.79*bell(a,23.,29.)*bell(z,13.,11.)
    cheek=bell(a,39.,20.)*bell(z,83.,13.)
    ears=soft((a-67.)/17.)*bell(y,1.,22.)*bell(z,89.,32.)
    tone=1.-front[:,None]*(orbit[:,None]*[.062,.141,.122]+
          lid[:,None]*[.056,.095,.075]+lower[:,None]*[.054,.137,.111]+
          brown[:,None]*[.41,.39,.37]+shadow[:,None]*[.235,.175,.089]+
          cheek[:,None]*[-.01,.055,.034])
    tone+=ears[:,None]*np.array([.071,-.093,-.082])
    tone+=np.array([-.046,.018,.045])*(front*bell(a,8.,14.)*bell(z,30.,4.))[:,None]
    tone+=np.array([-.016,.019,.037])*(front*bell(a,5.,14.)*bell(z,23.1,3.7))[:,None]
    tone-=np.array([.095,.136,.10])*(front*bell(a,6.,7.)*bell(z,44.,7.))[:,None]
    under=bell(z,-9.,7.)*bell(a,12.,19.)*soft((-y-39.)/21.)
    tone-=np.array([.21,.195,.16])*under[:,None]
    rim=bell(a,12.,6.4)*bell(z,58.,4.)*soft((-y-88.)/6.)
    tone-=np.array([.13,.217,.226])*rim[:,None]
    outer=bell(a,41.,6.)*bell(z,105.5,2.4)*front
    tone+=np.array([.13,.17,.13])*outer[:,None]
    if not carrying:
        canthus=bell(a,20.95,1.59)*bell(z,102.08,1.56)*soft((-y-76.)/3.)
        tone+=np.array([.17,-.155,-.031])*canthus[:,None]
        pad=bell(a,23.64,9.74)*bell(z,94.1+.24*(a-27.),3.31)
        tone+=np.array([.047,.133,.124])*(pad*front)[:,None]
        inner=soft((y+89.8-.014*x*x)/1.6)*soft((-y-80.)/3.6)*bell(z,26.8,1.85)
        tone+=np.array([.17,-.14,-.09])*inner[:,None]
        upper=bell(x,-.8,17.6)*bell(z,40.6-.016*x*x,5.86)*soft((-y-78.)/9.)
        tone-=np.array([.103,.171,.207])*upper[:,None]
        roots=bell(x,1.,17.)*bell(z,43.,5.7)+.68*bell(a,32.,12.)*bell(z,19.,14.)
        tone-=np.array([.049,.039,.013])*(front*roots)[:,None]
    throat=bell(z,-8.,25.)*(1.-soft((-y-32.)/33.))
    tone-=np.array([.075,.12,.136])*(throat*bell(a,31.,15.))[:,None]
    if carrying:
        t=bell(z,10.,42.)*soft((y-17.)/31.)
        sun=bell(z,-9.,24.)*soft((y+16.)/31.)
        tone-=np.array([.071,.18,.204])*sun[:,None]
        tone-=np.array([.12,.12,.115])*(t*bell(x,0.,11.))[:,None]
        tone-=np.array([.064,.08,.094])*(t*bell(a,34.,8.))[:,None]
    tone-=soft((18.-z)/39.)[:,None]*np.array([.025,.072,.09])
    if clerk:
        # The source atlas has a stripe of saturated pigment across the
        # lower lip. Retain the colour inside the mouth while easing the
        # exposed rim into the surrounding skin and beard shadow.
        mouth=bell(x,-1.6,18.4)*bell(z,26.34-.018*x,6.5)*soft((-y-80.)/8.)
        jaw=bell(z,34.,39.)*soft((y+116.)/23.)*soft((-y+5.)/37.)
        rim=bell(x,-9.8,15.6)*bell(z,23.4,5.1)
        tone*=1.+jaw[:,None]*[-.042,.027,.094]
        tone*=1.+mouth[:,None]*[-.074,.158,.167]
        tone*=1.+(rim*front)[:,None]*[-.039,.035,.027]
        centre=bell(x,2.1,9.5)*bell(z,26.8,3.02)*soft((-y-84.)/4.6)
        tone*=1.+centre[:,None]*[-.103,.135,.123]
        # Measured rest heights at the line of contact. The upper bow
        # is narrower than the lower roll. Let pigment thin unevenly
        # through the transition to the shaved skin.
        height,upper,peaks,surface=lip_profile(x,y,z)
        lower=7.24-.012*x*x-.68*bell(x,-7.2,4.7)
        width=np.where(height>0.,upper,lower)
        gate=surface*soft((11.-abs(height))/2.2)
        roll=gate*soft((width+1.6-abs(height))/3.1)
        border=gate*bell(abs(height)-width,.96,2.3)
        tone*=1.+border[:,None]*[-.098,.084,.129]
        # Colour follows the moving bow. The pale ridge is strongest
        # beside the philtrum and fades toward the corners. The broader
        # lower lip turns into the sun and has less diffuse pallor.
        ridge=gate*bell(height-upper,.41,.94)*(.68*peaks+.32)
        high=roll*soft((height+.06)/1.6)
        low=roll*soft((-height-.11)/2.36)
        tone*=1.+ridge[:,None]*[.111,.062,.035]
        tone*=1.+high[:,None]*[.033,-.146,-.03]
        tone*=1.+low[:,None]*[-.063,-.133,-.146]
        # The atlas includes a painted shadow in the slit. Restore some
        # pigment on the turned-in edges. The closed lip, tooth and tongue
        # surfaces then supply the actual moving occlusion.
        contact=gate*bell(height,.27,1.78)*(.86+.24*bell(x,-8.,5.8))
        tone*=1.+contact[:,None]*[.201,.28,.341]
        # The furrows splay out from the inner rim. Keep their coordinates
        # on the same piece of skin even when the jaw drops.
        along=x*(1.+.014*height)+.247*np.sin(.56*x+.42*height)
        channels=np.stack((along,y,height),axis=1)*.001
        channels[skin_end:]=0.
        attr=mesh.attributes.new('Lip surface','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',channels.astype('f').ravel())
        # Less yellow on the upper cheek, nose and forehead. Preserve
        # the capillary colour nearer the eyelid and the nostril.
        mid=bell(x,-.71,56.)*bell(z,80.,42.)
        temple=bell(a,43.,22.)*bell(z,126.,31.)
        high=bell(x,3.5,42.)*bell(z,146.,23.)
        shade=np.minimum(1.,front*(mid+.62*temple+.84*high))
        tone*=1.+shade[:,None]*[-.068,.019,.147]
        # A shallow flush runs from the inner eye to the cheekbone.
        # The upper edge curves under the eyelid, away from the temple.
        malar=bell(a,35.5-.95*np.sign(x),17.2)*bell(z,81.2+.19*(a-34.),11.2)
        wing=bell(a,16.5,5.9)*bell(z,63.1,8.7)
        warmth=front*(malar*(.76+.21*np.tanh(x/13.))+.5*wing)
        tone*=1.+warmth[:,None]*[.024,-.045,-.021]
    tone[skin_end:]=1.
    attr=mesh.attributes.new('Skin complexion','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',tone.astype('f').ravel())
    attr=mesh.attributes.new('Skin rest','FLOAT_VECTOR','POINT')
    # The unfolded upper lid gives its surface detail an even spacing.
    # The coordinates remain fixed on the same vertices through a blink.
    attr.data.foreach_set('vector',(local+.78*blink).astype('f').ravel())
    if carrying:
        return
    # A closed lid presents several times more surface to the camera than
    # its thin folded counterpart. Retain the coloured lid margin, avoiding
    # the long dark streaks that stretching the open-eye atlas would leave.
    mobile=soft((-1000.*blink[:,2]-.55)/2.45)*soft((-y-75.)/5.)
    margin=lower_lid(a)+rim_curve(a,np.sign(x))
    tear=bell(z,margin-.29,.46)*soft((a-19.)/5.)*soft((41.-a)/4.)*soft((-y-78.)/2.)
    tear+=.84*bell(a,20.95,1.72)*bell(z,102.1,1.3)*soft((-y-76.)/3.)
    if clerk:
        vermilion=roll
    else:
        vermilion=soft((21.5-a)/9.)*bell(z,27.1,6.37)*soft((-y-78.)/10.)
    wet=np.clip(tear+(.045 if clerk else .096)*vermilion*bell(z,26.,3.6),0.,1.)
    if clerk:
        wet*=1.-.48*bell(x,10.2,6.3)*bell(z,24.,3.8)
    fields=np.stack((.72*mobile,vermilion,wet),axis=1)
    fields[skin_end:]=0.
    attr=mesh.attributes.new('Lid lip moisture','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',fields.astype('f').ravel())
    # The thin, more vascular skin on the alae and lips scatters light
    # farther than the surrounding cheek and the shaved upper lip.
    translucent=.79*bell(a,8.,17.)*bell(z,56.,13.)+.85*bell(x,0.,17.)*bell(z,27.,6.)
    translucent+=.56*bell(a,10.,17.)*bell(z,45.,12.)+.35*tear
    if clerk:
        translucent+=.32*contact+.12*malar
    translucent=np.minimum(1.,front*translucent+.54*ears)
    translucent[skin_end:]=0.
    attr=mesh.attributes.new('Translucent skin','FLOAT','POINT')
    attr.data.foreach_set('value',translucent.astype('f'))
    # The small atlas has a band of baked red shadow across the ear
    # bowl. Keep some of the original pigment and let the helix, tragus
    # and surrounding skin determine the highlights and shade.
    auricle=soft((a-71.)/7.)*soft((y+6.)/13.)*soft((25.-y)/9.)
    auricle*=soft((118.-z)/8.)*soft((z-61.)/12.)
    cheek=soft((a-18.)/19.)*soft((-y-27.)/27.)*bell(z,61.,28.)
    brow=bell(x,-4.,42.)*bell(z,143.,22.)*front
    pores=.66*cheek+.34*brow+.48*mobile
    # Restore the pigmentation between the nose and the vermilion, where
    # the atlas of the shaved upper lip has a cool rectangular highlight.
    shaved=bell(x,1.,14.7)*bell(z,42.6-.014*x*x,6.3)*soft((-y-76.)/10.)
    pad=.27*cheek+.09*brow+.71*shaved
    region=np.stack((.76*auricle,pad,np.minimum(1.,pores)),axis=1)
    region[skin_end:]=0.
    attr=mesh.attributes.new('Skin regions','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',region.astype('f').ravel())
    attr=mesh.attributes.new('Shaved skin','FLOAT','POINT')
    chin=soft((-z-1.)/11.)*soft((-y-26.)/20.)*bell(x,0.,35.)
    shaved=np.maximum(shaved,.98*chin)
    shaved[skin_end:]=0.
    attr.data.foreach_set('value',shaved.astype('f'))


def regions(mesh,local,skin_end,clerk=False):
    """Where skin is oilier, more vascular or covered by fine down."""
    x,y,z=local.T*1000.
    a=np.abs(x)
    front=soft((-y-27.)/32.)
    bridge=bell(x,.5,13.9)*bell(z,88.,27.)
    tip=bell(x,-.7,16.2)*bell(z,65.,11.7)
    brow=bell(x,1.6,34.)*bell(z,139.,15.)
    if clerk:
        brow*=.73+.29*bell(x,-3.4,12.)-.23*bell(x,24.3,13.)*bell(z,143.1,8.44)
        brow*=1.+.12*np.sin(x*.221+z*.14)*np.sin(z*.34)
    cheek=bell(a,39.5,19.3)*bell(z,78.2-.19*(a-32.),15.1)
    orbit=bell(a,29.,17.)*bell(z,108.,12.7)
    oil=.454*bridge+.368*tip+.67*brow+.61*cheek
    oil*=1.-.34*bell(x,29.,17.)*bell(z,94.,7.7)
    flush=.65*cheek+.59*orbit+.52*brow+.28*bridge+.19*tip
    down=bell(a,53.,20.7)*bell(z,48.,31.7)+.45*bell(a,42.,13.)*bell(z,121.,14.)
    data=np.minimum(1.,np.stack((oil,flush,down),axis=1)*front[:,None])
    data[skin_end:]=0.
    attr=mesh.attributes.new('Facial regions','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',data.astype('f').ravel())
    if clerk:
        # The cheek and the forehead retain film in the pores while the
        # exposed surface is drier. Do not matt the tear line or lip.
        temple=bell(a,44.,24.)*bell(z,131.,29.)
        malar=bell(a,39.,27.)*bell(z,66.,27.)
        brow=bell(x,3.8,48.)*bell(z,141.,19.)
        upper=bell(a,32.,18.)*bell(z,110.,5.6)
        lower=bell(a,32.,17.)*bell(z,91.,7.3)
        dry=.61*brow+.32*bridge+.34*tip+.51*cheek+.29*temple+.44*upper+.38*lower
        mottling=.48*malar+.32*temple+.31*brow+.26*bridge+.21*tip+.21*lower
        texture=.74*malar+.29*lower+.22*upper+.63*brow+.49*tip+.35*bridge+.39*temple
        data=np.minimum(1.,np.stack((dry,mottling,texture),axis=1)*front[:,None])
        data[skin_end:]=0.
        attr=mesh.attributes.new('Exposed skin','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',data.astype('f').ravel())
        # A crease below the eye curves up around the outer corner.
        # Measure it in the skin's rest frame, independently of which
        # direction the head faces in the street.
        arc=.011*(a-29.6)**2-.23*np.sin(x*.686)+.048*(a-27.)*np.sign(x)
        lines=bell(a,34.2,15.2)*bell(z,94.6+arc,5.5)
        lines+=.37*bell(a,48.,8.7)*bell(z,102.9,8.6)
        lines*=soft((99.8-z)/1.72)+soft((a-43.)/5.7)*soft((z-98.08)/1.72)
        pigment=.9*cheek+.37*temple+.45*malar+.49*brow+.54*bridge+.35*tip
        data=np.stack((lines*front,pigment*front,arc),axis=1)
        data[:,:2]=np.clip(data[:,:2],0.,1.)
        data[skin_end:]=0.
        attr=mesh.attributes.new('Lower lid and cheek','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',data.astype('f').ravel())


def surfacing(mat,lead=False,clerk=False):
    nt=mat.node_tree
    shader=nt.nodes.get('Principled BSDF')
    link=nt.links.new
    def node(kind,x,y,label):
        n=nt.nodes.new('ShaderNode'+kind)
        n.location=x,y
        n.label=label
        return n
    def attr(name,x,y):
        n=node('Attribute',x,y,name)
        n.attribute_name=name
        return n.outputs['Vector']
    def blend(a,b,weight,x,y,label):
        n=node('MixRGB',x,y,label)
        n.blend_type='MULTIPLY'
        n.inputs[0].default_value=weight
        link(a,n.inputs[1])
        link(b,n.inputs[2])
        return n.outputs[0]
    rest=attr('Skin rest',-1470,-825)
    base=shader.inputs['Base Color']
    masks=node('SeparateXYZ',-1370,-1720,'Mobile lid, vermilion and tear line')
    link(attr('Lid lip moisture',-1570,-1720),masks.inputs[0])
    mobile,lips,wet=masks.outputs
    skin=node('SeparateXYZ',-1760,-2520,'Ear, cheek and fine texture')
    link(attr('Skin regions',-1970,-2520),skin.inputs[0])
    ear,cheek,pores=skin.outputs
    auricle=node('MixRGB',-1200,-210,'Ear cartilage')
    link(ear,auricle.inputs[0])
    link(base.links[0].from_socket,auricle.inputs[1])
    auricle.inputs[2].default_value=(.435,.187,.088,1.)
    pad=node('MixRGB',-980,-240,'Cheeks and shaved lip')
    link(cheek,pad.inputs[0])
    link(auricle.outputs[0],pad.inputs[1])
    pad.inputs[2].default_value=(.48,.206,.095,1.)
    eyelid=node('MixRGB',-1080,-548,'Folded lid pigment')
    link(mobile,eyelid.inputs[0])
    link(pad.outputs[0],eyelid.inputs[1])
    eyelid.inputs[2].default_value=(.314,.128,.058,1.)
    tone=blend(eyelid.outputs[0],attr('Skin complexion',-1090,-795),
               1.,-850,-565,'Warm cheeks and eyelid line')
    for i,(scale,amount) in enumerate(((95.,.215),(442.,.42))):
        y=-880-i*370
        noise=node('TexNoise',-1150,y,'Skin variation')
        noise.inputs['Scale'].default_value=scale
        noise.inputs['Detail'].default_value=3.
        link(rest,noise.inputs['Vector'])
        ramp=node('ValToRGB',-893,y,'Irregular pigmentation')
        lo,hi=ramp.color_ramp.elements
        lo.position,hi.position=.256,.697
        lo.color=(.69,.652,.63,1.)
        hi.color=(1.16,1.12,1.1,1.)
        link(noise.outputs['Fac'],ramp.inputs[0])
        mixed=blend(tone,ramp.outputs['Color'],amount,-516+i*212,y,'Pore contrast')
        mod=node('MapRange',-730+i*206,y-164,'Regional pigment variation')
        mod.inputs['To Min'].default_value=amount
        mod.inputs['To Max'].default_value=.35*amount
        link(pores,mod.inputs[0])
        link(mod.outputs[0],mixed.node.inputs[0])
        tone=mixed
    # Small depressions lie in the undeformed skin coordinates. On the
    # vermilion they give way to fine longitudinal furrows.
    pore=node('TexVoronoi',-1060,-1660,'Pore field')
    pore.inputs['Scale'].default_value=1705.
    link(rest,pore.inputs['Vector'])
    edge=node('ValToRGB',-850,-1650,'Pore depth')
    low,high=edge.color_ramp.elements
    low.position,high.position=.078,.337
    low.color,high.color=(.36,.36,.36,1.),(1.,1.,1.,1.)
    edge.color_ramp.interpolation='EASE'
    link(pore.outputs['Distance'],edge.inputs[0])
    stretch=node('VectorMath',-1210,-1990,'Along the lip')
    stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(865.,130.,172.)
    link(rest,stretch.inputs[0])
    lines=node('TexNoise',-958,-1990,'Lip furrows')
    lines.inputs['Scale'].default_value=1.
    lines.inputs['Detail'].default_value=2.6
    lines.inputs['Distortion'].default_value=.28
    link(stretch.outputs[0],lines.inputs[0])
    micro=node('MixRGB',-586,-1740,'Pores and furrows')
    link(lips,micro.inputs[0])
    link(edge.outputs[0],micro.inputs[1])
    lip_lines=node('ValToRGB',-801,-2030,'Fine lip lines')
    low,high=lip_lines.color_ramp.elements
    low.position,high.position=.32,.51
    low.color=(.136,.136,.136,1.)
    high.color=(.89,.89,.89,1.)
    link(lines.outputs['Fac'],lip_lines.inputs[0])
    link(lip_lines.outputs[0],micro.inputs[2])
    # Fine creases run along the eyelid. Their rest position follows the
    # opened fold, so they contract naturally when the eye opens again.
    arc=node('VectorMath',-2190,-1190,'Along the eyelid')
    arc.operation='MULTIPLY'
    arc.inputs[1].default_value=(142.,237.,980.)
    link(rest,arc.inputs[0])
    crease=node('TexNoise',-1980,-1190,'Eyelid creases')
    crease.inputs['Scale'].default_value=1.
    crease.inputs['Detail'].default_value=2.8
    crease.inputs['Distortion'].default_value=.24
    link(arc.outputs[0],crease.inputs['Vector'])
    fold=node('ValToRGB',-1770,-1190,'Thinner skin')
    lo,hi=fold.color_ramp.elements
    lo.position,hi.position=.331,.61
    lo.color=(.34,.25,.21,1.)
    hi.color=(1.18,1.13,1.08,1.)
    link(crease.outputs[0],fold.inputs[0])
    lid=node('MixRGB',-483,-1430,'Detail on the folded lid')
    link(mobile,lid.inputs[0])
    link(micro.outputs[0],lid.inputs[1])
    link(fold.outputs[0],lid.inputs[2])
    link(blend(tone,lid.outputs[0],.163,-255,-1650,'Fine pigmentation'),base)
    bump=node('Bump',-305,-1910,'Skin grain')
    normal=shader.inputs['Normal']
    bump.inputs['Distance'].default_value=.000055
    amount=node('MapRange',-830,-2360,'Finer skin on the eyelid')
    amount.inputs['To Min'].default_value=.394
    amount.inputs['To Max'].default_value=.218
    link(mobile,amount.inputs[0])
    scale=node('MapRange',-1160,-2370,'Cheek and forehead relief')
    scale.inputs['To Min'].default_value=1.
    scale.inputs['To Max'].default_value=.51
    link(pores,scale.inputs[0])
    relief=node('Math',-582,-2373,'Pore relief')
    relief.operation='MULTIPLY'
    link(amount.outputs[0],relief.inputs[0])
    link(scale.outputs[0],relief.inputs[1])
    link(relief.outputs[0],bump.inputs['Strength'])
    link(normal.links[0].from_socket,bump.inputs['Normal'])
    link(lid.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],normal)
    rough=shader.inputs['Roughness']
    shaved=node('Attribute',-1180,-2810,'Stubble')
    shaved.attribute_name='Shaved skin'
    matteness=node('MixRGB',-738,-2650,'Scattering at the hair roots')
    link(shaved.outputs['Fac'],matteness.inputs[0])
    link(rough.links[0].from_socket,matteness.inputs[1])
    matteness.inputs[2].default_value=(.637,.637,.637,1.)
    gloss=node('MixRGB',-354,-2150,'Moisture on the lower lid')
    link(wet,gloss.inputs[0])
    link(matteness.outputs[0],gloss.inputs[1])
    gloss.inputs[2].default_value=(.079,.079,.079,1.)
    link(gloss.outputs[0],rough)
    link(wet,shader.inputs['Coat Weight'])
    shader.inputs['Coat IOR'].default_value=1.336
    coating=node('MapRange',-610,-2250,'Lip moisture and tear film')
    coating.inputs['To Min'].default_value=.224
    coating.inputs['To Max'].default_value=.065
    link(wet,coating.inputs[0])
    link(coating.outputs[0],shader.inputs['Coat Roughness'])
    glint=node('MapRange',-462,-2800,'Interrupted reflection on shaved skin')
    glint.inputs['To Min'].default_value=.191
    glint.inputs['To Max'].default_value=.101
    link(shaved.outputs['Fac'],glint.inputs[0])
    link(glint.outputs[0],shader.inputs['Specular IOR Level'])
    scatter=node('MapRange',-337,-2465,'Lip and alar scattering')
    skin=node('Attribute',-650,-2480,'Vascular skin')
    skin.attribute_name='Translucent skin'
    scatter.inputs['To Min'].default_value=.196
    scatter.inputs['To Max'].default_value=.58
    link(skin.outputs['Fac'],scatter.inputs[0])
    link(scatter.outputs[0],shader.inputs['Subsurface Weight'])
    shader.inputs['Subsurface Radius'].default_value=(1.,.412,.206)
    shader.inputs['Subsurface Scale'].default_value=.00261
    if not lead:
        return
    # T-zone and upper cheek highlights break up at two physical scales.
    # Keep the pore pattern in head space as the brow and cheek stretch.
    fields=node('SeparateXYZ',-2380,-3330,'Nose, cheek and temples')
    link(attr('Facial regions',-2630,-3330),fields.inputs[0])
    oil,colour,down=fields.outputs
    def noise(label,x,y,frequency):
        n=node('TexNoise',x,y,label)
        n.inputs['Scale'].default_value=frequency
        n.inputs['Detail'].default_value=2.75
        n.inputs['Roughness'].default_value=.61
        n.inputs['Distortion'].default_value=.136
        link(rest,n.inputs['Vector'])
        return n.outputs['Fac']
    def multiply(x,y,label,a,b):
        n=node('Math',x,y,label)
        n.operation='MULTIPLY'
        link(a,n.inputs[0])
        if isinstance(b,float):
            n.inputs[1].default_value=b
        else:
            link(b,n.inputs[1])
        return n.outputs[0]
    fine=noise('Fine surface film',-2180,-3650,1043.)
    coarse=noise('Oil distribution',-2180,-3250,162.)
    mixture=node('MixRGB',-1964,-3550,'Film in the skin creases')
    mixture.inputs[0].default_value=.66
    link(coarse,mixture.inputs[1])
    link(fine,mixture.inputs[2])
    amount=node('MapRange',-1725,-3620,'Irregular highlights')
    amount.interpolation_type='SMOOTHERSTEP'
    amount.inputs['From Min'].default_value=.323
    amount.inputs['From Max'].default_value=.657
    amount.inputs['To Min'].default_value=.116
    amount.inputs['To Max'].default_value=.97
    link(mixture.outputs[0],amount.inputs[0])
    film=multiply(-1485,-3660,'Oil and sweat',oil,amount.outputs[0])
    for i,(socket,value) in enumerate((('Roughness',.238),('Specular IOR Level',.512))):
        layer=node('MixRGB',-1200+i*256,-3480-217*i,'Oil on '+socket)
        field=shader.inputs[socket]
        link(film,layer.inputs[0])
        link(field.links[0].from_socket,layer.inputs[1])
        layer.inputs[2].default_value=(value,value,value,1.)
        link(layer.outputs[0],field)
    link(multiply(-1050,-3940,'Very fine down',down,.077),shader.inputs['Sheen Weight'])
    pigment=noise('Uneven capillaries',-2080,-4130,78.)
    ramp=node('ValToRGB',-1830,-4160,'Skin undertones')
    lo,hi=ramp.color_ramp.elements
    lo.position,hi.position=.274,.75
    lo.color=(.856,.977,1.04,1.)
    hi.color=(1.047,1.071,1.104,1.)
    link(pigment,ramp.inputs[0])
    tint=blend(base.links[0].from_socket,ramp.outputs[0],.0,-1480,-4140,'Local skin tone')
    link(colour,tint.node.inputs[0])
    link(tint,base)
    if not clerk:
        return
    worn=node('SeparateXYZ',-2330,-4590,'Dryness, pigmentation and relief')
    link(attr('Exposed skin',-2530,-4590),worn.inputs[0])
    dry,mottling,texture=worn.outputs
    # Overlapping clusters in the resting skin break up the highlights
    # at millimetre scales. The motion of the lids and cheeks stretches
    # these patches together with the underlying photographic pigment.
    middle=noise('Skin grain clusters',-2090,-4520,233.)
    mottled=node('ValToRGB',-1760,-4620,'Pigment variation')
    lo,hi=mottled.color_ramp.elements
    lo.position,hi.position=.316,.684
    lo.color=(.925,.869,.844,1.)
    hi.color=(1.052,1.084,1.097,1.)
    link(middle,mottled.inputs[0])
    tone=blend(tint,mottled.outputs[0],.0,-1430,-4730,'Changes in pigmentation')
    link(mottling,tone.node.inputs[0])
    link(tone,base)
    # Correlate the patches of dry skin with the film thickness. The
    # natural oils in the T-zone break up the reflected daylight.
    patch=node('MapRange',-1720,-4410,'Unevenly dry areas')
    patch.inputs['From Min'].default_value=.30
    patch.inputs['From Max'].default_value=.70
    patch.inputs['To Min'].default_value=1.
    patch.inputs['To Max'].default_value=.21
    link(mixture.outputs[0],patch.inputs[0])
    response=multiply(-1270,-4510,'Dry skin and sebum',dry,patch.outputs[0])
    for j,(socket,value) in enumerate((('Roughness',.571),('Specular IOR Level',.169))):
        layer=node('MixRGB',-1060+j*295,-4750-263*j,'Dry surface '+socket)
        field=shader.inputs[socket]
        link(response,layer.inputs[0])
        link(field.links[0].from_socket,layer.inputs[1])
        layer.inputs[2].default_value=(value,value,value,1.)
        link(layer.outputs[0],field)
    relief=node('Bump',-1230,-5070,'Fine skin relief')
    relief.inputs['Distance'].default_value=.000155
    amount=multiply(-1500,-5000,'Irregular skin grain',texture,.49)
    link(amount,relief.inputs['Strength'])
    link(noise('Smaller clusters',-1890,-4900,529.),relief.inputs['Height'])
    link(normal.links[0].from_socket,relief.inputs['Normal'])
    link(relief.outputs[0],normal)
    # Pigment beneath the surface has a soft outline. Intersect a field
    # of cells with the skin rather than spreading dots on the atlas.
    masks=node('SeparateXYZ',-2380,-5440,'Lower lid and cheek')
    link(attr('Lower lid and cheek',-2580,-5440),masks.inputs[0])
    orbit,cheeks,arc=masks.outputs
    spots=node('TexVoronoi',-2170,-5640,'Sparse pigment')
    spots.inputs['Scale'].default_value=209.
    link(rest,spots.inputs['Vector'])
    border=node('MapRange',-1930,-5680,'Translucent edges')
    border.interpolation_type='SMOOTHERSTEP'
    border.inputs['From Min'].default_value=.022
    border.inputs['From Max'].default_value=.23
    border.inputs['To Min'].default_value=.96
    border.inputs['To Max'].default_value=.0
    link(spots.outputs['Distance'],border.inputs[0])
    depth=node('MapRange',-1910,-5900,'Pigment depth')
    depth.inputs['From Min'].default_value=.268
    depth.inputs['From Max'].default_value=.825
    link(spots.outputs['Color'],depth.inputs[0])
    edge=multiply(-1640,-5720,'Faded edges',border.outputs[0],depth.outputs[0])
    pigment=node('MixRGB',-1180,-5680,'Sun-exposed skin')
    pigment.blend_type='MULTIPLY'
    link(multiply(-1430,-5720,'Cheek and forehead',edge,cheeks),pigment.inputs[0])
    link(base.links[0].from_socket,pigment.inputs[1])
    pigment.inputs[2].default_value=(.57,.451,.412,1.)
    link(pigment.outputs[0],base)
    # Uneven short lines bend around the eye. Let them indent the skin
    # and break up the reflected sky without drawing an outline.
    offset=node('CombineXYZ',-2220,-6240,'Lower lid arc')
    link(multiply(-2480,-6270,'Millimetres',arc,.001),offset.inputs['Z'])
    plane=node('VectorMath',-2010,-6290,'Follow the lower lid')
    plane.operation='SUBTRACT'
    link(rest,plane.inputs[0])
    link(offset.outputs[0],plane.inputs[1])
    stretch=node('VectorMath',-1810,-6290,'Horizontal creases')
    stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(179.,225.,751.)
    link(plane.outputs[0],stretch.inputs[0])
    grain=node('TexNoise',-1620,-6290,'Fine lid folds')
    grain.inputs['Scale'].default_value=1.
    grain.inputs['Detail'].default_value=2.15
    grain.inputs['Roughness'].default_value=.50
    grain.inputs['Distortion'].default_value=.31
    link(stretch.outputs[0],grain.inputs['Vector'])
    fold=node('MapRange',-1390,-6290,'Shallow furrows')
    fold.interpolation_type='SMOOTHERSTEP'
    fold.inputs['From Min'].default_value=.286
    fold.inputs['From Max'].default_value=.527
    link(grain.outputs[0],fold.inputs[0])
    bump=node('Bump',-1120,-6210,'Lower eyelid')
    bump.inputs['Distance'].default_value=.000108
    link(multiply(-1360,-6070,'Orbital skin',orbit,.513),bump.inputs['Strength'])
    link(fold.outputs[0],bump.inputs['Height'])
    link(normal.links[0].from_socket,bump.inputs['Normal'])
    link(bump.outputs[0],normal)
    # Short irregular ridges interrupt the sheen. Both the diffuse
    # surface and the thin coat reflect the shape of the rolled lip.
    flow=node('VectorMath',-2300,-6820,'Along the rolled lip')
    flow.operation='MULTIPLY'
    flow.inputs[1].default_value=(526.,205.,143.)
    link(attr('Lip surface',-2560,-6820),flow.inputs[0])
    grain=node('TexNoise',-2070,-6820,'Vermilion furrows')
    grain.inputs['Scale'].default_value=1.
    grain.inputs['Detail'].default_value=2.32
    grain.inputs['Roughness'].default_value=.48
    grain.inputs['Distortion'].default_value=.21
    link(flow.outputs[0],grain.inputs['Vector'])
    fold=node('MapRange',-1800,-6820,'Fissures and ridges')
    fold.interpolation_type='SMOOTHERSTEP'
    fold.inputs['From Min'].default_value=.327
    fold.inputs['From Max'].default_value=.55
    link(grain.outputs['Fac'],fold.inputs[0])
    ridges=node('MixRGB',-1550,-6830,'Interrupted lip creases')
    ridges.inputs[0].default_value=.265
    link(fold.outputs[0],ridges.inputs[1])
    link(fine,ridges.inputs[2])
    relief=multiply(-1510,-6610,'Vermilion relief',lips,.42)
    for j,socket in enumerate(('Normal','Coat Normal')):
        bump=node('Bump',-1280,-6590-j*270,'Lip relief on '+socket)
        bump.inputs['Distance'].default_value=.000132
        link(relief,bump.inputs['Strength'])
        link(ridges.outputs[0],bump.inputs['Height'])
        field=shader.inputs[socket]
        if field.is_linked:
            link(field.links[0].from_socket,bump.inputs['Normal'])
        link(bump.outputs[0],field)
    # Pigment varies more slowly than the film on the ridges.
    tint=node('ValToRGB',-1740,-7130,'Mottled lip pigment')
    lo,hi=tint.color_ramp.elements
    lo.position,hi.position=.30,.69
    lo.color=(.833,.787,.773,1.)
    hi.color=(1.131,1.162,1.187,1.)
    link(middle,tint.inputs[0])
    tone=blend(base.links[0].from_socket,tint.outputs[0],0.,-1370,-7120,'Pigment in the lip')
    link(lips,tone.node.inputs[0])
    shade=node('MapRange',-1140,-7040,'Colour under the lip ridges')
    shade.inputs['To Min'].default_value=.796
    shade.inputs['To Max'].default_value=1.051
    link(ridges.outputs[0],shade.inputs[0])
    tone=blend(tone,shade.outputs[0],0.,-903,-7120,'Tone between the ridges')
    link(lips,tone.node.inputs[0])
    link(tone,base)
    variation=node('MapRange',-1840,-7390,'Film on exposed ridges')
    variation.inputs['To Min'].default_value=1.23
    variation.inputs['To Max'].default_value=.969
    link(ridges.outputs[0],variation.inputs[0])
    layer=blend(rough.links[0].from_socket,variation.outputs[0],0.,-1390,-7390,'Lip roughness')
    link(lips,layer.node.inputs[0])
    link(layer,rough)
