"""Fitted upper garments. All dimensions are in actor-local metres."""
from math import pi,tau,sin,cos
import numpy as np

def coat_sleeve(pattern,shoulder,elbow,wrist,side):
    """Cut a continuous sleeve, turned up inside the cuff at the wrist."""
    from street_cloth import unit,wave,INK
    a,b,c=map(np.asarray,(shoulder,elbow,wrist))
    u,v=unit(b-a),unit(c-b)
    upper,lower=np.linalg.norm(b-a),np.linalg.norm(c-b)
    seed=pattern.seed+side*.861
    n=len(pattern.armholes[side][0])
    phi=np.arange(n)[None,:]*tau/n
    # Negative distances are above the elbow. The topmost edge is
    # buried in the shoulder panel, far from the visible top seam.
    distances=np.array([-upper-.055,-upper-.045,-upper-.030,-upper-.016,
                        -upper+.004,-upper+.025,-upper+.051,-upper+.083,
                        -.136,-.083,-.032,.003,.049,.094,lower*.653,
                        lower*.865,lower*.932,lower*.964,lower*.973,lower*.978])
    sizes=np.array([.014,.035,.049,.058,.063,.067,.065,.0615,.059,.056,
                    .057,.055,.053,.051,.048,.0456,.0457,.0467,.046,.0437])
    assert (np.diff(distances)>0).all(),(side,distances)
    d=np.unique(np.r_[distances,np.linspace(distances[0],distances[-1],
                                           85 if pattern.high else 43)])[:,None]
    # Round out the elbow crease across a short quadratic transition.
    reach=.073
    k=np.clip((d+reach)/(2*reach),0.,1.)
    mid=b+d*u+(v-u)*(reach*k*k+np.maximum(0.,d-reach))
    tangent=unit((1.-k)*u+k*v)
    cross=unit(np.array([1.,0.,0.])-tangent*tangent[:,0,None])
    normal=np.cross(tangent,cross)
    x,y=np.cos(phi),np.sin(phi)
    lateral=x*side
    taper=1.-np.clip((d+upper+.042)/.121,0,1)
    taper=taper*taper*(3-2*taper)
    centre=mid-taper*np.array([.019*side,.0042,.010])
    # Broad fullness on the outside of the bend, fan-shaped compression
    # over the hollow of the front panel. The front seam is not vertical.
    seam=phi-.81-.49*side+.51*d+.025*cos(seed)
    line=np.exp(-((1.-np.cos(seam))/.008)**2)
    front=np.clip(.67+y*.81,0.,1.)
    outer=np.clip(.46-y*.56,0.,1.)
    pad=np.exp(-((d+.007-.017*lateral)/.066)**2)
    drag=np.exp(-((d+upper-.068)/.067)**2)
    field=.00235*np.cos(3*phi+seed+.83*d)+.0017*np.sin(5*phi+5.2*d+.87*seed)
    field+=.0019*np.cos(6*phi-3.7*d+seed)*np.exp(-((d-.116)/.21)**2)
    field+=.0037*outer*pad-.0022*pad*y
    field+=.0041*drag*wave((y+.37*lateral+.29-.78*drag)/.31)
    for j in range(4):
        h=d+.074-.036*j+.013*sin(seed+j+.281*j*j)
        h=h+.028*np.sin(phi+.54*j+side*.35)+.017*np.cos(phi*2+.43*j+seed)
        zone=.76+.31*np.sin(phi+.53*seed+.85*j)
        field+=front*zone*(.00385+.00162*cos(seed+.48+2.87*j)-.00043*j)*wave(h/(.014+.002*sin(seed+j)))
    tail=np.clip((d-.125)/.072,0.,1.)
    armhole=np.exp(-((d+upper+.009-.020*y+.027*lateral)/.0049)**2)
    field=field*(1.-.73*taper)*(1.-.62*tail)+.0013*line-.00134*armhole
    r=np.interp(d,distances,sizes)+field
    h=r*(1.068+.086*np.clip(-(d+.041)*5.,0.,1.))
    p=centre[:,None,:]+(r*x)[...,None]*cross[:,None,:]+(h*y)[...,None]*normal[:,None,:]
    p[:,:,2]-=.021*taper*np.maximum(0.,lateral)**1.53
    p+=v[None,None,:]*(tail*(.0011*np.sin(3*phi+seed)+.0027*lateral-.0015*y))[...,None]
    gain=1.+np.clip(9.8*field,-.068,.079)-.055*armhole-.028*line
    # Turn the cuff back inside along the final few millimetres. Its
    # opening leaves just the shirt linen exposed under the jacket.
    edge=centre[-1]
    end=edge+(p[-1]-edge)*.963
    p=np.concatenate((p,end[None,:,:]-.00043*v,end[None,:,:]-.009*v))
    gain=np.vstack((gain,gain[-1]*.96,gain[-1]*.84))
    pattern.armholes[side][1]=pattern.vcount
    offset=np.searchsorted(d[:,0],.134-upper)
    pattern.sheet(p[offset:],gain[offset:,...,None]*pattern.coat,cap=False)
    if pattern.high:
        # Three horn buttons stitched onto the underside of the vent.
        for j in range(3):
            y0=lower*.895-.014*j
            i=np.abs(d[:,0]-y0).argmin()
            idx=(n//2 if side<0 else 0)-3
            delta=unit(p[i,idx]-centre[i])
            pos=p[i,idx]
            pattern.cord(pos+np.array([-.001,.00041,.00179,.0022])[:,None]*delta,
                         [.0038,.0056,.0053,.0042],INK*1.3,'hide',10)


def shoulder_towel(pattern,shell,linen):
    """Drape one folded strip from the chest over the shoulder to the back."""
    d=pattern.d
    seed=pattern.seed
    centre=np.array([d['lean'],d['sh']-.060])
    # Cut vertical sections from the actual jacket. Intersect the mesh
    # in both directions, including the steep turns over the shoulder.
    a=np.concatenate((shell.reshape(-1,3),shell[1:].reshape(-1,3)))
    b=np.concatenate((np.roll(shell,-1,axis=1).reshape(-1,3),shell[:-1].reshape(-1,3)))
    u=np.linspace(-1.,1.,15)
    x=-.112+.0265*u+.0036*np.sin(seed)
    t=np.linspace(0.,1.,61)[:,None]
    angle=-2.573+4.954*t+.016*np.cos(seed)+(.021-.083*t)*u
    q=np.empty((len(t),len(x),3))
    for j,at in enumerate(x):
        hit=(a[:,0]<at)!=(b[:,0]<at)
        ab=b[hit]-a[hit]
        points=(a[hit]+((at-a[hit,0])/ab[:,0])[:,None]*ab)[:,1:]-centre
        phi=np.arctan2(points[:,0],points[:,1])
        order=np.argsort(phi)
        q[:,j,0]=at
        q[:,j,1:]=np.stack([np.interp(angle[:,j],phi[order],row[order])
                            for row in points.T],axis=-1)+centre
    for _ in range(7):
        q[1:-1]+=.205*(q[:-2]+q[2:]-2.*q[1:-1])
    # Bunch the pile over the shoulder and ease it on the two hanging
    # ends. A narrower longitudinal ridge catches the side light.
    f=np.gradient(q,axis=0)
    normal=np.stack((0.*f[:,:,0],-f[:,:,2],f[:,:,1]),axis=-1)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True).clip(1.e-7)
    fold=.00251*np.sin(4.7*u+.831*seed+1.38*t)+.00141*np.sin(10.67*u+.89*seed-1.54*t)
    crown=np.exp(-((t-.5)/.143)**2)
    lift=.0113+fold*(1.-.25*crown)+.00133*np.cos(5.1*u+13.1*t+seed)
    lift+=.0029*np.exp(-((t-.038)/.135)**2)
    # Compress the terry over the top of the shoulder. The outside
    # edge yields to the sleeve instead of holding a stiff arch.
    lift-=np.exp(-((t-.52)/.067)**2)*(.0035+.00117*u*u)
    lift=np.maximum(lift,.00661)
    face=q+lift[...,None]*normal
    reverse=face-.00272*normal
    cloth=np.concatenate((face,reverse[:,::-1]),axis=1)
    pattern.sheet(cloth,linen*(.915+.029*sin(seed)),folded=True)
    for end in (face[0],face[-1]):
        pattern.cord(end,.00151,linen*.859)
    for edge in (face[:,0],face[:,-1]):
        pattern.cord(edge,.00066,linen*.903)


