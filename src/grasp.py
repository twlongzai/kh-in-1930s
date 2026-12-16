"""Anatomical hand fitted to a two-person lift.

The HM08 webbing, pad, knuckle creases and nail folds share vertices.
Trace the five digital rays from the joint guides in the same mesh.
All distances below are metres. In hand space the basis is ulnar,
distal, palmward. The origin is the centre of the cylindrical grip.
"""
from functools import lru_cache

import numpy as np

from handmesh import palm,unit


def ease(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)


def segment_distance(xyz, ray):
    dist=[]
    for a,b in zip(ray,ray[1:]):
        v=b-a
        t=np.clip((xyz-a)@v/(v@v),0.,1.)
        dist.append(np.linalg.norm(xyz-a-t[:,None]*v,axis=1))
    return np.min(dist,axis=0)


def nail_field(j,along,lat,inward,end):
    """Bed, cuticle and free edge in the distal phalanx's local coordinates."""
    length=(.00735,.00658,.00690,.00639,.00542)[j]
    half=(.00467,.00391,.00426,.00389,.00351)[j]
    inset=(.01094,.01034,.01162,.01002,.00947)[j]
    offset=(-.00112,-.00018,-.00066,-.00022,.00014)[j]
    t0=(along-end+inset)/length
    cross=(lat-offset)/half
    # A nail broadens from the cuticle towards a gently worn margin.
    # Skew and recess each margin separately to expose the distal pulp.
    t=t0+.104*cross**2-.079*cross+.057*np.sin(2.4*cross+1.75*j)
    cross=cross*(1.-.056*t0)+.063*np.sin(j*1.2+.69*t0)
    r=(abs(t)**3.6+abs(cross)**3.6)**(1./3.6)
    # Keep both sidewalls and the rounded pad below the free edge exposed.
    dorsal=ease((-inward-(.00247 if j==0 else .00178))/.00255)
    plate=ease((1.176-r)/.394)*dorsal
    cuticle=np.exp(-((t+.73)/.19)**2)*plate
    margin=ease((t-.63-.068*np.sin(2.26*cross+.54*j))/.221)*plate
    return plate,cuticle,margin


@lru_cache(None)
def nail_plates():
    mask=np.zeros(len(palm()[0]),'f')
    for j,(ids,w,s,u,v,st) in enumerate(bind()[1]):
        mask[ids]+=w*nail_field(j,s,u,v,st[-1])[0]
    return mask.clip(0.,1.)


@lru_cache(None)
def bind():
    xyz,tri,_,guides,border=palm()
    # Use a partition of unity only around the web. Distal vertices
    # belong to a single ray, even when two fingertips touch in a fist.
    dist=np.array([segment_distance(xyz,d) for d in guides])
    strength=np.exp(-(dist/.0072)**2)
    strength/=np.maximum(1.e-21,strength.sum(axis=0))
    rays=[]
    light=np.zeros_like(xyz)
    for j,d in enumerate(guides):
        forward=unit(d[-1]-d[0])
        width=unit(np.array([1.,0.,0.])-forward*forward[0])
        depth=np.cross(width,forward)
        along=(xyz-d[0])@forward
        u=(xyz-d[0])@width
        v=(xyz-d[0])@depth
        stations=(d-d[0])@forward
        # Interpolate through each joint centre. Keep the fine relief
        # of the donor palm while straightening the resting phalanges.
        lat=u-np.interp(along,stations,(d-d[0])@width)
        inward=v-np.interp(along,stations,(d-d[0])@depth)
        weight=strength[j]*ease((along+(.012 if j==0 else .026))/(.043 if j==0 else .038))
        weight*=ease((.032-dist[j])/.009)
        if not j:
            weight*=ease((-xyz[:,0]+.52*xyz[:,2]-.029)/.035)
        near=np.flatnonzero(weight>1.e-8)
        rays.append((near,weight[near],along[near],lat[near],inward[near],stations))
        # The bed lies on the dorsal surface of the nail. The free
        # margin, cuticle, folds and roughness roll into normal skin.
        bed,cuticle,margin=nail_field(j,along,lat,inward,stations[-1])
        light+=(weight*bed)[:,None]*np.array((.086,.124,.151))
        light+=(weight*cuticle)[:,None]*np.array((.017,.021,.024))
        light+=(weight*margin)[:,None]*np.array((.044,.063,.076))
        # Pigment on the two creases at a knuckle. Vary the transverse
        # course gently so the line is broken across the extensor tendon.
        for q in stations[1:3]:
            d=along-q+.00286*np.sin(162.*lat+.95*j)+.00057*np.cos(292.*lat+.773*j)
            crease=np.exp(-(d/.00143)**2)+.48*np.exp(-((d+.0035)/.0011)**2)
            coat=weight*crease*ease((-inward-.0031)/.00274)
            coat*=.641+.193*np.sin(217.*lat+j+.82*q)+.081*np.cos(152.*lat-1.31*j)
            light-=coat[:,None]*np.array((.065,.083,.099))
        for index,station in enumerate(stations[:-1]):
            u=along-station+.0021*np.sin(170.*lat+.863*j)
            joint=np.exp(-(u/.00755)**2)*weight*ease((.006-inward)/.010)
            joint*=.64+.142*np.sin(2.1*j+.47*index+112.*lat)
            light+=joint[:,None]*np.array((.038,-.036,-.052))
    x,z,y=xyz.T
    w=1.-ease((z-.004)/.076)
    rest=np.column_stack((x*(1.04+.183*w),-.068+.671*z,(y-.0112*w)*(1.+.221*w)-.0325))
    # Preserve the full first web and a hollow under the palm.
    rest[:,2]-=.0036*np.exp(-((x-.003)/.025)**2-((z-.078)/.032)**2)
    rest[:,2]+=.0029*np.exp(-((x+.020)/.017)**2-((z-.042)/.025)**2)
    # Extensor tendons fan out from the carpus. Vary their prominence,
    # and make a shallow groove to either side as the load comes on.
    relief=np.zeros(len(x))
    for k,d in enumerate(guides[1:]):
        co=d[0,0]*(.53+.48*ease(z/.092))
        lateral=(x-co)/.004
        relief+=(.00155*np.exp(-lateral*lateral)-.00046*np.exp(-(lateral-1.6)**2))
    relief*=np.exp(-((z-.061)/.047)**2)*ease((.001-y)/.008)
    return rest,rays,relief,light


@lru_cache(None)
def adjacency():
    xyz,faces,_,_,_=palm()
    first=faces.ravel()
    other=np.roll(faces,-1,axis=1).ravel()
    n=np.bincount(first,minlength=len(xyz))[:,None]
    x,z,y=xyz.T
    fade=np.maximum(.72*ease((z-.062)/.028)*ease((.123-z)/.021),
                    .78*ease((-x-.011)/.022)*ease((.111-z)/.024))
    fade*=ease((x+.064)/.016)*ease((z-.024)/.023)
    # Stop smoothing at the thumb IP crease. Its axis is oblique to
    # the wrist and crosses the same distal row as the first knuckle.
    ids,w,s,*_=bind()[1][0]
    fade[ids]*=1.-w*ease((s-.035)/.024)
    web=ease((-x-.018)/.022)*ease((.094-z)/.023)
    return first,other,n,fade[:,None],web


def fingertip(j,s,lat,depth,end):
    """Round an obliquely cut nail margin without losing the lateral folds."""
    x0=(-.00014,-.00023,-.00059,-.00031,.00005)[j]
    z0=(.00034,.00005,-.00032,-.00031,-.00016)[j]
    # Three different radii allow for the fuller pulp of the thumb and
    # the shorter free margin of the little finger. Dimensions in metres.
    rx=(.00833,.00721,.00734,.00705,.00627)[j]
    rz=(.00812,.00656,.00684,.00614,.00578)[j]
    length=(.01002,.0093,.00961,.0091,.0086)[j]
    u=(lat-x0)/rx
    v=(depth-z0)/rz
    h=(s-end+length)/length
    weight=.82*ease((h+.69)/1.15)
    # Near the pad the ellipsoid is biased towards the volar surface.
    # Do not pull the proximal nail wall into the surrounding knuckle.
    radius=np.sqrt(u*u+v*v+np.maximum(0.,h)**2).clip(.42)
    factor=1.+weight*(1./radius-1.)
    tx=u*rx*factor+x0
    tz=v*rz*factor+z0+.00015*weight
    ts=end+length*(h*factor-1.)
    ts-=.00065*(tx/rx)**2*weight
    return ts,tx,tz


