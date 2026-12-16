"""Split bamboo, woven hampers and suspended produce on the street actors.

The shoulder pole, its lashings and the two loads use the same attachment
frames as the walk rig. Metres are measured in each actor's local space.
"""
from math import pi, tau, sin, cos, sqrt
from random import Random

import numpy as np


def rgb(code):
    return np.frombuffer(bytes.fromhex(code),dtype='u1').astype(float)


def hoop(cut,centre,r,depth,tone,radius=.0032,n=52,seed=0.,sag=.0013,kind='bamboo'):
    a=tau*np.arange(n+1)/n
    reach=r+.0011*np.sin(3*a+seed)+.0013*np.cos(7*a-seed)
    xyz=centre+np.stack((reach*np.cos(a),reach*np.sin(a),depth+sag*np.sin(4*a+seed)),axis=1)
    cut.cord(xyz,radius,tone,kind,n=6)


def hat(cut):
    """Retain the source face proxy but replace its solid low-poly hat."""
    d=cut.d
    first,last=cut.parts['head']
    # The proxy includes brows and hair needed by portraits.adapt. Its
    # last sweep is the hat, following 2166 face and hair triangles.
    assert last-first in (2498,2446)
    cut.keep('head',length=2166)
    base=np.array([0.,d['lean']-.032,d['sh']+.266])
    cone=(last-first==2498)
    seed=d['seed']
    n=88
    theta=tau*np.arange(n)/n
    co,si=np.cos(theta),np.sin(theta)
    if cone:
        profile=[(.027,.111),(.059,.094),(.082,.082),(.103,.062),
                 (.211,-.002),(.219,-.005),(.224,-.005),(.226,-.003),
                 (.226,.0003),(.222,.002),(.215,.0055),(.185,.021),
                 (.154,.038),(.119,.059),(.090,.078),(.065,.094),
                 (.044,.107),(.022,.118),(.011,.118),(.004,.116)]
        color=rgb('b38c4f')
    else:
        profile=[(.024,.073),(.072,.063),(.086,.046),(.095,-.003),
                 (.162,-.014),(.171,-.015),(.174,-.014),(.175,-.011),
                 (.173,-.009),(.166,-.008),(.126,-.002),(.104,.003),
                 (.094,.007),(.091,.014),(.087,.043),(.083,.064),
                 (.079,.074),(.071,.082),(.051,.084),(.023,.082),(.009,.080)]
        color=rgb('bea475')
    def row(r,z,az=theta):
        t=(r/.226)**1.72
        delta=t*(.0014*np.sin(4*az+seed)+.0012*np.cos(7*az+.5))
        wobble=t*(.0051*np.sin(2*az+.5)+.0038*np.sin(3*az+seed)+.0008*np.cos(14*az))
        xx,yy=(r+delta)*np.cos(az),(r*(1. if cone else 1.102)+delta)*np.sin(az)
        return base+np.stack((xx,yy,z+wobble+.024*xx-.021*yy),axis=-1)
    shape=np.asarray([row(*level) for level in profile])
    gain=.99+.051*np.cos(32*theta)+.056*np.sin(7*theta+seed)
    shade=np.ones(len(profile))
    shade[:5]=(.67,.77,.83,.81,.77)
    shade[5:8]=(.711,.771,.934)
    cut.sheet(shape,shade[:,None,None]*gain[None,:,None]*color,'bamboo')
    # Interleave fine horizontal courses with lengthwise splints. Their
    # support follows the varying slope rather than cutting across it.
    outside=profile[9:]
    def at(t):
        j=min(int(t),len(outside)-2)
        return [a+(b-a)*(t-j) for a,b in zip(outside[j],outside[j+1])]
    # Press both courses of straw under the crown ribbon. Its lower
    # edge flares slightly where the weave turns over the brim.
    def under(z):
        return 0. if cone else min(1.,max(0.,min((z-.003)/.006,(.039-z)/.008)))
    m=41 if cone else 31
    for j in range(m):
        r,z=at((j+.18)*(len(outside)-1.4)/m)
        k=theta+.004*sin(j*.34)+.009*np.sin(3*theta+j*.1)
        q=row(r+.00023-.00111*under(z),z+.00033+.00038*np.sin(22*k+pi*j),k)
        cut.cord(np.vstack((q,q[:1])),.00076+.00013*sin(j*1.56),
                 color*(.94+.111*cos(j*1.12+seed)),'bamboo',4)
    for j in range(64):
        axis=tau*(j+.113*sin(j*1.851+seed))/64
        p=[]
        thickness=[]
        for k in range(34):
            x=k/33
            r,z=at(x*(len(outside)-1.36))
            lift=.00033*sin(k*2.61+j*3.12+seed)+.00032
            wrap=under(z)
            p.append(row(r+.00042-.00152*wrap,z+lift,
                         axis+.022*sin(4.2*x+seed)+.037*x+.007*cos(11*x+j*.91)))
            thickness.append((.00098 if j%5==0 else .000661)*(1.+.08*cos(k+j*.46))*(1.-.25*wrap))
        cut.cord(np.asarray(p),thickness,
                 color*(.927+.112*sin(j*3.542+seed)),'bamboo',5)
    if not cone:
        tape=((.0949,.0077),(.0957,.0082),(.0951,.0104),(.0933,.015),
              (.0927,.018),(.09225,.023),(.09135,.0288),(.0914,.0301),(.0905,.0314))
        band=np.asarray([row(r+.00032*np.sin(6*theta+seed+z*62.),
                             z+.00056*np.sin(3*theta+seed)+.00051*np.cos(9*theta)) for r,z in tape])
        dyed=np.array([.93,1.04,1.01,.99,1.,.96,.99,1.08,.98])[:,None,None]*rgb('54402b')
        cut.sheet(band,dyed*np.ones_like(band),'cloth',cap=False)
        for ribbon in (band[1],band[-2]):
            cut.cord(np.vstack((ribbon,ribbon[:1])),.00031,rgb('67503b'),'cloth',5)


