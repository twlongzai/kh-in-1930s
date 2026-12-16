"""Freight alongside the rails. Sizes, colours and stowage are inferred.

The reference postcard shows circular cakes laid flat and stood on edge.
Group loads by consignment and leave working gaps along the siding.
The layout is separate from the seed used to generate the individual loads.
"""
from math import pi, tau, cos, sin, sqrt, exp, atan2, acos
from random import Random

import geo as g
from bundles import bag, cake, tie_band, basting

# Apron layout by section. Piles occupy the loading areas in front of
# selected bays, with gaps for handcarts and empty stretches of siding.
# Each tuple is (local x, y inland, load type, yaw in radians if specified).
# c timber cases, s sacks, b cakes, p casks, t canvas, m mixed small lots,
# h a low, partially uncovered stack, d dunnage with empty cases.
APRON={
    0: ((-8.2,2.4,'p'),(-2.5,1.95,'t'),(-8.5,8.37,'b'),(-4.21,8.1,'s'),
        (-6.22,10.54,'c',-.21),(-1.98,10.67,'p')),
    13:((-8.6,2.17,'b'),(-4.94,2.43,'d'),(3.9,1.6,'m'),(8.43,1.88,'s'),
        (5.89,8.12,'p'),(6.67,10.81,'s'),(10.28,8.53,'c')),
    26:((-8.,2.45,'t'),(-3.84,2.14,'p'),(1.21,1.65,'d'),(4.51,8.42,'c'),(8.74,8.56,'b'),
        (3.93,10.72,'b'),(8.05,10.93,'m')),
    39:((3.27,2.17,'s'),(7.49,2.25,'b'),(-9.11,10.78,'t'),(-7.68,8.32,'m',-.22)),
    52:((-.51,2.39,'c'),(-8.31,1.93,'s'),(-4.05,1.71,'p'),(3.72,1.83,'s'),
        (-7.09,8.26,'b'),(-5.24,10.59,'p'),(6.53,9.81,'c',.45)),
    66:((-9.3,8.54,'b'),(-5.25,8.17,'m'),(-9.41,10.76,'s'),(-4.61,10.75,'t'),
        (7.54,2.32,'p'),(4.68,9.12,'d')),
    73:((-8.71,1.88,'h'),(-4.7,2.28,'m'),(7.06,1.87,'s'),
        (-4.58,8.92,'c'),(4.44,8.39,'b'),(8.04,10.57,'s')),
    87:((-8.6,1.97,'c'),(-3.94,2.01,'m'),(7.86,1.97,'b'),
        (-4.17,8.19,'c'),(-8.43,10.41,'s'),(-3.49,10.57,'p'),(8.87,9.56,'t',-.33)),
    96:((-8.97,2.06,'c'),(-9.05,8.57,'m'),(8.79,2.17,'p'),(5.31,9.86,'s')),
    109:((-8.18,2.21,'b'),(-5.69,8.3,'p'),(-10.28,8.09,'b'),(-7.32,10.68,'h'),
         (5.52,2.,'c'),(8.93,8.71,'d')),
    122:((-1.76,2.04,'h',-.073),(-6.65,1.99,'s'),(-5.43,8.16,'c'),
         (-7.68,10.53,'s'),(4.66,9.08,'p',-.25),(8.95,8.09,'m')),
    139:((-9.13,2.11,'s'),(-5.21,1.816,'c',.014),(7.21,2.13,'d'),
         (4.26,9.06,'b'),(9.26,8.08,'c'),(8.08,10.68,'p')),
    148:((-2.91,1.96,'c'),(-7.29,2.12,'m'),(-6.04,8.68,'b'),(-10.31,8.61,'s'),
         (-9.53,10.93,'m'),(6.02,2.33,'c'),(9.418,1.93,'s'),(5.12,8.52,'p'),(9.01,8.47,'b')),
    156:((-11.63,1.93,'s'),(-3.94,1.82,'d'),(-6.42,8.07,'b'),(-10.34,8.64,'c'),
         (7.1,2.52,'p'),(3.89,8.76,'h',.172),(7.55,10.54,'m')),
    169:((-8.55,1.89,'b'),(-4.38,8.28,'c'),(-9.19,10.38,'c',.22),(8.13,2.16,'p')),
    182:((-2.81,2.04,'m'),(-8.59,2.35,'s'),(1.94,1.83,'h'),(-4.17,8.87,'t'),
         (-10.12,8.91,'c'),(-7.05,10.96,'d'),(8.01,1.98,'b')),
    195:((8.43,2.05,'s'),(4.26,2.03,'c'),(5.14,8.18,'p'),(8.05,10.58,'m'),(2.69,10.78,'s')),
}


def _paper(w,d,h,side,layout,rows,dh):
    """An unlettered slip on one end board, clear of the framing."""
    x=side*(w*.5-.0315)
    z=.05+(int((rows-1)/2)+.5)*dh
    if layout in (1,2,4) and abs(z-h+.19)<.097:
        z-=dh
    phase=sum(c*(i+3) for i,c in enumerate(g.transform((x,0.,z))))
    u=min(.067,d*.148,max(.022,.43*d-.119))
    v=min(.041,.395*dh)
    y=min(.081,d*.081,max(0.,.5*d-.139-u))*sin(phase*3.2)
    tilt=.065*cos(phase*15.)
    sign=1 if sin(phase*2.7)>0 else -1
    def point(a,b,lift=0.):
        y0=y+u*a-tilt*b*v
        z0=z+v*b+tilt*a*u
        # One broken corner may lift. The entire centre and tucked
        # edges rest against the same board as the remaining corners.
        t=max(0.,a*sign-.693)*max(0.,-.62-b)
        return x+side*(.00026+.026*t+lift),y0,z0
    tone='ab9d7c'
    for a,b in ((-1.,-.693),(-.693,.693),(.693,1.)):
        for k,t in ((-1.,-.62),(-.62,1.)):
            g.quad(point(a,k),point(b,k),point(b,t),point(a,t),tone,'fabric')
    # Traces of a faded impression, with no legible marks or destination.
    def stain(a,b,c,d,r):
        side=1 if c>a else -1
        dy=side*r*.41
        g.quad(point(a,b-dy,.00018),point(a+r,b+dy,.00018),
               point(c+.53*r,d+dy,.00018),point(c,d-dy,.00018),
               '796b54' if a<0. else '867961','fabric')
    for j in range(3):
        a=(-.483,-.322,-.17)[j]+.031*sin(phase+j)
        b=.389+.037*cos(3*phase+j*3.)
        c=b-.645-.135*sin(j+phase)
        stain(a,b,a+.039,c,.034)
        stain(a-.042,.123,a+.079,.096,.044)
        if j!=1:stain(a+.046,c+.192,a+.065,c+.047,.028)
    for j in range(8):
        a=phase+.733*j
        if sin(12*a)>-.74:
            d=.019+.017*cos(j+phase)
            stain(.319+.134*cos(a),.089+.24*sin(a),.319+.134*cos(a+.71),.089+.24*sin(a+.71),d)