def workshirt(pattern,front,dims,relief,waist,shell):
    """Stand collar, shoulder towel, placket and cinch for a short work jacket."""
    from street_cloth import INK,LINEN
    d=pattern.d
    coat=pattern.coat
    sh,lean=d['sh'],d['lean']
    seed=pattern.seed
    n=48 if pattern.high else 30
    linen=LINEN*.91 if d['role'] in ('worker','builder','sugar') else coat*.955
    def panel(points,tone,thick=.0011):
        # Closed fold of cloth with the tucked edge a little farther in.
        back=points[:,::-1,:]+[0.,thick,-.00071]
        pattern.sheet(np.concatenate((points,back),axis=1),tone)
    # Each strip lies on the same chest contour as the garment below.
    # Keep the small pleat beside the stitch rather than over the button.
    z=np.linspace(waist-.020,sh+.043,51)[:,None]
    u=np.linspace(-1,1,9)[None,:]
    centre=.0022*np.sin(19.*z+seed)
    placket=front(centre+.0132*u,z,.0043+.00082*np.cos(6.4*u))
    panel(placket,coat*1.004)
    pattern.cord(placket[:,0],.00093,coat*.906)
    pattern.cord(placket[:,1],.00028,coat*1.14)
    for j,z0 in enumerate(np.linspace(sh+.020,waist+.026,5)):
        cx=.0022*sin(19.*z0+seed)
        p=front(cx,z0,.0052)
        pattern.cord(p+np.array([[0,.001,0],[0,-.0007,0],[0,-.0028,0],[0,-.0031,0]]),
                     [.0048,.0067,.0065,.0051],INK*2.55,'hide',13)
        direction=.72*j+.53*seed
        tip=.00157*np.array([cos(direction),0.,sin(direction)])
        bridge=p-[0.,.00342,0.]
        pattern.cord([bridge-tip,bridge+tip],.00061,linen*.933,'cloth')
    neckband(pattern,linen)
    for side in (-1,1):
        v=np.linspace(0.,1.,24)[:,None]
        u=np.linspace(0.,1.,11)[None,:]
        inner=.0085+.0269*v**1.13
        outer=.057+.0071*np.sin(v*pi)-.0203*v**2
        xx=side*((1-u)*inner+outer*u)
        zz=sh+.048-.0031*u-.056*v+.00067*np.sin(u*pi)*(1-v)
        pts=front(xx,zz,.0036+.0012*np.sin(u*pi)+.00056*np.sin(v*4.3))
        pts[:,:,1]+=.0049*(1.-v)**8
        panel(pts[:,::side,:],linen,.00145)
        pattern.cord(pts[:,0],.00069,linen*.934)
    if d['role'] in ('worker','builder','sugar'):
        towel=LINEN
        if d.get('quay') and d['seed']==1953:
            towel=np.array([104.,127.,139.])
        shoulder_towel(pattern,shell,towel)
    z=waist+np.array([-.041,-.039,-.036,-.016,-.013,-.011])[:,None]
    theta=np.arange(n)[None,:]*tau/n
    w,h,cx,cy=dims(z)
    ridges=relief(theta,z)
    margin=np.array([.007,.009,.010,.010,.009,.006])[:,None]
    belt=np.stack((cx+(w+margin+ridges)*np.cos(theta),cy+(h+margin+ridges)*np.sin(theta),
                   z+.0027*np.cos(2*theta+seed)),axis=-1)
    pattern.sheet(belt,INK*1.93,'hide',cap=False)
    for i in (1,4):
        pattern.cord(np.vstack((belt[i],belt[i,0])),.00081,INK*2.3,'hide')