def thumb(s,lat,depth,closed,released):
    """Opposition about the saddle joint and soft flexion at the IP joint."""
    poses=np.array([
        [[-22,-45,-18],[-32,-33,-14],[-39,-27,-5],[-43,-25.8,5],[-46,-19.2,16],
         [-47,-9,23.5],[-46,1,25.8],[-45,6,25.3]],
        [[-22,-45,-18],[-31,-38,-14],[-37,-36,-5],[-42,-37,6],[-45,-35,19],
         [-47,-32,32],[-48,-28,41],[-49,-25,46]],
        [[-22,-45,-18],[-31,-37,-15],[-36,-29,-11],[-45,-20,-3],[-56,-9,6],
         [-61,3,13],[-61,14,18],[-60,22,20]],
    ],dtype=float)*.001
    path=(poses[0]*closed+poses[1]*(1.-closed))*(1.-released)+poses[2]*released
    t=np.array([.0,.013,.025,.038,.053,.068,.082,.09])
    slope=np.gradient(path,t,axis=0)
    def at(f):
        # Smooth contact at the thumb's two distal stations. The slope
        # stays continuous as the interphalangeal joint starts to release.
        k=np.searchsorted(t,f).clip(1,len(t)-1)
        dt=t[k]-t[k-1]
        u=np.clip((f-t[k-1])/dt,0.,1.)[:,None]
        h=u*u*(3.-2.*u)
        tangent=dt[:,None]*u*(1.-u)
        return path[k-1]+(path[k]-path[k-1])*h+tangent*((1.-u)*slope[k-1]-u*slope[k])
    # Move the pulp outward against the nail and retain a round free edge.
    tip=ease((s-.066)/.014)
    s,lat,depth=fingertip(0,s,lat,depth,.08491)
    lat=lat*(1.+.039*tip)
    depth=depth*(1.-.012*tip)+.00064*tip
    s=s-.00104*tip
    centre=at(s)
    tangent=at(s+.008)-at(s-.008)
    tangent[s<=-.007]=path[1]-path[0]
    tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1.e-9)
    u=np.array([1.,0.,0.])-tangent*tangent[:,0:1]
    u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),1.e-9)
    v=np.cross(u,tangent)
    return centre+u*(lat*1.09)[:,None]+v*(depth*1.15)[:,None]


def articulate(grip,clear,relax,pressure,tick,side,sign):
    rest,rays,relief,_=bind()
    posed=rest.copy()
    posed[:,2]-=relief*(.39+.34*pressure+.082*side-.059*sign)
    release=.76*ease((clear-.12)/.76)
    release+=relax*(1.-release)
    for j,(ids,weight,s,lat,depth,stations) in enumerate(rays):
        if not j:
            p=thumb(s,lat,depth,grip,ease((clear-.39)/.58))
            # Ease the thumb closer to the first web after the wooden
            # grip clears, bending the tip inward at the last joint.
            turn=release*ease((s-.031)/.058)
            p[:,0]+=turn*(.009+.0021*side+.0016*sign)
            p[:,1]+=.0051*turn
            p[:,2]-=.0063*turn*ease((s-.062)/.019)
        else:
            k=j-1
            delay=(-.066,.157,.099,-.178)[k]+side*.028+.021*sign
            squeeze=grip+delay*np.sin(np.pi*grip)
            rest_factor=release+delay*.21*np.sin(np.pi*release)
            radius=(.0268,.0272,.0264,.0257)[k]
            phase=(-.244,-.148,-.26,-.463)[k]+.033*side
            phase+=pressure*((.065,.028,-.027,-.045)[k]+.025*np.sin(.19*tick+j+.55*sign))
            # Releasing the load extends the distal fingers away from
            # the timber first. Maintain a convex arc round the shaft.
            b=.0375+.0018*(k-1.5)*ease((clear+.1)/.49)
            tip=ease((s-stations[-1]+.015)/.013)
            s,lat,depth=fingertip(j,s,lat,depth,stations[-1])
            lat=lat*(1.+.048*tip)
            depth=depth*(1.+.046*tip)+tip*.00039
            point=np.maximum(0.,s)
            held=phase+point/radius
            opened=phase*radius/b+np.minimum(point,.066)/b
            extra=np.maximum(0.,point-.066)
            hx=radius*np.sin(held)
            hz=-radius*np.cos(held)
            ax=b*np.sin(opened)+extra*np.cos(opened)
            az=.006-b*np.cos(opened)+extra*np.sin(opened)
            long=(1.-squeeze)*ax+squeeze*hx
            down=(1.-squeeze)*az+squeeze*hz
            tan=opened+squeeze*(held-opened)
            lag=np.sin(.11*tick+.35*side+.24*sign-j*.6)
            # Flexion at the three joints is independent. Let the ring
            # and little fingers return first, with the index extended.
            slack=.041*side+.024*sign+.024*np.sin(.183*tick+.81*j)
            # Each relaxed finger has its own rest arc. The middle
            # finger extends a little farther as the ring finger flexes.
            lift=.041*np.sin(.107*tick+.91*side-.61*sign+1.99*k)
            angles=((.107,.121,.236,.345)[k]+.052*lag+slack+lift,
                    (.186,.233,.349,.456)[k]+.063*lag+.71*slack-.53*lift,
                    (.088,.166,.105,.212)[k]+.044*lag+.27*slack+.38*lift)
            reach=np.zeros_like(s)+(-.0053,-.0028,-.0083,-.0141)[k]
            drop=np.zeros_like(s)-(.032,.035,.032,.029)[k]
            phi=0.
            hanging=np.zeros_like(s)
            # Integrate a cubic turn on either side of each joint.
            # Use the same rotation field above and below the tendon.
            radius_flex=(.0124,.0144,.0139,.0115)[k]
            def ramp(d):
                h=np.clip(.5+.5*d/radius_flex,0.,1.)
                return radius_flex*h**3*(2.-h)+np.maximum(d-radius_flex,0.)
            for a,start,stop in zip(angles,stations,stations[1:]):
                phi+=a
                segment=ramp(s-start)-ramp(s-stop)
                reach+=segment*np.cos(phi)
                drop+=segment*np.sin(phi)
                hanging+=a*ease(.5+.5*(s-start)/radius_flex)
            extension=ramp(s-stations[-1])
            reach+=extension*np.cos(phi)
            drop+=extension*np.sin(phi)
            long+=rest_factor*(reach-long)
            down+=rest_factor*(drop-down)
            tan+=rest_factor*(hanging-tan)
            long+=np.minimum(0.,s)*(.745+.094*release)
            down-=.0029*ease(-s/.016)
            centre=(k-1.5)*.0214+.00078*np.sin(.63*k+side+.142*tick)*pressure
            # The digit axes converge towards the heel of the hand,
            # retaining free space below the webs even in the tighter curl.
            f=ease(point/.064)
            centre+=rest_factor*f*(.0017,.0029,-.0007,-.0041)[k]
            centre+=rest_factor*np.exp(-((point-.023)/.015)**2)*(-.00114,.00019,.00041,.00063)[k]
            centre+=rest_factor*f*.00115*np.sin(1.26*k+.73*side+.39*sign)
            # Shallow valleys between proximal and distal knuckles.
            knuckle=s+.00136*np.sin(183.*lat+.78*k+.53*sign)
            swell=np.exp(-((knuckle-stations[1])/.00765)**2)
            pinch=np.exp(-((s-(stations[1]+stations[2])*.5)/.0085)**2)
            distal=np.exp(-((knuckle-stations[2])/.0062)**2)
            lat=lat*(1.+rest_factor*(.043*swell-.032*pinch+.023*distal-.024*tip))
            depth=depth*(1.+rest_factor*(.037*swell-.029*pinch+.019*distal-.027*tip))
            # Preserve the width of each ray and its uneven dorsal creases.
            u=centre+lat*(1.043+.032*release)
            pad=depth*(1.091+.055*release)
            long-=pad*np.sin(tan)
            down+=pad*np.cos(tan)
            p=np.column_stack((u,long,down))
        posed[ids]+=weight[:,None]*(p-rest[ids])
    # Fair the transitions in the webs, retaining the relief of the
    # rest mesh. Smooth displacement across edges, not across air.
    first,other,n,fade,web=adjacency()
    offset=posed-rest
    for j in range(10):
        avg=np.array([np.bincount(first,weights=val[other],minlength=len(rest)) for val in offset.T]).T/n
        offset+=fade*(avg-offset)
    posed=rest+offset
    # Shape the free margin and blend the corners of the lateral folds
    # into the finger pads. The knuckle guides and carpal ring stay fixed.
    weight=np.zeros((len(posed),1))
    for ids,w,s,lat,depth,stations in rays:
        end=ease((s-stations[-1]+.012)/.008)
        nail=ease((s-stations[-1]+.021)/.006)*ease((-depth-.003)/.003)
        weight[ids,0]+=w*np.maximum(.352*end,.231*nail)
    for _ in range(3):
        avg=np.stack([np.bincount(first,weights=v[other],minlength=len(posed)) for v in posed.T],axis=1)/n
        posed+=weight*(avg-posed)
    # Ease the dorsal knuckle hollows along the extensor tendons. Keep
    # the sides of each web and the inner gripping surface undisturbed.
    x,d,y=palm()[0].T
    mask=ease((-y-.0029)/.006)*ease((d-.039)/.024)*ease((.119-d)/.026)
    mask*=ease((x+.038)/.026)*ease((.049-x)/.021)*(.62+.15*side-.06*sign)
    for _ in range(5):
        centre=np.stack([np.bincount(first,weights=v[other],minlength=len(posed)) for v in posed.T],axis=1)/n
        posed+=.61*mask[:,None]*(centre-posed)
    # The inner web is held out by the bar. Keep long edges on its
    # near side between the thumb and index knuckle.
    force=1.-ease((clear-.065)/.38)
    inner=web*force*ease((.021-np.abs(posed[:,2]))/.013)
    # Withdraw the first web on release. As the thumb closes around
    # the grip, the metacarpal pad covers the corner next to the shaft.
    posed[:,1]-=inner*np.maximum(0.,posed[:,1]+.0225-.0038*grip)
    ids,w,s,_,_,_=rays[0]
    pad=np.linalg.norm(posed[ids,1:],axis=1).clip(.00001)
    press=grip*w*ease((s-.017)/.014)*ease((.067-s)/.010)
    press*=ease((.034-pad)/.012)
    posed[ids,1:]*=(1.-.87*press*np.maximum(0.,1.-.0178/pad))[:,None]
    # A yielding pad follows the wooden cylinder. Bound the chord
    # between neighbours as well as the distance of the ring vertices.
    radial=np.linalg.norm(posed[:,1:],axis=1).clip(.00001)
    minimum=.01772
    force=1.-ease((clear-.065)/.38)
    posed[:,1:]*=(1.+force*np.maximum(0.,minimum/radial-1.))[:,None]
    return posed


