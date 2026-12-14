"""Individual subtropical trees. Metre scale, origin at the root crown."""
from math import sin,cos,sqrt,pi
from random import Random
from geo import rod,ell,tri,quad

TAU=pi*2
ANGLE=pi*(3-sqrt(5))

def shift(p,t,r,dz):
    return p[0]+cos(t)*r,p[1]+sin(t)*r,p[2]+dz

def blend(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))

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
    for i in range(27):
        a,b=i/27,(i+1)/27
        rod(center(a),center(b),radius(a),bark,'wood',11,radius(b))
        for k in range(2):
            t=a+.018*k
            rod(center(t),center(t+.0028),radius(t)+.004,rng.choice(['685a49','91836e','857560']),'wood',9,radius(t)+.008)
    top=center(1)
    for i in range(12):
        t=direction+ANGLE*i
        rod(shift(top,t,.062,-.068*i*scale),shift(top,t,.236,-(.056*i+.014)*scale),
            .096*scale,'796146','wood',6,.067*scale)
    for i in range(6):
        t=ANGLE*i+direction
        ell(shift(top,t,.207*scale,-rng.uniform(.19,.32)*scale),(.104*scale,.107*scale,.141*scale),
            rng.choice(['798037','746438','848640']),'leaf',7)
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
                l,r=shift(b,alpha+pi/2,w,0),shift(b,alpha-pi/2,w,0)
                u,v=shift(c,alpha+pi/2,w*.68,0),shift(c,alpha-pi/2,w*.68,0)
                tri(a,r,l,color,'leaf')
                quad(l,r,v,u,color,'leaf')
                tri(u,v,tip,color,'leaf')

def shade(seed=0,height=7):
    """Broad irregular crown with articulated limbs extending to bent leaf sprays."""
    rng=Random(seed*97+56)
    k=height/7
    t0=rng.random()*TAU
    bark=rng.choice(['5f5042','695948','665948','6d6050'])
    lean=rng.uniform(.07,.29)
    p=(0,0,0)
    for i in range(7):
        t=t0+i*.89
        # Roots taper and disappear into soil, with uneven exposed shoulders.
        q=shift(p,t,k*.235,k*rng.uniform(.075,.164))
        rod(shift(p,t,k*.103,k*rng.uniform(.29,.49)),q,.103*k,bark,'wood',7,.068*k)
        rod(q,shift(p,t+rng.uniform(-.2,.2),k*rng.uniform(.39,.61),-.028),.079*k,bark,'wood',6,.023*k)
    p1=shift(p,t0,.055*k,.42*k)
    p2=shift(p,t0,.11*k,1.63*k)
    p3=shift(p,t0,lean*k,k*2.22)
    for a,b,r,q in ((p,p1,.29,.203),(p1,p2,.203,.155),(p2,p3,.155,.145)):
        rod(a,b,r*k,bark,'wood',11,q*k)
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
        for a0,b0,r0,r1 in [(base,bend,.108,.094),(bend,elbow,.095,.073),(elbow,joint,.076,.062),(joint,crown,.064,.034)]:
            rod(blend(a0,b0,-.045),blend(a0,b0,1.046),r0*k,bark,'wood',8,r1*k)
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
                    if l%4:
                        quad(base1,right,tip,left,color,'leaf')
                    else:
                        mid=(center[0],center[1],center[2]-.068*k)
                        quad(base1,right,tip,mid,color,'leaf')
                        quad(base1,mid,tip,left,color,'leaf')