def openings(grid,sh):
    """Two oppositely placed armscyes in the side seams of the jacket."""
    m,n,_=grid.shape
    z=grid[:,:,2].mean(1)
    floor=np.argmin(abs(z-(sh-.148)))
    top=np.argmin(abs(z-(sh+.027)))
    width=4 if n==40 else 3
    keep=np.ones((m-1,n),bool)
    rims={}
    for s in (-1,1):
        axis=0 if s==1 else n//2
        left,right=axis-width,axis+width
        keep[floor:top,np.arange(left,right)%n]=False
        # Counterclockwise on the unrolled pattern. Start on the high
        # edge of the right sleeve and the low edge of the other sleeve.
        path=[(floor,i) for i in range(left,right)]
        path.extend((j,right) for j in range(floor,top))
        path.extend((top,i) for i in range(right,left,-1))
        path.extend((j,left) for j in range(top,floor,-1))
        start=path.index((top if s==1 else floor,axis))
        loop=np.roll(path,-start,axis=0)
        ids=loop[:,0]*n+loop[:,1]%n
        # The next course in the bodice supplies a measured tangent to
        # the cloth. Do not substitute an estimated shape of the chest.
        guide=loop.copy()
        guide[:,0]+=(loop[:,0]==top).astype(int)-(loop[:,0]==floor)
        guide[:,1]+=(loop[:,1]==right).astype(int)-(loop[:,1]==left)
        rims[s]=ids,guide[:,0]*n+guide[:,1]%n
        pos=grid.reshape(-1,3)
        boundary=pos[ids].copy()
        for _ in range(5):
            boundary=.5*boundary+.25*(np.roll(boundary,-1,axis=0)+np.roll(boundary,1,axis=0))
        pos[ids]=boundary
    return np.r_[np.repeat(keep.ravel(),2),np.ones(2*(n-2),bool)],rims