def fit_wrist(hand,origin,forward,across,dorsal,elbow,side):
    basis=np.array((side*across,forward,-dorsal))
    xyz=np.asarray(origin)+hand@basis
    wrist=np.asarray(origin-.068*forward+.032*dorsal)
    elbow=np.asarray(elbow)
    # Transport each section along a quadratic centreline tangent to
    # the radius and the metacarpus. Rotating offsets about this spline
    # preserves wrist volume even while reaching around the handle.
    arm=unit(wrist-elbow)
    forward,across=np.array(forward),np.array(across)
    edge=unit(across-arm*np.dot(across,arm))
    up=np.cross(arm,edge)
    # Only the carpus belongs to the turning joint. An opposing thumb
    # may cross the same longitudinal plane during release.
    turn=ease((.060-palm()[0][:,1])/.028)
    wrist_ids=np.flatnonzero((hand[:,1]<-.028)&(turn>0.))
    x,t,h=hand[wrist_ids].T
    t=t+.068
    u=(t+.04)/.08
    mid=wrist+t[:,None]*arm+(.04*u*u)[:,None]*(forward-arm)
    tangent=arm+u[:,None]*(forward-arm)
    tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
    span=across-(tangent@across)[:,None]*tangent
    span/=np.linalg.norm(span,axis=1,keepdims=True)
    normal=np.cross(tangent,span)
    # Tendon compression on the flexor side must not become a constriction.
    # Preserve the silhouette of the styloid and thenar eminence.
    weight=1.-ease((t-.008)/.030)
    deep=h+.032+.0076*np.exp(-((t-.005)/.015)**2)
    radial=np.hypot((x-.0013)/.0325,deep/.0269).clip(.11)
    expand=.82*weight*(1./radial-1.)
    lateral=x+(x-.0013)*expand
    height=h+.032+weight*(deep-h-.032)+deep*expand
    lateral+=.0021*np.exp(-((x-.029)/.011)**2-((t+.002)/.008)**2)
    lateral-=.00153*np.exp(-((x+.027)/.009)**2-((t-.004)/.009)**2)
    bent=mid+(side*lateral)[:,None]*span-height[:,None]*normal
    xyz[wrist_ids]+=turn[wrist_ids,None]*(bent-xyz[wrist_ids])
    return xyz,wrist,edge,up


@lru_cache(maxsize=4)
def lift_knuckles(side,sign):
    """Local metacarpal and phalanx relief for the four lifting hands."""
    points,_,_,rays,_=palm()
    x,z,y=points.T
    wrist=ease((z-.037)/.023)*ease((.116-z)/.021)*ease((-y-.001)/.009)
    arch=np.zeros(len(points))
    bend=np.zeros(len(points))
    spread=np.zeros(len(points))
    tint=np.zeros_like(points)
    for j,((ids,w,s,u,d,stations),ray) in enumerate(zip(bind()[1][1:],rays[1:])):
        # Each tendon has its own angle as it fans out towards the root.
        phase=1.83*j+.92*side-.64*sign
        lateral=ray[0,0]*(.445+.57*ease((z-.014)/.079))
        lateral+=.00196*np.sin(phase+28.*z)
        crest=(x-lateral)/(.00513+.00063*np.cos(phase))
        knuckle=np.exp(-((z-ray[0,1]+.0038)/.012)**2)
        lead=np.exp(-((z-.067)/.029)**2)
        head=np.exp(-(.547*crest)**2)*knuckle*wrist
        strand=(np.exp(-crest**2)-.48*np.exp(-((crest-1.46)/.94)**2))*lead*wrist
        arch+=(.00242+.00032*np.sin(phase))*head+.00167*strand
        tint+=head[:,None]*np.array((.081,-.004,-.037))
        tint+=strand[:,None]*np.array((.023,.046,.061))
        # A broad promontory at each PIP, a narrower one at the DIP,
        # and a shallow plane between them. Leave both sides of each
        # web and the entire palmward face of the digit in place.
        exposed=w*ease((.00034-d)/.0057)*ease((s-.003)/.011)
        delta=s+.0012*np.sin(phase+216*u)
        pip=np.exp(-((delta-stations[1])/(.00743+.00071*np.cos(phase)))**2)
        dip=np.exp(-((delta-stations[2])/.00557)**2)
        middle=np.exp(-((delta-.5*(stations[1]+stations[2]))/.0057)**2)
        shaft=np.exp(-((delta-.54*stations[1])/.00692)**2)
        crest=.76+.27*np.cos(261*u+.28*side-.15*sign)
        tilt=1.+.147*np.sin(phase)+.093*np.cos(phase+201*u)
        bend[ids]+=exposed*tilt*((.00184*pip+.00102*dip)*crest-.00048*middle-.00072*shaft)
        tint[ids]+=(exposed*(pip+.75*dip))[:,None]*np.array((.044,-.029,-.052))
        # As a fingertip bears weight, the soft pulp widens below the
        # lateral nail folds. The little finger flares slightly
        # towards the ring finger. Keep a paler strip at the free margin.
        edge=stations[-1]-s+.00094*np.sin(218*u+phase)
        pad=w*ease((d+.0041)/.0062)*np.exp(-((edge-.0071)/.0072)**2)
        lip=w*ease((-d+.0013)/.0055)*np.exp(-((edge-.0028)/.0039)**2)
        pad*=1.-nail_plates()[ids]
        flare=(.00074,.00066,.00057,.00048)[j]
        spread[ids]+=flare*pad*(np.tanh(u/.004)+.22*np.cos(phase)-.089*j)
        tint[ids]+=pad[:,None]*np.array((.067,-.063,-.067))
        tint[ids]+=lip[:,None]*np.array((.033,.047,.057))
    # A superficial vein runs obliquely between two extensor tendons
    # and fades into the skin well before the first row of knuckles.
    centre=.0038+.014*side+.22*(z-.063)+.0037*np.sin(82*z+side+.63*sign)
    vein=wrist*np.exp(-((x-centre)/.0038)**2-((z-.064)/.026)**2)
    arch+=.00103*vein
    tint+=vein[:,None]*np.array((-.087,-.011,.026))
    # Spread the displacement over neighbouring vertices, especially
    # where sparse proximal quads meet the denser nail polygons.
    a,b,n,*_=adjacency()
    for values in (arch,bend):
        avg=np.bincount(a,weights=values[b],minlength=len(points))/n[:,0]
        values+=.34*(avg-values)
    return arch,bend,spread,tint


@lru_cache(maxsize=1)
def dorsal_mesh():
    """Split the sparse dorsal triangles, retaining the rim and finger pads."""
    points,triangles,uv,_,rim=palm()
    x,z,y=points.T
    weight=ease((z-.042)/.027)*ease((.118-z)/.02)*ease((.003-y)/.012)
    weight*=ease((x+.045)/.013)*ease((.051-x)/.014)
    for ids,w,s,u,d,stations in bind()[1][1:]:
        shaft=w*ease((s+.009)/.011)*ease((stations[2]+.008-s)/.014)*ease((.0018-d)/.007)
        weight[ids]=np.maximum(weight[ids],shaft)
    # Keep the distal nail plate and the twenty-edge carpal ring intact.
    weight*=ease((np.linalg.norm(points[:,None]-palm()[3][None,:,-1],axis=-1).min(1)-.019)/.008)
    nail=np.any(nail_plates()[triangles]>0.,axis=1)
    weight[triangles[nail]]=0.
    weight[weight<.012]=0.
    active=weight>0.
    assert not np.any(active[rim])
    edges={}
    faces=[]
    across={}
    def edge(a,b,c):
        key=(min(a,b),max(a,b))
        across.setdefault(key,[]).append(c)
        return edges.setdefault(key,len(points)+len(edges))
    parents=[]
    for k,(x,y,z) in enumerate(triangles.tolist()):
        parents.append(k)
        if not (active[x] or active[y] or active[z]):
            faces.append((x,y,z))
            continue
        while not active[x]:
            x,y,z=y,z,x
        a=edge(x,y,z)
        c=edge(z,x,y)
        faces.append((x,a,c))
        parents.extend((k,k))
        if active[y] or active[z]:
            parents.append(k)
            b=edge(y,z,x)
            faces.extend(((a,y,b),(c,b,z),(a,b,c)))
        else:
            faces.extend(((a,y,z),(a,z,c)))
    pair=np.asarray(list(edges))
    opposite=np.asarray([across[k] for k in edges])
    assert pair.shape==opposite.shape and not np.any(nail_plates()[pair])
    # Interpolate each triangle corner using its own parent. Neighbours
    # across the UV seam can share an edge midpoint but not a texel.
    faces=np.asarray(faces,dtype='i')
    ends=np.vstack((np.repeat(np.arange(len(points))[:,None],2,axis=1),pair))
    corners=ends[faces,...,None]==triangles[parents,None,None,:]
    assert np.all(corners.sum(axis=-1)==1)
    coords=np.einsum('ijk,ikl->ijl',corners.mean(axis=2),uv[parents])
    return faces,pair,opposite,weight,coords