def case(rng,p,size,layout=None):
    """Box on its lower face. Slatted sides, end grain, skids and lid battens."""
    w,d,h=size
    if layout is None:
        layout=rng.randrange(6)
    tint=rng.choice(('a27851','8b633e','977446','795639','876246','ac875e','8b6848'))
    frame=rng.choice(('856346','7b5838','6a5138','ab8456','926b4a'))
    band=rng.choice(('3e3731','615343','57554c'))
    def board():
        shift=round(sum(rng.randint(-9,9) for _ in range(3))*.46)
        return tuple(c+shift for c in bytes.fromhex(tint))
    with g.at(p):
        g.box((0,0,h/2),(w-.108,d-.109,h-.105),'423224','wood')
        rows=max(3,round((h-.1)/.149))
        dh=(h-.1)/rows
        for j in range(rows):
            z=.05+(j+.5)*dh
            for side in (-1,1):
                g.box((0,side*(d/2-.048),z),(w-.064,.033,dh-.005),board(),'wood')
                g.box((side*(w/2-.048),0,z),(.033,d-.127,dh-.005),board(),'wood')
        for j in range(5):
            g.box((0,(j-2)*(d-.097)/5,h-.051),(w-.058,(d-.097)/5-.006,.037),board(),'wood')
        for side in (-1,1):
            x=side*(w*.5-.113)
            y=side*(d*.5-.018)
            for z in (.0235,h-.0235):
                g.box((x,0,z),(.092,d-.014,.047),frame,'wood')
            for z in (.077,h-.077):
                g.box((0,y,z),(w-.013,.034,.067),frame,'wood')
            # Cold straps around some loads. Others have vertical or diagonal battens.
            if layout<2:
                g.box((x,0,h-.009),(.037,d,.018),band,'metal')
                for sign in (-1,1):
                    g.box((x,sign*(d*.5-.006),h/2),(.036,.014,h-.007),band,'metal')
            else:
                for sign in (-1,1):
                    g.box((x,sign*(d*.5-.018),h/2),(.077,.034,h-.211),frame,'wood')
            for sign in (-1,1):
                g.box((side*(w*.5-.017),sign*(d*.5-.081),h/2),(.034,.084,h-.018),frame,'wood')
            if layout in (2,3):
                sign=side if layout==2 else -side
                g.beam((sign*(w/2-.15),y,.1),(-sign*(w/2-.15),y,h-.1),.032,.082,frame,'wood')
            elif layout==5:
                g.box((0,y,h/2),(.059,.041,h-.121),frame,'wood')
            if layout in (1,2,4):
                g.box((side*(w/2-.017),0,h-.19),(.034,d-.175,.084),frame,'wood')
            if rng.random()<.36:
                _paper(w,d,h,side,layout,rows,dh)
            for x in (-w/2+.11,w/2-.11):
                g.box((x,y+side*.021,h-.075),(.016,.009,.019),'413832','metal')


def _cross_tie(strap,layers,nv):
    """Continuous sheet rope from an outboard pin to the opposite pin."""
    def bight(side):
        points=[strap(side,t) for t in layers[1:]]
        end=points[-1]
        x,y,z=end
        u=x+.026*side
        post=.997
        level=-.471
        # Two ears rise from the rail and leave room under the crosspin.
        for shift in (-.059,.059):
            a=u+shift
            g.box((a,side*.965,level-.052),(.027,.139,.115),'57483a','metal')
            g.rod((a-.0135,side*post,level),(a+.0135,side*post,level),.039,'564939','metal',12)
            g.rod((a,side*.954,level-.036),(a,side*.954,level-.002),.018,'74624e','metal',8)
        g.rod((u-.085,side*post,level),(u+.085,side*post,level),.022,'695e50','metal',14)
        radius=.035
        dy=side*y-post
        dz=z-level
        assert dy<-.031 and dz>.026,('buried sheet end',x,y,z)
        angle=atan2(dz,dy)
        turn=acos(radius/sqrt(dy*dy+dz*dz))
        for i in range(17):
            t=i/16.
            a=angle+turn+2*(pi-turn)*t
            points.append((u+.012*(2*t-1.),side*(post+radius*cos(a)),level+radius*sin(a)))
        # Return into the splice, outside the upper corner of the pin bracket.
        points.append((x+.009,y+.005*side,z-.006))
        g.ell(end,(.029,.023,.034),'90734c','straw',10)
        return points
    path=bight(-1)[::-1]+[strap(2*k/nv-1.,0.) for k in range(nv+1)]+bight(1)
    tie_band(g,path,.013,'897253')