def sew(pattern):
    """Add one shared edge at the yoke and one shared edge on each sleeve."""
    from street_cloth import topology
    for side,(rim,root) in pattern.armholes.items():
        count=len(rim)
        pattern.traces.append(['seam'+str(side),pattern.fcount])
        bands=15
        faces=topology(bands+2,count,True,False)
        pattern.fcount+=len(faces)
        if pattern.src is None:
            continue
        ids=np.vstack([rim,np.arange(bands*count).reshape(bands,count)+pattern.vcount,
                       np.arange(count)+root])
        pattern.joints[side]=ids
        t=np.linspace(0.,1.,bands+2)[:,None]
        a=np.arange(count)[None,:]*tau/count
        mark=.278+.073*np.sin(a+.78*side)
        fade=np.exp(-((t-mark)/.038)**2)
        facing=1.+.025*np.cos(3*a+pattern.seed+2.13*t)-.029*fade
        if pattern.suit:
            # A fine recessed topstitch and the slightly raised cloth on
            # the sleeve side. Its width varies around the armhole.
            rim_light=np.exp(-((t-mark-.056)/.040)**2)
            shade=np.exp(-((t-mark+.006)/.046)**2)
            facing+=(.067*rim_light-.168*shade)*(.83+.17*np.sin(6*a+pattern.seed))
        dye=pattern.coat*facing.ravel()[faces][:,:,None]
        tint=np.ones((len(faces),3,4),'f')
        tint[:,:,:3]=np.clip(dye,0.,255.)
        slot=np.full(len(faces),pattern.src['cloth'],dtype='i')
        u=(faces%count).astype('f')/count
        u[(np.ptp(u,axis=1)>.75)[:,None] & (u<.5)]+=1.
        # The bound rest mesh is also a valid garment before the first key.
        seed=np.concatenate([part[0] for part in pattern.sections])
        seam,q=shoulder(seed[ids[0]],seed[ids[-1]],pattern.d['arm'+str(side)],side,
                        pattern.seed,seed[pattern.yokes[side]],tailored=pattern.suit)
        # Fit the grain to the curved sleeve head before binding the pose.
        # The cap over the shoulder has a longer rise than the underarm.
        shell=np.concatenate((seam[None],q,seed[ids[-1]][None]),axis=0)
        rise=np.linalg.norm(np.diff(shell,axis=0),axis=2)
        reach=np.vstack((np.zeros(count),rise.cumsum(axis=0)))
        course=np.linalg.norm(np.roll(shell,-1,axis=1)-shell,axis=2).mean(axis=0)
        across=np.r_[0.,course.cumsum()]
        uv=np.stack((across[np.rint(count*u).astype(int)],reach.ravel()[faces]),axis=-1)/.59
        pattern.bodice[ids[0]-pattern.bodice_start]=seam
        pattern.sections.append((q.reshape(-1,3),ids.ravel()[faces],slot,tint,uv))
        pattern.vcount+=bands*count