def lift_topology():
    return dorsal_mesh()[:4]


def lift_field(values):
    """Interpolate a fixed material field on the added dorsal edges."""
    return np.concatenate((values,values[lift_topology()[1]].mean(axis=1)))


def fair_knuckles(points,radius):
    """Round projecting joints while keeping the gripping surface fixed."""
    _,pair,across,weight=lift_topology()
    a,b,n,*_=adjacency()
    mask=weight*ease((radius-.024)/.006)
    adjacent=np.column_stack([np.bincount(a,weights=v[b],minlength=len(points)) for v in points.T])/n
    original=points+.347*mask[:,None]*(adjacent-points)
    mid=points[pair].mean(axis=1)
    other=points[across].mean(axis=1)
    curve=mask[pair].mean(axis=1)*ease((radius[pair].min(axis=1)-.024)/.006)
    new=mid+.24*curve[:,None]*(other-mid)
    return np.concatenate((original,new))


@lru_cache(maxsize=4)
def lift_relief(side,sign):
    """Sculpt the back of each loaded hand on its final, subdivided skin."""
    points,_,_,rays,rim=palm()
    rest=lift_field(points)
    x,z,y=rest.T
    back=ease((z-.012)/.03)*ease((.108-z)/.018)*ease((.003-y)/.013)
    back*=ease((x+.048)/.013)
    relief=np.zeros((len(x),4))
    height,roll,reach,width=relief.T
    colour=np.zeros((len(x),3))
    # Vary the fullness of the outer edge and the hollow just behind
    # the little finger. Keep the thumb pad and carpal seam untouched.
    edge=ease((x-.019)/.016)*ease((.017-y)/.021)
    body=np.exp(-((z-.055-.003*side)/.021)**2)
    waist=np.exp(-((z-.076-.18*y)/.0092)**2)
    width+=edge*ease((z-.012)/.025)*ease((.096-z)/.013)*(.00212*body-.00097*waist)
    height+=back*edge*(.00156*body-.00108*waist)
    # The carpal arch slants into the long extensor on the index side.
    # A shallow branching vein crosses it before the knuckle row.
    slope=z-.046+.24*x-.0042*sign
    arch=back*np.exp(-(slope/.017)**2-((x+.013)/.027)**2)
    vein=x+.0086*side-.25*(z-.058)-.0038*np.sin(121*z+.73*sign)
    path=np.exp(-(vein/.0034)**2)+.61*np.exp(-((vein+.61*(z-.064))/.0031)**2)
    vessel=back*path*np.exp(-((z-.058)/.025)**2)
    height+=.00181*arch+.0012*vessel
    colour+=vessel[:,None]*[-.067,-.017,.006]
    digits=bind()[1]
    for j,((ids,w,s,u,d,st),ray) in enumerate(zip(digits[1:],rays[1:])):
        # Metacarpal heads sit on a staggered arc. The tendon merges
        # into a broader prominence and dips beside the web.
        phase=.67*side-.83*sign+1.87*j
        axis=ray[0,0]*(.395+.62*ease((z-.014)/.079))
        dx=x-axis-.00136*np.sin(phase+31*z)
        dz=z-ray[0,1]+.006-.00283*np.cos(phase)-dx*.23
        head=back*np.exp(-(dx/.0093)**2-(dz/.0126)**2)
        bed=back*np.exp(-((dx+.0083)/.0057)**2-(dz/.0163)**2)
        tendon=back*np.exp(-(dx/.0043)**2-((dz+.022)/.023)**2)
        height+=(.00291+.00058*np.sin(phase))*head-.00109*bed+.00159*tendon
        colour+=head[:,None]*[.086,.031,.013]+tendon[:,None]*[.047,.068,.077]
        colour-=bed[:,None]*[.136,.157,.161]
        # A shallow oblique crease breaks at the extensor tendon.
        wrinkle=dz-.006-.0014*np.sin(253*dx+phase)
        line=head*np.exp(-(wrinkle/.0023)**2)*ease((abs(dx)-.00041)/.0032)
        height-=.00068*line
        colour-=line[:,None]*[.109,.126,.13]

        # Reconstruct each ray's local coordinates on the added edges
        # without bleeding lateral offsets from its neighbour in the web.
        local=np.zeros((len(points),4))
        local[ids]=np.column_stack((w,w*s,w*u,w*d))
        weight,s,u,d=lift_field(local).T
        safe=weight.clip(1.e-7)
        s,u,d=s/safe,u/safe,d/safe
        back_of_finger=ease((.0059-d)/.0117)*ease((weight-.27)/.65)
        mask=back_of_finger*ease((s+.003)/.012)*ease((st[2]+.004-s)/.009)
        # Straighter shafts between two bends. Shift the apex of the
        # proximal turn separately along, across and away from the grip.
        # Follow the same curved crease used by the FingerFold material.
        p=s-st[1]+.00112*np.sin(238*u+.97*(j+1))+.00044*np.sin(317*u-1.13*(j+1))
        bend=np.exp(-(p/(.00953+.00121*np.sin(phase)))**2)
        distal=np.exp(-((p+st[1]-st[2]+.0021)/.0062)**2)
        shaft=np.exp(-((s-.52*st[1])/.0068)**2)
        hollow=np.exp(-((s-.55*st[1]-.45*st[2])/.0064)**2)
        crown=(.00273,.00295,.00294,.00191)[j]+.00073*np.cos(phase+191*u)
        # A narrow extensor on the straight segment fans into its hood.
        lateral=u-.0019*np.sin(phase+45*s)
        ridge=shaft*np.exp(-(lateral/.0039)**2)
        roll+=mask*(.00091*ridge-.00043*shaft*np.tanh(lateral/.0042))
        colour+=(mask*ridge)[:,None]*[.046,.051,.048]
        fold=np.exp(-((p+.0011)/.00178)**2)*(.68+.28*np.cos(phase+294*u))
        fold+=.35*np.exp(-((p-.00248)/.00145)**2)*(.63-.34*np.cos(phase+306*u))
        roll+=mask*(crown*bend+.0007*distal-.00078*shaft-.00087*hollow-.00051*fold)
        swing=np.exp(-((p-.0029)/.0184)**2)
        reach+=mask*swing*((.00143,.00146,-.00167,-.00161)[j]+.00091*np.cos(phase))
        width+=mask*swing*((-.00159,.00067,.00027,-.00133)[j]+.00086*np.sin(phase))
        width+=mask*np.tanh(u/.0037)*(.00086*bend-.00072*shaft-.00051*hollow)
        colour+=(mask*bend)[:,None]*[.058,.008,-.017]
        colour-=(mask*fold)[:,None]*[.149,.171,.19]
    # Blend over the refined triangles, weighting the shorter edges
    # more heavily where the skin turns around a narrow joint.
    faces=lift_topology()[0]
    a,b=faces.ravel(),np.roll(faces,-1,axis=1).ravel()
    inverse=1./np.linalg.norm(rest[a]-rest[b],axis=1).clip(.00072)
    n=np.bincount(a,weights=inverse)
    for field in relief.T:
        for _ in range(2):
            field+=.37*(np.bincount(a,weights=inverse*field[b])/n-field)
    # Fade into the first web, pinning the thumb, nails and carpal rim.
    thumb_ids,weight,*_=digits[0]
    thumb=np.zeros(len(points))
    thumb[thumb_ids]=weight
    free=ease((.25-lift_field(thumb))/.23)
    free[lift_field(nail_plates())>0.]=0.
    free[rim]=0.
    return relief*free[:,None],colour*free[:,None]


