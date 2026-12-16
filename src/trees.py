"""Individual subtropical trees. Metre scale, origin at the root crown."""
from math import sin,cos,sqrt,pi
from random import Random
from geo import rod,ell,tri,quad,add,sub,mul,cross,norm,axes

TAU=pi*2
ANGLE=pi*(3-sqrt(5))

def shift(p,t,r,dz):
    return p[0]+cos(t)*r,p[1]+sin(t)*r,p[2]+dz

def blend(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))

# Garden transplants share their geometry with six of the street trees.
# Spend the extra tesselation on this stock and those along the walking route.
def foreground(seed):
    return 110<=seed<=124 or 162<=seed<=172 or 203<=seed<=211 or 942<=seed<=945 or seed in (1729,434,1739,635,438,1724)


def profile(rings,color,cap=True):
    previous=rings[0]
    for ring in rings[1:]:
        for i in range(len(ring)):
            tone=color if isinstance(color,str) else color[i]
            quad(previous[i-1],previous[i],ring[i],ring[i-1],tone,'wood')
        previous=ring
    if cap:
        tone=color if isinstance(color,str) else color[0]
        for k in range(2,len(previous)):
            tri(previous[0],previous[k-1],previous[k],tone,'wood')


def limb(nodes,radii,bark,rng,n=14,steps=4):
    """Sweep a single corrugated surface through each fork without internal caps."""
    phase=rng.random()*TAU
    slope=[sub(nodes[min(i+1,len(nodes)-1)],nodes[max(i-1,0)]) for i in range(len(nodes))]
    direction=[norm(d) for d in slope]
    points=[]
    sizes=[]
    for j,(a,b) in enumerate(zip(nodes,nodes[1:])):
        d=sub(a,b)
        span=sqrt(sum(c*c for c in d))
        for i in range(steps):
            u=i/steps
            c=blend(a,b,u*u*(3-2*u))
            correction=sub(mul(direction[j],1-u),mul(direction[j+1],u))
            c=add(c,mul(correction,u*(1-u)*span))
            points.append(c)
            sizes.append(radii[j]+(radii[j+1]-radii[j])*u)
    points.append(nodes[-1])
    sizes.append(radii[-1])
    x,_,_=axes(*points[:2])
    rings=[]
    for j,(p,r) in enumerate(zip(points,sizes)):
        z=norm(sub(points[min(j+1,len(points)-1)],points[max(j-1,0)]))
        y=norm(cross(z,x))
        x=cross(y,z)
        u=j/(len(points)-1)
        ring=[]
        for i in range(n):
            a=TAU*i/n
            theta=a+phase+.15*sin(3*u+phase)
            ridge=.069*cos(3*theta+u)+.038*sin(5*theta+2.13*u)+.027*sin(8*theta+.77)
            flare=.143*(1-u)**6*(.7+cos(6*theta+.29))
            radius=r*(1+ridge+flare+.027*sin(13*u+2*a))
            ring.append(add(p,add(mul(x,radius*cos(a)),mul(y,radius*sin(a)))))
        rings.append(ring)
    profile(rings,bark)


def pinna(a,angle,length,up,w,k,color,detail):
    """Tapered oval blades, with an arched midrib and rolled asymmetric margins."""
    bend=detail.uniform(-.19,.19)
    twist=detail.uniform(-.66,.66)
    pitch=detail.uniform(-.48,.43)
    arch=detail.uniform(.027,.091)*k
    crown=detail.uniform(.64,.92)
    depth=detail.uniform(.05,.34)
    tip=shift(a,angle+bend,length,up)
    prev=None
    for s in (.17,.43,.70,.89):
        centre=shift(a,angle+bend*s,length*s,up*s+arch*4*s*(1-s))
        b=pitch+twist*s
        width=w*sin(pi*s)**crown*(1.06-.16*s)
        axis=angle+1.8*bend*s
        l=shift(centre,axis+pi/2,width*cos(b),width*(sin(b)-depth))
        r=shift(centre,axis-pi/2,.92*width*cos(b),.92*width*(-sin(b)-depth))
        if prev:
            q,m,p=prev
            quad(q,r,centre,m,color,'leaf')
            quad(m,centre,l,p,color,'leaf')
        else:
            tri(a,r,centre,color,'leaf')
            tri(a,centre,l,color,'leaf')
        prev=(r,centre,l)
    tri(r,tip,centre,color,'leaf')
    tri(centre,tip,l,color,'leaf')

