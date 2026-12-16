"""Engine casings, wing landings and accessways on the berthed and anchored ships.

The small western ship has a square timber pilot house and a canvas shade.
The eastern vessel has a chamfered iron wheelhouse and covered bridge ends.
This is a set of plausible fittings and dimensions, not identified vessels.
"""
from math import pi, sin, cos, dist, atan2, acos, hypot
from random import Random
from functools import partial

from geo import at, beam, box, ell, rod, tri, quad, norm, sub, transform


STEEL='metal'
WOOD='wood'
DARK='403c35'
BRONZE='756044'


def _scuttle(u,y,z,r,side,paint,detail):
    def p(d):
        return (u,y+d*side,z)
    if not detail:
        rod(p(-.023),p(.048),r,BRONZE,STEEL,12)
        rod(p(.048),p(.055),r*.758,paint,'glass',12)
        return
    # A continuous curved brow over the cast rim. Each edge folds back
    # to the plating, with no segmented sticks across the top.
    def outer(angle,radius,depth):
        return (u+r*radius*sin(angle),y+depth*side,z+r*radius*cos(angle))
    profile=((-0.02,.997),(.037,1.),(.053,.934),(.056,.771),(.046,.743),(.017,.738))
    orientation=side
    n=32
    for i,(d,w) in enumerate(profile):
        row=[outer(j*orientation*2*pi/n,w,d) for j in range(n)]
        if i:
            c=('62523e','564532','816b51','776149','503f31','382e27')[i]
            for j in range(n):
                quad(last[j-1],last[j],row[j],row[j-1],c,STEEL)
        last=row
    for j in range(n):tri(p(.018),row[j-1],row[j],paint,'glass')
    for k in range(8):
        angle=(k+.5)*pi/4.
        rod(outer(angle,.861,.053),outer(angle,.861,.059),.009,'6a5840',STEEL,7)
    for i in range(25):
        a=-side*1.249*(i/12.-1.)
        depth=.097-.013*abs(a)
        row=[outer(a,w,d) for w,d in ((1.094,-.017),(1.096,depth),
                (1.039,depth),(1.039,depth-.026),(1.057,depth-.026),(1.057,-.017))]
        if i:
            for j,c in enumerate(('45362a','695840','806b4d','5e503e','4f4333','493c2e')):
                quad(last[j-1],last[j],row[j],row[j-1],c,STEEL)
        if i in (0,24):
            a,b,c,d,e,f=row
            quad(a,b,e,f,BRONZE,STEEL)
            quad(b,c,d,e,BRONZE,STEEL)
        last=row


def _hatch(u,y,z,side,paint,detail,across=False):
    """A panelled door with a sill, a dog and hinge knuckles."""
    with at((u,y,z),0 if side==-1 else pi):
        box((0,-.021,.92),(.832,.091,1.84),DARK,WOOD)
        if not detail:
            box((0,-.074,.9),(.724,.041,1.74),paint,WOOD)
            return
        for i,offset in enumerate((-2,3,1,-5)):
            tone=tuple(v+offset for v in bytes.fromhex(paint))
            box((.181*(i-1.5),-.074,.9),(.178,.041,1.74),tone,WOOD)
        for sign in (-1,1):
            box((.357*sign,-.099,.91),(.068,.041,1.798),BRONZE,WOOD)
        for h in (.082,.838,1.737):
            box((0,-.099,h),(.726,.038,.083),'725941' if across else BRONZE,WOOD)
        for h in (.328,1.435):
            box((-.323,-.12,h),(.164,.019,.044),DARK,STEEL)
            rod((-.381,-.122,h-.071),(-.381,-.122,h+.071),.022,BRONZE,STEEL,8)
        _scuttle(0,-.103,1.31,.184,-1,'354542',detail)
        rod((.287,-.102,.938),(.287,-.18,.938),.036,BRONZE,STEEL,9)
        rod((.287,-.174,.938),(.144,-.174,.938),.021,DARK,STEEL,8)


def _cowl(position,heading,radius,paint,detail):
    """Curved ventilator with a dark mouth below its rolled edge."""
    n=32 if detail else 10
    points=[(0.,-1.68,0.,.78),(0.,-.433,0.,.78),(0.,-.361,0.,.88),(0.,-.316,0.,.78)]
    for j in range(6):
        a=pi*j/10
        points.append((.336*(1-cos(a)),.336*sin(a),a,.78))
    points.extend(((.497,.336,pi/2,1.14),(.542,.336,pi/2,1.18),
                   (.566,.336,pi/2,1.17),(.566,.336,pi/2,1.03),(.392,.336,pi/2,.71)))
    with at(position,heading):
        for j,(x,z,theta,m) in enumerate(points):
            ring=[]
            for i in range(n):
                a=2*pi*i/n
                ring.append((x+m*radius*cos(a)*cos(theta),radius*m*sin(a),z-m*radius*cos(a)*sin(theta)))
            if j:
                tint=paint if j<len(points)-1 else '693830'
                for i in range(n):
                    quad(prev[i-1],prev[i],ring[i],ring[i-1],tint,STEEL)
            prev=ring
        for i in range(n):
            tri((.387,0,.336),ring[i-1],ring[i],'291d1a',STEEL)