def shoulder(rim,end,arm,side,seed,guide,*,tailored=False):
    """A curved cap spanning the actual jacket opening and posed upper arm."""
    from street_cloth import unit,wave
    count=len(rim)
    t=np.linspace(0.,1.,17)[1:-1,None]
    a=np.arange(count)[None,:]*tau/count
    # Aim the outer cloth over the deltoid. The inner half stays much
    # shorter, as it turns under the arm and folds into the side seam.
    up=.5+.5*side*np.cos(a)
    arc=up**1.31
    length=np.linalg.norm(end-rim,axis=1)[None,:]
    sleeve=unit(np.subtract(arm['elbow'],arm['shoulder']))
    c=rim.copy()
    c[:,0]+=side*((.085*arc+.014*up)*np.clip(length/.112,0.,1.)).ravel()
    c[:,1]-=(.016*np.sin(a)*up).ravel()
    c[:,2]-=(.036*arc+.011*up+.018*(1.-up)).ravel()
    d=end-sleeve*(.009+.113*arc+.018*up).reshape(-1,1)
    d[:,0]+=(.014*side*arc).ravel()
    P=lambda w:w[:,:,None]
    q=P((1.-t)**3)*rim+P(3*t*(1.-t)**2)*c+P(3*t*t*(1.-t))*d+P(t**3)*end
    # The pocket of cloth inside the armpit follows a shorter ruled path.
    under=(1.-np.clip((up-.05)/.40,0.,1.))**1.39
    straight=P(1.-t)*rim+P(t)*end
    q+=(straight-q)*P(under)
    q[:,:,0]+=side*.0119*under*np.sin(pi*t)**.694
    seam=t-.285-.073*np.sin(a+.78*side)
    tension=.00193*np.sin(3*a+seed+.77*t)+.00127*np.cos(a*6-2.1*t)
    tension+=.0039*wave((t-.57+.33*np.cos(a)+.082*side)/.142)*np.sin(a)**4
    tension-=.00059*np.exp(-(seam/.077)**2)
    bias=tension*np.sin(pi*t)**.8
    q[:,:,0]+=bias*np.cos(a)
    q[:,:,1]-=bias*np.sin(a)
    q[:,:,2]+=bias*arc
    # Remove a sharp ridge where the armscye changes grain direction.
    strength=np.sin(pi*t)[:,:,None]**.38
    for _ in range(8):
        q+=.41*strength*(.5*(np.roll(q,-1,axis=1)+np.roll(q,1,axis=1))-q)
    # A pressed seam has finite curvature. Ease several courses of
    # the two fitted panels together, in proportion to their spacing.
    # The endpoints at the wrist side and the bodice remain fixed.
    stack=np.concatenate([guide[None],rim[None],q[:9]])
    step=np.linalg.norm(np.diff(stack,axis=0),axis=2)[:,:,None]
    ratio=step[:-1]/np.maximum(step[:-1]+step[1:],.0001)
    roll=np.arange(9)[:,None,None]/9.
    gain=.73*(1.-roll**2)*np.clip((up[:,:,None]-.051)*4.,.0,1.)
    for _ in range(14):
        center=stack[1:-1]
        along=stack[:-2]+(stack[2:]-stack[:-2])*ratio
        across=.5*(np.roll(center,1,axis=1)+np.roll(center,-1,axis=1))
        center+=gain*(.884*along+.116*across-center)
    q[:8]=stack[2:-1]
    if tailored:
        # Set the seam after smoothing the cap. End the short tension
        # folds above the underarm, leaving both shared rims untouched.
        pull=.00223*np.exp(-((seam-.052)/.047)**2)-.00193*np.exp(-(seam/.042)**2)
        pull+=.00254*wave((t-.482-.186*np.sin(a+.35*side))/.102)*np.sin(a)**4
        pull+=.00173*wave((t-.714+.171*np.cos(a+.84*side))/.088)*np.sin(a)**4
        pull*=np.clip((up-.102)/.37,0.,1.)*np.sin(pi*t)**.47
        pull*=.81+.19*np.cos(4.*a+.13*seed)
        q[:,:,0]+=pull*np.cos(a)
        q[:,:,1]-=pull*np.sin(a)
        q[:,:,2]+=pull*arc
    return stack[1],q


def settle_coat(points,body,joint,sleeve,centre,torso,side,swing):
    """Let the clerk's coat hang from the neck and follow the arm swing."""
    from grasp import ease
    # Work on the sewn garment in the frame of the ribs. Both boundary
    # rings already belong to the panels, so move each stitch only once.
    ids=np.concatenate((body,joint[1:-1].ravel(),sleeve))
    x,y,z=((points[ids]-centre)@torso).T
    x=side*x
    h=-z
    keep=(x>.116)&(h<.265)
    x,y,h=x[keep],y[keep],h[keep]
    cap=ease((x-.116)/.109)*ease((.171-h)/.139)
    drop=(.015+.0034*swing+.001*side)*cap
    trail=.0065*swing*cap
    # Draw the upper sleeve towards the side seam. Ease the jacket and
    # sleeve together inside the armhole, fading out before the elbow.
    outer=.010*ease((x-.138)/.102)
    turn=ease((h-.083)/.050)*ease((.245-x)/.058)*ease((x-.116)/.030)
    inner=.018*np.tanh((x-.151-side*.004)*.47/.018)
    draw=ease((.265-h)/.109)*(outer+turn*(inner-outer))
    # Leave the breast pocket and its stitched welt on the chest.
    pocket=ease((h-.073)/.034)*ease((.149-h)/.020)
    pocket*=ease((-y-.010)/.057)*ease((.170-x)/.032)
    shift=np.stack((-side*draw,trail,-drop),axis=1)
    points[ids[keep]]+=(shift*(1.-pocket)[:,None])@torso.T