def palm_bole(center,radius,bark,detail):
    # Leaf scars interrupt the bark at uneven intervals and on a slant.
    # Share both edges with the stalk to avoid concentric floating rings.
    n=23
    levels=[0.]
    while levels[-1]<.968:
        levels.append(min(.976,levels[-1]+detail.uniform(.013,.033)))
    levels.append(1.)
    previous=None
    for j,s in enumerate(levels):
        phase=detail.uniform(0,TAU)
        depth=detail.uniform(.0013,.0049)
        hue=detail.choice(('8b775f','827057','71624c','605743',bark,bark))
        scar=[bark if detail.random()<.17 else hue for i in range(n)]
        steps=[(0.,0.,bark)]
        if 0<s<1:
            steps=[(-.0025,.001,bark),(-.0004,depth,scar),(.0016,-.001,hue)]
        for offset,extra,tint in steps:
            ring=[]
            for i in range(n):
                a=i*TAU/n
                t=s+offset
                if 0<s<1:
                    t+=.0028*sin(a+phase)+.00073*sin(3*a-.5*phase)
                r=radius(t)*(1+.018*sin(3*a+2*t)+.008*cos(7*a-6*t))
                ring.append(shift(center(t),a,r+extra,0))
            if previous:profile([previous,ring],tint,False)
            previous=ring


def leaflet(a,alpha,side,length,fall,w,age,color,detail):
    # A continuous bend out of the rachis, cupped near the base. Older tips droop.
    lift=length*detail.uniform(.014,.19)
    skew=detail.uniform(-.031,.23)*side
    pitch=detail.uniform(-.41,.44)
    twist=side*detail.uniform(-.28,.68)
    n=7
    def point(t):
        z=lift*4*t*(1-t)-fall*t**(1.5+.36*age)
        return shift(a,alpha+skew*t,length*(1.18-.238*t)*t,z)
    prev=None
    for i in range(1,n):
        t=i/n
        mid=point(t)
        spread=w*sin(pi*t)**.63*(1.16-.37*t)
        tilt=pitch+twist*t
        width=spread*cos(tilt)
        offset=spread*sin(tilt)
        depth=spread*(.32-.20*t)
        theta=alpha+2*skew*t
        r=shift(mid,theta-pi/2,width,-depth-offset)
        l=shift(mid,theta+pi/2,width,-depth+offset)
        if prev:
            p,q,z=prev
            quad(p,r,mid,q,color,'leaf')
            quad(q,mid,l,z,color,'leaf')
        else:
            tri(a,r,mid,color,'leaf')
            tri(a,mid,l,color,'leaf')
        prev=r,mid,l
    tip=point(1.)
    tri(r,tip,mid,color,'leaf')
    tri(mid,tip,l,color,'leaf')


def leaf_base(center,radius,theta,f,scale,tint,rng):
    """A shallow fan of fibres clasping the crown shaft."""
    phase=rng.uniform(-.31,.31)
    h=rng.uniform(.071,.114)*scale
    rings=[]
    for j in range(9):
        t=j/8
        spread=.515-.262*t+.047*sin(pi*t)
        ring=[]
        for k in range(23):
            a=TAU*k/23
            offset=spread*cos(a)
            z=(.5+t)*h+.023*abs(cos(a))+.008*sin(6*a+phase)*t*t
            pos=f+z/(7.92*scale)
            width=radius(min(1.,pos))
            peel=(.013+.006*sin(4*offset+phase))*(.16+t*t)
            relief=.018*(1.-abs(cos(a)))+.0041*sin(15*offset+phase)
            r=width+peel+relief+.018*sin(a)-.026*(1.-t)**3
            ring.append(shift(center(pos),theta+offset+phase*t,r,0))
        rings.append(ring)
    profile(rings,tint)


