"""Unidentified steamers for the outer berths and anchorage.

All proportions, the disposition of machinery and the handling of cargo
are conjectural. The near ship has its own close-up model in port.py.
Dimensions below are measured from the waterline, in metres.
"""
from math import pi, sin, cos, acos, atan2, hypot
from random import Random

from geo import box, rod, beam, quad, at
from shiphouses import casing, bent_rail
import geo
import cargo_rig
from hawser import sheave, gooseneck
from hull_lines import LOFTS, STATIONS, VESSELS, upper_deck


def edge_at(v,x):
    """Return the half-beam and actual deck elevation at a fitting."""
    u=max(STATIONS[0][0],min(STATIONS[-1][0],75*x/v.length))
    table=LOFTS[v]
    for (a,w,h),(b,r,k) in zip(table,table[1:]):
        if u<=b:
            t=(u-a)/(b-a)
            beam=(w+(r-w)*t)*v.beam/11.
            deck=v.freeboard*(1.+(h+(k-h)*t)/3.65)+upper_deck(v,u)
            return beam,deck
    raise ValueError(x)


def deck_height(v,x):
    return edge_at(v,x)[1]


def _companion_steps(v,seed):
    """Wood treads against the transverse face of the short raised decks."""
    forward=seed==2
    u=30.09375 if forward else -28.5
    direction=1 if forward else -1
    x=v.length*u/75
    rise=upper_deck(v,u)
    height=deck_height(v,x+.001*direction)
    n=4 if forward else 3
    bottom=deck_height(v,x-n*direction*.227)+.013
    rise_actual=height+.013-bottom
    y=.296*v.beam
    for sign in (-1,1):
        def step(i,s,z=0.):
            return (x-(n-i)*direction*.227,sign*y+s*.337,bottom+rise_actual*i/n+z)
        for j in range(1,n+1):
            a,b,h=step(j,0)
            box((a-direction*.113,b,h-.031),(.222,.668,.062),'775b3f','wood')
            box((a-direction*.205,b,h),(.033,.662,.008),'594632','metal')
        for side in (-1,1):
            beam(step(0,side),step(n,side),.052,.098,'5b5144','metal')
            if side==sign:
                bent_rail(step(0,side),step(n,side),.756,'715c46')
        # A dogged steel access hatch in the middle of the forecastle step.
        for z in (.068,rise-.068):
            box((x-direction*.034,sign*.632,height-rise+z),(.072,.669,.054),'685948','metal')
        box((x-direction*.021,sign*.632,height-rise*.5),(.048,.695,rise-.149),'474641','metal')
        rod((x-direction*.047,sign*.825,height-rise*.5),(x-direction*.094,sign*.825,height-rise*.5),
            .065,'856d53','metal',8)


