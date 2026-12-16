"""Three-strand ropework, fair leads and cast blocks shared by the port.

Use the host's triangles. Nothing needs a rig, a cache or a live curve
in the delivered file. The rope follows a parallel-transported frame.
"""
from math import sin, cos, tau, pi, ceil, dist, atan2, acos, sqrt, tan


def smooth(points,interval):
    """Cubic Hermite through unevenly spaced control points."""
    result=[points[0]]
    for i,(p,q) in enumerate(zip(points,points[1:])):
        before=points[max(0,i-1)]
        after=points[min(len(points)-1,i+2)]
        span=dist(p,q)
        a=span/(dist(before,p)+span)
        b=span/(dist(q,after)+span)
        n=max(2,ceil(span/interval))
        for j in range(1,n+1):
            u=j/n
            result.append(tuple(x+(y-x)*u*u*(3.-2.*u)+u*(1.-u)*
                                (a*(1.-u)*(y-s)-b*u*(t-x))
                                for x,y,s,t in zip(p,q,before,after)))
    return result


# The packed mesh keeps the same winding as the procedural rings.
# The material pass unwraps the lay along the rope, including each eye.
FIBRES=(('8e7455','7a6346','8b7051'),('836b4d','725e44','7f684b'))
FACETS=18



def _cut_end(g,edge,origin,lead,deck):
    """Unequal torn strands, flush with the outside row of the rope."""
    from random import Random
    rng=Random(71793+round(37*origin[0]))
    axis,up,tangent=g.axes(origin,lead)
    count=4*len(edge)
    shades=('907556','806547','846f50')
    def face_tone(k,v):
        d=k*3/count
        val=bytes.fromhex(shades[round(d)%3])
        tooth=.91+.09*cos(d*tau)
        tone=(.665+.335*min(1.,v*3))*tooth*rng.uniform(.947,1.059)
        rgb=tuple(round(c*tone) for c in val)
        # The UV pass identifies the rope skin by these exact colours.
        if bytes(rgb).hex() in FIBRES[0]+FIBRES[1]:rgb=(*rgb[:2],rgb[2]+1)
        return rgb
    # The outer row retains every existing corner. Four samples per
    # side inside it permit short irregular fibres without T junctions.
    prev=edge
    root=g.add(origin,g.mul(tangent,.0027))
    fray=[]
    for layer in range(14,0,-1):
        row=[]
        for k in range(count):
            t=layer/15.+rng.uniform(-.014,.014)
            j=(k+rng.uniform(-.12,.12))/4.
            a=int(j//1)
            u=j-a
            p=g.add(g.mul(edge[a],1.-u),g.mul(edge[(a+1)%len(edge)],u))
            theta=tau*j/len(edge)
            lobe=.69+.33*cos(3*theta-.108)+.127*cos(theta+.236)
            height=(.0119*lobe-.0034)*sin(t*pi)**.69+rng.uniform(-.0018,.0018)
            q=g.add(g.add(g.mul(p,t),g.mul(root,1.-t)),g.mul(tangent,-height))
            q=(*q[:2],max(q[2],deck(q[0])+.00025))
            row.append(q)
            if q[2]>deck(q[0])+.006 and rng.random()<.073:fray.append(q)
        if layer==14:
            for k in range(len(edge)):
                for a in range(4*k,4*k+4):
                    g.tri(edge[k],row[a],row[(a+1)%count],face_tone(a,t),'straw')
                j=(k+1)%len(edge)
                g.tri(edge[k],row[4*j],edge[j],face_tone(4*j,t),'straw')
        else:
            for k in range(count):
                g.quad(prev[k],prev[k-1],row[k-1],row[k],face_tone(k,t),'straw')
        prev=row
    for k in range(count):g.tri(prev[k],prev[k-1],root,face_tone(k,.0),'straw')
    for q in fray:
        spread=g.add(g.mul(axis,rng.uniform(-.004,.004)),g.mul(up,rng.uniform(-.003,.003)))
        end=g.add(g.add(q,spread),g.mul(tangent,-rng.uniform(.0016,.0074)))
        g.rod(g.add(q,g.mul(tangent,.0029)),end,rng.uniform(.00043,.00117),
              rng.choice(('765d42','836747','956e43','7e664b','89734f')),'straw',5,.00021)


def cord(g,points,radius,tones,pitch=.174,facets=12,closed=False,twisted=False,deck=None):
    """One continuous lay with the three helices modelled into the skin."""
    run=0.
    first=None
    prior=None
    if closed:
        length=sum(dist(p,q) for p,q in zip(points,points[1:]))
        pitch=length/max(1,round(length/pitch))
    for i,p in enumerate(points):
        if i:run+=dist(p,points[i-1])
        prev=points[i-1] if i else points[-2] if closed else p
        nxt=points[i+1] if i<len(points)-1 else points[1] if closed else p
        tangent=g.norm(g.sub(nxt,prev))
        if not i:
            across,up,_=g.axes(prev,nxt)
        else:
            up=g.norm(g.cross(tangent,across))
            across=g.norm(g.cross(up,tangent))
        phase=run*tau/pitch
        ring=[]
        for k in range(facets):
            # Large hawsers carry the mesh around with the strands so a
            # crest cannot jump across one facet from one row to the next.
            theta=tau*k/facets+(phase if twisted else 0.)
            t=3.*(theta-phase)
            if twisted:
                # A broad crown and a narrow groove at the strand seam.
                r=radius*(.993+.061*cos(t)-.009*cos(2*t))*(1.+.019*sin(13.*run+2*theta))
                # Tuck the end of the splice into the standing part.
                remaining=(len(points)-1-i)/11.
                if remaining<1.:r*=.197+.803*remaining*remaining*(3.-2.*remaining)
            else:
                r=radius*(1.+.12*cos(t)-.039*cos(t*2))*(1.+.031*sin(13.*run+2*theta))
            d=g.add(g.mul(across,r*cos(theta)),g.mul(up,r*sin(theta)))
            a,b,h=g.add(p,d)
            if deck and run<2.31:
                # Flatten the underside where the slack end bears on
                # the planking. Follow the actual longitudinal sheer.
                h=max(h,deck(a)+.00017)
            ring.append((a,b,h))
        if closed and i==len(points)-1:ring=first
        if i:
            for j in range(facets):
                if twisted:
                    m=(0,0,2,1,1,2)[j%6]
                else:
                    m=int(3*((j/facets-run/pitch)%1.))
                g.quad(prior[j-1],prior[j],ring[j],ring[j-1],tones[m],'straw')
        else:first=ring
        prior=ring
    if not closed:
        g.poly(prior,tones[-1],'straw')
        if deck:_cut_end(g,first,points[0],points[1],deck)
        else:g.poly(first[::-1],tones[0],'straw')


def fender(g,x,y,base,length,radius):
    """Rope sling over the rounded rail. Crossed plaits enclose the core."""
    hemp=('886a48','795b3b','826346')
    brown=('584635','594a39','604839')
    eye=base+length
    for side in (-1,1):
        u=x+side*.077
        deck=3.68 if x<-16 else 3.65
        g.box((u,y-.564,deck+.039),(.142,.209,.127),'454038','metal')
        g.rod((u,y-.642,deck+.158),(u,y-.486,deck+.158),.048,'726350','metal',12)
        # Replace a hard kink in the falling part with a fair turn over
        # the gutter bar, then a long, slightly skewed, loaded return.
        pins=((u,y-.593,deck+.146),(u+.01*side,y-.449,3.858),
              (u,y-.336,3.967),(u-.004,y-.224,3.996),
              (u,y-.142,3.973),(u,y-.089,3.902),(u,y-.061,3.77),
              (x+side*.059,y-.021,(3.77+eye)*.5),
              (x+side*.053,y+.014,eye+.036),(x+side*.014,y+.036,eye-.073))
        cord(g,smooth(pins,.012),.024,hemp,.186,15)
    def at(t,a,r):
        return (x+r*cos(a)+.014*sin(8*t),y+r*sin(a),base+t*length)
    def spread(t):
        return radius*(.253+.75*max(0.,sin(pi*t))**.519)+.004*cos(18*t+1.55)
    last=[]
    for i in range(45):
        t=i/44
        ring=[at(t,j*tau/28,spread(t)*.867) for j in range(28)]
        if i:
            for j in range(28):
                g.quad(last[j-1],last[j],ring[j],ring[j-1],'41372d','straw')
        else:g.poly(ring[::-1],'40372c','straw')
        last=ring
    g.poly(last,'594838','straw')
    # Each rope alternates over and under its neighbours in the other lay.
    for j in range(10):
        side=1 if j%2 else -1
        pts=[]
        for k in range(98):
            t=k/97
            theta=t*5.61+.033*sin(11*t+1.41)
            a=j*tau/10+side*theta
            crimp=.012*cos(theta*10.+.138*j)*side
            pts.append(at(t,a,spread(t)+crimp))
        tones=hemp if j in (0,3,6) else brown if j%2 else ('68523e','68533b','725b41')
        cord(g,pts,.0196,tones,.193,12)
    # Windings at the eyes, with a short tucked end beneath the top turns.
    for t in (.054,.081,.916,.946,.969):
        pts=[]
        for i in range(57):
            a=tau*i/56
            v=t+.005*sin(a+1.5*t)
            pts.append(at(v,a,spread(v)+.027))
        cord(g,pts,.0184,hemp if t>.092 else brown,.163,12,True)
    cord(g,smooth((at(.951,.68,spread(.951)+.034),at(.902,1.13,spread(.902)+.036),
                  at(.842,1.57,spread(.842)+.015)),.013),.0146,hemp,.129)


def gooseneck(g,p,q,shade,heavy=False):
    """Derrick heel, turning socket and dipped, tapered timber spar.

    The mast collar is common to both booms. The heel pin lies across
    each individual topping plane, through both cheeks of the swivel.
    """
    x,y,z=p
    side=1 if y>0 else -1
    span=dist(p,q)
    yaw=atan2(q[1]-y,q[0]-x)
    cast='403a34'
    rim='675b48'
    pin='8b795e'
    base=.153 if heavy else .144
    tip=.106 if heavy else .103
    # Crank from the double band, a foot below the heel. The vertical
    # spindle carries a yoke, allowing the spar to swing either way.
    g.rod((x,.157*side,z-.313),(x,y,z-.313),.097,cast,'metal',12)
    g.beam((x,.194*side,z-.449),(x,y,z-.326),.102,.062,rim,'metal')
    g.rod((x,y,z-.456),(x,y,z-.157),.121,cast,'metal',14)
    for drop,r in ((.448,.081),(.392,.139),(.188,.138)):
        g.rod((x,y,z-drop-.014),(x,y,z-drop+.016),r,rim,'metal',14)
    with g.at(p,yaw):
        g.rod((0.,-.138,-.149),(0.,.138,-.149),.073,'4a4136','metal',12)
        for sign in (-1,1):
            u=sign*.131
            g.beam((0,u,-.166),(0,u,.019),.057,.151,cast,'metal')
            for a,b,r,t,n in ((.097,.167,.106,cast,16),(.166,.187,.074,rim,12),(.185,.228,.049,pin,6)):
                g.rod((0,sign*a,0),(0,sign*b,0),r,t,'metal',n)
        g.rod((0,-.113,0),(0,.113,0),.088,'35302b','metal',16)
    def along(u):
        return tuple(a+(b-a)*u/span for a,b in zip(p,q))
    g.rod(along(.015),along(.278),.071,cast,'metal',12,base+.014)
    g.rod(along(.258),q,base,shade,'wood',18,tip)
    for a,d,r,t in ((.221,.176,base+.016,cast),(.378,.047,base+.027,rim),
                    (.728,.066,base+.008,cast),(span-.862,.078,tip+.019,cast),
                    (span-.334,.215,tip+.023,cast),(span-.187,.033,tip+.032,rim)):
        g.rod(along(a),along(a+d),r,t,'metal',16)



def round_tube(g,points,radius,shade,facets=10,material='metal'):
    """Sweep a continuous circular section, transporting the local normal."""
    across,_,_=g.axes(points[0],points[1])
    for i,p in enumerate(points):
        tangent=g.norm(g.sub(points[min(len(points)-1,i+1)],points[max(0,i-1)]))
        up=g.norm(g.cross(tangent,across))
        across=g.cross(up,tangent)
        r=radius(i) if callable(radius) else radius
        ring=[g.add(p,g.add(g.mul(across,r*c),g.mul(up,r*s))) for c,s in g.circle(facets)]
        if i:
            for j in range(facets):
                g.quad(last[j-1],last[j],ring[j],ring[j-1],shade,material)
        else:g.poly(ring[::-1],shade,material)
        last=ring
    g.poly(last,shade,material)


def sheave(g,p,r,turn=0.,double=False,hook=True,wrapped=True):
    """Cheek plates, two rim lips, grooved rim and a pin with keepers.

    Ropes run in the YZ plane. The optional second sheave takes another
    pair of falls. Their centres are 1.12 radii apart on the axle.
    """
    cast='4b443a'
    skin='685b48'
    with g.at(p,turn):
        width=1.072 if double else .549
        for k in ((-.56,.56) if double else (0.,)):
            g.rod(((k-.292)*r,0,0),((k+.292)*r,0,0),.739*r,'403934','metal',20)
            for side in (-1,1):
                g.rod(((k+side*.171)*r,0,0),((k+side*.286)*r,0,0),r,skin,'metal',22,.969*r)
                g.rod(((k+side*.284)*r,0,0),((k+side*.304)*r,0,0),.831*r,'38332c','metal',22)
            if wrapped:
                path=[(k*r,.833*r*cos(j*pi/16),-.833*r*sin(j*pi/16)) for j in range(17)]
                round_tube(g,path,.095*r,'332d27',6)
        g.rod((-width*r,0,0),(width*r,0,0),.225*r,'887453','metal',14)
        for side in (-1,1):
            u=side*(width-.159)*r
            g.rod((u-.052*r,0,0),(u+.052*r,0,0),.635*r,cast,'metal',18)
            if hook:
                g.beam((u,0,.32*r),(u,0,-1.34*r),.147*r,.753*r,cast,'metal')
            for d,h,size,tone,n in ((.03,.148,.342,'8b7656',14),(.145,.29,.205,'5f5141',6)):
                g.rod((u+side*d*r,0,0),(u+side*h*r,0,0),size*r,tone,'metal',n)
            for sign in (-1,1):
                g.rod((u,0,.517*r*sign),(u+side*.12*r,0,.517*r*sign),.078*r,'998066','metal',7)
        if hook:
            pin=1.199 if wrapped else 1.303
            g.rod((-width*r,0,-pin*r),(width*r,0,-pin*r),.23*r,'514637','metal',14)
            g.rod((0,0,-1.232*r),(0,0,-1.691*r),.253*r,'6a5946','metal',14,.317*r)
            # Forged taper breaks clear of the throat of the hook.
            path=((0.,-1.63),(-.083,-1.902),(-.427,-2.153),(-.595,-2.431),
                  (-.556,-2.726),(-.321,-2.977),(.063,-3.029),(.396,-2.879),
                  (.563,-2.607),(.532,-2.371),(.368,-2.189))
            path=smooth([(0.,u*r,w*r) for u,w in path],.147*r)
            def radius(i):return r*(.227-.164*(i/(len(path)-1))**3.2)
            round_tube(g,path,radius,'39352e',12)
            q=path[-1]
            g.ell(q,(.063*r,)*3,'403933','metal',10)


# Only the three inshore boats within a few metres of the wall get bow
# painters. They use the same heads as the quay model in port.py.
INSHORE=(1,3,4)
SAG=.172
QUAY_Y=-64.52
QUAY_Z=.317


def painter(g,L,H):
    """A slack bow line, one end round the stem, the other round a bollard."""
    tip=(L*.5-.018,.041,H+.426)
    x,y,z,c,s=g.T
    tx,ty,tz=g.transform(tip)
    px=6.25+12.5*round((tx-6.25)/12.5)
    py=QUAY_Y
    dx,dy=px-tx,py-ty
    reach=(dx*dx+dy*dy)**.5
    if not 2.<reach<8.:
        raise ValueError('An inshore painter is out of reach of its bollard')
    def local(a,b,d):return (c*(a-x)+s*(b-y),c*(b-y)-s*(a-x),d-z)
    end=local(px-.194*dx/reach,py-.194*dy/reach,QUAY_Z)
    # Bollard loops are in the launch mesh. The bake below keeps them fixed
    # to the quay during pitch and roll without adding a scene object.
    def ring(a):return local(px+.193*cos(a),py+.193*sin(a),QUAY_Z)
    for j in range(42):
        g.rod(ring(j*tau/42),ring((j+1)*tau/42),.023,'866a47','plain',7)
    g.rod((tip[0],0,H+.221),(tip[0],0,H+.479),.048,'56402f','wood',12)
    g.rod((tip[0],0,H+.474),(tip[0],0,H+.527),.075,'79604b','wood',12)
    for j in range(18):
        def stem_eye(a):return (tip[0]+.056*cos(a),.056*sin(a),tip[2]-.029*j/18)
        g.rod(stem_eye(j*tau/18),stem_eye((j+1)*tau/18),.019,'99734e','straw',8)
    # Tag the line as plain until the packed assembly assigns its cordage
    # finish. The material boundary identifies just the movable rope.
    axis=g.norm((tip[1]-end[1],end[0]-tip[0],0.))
    n=round(44*reach)
    for k in range(n+1):
        t=k/n
        a,b,d=(u+(v-u)*t for u,v in zip(tip,end))
        centre=(a,b,d-SAG*4*t*(1.-t))
        tangent=g.norm((end[0]-tip[0],end[1]-tip[1],end[2]-tip[2]-4*SAG*(1.-2*t)))
        up=g.cross(tangent,axis)
        row=[]
        for j in range(12):
            theta=tau*j/12
            r=.022+.0028*cos(3*theta-reach*t*79.)
            row.append(g.add(centre,g.add(g.mul(axis,r*cos(theta)),g.mul(up,r*sin(theta)))))
        if k:
            for j in range(12):
                g.quad(last[j-1],last[j],row[j],row[j-1],'8f724e','plain')
        last=row


def painter_bake(obj):
    """Compensate the launch's rigid transform at the fixed shore end.

    The six relative keys are three translations, two small-angle rotational
    terms and a change of sag. The latter approximates constant line length
    to second order for the shallow parabola. All are baked at build time.
    """
    import numpy as np
    from mathutils import Vector
    mesh=obj.data
    idx=mesh.materials.find('00  Plain')
    if idx<0:raise ValueError('Bow painter not found')
    mats=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',mats)
    ids=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',ids)
    verts=np.unique(ids.reshape(-1,3)[mats==idx])
    coords=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',coords.ravel())
    # A longer bounding box must not move the original pitch pivot.
    hull=np.delete(coords,verts,axis=0)
    origin=(hull.max(axis=0)+hull.min(axis=0))*.5
    origin[2]=0.
    coords-=origin
    mesh.vertices.foreach_set('co',coords.ravel())
    mesh.update()
    obj.location+=Vector(origin)
    rest=obj.location.copy()
    world=coords[verts].astype(float)+np.asarray(rest)
    y0=world[:,1].min()+.051
    weights=np.clip((world[:,1]-y0)/(QUAY_Y-.239-y0),0.,1.)
    fixed=world[weights==1]
    bow=world[weights==0].mean(axis=0)
    head=np.array((6.25+12.5*round((fixed[:,0].mean()-6.25)/12.5),QUAY_Y,QUAY_Z))
    assert len(fixed)>100 and np.isfinite(bow).all()
    obj['painter_eye']=head
    obj['painter_root']=bow
    obj.shape_key_add(name='Basis',from_mix=False)
    keys=mesh.shape_keys
    keys.name='艏纜・靠岸端補償'
    keys.use_relative=True
    def channel(name,move):
        key=obj.shape_key_add(name=name,from_mix=False)
        key.slider_min=-1.
        key.slider_max=1.
        dst=coords.copy()
        dst[verts]+=move*weights[:,None]
        key.data.foreach_set('co',dst.ravel())
        return key
    axes=np.eye(3)
    shifts=[channel('岸繫・'+label,vector) for label,vector in zip('XYZ',axes)]
    bends=[channel('轉角・'+label,np.cross(world-head,vector)) for label,vector in zip('XY',axes)]
    sag=channel('鬆弛',-4.*(1.-weights[:,None])*axes[2])
    def save(frame):
        orientation=np.asarray(obj.rotation_euler.to_matrix())
        delta=head-np.asarray(rest)
        correction=orientation.T@(head-np.asarray(obj.location))-delta
        z=(orientation@(bow-np.asarray(rest)))[2]+obj.location.z
        amount=max(.002,SAG*SAG+.1875*((head[2]-bow[2])**2-(head[2]-z)**2))**.5
        for key,value in zip(shifts+bends+[sag],(*correction,*obj.rotation_euler[:2],amount-SAG)):
            key.value=value
            key.keyframe_insert('value',frame=frame)
    return save


def fairlead(g,p,source,target,paired=False):
    """Two cheeks and a horizontal roller. Keep the throat entirely open."""
    a=g.norm((p[0]-source[0],p[1]-source[1],0.))
    b=g.norm((target[0]-p[0],target[1]-p[1],0.))
    turn=atan2(a[1]+b[1],a[0]+b[0])
    width=.318 if paired else .234
    rim=.061 if paired else .073
    height=.251 if paired else .277
    with g.at(p,turn):
        g.box((0,0,-height),(.163,2*width+.156,.082),'5a5143','metal')
        for side in (-1,1):
            y=width*side
            g.box((0,y,-height+.077),(.302,.137,.149),'49433a','metal')
            g.rod((0,y,-height+.142),(0,y,.141),rim,'655a49','metal',16)
            g.rod((0,y,.126),(0,y,.154),rim+.026,'483e35','metal',16)
            g.rod((0,y,.153),(0,y,.168),rim*.56,'967952','metal',8)
            for sign in (-1,1):
                g.rod((.107*sign,y,-height+.142),(.107*sign,y,-height+.165),.021,
                      '7a634d','metal',6)
                g.beam((.124*sign,y,-height+.057),(.022*sign,y,-height+.177),.024,.042,
                       '60513f','metal')
        z=-.113 if paired else -.142
        r=.069 if paired else .079
        g.rod((0,-width,z),(0,width,z),r,'776652','metal',18)
        for side in (-1,1):
            g.rod((0,side*(width-.104),z),(0,side*(width-.079),z),r+.017,'514a42','metal',14)
    return cos(turn),sin(turn)


def roller_height(p,q,load,forward,paired):
    """Follow the crown of a roller then leave on a tangent.

    Horizontal progress is measured perpendicular to the drum axis.
    The radius to the line centre includes the thickness of the hawser.
    Join to a parabolic catenary with the same slope at the tangency.
    """
    distance=abs(sum((q[i]-p[i])*forward[i] for i in (0,1)))
    radius=.113 if paired else .142
    if distance<=radius:raise ValueError('insufficient fairlead clearance')
    lo,hi=0.,pi*.5
    for _ in range(25):
        a=(lo+hi)*.5
        dx=radius*sin(a)
        z=p[2]-radius+radius*cos(a)
        if (distance-dx)*tan(a)<z-q[2]+4*load:lo=a
        else:hi=a
    def height(t):
        u=t*distance
        if u<=dx:return p[2]-radius+sqrt(max(0.,radius*radius-u*u))
        s=(u-dx)/(distance-dx)
        return z+(q[2]-z)*s-4*load*s*(1.-s)
    return height


def bitt_eye(base,pass_at,side,centre):
    """One eye around each of the two bitts. Lead each spring tangentially."""
    x,y,z=base
    h=z+(.263 if centre else .32)+.029*side
    radius=(.199-.002*side) if centre else .219
    dx,dy=pass_at[0]-x,pass_at[1]-y
    angle=atan2(dy,dx)+side*acos(radius/sqrt(dx*dx+dy*dy))
    points=[]
    for j in range(71):
        a=angle-side*tau*(j/70.-1.)
        points.append((x+radius*cos(a),y+radius*sin(a),h))
    return points


def _flange(g,x,y):
    """Rounded cast corners on the sole plate and its upper lip."""
    def outline(a,b,r,z):
        for i in range(4):
            cx=x+(a-r)*(1 if i in (0,3) else -1)
            cy=y+(b-r)*(1 if i<2 else -1)
            for j in range(4):
                q=(i+j/3.)*pi*.5
                yield (cx+r*cos(q),cy+r*sin(q),z)
    previous=None
    for a,b,r,z,t in ((.355,.321,.071,-.009,None),(.355,.321,.071,.076,'433a31'),
            (.346,.312,.064,.092,'524a3f'),(.336,.304,.061,.096,'6a5f4f'),
            (.336,.304,.061,.117,'494035'),(.327,.295,.057,.126,'695a4a')):
        ring=list(outline(a,b,r,z))
        if previous:
            for i,p in enumerate(ring):
                g.quad(previous[i-1],previous[i],p,ring[i-1],t,'metal')
        else:g.poly(ring[::-1],'433a31','metal')
        previous=ring
    g.poly(previous,'524739','metal')


def bollard(g,x):
    """Tapered cast post, rounded upper shoulder and greased base flange."""
    y=.48
    _flange(g,x,y)
    profile=((.213,.12),(.223,.134),(.223,.16),(.189,.168),(.177,.19),(.193,.327),
             (.199,.383),(.204,.412),(.234,.426),(.264,.441),(.265,.498),
             (.255,.516),(.224,.524))
    for k,((a,u),(b,v)) in enumerate(zip(profile,profile[1:])):
        tint=('403b35','544537','584d42','473e32','4b4138','413b33','51443a','584738',
              '473c30','37312c','534637','5f5243','463e36')[k]
        for j in range(24):
            def pt(r,z,i):
                return (x+r*cos(tau*i/24),y+r*sin(tau*i/24),z)
            g.quad(pt(a,u,j),pt(a,u,j+1),pt(b,v,j+1),pt(b,v,j),tint,'metal')
    for j in range(24):
        g.tri(pt(.224,.524,j),pt(.224,.524,j+1),(x,y,.528),'4c4238','metal')
    for i in (-1,1):
        for j in (-1,1):
            u,w=x+i*.262,y+j*.217
            g.rod((u,w,.122),(u,w,.136),.046,'332e26','metal',10)
            g.rod((u,w,.135),(u,w,.172),.033,'655643','metal',6)
            g.rod((u,w,.17),(u,w,.182),.019,'816853','metal',8)


def spliced_eye(g,p,target,sag,radius,side,forward,incoming,deck=None):
    """The line turns round the outside of a bollard and is seized back.

    A small overlap of the fibre envelope with the post represents
    compression. Two spring lines occupy different levels on the post.
    """
    x,y,z=target
    run=((p[0]-x)**2+(p[1]-y)**2)**.5
    ux,uy=(x-p[0])/run,(y-p[1])/run
    def local(a,b,h):
        return (x+ux*a-uy*b*side,y+uy*a+ux*b*side,h)
    large=radius>.05
    if not large:
        # A short spring otherwise runs into the underside of the cap.
        # Flatten its approach to the neck while retaining the lower bight.
        sag=max(sag,(p[2]-z-.041*run)*.25)
    path=roller_height(p,target,sag,forward,not large)
    def curve(t):
        # Give the lower spring extra slack after leaving the roller.
        # Ease it back in ahead of the splice for the shore bollard.
        v=max(0.,min(1.,(t*run-.117)/(run-.25)))
        return path(t)-(1.427*(v*(1.-v))**2 if side<0 and not large else 0.)
    spacing=(.193 if z>1.926 else .181)+radius-.006
    lead=.579 if large else .431
    knots=max(18,round((run-lead)/(radius*.534)))
    # The pull opens into the eye over the final half metre.
    t=1.-lead/run
    points=[local(run*(t*k/knots-1.),0.,curve(t*k/knots)) for k in range(knots+1)]
    upper=curve(t)
    for k in range(1,10):
        v=k/9
        points.append(local(-lead*(1.-.73*v),spacing*sin(v*pi*.33),upper+(z-upper)*v))
    for k in range(1,31):
        a=pi*(.666-1.332*k/30)
        points.append(local(spacing*cos(a),spacing*sin(a),z))
    for k in range(1,12):
        v=k/11
        points.append(local(-spacing*.5*(1.-v)-lead*v,
                            -spacing*.861*(1.-v)-radius*1.56*v,z+(upper-z)*v))
    points.append(local(-lead-.143,-1.25*radius,curve(t-.143/run)))
    points.append(local(-lead-.223,-.406*radius,curve(t-.223/run)))
    pitch=.531 if large else .396
    tones=FIBRES[0 if large else 1]
    # A tight change of direction at the splice benefits from a finer lay.
    prefix=points[:knots-1]
    spliced=smooth(points[knots-1:],radius*.466)
    cord(g,incoming[:-1]+prefix+spliced,radius,tones,pitch,FACETS,twisted=True,deck=deck)
    # A single tight spiral of marline binds the splice. Wind it
    # continuously so there is no open checker of individual rings.
    loop=[]
    for j in range(5*17+1):
        a=j*tau/17
        u=-lead-.052-.0146*j/17.
        loop.append(local(u,radius*(-.66+1.846*cos(a)),curve(1.+u/run)+radius*1.108*sin(a)))
    for j,(a,b) in enumerate(zip(loop,loop[1:])):
        g.rod(a,b,.0081,'6e543b' if j%13 else '755e45','straw',6)