def attach(g,origin,forward,across,dorsal,elbow,skin,side,sign,tick,
           grip,clear,relax,pressure):
    """Join the HM08 palm to the distal forearm with one watertight bridge."""
    from mathutils import Vector
    rim=palm()[-1]
    hand=articulate(grip,clear,relax,pressure,tick,side,sign)
    arch,bend,spread,tint=lift_knuckles(side,sign)
    # Leave the opposing thumb and contact patch against the timber
    # fixed. The free sides can flare outwards as the fingers tighten.
    radius=np.linalg.norm(hand[:,1:],axis=1)
    hand[:,0]+=spread*ease((radius-.0184)/.0047)*(.24*grip+.83*pressure)
    exposed=ease((radius-.024)/.006)
    hand[:,2]-=arch*exposed*(.25+.31*grip+.54*pressure)
    hand[:,1:]*=(1.+bend*exposed*(.57*grip+.59*pressure)/radius.clip(.024))[:,None]
    xyz,wrist,edge,up=fit_wrist(hand,origin,forward,across,dorsal,elbow,side)
    xyz=fair_knuckles(xyz,radius)
    relief,flush=lift_relief(side,sign)
    if grip>0.:
        # Work in the moving frame of the handle. Lock the complete
        # contact patch and let the skin roll over each loaded joint.
        height,roll,reach,width=relief.T
        basis=np.array((forward,dorsal,side*across))
        a,b,_=((xyz-np.asarray(origin))@basis.T).T
        r=np.hypot(a,b).clip(.001)
        load=grip*(.46+.62*pressure)*ease((r-.024)/.006)
        delta=np.column_stack(((a*roll+b*reach)/r,(b*roll-a*reach)/r+height,width))
        xyz+=load[:,None]*(delta@basis)
    faces=lift_topology()[0]
    # Span the final five centimetres of the forearm with six short
    # intervals. One end follows the arm tangent, the other the hand's
    # actual carpal contour, so wrist movement cannot leave a flat strip.
    arm=unit(wrist-elbow)
    cut=g.carpus
    near=cut[-1]
    # Number the joint once in rest space. Re-sorting by world angle
    # would move the seam at the moment the hand pronates.
    rest=bind()[0][rim]
    angle=np.arctan2(-rest[:,2]-.032,side*(rest[:,0]-.0013))
    order=np.argsort(angle)
    rim=rim[np.roll(order,-np.argmin(np.abs(angle[order])))]
    target=xyz[rim]
    phase=np.arange(len(near))*len(target)/len(near)
    k=phase.astype(int)
    s=(phase-k)[:,None]
    x0,x1,x2,x3=(target[(k+i)%len(target)] for i in (-1,0,1,2))
    far=x1+s*(x2-x1)+.5*s*(1.-s)*((1.-s)*(2.*x1-x0-x2)+s*(2.*x2-x1-x3))
    span=((far-near)@arm)[:,None]
    start=near-cut[-2]
    start*=span/(start@arm)[:,None].clip(.004)
    t=np.array([.195,.388,.569,.731,.873])[:,None,None]
    delta=far-near
    rings=near+t*delta+t*(1.-t)*((1.-t)*(start-delta)-t*(span*arm-delta))
    # Ease the tendons towards the base of the thumb. Lateral
    # protrusions remain on the anatomical surface at the wrist.
    a0=near-near.mean(0)
    polar=np.arctan2(a0@up,a0@edge)
    across0=np.cos(polar)*side
    raised=.00091*np.exp(-((across0-.32-.12*t)/.176)**2)
    raised+=.00119*np.exp(-((across0+.22+.08*t)/.139)**2)
    raised*=np.maximum(0.,np.sin(polar))**3
    skin_offset=4.*t[:,:,0]*(1.-t[:,:,0])*(.41+.59*grip)*raised[:,0]
    rings+=skin_offset[:,:,None]*up[None,None,:]
    forearm=np.concatenate([cut,rings],axis=0)
    g.join([Vector(v) for v in forearm.reshape(-1,3)],56,len(forearm),skin,'skin')
    del g.carpus
    base=len(g.p)
    g.p.extend(Vector(p) for p in xyz)
    g.hands.append((base-56,base,len(g.p)))
    if not g.first:
        return
    if side<0:
        faces=faces[:,::-1]
    g.f.pop()
    g.c.pop()
    g.f.extend(map(tuple,(faces+base).tolist()))
    g.c.extend([('skin',skin)]*len(faces))
    pigment=(np.ones_like(hand)+bind()[3]+tint)*np.frombuffer(bytes.fromhex(skin),dtype='u1')
    colour=lift_field(pigment)*(1.+flush)
    for i,rgb in enumerate(np.clip(colour,0,255).astype('u1')):
        g.pigment[base+i]=tuple(rgb)
    # Order both curves by their topology rather than array index. The
    # first mesh is 56 around and the carpal boundary is 20 around.
    ring=np.arange(base-56,base)
    rim=rim+base
    i=j=0
    while i<len(ring) or j<len(rim):
        a,b=int(ring[i%len(ring)]),int(rim[j%len(rim)])
        if (i+.5)*len(rim)<=(j+.5)*len(ring):
            i+=1
            face=(a,int(ring[i%len(ring)]),b)
        else:
            j+=1
            face=(a,int(rim[j%len(rim)]),b)
        g.f.append(face)
        g.c.append(('skin',skin))


def pole_frame(direction):
    """Bamboo slopes down from the shoulder through the carrier's grip."""
    across=unit(np.asarray(direction)-np.array([0.,0.,.00984/.195]))
    dorsal=unit(np.cross([0.,0.,1.],across))
    return np.cross(across,dorsal),across,dorsal