def shell_fitting(seed,side,a,b,aft=False):
    """Mooring slots aft, a hawse with a seated anchor forward."""
    yaw=atan2(b[1]-a[1],b[0]-a[0])+(pi if side<0 else 0.)
    x,y,h=((m+n)/2 for m,n in zip(a,b))
    iron='403931'
    with at((x,y,h),yaw):
        if aft:
            z=.337
            for end in (-1,1):
                box((0,.062,z+.093*end),(.731,.123,.038),'73614e','metal')
                rod((end*.312,.084,z-.082),(end*.312,.084,z+.074),.056,'65543f','metal',12)
                rod((end*.312,.084,z+.073),(end*.312,.084,z+.109),.069,'534638','metal',12)
            box((0,.023,z),(.621,.078,.162),'22221e','metal')
            return
        # The western vessel has a smaller oval mouth set into a painted
        # rounded lip. A square doubler sits under the eastern anchor.
        iron='302f2d' if seed==0 else '393732'
        r=.289 if seed==0 else .373
        z=-.454 if seed==0 else .172
        if seed==2:
            box((0,.006,z),(.933,.151,.861),'49443f','dark')
            for u in (-.384,.384):
                for dz in (-.351,.351):
                    rod((u,.078,z+dz),(u,.111,z+dz),.032,'6a5545','dark',7)
        rod((0,-.083,z),(0,.111,z),r,iron,'dark',24)
        rod((0,.11,z),(0,.118,z),r*.783,'1c1e1b','dark',24)
        for i in range(24):
            def rim(k):
                u=k*pi/12
                return (r*cos(u),.13,z+.958*r*sin(u))
            rod(rim(i),rim(i+1),.052,'645344' if seed==0 else '514539','dark',8)
        scale=.73 if seed==0 else .994
        def pos(u,v,w):
            return (scale*u,.117+v*scale,z+scale*w)
        rod(pos(.041,.026,.056),pos(-.039,.267,-.887),.092,'37332d','dark',10,.112)
        rod(pos(-.039,.113,-.823),pos(-.039,.433,-.823),.131,iron,'dark',14)
        rod(pos(-.039,.416,-.823),pos(-.039,.469,-.823),.084,'594b3d','dark',10)
        for sign in (-1,1):
            # Curved arms, sharply widening at the palms.
            path=((.028,-.891,.101,.128),(.21,-.887,.113,.127),(.326,-.843,.099,.116),
                  (.434,-.741,.084,.103),(.487,-.635,.106,.089),(.516,-.568,.153,.078),
                  (.569,-.497,.128,.065),(.624,-.388,.063,.042),(.661,-.305,.016,.008))
            for j,(u,w,rx,ry) in enumerate(path):
                if seed==0 and j>2:
                    # A shorter, broader palm on the coaster with a heel
                    # to the shank. Keep its points within the wale recess.
                    u=.328+.831*(u-.326)
                    rx*=1.29
                    w+=.11*(u-.326)
                    ry*=.8
                ring=[]
                for k in range(14):
                    a=k*pi/7
                    dx=rx*cos(a)
                    tilt=.19 if seed==0 else .52
                    ring.append(pos(-.039+sign*(u+dx),.317-.263*u+ry*sin(a),
                                    w-tilt*dx+sign*u*(.079 if seed==0 else -.032)))
                if j:
                    for k in range(14):
                        shade='302d2a' if k in (1,2,6) else iron
                        quad(last[k-1],last[k],ring[k],ring[k-1],shade,'dark')
                last=ring
            geo.poly(last,iron,'dark')