def sheet(rng,centre,width,depth,drop,wagon=False):
    """A wet canvas hauling sheet drawn down around the corners.

    Sample a single continuous surface across top, turned edges and sides.
    Bias, hem length and fold phase vary independently per cover. Narrow
    flutes radiate from the tie points rather than repeating along the hem.
    """
    tint=rng.choice(('736b4d','887052','665946','655c47','51523f','75644d'))
    a,b=width*.5+.019,depth*.5+.019
    phase=rng.uniform(-pi,pi)
    lean=rng.uniform(-.19,.24)
    pulled=rng.choice((-1,1))
    knots=[(-.84+rng.uniform(-.08,.11),rng.uniform(-.063,.095)),
           ( .78+rng.uniform(-.11,.12),rng.uniform(-.106,.118))]
    if width>2.71:
        knots.insert(1,(rng.uniform(-.31,.27),rng.uniform(-.19,.19)))
    if wagon:
        # The long sheet has less bias when pulled over the pair of
        # rails than when it is tied down on the ground in a loose pile.
        knots=[(u,max(-.056,min(.057,d))) for u,d in knots]
    def grip(u,v):
        return max(exp(-((u-base-drift*v)*a/.17)**2) for base,drift in knots)
    def point(u,v,t=0.):
        # u and v on [-1,1]. The boundary approaches the case from above.
        # The free margin turns and hangs down as t grows from zero to one.
        x,y=a*u,b*v
        tension=grip(u,v)
        free=1.-tension
        pattern=1.4*x-2.1*y+phase
        fold=.029*sin(7.21*x+1.81*y+phase)+.025*sin(6.19*y+2.86*x-phase)
        fold+=.009*sin(21.71*x+13.2*y-5*t+phase)
        crown=(.105+.037*sin(pattern)+.037*cos(3.11*x+2.8*y))*free
        crown+=.054*(1-u*u)*(.86+.71*sin(4*v+phase))
        z=.054+fold*.64+crown+.021*sin(23*y+16*x+phase)*free
        if wagon:
            # The upper row is eight timber cases. Each lid sits 32.5 mm
            # below its battens. Let the cloth rest on those battens and
            # sag across the boards, relieved near the three lashings.
            station=min(3,max(0,int((x+2.3)/1.15)))
            cx=-1.725+1.15*station
            middle=abs(x-cx)
            cleat=.4425-middle
            dz=max(0.,min(1.,(cleat-.049)/.361))
            dz=dz*dz*(3.-2.*dz)
            belly=(.008,.018,.022,.014)[station]
            depression=dz*belly*(.85+.15*sin(6.3*y+phase)+.11*sin(3.67*x-3.61*y))
            # At the two longitudinal eaves the fabric sits above the
            # highest exposed cleat. The lips between rows draw in gently.
            depression*=1.-.986*abs(v)**5
            slot=.0048*exp(-(y/.062)**2)
            slack=.011+.0055*sin(pattern)+.0041*cos(4.17*y+1.32*x)
            ridge=0.
            for j,(pin,drift) in enumerate(knots):
                dx=x-a*(pin+drift*v)
                du=(.076,.13,.052)[j]+.19*(1.-abs(v))+.031*sin(3.*x+v)
                pull=dx+du*(1 if j==1 else -1)
                ridge+=.019*exp(-(pull/.072)**2)*abs(v)**2
                ridge+=.008*exp(-((pull*1.31+.37+.23*v)/.079)**2)*(.5+.5*sin(4.*x+3.*y))
            z=.006+free*(slack+ridge+.0034*sin(4.93*x+8.12*y+phase))-depression-slot
        # A gathered lip rolls over before falling. A little fabric stands
        # clear of the crate, particularly between the ropes.
        along=x+1.17*y
        hem=(.787+.087*sin(pattern)+.115*sin(3.27*x+.86*y+phase)+.077*cos(5.21*y-3.47*x)
             -.17*free+.073*v+lean*u)
        sweep=t*(1.-.38*t)*.16
        wave=.036*sin(18.53*along+phase+t*1.7)+.022*sin(37*along-t*5.2+phase)
        wave+=.049*sin(6.42*along+t*3.73-phase)
        hold=.046+.059*free+wave*(.47+.53*free)
        overhang=(.057*sin(pi*.5*t)+hold*sin(pi*.83*t)+.014*t)*(1.-.53*tension)
        if wagon:
            # Draw the side flutes diagonally out from each tie point.
            # The longer, slack runs form a few deep loose folds.
            drape=.019*sin(8.19*along-1.53*t+.81*sin(6.*x+phase))
            drape+=.017*cos(13.81*along+1.42*t+.93*cos(4.2*x))
            drape+=.009*sin(27.*along+1.73*t+.3*phase)
            drape+=ridge*2.6
            bulge=.056+.046*free+drape
            overhang=(.031*sin(pi*.5*t)+bulge*sin(pi*.76*t)+.017*t)*(1.-.63*tension)
            aft=max(0.,(-u-.737)/.263)
            hem=max(hem,aft*(.713+.106*sin(5*v+phase)+.118*v*v))
            overhang*=1.-.623*aft
            # Draw the hem clear of the pin so the rope leaves the
            # knot downwards even where the untied cloth hangs low.
            limit=.544+.417*free+.039*cos(x*5+phase)
            hem=.5*(hem+limit-sqrt((hem-limit)**2+.0018))
        # Round the eave through the first four rows. Fall grows from
        # zero slope where the cloth leaves the lid to the hanging side.
        roll=max(0.,1.-t/.234)**2
        overhang=overhang*(1.-roll)+.367*t*roll
        x+=u*overhang+u*t*free*.029+v*.034*t
        y+=v*overhang+v*free*.027*t
        z-=(drop*t**1.08*max(.21,hem)+sweep*.41)*(1.-roll)
        z+=.032*t*sin(8*x+7*y+phase)+pulled*.012*v*t
        if wagon:
            # The turned hem gathers above the iron rail. Draw slack
            # into the side of the fold where a corner hangs lower.
            extra=.5*min(1.,1.38*t)*(sqrt((z+.498)**2+.00069)-z-.498)
            x+=.21*u*extra
            y+=.469*v*extra
            z+=extra
            # At the four corners draw the fold around the end of the
            # case. The bundle is thicker toward the turned-down hem.
            ds=a*(1.-abs(u))
            de=b*(1.-abs(v))
            radius=.043+.121*t-1.27*min(ds,de)
            if radius>abs(ds-de):
                q=(ds-de)/radius
                theta=.25*pi*(1.+q)
                x-=u*radius*(1.-cos(theta)-max(q,0.))
                y-=v*radius*(1.-sin(theta)-max(-q,0.))
            if aft:
                crease=v-.17*t-.45
                x-=aft*t*(.018+.026*sin(9.*v+2.14*t)+.036*exp(-(crease/.14)**2))
        return (x,y,z)
    nu,nv=(148,34) if wagon else (48,22)
    layers=(0.,.037,.083,.168,.274,.422,.571,.713,.846,.937,1.)
    if wagon:layers=(0.,.024,.051,.082,.136,.199,.277,.36,.457,.55,.646,.747,.825,.898,.958,1.)
    with g.at(centre):
        for i in range(nu):
            u,uu=i*2/nu-1,(i+1)*2/nu-1
            for j in range(nv):
                v,vv=j*2/nv-1,(j+1)*2/nv-1
                g.quad(point(u,v),point(uu,v),point(uu,vv),point(u,vv),tint,'fabric')
        # Each side shares its corner points with its neighbour.
        for side in (-1,1):
            for end in (False,True):
                n=nv if end else nu
                def hem(k,t):
                    v=2*k/n-1
                    return point(side,v,t) if end else point(v,side,t)
                for j in range(n):
                    for t,tt in zip(layers,layers[1:]):
                        # The aft and harbour-side returns reverse their
                        # winding so smoothing continues around the eave.
                        a0,b0,c0,d0=hem(j,t),hem(j+1,t),hem(j+1,tt),hem(j,tt)
                        if (side<0)!=end:b0,d0=d0,b0
                        g.quad(a0,b0,c0,d0,tint,'fabric')
                    if not wagon:g.rod(hem(j,1.),hem(j+1,1.),.011,'554833','straw',5)
        if wagon:
            # Sew one turned hem all round. Its fibres follow the folds
            # without the dark radial end caps of separate segments.
            import hawser
            rim=[point(2*i/nu-1.,-1.,1.) for i in range(nu)]
            rim.extend(point(1.,2*j/nv-1.,1.) for j in range(nv))
            rim.extend(point(1.-2*i/nu,1.,1.) for i in range(nu))
            rim.extend(point(-1.,1.-2*j/nv,1.) for j in range(nv))
            hawser.cord(g,rim+rim[:1],.0077,('655840','6d5e43','675842'),.122,8,True)
        for base,drift in knots:
            def strap(v,t):
                # Sample the actual piecewise planar mesh at this row.
                # Evaluating a narrower analytic valley cuts into the sheet.
                i=(base+drift*v+1.)*.5*nu
                j=min(nu-1,max(0,int(i)))
                def contact(k):
                    p=point(2*j/nu-1,v,k)
                    q=point(2*(j+1)/nu-1,v,k)
                    return tuple(a+(b-a)*(i-j) for a,b in zip(p,q))
                x,y,z=contact(t)
                if not t:return x,y,z+(.014 if wagon else .016)
                # Continue along the true surface normal. On the hanging
                # run each rope returns over the pin instead of cutting
                # through a fold just above its ferrule.
                prior=contact(max(0.,t-.023))
                after=contact(min(1.,t+.023))
                dy=v*(after[1]-prior[1])
                dz=after[2]-prior[2]
                d=.017/sqrt(dy*dy+dz*dz)
                return x,y-v*dz*d,z+dy*d
            if wagon:
                _cross_tie(strap,layers,nv)
                continue
            for k in range(nv):
                g.rod(strap(2*k/nv-1,0),strap(2*(k+1)/nv-1,0),.014,'877458','straw',6)
            for side in (-1,1):
                for t,tt in zip(layers,layers[1:]):
                    g.rod(strap(side,t),strap(side,tt),.014,'826646','straw',6)
                x,y,z=strap(side,1.)
                tie=(x+rng.uniform(-.125,.127),b*side,min(z-.028,-drop*1.036))
                g.rod((x,y,z),tie,.014,'8e7652','straw',6)
                g.ell((x,y,z),(.036,.032,.039),'856b44','straw',7)
    def height(x,y):
        # Interpolate the actual triangular surface for the loose bag.
        u=(x-centre[0])/a
        v=(y-centre[1])/b
        i,j=(u+1.)*.5*nu,(v+1.)*.5*nv
        k,l=int(i),int(j)
        fi,fj=i-k,j-l
        def at(dx,dy):
            return point(2*(k+dx)/nu-1.,2*(l+dy)/nv-1.)[2]
        z=(1.-max(fi,fj))*at(0,0)+min(fi,fj)*at(1,1)
        z+=abs(fi-fj)*(at(1,0) if fi>fj else at(0,1))
        return centre[2]+z
    return height