def palm(seed=0,height=10):
    rng=Random(seed*79+31)
    direction=rng.random()*TAU
    lean=rng.uniform(.025,.093)
    scale=height*.10
    bark=rng.choice(['7b6b55','786454','8f7e6a'])
    def center(f):
        return shift((0,0,0),direction,lean*height*(1.6*f-.6*f*f),height*.792*f)
    def radius(f):
        return (.129+.025*(1-f)+.104*(1-f)**20+.045*f**11)*sqrt(scale)
    detail=Random(seed*103+731)
    close=foreground(seed)
    if close:palm_bole(center,radius,bark,detail)
    for i in range(27):
        a,b=i/27,(i+1)/27
        if not close:rod(center(a),center(b),radius(a),bark,'wood',17,radius(b))
        for k in range(2):
            t=a+.018*k
            hue=rng.choice(['685a49','91836e','857560'])
            if not close:rod(center(t),center(t+.0028),radius(t)+.004,hue,'wood',14,radius(t)+.008)
    top=center(1)
    for i in range(12):
        t=direction+ANGLE*i
        if close:
            # Keep the crown RNG separate from leaf and fruit growth.
            for _ in range(4):detail.random()
            hue=detail.choice(('70533a','645436','847048'))
            detail.random()
            leaf_base(center,radius,t,.982-.0061*i,scale,hue,Random(seed*647+i))
        else:
            rod(shift(top,t,.062,-.068*i*scale),shift(top,t,.236,-(.056*i+.014)*scale),
                .096*scale,'796146','wood',6,.067*scale)
    for i in range(6):
        t=ANGLE*i+direction
        pos=shift(top,t,.207*scale,-rng.uniform(.19,.32)*scale)
        c=rng.choice(['798037','746438','848640'])
        size=scale
        if close:
            size*=detail.uniform(.73,1.08)
            pos=shift(pos,t,detail.uniform(-.012,.078),detail.uniform(-.116,.100))
            rod(shift(top,t,.078,-.126),pos,.016,'6e6933','wood',7,.009)
        ell(pos,(.104*size,.107*size,.141*size),c,'leaf',21)
    # Golden-angle disposition. Lower, older fronds are increasingly pendulous.
    for i in range(18):
        t=direction+ANGLE*i+rng.uniform(-.14,.14)
        age=i/17
        length=scale*(1.12+2.32*sin(age*2.31))*rng.uniform(.88,1.08)
        arc=scale*(2.12-.44*age)*rng.uniform(.91,1.12)
        drop=scale*(1.94-3.90*age)
        drift=rng.uniform(-.27,.27)
        colors=('899447','798637','697639') if i<5 else ('557037','536431','465d30','627236')
        if i>=16:colors=('877743','7b693a','796d36') if i==17 else ('6f783f','67753b')
        def spine(f):
            return shift(top,t+drift*f,length*f,arc*2*f*(1-f)+drop*f)
        if close:
            length*=detail.uniform(.958,1.027)
            drop+=detail.uniform(-.215,.174)*scale
            # The hard midrib loses thickness above the sheath. A young
            # upright frond has yet to spread and bends with the breeze.
            if i<3:
                length*=1.26-.046*i
                drop*=.91
                drift+=.176*sin(seed+i)
            limb([spine(k/12) for k in range(13)],
                 [(.035-.032*k/12)*scale*(1.-.15*(k/12)**.5) for k in range(13)],
                 '797c40' if i<16 else '897547',detail,7,2)
        else:
            for k in range(9):
                x=k/9
                rod(spine(x),spine(x+1/9),(.048-.044*x)*scale,'7f8249' if i<16 else '8b784e','wood',5,(.048-.044*(x+1/9))*scale)
        for j in range(23):
            f=.103+j*.0385
            for s in (-1,1):
                if rng.random()<.041: continue
                a=spine(f+.009*s)
                alpha=t+drift*f+s*(1.02+rng.uniform(-.18,.24)-.71*f**4)
                length1=scale*(.21+.67*sin(pi*f)**.68)*rng.uniform(.82,1.03)
                fall=length1*(rng.uniform(.21,.66)+age*.29)
                b=shift(a,alpha,length1*.48,.036*scale-fall*.24)
                c=shift(a,alpha+.07*s,length1*.78,-.58*fall)
                tip=shift(a,alpha+.15*s,length1*.94,-fall)
                color=rng.choice(colors)
                w=rng.uniform(.035,.057)*scale
                if close:
                    base=spine(f+.007*s+detail.uniform(-.010,.010))
                    leaflet(base,alpha,s,length1,fall,.77*w,age,color,detail)
                    continue
                l,r=shift(b,alpha+pi/2,w,0),shift(b,alpha-pi/2,w,0)
                u,v=shift(c,alpha+pi/2,w*.68,0),shift(c,alpha-pi/2,w*.68,0)
                tri(a,r,l,color,'leaf')
                quad(l,r,v,u,color,'leaf')
                tri(u,v,tip,color,'leaf')
        if close:
            # Between older leaflets, tuck shorter blades along each side
            # of the rachis. Narrow toward the folded, paired terminal tip.
            tips=Random(seed*3781+71*i)
            for j in range(23):
                f=.119+.0385*j
                for sign in (-1,1):
                    if tips.random()<.303+.161*age:continue
                    u=f+.005*sign+tips.uniform(-.004,.004)
                    alpha=t+drift*f+sign*(.95+tips.uniform(-.27,.22)-.524*f**3)
                    span=scale*(.137+.621*sin(pi*f)**.88)*tips.uniform(.68,1.048)
                    leaflet(spine(u),alpha,sign,span,span*tips.uniform(.46,.89),
                            scale*tips.uniform(.014,.026),age,tips.choice(colors),tips)
            for j in range(3):
                for sign in (-1,1):
                    u=.963+j*.017+.002*sign
                    alpha=t+drift+sign*(.352-.104*j)
                    span=scale*(.205-.049*j)*tips.uniform(.82,1.17)
                    leaflet(spine(u),alpha,sign,span,span*(.213+age*.879),
                            (.017-.002*j)*scale,age,tips.choice(colors),tips)