def yoke_skin(shoulder,elbow,origin,direction,seed,*,rolled=False,folds=None,elbow_detail=False):
    """Palm, thumb and exposed elbow wrapped round 55 × 22 mm split bamboo."""
    forward,across,dorsal=pole_frame(direction)
    origin,shoulder,elbow=map(np.asarray,(origin,shoulder,elbow))
    _,faces,coords,_,rim=palm()
    hand=articulate(1.,0.,0.,.49,seed,1,-1)
    # Map the radial coordinates around the shaft to an eased rectangle.
    # Preserve the original pad thickness outside the contact region.
    # A bent bamboo pole is wider than the round grip. The fingertips
    # turn down the opposite face, with the little finger set back.
    raw=palm()[0]
    reach=ease((raw[:,1]-.092)/.056)
    shift=.902*reach
    # Use the small finger's own stations rather than length measured
    # on the middle ray. Keep the nail and its sidewalls together.
    ids,w,along,_,_,stations=bind()[1][-1]
    turn=1.563*ease((along+.0008)/(stations[-1]-.003))
    shift[ids]+=w*(turn-shift[ids])
    # On a broad pole the index finger catches the forward corner
    # first. Stagger the middle and ring fingers, letting the short
    # little finger rest farther up the reverse edge.
    for j,(ids,w,s,lat,deep,stations) in enumerate(bind()[1][1:]):
        pose=(-.018,-.139,-.055,-.218)[j]+.041*np.sin(.419*seed+j*2.1)
        shift[ids]+=w*pose*ease((s-.007)/(stations[-1]-.012))
        yaw=(.00057,.00196,.00342,.00496)[j]+.00051*np.cos(.73*seed+j)
        hand[ids,0]+=w*yaw*ease((s-.003)/.032)
    ids,w,along,_,_,stations=bind()[1][-1]
    co,si=np.cos(shift),np.sin(shift)
    high,side=hand[:,1:].copy().T
    hand[:,1]=co*high-si*side
    hand[:,2]=si*high+co*side
    v=hand[:,1:]
    r=np.linalg.norm(v,axis=1).clip(.0001)
    unit_v=v/r[:,None]
    # A constant sharp rectangular profile would stretch skin and nails
    # at the four corners. Round each offset section further away from
    # contact and let the distal pulp retain its natural convex outline.
    pad=np.maximum(0.,r-.01772)
    contact=w*ease((along-.012)/.016)*ease((.020-pad[ids])/.011)
    pad[ids]-=.62*contact*np.minimum(.0028,pad[ids])
    power=10.-6.74*ease(pad/.014)
    axes=np.array([.01182,.02789])[None]+pad[:,None]
    radius=np.sum((abs(unit_v)/axes)**power[:,None],axis=1)**(-1./power)
    v+=((radius-r)*ease((.066-r)/.022))[:,None]*unit_v
    # Long triangles across the pad bridge can cut the upper corner.
    # Add clearance there while keeping the fingertips against the front.
    corner=np.exp(-((v[:,0]-.009)/.007)**2-((v[:,1]+.026)/.008)**2)
    v[:,1]-=.0034*corner
    # Bend the dorsal tendons into the two rows of knuckles. The palm
    # side stays in contact while the stretched skin on the back of the
    # finger rises towards each joint, then flattens over the middle bone.
    dye=np.ones_like(hand)
    for j,(ids,w,s,lat,deep,stations) in enumerate(bind()[1][1:]):
        outward=ease((-deep+.0007)/.0061)
        base=w*ease((s+.009)/.019)
        oblique=s+.00174*np.sin(178*lat+.75*j)
        pip=np.exp(-((oblique-stations[1])/.00755)**2)
        dip=np.exp(-((oblique-stations[2])/.00597)**2)
        ridge=(.00237,.00311,.00202,.00142)[j]
        pull=ridge*pip+.00171*dip
        crook=np.exp(-((oblique-stations[1]-.0046)/.00231)**2)
        crook+=.84*np.exp(-((oblique-stations[1]+.0033)/.00185)**2)
        end=ease((s-stations[2]+.011)/.008)
        span=base*outward
        extra=(.00092+.00051*np.cos(j+seed+.538))*np.exp(-((s-.030)/.031)**2)
        bone=np.exp(-((oblique-.46*(stations[2]+stations[1]))/.0083)**2)
        high=(pull*1.16+extra-.00076*crook-.00061*bone)*span
        # Each extensor tendon takes a different line over the knuckle.
        # Keep these small changes on the exposed surface. The supporting
        # pads and the reverse side of the bamboo keep their fitted shape.
        track=lat-.0017*np.sin(.7*seed+.64*j+73*s)
        tendon=np.exp(-((track+.0004)/.00335)**2)
        channel=np.exp(-((track-.0041)/.00235)**2)
        proximal=np.exp(-((s-.013)/.020)**2)
        obverse=np.exp(-((oblique-stations[1]+.0022)/.00434)**2)
        slope=(.00092,.00063,.00079,.00037)[j]*np.tanh(track/.0046)
        high+=span*(proximal*(.00114*tendon-.00053*channel)
                    +pip*slope+(.00035,.00083,.00054,.00027)[j]*obverse)
        taper=base*outward*(.62+.32*np.cos(237*lat+.65*j+seed))
        crease=oblique-stations[1]-.00153*np.sin(265*lat+.32*j)
        fold=taper*(np.exp(-((crease-.0027)/.00226)**2)
                  +.71*np.exp(-((crease+.0032)/.00197)**2))
        dye[ids]-=fold[:,None]*np.array([.214,.255,.283])
        dye[ids]+=(span*proximal*(.071*tendon-.068*channel))[:,None]*np.array([1.,1.12,1.15])
        dye[ids]+=(span*obverse)[:,None]*np.array([.031,-.022,-.041])
        radial=v[ids]/np.linalg.norm(v[ids],axis=1,keepdims=True).clip(1.e-6)
        v[ids]+=high[:,None]*radial
        # A finger spans the flat top of the bamboo like a shallow arch.
        # Unload a small area between the joint pads. The two bearing
        # surfaces at the edges and the nail on the far side do not move.
        side=v[ids,1]
        crown=base*ease((v[ids,0]-.0055)/.0074)
        crown*=np.exp(-((side-(.0027*np.cos(j+.53*seed)))/.0147)**2)
        arch=(.00152,.00211,.00124,.00186)[j]
        v[ids,0]+=crown*arch*(1.-.26*outward)
        # The oblique creases fade into the sides of the joint instead
        # of forming complete rings around the digit.
        root=np.exp(-((oblique-.0103+.00032*j)/.00337)**2)
        edge=np.exp(-((oblique-stations[2]+.0036)/.00217)**2)
        fade=.62+.32*np.sin(259*lat-.39*seed+.74*j)
        wrinkles=base*(.25+.75*outward)*fade*(root+.85*edge+.38*crook)
        dye[ids]-=wrinkles[:,None]*np.array([.166,.192,.206])
        dye[ids]+=(base*(.019*np.sin(j+seed+.81)+.044*ridge/.003*pip))[:,None]*np.array([1.,.44,.13])
        hand[ids,0]+=base*lat*(.078*pip+.061*dip-.027*end)
        dye[ids]+=(span*(pip+.46*dip))[:,None]*np.array([.029,-.031,-.051])
        dye[ids]-=(span*crook)[:,None]*np.array([.195,.219,.238])
        ridge_light=np.exp(-((oblique-stations[1]+.0003)/.0058)**2)
        dye[ids]+=(span*ridge_light)[:,None]*np.array([.047,.052,.041])
        dye[ids]+=(span*end*.49)[:,None]*np.array([.047,.043,.027])
    xyz,wrist,_,_=fit_wrist(hand,origin,forward,across,dorsal,elbow,1)
    # Walk the existing directed ring. This gives a continuously oriented
    # skin strip matching the twenty vertices under the palm.
    loop=set(rim)
    edges={a:b for row in faces for a,b in zip(row,(*row[1:],row[0])) if a in loop and b in loop}
    ring=[rim[0]]
    for _ in range(1,len(rim)):
        ring.append(edges[ring[-1]])
    assert len(set(ring))==20 and edges[ring[-1]]==ring[0]
    cut=xyz[ring]
    pos=cut.mean(axis=0)
    arm=unit(elbow-shoulder)
    out=unit(pos-elbow)
    u=unit(np.cross(arm,out))
    v=unit(np.cross(u,arm))
    flex=np.arccos(np.clip(arm@out,-1.,1.))
    azimuth=np.unwrap(np.arctan2((cut-pos)@np.cross(out,u),(cut-pos)@u))
    n=len(ring)
    assert np.all(np.diff(azimuth)>0.)
    if elbow_detail:
        # The wrist has twenty edges. Sample its contour between the
        # landmarks so the much wider elbow is not faceted in profile.
        subdivisions=4
        x=np.arange(subdivisions*n)/subdivisions
        azimuth=np.interp(x,np.arange(n+1),np.r_[azimuth,azimuth[0]+2*np.pi])
        i=x.astype(int)
        s=(x-i)[:,None]
        p,q,r,h=(cut[(i+k)%n] for k in (-1,0,1,2))
        cut=q+s*(r-q)+.5*s*(1.-s)*((1.-s)*(2*q-p-r)+s*(2*r-q-h))
        n*=subdivisions
    radius=.059
    offset=radius*np.tan(flex*.5)
    start=elbow-arm*offset
    line=[]
    # The sleeve compresses the soft inside of the elbow. Extend
    # the end of the arm several centimetres under the turned cloth.
    if rolled:
        for t,w,h in ((-.051,.029,.030),(-.039,.035,.037),(-.026,.038,.040),(-.012,.040,.042)):
            line.append((start+t*arm,arm,w,h,-.15,0.))
    else:
        for t in (-.045,-.029,-.014):
            line.append((start+t*arm,arm,.042,.044,-.15,0.))
    for t in np.linspace(0.,1.,47 if elbow_detail else 24):
        theta=t*flex
        turn=np.cos(theta)*v-np.sin(theta)*arm
        tangent=np.cos(theta)*arm+np.sin(theta)*v
        line.append((start+radius*(v-turn),tangent,.041+.004*t,.044+.002*t,
                     -.08+.34*t,np.sin(t*np.pi)**2))
    for t in np.linspace(0.,1.,26)[1:-1]:
        point=(elbow+offset*out)*(1.-t)+pos*t
        if elbow_detail:
            # A smooth fall from the bellies of the flexors to the
            # tendons keeps the middle of the forearm free of a kink.
            w=.03111+.0153*np.exp(-((t-.141)/.469)**2)-.00112*np.exp(-((t-.872)/.105)**2)
        else:
            w=np.interp(t,[0.,.13,.4,.58,.77,.89,1.],[.045,.046,.043,.037,.033,.031,.0315])
        line.append((point,out,w,w*(1.03-.162*t),.26+.74*t,0.))
    sections=[]
    gains=[]
    for p,along,width,height,t,k in line:
        weight=ease((t-.53)/.47)
        a=(1.-weight)*(azimuth[0]+np.arange(n)*2*np.pi/n)+weight*azimuth
        outer=np.cos(a)[:,None]
        inner=np.sin(a)[:,None]
        relief=.0032*np.cos(3*a[:,None]+1.61*t+.27*seed)*np.exp(-((t-.56)/.38)**2)
        relief+=.0023*np.maximum(0.,-outer)**6*np.exp(-((t-.851)/.086)**2)
        if elbow_detail:
            # cross(along,u) points away from the centre of the bend.
            # The olecranon rises here, opposite the short inner crease.
            exposed=np.maximum(0.,inner)
            bone=.00351*k*exposed**6
            bone+=.00126*np.exp(-((t-.109+.026*outer)/.075)**2)*exposed**10
            crease=-.00461*k*np.maximum(0.,-inner)**6
            # Offset the bony outer head from the tip and leave a shallow
            # hollow ahead of the extensor mass. The muscle tapers into
            # two slender tendons that disappear at the wrist.
            def arc(phase,power):
                return np.maximum(0.,np.cos(a[:,None]-phase))**power
            knob=arc(2.42,19)*np.exp(-((t-.082)/.075)**2)
            hollow=arc(2.35,29)*np.exp(-((t-.193)/.068)**2)
            muscle=arc(2.74-.53*t,6)*np.exp(-((t-.424)/.218)**2)
            tendon=arc(2.19+.61*t,40)*np.exp(-((t-.69)/.193)**2)
            groove=arc(1.78+.53*t,36)*np.exp(-((t-.582)/.256)**2)
            relief+=.00296*knob-.00243*hollow+.00378*muscle
            relief+=.00182*tendon-.00209*groove
            relief-=.00222*arc(.83+.78*t,8)*np.exp(-((t-.312)/.142)**2)
            vein=arc(2.29-.61*t+.114*np.sin(11*t),96)*np.exp(-((t-.511)/.263)**2)
            relief+=.00129*vein
            # The forearm rolls over the ulna. The belly on the inner
            # side starts a little further from the elbow than the outer.
            lateral=arc(3.42-.56*t,11)*np.exp(-((t-.43)/.167)**2)
            shelf=arc(3.13+.24*t,14)*np.exp(-((t-.257)/.104)**2)
            relief+=.0031*lateral-.00266*shelf
            relief+=.00223*arc(.26+.19*t,12)*np.exp(-((t-.531)/.168)**2)
            relief-=.00153*arc(.18-.19*t,11)*np.exp(-((t-.317)/.099)**2)
            relief+=.00194*arc(2.95-.54*t,18)*np.exp(-((t-.719)/.182)**2)
            relief+=.00201*arc(1.47-.36*t,16)*np.exp(-((t-.65)/.181)**2)
            relief-=.00184*arc(1.86+.52*t,13)*np.exp(-((t-.305)/.091)**2)
        else:
            bone=.0078*k*np.maximum(0.,-inner)**7
            crease=-.0052*k*np.maximum(0.,inner)**5
        shell=p+outer*(width+relief)*u+inner*(height+relief+bone+crease)*np.cross(along,u)
        shell+=weight**4*(p+cut-pos-shell)
        sections.append(shell)
        shade=np.ones((n,3))*(.998+6.4*relief+crease*15.2)
        if elbow_detail:
            shade+=k*exposed**3*np.array([-.011,-.122,-.153])
            shade+=knob*np.array([.039,-.019,-.054])
            shade-=hollow*np.array([.082,.073,.053])
            shade+=vein*np.array([-.126,-.039,.021])
            shade+=muscle*np.array([.046,.029,.007])
            shade+=(.027*lateral-.067*shelf)*np.array([1.,1.04,.97])
            shade-=groove*np.array([.039,.056,.047])
            shade+=tendon*np.array([.012,.037,.056])
        gains.append(shade)
    base=len(xyz)
    bands=base+np.arange(n*len(sections)).reshape(-1,n)
    if not elbow_detail:
        bands=np.vstack((bands,ring))
    a,b=bands[:-1],np.roll(bands[:-1],-1,axis=1)
    d,c=bands[1:],np.roll(bands[1:],-1,axis=1)
    bridge=np.stack((a,b,c,a,c,d),axis=-1).reshape(-1,3)
    cap=np.column_stack((np.full(n-2,base),base+np.arange(2,n),base+np.arange(1,n-1)))
    if elbow_detail:
        # Fan each wrist interval into the forearm. The existing rim,
        # its winding and the gripping palm stay intact.
        a=bands[-1]
        rim=np.asarray(ring)
        half=subdivisions//2
        near=rim[((np.arange(n)+half)//subdivisions)%len(rim)]
        join=np.column_stack((a,np.roll(a,-1),near))
        corners=np.column_stack((a[half::subdivisions],np.roll(rim,-1),rim))
        bridge=np.vstack((bridge,join,corners))
    strip=np.vstack((bridge,cap))
    points=np.vstack((xyz,*sections))
    # Bare keratin catches a little more diffuse sky than the neighbouring
    # skin. Keep the lateral nail folds and the rounded pulp in the flesh tone.
    dye+=nail_plates()[:,None]*np.array([.089,.162,.186])
    tone=np.vstack(((1.+bind()[3])*dye,*gains))
    projected=(points-elbow)@np.stack((u,out)).T
    uv=np.vstack((coords,projected[strip]))
    # Keep the palm and elbow refinements on the same carrier.
    pole=(origin,forward,dorsal) if elbow_detail else None
    points,tri,tone,uv=phalanx_surface(points,np.vstack((faces,strip)),tone,uv,folds,pole)
    return points,tri,tone,uv,wrist


def phalanx_surface(points,faces,tone,uv,folds=None,pole=None):
    """Round long triangular chords after the hand has closed over the pole."""
    raw=palm()[0]
    region=np.zeros(len(points))
    region[:len(raw)]=ease((raw[:,1]-.043)/.036)
    smooth,edge,inv=_skin_edges(points,faces)
    selected=np.min(region[edge],axis=1)>.06
    selected&=np.linalg.norm(points[edge[:,0]]-points[edge[:,1]],axis=1)>.0021
    p,q=edge[selected].T
    if folds is not None:
        from knuckles import creases
        base=np.zeros((len(points),3),'f')
        base[:len(raw)]=creases()
        folds.append(np.vstack((base,.5*(base[p]+base[q]))))
    pos=(points[p]+points[q])*.5
    # Hermite midpoints on the measured tangent planes. Limit the lift
    # for creases cut into the palmar side of the bamboo grip.
    d=points[q]-points[p]
    def project(i):
        return smooth[i]*np.sum(d*smooth[i],axis=1,keepdims=True)
    curve=.123*(project(q)-project(p))
    curve*=np.minimum(1.,.00126/np.linalg.norm(curve,axis=1,keepdims=True).clip(1.e-8))
    pos+=curve*np.minimum(region[p],region[q])[:,None]
    dense=_split_skin(points,faces,tone,uv,edge,inv,selected,pos)
    if pole is None:
        return dense
    return _supporting_hand(*dense,pole,p,q,folds)


def _skin_normals(points,faces):
    a,b,c=points[faces].transpose(1,0,2)
    normal=np.cross(b-a,c-a)
    normal/=np.linalg.norm(normal,axis=1,keepdims=True).clip(1.e-12)
    smooth=np.zeros_like(points)
    for index in faces.T:
        np.add.at(smooth,index,normal)
    return smooth/np.linalg.norm(smooth,axis=1,keepdims=True).clip(1.e-9)


def _skin_edges(points,faces):
    smooth=_skin_normals(points,faces)
    sides=np.stack((faces,np.roll(faces,-1,axis=1)),axis=2)
    edge,inv=np.unique(np.sort(sides.reshape(-1,2),axis=1),axis=0,return_inverse=True)
    return smooth,edge,inv


def _split_skin(points,faces,tone,uv,edge,inv,selected,pos):
    """Split selected edges on both adjacent faces, retaining UV cuts."""
    p,q=edge[selected].T
    indices=np.full(len(edge),-1,'i')
    indices[selected]=len(points)+np.arange(len(p))
    mids=indices[inv.reshape(-1,3)]
    # Rotate the same split for triangles with one or two divided sides.
    # Select corner UVs from the original face to retain texture seams.
    ids=np.hstack((faces,mids))
    texture=np.concatenate((uv,(uv+np.roll(uv,-1,axis=1))*.5),axis=1)
    patterns={
        0:((0,1,2),),
        1:((0,3,2),(3,1,2)),
        2:((1,4,0),(4,2,0)),
        4:((2,5,1),(5,0,1)),
        3:((3,1,4),(0,3,4),(0,4,2)),
        5:((5,0,3),(2,5,3),(2,3,1)),
        6:((4,2,5),(1,4,5),(1,5,0)),
        7:((0,3,5),(3,1,4),(5,4,2),(3,4,5))}
    case=(mids>=0)@np.array([1,2,4])
    triangles=[]
    paint=[]
    for k,template in patterns.items():
        fid=np.flatnonzero(case==k)
        block=np.asarray(template)
        triangles.append(ids[fid][:,block].reshape(-1,3))
        paint.append(texture[fid][:,block].reshape(-1,3,2))
    return (np.vstack((points,pos)),np.vstack(triangles),
            np.vstack((tone,.5*(tone[p]+tone[q]))),np.vstack(paint))


def _supporting_hand(points,faces,tone,uv,pole,p,q,folds):
    """Model the outer hand in the fitted grip. Preserve the bearing pads."""
    raw,_,_,guides,_=palm()
    origin,forward,dorsal=pole
    def free(pos):
        # Protect the bamboo and the first few millimetres of soft pad.
        section=(pos-origin)@np.array((forward,dorsal)).T
        distance=np.linalg.norm(np.maximum(0.,np.abs(section)-[.0116,.0284]),axis=1)
        return ease((distance-.0057)/.0062)
    # Carry undeformed coordinates and digital weights through both
    # refinements. Store weighted offsets to keep each web continuous.
    rays=bind()[1][1:]
    field=np.zeros((len(points),3+4*len(rays)))
    field[:len(raw),:3]=raw
    field[len(raw):,1]=-.1
    for j,(ids,w,s,u,v,_) in enumerate(rays):
        field[ids,3+4*j:7+4*j]=w[:,None]*np.stack((np.ones_like(w),s,u,v),axis=1)
    field[-len(p):]=.5*(field[p]+field[q])
    # Ease the hollow between the back of the hand and the radius. The
    # arm and its wrist rim stay fixed through both refinements.
    x,z,y=field.T[:3]
    zone=ease((z-.002)/.031)*ease((.096-z)/.027)*ease((.006-y)/.015)
    zone*=ease((x+.043)/.023)*free(points)
    rows,cols=faces.ravel(),np.roll(faces,-1,axis=1).ravel()
    for _ in range(4):
        weights=1./np.linalg.norm(points[cols]-points[rows],axis=1).clip(.0001)
        sums=np.bincount(rows,weights)
        avg=np.stack([np.bincount(rows,weights*d[cols])/sums for d in points.T],axis=1)
        points+=.43*zone[:,None]*(avg-points)
    # Add samples over long tendon chords. Retain the original
    # vertices at the bamboo and the twenty edges of the wrist.
    for _ in range(2):
        normals,edge,inv=_skin_edges(points,faces)
        x,z,y=field.T[:3]
        exposed=ease((z+.013)/.036)*np.maximum(ease((.011-y)/.012),ease((z-.094)/.014))
        exposed*=free(points)*ease((x+.052)/.014)
        threshold=.00239-.00079*ease((z-.083)/.013)
        a,b=edge.T
        lengths=np.linalg.norm(points[a]-points[b],axis=1)
        selected=np.minimum(exposed[a],exposed[b])>.065
        selected&=lengths>np.maximum(threshold[a],threshold[b])
        a,b=a[selected],b[selected]
        chord=points[b]-points[a]
        def project(i):
            return normals[i]*np.sum(chord*normals[i],axis=1,keepdims=True)
        bow=.092*(project(b)-project(a))
        bow*=np.minimum(1.,.00053/np.linalg.norm(bow,axis=1,keepdims=True).clip(1.e-10))
        pos=.5*(points[a]+points[b])+bow*np.minimum(exposed[a],exposed[b])[:,None]
        points,faces,tone,uv=_split_skin(points,faces,tone,uv,edge,inv,selected,pos)
        field=np.vstack((field,.5*(field[a]+field[b])))
        if folds is not None:
            layer=folds[-1]
            folds[-1]=np.vstack((layer,.5*(layer[a]+layer[b])))
    safe=free(points)*ease((field[:,1]-.001)/.018)
    row,col=faces.ravel(),np.roll(faces,-1,axis=1).ravel()
    weight_edge=1./np.linalg.norm(points[row]-points[col],axis=1).clip(.0002)
    weights=np.bincount(row,weight_edge)
    def mean(v):
        return np.bincount(row,weight_edge*v[col])/weights
    relief,colour=_porter_metacarpals(field,guides,mean)
    spread=_porter_digits(field,rays,relief,colour,folds,safe)
    normals=_skin_normals(points,faces)
    delta=normals*relief[:,None]+spread[:,None]*np.cross(dorsal,forward)
    # Blend the vector displacement across short diagonals and the
    # valleys between fingers, without moving the contact patch.
    for _ in range(4):
        avg=np.stack([mean(v) for v in delta.T],axis=1)
        delta+=.43*(avg-delta)
    points+=(safe*ease((safe-.15)/.37))[:,None]*delta
    tone*=1.+safe[:,None]*colour
    return points,faces,tone,uv


def _porter_metacarpals(field,guides,mean):
    """Describe the heel, extensor tendons and their knuckles in donor space."""
    x,z,y=field.T[:3]
    back=ease((z+.01)/.027)*ease((.113-z)/.023)*ease((.004-y)/.013)
    relief=np.zeros(len(field))
    colour=np.zeros((len(field),3))
    # Extensor cords fan out from the carpus. Offset the knuckle
    # crests from the cords and let the metacarpal hollows fall between.
    for j,guide in enumerate(guides[1:]):
        phase=.73+1.47*j
        line=guide[0,0]*(.44+.55*ease((z-.011)/.081))
        line+=.00161*np.sin(48*z+phase)
        dx=x-line
        over=z-guide[0,1]+.0047+.15*dx
        head=back*np.exp(-(over/.0101)**2-(dx/.0082)**2)
        bed=back*np.exp(-((over+.0117)/.0093)**2-((dx-.007)/.0055)**2)
        track=np.exp(-(dx/.00391)**2)-.44*np.exp(-((dx+.00569)/.00366)**2)
        strand=track*back*np.exp(-((z-.057)/.0302)**2)
        relief+=(.00183+.00033*np.sin(phase))*head-.00063*bed+.00103*strand
        colour+=head[:,None]*[.062,-.011,-.043]
        colour+=strand[:,None]*[.035,.047,.053]
        colour-=bed[:,None]*[.051,.046,.042]
    outside=ease((x-.022)/.009)*ease((.014-y)/.014)
    styloid=outside*np.exp(-((z-.04)/.012)**2)
    vein=back*np.exp(-((x-.007-.24*(z-.042)-.0026*np.sin(127*z))/.0031)**2-((z-.055)/.026)**2)
    relief+=.00113*styloid+.00061*vein
    # When the little finger curls, the soft heel spreads over the
    # metacarpal. Two short oblique creases break at the bony edge.
    edge=ease((x-.023)/.011)*np.exp(-((y-.004)/.010)**2)
    heel=edge*np.exp(-((z-.062)/.020)**2)
    line=z-.075+.47*y+.00138*np.sin(356*y)
    gather=edge*(np.exp(-(line/.00192)**2)+.51*np.exp(-((line-.0051)/.00165)**2))
    relief+=.00181*heel-.00061*gather
    colour+=heel[:,None]*[.083,.017,.004]-gather[:,None]*[.143,.151,.139]
    colour+=vein[:,None]*[-.087,-.027,.019]
    # The cropped donor has areas of coarse and fine tessellation.
    # Spread the hand relief across their boundary before adding wrinkles.
    for _ in range(6):
        relief+=.56*(mean(relief)-relief)
    # A broad crease on the outside of the heel is interrupted by
    # the tendon. Only the loaded hand develops this short skin fold.
    split=z-.046-.54*y+.00181*np.sin(243*y+.29)
    hollow=edge*np.exp(-(split/.00165)**2)
    relief-=.00043*hollow
    colour-=hollow[:,None]*[.121,.146,.155]
    return relief,colour


def _porter_digits(field,rays,relief,colour,folds,safe):
    """Shape each extensor surface and widen the little finger beside the nail."""
    spread=np.zeros(len(field))
    # Flatten the shafts, retain the separate joint heads and let each
    # crease die out over the lateral ligament, short of the bearing pad.
    for j,(_,_,_,_,_,st) in enumerate(rays):
        weight,s,u,d=field[:,3+4*j:7+4*j].T
        s,u,d=(v/weight.clip(1.e-7) for v in (s,u,d))
        phase=1.61*j+.7
        flank=ease((u-.0013)/.0047) if j==3 else 0.
        top=ease((.00082-d)/.0059)
        outer=np.maximum(top,.89*flank*ease((.004-d)/.0046))
        root=ease((s+.003)/.014)*ease((weight-.17)/.61)
        exposed=outer*root*ease((st[2]+.009-s)/.006)
        track=s+.00114*np.sin(247*u+phase)-.00048*np.sin(429*u-.57*phase)
        a=track-st[1]
        b=track-st[2]
        pip=np.exp(-(a/.00558)**2)
        dip=np.exp(-(b/.00437)**2)
        shaft=np.exp(-((s-.54*st[1])/.0066)**2)
        hollow=np.exp(-((s-.5*(st[1]+st[2]))/.0054)**2)
        sway=.71+.24*np.cos(225*u+phase)+.12*np.sin(2.19*phase+145*s)
        crown=(.00173,.00137,.00187,.00157)[j]
        relief+=exposed*sway*(crown*pip+.00146*dip-.00169*shaft-.00128*hollow)
        taper=root*ease((.005-d)/.005)*ease((st[2]+.002-s)/.005)
        relief-=taper*np.minimum((u/.009)**2,1.)*(.00023*shaft+.00037*hollow)
        # A short arc at the palm end of each stretched ligament. It
        # vanishes in the web between fingers.
        arch=s-.0076-.00135*np.sin(218*u+phase)-.23*d
        wave=np.exp(-(arch/.00112)**2)
        ridge=np.exp(-((arch-.00195)/.00128)**2)
        curl=exposed*(.6+.36*np.sin(335*u+phase))
        relief+=curl*(.00019*ridge-.00024*wave)
        colour+=(curl*(.83*ridge-wave))[:,None]*[.132,.154,.163]
        # The collateral ligaments fan along the sides, where the skin
        # folds run obliquely towards the pad under the first phalanx.
        if j==3:
            side=flank*ease((weight-.36)/.54)*ease((.0044-d)/.0057)
            lig=side*np.exp(-((s-.0108)/.0107)**2-((d+.0028+.17*(s-.011))/.0028)**2)
            pinch=side*np.exp(-((s-.004-.39*d)/.00144)**2)
            pocket=side*np.exp(-((s-.0098)/.0069)**2-((d+.0004)/.0021)**2)
            relief+=.00087*lig-.00041*pinch-.00074*pocket
            colour+=lig[:,None]*[.102,.110,.092]-(pinch+.58*pocket)[:,None]*[.139,.149,.151]
        # Short paired folds and a lighter ridge. Spacing varies with
        # the width of the joint, most on the little finger.
        curve=a+.00084*np.cos(391*u+phase)+.00031*np.sin(681*u+phase)+.22*d
        centre=np.exp(-((curve-.00065)/.00059)**2)
        second=np.exp(-((curve+.00292+.00037*np.sin(342*u))/.00057)**2)
        thin=np.exp(-((b+.00124-.00078*np.sin(381*u+phase)-.19*d)/.00061)**2)
        grain=.65+.23*np.sin(394*u+phase)-.10*np.cos(712*u-phase)+.11*np.sin(681*d-phase)
        crimp=exposed*grain*(centre+.61*second+.69*thin)
        rim=exposed*grain*np.exp(-((curve-.00186)/.00099)**2)
        relief+=.00021*rim-.00036*crimp
        colour+=rim[:,None]*[.102,.126,.133]
        colour-=crimp[:,None]*[.221,.252,.262]
        colour+=(exposed*(pip+.68*dip))[:,None]*[.059,-.027,-.055]
        # The pad spreads next to the nail. A shallow sidewall separates
        # it from the trimmed edge and leaves the free end in the light.
        plate,cut,tip=nail_field(j+1,s,u,d,st[-1])
        pad=root*(1.-plate)*np.exp(-((s-st[-1]+.0058)/.0059)**2)
        pad*=np.maximum(.46*top,.73*flank)
        if j==3:
            # The short nail shows edge-on. Ease out the loaded pad on
            # the free side, leaving its point against the pole fixed.
            wall=np.exp(-((u-.00379-.00045*np.cos(453*s))/.00086)**2)
            wall*=root*ease((-d+.00037)/.0045)*np.exp(-((s-st[-1]+.0098)/.0059)**2)
            bulb=flank*root*np.exp(-((s-st[-1]+.0051)/.0053)**2)
            rolled=root*np.exp(-((s-st[-1]+.0079)/.0069)**2)
            lip=rolled*np.exp(-((u-.0028)/.00129)**2)*ease((-d-.0008)/.0028)
            relief+=.00047*pad+.00016*root*tip+.00027*lip-.00013*wall
            colour+=lip[:,None]*[.131,.219,.256]
            spread+=.00084*bulb-.00045*wall
            colour+=bulb[:,None]*[.114,.039,.023]-wall[:,None]*[.237,.194,.151]
        colour+=pad[:,None]*[.047,-.041,-.046]
        colour+=(root*(.85*plate+.47*tip-.67*cut))[:,None]*[.121,.196,.198]
        tint=np.sin(313*s+.88*np.sin(367*u+phase))+.63*np.cos(647*s+194*d+phase)
        colour+=(tint*exposed)[:,None]*[.026,.032,.033]
        if folds is not None:
            gate=exposed*(.42+.32*grain)*ease((st[2]+.0058-s)/.0055)
            folds[-1][:,1]=np.maximum(folds[-1][:,1],gate*safe)
    return spread
