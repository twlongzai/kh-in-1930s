"""Counter goods and canvas, in the existing arcade's shop-local coordinates."""
from math import cos, sin, pi, tau, exp, sqrt
from random import Random

from geo import quad, rod, poly, ell, rgb, cloth_uv


def tint(colour, gain):
    return tuple(max(0,min(255,round(c*gain))) for c in rgb(colour))


def course(a,b,col,mat):
    for i in range(len(a)):
        quad(a[i-1],a[i],b[i],b[i-1],col,mat)


def bolt(x,y,z,colour,key,*,display=False,bound=False):
    """A soft flattening under the load and a visible spiral round an open core."""
    rng=Random(key)
    turn=rng.uniform(-pi,pi)
    w=.099+rng.uniform(-.003,.004)
    h=.0905
    angle=.035*sin(key*.931) if display else .006*cos(key)
    def p(a,depth,r=1.,lip=0.):
        co,si=cos(a),sin(a)
        wave=1.+.005*sin(3*a+turn)+.004*sin(5*a+5*depth)+.0025*cos(9*a+turn)
        # The loosened final turn and selvedge lift from the winding.
        rise=exp(-((sin((a-turn)*.5)/.096)**2))*.023
        pinch=(.0046*sin(a*14+2.5*depth)+.0033*sin(8*a+31*depth+turn))
        crease=.015*exp(-((depth-.174+.029*sin(a+turn))/.013)**2)
        d=r*(1.+(wave+rise-1.+pinch+crease)*r**6)
        return (x+w*co*d+depth*angle,
                y+depth+lip*(.0014*cos(3*a+turn)+.0008*sin(8*a+depth)),
                z+h*d*si*min(1.,1.011-.039*max(0.,-si)**9))
    n=56
    def ring(depth,r,lip=0.):
        return [p(i*tau/n,depth,r,lip) for i in range(n)]
    wall=[(-.253,.973,1.),(-.252,.995,1.),(-.248,1.,.83),(-.233,1.,.54),
          (-.219,.999,.22),(-.16,1.,.1),(-.031,1.,0.),(.074,1.,0.),
          (.19,1.,0.),(.226,.997,.42),(.239,.988,.72),(.241,.973,1.)]
    rings=[ring(*row) for row in wall]
    # Use the clean plain-weave strip of the cloth scan, with an
    # individual warp start for every bolt. The diagonal seam in the
    # donor fabric must not repeat across neighbouring lengths.
    offset=(key*31)%n
    start=.494+.104*(.5+.5*sin(key*.733))
    phase=.5+.42*cos(key*.657)
    def thread(i,j):
        u=1.-abs(((i+offset)%(n//2))/(n//4)-1.)
        return (start+.235*u,phase-wall[j][0]/.65)
    weave=[]
    for j in range(len(wall)-1):
        for i in range(n):
            a,b=thread(i-1,j+1),thread(i,j+1)
            c,d=thread(i,j),thread(i-1,j)
            weave.extend(((a,b,c),(a,c,d)))
    cloth_uv(weave)
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        course(b,a,tint(colour,(1.062,.991,.977,1.042,.992,1.,.989,.998,.972,1.023,.991)[j]),'fabric')
    # A single direction of winding. Each small step has a recessed
    # return and a raised, fraying edge visible in the raking light.
    for side,base in ((-1,-.253),(1,.241)):
        outer=ring(base,.975,1.)
        hole=ring(base,.267,.0)
        inner=ring(base-side*.034,.231)
        far=ring(base-side*.116,.223)
        course(outer,hole,tint(colour,.843),'fabric')
        # A cylindrical paper tube, including the exposed inside edge.
        lip=ring(base+side*.0029,.244)
        course(hole,lip,'9b7653','wood')
        course(lip,inner,'62452b','wood')
        course(inner,far,'533d2a','wood')
        poly(far,'2c211a','dark')
        turns=14 if side<0 else 9
        step=.692/turns
        count=n*turns
        previous=None
        for i in range(count+1):
            t=i/count
            a=t*turns*tau+turn
            r=.274+.69*t
            bias=(.5+.5*sin(3.7*t+turn))*.00067
            lift=.0015+.00041*sin(13*t+turn)+.00023*cos(77*t)+bias
            row=[p(a,base+side*lag,min(.978,r+q*step),1.) for q,lag in
                 ((0.,.00015),(.235,lift*.97),(.73,lift),(.955,.00013))]
            if previous is not None:
                for k,shade in enumerate((.915,1.026,.807)):
                    quad(previous[k],previous[k+1],row[k+1],row[k],tint(colour,shade),'fabric')
            previous=row
        if side==1:
            continue
        for _ in range(55):
            a=rng.random()*tau
            r=rng.uniform(.59,.989)
            root=p(a,base-.0019,r,1.)
            tip=p(a+rng.uniform(-.027,.027),base-rng.uniform(.003,.005),r+.019,1.)
            rod(root,tip,.00045,tint(colour,rng.uniform(.83,1.24)),'fabric',4,.000073)
    # The free edge lies along the depth, slightly ragged and unglued.
    for j in range(18):
        def end(k,q):
            a=turn+.004*sin(k*1.04)
            return p(a+q,-.25+k*.02715,1.005+q*.06)
        quad(end(j,0),end(j+1,0),end(j+1,.086),end(j,.086),tint(colour,1.08),'fabric')


    if bound:
        # A flat cotton tape around selected rolls with a short return.
        # Shape it to the same pressure flats as the cloth underneath.
        k=-.156+.046*sin(key*.57)
        tie='bfb28c' if key%2 else '907558'
        def strap(t,a,extra=0.):
            return p(a,k+.0069*t+.0055*sin(a+turn)+.0012*cos(3*a+key),1.013+extra)
        for j in range(n):
            a,b=j*tau/n,(j+1)*tau/n
            quad(strap(-1,a),strap(-1,b),strap(1,b),strap(1,a),tint(tie,.962+.048*sin(2*a+turn)),'fabric')
            rod(strap(-1,a),strap(-1,b),.00072,tint(tie,.82),'fabric',4)
        if display:
            angle0=1.31+.41*sin(key)
            for j in range(10):
                u,v=j*.1,(j+1)*.1
                def flap(f,side):
                    return strap(side-.925*f,angle0+f*.46,.017+.083*f*f)
                quad(flap(u,-1),flap(v,-1),flap(v,1),flap(u,1),tint(tie,1.104),'fabric')
    if display and not bound:
        # An unbound end relaxes over the outermost turn. Carry the
        # actual woven edge back across the roll, with a curled corner.
        def loose(i,j):
            a=1.396+.64*cos(.851*key)+.082*sin(i*.27)+j*.056
            depth=-.25+i*.02715-.0021*j*cos(.24*i)
            gain=.027+.034*j/9.+.063*sin(.315*j)**2+.029*cos(.48*i)
            return p(a,depth,1.011+gain*j/9.)
        for i in range(18):
            for j in range(9):
                quad(loose(i,j),loose(i+1,j),loose(i+1,j+1),loose(i,j+1),
                     tint(colour,1.028+.041*cos(.71*j)),'fabric')
            rod(loose(i,9),loose(i+1,9),.00111,tint(colour,.931),'fabric',6)


def citrus(x,y,z,r,colour,phase,stem):
    """An irregular peel, depressed calyx and slightly off-axis stalk."""
    n=18
    sections=[]
    for j in range(13):
        t=j*pi/12-pi*.5
        h=sin(t)
        ring=[]
        for i in range(n):
            a=tau*i/n
            q=cos(t)*r*(1.+.028*sin(3*a+phase)+.021*cos(5*a+2*t)+.032*sin(t))
            co,si=cos(a),sin(a)
            d=.887*r*(h-.135*max(0.,h)**18+.065*max(0.,-h)**14)
            ring.append((x+q*co+.116*d*sin(phase),y+q*si+.147*d*cos(phase),
                         z+d+.032*q*sin(a+phase)))
        sections.append(ring)
    for j,(a,b) in enumerate(zip(sections,sections[1:])):
        course(a,b,tint(colour,1.+.035*sin(.5*j+phase)-.13*max(0.,1.-j*.32)),'plain')
    if stem:
        xx=x+.091*r*sin(phase)
        yy=y+.113*r*cos(phase)
        zz=z+.791*r
        rod((xx,yy,zz-.004),(xx+.002,yy,zz+.010),.0028,'583a26','wood',6,.0018)
        for i in range(5):
            a=tau*i/5+phase
            u,v=.011*cos(a),.011*sin(a)
            quad((xx,yy,zz-.001),(xx+v*.3,yy-u*.3,zz+.001),
                 (xx+u,yy+v,zz+.003),(xx-v*.32,yy+u*.32,zz+.001),'66602b','leaf')
        if cos(phase)>.19:
            a=phase+.43
            u,v=.052*cos(a),.052*sin(a)
            root=(xx,yy,zz+.006)
            mid=(xx+u*.53,yy+v*.53,zz+.017)
            tip=(xx+u,yy+v,zz+.004)
            for s in (-1,1):
                quad(root,(mid[0]+v*.22*s,mid[1]-u*.22*s,mid[2]-.005),tip,mid,
                     '64783b' if s<0 else '687e3d','leaf')


def canopy(span,depth,mount,drop,col,trim,iron):
    """A taut leading edge with four sewn panels, a rolled hem and corner ties."""
    n,m=120,32
    phase=span*7.+drop*11.
    def v(i,t):
        u=i/n
        a=pi*u
        welt=abs(cos(4*a))**58
        compression=(.67+.52*abs(cos(a))**7)*sin(pi*t)
        buckle=.015*sin(6*a-.64*t+phase)+.0066*cos(22*a+1.3*t)
        buckle+=.0051*cos(36*a+3*t+phase)+.004*sin(14*a-2.1*t)
        buckle+=.0037*sin(51*a+6*t+phase)+.006*sin(39*a-2*t)*cos(t*pi)
        buckle+=.013*cos(13*a+6*t+phase)*abs(cos(a))**4
        slack=(.068+.014*cos(8*a+phase))*sin(pi*t)**1.2
        sag=.029*sin(a)+.0115*sin(4*a+.4)*sin(a)
        z=mount-drop*t-slack-sag+buckle*compression-.0053*welt
        return (span*(u-.5),-.27-depth*t,z)
    grid=[[v(i,j/m) for j in range(m+1)] for i in range(n+1)]
    for i in range(n):
        u=(i+.5)/n
        a,b=grid[i][-1],grid[i+1][-1]
        for j in range(m):
            t=(j+.5)/m
            gain=1.+.033*sin(u*8.+phase)+.024*cos(3*u+5*t+phase)
            gain+=.015*sin(23*u+6*t)-.065*abs(cos(4*pi*u))**55+.054*t**6
            quad(grid[i][j],grid[i+1][j],grid[i+1][j+1],grid[i][j+1],tint(col,gain),'fabric')
        def edge(q,k):
            return (q[0]+.0032*k*sin(18*q[0]),q[1]-.008*k+.0071*k*sin(12*q[0]+phase),
                    q[2]-.184*k+.011*sin(q[0]*14)*k+.004*cos(q[0]*24+phase)*k)
        for low,high,shade in ((0.,.055,tint(col,.89)),(.055,.44,col),(.44,.753,col),
                               (.753,.823,trim),(.823,.972,col),(.972,1.,tint(col,.88))):
            quad(edge(a,high),edge(b,high),edge(b,low),edge(a,low),shade,'fabric')
        rod(edge(a,.994),edge(b,.994),.0022,tint(col,1.073),'fabric',5)
        rod(a,b,.016,iron,'metal',8)
    for i in (0,30,60,90,n):
        side=i==0 or i==n
        for j in range(m):
            a,b=grid[i][j],grid[i][j+1]
            if side:
                rod(a,b,.014,iron,'metal',8)
            else:
                for sign in (-1,1):
                    p=(a[0]+sign*.009,a[1],a[2]-.002)
                    q=(b[0]+sign*.009,b[1],b[2]-.002)
                    rod(p,q,.0026,tint(col,.805 if sign==1 else 1.081),'fabric',5)
        if side:
            x=(-1 if i==0 else 1)
            rod((x*(span/2+.31),-.162,mount-.978),grid[i][-1],.016,iron,'metal',9)
            for k in (.02,.956):
                p=v(i,k)
                rod(p,(p[0]+x*.026,p[1],p[2]),.021,'826848','metal',10)


def wicker(x,y,z,rb,rt,h,key,handle=False):
    """A nested, open hamper with a rolled mouth and alternating warp."""
    hue=Random(135+key).choice(('9c6d3c','b59158','a2764f','ad7947','b88b52'))
    n=60
    def point(a,t,d):
        radius=rb+(rt-rb)*t+.007*sin(pi*t)
        radius+=.0017*sin(3*a+.94*key)+.0012*cos(7*a+.17*key)
        return (x+(radius+d)*cos(a),y+(radius+d)*sin(a),z+h*t+.0018*sin(3*a+key)*t)
    def ring(t,d):
        return [point(i*tau/n,t,d) for i in range(n)]
    row=ring(.0,.0)
    poly(row[::-1],tint(hue,.83),'straw')
    for i in range(1,23):
        q=ring(i/22,.00136*cos(i*pi))
        course(row,q,tint(hue,.95+.075*sin(i*1.75+key)+.038*cos(i*pi)),'straw')
        row=q
    for t,d,gain in ((1.013,.003,1.04),(1.025,-.0015,.98),(1.021,-.007,.89),
                     (.966,-.009,.84),(.91,-.009,.71),(.45,-.009,.68),(.065,-.01,.62)):
        q=ring(t,d)
        course(row,q,tint(hue,gain),'straw')
        row=q
    poly(row,tint(hue,.64),'straw')
    for i in range(20):
        a=i*tau/20+.053*cos(key)
        for k in range(6):
            def knot(j):
                return point(a+.017*sin(j+.4),j/6,.0018+.0017*cos(j*pi))
            rod(knot(k),knot(k+1),.00258,tint(hue,.734 if i%2 else 1.047),'straw',4)
    for t,dr,r in ((.113,.003,.004),(.887,.004,.0032),(.982,.005,.0056)):
        loop=ring(t,dr)
        for j in range(n):
            rod(loop[j-1],loop[j],r,tint(hue,.853),'straw',5)
    if handle:
        for k in range(30):
            def grip(i):
                a=pi*i/30
                return x+rt*.904*cos(a),y+.008*cos(a*3),z+h*.922+rt*1.099*sin(a)
            rod(grip(k),grip(k+1),.009,tint(hue,1.+.059*cos(k*1.4)),'straw',8)


def jar(x,y,z,h,c,key):
    """Small throwing irregularities, rolled foot, shoulder, lid and finial."""
    n=48
    def row(t,r):
        def point(a):
            radius=r+.0012*cos(4*a+key)+.00098*sin(2*a+3*t+key)
            return x+radius*cos(a),y+radius*sin(a),z+h*t+.0013*sin(a+key)
        return [point(j*tau/n) for j in range(n)]
    profile=[(.0,.131),(.011,.15),(.032,.155),(.087,.154),(.146,.163),(.263,.18),
             (.384,.194),(.54,.21),(.617,.212),(.706,.207),(.775,.195),(.823,.177),
             (.89,.144),(.937,.119),(.956,.111),(.987,.109),(1.,.119),(1.029,.12),
             (1.04,.107),(1.005,.097)]
    rows=[row(t,r) for t,r in profile]
    poly(rows[0][::-1],'544331','plain')
    for j,(a,b) in enumerate(zip(rows,rows[1:])):
        gain=(.917 if j<4 else 1.)*(1.+.036*cos(j*1.31+key))
        course(a,b,tint(c,gain),'glass')
    lid=[row(t,r) for t,r in ((1.028,.106),(1.043,.127),(1.071,.126),(1.092,.12),(1.102,.03))]
    for a,b in zip(lid,lid[1:]):
        course(a,b,'987450','wood')
    poly(lid[-1],'a98657','wood')
    if key%2==0:
        rod((x,y,z+1.095*h),(x,y,z+1.138*h),.021,'6e523a','wood',16,.026)