def _cases(rng,covered):
    n=rng.choice((2,3,3,4))
    d=rng.uniform(.731,.831)
    w=rng.uniform(2.46,3.49)/n
    h=rng.uniform(.483,.793)
    level=rng.choice((2,2,3))
    layout=rng.randrange(6)
    for i in range(n):
        for j in (-1,1):
            layers=level if covered else max(0,level+rng.choice((-2,-1,0,0,1)))
            if i==0 and j==1:layers=level
            x=(i-(n-1)*.5)*(w+.021)
            y=j*(d+.024)*.5
            for k in range(layers):
                stage=layout if k==0 or rng.random()<.73 else rng.randrange(6)
                case(rng,(x+rng.uniform(-.005,.005),y+rng.uniform(-.003,.003),k*h),(w,d,h),stage)
    if covered:
        sheet(rng,(0,0,level*h),n*w+.021*(n-1),2*d+.024,.72*h*level)


def _crib(x,y,length):
    """Pitch two timber chocks towards the bottom of upright pressed cakes."""
    for side in (-1,1):
        end=[]
        for sign in (-1,1):
            v=y+sign*length*.5
            end.append([(x+u*side,v,z) for u,z in ((.097,.0),(.284,.0),(.284,.109),(.26,.1))])
        a,b=end
        for j in range(4):
            g.quad(a[j-1],a[j],b[j],b[j-1],'695036','wood')
        for face in (a,b):g.quad(*face,'57402f','wood')


# Pairs of stacks, looking inland from the bollards. A negative quantity
# is an order standing on edge in a timber crib, ready for loading. The
# row nearest the van has already been broken into smaller consignments.
MEAL_ORDERS={
    (87,2): ((-2,3),(6,4),(1,5),(-3,2)),
    (148,2): ((-3,3),(-2,6),(2,1)),
    (148,8): ((4,3),(2,6),(1,-3)),
    (156,2): ((4,2),(-3,4),(3,1),(1,-2)),
}


def _meal_order(rng,stacks):
    """Courses with shared inclined bearing planes and independent centres."""
    for i,pair in enumerate(stacks):
        x=(i-.5*(len(stacks)-1))*.805
        for s,count in zip((-1,1),pair):
            y=.418*s
            if count<0:
                # A slight turn on a crib exposes the end of the press.
                # Give projecting corners clearance from the next stack.
                yaw=.512 if i==len(stacks)-1 and s<0 else rng.uniform(-.088,.142)
                shift=.094 if yaw>.4 else 0.
                with g.at((x+shift,y,0.),yaw):
                    for j in range(-count):
                        press=(rng.uniform(.134,.162),(0.,0.),(0.,0.))
                        cake(g,rng,(0.,.192*(j+.5*count)+.014,0.),0.,
                             upright=True,press=press)
                    _crib(0.,0.,-.192*count)
                continue
            bottom=0.
            lower=(0.,0.)
            phase=rng.uniform(0.,tau)
            for k in range(count):
                # Let successive hands set the cakes down off centre. A
                # change of pitch also changes the thickness at each edge.
                bearing=phase+.58*k
                dx=.019*sin(bearing)+rng.uniform(-.012,.012)
                dy=.027*cos(bearing)+rng.uniform(-.016,.016)
                top=bottom+rng.uniform(.133,.181)
                grade=rng.uniform(.047,.091)
                upper=(grade*cos(bearing),grade*sin(bearing))
                base=bottom+dx*lower[0]+dy*lower[1]
                depth=top+dx*upper[0]+dy*upper[1]-base
                cake(g,rng,(x+dx,y+dy,base),rng.uniform(0.,tau),loaded=k<count-1,
                     press=(depth,lower,upper))
                bottom,lower=top,upper


def _cakes(rng):
    n=rng.choice((3,4,4,5))
    for i in range(n):
        for j in (-1,1):
            x=(i-.5*(n-1))*.769
            y=.399*j
            if rng.random()<.29:
                m=rng.randrange(2,5)
                for k in range(m):
                    cake(g,rng,(x,y+(.194*k-.097*m),0.),rng.uniform(-.011,.012),True)
                _crib(x,y,.194*m)
            else:
                count=rng.randrange(1,8)
                drift=rng.uniform(-.014,.014)
                for k in range(count):
                    cake(g,rng,(x+k*drift+rng.uniform(-.012,.012),y+rng.uniform(-.011,.011),.172*k),rng.random()*tau,loaded=k<count-1)