def neckband(pattern,linen):
    # Interpolate the actual yoke before curling the band over the top.
    # A narrow welt hides the join. The crown dips to the centre front.
    base=pattern.neckline
    sh,lean=pattern.d['sh'],pattern.d['lean']
    n=len(base)
    opening=.023 if pattern.d['role']=='merchant' else .017
    theta=np.linspace(-pi/2+opening,1.5*pi-opening,2*n+1)
    x,y=np.cos(theta),np.sin(theta)
    grid=np.arange(n+1)*tau/n
    edge=np.column_stack([np.interp(theta%tau,grid,np.r_[v,v[0]]) for v in base.T])
    rise=.0056*y+.0012*np.cos(3*theta+.731*pattern.seed)
    high=pattern.d['role'] in ('student','police')
    tip=np.clip(abs(x)*13,0.,1.)**.68
    bow=.0013*np.cos(3*theta+pattern.seed)+.0009*np.sin(5*theta+.75)
    neck=.089 if high else .074
    turn=.006 if high else .0035
    rim=np.column_stack(((.065+bow)*x,lean-.007+(.071+bow)*y,
                         sh+neck+rise-turn*(1.-tip)*np.maximum(0.,-y)))
    if pattern.d['role']=='student':
        # The head leans forward from the upper back. Bring the back of
        # the stand in toward the nape and lower its ends below the chin.
        back=np.clip(y,0.,1.)
        front=np.clip(-y,0.,1.)
        rim[:,1]-=.0143*back**1.52+.0021*front
        rim[:,2]-=.0041*front**2+.00116*np.cos(2*theta+.316)
        rim[:,0]+=.00087*back*np.cos(5*theta+pattern.seed)
    if pattern.d['seed']==2640:
        # The bowed merchant's collar sits close at the sides already.
        # Follow the throat and nape without narrowing the lateral stay.
        rim[:,1]+=.00785*np.maximum(0.,-y)**1.87-.00446*np.maximum(0.,y)**1.78
        rim[:,2]+=.00079*np.sin(4.3*theta+pattern.seed)
    levels=[]
    outward=np.column_stack((x,y,0.*x))
    for u,lift in ((-.14,-.002),(0.,.0017),(.063,.0022),(.148,.0011),
                   (.36,.00067),(.72,.00074),(.95,.00064),(1.,0.)):
        if high:
            wr=.00079*np.sin(4*theta+.63*pattern.seed+u*1.28)
            wr+=.00056*np.cos(7*theta+.52*pattern.seed-1.34*u)
            lift+=np.sin(pi*np.clip(u,0.,1.))*wr[:,None]
        levels.append((1.-u)*edge+u*rim+lift*outward)
    levels.extend([rim-.0013*outward-[0,0,.0002],rim-.0028*outward-[0,0,.0024],
                   .65*edge+.35*rim-.006*outward])
    band=np.array(levels)
    pattern.sheet(band,linen,closed=False,cap=False)
    pattern.cord(band[2],.00078,linen*.825)
    pattern.cord(band[6],.00061,linen*.95)
    for side in (0,-1):
        pattern.cord(band[:,side],.00088,linen*.916)