def deck_strip(begin,end,v,seed):
    """Continuous fore-and-aft runs. Offset plank butts independently of hull stations."""
    n=round(v.beam/.217)
    for j in range(n):
        low=v.beam*(j/n-.5)+.0045
        high=v.beam*((j+1)/n-.5)-.0045
        stagger=Random(5673*(j+1)+seed)
        length=stagger.uniform(4.88,7.32)
        phase=stagger.random()*length
        x0,x1=begin[0],end[0]
        def ends(x):
            t=(x-x0)/(x1-x0)
            half=begin[1]+t*(end[1]-begin[1])-.016
            z=begin[2]+t*(end[2]-begin[2])+.013
            return (x,max(-half,min(half,low)),z),(x,max(-half,min(half,high)),z)
        first=int((x0+phase)//length)
        last=int((x1+phase)//length)
        for i in range(first,last+1):
            a=max(x0,length*i-phase+.005)
            b=min(x1,length*(i+1)-phase-.005)
            if b<=a:continue
            p,q=ends(a)
            r,s=ends(b)
            if p==q and r==s:continue
            rng=Random(24217+seed*904+j*65+i)
            tone=rng.randrange(-11,10)
            if rng.random()<.11:tone-=14
            quad(p,r,s,q,(124+tone,100+tone,78+tone),'wood')


BITT_OFFSET=.292


def bitt_station(v,x,side=1):
    a,b,_=v.point((x,side*4.22,0.))
    return a,b,deck_height(v,a)


def foundation(v,x,y,width,depth,rise,colour,cut=.027):
    """Level mounting pad with an underside following the deck sheer."""
    h=deck_height(v,x)
    lower=[]
    upper=[]
    for dx,dy in ((-1.,-1.),(1.,-1.),(1.,1.),(-1.,1.)):
        for a,b in ((dx*(.5*width-cut),dy*.5*depth),(dx*.5*width,dy*(.5*depth-cut))):
            lower.append((x+a,y+b,deck_height(v,x+a)-.005))
            upper.append((x+a,y+b,h+rise))
        if dx*dy>0:
            lower[-2:]=reversed(lower[-2:])
            upper[-2:]=reversed(upper[-2:])
    for j in range(8):
        quad(lower[j-1],lower[j],upper[j],upper[j-1],colour,'metal')
    geo.poly(upper,colour,'metal')
    geo.poly(lower[::-1],colour,'metal')
    return h+rise


def mast_foot(v,x,kind):
    """Collar around the mast partners and cast knees seated on the deck."""
    h=deck_height(v,x)
    raised=kind==2
    stops=(8,6,10)[kind]
    tone=('494339','5f5545','544535')[kind]
    if raised:
        foundation(v,x,0.,1.124,1.04,.092,'48423a',.133)
    rod((x,0.,h-.038),(x,0.,h+.124),.494,tone,'metal',28,.464)
    rod((x,0.,h+.121),(x,0.,h+.291),.382,'393834','metal',24,.25)
    rod((x,0.,h+.291),(x,0.,h+.33),.269,tone,'metal',24,.255)
    rod((x,0.,h+.33),(x,0.,h+.366),.243,'79664f','metal',24,.217)
    for j in range(stops):
        a=2*pi*(j+.5)/stops
        u,y=x+.409*cos(a),.409*sin(a)
        rod((u,y,h+.12),(u,y,h+.162),.032,'74624f','metal',6,.027)
        if j%2==0:
            beam((x+.39*cos(a-.196),.39*sin(a-.196),h+.123),
                 (x+.241*cos(a-.196),.241*sin(a-.196),h+.328),.047,.079,tone,'metal')


def capstan_position(v,side):
    """Leave space between the stopper and the step up to the forecastle."""
    edge=max(side*x+.5*size for x,size,_ in v.holds)
    x=max(v.length*.41,edge+1.47)*side
    if v is VESSELS[2] and side>0:x+=.392
    return x,deck_height(v,x)


def capstan(v,side):
    x,h=capstan_position(v,side)
    kind=VESSELS.index(v)%3
    c=('493d31','4a443c','393c38')[kind]
    if kind==0:
        rod((x,0,h-.071),(x,0,h+.124),.704,'403833','metal',34,.678)
        feet=[(x+.622*cos(j*pi/4),.622*sin(j*pi/4)) for j in range(8)]
    else:
        width,depth=(1.397,1.263) if kind==1 else (1.48,1.246)
        foundation(v,x,0.,width,depth,.126,'3d3935',.093 if kind==1 else .201)
        feet=[(x+dx,dy) for dx in (-.545,.545) for dy in (-.452,.452)]
        if kind==2:feet+=[(x+dx,0.) for dx in (-.66,.66)]
    for u,y in feet:
        rod((u,y,h+.117),(u,y,h+.139),.061,'564e40','metal',12)
        rod((u,y,h+.137),(u,y,h+.184),.043,'514235','metal',6,.04)
        rod((u,y,h+.183),(u,y,h+.194),.027,'453c30','metal',8,.026)
    for a,b,r,t,colour in ((.119,.213,.591,.583,c),(.213,.283,.479,.469,'393733'),
                            (.283,.391,.432,.326,c),(.391,.833,.326,.324,'60513d'),
                            (.833,.954,.324,.44,c)):
        rod((x,0,h+a),(x,0,h+b),r,colour,'metal',36,t)
    # Keep the groove at the actual line radius. The smaller cast head
    # has bar sockets, the eastern ship carries a sloping cap and oil cup.
    top=(1.093,1.057,1.015)[kind]
    r=(.447,.511,.56)[kind]
    rod((x,0,h+.948),(x,0,h+.974),.447,c,'metal',36,r)
    rod((x,0,h+.974),(x,0,h+top),r,c,'metal',36)
    rod((x,0,h+top),(x,0,h+top+.019),r,'655140','metal',36,r-.024)
    if kind==0:
        for j in range(6):
            a=j*pi/3+.18
            for depth,w,tone in ((r-.009,.131,'665644'),(r+.002,.091,'24211f')):
                box((x+depth*cos(a),depth*sin(a),h+1.034),(.024,w,w*.684),tone,'metal',a)
        rod((x,0,h+top+.014),(x,0,h+top+.098),.289,'594635','metal',24,.184)
    elif kind==1:
        rod((x,0,h+top+.017),(x,0,h+top+.039),.341,'423931','metal',32,.335)
    else:
        rod((x,0,h+top+.015),(x,0,h+top+.112),.361,'4b4840','metal',28,.223)
        for j in range(6):
            a=j*pi/3
            beam((x+.407*cos(a),.407*sin(a),h+top+.028),
                 (x+.18*cos(a),.18*sin(a),h+top+.127),.032,.041,'5b5144','metal')
    hub=h+top+(.098,.039,.112)[kind]
    rod((x,0,hub-.014),(x,0,hub+.023),.146,'3e3932','metal',24,.126)
    rod((x,0,hub+.023),(x,0,hub+.034),.067,'6c5542','metal',12,.059)
    rod((x,0,hub+.033),(x,0,hub+.05),.043,'382e27','metal',8)
    if kind==2:
        rod((x,0,hub+.041),(x,0,hub+.109),.027,'847355','metal',8,.046)
        rod((x,0,hub+.109),(x,0,hub+.122),.053,'73654f','metal',12,.049)
    count=(6,12,9)[kind]
    for i in range(count):
        a=(i+.39*side)*2*pi/count
        u=x+(.351,.251,.451)[kind]*cos(a)
        y=(.351,.251,.451)[kind]*sin(a)
        foot=h+top+(.019,.039,.019)[kind]
        rod((u,y,foot-.003),(u,y,foot+.012),.046,'544538','metal',12)
        rod((u,y,foot+.012),(u,y,foot+.039),.034,'373331' if i%5 else '614a38','metal',6,.031)
    if side<0:
        for s in (-1,1):
            u=x+.39
            y=1.324*s
            foundation(v,u,y,.887,.434,.124,c)
            for t in (-1,1):
                rod((u+t*.249,y,h+.082),(u+t*.249,y,h+.547),.107,'3a3431','metal',18)
                rod((u+t*.249,y,h+.542),(u+t*.249,y,h+.615),.149,'554839','metal',22)


def _whip_end(points,v):
    """A single fine cord, just above the cut end of the hawser."""
    from math import dist
    # Walk the curved axis at constant distance. The whipping keeps
    # its original pitch where the tail turns tightly on the deck.
    lengths=[0.]
    for a,b in zip(points[:10],points[1:11]):
        lengths.append(lengths[-1]+dist(a,b))
    def at_length(d):
        i=next(i for i,z in enumerate(lengths[1:]) if z>=d)
        t=(d-lengths[i])/(lengths[i+1]-lengths[i])
        return geo.add(geo.mul(points[i],1.-t),geo.mul(points[i+1],t))
    turns=[]
    for j in range(137):
        theta=pi*j/11.
        d=.018+.00061*j
        q=at_length(d)
        u,w,t=geo.axes(at_length(d-.012),at_length(d+.012))
        r=.064-.007*max(0.,1.-min(j,136-j)/8.)
        p=geo.add(q,geo.add(geo.mul(u,r*cos(theta)),geo.mul(w,r*sin(theta))))
        turns.append((*p[:2],max(p[2],deck_height(v,p[0])+.0191)))
    u,_,_=geo.axes(turns[0],turns[1])
    for i,p in enumerate(turns):
        t=geo.norm(geo.sub(turns[min(len(turns)-1,i+1)],turns[max(0,i-1)]))
        w=geo.norm(geo.cross(t,u))
        u=geo.cross(w,t)
        q=[geo.add(p,geo.add(geo.mul(u,.00586*c),geo.mul(w,.00586*a))) for c,a in geo.circle(8)]
        if i:
            for j in range(8):quad(last[j-1],last[j],q[j],q[j-1],'796343','straw')
        else:geo.poly(q[::-1],'796343','straw')
        last=q
    geo.poly(q,'796343','straw')


def hawser_seat(v,side,lead):
    """One or two turns, tangent at both the lead and the stopper."""
    x,h=capstan_position(v,side)
    r=.384
    small=v is VESSELS[0]
    eastern_fore=v is VESSELS[2] and side>0
    setback=0.589 if eastern_fore else .563 if small else .667
    p=(x-side*setback,.741 if small else .62,h+.411)
    def tangent(pt,sign):
        dx,y=pt[0]-x,pt[1]
        return atan2(y,dx)+side*sign*acos(r/hypot(dx,y))
    start=tangent(lead,1)
    finish=tangent(p,-1)+side*(2 if small else 4)*pi
    q=(x+r*cos(finish),r*sin(finish),h+.488)
    length=hypot(p[0]-q[0],p[1]-q[1])
    ux,uy=(q[0]-p[0])/length,(q[1]-p[1])/length
    # The tail comes off the drum tangentially and takes a full turn
    # round the smaller stopper. Its end lies on the actual sloping deck.
    neck=.182
    cx=p[0]-neck*side*uy
    cy=p[1]+neck*side*ux
    theta=atan2(p[1]-cy,p[0]-cx)
    rise=h+.101-deck_height(v,cx)
    foundation(v,cx,cy,.379,.367,rise,'453f36',.063)
    for z,t,u,w,tint in ((.097,.138,.15,.138,'45392f'),(.136,.491,.124,.124,'514236'),
                         (.49,.517,.132,.17,'624d37'),(.517,.553,.17,.166,'433a33'),
                         (.553,.568,.166,.149,'69543f')):
        rod((cx,cy,h+z),(cx,cy,h+t),u,tint,'metal',22,w)
    points=[]
    loose=(0.390 if side>0 else .441) if v is VESSELS[2] else .663 if small else .648
    for j in range(25):
        t=j/24
        a,b=p[0]-ux*loose*(1.-t),p[1]-uy*loose*(1.-t)
        c=deck_height(v,a)+.075
        lift=min(1.,t/(.903 if loose<.5 else .93))
        points.append((a,b,c+(h+.241-c)*lift*lift*(3.-2.*lift)))
    if v in VESSELS[:3]:
        # Lay the unused end against the planks. The shorter arcs
        # leave the after bitts and the edge of the raised deck clear.
        radius=(.349 if side<0 else .387) if small else (.318 if side>0 else .346)
        turn=(2.671 if side<0 else 4.102) if small else (1.993 if side<0 else 2.55)
        if v is VESSELS[2]:
            radius=.161
            turn=1.521 if side>0 else 1.24
        phi=atan2(-uy,-ux)
        count=round(turn*radius/.022)
        x0,y0,_=points[0]
        bend=[]
        for j in range(count,0,-1):
            angle=phi-side*turn*j/count
            r=radius*(1.+.063*sin(j*.117)+.018*cos(j*.18))
            a=x0-side*r*(sin(angle)-sin(phi))
            b=y0+side*r*(cos(angle)-cos(phi))
            bend.append((a,b,deck_height(v,a)+.075))
        points=bend+points
    _whip_end(points,v)
    for j in range(1,55):
        t=j/54.
        a=theta+side*2*pi*t
        points.append((cx+neck*cos(a),cy+neck*sin(a),h+.241+.17*t))
    for j in range(1,25):
        t=j/24
        points.append(tuple(a+(b-a)*t for a,b in zip(p,q)))
    for j in range(1,153):
        t=j/152
        angle=finish+t*(start-finish)
        points.append((x+r*cos(angle),r*sin(angle),h+.488+(.214 if small else .276)*t))
    return points


def purchase(v,x,y,p,line):
    """Eye plate with a pin, twin strap ends and a short turnbuckle."""
    h=deck_height(v,x)
    # The sides contract fastest at the short poop. Fit the full plate
    # within the actual loft, including the two outboard corners.
    limit=min(edge_at(v,x+dx)[0] for dx in (-.22,0.,.22))-.247
    assert limit>0.
    y=max(-limit,min(limit,y))
    foundation(v,x,y,.44,.37,.131,'403c38')
    for s in (-1,1):
        box((x,y+s*.082,h+.18),(.181,.047,.191),'5a5145','metal')
    rod((x,y-.154,h+.224),(x,y+.154,h+.224),.052,'544938','metal',12)
    seat=(x,y,h+.224)
    def along(d):
        q=d/max(.001,sum((a-b)**2 for a,b in zip(p,seat))**.5)
        return tuple(a+(b-a)*q for a,b in zip(seat,p))
    line(seat,along(.177),.041,'5e5646')
    rod(along(.154),along(.359),.067,'514738','metal',10,.052)
    line(along(.352),p,.027,'3e3934',.049)


def _hold(h,x,length,beam_width,crown,seed):
    from hatchwork import hatch
    hatch(x,h,length,beam_width,crown,seed)


def _rig(v, seed, line,winch):
    h=v.freeboard
    heads=[]
    for index,(x, height, booms) in enumerate(v.masts):
        top=(x-.023*height,0,h+height)
        heads.append(top)
        spar='7a6446' if index else '63513e'
        if seed in (0,2):
            mast=cargo_rig.Mast(v,seed,index,spar)
            for s in (-1,1):
                mast.stay(x+2.1,s*v.beam*.376,'high',purchase)
                mast.stay(x-1.34,s*v.beam*.389,'low',purchase)
            end=(-1,1)[index]
            mast.stay(end*v.length*.455,0.,'end',purchase)
            heads[-1]=mast.antenna()
            line=cargo_rig.wire
        else:
            rod((x,0,h),top,.21 if booms else .122,spar,'metal',14,.069)
            yard=(x-.019*height,0,h+height*.82)
            rod((yard[0],-2.,yard[2]),(yard[0],2.,yard[2]),.053,spar,'wood',8)
            for s in (-1,1):
                purchase(v,x+2.1,s*v.beam*.376,top,line)
                purchase(v,x-1.34,s*v.beam*.389,yard,line)
                line(top,(yard[0],s*2.,yard[2]),.025,'443d31',.061)
        heel=x-.023*1.27
        if booms:
            mast_foot(v,x,seed%3)
            for d in (.779,.943):
                rod((heel,0,h+d),(heel,0,h+d+.151),.251,'433d35','metal',18)
        for k, run in enumerate(booms):
            side=1 if k else -1
            p=(heel,side*.459,h+1.27)
            tip=(x+run,side*(1.26+seed*.11),h+height*(.45 if k else .29)+.3)
            gooseneck(geo,p,tip,'927554' if k else 'a18760')
            if seed in (0,2):
                mast.lift(side,tip,p)
                collar=geo.add(tip,geo.mul(geo.norm(geo.sub(p,tip)),.128))
                anchor=cargo_rig.eye_at_tip(collar,side,(x,side*2.47,h+.221),.146,True)
            else:
                anchor=(tip[0],tip[1]+side*.121,tip[2])
                line(anchor,yard,.031,'4c4035',.073)
            purchase(v,x,side*(3.268 if seed==5 else 2.47),anchor,line)
            hoist=(.638 if k else .614) if seed==2 else .0
            low=(*tip[:2],h+1.886+.164*sin(k+seed)+hoist*(tip[2]-h-1.886))
            if seed in (0,2):
                drum=winch(x+(1.123 if run>0 else -1.123),side*1.126,side,v)
                low=cargo_rig.hoist(tip,p,drum,low[2],.146,.107)
            else:
                sheave(geo,tip,.146,pi/2,hook=False)
                for sign in (-1,1):
                    line((tip[0]+sign*.12,tip[1],tip[2]),(low[0]+sign*.088,low[1],low[2]),.016,'493d31')
                sheave(geo,low,.107,pi/2)
            if seed==2:
                # The aft runner hangs lowest over the tarpaulin.
                # Its steadying line leads clear of the outboard seam.
                lead=.408 if index==0 and side<0 else .331
                cargo_rig.hook_haul(v,tip[0]-.619,side*v.beam*lead,low,.107,purchase)
    if len(heads)==2:
        line(heads[0],heads[1],.022,'41382f',.63)
    if seed in (0,2):return
    for side in (-1,1):
        p=heads[0 if side<0 else -1]
        if abs(side*v.length*.455-p[0]) < v.length*.33:
            purchase(v,side*v.length*.455,0.,p,line)


def outfit(seed, line, guard,winch):
    v=VESSELS[seed]
    casing(v,seed,line,guard)
    if seed in (0,2):_companion_steps(v,seed)
    _rig(v,seed,line,winch)
    for x,length,camber in v.holds:
        deck=deck_height(v,x)-.018
        if seed>2:
            # Compensate for the deck sheer under long hatch coamings.
            outer=max(deck_height(v,x+d*(length*.5+.097)) for d in (-1.,1.))
            deck=max(deck,outer-.109)
        _hold(deck,x,length,v.beam,camber,seed)
    for s in (-1,1):
        for x in (-24.7,24.7):
            a,b,h=bitt_station(v,x,s)
            pair=s>0 and seed in (0,2)
            foundation(v,a,b,1.167 if pair else .641,.569,.101,'494034')
            for dx in ((-BITT_OFFSET,BITT_OFFSET) if pair else (0.,)):
                u=a+dx
                rod((u,b,h+.095),(u,b,h+.59),.18,'53463c','metal',24)
                rod((u,b,h+.59),(u,b,h+.651),.23,'3d3937','metal',32,.227)
                rod((u,b,h+.651),(u,b,h+.67),.227,'564a3d','metal',32,.211)
                rod((u,b,h+.087),(u,b,h+.139),.223,'453e36','metal',16)
        capstan(v,s)
        # Fit the portholes between the rivet rows rather than passing
        # the western timber wale through the glass or the rain brows.
        for i in range(6):
            if seed==2 and i==3:continue
            x=v.bridge+1.14-i*1.67
            if abs(x)>v.length*.22:continue
            y=edge_at(v,x)[0]*.99*s
            z=v.freeboard*(.609 if seed==0 else .746 if seed==2 else .666)
            rod((x,y-.08*s,z),(x,y+.047*s,z),.171,'665844','metal',24)
            shade=('293536','2e3939','425052','293438')[(i+seed+s)%4]
            rod((x,y+.047*s,z),(x,y+.055*s,z),.124,shade,'glass',24)
            if seed<3:
                if i==2 and seed==2:
                    rod((x,y+.05*s,z),(x,y+.084*s,z),.136,'554c42','metal',24,.109)
                for k in range(9):
                    def eye(j):
                        a=pi*j/9
                        return x+.178*cos(a),y+.051*s,z+.187*sin(a)
                    rod(eye(k),eye(k+1),.017,'3c3831','metal',6)
                for dz in (-.045,.045):
                    rod((x-.146,y+.042*s,z+dz),(x-.146,y+.081*s,z+dz),.016,'70624c','metal',6)
    # A short run of hatch battens, with a coaming kept clear of the mooring leads.
    for i in range(4):
        box((v.bridge+1,-v.beam*.397,v.freeboard+.047+.069*i),
            (5.8-.21*i,.41,.064),'907659','wood')