def basket(cut,centre,rng):
    """Open double wall, wicker crossings, edge binding and four sling knots."""
    step=96
    phase=rng.uniform(-pi,pi)
    a=tau*np.arange(step)/step
    def radius(t):
        return .153+.081*t-.014*t*t
    def surface(t,delta):
        r=radius(t)+delta+.0015*np.sin(3*a+phase)+.00102*np.cos(7*a-phase)
        return centre+np.stack((r*np.cos(a),r*np.sin(a),.206*t+.0017*np.sin(4*a+phase)*t),axis=1)
    rows=[]
    tones=[]
    ochre=rgb(rng.choice(('bc935c','c19c66','b28b5b')))
    for j in range(45):
        t=j/44
        twist=np.cos(24*a+pi*(j//2))
        dr=(.00152*twist if j%2 else -.00075)+.0005*np.sin(11*a+3*t+phase)
        rows.append(surface(t,dr))
        gain=.98+.05*np.cos(a*17+phase)+.033*np.sin(4*a+3*t+phase)
        gain+=.103*twist-.105*(j%2==0)+rng.uniform(-.04,.047)
        gain-=.135*(1.-t)**5
        tones.append(gain[:,None]*ochre)
    for t,dr,shade in ((1.018,.001,.92),(1.033,-.003,.983),(1.018,-.008,.86),
                       (1.,-.011,.773),(.89,-.011,.72),(.71,-.009,.659),(.25,-.009,.627),(.07,-.01,.581)):
        rows.append(surface(t,dr))
        tones.append(np.ones((step,1))*shade*ochre)
    cut.sheet(np.array(rows),np.array(tones),'bamboo')
    for depth,r,th,brown in ((.026,.164,.004,'866139'),(.036,.167,.0023,'705031'),
                       (.173,.213,.004,'90653c'),(.197,.219,.003,'947244'),
                       (.208,.219,.0057,'8a6036'),(.211,.212,.0036,'b68b56')):
        hoop(cut,centre,r,depth,rgb(brown),th,64,phase)
    for j in range(24):
        a=j*tau/24+.4
        path=[]
        for k in range(18):
            t=k/17
            r=radius(t)+.0009+.0011*sin(pi*k*.826+phase)
            angle=a+.009*sin(3.6*t+phase+j)
            path.append(centre+[r*cos(angle),r*sin(angle),.005+.206*t])
        cut.cord(np.array(path),.0031 if j%3==0 else .0016,
                 rgb('755330' if j%3==0 else 'ba925a'),'bamboo',5)
        # Lash the exposed end to the lip, slightly unevenly.
        for k in (-.008,.009):
            anchor=centre+np.array([.218*cos(a+k),.218*sin(a+k),.208])
            v=np.array([cos(a),sin(a),0.])
            arc=np.linspace(-pi*.82,.75*pi,8)
            q=anchor+np.outer(np.cos(arc)*.009,v)+np.outer(np.sin(arc)*.008,(0.,0.,1.))
            cut.cord(q,.00149,rgb('bf9e64'),'bamboo',4)


def produce(cut,centre,rng):
    """Three supporting courses of fruit. Deform the poles into calyx pits."""
    t=np.linspace(-pi*.5+.071,pi*.5-.069,13)[:,None]
    a=tau*np.arange(20)[None,:]/20
    phase=rng.uniform(.1,5.6)
    for ring,(count,r,h,r0) in enumerate(((12,.156,.185,.0408),(6,.082,.185,.0395),
                                         (1,0.,.187,.039),(8,.113,.244,.044),(2,.042,.25,.040))):
        for j in range(count):
            q=phase+j*tau/count+.17*ring+rng.uniform(-.026,.026)
            r1=r+rng.uniform(-.003,.003)
            base=centre+[r1*cos(q),r1*sin(q),h+rng.uniform(-.004,.004)]
            size=r0*rng.uniform(.965,1.044)
            off=rng.uniform(-pi,pi)
            co,si=np.cos(t),np.sin(t)
            profile=size*co*(1.+.034*np.sin(3*a+off)+.013*np.cos(7*a-2*t)+.029*si)
            x=profile*np.cos(a)
            y=profile*np.sin(a)
            z=size*rng.uniform(.898,1.091)*(si-.142*np.maximum(0.,si)**16+.067*np.maximum(0.,-si)**17)
            z=z+profile*.04*np.cos(4*a+off)
            tilt=rng.uniform(-.61,.61)
            roll=rng.uniform(-.28,.28)
            def pitch(vec):
                x,y,z=vec
                u=x*cos(tilt)-z*sin(tilt)
                v=z*cos(tilt)+x*sin(tilt)
                return base+np.stack((u,y*cos(roll)-v*sin(roll),y*sin(roll)+v*cos(roll)),axis=-1)
            fruit=pitch((x,y,z))
            tone=rgb(rng.choice(('809246','8c9548','a9a153','ad923b','789048','67803e','999348')))
            hue=.963+.054*np.cos(5*a+off+t)+.057*np.sin(3*t+off)-.09*np.maximum(0.,-si)**2
            blush=np.maximum(np.cos(a+off+.56*si)*co,0.)**4
            sun=tone*(hue[...,None]+blush[...,None]*np.array([.165,.063,-.068]))
            sun*=1.-.20*np.maximum(0.,si[...,None])**14
            cut.sheet(fruit,sun,'fruit')
            if ring>=3:
                pivot=fruit[-1].mean(axis=0)
                axis=pivot-base
                cut.cord(np.stack((pivot-axis*.11,pivot+axis*.105,pivot+axis*.23)),
                         [.00288,.00213,.0016],rgb('564328'),'bamboo',6)
                for k in range(4):
                    angle=k*pi*.5+phase+.8*j
                    leaf=np.array([cos(angle),sin(angle),-.22])
                    cut.cord(np.stack((pivot+axis*.073,pivot+axis*.023+leaf*.004,pivot-axis*.012+leaf*.0071)),
                             [.00192,.00161,.00048],rgb('595a2d'),'bamboo',5)
                if j%3==1:
                    tangent=np.array([-sin(q),cos(q),.25])
                    side=np.array([cos(q),sin(q),-.18])
                    u=np.linspace(0.,1.,8)[:,None,None]
                    v=np.linspace(-1.,1.,5)[None,:,None]
                    lay=pivot+axis*.153+.048*u*tangent+.013*np.sin(pi*u)*v*side
                    lay[:,:,2]+=(.008*np.sin(pi*u)-.003*v*v-.0038*u)[:,:,0]
                    cut.sheet(lay,rgb('5a7436'),'hide',closed=False,cap=False)


def tub(cut,centre,rng):
    """Lidded wooden steamer, staves, binding hoops and offset lifting loop."""
    a=tau*np.arange(64)/64
    def tier(r,z):
        return centre+np.column_stack((r*np.cos(a),r*np.sin(a),
                                        z+.00076*np.sin(5*a+z*12.)))
    level=.306+rng.uniform(-.009,.025)
    timber=rgb(rng.choice(('89633d','96744d','9b6c47','926545')))
    rows=np.asarray([tier(r,z) for r,z in ((.151,.065),(.163,.136),(.168,.199),
                          (.171,.214),(.169,level-.018),(.174,level-.014),(.177,level-.008),
                          (.177,level),(.173,level+.004))])
    tone=timber*(.95+.086*np.sin(7*a)+.037*np.sin(18*a))[None,:,None]
    cut.sheet(rows,tone*np.ones_like(rows),'bamboo')
    for h,d in ((.207,.171),(.221,.172),(level-.017,.172),(level,.177)):
        hoop(cut,centre,d,h,rgb('5c4831'),.0034,sag=.00073)
    angle=rng.uniform(-pi,pi)
    def place(x,y,z):
        return centre+np.array((x*cos(angle)-y*sin(angle),x*sin(angle)+y*cos(angle),z))
    for i in range(-5,6):
        y=i*.0301
        x=sqrt(.165**2-y*y)
        cut.cord(np.stack((place(-x,y,level+.0046),place(x,y,level+.0046))),
                 .00091,rgb('533921'),'bamboo',4)
    for j in (-1,1):
        x=.076*j
        path=[place(x,y,level+z) for y,z in ((-.138,.005),(-.135,.009),(.134,.009),(.138,.005))]
        cut.cord(np.stack(path),.0079,timber*1.17,'bamboo',6)
    arc=np.linspace(0.,pi,13)
    loop=[place(.046*cos(t),.002*sin(3*t),level+.003+.031*sin(t)) for t in arc]
    cut.cord(np.array(loop),.0051,rgb('ba955b'),'bamboo',7)


def load(cut):
    d=cut.d
    rng=Random(33857+d['seed'])
    timber=rgb('a9804b' if d['role']=='farmer' else '93673e')
    origin=np.array((.137,d['lean'],d['sh']+.046))
    # Split, rounded edges of a flexed carrying pole, including the
    # region under the gripping fingers. The tips point down with load.
    a=np.linspace(0.,tau,16,endpoint=False)
    ret=lambda x:np.sign(x)*np.abs(x)**.429
    cross=np.column_stack((ret(np.cos(a))*.0271,np.zeros(16),-ret(np.sin(a))*.0108))
    shape=[]
    for t in np.linspace(-1.,1.,35):
        shape.append(origin+[.00082*sin(4*t),.975*t,-.082*t*t]+cross*(1.-.048*t**4))
    shade=1.+.061*np.sin(a*4+.23)+.05*np.cos(a*7+.12)
    cut.sheet(np.array(shape),timber*shade[None,:,None]*np.ones_like(shape),'bamboo')
    for side in (-1,1):
        centre=origin+[0.,.876*side,-.97]
        basket(cut,centre,rng)
        if d['role']=='farmer':
            produce(cut,centre,rng)
        else:
            tub(cut,centre,rng)
        anchor=centre+np.array([0.,0.,.903])
        # Natural fibres curve gently from the knot to the rim.
        for j in range(4):
            a=.4+j*pi/2
            corner=centre+np.array([.221*cos(a),.221*sin(a),.209])
            t=np.linspace(0.,1.,11)[:,None]
            path=corner+t*(anchor-corner)
            path+=.0042*np.sin(t*pi)*np.array([sin(a),-cos(a),.21])
            cut.cord(path,.00463,rgb('775437'),'bamboo',7)
            for p in (0.,pi):
                t=np.linspace(0.,1.,47)[:,None]
                phi=t*51+p
                fine=corner+t*(anchor-corner)+.00384*np.column_stack((np.sin(phi),np.cos(phi),-np.cos(phi)*.11))
                fine+=.0042*np.sin(t*pi)*np.array([sin(a),-cos(a),.21])
                cut.cord(fine,.00131,rgb('ab8a58'),'bamboo',4)
        for j in range(5):
            a=np.linspace(0.,tau,19)
            x=.0305*np.sign(np.cos(a))*abs(np.cos(a))**.53
            y=np.full_like(x,.0054*(j-2))
            z=.014*np.sign(np.sin(a))*abs(np.sin(a))**.53
            cut.cord(anchor+np.column_stack((x,y,z)),.0031,rgb('6b4e31'),'bamboo',5)


def dock_load(g):
    """Use the same woven construction for the quay worker's two hampers."""
    from street_cloth import topology,sweep
    class Hamper:
        d=dict(seed=6726,role='porter',lean=0.,sh=1.323)
        def sheet(self,points,tone,kind='bamboo',closed=True,cap=True):
            m,n,_=points.shape
            faces=topology(m,n,closed,cap)
            p=points.reshape(-1,3)
            verts=np.stack((p[:,1],.03-p[:,0],p[:,2]),axis=1)
            # Bend only the rear span and translate the rear basket with it.
            u=np.clip((verts[:,0]-.16)/.716,0.,1.17)
            verts[:,2]-=.098*np.where(verts[:,2]<1.24,verts[:,0]>.55,u**1.68)
            k=len(g.p)
            g.p.extend(verts.tolist())
            g.f.extend((faces+k).tolist())
            gain=np.broadcast_to(tone,points.shape).reshape(-1,3)
            rgb=np.clip(gain,0.,255.).astype('u1')
            for j,col in enumerate(rgb):
                g.pigment[k+j]=tuple(col)
            g.c.extend([('straw','97754e')]*len(faces))
        def cord(self,line,r,tone,kind='bamboo',n=6):
            self.sheet(sweep(line,r,n),tone,kind)
    load(Hamper())