def fasteners(pattern,front,hem,waist):
    """Cut a curved, bound overlap on the same fabric as the tunic."""
    from street_cloth import LINEN,BRASS,INK
    d=pattern.d
    sh=d['sh']
    chest=sh-.105
    cloth=pattern.coat
    uniform=d['role'] in ('police','student')
    neckband(pattern,cloth*.963+LINEN*.037 if uniform else cloth*.86+LINEN*.14)
    # Extend the inner flap behind the slight opening in the neckband.
    a=np.linspace(-.203,.141,14)[None,:]
    t=np.linspace(0.,1.,11)[:,None]
    r=.067+.00081*np.sin(a*9)-.003*t
    under=np.stack((r*np.sin(a),d['lean']-.005-r*np.cos(a),
                    sh+.034+(.045 if uniform else .032)*t+0.*a),axis=-1)
    pattern.sheet(under,cloth*.83,closed=False,cap=False)
    def folded(x,z,w,amount,dye):
        u=np.linspace(-1.,1.,9)[None,:]
        depth=amount+.00093*np.cos(u*pi*.81)
        face=front(np.asarray(x)[:,None]+w*u,np.asarray(z)[:,None],depth)
        reverse=face[:,::-1,:]+np.array([0.,.0029,-.00027])
        pattern.sheet(np.concatenate([face,reverse],axis=1),dye)
        return face
    if not uniform:
        # An asymmetric binding and three soft fasteners. The old ribbon
        # followed the coarse proxy underneath the fitted upper body.
        t=np.linspace(0.,1.,88)
        z=sh+.047-(sh+.047-waist)*t
        x=np.interp(z,[waist,chest-.106,chest-.067,chest,sh-.065,sh+.026,sh+.047],
                    [-.105,-.103,-.081,-.013,.018,.054,.047])
        for _ in range(9):
            x[1:-1]=.5*x[1:-1]+.25*(x[2:]+x[:-2])
        panel=folded(x,z,.006,.0027,cloth*.946)
        pattern.cord(panel[:,0],.00087,cloth*.783)
        pattern.cord(panel[:,-1],.00059,cloth*1.044)
        for i in range(3):
            h=chest-.083*i
            center=np.interp(h,z[::-1],x[::-1])
            t=np.linspace(-1.,1.,22)
            q=front(center+.019*t,h+.0013*t,.0043+.0015*np.cos(t*pi))
            pattern.cord(q,.00183,cloth*1.069)
            pattern.cord(q[8:13],.00264,cloth*1.041)
        if d['seed']%2:
            lo,hi=pattern.parts['body']
            pattern.keep('body',hi-lo-2)
        return
    t=np.linspace(0.,1.,91)
    z=hem+.013+(sh+.046-hem-.013)*t
    placket=folded(.0029+.0015*np.sin(t*9),z,.014,.00221,cloth*.988)
    pattern.cord(placket[:,0],.00073,cloth*.811)
    for h in np.linspace(hem+.062,sh+.024,5):
        base=front(.001,h,.0037)
        pattern.cord([base,base+[0.,-.0016,0.],base+[0.,-.0044,0.],base+[0.,-.0051,0.]],
                     [.0066,.0084,.0077,.0046],BRASS,'metal',20)
    for side in (-1,1):
        t=np.linspace(0.,1.,24)
        x=np.full_like(t,side*.092)
        edge=chest-.108+.102*t
        pocket=folded(x,edge,.0358,.00273,cloth*.977)
        for j in (0,-1):
            pattern.cord(pocket[:,j],.00064,cloth*.89)
        t=np.linspace(-1.,1.,31)
        pattern.cord(front(side*.092+.036*t,chest-.02-.003*(1.-t*t),.0044),.00138,cloth*.833)


def blouse(pattern,front,dims,relief,waist):
    # A folded linen collar over the bodice. Tucked edges have thickness
    # and follow the moving chest all the way from shoulder to placket.
    from street_cloth import LINEN
    sh=pattern.d['sh']
    seed=pattern.seed
    linen=.87*LINEN+.13*pattern.coat
    neckband(pattern,linen)
    v=np.linspace(0.,1.,41)[:,None]
    u=np.linspace(0.,1.,11)[None,:]
    centre=.0016*np.sin(v*3.+seed)
    placket=front(centre+.017*(u-.5),sh+.053-v*(sh+.053-waist),.0036+.0013*np.sin(u*pi))
    pattern.sheet(placket,pattern.coat*.984,closed=False,cap=False)
    pattern.cord(placket[:,0],.00077,pattern.coat*.851)
    for j in (19,24,29,34):
        at=placket[j,5]
        button=at+np.array([(0.,.001,0.),(0.,-.001,0.),(0.,-.0022,0.),(0.,-.003,0.)])
        pattern.cord(button,[.0047,.0062,.0062,.0046],linen*.93,'hide',14)
        pattern.cord(button[-1]+np.array([(-.0015,-.00022,0.),(.0015,-.00022,0.)]),.00053,pattern.coat)
    for side in (-1,1):
        # The two points end on opposite sides of the opening.
        inside=.014+.032*(1.-v)**1.56+.012*np.sin(pi*v)-.011*v
        width=.037*np.sqrt(1.-v*.993)+.007*np.sin(pi*v-.22)
        x=side*(inside+width*u)
        z=sh+.049-.154*v-.011*u*(1.-v)**2+.0083*u**2*v+.0017*np.sin(pi*u)
        xyz=front(x,z,.0046+.0018*np.sin(pi*u)+.0012*np.cos(2*pi*v+.6*seed+side))
        xyz[:,:,1]+=.0049*(1.-v)**9
        back=xyz[:,::-1,:]+[0.,.0021,-.00049]
        layer=np.concatenate((xyz,back),axis=1)[:,::-side,:]
        pattern.sheet(layer,linen)
        pattern.cord(xyz[:,0],.00094,linen*.931)
        pattern.cord(xyz[:,-1],.00087,linen*.873)
        pattern.cord(xyz[:,1],.00033,linen*1.039)
    n=64
    a=np.arange(n)[None,:]*tau/n
    z=waist+np.array([-.003,0.,.002,.009,.021,.036,.038,.04])[:,None]
    w,h,cx,cy=dims(z)
    w0=relief(a,z)+.0073
    x=cx+(w+w0)*np.cos(a)
    y=cy+(h+w0)*np.sin(a)
    z=z+.0021*np.cos(a*3+seed)
    band=np.stack((x,y,z),axis=-1)
    pattern.sheet(band,pattern.coat*.736)
    pattern.cord(np.vstack((band[-2],band[-2,0])),.00092,pattern.coat*.894)