def shade(seed=0,height=7):
    """Broad irregular crown with articulated limbs extending to bent leaf sprays."""
    rng=Random(seed*97+56)
    k=height/7
    t0=rng.random()*TAU
    bark=rng.choice(['5f5042','695948','665948','6d6050'])
    lean=rng.uniform(.07,.29)
    p=(0,0,0)
    detail=Random(seed*101+314)
    close=foreground(seed)
    skeleton=[]
    for i in range(7):
        t=t0+i*.89
        # Roots taper and disappear into soil, with uneven exposed shoulders.
        q=shift(p,t,k*.235,k*rng.uniform(.075,.164))
        origin=shift(p,t,k*.103,k*rng.uniform(.29,.49))
        end=shift(p,t+rng.uniform(-.2,.2),k*rng.uniform(.39,.61),-.028)
        if close:
            roots=Random(seed*5021+i*29)
            reach=roots.uniform(.76,1.26)
            bend=roots.uniform(-.19,.17)
            shoulder=shift(p,t+bend,.213*k,roots.uniform(.091,.199)*k)
            run=shift(p,t+bend*.68,.329*k*reach,roots.uniform(-.031,.049)*k)
            sink=shift(p,t+bend,.549*k*reach,-roots.uniform(.071,.152)*k)
            skeleton.append(([origin,shoulder,run,sink],
                             [.126*k,.104*k,.068*k,.029*k]))
            detail.random()
        else:
            rod(origin,q,.103*k,bark,'wood',7,.068*k)
            rod(q,end,.079*k,bark,'wood',6,.023*k)
    p1=shift(p,t0,.055*k,.42*k)
    p2=shift(p,t0,.11*k,1.63*k)
    p3=shift(p,t0,lean*k,k*2.22)
    if close:
        skirt=shift(p,t0+2.9,.018*k,-.157*k)
        skeleton.append(([skirt,p,p1,p2,p3],[.229*k,.247*k,.191*k,.149*k,.105*k]))
        detail.random()
    else:
        limb([p,p1,p2,p3],[.29*k,.203*k,.155*k,.111*k],bark,detail,12,2)
    pale=rng.choice(['768943','87944d','879952'])
    light=[pale,'6d833a','5c773f','72884b','50672d']
    deep=['4c6334','42572e','54713c','5c753a','4f6939']
    for i in range(7):
        t=t0+i*ANGLE+rng.uniform(-.21,.21)
        high=i/6
        base=blend(p2,p3,.01+.98*high)
        radius=k*(1.93-1.36*high**2)*rng.uniform(.84,1.10)
        rise=k*(1.68+2.26*high)*rng.uniform(.89,1.09)
        elbow=shift(base,t,radius*.49,rise*.46+.19*k*(1-high))
        crown=shift(elbow,t+rng.uniform(-.49,.49),radius*.49,rise*.54)
        # Offset branch knuckles and vary their turning angle at every fork.
        bend=shift(blend(base,elbow,.47),t+1.57,k*rng.uniform(-.13,.13),k*rng.uniform(-.052,.16))
        joint=shift(blend(elbow,crown,.35),t-1.57,rng.uniform(-.086,.089)*k,k*rng.uniform(-.08,.08))
        collar=blend(base,bend,.33)
        if close:
            skeleton.append(([base,collar,bend,elbow,joint,crown],
                             [.112*k,.099*k,.084*k,.071*k,.056*k,.034*k]))
            detail.random()
        else:
            limb([base,collar,bend,elbow,joint,crown],[.141*k,.102*k,.093*k,.077*k,.064*k,.034*k],
                  bark,detail,8,1)
        for j in range(5):
            theta=t+j*ANGLE+rng.uniform(-.45,.45)
            stem=blend(joint,crown,.08+.229*j)
            a=shift(stem,theta,k*rng.uniform(.32,.69),k*rng.uniform(.21,.55))
            rod(stem,a,.038*k,bark,'wood',6,.019*k)
            for m in range(5):
                u=theta+ANGLE*m+rng.uniform(-.4,.4)
                b=shift(a,u,k*rng.uniform(.27,.58),k*rng.uniform(-.19,.52))
                rod(a,b,.021*k,bark,'wood',4,.006*k)
                palette=rng.choice([light,deep]) if i>2 else deep
                for l in range(17):
                    v=u+l*ANGLE
                    base1=blend(a,b,rng.uniform(.31,1))
                    width=rng.uniform(.042,.095)*k
                    length=k*rng.uniform(.168,.46)
                    up=rng.uniform(-.266,.24)*k
                    # Each folded spray uses two triangles in the shaded interior.
                    tip=shift(base1,v,length,up)
                    center=shift(base1,v,.47*length,.47*up+.059*k)
                    left=shift(center,v+pi/2,width,0)
                    right=shift(center,v-pi/2,width,-.045*k)
                    color=rng.choice(palette)
                    if close:
                        pinna(base1,v+detail.uniform(-.148,.146),length,up,width*.91,k,color,detail)
                    elif l%4:
                        quad(base1,right,tip,left,color,'leaf')
                    else:
                        mid=(center[0],center[1],center[2]-.068*k)
                        quad(base1,right,tip,mid,color,'leaf')
                        quad(base1,mid,tip,left,color,'leaf')

    if close:
        from forks import tree_fork
        tree_fork(skeleton,k,bark,seed)