def _tender(v,seed,side,width,deck,line):
    """Planked pulling boat on two davits. A few are still uncovered."""
    detail=seed in (0,2)
    length=(4.73,5.21,5.31,4.58,5.73,4.66,4.96,5.55)[seed]
    span=.74 if length>5 else .666
    covered=(seed,side) not in ((0,-1),(2,1),(5,1),(7,-1))
    paint=('7d5938','87653f','b7ac95','846044')[seed%4]
    centre=v.funnel+.127
    offset=width/2+.321+span
    base=deck+.34+(.22 if seed in (0,3,7) else -.09)*side
    n=36 if detail else 13
    strakes=9 if detail else 5
    import geo as g
    from hawser import round_tube,sheave,smooth
    from hatchwork import BOARDS
    def station(t,u):
        a=t*length*.5
        w=span*(1.-.964*abs(t)**2.49)
        b=w*sin(abs(u)*1.501)*(1. if u>0 else -1.)
        z=.118*t*t+.091*abs(t)**5+.734*abs(u)**1.23
        return (a,b,z)
    def canvas(t,u):
        a,b,z=station(t,1.)
        ridge=(1-u*u)*(.121+.034*sin(t*17+seed))*(1.-t*t)
        return (a,b*u*1.047,z+.038+ridge+.007*sin(t*23+5*u))
    with at((centre,side*offset,base)):
        for i in range(n):
            a=2*i/n-1
            b=2*(i+1)/n-1
            for sign in (-1,1):
                for j in range(strakes):
                    u=sign*j/strakes
                    w=sign*(j+1)/strakes
                    shade=paint if j!=strakes-1 else ('594832' if seed!=2 else '554b3e')
                    quad(station(a,u),station(b,u),station(b,w),station(a,w),shade,WOOD)
                if covered:
                    quad(station(a,sign),station(b,sign),canvas(b,sign),canvas(a,sign),'82765d','fabric')

            if covered:
                for j in range(-3,3):
                    u,w=j/3,(j+1)/3
                    quad(canvas(a,u),canvas(b,u),canvas(b,w),canvas(a,w),'ac9c80','fabric')
        for t in (-1.,1.):
            # Keep the transom level with the adjoining planks.
            for j in range(strakes):
                u,w=j/strakes,(j+1)/strakes
                if j:quad(station(t,u),station(t,-u),station(t,-w),station(t,w),paint,WOOD)
                else:tri(station(t,0.),station(t,-w),station(t,w),paint,WOOD)
        for sign in (-1.,1.):
            path=[station(2*i/n-1,sign) for i in range(n+1)]
            round_tube(g,path,.031,'5e4937',10 if detail else 6,WOOD)
        path=[station(2*i/n-1,0.) for i in range(n+1)]
        round_tube(g,path,.049,'493a2b',8,WOOD)
        if not covered:
            # The fine frames lie inside the skin. Place their curved
            # heels and shoulders under the thwarts, clear of the rail.
            for i in range(-5,6):
                t=.1683*i
                rib=[]
                for j in range(-strakes,strakes+1):
                    x,y,z=station(t,j/strakes)
                    phi=j*1.54/strakes
                    rib.append((x,y-.033*sin(phi),z+.032*cos(phi)))
                round_tube(g,rib,.017,'57442d',7 if detail else 5,WOOD)
            for k in (-1,0,1):
                box((0.,.086*k,.215),(length*.581,.081,.032),'917358',WOOD)
            for t in (-.5049,-.1683,.1683,.5049):
                z=station(t,0.)[2]+.039
                x=t*length*.5
                box((x,0.,.095+.5*z),(.042,.046,.19-z),'705339',WOOD)
                box((x,0.,.189),(.051,.223,.024),'705339',WOOD)
        for idx,t in enumerate((-.673,-.353,.017,.346,.674)):
            if covered:
                if detail:
                    path=[canvas(t,j/8.) for j in range(-8,9)]
                    path=[(x,y,z+.012) for x,y,z in path]
                    for sign in (-1,1):
                        x,y,z=station(t,sign)
                        end=(x,y+.038*sign,z-.038)
                        if sign<0:path.insert(0,end)
                        else:path.append(end)
                    round_tube(g,smooth(path,.022),.012,'665537',8,'straw')
            else:
                # Both ends of a thwart follow the taper of the hull.
                # Solve the height at each corner of the board.
                x0=t*length*.5
                z0=station(t,.761)[2]
                def corner(sx,sy,h):
                    x=x0+sx*.111
                    u=2*x/length
                    v=((h-station(u,0.)[2])/.734)**(1./1.23)
                    y=station(u,sy*v)[1]-.027*sy
                    return (x,y,h)
                corners=((-1,-1),(1,-1),(1,1),(-1,1))
                a=[corner(r,v,z0) for r,v in corners]
                b=[corner(r,v,z0-.049) for r,v in corners]
                tone=BOARDS[(idx+seed)%len(BOARDS)]
                g.poly(a,tone,WOOD)
                g.poly(b[::-1],BOARDS[2],WOOD)
                for j in range(4):quad(a[j-1],a[j],b[j],b[j-1],tone,WOOD)
                for sign in (-1,1):
                    _,y,_=corner(0,sign,z0-.049)
                    _,b,_=corner(0,sign,z0-.148)
                    beam((x0,b-.017*sign,z0-.148),(x0,y-.119*sign,z0-.036),
                         .032,.036,'624a33',WOOD)
                    rod((x0,y-.074*sign,z0-.013),(x0,y-.074*sign,z0+.004),
                        .012,'5c5349',STEEL,8)
        # Two cradles carry the bilge. Beams run back under the deck
        # edge, where each is supported by a bracket on the casing.
        for k in (-1,1):
            t=k*(.249 if seed==0 and k<0 else .442)
            x=t*length*.5
            y=-side*(offset-width*.5)
            level=deck-base-.052
            beam((x,y-side*.091,level),(x,side*.431,level),.113,.108,'4e4234',STEEL)
            beam((x,y-side*.049,level-.426),(x,side*.157,level),.066,.075,'5b4b3e',STEEL)
            for sign in (-1,1):
                # Transfer the bilge curve to the timber, interpolating
                # between the two real sections on either side of each cut.
                first,last=1,(5 if detail else 3)
                left,right=x-.065,x+.065
                stations=[left]
                stations.extend(length*(j/n-.5) for j in range(n) if left<length*(j/n-.5)<right)
                stations.append(right)
                foot=station(t,sign*(3 if detail else 2)/strakes)
                beam((x,foot[1],level),(x,foot[1],foot[2]-.061),.118,.078,'62503d',WOOD)
                for a,b in zip(stations,stations[1:]):
                    m=int(n*(.5+(a+b)/(2*length)))
                    def section(u):
                        f=min(1.,max(0.,(.5+u/length)*n-m))
                        def point(j,diag=0):
                            p=station(2*m/n-1.,sign*j/strakes)
                            q=station(2*(m+1)/n-1.,sign*(j+diag)/strakes)
                            x,y,z=p if f<1e-8 else q if f>1.-1e-8 else g.add(p,g.mul(g.sub(q,p),f))
                            return x,y,z-.00011
                        # Follow each diagonal as well as each plank edge.
                        rim=[point(j,k) for j in range(first,last) for k in (0,1)]
                        rim.append(point(last))
                        return rim+[(x,y,z-.077) for x,y,z in rim[::-1]]
                    c,d=section(a),section(b)
                    for j in range(len(c)):
                        points=tuple(dict.fromkeys((c[j-1],d[j-1],d[j],c[j])))
                        if len(points)>2:g.poly(points,'765d43',WOOD)
                    for u,row in ((a,c),(b,d)):
                        if u in (left,right):
                            for j in range(len(row)//2-1):
                                if row[j]!=row[j+1]:
                                    quad(row[j],row[j+1],row[-j-2],row[-j-1],'705537',WOOD)
        for k in (-1,1):
            x=k*length*.372
            foot=(x,-side*(offset-width*.48),deck-base)
            post=(*foot[:2],2.072)
            tip=(x,0,2.29)
            rod(foot,post,.071,'584736',STEEL,16 if detail else 10,.057)
            if detail:
                y=foot[1]
                z=foot[2]+.063
                for begin,end,r0,r1,c in ((-.005,.027,.153,.153,'4c3b31'),
                         (.022,.143,.124,.087,BRONZE),(.137,.172,.099,.099,DARK)):
                    rod((x,y,z+begin),(x,y,z+end),r0,c,STEEL,20,r1)
                for j in range(5):
                    a=2*pi*j/5
                    u=x+.13*cos(a)
                    w=y+.13*sin(a)
                    rod((u,w,z+.022),(u,w,z+.053),.014,DARK,STEEL,6)
                path=smooth([(x,y,1.721),post,(x,y*.932,2.162),
                             (x,y*.738,2.201),tip],.068)
                round_tube(g,path,.059,'594737',28)
                rod((x,0.,2.29),(x,.012*side,2.291),.052,'463d33',STEEL,24,.043)
                rod((x,y,1.682),(x,y*.183,2.264),.027,DARK,STEEL,10)
                p=(x,0.,2.116)
                sheave(g,p,.079,hook=False,wrapped=False)
                x,u,h=station(.744*k,1.)
                u+=.057
                h+=.081
                # One fall passes up and over each sheave. Both legs
                # leave the rim tangentially, in the plane of the wheel.
                v=p[2]-h
                phi=acos(.066/hypot(u,v))-atan2(v,u)
                arc=[]
                for j in range(17):
                    a=phi+(pi-2*phi)*j/16.
                    arc.append((x,.066*cos(a),p[2]+.066*sin(a)))
                round_tube(g,[(x,u,h),*arc,(x,-u,h)],.011,'64533e',9,'straw')
                for j in (-1,1):
                    beam((x+j*.054,0.,p[2]),(x+j*.054,0.,2.273),.021,.061,DARK,STEEL)
                    rod((x+.043*j,0.,p[2]),(x+.078*j,0.,p[2]),.016,BRONZE,STEEL,10)
                    rod((x+.065*j,0.,p[2]),(x+.081*j,0.,p[2]),.022,BRONZE,STEEL,10)
                    rod((x+.081*j,0.,p[2]),(x+.089*j,0.,p[2]),.013,DARK,STEEL,6)
            else:
                rod(post,tip,.062,'594737',STEEL,10)
                rod((x,foot[1],1.692),tip,.031,DARK,STEEL,8)
                rod((x-.095,0,2.271),(x+.095,0,2.271),.088,BRONZE,STEEL,12)
            for j in (-1,1):
                end=station(.744*k,j)
                if not detail:
                    line((x,.053*j,2.271),end,.018,'64533e')
                    rod(end,(*end[:2],end[2]-.076),.041,'49392b',STEEL,10)
                else:
                    # Eyes stand outside the canvas. Lead the fall
                    # inboard only above the rolled edge of the cloth.
                    px,py,pz=end
                    box((x,j*(u-.022),pz-.031),(.088,.068,.103),'49392b',STEEL)
                    rod((x,j*u,pz-.035),(x,j*u,h-.048),.014,'49392b',STEEL,12)
                    ring=[(x+.031*cos(a*pi/8),j*u,h-.031+.031*sin(a*pi/8)) for a in range(17)]
                    round_tube(g,ring,.012,'49392b',9)
                    rod((px,py,pz-.031),(px,j*(u+.02),pz-.031),.016,BRONZE,STEEL,8)


RAKE=(.49,0.,1.093,.325,.781,.87,.42,1.33)


def uptake_shell(v,seed,deck):
    """One continuous steel shell, including bands, rolled lip and throat.

    All rings share the normal to the inclined uptake. Cut its lowest edge
    in the deck plane so that neither side of a raked casing floats free.
    """
    from math import hypot
    rake=RAKE[seed]
    top=v.height
    height=top-deck
    length=hypot(height,rake)
    ex,ez=height/length,rake/length
    r=v.radius
    n=48 if seed in (0,1,2) else 28
    circle=[(cos(2*pi*k/n),sin(2*pi*k/n)) for k in range(n)]
    def centre(z):
        return (v.funnel-rake*(z-deck)/height,0.,z)
    def course(z,radius,flat=False):
        x,_,_=centre(z)
        if flat:return [(x+radius*u/ex,radius*w,z) for u,w in circle]
        return [(x+radius*u*ex,radius*w,z+radius*u*ez) for u,w in circle]
    if seed==1:
        # Keep the one pale belt visible on the central steamer.
        seat=6.92
        bottom=1.62
        cap=13.86
        bands=((10.86,'393938'),(11.51,'cec7b6'),(cap,'24272a'))
        rivets=(7.47,9.39,10.82,11.5,13.41)
    else:
        seat=deck+height*.068
        bottom=r*1.147
        cap=top-.025*height
        divide=deck+height*(.748,.81,.857,.817,.792,.69,.765,.903)[seed]
        bands=((divide,v.colour),(cap,'302d29'))
        count=4 if seed in (0,5,6) else 6
        rivets=tuple(deck+height*(.085+k*.811/count) for k in range(1,count+1))
    back=deck-.018
    last=course(back,bottom,True)
    def add(z,radius,colour):
        nonlocal last
        ring=course(z,radius)
        for j,p in enumerate(last):
            quad(last[j-1],p,ring[j],ring[j-1],colour,STEEL)
        last=ring
    for j,p in enumerate(last):tri(centre(back),p,last[j-1],'372f27',STEEL)
    add(seat-.027,bottom,'514942')
    add(seat,bottom-.029,'605243')
    add(seat,r,'493f37')
    a=seat
    for b,tone in bands:
        for z in rivets:
            if not a<z<b:continue
            z=max(a+.012,min(z,b-.081))
            add(z,r,tone)
            add(z+.007,r+.026,'473e38')
            add(z+.051,r+.026,'4d463f')
            add(z+.059,r,'64584c')
        add(b,r,tone)
        a=b
    # A dark recess below the mouth, never a second horizontal disc.
    add(cap+.026,r*1.024,'302b26')
    add(top-.033,r*1.034,'28231e')
    add(top-.009,r*1.026,'38332d')
    add(top,r*1.011,'51483e')
    add(top,r*.933,'37322b')
    add(top-.021,r*.914,'211e1a')
    add(top-.852,r*.903,'181613')
    c=centre(top-.852)
    for j,p in enumerate(last):tri(c,last[j-1],p,'12110f',STEEL)


def _uptake(v,seed,width,deck,line):
    """Set both stay eyes on the same tilted station of the flue."""
    uptake_shell(v,seed,deck)
    rake=RAKE[seed]
    height=v.height-deck
    length=(height*height+rake*rake)**.5
    for side in (-1,1):
        def tab(x,y):
            return (v.funnel-.831*rake+x*v.radius*height/length,
                    side*y*v.radius,deck+.831*height+x*v.radius*rake/length)
        eye=tab(.589,.872)
        rod(tab(.52,.786),eye,.072,'43352a',STEEL,10)
        seat=(v.funnel+2.41,side*width*.408,deck+.108)
        box(seat,(.193,.158,.22),'54442f',STEEL)
        line(eye,seat,.022,'493e33',.062)


def _ladder(u,y,h,deck,direction,finish,detail):
    """Companionway with trimmed strings and two handrails."""
    n=10
    reach=1.84
    def step(i,edge=0,d=0.):
        return (u+(1-i/n)*reach*direction,y+edge*.414,h+(deck+.061-h)*i/n+d)
    for j in range(1,n+1):
        box(step(j,0,-.034),(.201,.788,.076),'7d6245',WOOD)
        if detail:
            sill=step(j,0,.009)
            box((sill[0]+.078*direction,y,sill[2]),(.029,.779,.021),'675746',STEEL)
    for sign in (-1,1):
        beam(step(0,sign,-.032),step(n,sign,-.032),.058,.218,DARK,STEEL)
        if detail:
            bent_rail(step(.34,sign),step(n,sign),.816,finish)
            rod(step(5.,sign),step(5.,sign,.816),.024,finish,STEEL,10)
        else:
            rod(step(.34,sign,.816),step(n,sign,.816),.031,finish,STEEL,7)
            for j in (.34,5.,n):
                rod(step(j,sign),step(j,sign,.816),.028,finish,STEEL,7)


def _engine(v,seed,layout,start,end,width,deck,timber,paint,detail,rng):
    h=v.freeboard
    height=deck-h
    span=end-start
    box(((start+end)/2,0,h+height/2-.064),(span,width,height+.111),paint,STEEL)
    box(((start+end)/2,0,deck),(span+.247,width+.549,.128),'85705a',WOOD)
    for side in (-1,1):
        y=side*width*.5
        sill=deck-.173
        box(((start+end)/2,y+side*.059,sill),(span+.282,.191,.178),timber,STEEL)
        box(((start+end)/2,y,h+.124),(span+.16,.089,.218),'61594e',STEEL)
        if layout=='timber':
            ports=(.093,.218,.634,.743,.877)
            door=.469
            vents=(.32,)
        elif layout=='wing':
            ports=(.041,.137,.354,.445,.729,.862)
            door=.601
            vents=(.244,)
        else:
            ports=(.116,.31,.394,.552,.862)
            door=.726
            vents=(.222,.955)
        for frac in ports:
            u=start+span*frac
            r=.166 if seed in (0,3) else .201
            _scuttle(u,y,h+1.336,r,side,rng.choice(('384746','2d3735','262f34')),detail)
        _hatch(start+door*span,y,h+.143,side,timber,detail)
        for pos in vents:
            u=start+span*pos
            box((u,y+.022*side,h+1.244),(.861,.083,.86),'332e28',STEEL)
            for j in range(7):
                box((u,y+.071*side,h+.885+.118*j),(.859,.117,.045),timber,WOOD)
        if detail:
            for frac in ((.393,.934) if layout=='timber' else (.276,.524,.946)):
                u=start+span*frac
                rod((u,y+.078*side,h+.142),(u,y+.078*side,sill),.034,BRONZE,STEEL,8)
                for dz in (.237,1.71):
                    box((u,y+.041*side,h+dz),(.116,.167,.044),DARK,STEEL)
    # Deck doors and ports at the forward and after ends.
    for direction in (-1,1):
        with at((end if direction>0 else start,0,h),direction*pi/2):
            _hatch(.14*width,-.011,.123,-1,timber,detail,True)
            for y in (-.316,-.129):
                _scuttle(y*width,-.017,1.263,.183,-1,'31403d',detail)
            if detail:
                bulkhead_vent(.334*width,1.214,seed,direction)


def _front(bow,breadth,cut):
    if not cut:return [(bow,-breadth),(bow,breadth),(-bow,breadth),(-bow,-breadth)]
    return [(bow,-breadth+cut),(bow,breadth-cut),(bow-cut,breadth),(-bow,breadth),
            (-bow,-breadth),(bow-cut,-breadth)]


def _cabin(v,seed,layout,deck,width,paint,timber,detail,rng,guard):
    """A square pilot house or a chamfered wheelhouse with bridge wings."""
    if layout=='timber':
        a,b,cut,height,front=1.517,width*.293,0.,2.124,4
    elif layout=='wing':
        a,b,cut,height,front=1.721,width*.356,.707,2.431,5
    else:
        a,b,cut,height,front=1.298,width*.387,.419,2.248,6
    casing=timber if layout=='timber' else paint
    sides=_front(a,b,cut)
    glass=('2e4144','33484c','344445','2a373c','445154')
    centre=v.bridge
    with at((centre,0,deck)):
        for i,p in enumerate(sides):
            q=sides[(i+1)%len(sides)]
            run=dist(p,q)
            direction=atan2(q[1]-p[1],q[0]-p[0])
            fore=i==0
            back=p[0]==q[0]==-a
            flank=p[1]==q[1]
            with at(((p[0]+q[0])*.5,(p[1]+q[1])*.5,0),direction):
                box((0,.044,height*.5),(run,.119,height),casing,WOOD if layout=='timber' else STEEL)
                count=front if fore else (2 if back else (2 if flank else 1))
                door=flank and (p[1]<0 or layout=='wing')
                shift=.47 if door else 0.
                span=run-.137-2*shift
                mid=shift*(1. if p[1]<0 else -1.)
                if door:
                    _hatch((-1 if p[1]<0 else 1)*(run/2-.496),-.014,.11,-1,timber,detail)
                base=height-1.197 if layout!='timber' else height-1.063
                if back and layout=='wing':base+=.209
                for j in range(count):
                    w=span/count-.066
                    x=mid+span*((j+.5)/count-.5)
                    h=height-.174-base
                    box((x,-.039,base+h/2),(w,.045,h),rng.choice(glass),'glass')
                    box((x-w*.5,-.071,base+h/2),(.064,.085,h+.104),timber,WOOD)
                    if detail:
                        if (j+seed+i)%3==0:
                            box((x,-.081,base+h*.64),(w,.057,.044),timber,WOOD)
                        box((x+w*.5,-.073,base+h/2),(.062,.069,h+.069),timber,WOOD)
                for z in (base,height-.174):
                    box((mid,-.095,z),(span+.096,.143,.073),timber,WOOD)
                if detail:
                    if layout=='timber':
                        for j in range(5):
                            box((mid,-.034,.142+.183*j),(span,.041,.175),rng.choice(('6b5036','684831','74563c')),WOOD)
                    else:
                        box((mid,-.023,.317),(span,.091,.086),timber,STEEL)
                        for j in range(3):
                            box((mid+span*(j-1)*.374,-.036,base*.522),(.043,.064,base-.091),paint,STEEL)
                box((0,-.059,height-.063),(run+.112,.157,.131),casing,WOOD)
                box((-run*.5,-.061,height*.5),(.162,.17,height+.022),timber,WOOD)
        # Curved roof over the timber house. Wings terminate in open
        # screens on the iron ship and stand on individual brackets.
        roof=height+.106
        if layout=='timber':
            w=b+.367
            for j in range(-5,5):
                def eave(k,side):
                    return (side*(a+.366),w*k/5,height+.226-.0061*k*k)
                quad(eave(j,-1),eave(j,1),eave(j+1,1),eave(j+1,-1),'8c826e',STEEL)
                for side in (-1,1):
                    beam(eave(j,side),eave(j+1,side),.084,.109,timber,WOOD)
            for y in (-w,w):
                box((0,y,roof-.048),(2*a+.727,.069,.128),BRONZE,STEEL)
            # Short shade with scalloped hems, held over the compass.
            for j in range(-5,5):
                def shade(i,k):
                    u=i/6
                    t=k/5
                    z=roof+1.674-.188*t*t-.087*(1-u*u)+.024*sin(12*u+t*2)
                    return (u*(a+.456),t*(width*.457),z)
                for i in range(-6,6):
                    quad(shade(i,j),shade(i+1,j),shade(i+1,j+1),shade(i,j+1),'a99c81','fabric')
            for sign in (-1,1):
                for i in (-6,0,6):
                    p=shade(i,sign*5)
                    rod((i*(a+.17)/6,sign*(b+.309),height+.067),p,.033,timber,WOOD,8)
                for i in range(-6,6):
                    rod(shade(i,sign*5),shade(i+1,sign*5),.021,timber,WOOD,7)
                guard((a+.283,0,roof+.091),(a+.283,sign*(b+.269),roof+.091),timber)
        else:
            w=width*.5+.284
            box((-.04,0,roof-.015),(2*a+.681,2*w,.169),'bcb29d',STEEL)
            for sign in (-1,1):
                box((-.32,sign*(w-.32),.583),(2*a-.307,.081,1.091),paint,STEEL)
                for x in (-a+.092,.092,a-.532):
                    rod((x,sign*(w-.317),.067),(x,sign*(w-.317),roof),.049,paint,STEEL,8)
                box((-.32,sign*(w-.326),1.107),(2*a-.218,.126,.068),timber,WOOD)
                beam((a-.455,sign*(w-.318),.061),(a+.017,sign*(b-cut),.061),.078,.192,paint,STEEL)
                rod((a-.464,sign*(w-.32),1.113),(a+.081,sign*(b-cut),1.113),.036,timber,WOOD,9)
                # Inboard compass platform, painted guard rails and a signal lamp.
                guard((a+.175,0,roof+.069),(a+.175,sign*w*.882,roof+.069),paint)
                guard((a+.175,sign*w*.882,roof+.069),(-a,sign*w*.882,roof+.069),paint)
                box((a-.527,sign*(w-.09),1.153),(.492,.264,.369),DARK,STEEL)
                rod((a-.348,sign*(w-.101),1.014),(a-.348,sign*(w-.101),1.271),.148,
                    '3b5447' if sign<0 else '68362a','glass',12)
        rod((.317,0,roof),(.317,0,roof+.704),.147,BRONZE,STEEL,15,.116)
        rod((.317,0,roof+.693),(.317,0,roof+.783),.279,timber,WOOD,16)
        ell((.317,0,roof+.791),(.227,.227,.118),BRONZE,STEEL,14)
        if seed in (2,4,6):
            rod((-a+.09,0,roof),(-a-.168,0,roof+2.347),.076,paint,STEEL,10,.039)
            rod((-a-.111,-1.217,roof+1.881),(-a-.111,1.217,roof+1.881),.044,timber,WOOD,8)
            for sign in (-1,1):
                rod((-a-.16,0,roof+2.289),(-a-.111,sign*1.217,roof+1.881),.013,DARK,STEEL,6)


def casing(v,seed,line,guard):
    rng=Random(5319+seed)
    # Engine room breadth, deck-to-deck height and fore/aft run vary
    # independently. The cargo hatches retain their quay-side clearances.
    layout,fraction,rise,fore,aft={
        0:('timber',.611,2.097,2.433,2.762),
        2:('wing',.694,2.366,2.645,2.898),
        3:('timber',.625,2.148,2.333,2.607),
        4:('low',.683,2.241,2.779,2.858),
        5:('low',.612,2.179,2.581,2.634),
        6:('wing',.686,2.272,2.73,2.767),
        7:('wing',.711,2.487,2.836,3.261),
    }[seed]
    detail=seed in (0,2)
    width=v.beam*fraction
    deck=v.freeboard+rise
    start=v.funnel-aft
    end=v.bridge+fore
    timber=('644833','715439','775637','584637')[seed%4]
    paint=('b5ab92','acaa9b','c6c1b2','baae91')[seed%4]
    # The side rail owns the corner post where its return meets it.
    # Scope the shared endpoints to this ship, including its compass deck.
    guard=partial(handrail if detail else guard, posts=set())
    _engine(v,seed,layout,start,end,width,deck,timber,paint,detail,rng)
    _cabin(v,seed,layout,deck,width,paint,timber,detail,rng,guard)
    _uptake(v,seed,width,deck,line)
    for sign in (-1,1):
        hand=sign*(width*.5+.192)
        if layout=='timber':
            guard((start,hand,deck),(end,hand,deck),timber)
        else:
            guard((start,hand,deck),(v.bridge-1.716,hand,deck),paint)
            guard((v.bridge+1.089,hand,deck),(end,hand,deck),paint)
        forward=sign<0 if layout=='timber' else sign>0
        for x,which in ((start,-1),(end,1)):
            has_steps=(which==1)==forward
            edge=width*.5-.982 if has_steps else abs(hand)
            limit=edge-.102 if detail and has_steps else edge
            guard((x,0,deck),(x,sign*limit,deck),timber)
            if has_steps:
                _ladder(x,sign*(edge+.421),v.freeboard,deck,which,
                        timber if layout=='timber' else paint,detail)
        _tender(v,seed,sign,width,deck,line)
        p=(v.bridge-2.581,sign*width*.282,deck+1.622)
        _cowl(p,sign*(.921 if layout=='wing' else .627),.246,paint,detail)
    if layout=='wing':
        # Raised, glazed engine-room skylight abaft the yellow funnel.
        x=v.funnel-2.116
        box((x,0,deck+.22),(1.295,3.694,.382),timber,WOOD)
        for side in (-1,1):
            for j in range(6):
                y=(j-3)*.593
                def p(k,h):
                    return (x+side*k*.712,y+h,deck+.773-k*.371)
                quad(p(0,0),p(1,0),p(1,.593),p(0,.593),'3d4947','glass')
                beam(p(0,0),p(1,0),.079,.079,timber,WOOD)
            beam(p(0,.593),p(1,.593),.079,.079,timber,WOOD)

def shell_ports(a,b,side,height):
    """A pair of recessed outlets turned normal to the actual sheer strake."""
    dx,dy=b[0]-a[0],b[1]-a[1]
    run=(dx*dx+dy*dy)**.5
    along=(dx/run,dy/run,0.)
    normal=(-along[1]*side,along[0]*side,0.)
    for sign in (-1,1):
        t=.5+.166*sign/run
        x,y,z=(u+t*(v-u) for u,v in zip(a,b))
        def rim(depth,r,j):
            ang=2*pi*j/28.
            if height<.41:r*=.816
            f=side*r*cos(ang)
            lift=.114 if height<.41 else .166
            return (x+along[0]*f+normal[0]*depth,
                    y+along[1]*f+normal[1]*depth,z+lift+r*sin(ang))
        rings=((-0.034,.122),(.039,.122),(.067,.116),(.073,.106),
               (.076,.091),(.068,.082),(.013,.081))
        for i,(d,r) in enumerate(rings):
            q=[rim(d,r,j) for j in range(28)]
            if i:
                colour=('665746','514738','695d51','796958','695746','504337','312820')[i]
                for j in range(28):
                    quad(last[j-1],q[j-1],q[j],last[j],colour,STEEL)
            last=q
        for j in range(28):tri(rim(d,0.,0),q[j],q[j-1],'201c19',STEEL)


def bridge_landing(v,elevation):
    """Forward and aft companionways at the main vessel's lower roof.

    Keep both step openings clear of the rails. The forward edge extends
    past the pilothouse so that the upper door opens onto solid planking.
    """
    ivory='d9d1bc'
    timber='8a7054'
    floor=6.2575
    # The broader fore end carries the cabin over the side plating.
    for a,b,r in ((-11.033,-1.218,4.274),(-1.218,6.066,4.538)):
        box(((a+b)*.5,0.,6.14),(b-a,2*r,.14),'c9bfac',STEEL)
        box(((a+b)*.5,0.,6.23),(b-a,2*r-.079,.055),'968269',WOOD)
        for s in (-1.,1.):
            box(((a+b)*.5,s*(r-.013),6.212),(b-a,.036,.112),'a59578',STEEL)
    for y in (-3.738,-2.511,-1.363,.05,1.358,2.519,3.746):
        beam((5.286,y,5.542),(5.936,y,6.047),.098,.108,'b8af99',STEEL)
        box((5.668,y,6.042),(.772,.119,.088),'b6ad99',STEEL)
        box((5.352,y,5.563),(.106,.142,.201),'b1aa97',STEEL)
    def rail(p,q,head=True,tail=True):
        n=max(1,round(dist(p,q)/1.418))
        for j in range(not head,n+tail):
            x,y=[u+(w-u)*j/n for u,w in zip(p,q)]
            rod((x,y,floor-.031),(x,y,floor+.857),.024,ivory,STEEL,9)
            rod((x,y,floor-.009),(x,y,floor+.062),.042,'998d72',STEEL,10)
        for h,r in ((.414,.016),(.855,.024)):
            rod((*p,floor+h),(*q,floor+h),r,ivory,STEEL,10)
    for fore in (False,True):
        run=2.026 if fore else 1.907
        upper=5.953 if fore else -10.934
        centre=3.664 if fore else 3.71
        clear=.429
        inner,outer=centre-clear,centre+clear
        lower=upper+(run if fore else -run)
        foot=elevation(v,lower)+.013
        rail((upper,-inner),(upper,inner),False,False)
        for sign in (-1.,1.):
            y=sign*centre
            if fore:
                rail((upper,sign*outer),(upper,sign*4.41),False)
                rail((upper,sign*4.41),(4.854,sign*4.41),False)
            else:
                rail((upper,sign*outer),(upper,sign*4.216),False)
                rail((upper,sign*4.216),(-.965,sign*4.216),False)
            steps=11
            def point(j,edge=0,lift=0.):
                t=j/steps
                return (lower+(upper-lower)*t,y+clear*edge,foot+(floor-foot)*t+lift)
            for k in range(1,steps+1):
                u,w,z=point(k)
                box((u,w,z-.033),(.221,.827,.067),timber,WOOD)
                box((u+(.094 if fore else -.094),w,z+.003),(.03,.821,.012),'735b42',STEEL)
                for edge in (-1.,1.):
                    rod((u,w+.372*edge,z-.009),(u,w+.372*edge,z+.0045),.018,'46392c',STEEL,8)
            for edge in (-1.,1.):
                beam(point(0,edge,-.033),point(steps,edge,-.033),.056,.236,'777263',STEEL)
                rod(point(0,edge,.855),point(steps,edge,.855),.026,ivory,STEEL,10)
                for k in (0,steps*.5,steps):
                    rod(point(k,edge),point(k,edge,.855),.024,ivory,STEEL,10)
                    rod(point(k,edge,.144),point(k,edge,.213),.036,'87755b',STEEL,12,.034)
                    u,w,z=point(k,edge,.062)
                    rod((u,w-.033,z),(u,w+.033,z),.017,'5a594e',STEEL,10)
                    rod((u,w-.038,z),(u,w+.038,z),.012,'89775b',STEEL,6)
                    ell(point(k,edge,.855),(.029,.029,.029),ivory,STEEL,10)

def bent_rail(a,b,rise,paint):
    """Sweep a circular pipe around both ends of a short stair."""
    ax,ay,az=a
    bx,by,bz=b
    p=(ax,ay,az+rise)
    q=(bx,by,bz+rise)
    up=norm(sub(q,p))
    path=[a]
    for end,sign in ((p,1.),(q,-1.)):
        d=.089 if sign>0 else .186
        start=(end[0],end[1],end[2]-d)
        finish=tuple(k+u*d*sign for k,u in zip(end,up))
        bend=[]
        for i in range(9):
            t=i/8.
            bend.append(tuple(u*(1.-t)**2+2.*t*(1.-t)*v+t*t*w for u,v,w in zip(start,end,finish)))
        path.extend(bend if sign>0 else bend[::-1])
    path.append(b)
    for i,(x,y,z) in enumerate(path):
        prev=norm(sub(path[i],path[max(0,i-1)]))
        nxt=norm(sub(path[min(len(path)-1,i+1)],path[i]))
        dx,_,dz=norm(tuple(u+v for u,v in zip(prev,nxt)))
        def cross(j):
            a=j*pi/7.
            return (x-.029*dz*sin(a),y+.029*cos(a),z+.029*dx*sin(a))
        ring=[cross(j) for j in range(14)]
        if i:
            for j in range(14):quad(last[j-1],last[j],ring[j],ring[j-1],paint,STEEL)
        last=ring
    for x,y,z in (a,b):
        rod((x,y,z-.021),(x,y,z+.057),.044,'665849',STEEL,14)
        rod((x,y,z+.054),(x,y,z+.069),.044,'8b7356',STEEL,14,.037)

def bulkhead_vent(u,z,seed,direction):
    """Rain cap, sloping louvres and a dark air intake under each blade."""
    count=(5 if direction>0 else 4) if seed==0 else 6
    w=.379 if seed==0 else .512
    h=count*.098+.067
    with at((u,0,z)):
        box((0,-.017,0),(w+.042,.058,h),'332e29',STEEL)
        for side in (-1.,1.):
            box((side*w*.5,-.058,0),(.033,.112,h+.023),'675947',STEEL)
            for edge in (-1.,1.):
                j=edge*(h*.5-.044)
                rod((side*w*.5,-.112,j),(side*w*.5,-.127,j),.011,'98815f',STEEL,7)
            box((0,-.062,side*h*.5),(w+.055,.137,.023),'75634c',STEEL)
        for j in range(count):
            base=(j-.5*count)*.098+.034
            # Sheet-metal folds slope away from the bulkhead.
            outline=((-.173,base-.019),(-.043,base+.048),
                     (-.043,base+.067),(-.173,base+.013))
            for i,(y,t) in enumerate(outline):
                v,r=outline[i-1]
                shade=('775e48','584738','765a48','897356')[i]
                quad((-w*.5,v,r),(-w*.5,y,t),(w*.5,y,t),(w*.5,v,r),shade,STEEL)
            corners=[(w*.5,y,t) for y,t in outline]
            quad(*corners,'765942',STEEL)
            corners=[(-w*.5,y,t) for y,t in outline]
            quad(*corners[::-1],'66523f',STEEL)


def rail_posts(a,b,n,posts):
    for k in range(n+1):
        if posts is not None and k in (0,n):
            foot=transform(a if k==0 else b)
            if foot in posts:continue
            posts.add(foot)
        yield tuple(u+(v-u)*k/n for u,v in zip(a,b))


def handrail(a,b,colour,*,posts=None):
    n=max(1,round(dist(a,b)/1.533))
    for x,y,z in rail_posts(a,b,n,posts):
        rod((x,y,z+.051),(x,y,z+.857),.025,colour,STEEL,10)
        rod((x,y,z+.031),(x,y,z+.11),.043,'88704f',STEEL,12,.036)
        ell((x,y,z+.861),(.032,.032,.031),'776349',STEEL,10)
    for h,r in ((.41,.018),(.86,.026)):
        rod((*a[:2],a[2]+h),(*b[:2],b[2]+h),r,colour,STEEL,10)


def side_lamp(side):
    """A shaded, unlit lantern on a timber screen at each bridge wing."""
    with at((4.85,side*4.56,9.05)):
        # A rolled base, rounded shoulder and a vented hood surround
        # the coloured daylight glass. No emissive navigation lights.
        box((-.008,0,-.26),(.582,.281,.52),'493b30',WOOD)
        box((0,0,.009),(.321,.269,.022),'534839',STEEL)
        lens='713930' if side>0 else '33544f'
        for z,w,r,k,shade in (
            (.012,.038,.131,.131,'544539'),(.038,.052,.131,.109,'7d6a4b'),
            (.052,.061,.109,.109,'483932'),(.227,.247,.114,.117,'554937'),
            (.247,.256,.134,.134,'87734f'),(.256,.284,.134,.081,'544639'),
            (.284,.312,.051,.047,'433732'),(.312,.318,.063,.061,'867150'),
            (.318,.331,.061,.031,'504238')):
            rod((0,0,z),(0,0,w),r,shade,STEEL,40,k)
        # A single open shade seats inside the lower ring and cap.
        for i in range(11):
            t=i/10.
            z=.059+.17*t
            radius=.092+.012*(1.-(2.*t-1.)**2)
            ring=[(radius*cos(pi*k/24.),radius*sin(pi*k/24.),z) for k in range(48)]
            if i:
                for k in range(48):quad(last[k-1],last[k],ring[k],ring[k-1],lens,'glass')
            last=ring
        for k in range(5):
            a=side*(k*2*pi/5-.314)
            x,y=.107*cos(a),.107*sin(a)
            rod((x,y,.056),(x,y,.239),.0054,'6b5842',STEEL,7)
        for x in (-.137,.137):
            for y in (-.108,.108):
                rod((x,y,.018),(x,y,.032),.012,'8b7957',STEEL,6,.011)
        box((-.183,0,-.101),(.037,.289,.817),'443831',WOOD)
        for k in (-1.,1.):
            rod((-.183,k*.147,-.418),(-.183,k*.158,-.418),.014,'997553',STEEL,8)