def tie_knot(pattern,lean,sh,tie):
    # Cross-sections (rise, half-width, depth, offset) in millimetres.
    # Round the two turns while preserving the narrow shadow at the base.
    controls=np.array([(-8,8.3,1.8,100.3),(-2,8.5,3.7,104.1),(4,8.1,4.8,108.4),
        (8,8.8,6.1,107.8),(16,10.1,6.9,105.2),(24,12.9,7.7,101.4),
        (34,16.9,8.45,95.7),(39,17.4,8.6,92.5),(42,16.9,8.2,91.1),
        (44,15.7,7.3,89.8),(45.1,13.6,5.2,87.9),(45.6,10,3.4,85.7),
        (45.9,5.7,1.9,83.0),(46.1,2.,1.,81.6)],float)*.001
    p=np.arange(len(controls))
    a=np.linspace(0,len(p)-1,(len(p)-1)*4+1)[:,None]
    i=np.minimum(a.ravel().astype(int),len(p)-2)
    t=a-i[:,None]
    d=np.gradient(controls,axis=0)
    rows=controls[i]+(controls[i+1]-controls[i])*t*t*(3-2*t)+t*(1.-t)*((1.-t)*d[i]-t*d[i+1])
    z,r,h,offset=np.split(rows,4,axis=1)
    theta=np.arange(72)[None,:]*tau/72
    x,y=np.cos(theta),np.sin(theta)
    skew=.86*np.sin(.72*pattern.seed)+.21
    lean_side=.00047*np.sin(pattern.seed*.3)+(.028-z)*.097*skew
    h*=1.+.061*cos(pattern.seed)
    r*=1.+.078*sin(pattern.seed)
    face=np.maximum(0.,-y)**2
    dimple=.00183*np.exp(-((x+.195+.082*np.cos(109*z))/.302)**2-((z-.011)/.0084)**2)
    return_edge=z-.0287-.0059*skew*x-.0011*x*x
    crease=np.exp(-(return_edge/.00273)**2)
    roll=np.exp(-((return_edge+.00436)/.00453)**2)
    fold=.00086*crease-.00124*roll
    fold+=.00038*np.sin(6.1*x+z*87.+pattern.seed)*np.exp(-((z-.019)/.019)**2)
    dimple+=face*fold
    xx=lean_side+r*x-.00065*y
    yy=lean-offset+h*y+dimple*np.maximum(0.,-y)
    zz=sh+z+.00207*x*skew+.00049*y+.00139*np.clip((z-.037)/.009,0.,1.)+.00073*np.sin(2.*theta+.17)*np.exp(-((z-.017)/.017)**2)
    tint=1.039-.066*np.exp(-((z-.0028-.0029*x)/.0026)**2)
    tint+=face*(-.076*crease+.020*roll+.016*np.cos(41.*x+117.*z))
    tint+=.029*np.cos(2.*theta+61.*z+pattern.seed)
    pattern.sheet(np.stack((xx,yy,zz),axis=-1),np.broadcast_to(tint,xx.shape)[...,None]*tie)