def tiers(rng):
    """Rotated courses of full jute bags. The summit recedes to one side."""
    nx=rng.choice((3,4,4))
    layers=rng.choice((3,3,4,4,5))
    summit=rng.uniform(-.841,.853)
    fore=rng.uniform(-.42,.49)
    width=.821*nx
    depth=rng.uniform(1.481,1.546)
    first=rng.randrange(2)
    ground=0.
    for k in range(layers):
        cross=(first+k)%2
        m,n=((5 if nx==3 else 6),2) if cross else (nx,3)
        w,d=width/m,depth/n
        rise=rng.uniform(.151,.179)
        drift=rng.uniform(-.064,.063)
        shift=rng.uniform(-.044,.047)
        a,b=rng.uniform(0,tau),rng.uniform(0,tau)
        slots=[]
        for i in range(m):
            for j in range(n):
                x=(i-.5*(m-1))*w
                y=(j-.5*(n-1))*d
                score=(x*.83-summit)**2+1.55*(y-fore)**2+rng.uniform(-.15,.232)
                slots.append((score,x,y))
        if k==layers-1:slots=sorted(slots)[:rng.randint(2,max(3,len(slots)//2))]
        yield ground,rise,cross,[(x+drift,y+shift,w,d,a,b) for _,x,y in slots]
        ground+=rise


SACK_LENGTH=12
SACK_DEPTH=10


def cloth(rng,cell,z,h,cross,top,resolution=(SACK_LENGTH,SACK_DEPTH)):
    """Both faces share a stitched lip. The flatter area bears the load."""
    import numpy as np
    x,y,w,d,a,b=cell
    nu,nv=resolution
    u,v=np.mgrid[-1:1:(nu+1)*1j,-1:1:(nv+1)*1j]
    # Closely spaced samples catch the convex shoulder without needing a
    # dense regular tessellation across both flatter bearing surfaces.
    u=np.sin(1.352*u)/sin(1.352)
    v=np.sin(1.403*v)/sin(1.403)
    u[[0,-1]]=np.array([[-1.],[1.]])
    v[:,[0,-1]]=np.array([[-1.,1.]])
    p,q=rng.uniform(-pi,pi),rng.uniform(-pi,pi)
    signed=rng.choice((-1.,1.))
    # Shape neighbouring sacks in the same deformed coordinates. The
    # narrowing shoulder and curved seam stay inside their own footprint.
    L=.479-.011*top
    W=.479-.017*top
    U=u*L*(1.-.117*v**4+.014*v*np.sin(2*u+q)-.0315*abs(u)**9)
    V=v*W*(1.-.133*u**4+.029*u**3-.034*abs(v)**8)
    U+=.012*(1.-u*u)*np.sin(3*u+q+2*v)+.007*np.sin(p+7*v)
    V+=.014*(1.-v*v)*np.cos(2*v+p+u)+.007*np.sin(q-6*u)
    dx,dy=(-V,U) if cross else (U,V)
    xx=x+w*dx*signed
    yy=y+d*dy*signed
    px=xx+.041*np.sin(4.3*yy+a)+.019*np.cos(2.7*xx+a)
    py=yy+.026*np.sin(3.8*xx+b)-.009*np.cos(2*yy+a)
    shape=(1.-abs(u)**3.77)*(1.-abs(v)**3.56)
    puff=np.minimum(1.,np.maximum(0.,shape)**.421*1.278)
    ripple=.006*np.sin(8*u+5*v+q)+.004*np.cos(11*v-3*u+p)
    ripple+=.007*u**4*np.sin(14*v+p-5*u)+.006*v**6*np.cos(7*v+q+11*u)
    for sign in (-1,1):
        t=sign*u-.69+.196*np.sin(v*3+q+sign)+.043*v
        ripple-=.016*np.exp(-(t/.077)**2)*(.47+.53*np.cos(3*v+p))
    # The mouth folds down more than the selvedge. Varying the bias of
    # the fold keeps successive rows from developing an aligned sawtooth.
    seam=h*.537+.014*np.sin(3*v+2*u+p)+.013*u+.011*v+.69*ripple
    seam-=.021*abs(u)**5*(.764+.53*np.sin(3*v+p))+.011*v**6
    if top:
        # One end of a loose bag tips down under a turn of the neck.
        mouth=(.5+.5*u)**4
        skew=.033*np.sin(p+.64)*v*mouth-.012*np.sin(3*v+q)*mouth
        seam+=skew
    seam=np.clip(seam,.027,h-.029)
    low=np.maximum(.0,(seam+.009)*(1.-puff)-.009)
    if top:
        exposed=shape**.379
        crown=h+.06+.012*np.cos(4*u+p)+.016*np.sin(3*v+q)+ripple
        crown-=.043*u**4+.034*v**6
        crown+=skew+.027*np.cos(2.8*u+q)*np.sin(2.3*v+p)
        pick=u+.24*np.sin(2*v+p)-.45
        crown-=.037*np.exp(-(pick/.18)**2)*(.5+.5*np.cos(2.7*v+q))
        high=seam+(crown-seam)*exposed
    else:
        high=np.minimum(h,h+.016-(h+.016-seam)*(1.-puff))
        high-=.00215*np.maximum(.0,np.sin(8*u+2*v+p))*(1.-abs(v)**3)
        high=np.minimum(h,high+.46*ripple*(1.-puff))
    high[shape==0]=seam[shape==0]
    low[shape==0]=seam[shape==0]
    return np.stack((px,py,low+z),axis=-1),np.stack((px,py,high+z),axis=-1)


# Two neighbouring orders laid crosswise by the factory. One still has
# four courses. The other has been opened out and partly carried away.
# Indices follow the local order of the sacks within each bearing plane.
OPEN_BAGS={
    (148,6): (.064,(range(12),(*range(10),11),(0,1,2,3,4,5,7,8),(0,2)),
              (.364,-.219)),
    (156,0): (-.184,(range(12),(2,3,4,5,6,7,8,10,11),(3,6,9,11)),
              (.33,-.247,.194,-.079)),
}


def _loose_sack(low,high,cell,z,angle):
    """Turn a top sack off the grain of its neighbours. Flatten the
    emptied end, leave a fold under the full shoulder and tuck the ear."""
    import numpy as np
    x,y,*_=cell
    u,v=np.mgrid[-1:1:len(low)*1j,-1:1:low.shape[1]*1j]
    t=angle*8.
    a,b=low[:,:,0]-x,low[:,:,1]-y
    for sheet in (low,high):
        sheet[:,:,0]=x+.939*(cos(angle)*a-sin(angle)*b)
        sheet[:,:,1]=y+.933*(cos(angle)*b+sin(angle)*a)
    thickness=high[:,:,2]-low[:,:,2]
    mouth=(.5+.5*u)**2
    sag=-.041*mouth+.03*v*mouth+.018*np.sin(4*v+t)*u**5
    # Leave room for the folded seam and the short tie below the mouth.
    edge=np.zeros_like(sag)
    edge[[0,-1],:]=.026
    edge[:,[0,-1]]=.026
    lift=np.maximum(z+edge-low[:,:,2],sag)
    low[:,:,2]+=lift
    high[:,:,2]+=lift
    # Fold position changes across the face. Return to the shared seam.
    crease=u-.192-.169*np.sin(3*v+t)+.063*v
    loss=-.057*np.exp(-(crease/.155)**2)-.037*u+.026*v*np.sin(t)
    high[:,:,2]+=np.clip(thickness/.133,0.,1.)*loss


def _sacks(rng,order=None):
    layers=list(tiers(rng))
    if order:
        _,selected,angles=order
        layers=[(z,h,cross,[slots[i] for i in wanted])
                for (z,h,cross,slots),wanted in zip(layers,selected)]
        assert len(layers)==len(selected) and len(layers[-1][-1])==len(angles)
    for k,(z,h,cross,slots) in enumerate(layers):
        top=k==len(layers)-1
        for n,cell in enumerate(slots):
            low,high=cloth(rng,cell,z,h,cross,top)
            if order and top:
                _loose_sack(low,high,cell,z,angles[n])
            _emit_sack(rng,low,high,k)


def _emit_sack(rng,low,high,k):
    tone=rng.choice(('826f55','887353','9a8165','987e60','78664e','937a58','917958'))
    B,A=low.tolist(),high.tolist()
    for i in range(len(A)-1):
        for j in range(len(A[0])-1):
            g.quad(A[i][j],A[i+1][j],A[i+1][j+1],A[i][j+1],tone,'fabric')
            g.quad(B[i][j],B[i][j+1],B[i+1][j+1],B[i+1][j],tone,'fabric')
    if len(A)>30:
        basting(g,A,B,k)
        return
    # One continuous seam around the edge. The ends of separate capped
    # rods are particularly conspicuous on these short compressed sides.
    edge=A[0][:-1]+[r[-1] for r in A[:-1]]+A[-1][:0:-1]+[r[0] for r in A[:0:-1]]
    for i,p in enumerate(edge+edge[:1]):
        a,b,_=g.axes(edge[i-1],edge[(i+1)%len(edge)])
        size=.0049+.0008*sin(i*2.671+3*k)
        ring=[g.add(p,g.add(g.mul(a,size*c),g.mul(b,size*s))) for c,s in g.circle(5)]
        if i:
            for j in range(5):
                g.quad(prior[j-1],prior[j],ring[j],ring[j-1],'6e5b43','straw')
        prior=ring
    lip=high[-1,2 if k%2 else -3]
    for side in (-1.,1.):
        g.rod(lip,lip+(.013*side,.009,-.022),.0029,'927644','straw',5)


def _van_skins(upper):
    """The adjoining faces settle on the same shallow, tilted depression.

    The flat of the lower sack rests on the boards. Its corners spread
    under the load. The upper sack lies on the bias with less filling
    behind the stitched opening, which droops over the far end.
    """
    import numpy as np
    u,v=np.mgrid[-1:1:37j,-1:1:25j]
    u=np.sin(1.325*u)/sin(1.325)
    v=np.sin(1.457*v)/sin(1.457)
    u[[0,-1]]=np.array([[-1.],[1.]])
    v[:,[0,-1]]=np.array([[-1.,1.]])
    # The mouth of the lower sack is at the other end of the pair.
    t=u if upper else -u
    mouth=((1.+t)*.5)**7
    phase=1.27 if upper else -1.58
    front=((1.-v)*.5)**4
    puckers=np.sin(12.4*v+phase+2.3*t)+.53*np.cos(18.*v-2.68*t)
    # Diagonal channels come out of the loaded edge and diminish as
    # the fabric stretches over the crown. Give each a raised return.
    folds=((-.68,.46,.49,.013),(-.18,-.32,.32,.009),
           (.323,.27,.65,.013),(.77,-.214,.519,.012)) if upper else (
           (-.77,.36,.41,.008),(-.406,-.32,.51,.012),(.47,.511,.34,.011))
    pull=np.zeros_like(u)
    for centre,skew,width,depth in folds:
        line=u-centre-skew*(v+1.)+.18*(v+1.)**2
        fall=np.exp(-((v+1.)/width)**2)
        pull+=depth*fall*(np.exp(-(line/.066)**2)-.53*np.exp(-((line-.091)/.084)**2))
    # Distinct lateral strains: the lower side spills out towards the
    # door while the free end of the upper one pulls in around the hem.
    if upper:
        x=-.121+.441*u+.034*v
        y=-.409+.26*v-.065*u+.017*np.sin(2.6*u+.311)
    else:
        x=-.213+.451*u-.014*v
        y=-.384+.289*v+.011*u-.014*np.sin(3.17*u+.99)
    x+=-.027*u*v**4+.006*np.sin(3.*v+1.7*u+phase)+.0028*u**6*puckers
    y+=-.042*v*u**4+.006*np.sin(6.*u+phase)+.005*v**6*np.cos(12.*u+v+phase)
    y+=pull
    if upper:
        # The near corner is pulled forward, the opposite corner tucked.
        y+=.022*front*np.sin(5.1*u-1.2)+.011*v**4*np.sin(7.6*u-3.09)
    else:
        y+=.012*front*np.cos(10.3*u+.51)
    # The cloth draws diagonally from the line of the seam to one
    # shoulder. A loose ridge sits alongside the resulting furrow.
    if upper:
        p=u-.209+.37*(v+1.)
        q=u+.429-.56*(v+1.)
    else:
        p=u+.224-.637*(v+1.)
        q=u-.7+.615*(v+1.)
    strain=.014*np.exp(-(p/.095)**2)+.011*np.exp(-(q/.114)**2)
    back=.0041*np.exp(-((p-.149)/.1)**2)+.0037*np.exp(-((q+.132)/.102)**2)
    y+=front*(strain-back)
    # A lightly compressed, common bearing surface. The terminal part
    # outside the lower footprint turns down under the upper sack.
    seat=1.146-.049*(x+.21)+.082*(x+.154)**2+.144*(y+.403)**2
    def hollow(a,b,rx,ry):
        return np.exp(-((x-a)/rx)**2-((y-b)/ry)**2)
    compression=.021*hollow(-.523,-.55,.19,.157)-.021*hollow(-.203,-.578,.172,.181)
    compression+=.014*hollow(.017,-.536,.131,.23)
    seat+=compression
    profile=(1.-abs(u)**3.68)*(1.-abs(v)**3.84)
    spread=np.minimum(1.,profile/(.34 if upper else .38))
    contact=np.sqrt(spread*(2.-spread))
    if upper:
        # The two grids cross obliquely. A submillimetre allowance
        # accommodates interpolation on their different diagonals.
        underside=seat+.000432-1.673*np.maximum(x-.183,0.)**2
        lip=1.214-.040*u+.009*v+.014*np.sin(4.23*u-2.81*v)
        lip+=.006*np.cos(7.*v+3.13*u)-.031*mouth
        lip+=.006*mouth*puckers-.009*np.cos(8.3*u+v)*front
        lip=np.maximum(lip-.61*pull+.36*compression,underside+.019)
        crown=1.362-.031*u+.004*v+.016*np.cos(3.4*u-1.31*v)
        crown-=.027*u**4+.014*v**4+.094*mouth
        crown+=.008*np.sin(4.8*u+4.17*v)+.009*np.sin(8.3*v+phase)*u**4
        # The mouth has been closed flat, collecting excess cloth into
        # a pair of opposing tucks behind the row of overcast stitches.
        shoulder=u-.624-.153*v+.066*np.sin(3*v+.5)
        crease=u+.423-.21*v-.149*np.cos(2.36*v)
        crown-=.028*np.exp(-(shoulder/.122)**2-.73*(v+.24)**2)
        crown-=.036*np.exp(-(crease/.114)**2-1.04*(v-.43)**2)
        crown+=mouth*.021*puckers-1.27*pull+.82*front*strain
        crown-=.022*np.exp(-((u+.02)/.41)**2-((v+.3)/.282)**2)
        # A pleat opens out into the free cloth between the returns.
        line=u+.016+.34*v-.151*v*v
        crown-=.029*np.exp(-(line/.135)**2-((v+.37)/.563)**2)
        crown+=.009*np.exp(-((line+.175)/.158)**2-((v+.28)/.396)**2)
        thickness=np.maximum(.0,profile)**.427
        high=lip+thickness*np.maximum(.009,crown-lip)
        low=lip+(underside-lip)*contact
        drop=.034*np.maximum(u-.742,0.)**2/.067*(.05+.97*front)
        low-=drop
        high-=drop
        lip-=drop
    else:
        lip=1.067-.022*u+.011*np.cos(4.57*u+.83*v)-.013*v
        lip+=.008*np.sin(3.*v-9.68*u)-.049*mouth+.008*mouth*puckers-.63*pull
        lip=np.clip(lip+.51*compression-.012*front*np.sin(6.28*u-1.44),1.026,seat-.021)
        # A compressed shoulder at the front, bulging around one fold
        # rather than a second fully inflated crown under the upper bag.
        crush=.68*pull+.009*front*np.sin(11.27*u-2.74*v)-.011*mouth*puckers
        high=lip+(seat-lip)*contact-np.maximum(0.,crush)*(1.-contact)
        low=lip+(1.-lip)*contact
        high=np.maximum(high,lip)
    # Keep the crease on the free face of each shoulder so that both
    # parts of the weight-bearing surface still match.
    def skin(z,free):
        h=abs(z-lip)
        if upper:
            a,b=u+.313-1.73*h,u-.36+1.79*h
        else:
            a,b=u+.043+1.588*h,u-.52-2.23*h
        turn=.019*np.exp(-(a/.087)**2)+.014*np.exp(-(b/.076)**2)
        shift=front*(1.-np.exp(-h/.024))*turn if free else 0.
        return np.stack((x,y+shift,z),axis=-1)
    return skin(low,not upper),skin(high,upper)


def _van_panel(bottom,top,upper):
    """Continuous weave, including the rounded returns at both long edges."""
    import numpy as np
    def tex(sheet):
        # The reference fabric has a diagonal factory seam. Use only
        # unstitched cloth here and let the actual thread stand proud.
        def arc(axis):
            d=np.linalg.norm(np.diff(sheet,axis=axis),axis=2).mean(1-axis)
            return np.r_[0.,np.cumsum(d)]
        a,b=arc(0),arc(1)
        across=(.484 if upper else .051)+(.36 if upper else .307)*b/b[-1]
        along=(.118 if upper else .377)+.573*a
        return np.stack(np.broadcast_arrays(across[None,:],along[:,None]),axis=-1)
    # At the two corners whose default diagonal would join two points
    # on the lip, split towards the interior instead. This gives both
    # skins real thickness there, with no coincident corner triangles.
    faces=[]
    n,m=top.shape[:2]
    for i in range(n-1):
        for j in range(m-1):
            a,b,c,d=(i,j),(i+1,j),(i+1,j+1),(i,j+1)
            if (i,j) in ((0,m-2),(n-2,0)):
                a,b,c,d=b,c,d,a
            faces.extend(((a,b,c),(a,c,d),(a,d,c),(a,c,b)))
    ii,jj=np.asarray(faces).transpose(2,0,1)
    def sheets(a,b):
        out=a[ii,jj]
        out[2::4]=b[ii[2::4],jj[2::4]]
        out[3::4]=b[ii[3::4],jj[3::4]]
        return out
    g.cloth_uv(sheets(tex(top),tex(bottom)))
    tone='9a8262' if upper else '897356'
    for a,b,c in sheets(top,bottom).tolist():
        g.tri(a,b,c,tone,'fabric')


def _van_sewing(bottom,top,upper):
    """The folded end carries binding cord. The two long seams are finer."""
    from hawser import round_tube
    from math import dist
    def hem(A,B,opening,invert,seed):
        edge=A[0].tolist()
        def radius(i):
            # The cloth is pinched at intervals along the folded opening.
            r=.0044 if opening else .00178
            return r*(1.+.21*sin(1.427*i+seed)+.098*cos(3.51*i))
        tone='b59a72' if opening else 'a88d6b'
        round_tube(g,edge,radius,tone,9 if opening else 7,'straw')
        for k,(a,b) in enumerate(zip(edge,edge[1:])):
            length=dist(a,b)
            if k==0 or k==len(edge)-2 or length<.0083:continue
            n=max(1,round(length/(.017 if opening else (.019 if upper else .022))))
            # Pick exact points on either of the two cloth triangles.
            # A and B run inwards from their common edge.
            def pierce(panel,h,f):
                i=min(int(h),panel.shape[0]-2)
                h-=i
                p,q=panel[i,k:k+2]
                r,s=panel[i+1,k:k+2]
                if invert:h,p,q,r,s=1.-h,r,s,p,q
                if h>f:return p+h*(r-p)+f*(s-r)
                return p+h*(s-q)+f*(q-p)
            tangent=g.norm(g.sub(b,a))
            turn=g.sub(A[1,k],a)
            outside=g.norm(g.cross(tangent,(0.,0.,1.)))
            if turn[0]*outside[0]+turn[1]*outside[1]>0.:outside=g.mul(outside,-1.)
            for j in range(n):
                phase=seed+1.352*k+2.173*j
                f=(j+.493+.088*cos(phase))/n
                run=(.25+.111*sin(phase))/n
                if upper:run=-run
                centre=g.add(a,g.mul(g.sub(b,a),f))
                rise=radius(k)*(1.-f)+radius(k+1)*f
                def leg(t,scale):
                    # Bury the two needle holes in the actual cloth.
                    along=f+t*run*scale
                    panel=A if t==1 else B
                    inset=dist(pierce(panel,1.,f),centre)
                    step=.023+.0053*sin(phase) if opening else .0082+.0022*cos(phase)
                    width=min(1.51 if opening else .69,step/inset)
                    root=pierce(panel,width*scale,along)
                    normal=g.norm(g.cross(tangent,g.sub(root,centre)))
                    if t*normal[2]<0.:normal=g.mul(normal,-1.)
                    return g.add(root,g.mul(normal,-.00171 if scale==1. else .00068))
                def cross(t):
                    return g.add(centre,g.add(g.mul(outside,rise*(1.-.38*t*t)),
                                 g.add(g.mul(tangent,.176*run*length*t),(0.,0.,t*rise))))
                path=[leg(1.,1.),leg(1.,.693),leg(1.,.39),cross(1.),cross(0.),
                      cross(-1.),leg(-1.,.38),leg(-1.,.718),leg(-1.,1.)]
                fibre=('af8e68','c9b383','c2aa7c','b79c73','bd9d74')[(k+j+seed)%5]
                size=(.00133 if opening else .000926)*(1.+.148*sin(phase))
                round_tube(g,path,size,fibre,6,'straw')
    for s in (-1,1):
        hem(top.swapaxes(0,1)[::s],bottom.swapaxes(0,1)[::s],False,s==-1,2+s+upper)
    step=-1 if upper else 1
    hem(top[::step],bottom[::step],True,upper,7+upper)
    if upper:
        # A last turn at the projecting corner, with two short cut ends.
        x,y,z=top[-1,1]
        turn=[(x+.0048*cos(a)+.0034,y+.0027*a,z+.0064*sin(a))
              for a in (j*pi/8. for j in range(-9,15))]
        round_tube(g,turn,.00205,'ac8859',8,'straw')
        for sign,start in ((1,turn[0]),(-1,turn[-1])):
            def end(t):
                return (start[0]+(.035+.008*sign)*t+.006*sin(6*t),
                        start[1]-.020*t+.012*sin(3.8*t)*sign,
                        start[2]-.024*t*t+.004*sin(6*t*sign)-(.017+.012*sign)*t)
            path=[end(j/14.) for j in range(15)]
            round_tube(g,path,lambda j:.00195-.000041*j,'b89a68',7,'straw')


def van_pair():
    """Two compressed sacks on the floor of the covered wagon."""
    for upper in (False,True):
        bottom,top=_van_skins(upper)
        _van_panel(bottom,top,upper)
        _van_sewing(bottom,top,upper)


def _casks(rng):
    for i in (-1,0,1):
        for j in (-1,1):
            if i and rng.random()<.24:continue
            centre=(i*.864+rng.uniform(-.044,.043),j*.451+rng.uniform(-.067,.068),0)
            with g.at(centre,rng.random()*tau):
                tone=rng.choice(('78553a','8b6343','8f6b4f','926c49','6f4b30'))
                height=rng.uniform(.784,1.021)
                breadth=rng.uniform(.309,.365)
                n=rng.randrange(15,23)
                # A deformed barrel would leak. Vary the capacity, cooperage
                # and sitting of the hoops, retaining a tight stave joint.
                def radius(u):return breadth*(1.-.154*(2*u-1)**2)
                def pt(u,theta,dr=.0):
                    r=radius(u)+dr
                    return r*cos(theta),r*sin(theta),height*u
                for k in range(n):
                    a=(k+.009)*tau/n
                    b=(k+.991)*tau/n
                    shade=tuple(c+rng.randrange(-2,3)+5*sin(2*k) for c in bytes.fromhex(tone))
                    for v in range(8):
                        u,w=v/8,(v+1)/8
                        g.quad(pt(u,a),pt(u,b),pt(w,b),pt(w,a),shade,'wood')
                    g.quad(pt(1.,a),pt(1.,b),pt(1.,b,-.029),pt(1.,a,-.029),tone,'wood')
                oxide=rng.choice(('695446','4a3b34','51423a','50483b','594337'))
                for u in (.062,.269,.712,.909):
                    u+=rng.uniform(-.029,.028)
                    w=u+rng.uniform(.036,.059)
                    for k in range(n):
                        a,b=k*tau/n,(k+1)*tau/n
                        shade=oxide if rng.random()>.112 else '785037'
                        g.quad(pt(u,a,.009),pt(u,b,.009),pt(w,b,.009),pt(w,a,.009),shade,'metal')
                        g.quad(pt(w,a,.009),pt(w,b,.009),pt(w,b,-.002),pt(w,a,-.002),shade,'metal')
                        if not k%7:
                            g.rod(pt((u+w)/2,a,.002),pt((u+w)/2,a,.016),.008,'705841','metal',7)
                r=radius(1.)-.005
                g.rod((0,0,.003),(0,0,height-.026),r,'493726','wood',n)
                g.rod((0,0,height-.026),(0,0,height-.019),r-.004,tone,'wood',n)
                for u in (-.54,-.17,.186,.5):
                    g.box((u*r,0,height-.018),(.006,2*r*sqrt(.808-u*u),.003),'493b30','wood')
                g.rod((.43*r,0,height-.02),(.43*r,0,height-.007),.028,'4d3622','wood',9)


def _mixed(rng):
    # One order unpacked. Leave the top of a case free for loose sacks.
    for j in (0,1):
        case(rng,(-.829,-.313,.612*j),(.973,.758,.612))
    for j in range(3):
        bag(g,rng,(-.622,.467,.172*j-.001),rng.uniform(-.127,.111),2-j)
    for j in range(2):
        case(rng,(.563,.457,.529*j),(1.25,.744,.529),4)
    count=rng.randrange(2,5)
    for j in range(count):
        cake(g,rng,(.401,-.43,.172*j),rng.uniform(-pi,pi),loaded=j<count-1)
    for j in range(3):
        cake(g,rng,(1.19,-.721+.194*j,0.),.008,True)
    _crib(1.19,-.43,.582)


def _dunnage(rng):
    for j in (-1,1):
        g.box((.86*j,.15,.054),(.153,1.436,.108),'624d39','wood')
    for i in range(rng.randrange(4,7)):
        for j in range(6):
            g.box((.09*sin(i+j),-.4+.207*j,.1675+i*.119),(rng.uniform(2.29,3.13),.191,.119),
                  rng.choice(('946c45','815e3e','a87e50','785841')),'wood')


def apron_loads(seed):
    for i,(x,y,kind,*angle) in enumerate(APRON[seed]):
        rng=Random(193010*seed+53*i+917)
        yaw=angle[0] if angle else rng.uniform(-.142,.14)
        with g.at((x,y,-.006),yaw):
            if kind in ('c','t'):_cases(rng,kind=='t')
            elif kind=='p':_casks(rng)
            elif kind=='s':
                order=OPEN_BAGS.get((seed,i))
                with g.at((0.,0.,0.),order[0] if order else 0.):
                    _sacks(rng,order)
            elif kind=='m':_mixed(rng)
            elif kind=='d':_dunnage(rng)
            elif kind=='h':
                for j in (-1,1):
                    for k in (-1,1):
                        case(rng,(j*.692,k*.399,0),(1.318,.773,.733))
                surface=sheet(rng,(0,0,.733),2.771,1.625,.559)
                low,high=cloth(rng,(.605,.213,.822,.56,.39,2.64),0.,.171,False,True)
                for i,row in enumerate(low):
                    for j,(u,v,w) in enumerate(row):
                        h=surface(u,v)
                        low[i,j,2]+=h
                        high[i,j,2]+=h
                _emit_sack(rng,low,high,0)
            elif (seed,i) in MEAL_ORDERS:_meal_order(rng,MEAL_ORDERS[seed,i])
            else:_cakes(rng)
