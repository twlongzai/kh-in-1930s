"""Takao harbour. Local origins at vessel waterline or on the quay surface.
Dimensions in metres. See refs/港灣與工業.md for the evidence and approximations.
"""
from math import pi, sin, cos, sqrt, atan2, acos
from shed_sizes import OPEN_SIZE, SHED_SCALE
from random import Random
from geo import at, box, beam, rod, ell, tri, quad
from coasters import foundation, mast_foot, BITT_OFFSET, bitt_station, LOFTS, upper_deck, edge_at, shell_fitting, VESSELS, deck_strip, deck_height, capstan, hawser_seat, outfit, purchase
import port_goods as goods
import hull_lines
from bundles import tie_band
import lighters
import lifeboats
import ballast
import gantries
import cargo_rig
from shiphouses import uptake_shell, bridge_landing, shell_ports, side_lamp, rail_posts
from rolling_stock import axle, coupler, boarding_step
from hawser import sheave, gooseneck, fairlead, bollard, spliced_eye, roller_height, bitt_eye

iron, rail, soot, coal, chalk, ochre, teak, oil, rope, pane = (
    '494441','726b5f','282927','24272a','ddd6c1','b88b56','916746','493b30','826c50','35434a')
M,W,F='metal','wood','fabric'

# Keep the iron tyres of the parked carts off both stock rails.
BARROWS=((-56.,-58.134,-.31),(-31.81,-56.88,3.21),(1.74,-57.347,-1.14),
         (40.683,-61.944,3.82),(72.85,-62.49,.712),(101.,-56.59,1.12),(157.,-58.081,.61))

def _line(a,b,r=.019,c=soot,sag=.0):
    if not sag:
        rod(a,b,r,c,M,5)
        return
    p=a
    for i in range(1,8):
        t=i/7
        q=tuple(x+t*(y-x) for x,y in zip(a,b))
        q=(*q[:2],q[2]-4*t*(1-t)*sag)
        rod(p,q,r,c,M,5)
        p=q

def _post(x,y,z,h,r,c=iron,r2=None,n=12):
    rod((x,y,z),(x,y,z+h),r,c,M,n,r2)

def _guard(a,b,c=chalk,*,posts=None):
    num=max(1,round(sqrt(sum((p-q)**2 for p,q in zip(a,b)))/1.65))
    for x,y,z in rail_posts(a,b,num,posts):
        _post(x,y,z,.86,.027,c,n=5)
    for h in (.41,.86):
        _line((*a[:2],a[2]+h),(*b[:2],b[2]+h),.022,c)

def _steamer_shell(paint,seed):
    # Full-size hull only. Fair the half-breadths and sheer line with monotone
    # Hermite tangents. The almost plumb stem is a visual reading of the
    # 1926 sailing notice, not the lines plan or proportions of Batavia Maru.
    vessel=VESSELS[seed]
    line=LOFTS[vessel]
    rng=Random(219+seed)
    levels,stripe,pt=hull_lines.plating(seed,paint)
    top=len(levels)-1
    for i,(x,_,_) in enumerate(line[:-1]):
        lift=upper_deck(vessel,(x+line[i+1][0])*.5)
        def deck(k,side):
            a,b,h=pt(k,top,side)
            return (a,b,h+lift)
        quad(deck(i,-1),deck(i+1,-1),deck(i+1,1),deck(i,1),'42372b' if seed<3 else '7b6a56',W)
        if seed<3:
            deck_strip(deck(i,1),deck(i+1,1),vessel,seed)
        if lift:
            j=i+1 if seed==0 else i
            other=j+1 if seed==0 else j-1
            if not upper_deck(vessel,(line[j][0]+line[other][0])*.5):
                quad(pt(j,top,-1),pt(j,top,1),deck(j,1),deck(j,-1),paint,M)
                _line(deck(j,-1),deck(j,1),.036,iron)
                for s in (-1,1):
                    x1,y1,z1=deck(j,s)
                    _line((x1,y1-.055*s,z1-.044),(x1,y1-.055*s,z1+.78),.037,iron)
        for side in (-1,1):
            for j in range(top):
                corners=[pt(i,j,side),pt(i+1,j,side),pt(i+1,j+1,side),pt(i,j+1,side)]
                if side>0:corners.reverse()
                color=levels[j][2]
                if color==paint:
                    tone=round(rng.randrange(-3,4)*.399)
                    color=tuple(v+tone for v in bytes.fromhex(paint))
                quad(*corners,color,M)
            a,b=deck(i,side),deck(i+1,side)
            if lift:
                quad(pt(i,top,side),pt(i+1,top,side),b,a,paint,M)
                _line(a,b,.048,'665440')
            if seed in (0,2):
                if i==hull_lines.HAWSE[seed]:
                    shell_fitting(seed,side,pt(i,top,side),pt(i+1,top,side))
                if i==(10 if seed==0 else 12):
                    shell_fitting(seed,side,a,b,True)
            h=.78 if i<20 or i>=44 else .273
            # Bulwarks follow the sheer and meet without a daylight gap.
            ta,tb=[(u,v,w+h) for u,v,w in (a,b)]
            quad(a,b,tb,ta,paint,M)
            _line(ta,tb,.046,iron)
            if 20<=i<44:
                _guard((*a[:2],a[2]+.21),(*b[:2],b[2]+.21),iron)
            if seed>2:continue
            # Run the plate lines through the centre section too. Use
            # the same loft and land coordinates on both sides. A local
            # stream for the central rivets leaves the other tones intact.
            rivets=Random(6973+33*i+side) if seed==1 and 24<=i<39 else rng
            # Place seams and rivets directly on the loft, including the
            # narrowing courses on the stem and the counter stern.
            outward=(.48 if x>32 else -.54 if x<-32 else .0)
            def skin(level,t,offset=.013,dz=.0):
                u,v=pt(i,level,side),pt(i+1,level,side)
                return (u[0]+(v[0]-u[0])*t+outward*offset,
                        u[1]+(v[1]-u[1])*t+side*offset,
                        u[2]+(v[2]-u[2])*t+dz)
            rows=hull_lines.RIVETS[seed]
            lower=3
            for k in rows:
                _line(skin(k,0),skin(k,1),.011 if seed==0 else .012,'403f3b')
                pitch=(.236,.165,.147)[seed]
                count=max(1,round((line[i+1][0]-x)/pitch))
                for m in range(count):
                    t=(m+.4)/count
                    fastener=rivets.choice(('5d574d','4d4b42','726a5c','584f41'))
                    rod(skin(k,t,-.021,-.046),skin(k,t,.011,-.046),.020,fastener,M,7,.012)
                # Carry the strake past the five portlights on the eastern
                # ship. The last eye and the old station share a jamb.
                joint=i
                if seed==2 and k==12 and i in (35,36):joint=71-i
                if (joint+k//2*2+2*seed-2)%((6,5,7)[seed])==0:
                    # Each butt terminates at a real lap. Follow even the
                    # small proud step at the edge, wrapping the sheer stripe
                    # over the joint rather than crossing it with black iron.
                    for j in range(k,lower,-1):
                        shade=stripe if j==11 else '3e3e3b'
                        _line(skin(j,0,.0045),skin(j-1,0,.0045),.0087,shade)
                lower=k
            if seed==0 and 4<i<57 and not 52<=i<=54:
                # Timber rubbing wale, terminating short of the stem.
                beam(skin(9,0,.048),skin(9,1,.048),.102,.171,'55402e',W)
                if i in (51,55):
                    a1,b1=(.852,1.) if i==51 else (0.,.148)
                    beam(skin(9,a1,.048),skin(9,b1,.048),.114,.184,'51473d',M)
                for t in (.14,.81):
                    rod(skin(9,t,.083),skin(9,t,.121),.019,'85705a',M,7)
            if seed==2 and i in hull_lines.DRAINS[seed]:
                shell_ports(a,b,side,h)
            if seed!=2 and i in hull_lines.DRAINS[seed]:
                m=skin(12,.5,.031,.179)
                b=skin(12,.76,.033,.179)
                u,v=m[:2]
                angle=.41*side if x<0 else -.39*side
                box(m,(.44,.082,.177),'665848',M,angle)
                box((u,v+side*.053,m[2]),(.358,.049,.102),'101612',M,angle)
                box((u,v+side*.08,m[2]-.086),(.471,.186,.035),'766552',M,angle)
            if i>=50 or i<9:
                # Open rail, timber cap, light knees atop the raised bulwark.
                opening=seed<3 and side>0 and i in (6,7,56,57)
                if not opening or i in (6,56):
                    _line(ta,(*ta[:2],ta[2]+.74),.023,iron)
                for h1,r1 in ((.362,.016),(.74,.031)):
                    if opening and h1<.5:continue
                    _line((*ta[:2],ta[2]+h1),(*tb[:2],tb[2]+h1),r1,iron)
                if i in (8,len(line)-2):
                    _line(tb,(*tb[:2],tb[2]+.74),.027,iron)
                    # Bring the terminal brace inboard before it passes the
                    # cap. The stem plate narrows to a few centimetres here.
                    run=-.29 if i>=50 else .0
                    _line((*tb[:2],tb[2]+.38),(tb[0]+run,tb[1]*.864,tb[2]-.73),.025,iron)
                if i%3==0:
                    # Land the head on the inside edge of the cap. Keep
                    # both toes inside even at the narrow ends of the ship.
                    breadth=abs(ta[1])
                    inset=min(.086,breadth*.522)
                    toe=min(.512*breadth,max(.148,breadth*.14))
                    _line((ta[0],ta[1]-side*inset,ta[2]-.009),
                          (ta[0],ta[1]-side*toe,ta[2]-.78),.044,iron)
    for i in (0,len(line)-1):
        for j in range(top):
            quad(pt(i,j,-1),pt(i,j,1),pt(i,j+1,1),pt(i,j+1,-1),levels[j][2],M)
        # The rounded stem follows the actual plate intersections all the way
        # below the water. Match the red antifouling band at the forefoot.
        for j in (0,1,2):
            rod(pt(i,j,0),pt(i,j+1,0),.059,levels[j][2],M,12)
        for j in (3,5,7,9):
            end=j+2 if j<9 else top
            rod(pt(i,j,0),pt(i,end,0),.061,paint,M,12)
        rise=.78+upper_deck(vessel,line[i][0])
        def end(side):
            x,y,z=pt(i,top,side)
            return x,y,z+rise
        quad(pt(i,top,-1),pt(i,top,1),end(1),end(-1),paint,M)
        rod(pt(i,top,0),end(0),.061,paint,M,12)

def _hatch(x,h,l):
    from hatchwork import hatch
    crown=next(rise for u,length,rise in VESSELS[1].holds if x==u)
    hatch(x,h,l,VESSELS[1].beam,crown,1)


def _cabin_door(p,angle,light,swing):
    """Painted timber panels, an inset sill, hinge straps and brass latch."""
    with at(p,angle):
        finish='73563e' if swing==1 else '66513b'
        frame='996f50' if swing==1 else '866649'
        box((0,.017,1.013),(.841,.061,1.936),'3c3830',W)
        box((0,.063,1.008),(.741,.049,1.836),finish,W)
        for side in (-1,1):
            box((side*.413,.078,1.014),(.057,.136,1.977),'c2bba5',M)
            box((side*.331,.11,1.012),(.066,.049,1.836),frame,W)
        for z in (.073,.943,1.91):
            box((0,.115,z),(.748,.046,.087),frame,W)
        box((0,.084,2.012),(.93,.213,.067),'a29880',M)
        box((0,.122,.049),(.864,.247,.095),'645542',M)
        for i in range(5):
            xx=.126*(i-2)
            tint=('806046','815d43','73563a','876343','795a41')[i]
            box((xx,.092,.504),(.118,.032,.783),tint,W)
        if light:
            box((0,.108,1.455),(.573,.015,.666),'314349','glass')
            box((0,.126,1.445),(.031,.033,.72),finish,W)
            for z in (1.125,1.77):
                box((0,.126,z),(.597,.042,.036),frame,W)
        else:
            for z in (1.15,1.66):
                box((0,.097,z),(.548,.033,.338),'7d5f44',W)
                for t in (-1,1):
                    box((0,.116,z+t*.176),(.56,.037,.032),'9c7958',W)
        for z in (.269,1.096,1.764):
            box((swing*.317,.141,z),(.144,.029,.053),'554834',M)
            _post(swing*.373,.157,z-.048,.096,.018,'897055',n=8)
        x=-swing*.281
        box((x,.142,1.015),(.072,.024,.196),'514a3e',M)
        rod((x,.151,1.049),(x,.227,1.049),.023,'917c5b',M,10)
        rod((x,.226,1.049),(x+.128*swing,.237,1.035),.021,'b79b68',M,10,.016)


def _lifebuoy(centre,angle,phase,tilt,faded=False):
    """Seamed canvas outer skin and four bands under a loose grab line."""
    from hawser import round_tube
    tint_id=abs(round(100*centre[1]))%4
    main,bands=(('c29d78','d8cdb4') if faded else
                (('c7bca5','70543b'),('ded3be','98846a'),('d2c8b5','89785e'),
                 ('cdbfa2','715b43'))[tint_id])
    with at(centre,angle):
        n,m=64,12
        size=.288+.009*sin(phase*8.)
        thickness=.065+.006*cos(phase*11.)
        def path(i,r,depth=0.):
            t=i*2*pi/n+phase
            return (r*cos(t),depth+tilt*cos(t),r*sin(t))
        def skin(i,j):
            v=2*pi*j/m
            r=thickness+.0017*sin(i*2*pi/4+phase)+.0011*sin(i*2*pi/8-v)
            return path(i,size+r*cos(v),r*sin(v))
        def grab(i):
            t=2*pi*i/n
            sag=(.043+.019*sin(t+phase)+.01*cos(3*t+phase))*sin(t*2)**2
            x,y,z=path(i,size+thickness+.013+sag,.012+.013*sin(t*2)+.007*cos(t))
            return x,y,z-.42*sag
        for i in range(n):
            band=i%16
            extra=band==14 and (i//16+tint_id)%3==1
            tint=bands if band in (15,0,1) or extra else main
            for j in range(m):
                quad(skin(i,j),skin(i,j+1),skin(i+1,j+1),skin(i+1,j),tint,F)
            if not band:
                for side in (-1,1):
                    rod(path(i,size+.033,side*.044),grab(i),.011,'675340','straw',7)
        round_tube(goods.g,[grab(i) for i in range(n+1)],.012,'8d785a',8,'straw')
        for side in (-1,1):
            u=.124*side
            box((u,-.101,.236),(.048,.145,.177),'655948',M)
            rod((u,-.158,.284),(u,.031,.284),.021,'867055',M,8)
            rod((u,-.127,.168),(u,-.175,.168),.025,'4b4138',M,8)


def _deckhouse(x,w,d,z,h,windows):
    assert z<8.5
    box((x,0,z+h/2),(w,d,h),chalk,M)
    if z<4.:
        bridge_landing(VESSELS[1],deck_height)
    else:
        box((x,0,z+h),(w+.58,d+.58,.14),'c9bfac',M)
        box((x,0,z+h+.09),(w+.44,d+.44,.055),'968269',W)
    for s in (-1,1):
        for i in range(windows):
            xx=x+w*((i+.5)/windows-.5)
            if z<4 and i in (0,4,5,9,10):
                if i in (0,5,9):
                    for k in range(6):
                        box((xx,s*(d/2+.065),z+1.04+k*.084),(.46,.109,.042),'686a61',M)
                continue
            # The middle house projects past the side walk. Access is
            # from the forward landing, not through the exposed flank.
            if i==1 and h>2.1 and not 5.<z<8.:
                _cabin_door((xx,s*d/2,z),0 if s>0 else pi,True,s)
                continue
            box((xx,s*(d/2+.07),z+h-.77),(.71,.08,.67),oil,W)
            tone=('526769','647675','31464c','202a2d','4b5753')
            for k in (-1,1):
                glass=tone[(i+int(w)+s+k)%5]
                tilt=.016*sin(i*4.1+s+k*.22)
                def light(u,v):
                    return (xx+.293*k*u,s*(d/2+.128+tilt*v),z+h-.77+.277*v)
                quad(light(0,-1),light(1,-1),light(1,1),light(0,1),glass,'glass')
            box((xx,s*(d/2+.145),z+h-.77),(.034,.032,.58),'6e5941',W)
            box((xx,s*(d/2+.122),z+h-.403),(.79,.274,.048),'b4af9e',M)
            box((xx,s*(d/2+.126),z+h-1.113),(.75,.197,.06),'a0957e',W)
        for i in range(6):
            y=d*((i+.5)/6-.5)
            if i in (1,2,4):
                depth=x+s*w/2
                rod((depth,y,z+1.53),(depth+.065*s,y,z+1.53),.193,'827562',M,24)
                dye=('304445','617276','313e46','374745','19282b')[(i+int(z)+s)%5]
                tilt=.017*sin(i*3.731+z+s)
                def pane_point(j,r):
                    a=j*pi/12
                    return (depth+s*(.089+tilt*sin(a)),y+r*cos(a),z+1.53+r*sin(a))
                for j in range(24):
                    tri((depth+s*.089,y,z+1.53),pane_point(j,.147),pane_point(j+1,.147),dye,'glass')
                    quad(pane_point(j,.147),pane_point(j+1,.147),pane_point(j+1,.17),pane_point(j,.17),'716656',M)
                for j in range(10):
                    def drip(k):
                        angle=k*pi/10
                        return (depth+s*.106,y+.221*cos(angle),z+1.53+.218*sin(angle))
                    rod(drip(j),drip(j+1),.019,'a89e8b',M,8)
            if i==(3 if z<4 else 0):
                _cabin_door((x+s*w/2,y,z),-s*pi/2,z>5,-s)
        if z>4.:
            _guard((x-w/2-.22,s*(d/2+.22),z+h+.1),(x+w/2+.22,s*(d/2+.22),z+h+.1))

def _winch(x,y,side,v):
    """Geared cargo winch with two cheeks, brake band and a return lead."""
    z=deck_height(v,x)
    foundation(v,x,y,1.17,1.126,.163,'514638',.097)
    for i in (-1,1):
        # Side bearing and the thin retaining flange on the drum.
        rod((x,y+i*.322,z+.566),(x,y+i*.46,z+.566),.183,'594d3e',M,28,.167)
        rod((x,y+i*.207,z+.566),(x,y+i*.221,z+.566),.388,'625541',M,36,.385)
        rod((x,y+i*.273,z+.566),(x,y+i*.29,z+.566),.281,'4a3d33',M,28,.266)
        rod((x,y+i*.289,z+.566),(x,y+i*.325,z+.566),.183,'5c4d3b',M,28,.174)
        box((x,y+i*.399,z+.341),(.745,.104,.529),'473f35',M)
        rod((x,y+i*.211,z+.566),(x,y+i*.286,z+.566),.382,'514c41',M,36,.363)
        rod((x,y+i*.281,z+.566),(x,y+i*.522,z+.566),.144,'71604c',M,28)
        for sign in (-1,1):
            _post(x+sign*.491,y+i*.445,z+.156,.048,.047,'635648',n=6)
            beam((x+sign*.113,y+i*.401,z+.593),(x+sign*.431,y+i*.401,z+.19),.067,.084,iron,M)
    rod((x,y-.209,z+.566),(x,y+.211,z+.566),.226,'403b34',M,36)
    # The hoist uses the axis centre to set the final departure angle.
    drum=(x,y,z+.566)
    if v is VESSELS[0]:
        # Spoked winding wheel on an exposed bronze boss.
        rod((x,y-side*.51,z+.566),(x,y-side*.539,z+.566),.125,'615340',M,24,.108)
        rod((x,y-side*.536,z+.566),(x,y-side*.552,z+.566),.064,'4c4034',M,28)
        rod((x,y-side*.551,z+.566),(x,y-side*.56,z+.566),.064,'615741',M,28,.053)
        rod((x,y-side*.559,z+.566),(x,y-side*.569,z+.566),.026,'4c4034',M,6,.023)
        for j in range(6):
            a=pi*j/3
            u,w=x+.087*cos(a),z+.566+.087*sin(a)
            rod((u,y-side*.536,w),(u,y-side*.554,w),.013,'79654a',M,6)
        rod((x,y+side*.467,z+.566),(x,y+side*.621,z+.566),.098,'79634c',M,28,.079)
        for j in range(24):
            def rim(k):
                return (x+.34*cos(k*pi/12),y+side*.549,z+.566+.34*sin(k*pi/12))
            rod(rim(j),rim(j+1),.029,'5a4f3e',M,7)
            if not j%4:
                rod((x,y+side*.526,z+.566),rim(j),.035,'675748',M,7,.024)
        rod((x+.169,y+side*.549,z+.862),(x+.169,y+side*.698,z+.862),.027,'4c4036',M,9)
        return drum
    if v is VESSELS[2]:
        # Outboard warping end with a turned lip and an inboard casing.
        rod((x,y-side*.473,z+.566),(x,y-side*.542,z+.566),.255,'453e35',M,28,.237)
        rod((x,y-side*.541,z+.566),(x,y-side*.776,z+.566),.181,'725a40',M,28,.142)
        rod((x,y-side*.775,z+.566),(x,y-side*.816,z+.566),.152,'473b32',M,28,.201)
        rod((x,y-side*.815,z+.566),(x,y-side*.835,z+.566),.21,'584a39',M,28,.192)
    cargo_rig.winch_face(*drum,side,v is VESSELS[2])
    return drum


def _derrick(x,h):
    mast_foot(VESSELS[1],x,1)
    spar='967a55' if x<0 else 'a98d67'
    mast=cargo_rig.Mast(VESSELS[1],1,int(x>0),spar)
    for side in (-1,1):
        mast.stay(x-4,side*4.67,'high',purchase)
        if x<0:mast.stay(-32.33,side*3.352,'end',purchase)
        else:mast.stay(35.19,side*.87,'end',purchase)
        # The after shrouds and topping-lift tackle lead clear of
        # the two companionways on either side of the deckhouse.
        u,breadth=(-13.833,4.739) if x<0 else (x+5.,4.23)
        mast.stay(u,side*breadth,'low',purchase)
        # One pair of cargo booms per mast, neither mirror-symmetrical nor
        # all raised to the same elevation. One fall hangs over each hold.
        t=side if x<0 else -side
        p=(x,side*.464,h+1.91)
        offset,reach,lift={(-18,-1):(-7.8,-1.46,7.67),(-18,1):(4.86,1.01,10.83),
                           (18,-1):(8.32,-1.73,6.74),(18,1):(-7.25,1.16,9.65)}[x,side]
        q=(x+offset,reach,h+lift)
        gooseneck(goods.g,p,q,spar,True)
        mast.lift(side,q,p)
        drum=_winch(x+1.52*t,side*1.15,side,VESSELS[1])
        drop=lift*.58 if side<0 else lift*.33
        low=cargo_rig.hoist(q,p,drum,q[2]-drop,.149,.116)
        u,v=(-13.79,3.119) if x<0 and side>0 else (q[0]+.75,side*3.84)
        cargo_rig.hook_haul(VESSELS[1],u,v,low,.116,purchase)
    for z in (1.419,1.581,2.3):
        _post(x,0,h+z,.16,.26)
    mast.yard_guys(purchase)
    return mast

def steamer(seed=0):
    """Riveted coastal steamer with derricks. Bow +X, centre at waterline."""
    h=3.65
    paint=VESSELS[seed].hull
    _steamer_shell(paint,seed)
    if seed!=1:
        outfit(seed,_line,_guard,_winch)
        return
    for s in (-1,1):
        # Group scuttles around the living spaces; leave long stretches of
        # unperforated plating by the holds. See vessel for the quay view.
        for k in (-10,-9,-6,-5,-4,-1,1,2,9):
            x=k*1.50
            y=s*(5.417-max(0,abs(x)-10)*.002)
            rod((x,y,2.445),(x,y+s*.095,2.445),.161,'565247',M,24)
            closed=k in ((-9,-4,1) if s<0 else (1,9))
            tone=('384c4e','243033','4c5e65','283e40')[(k+seed+s)%4]
            rod((x,y+s*.094,2.445),(x,y+s*.111,2.445),.118,tone,'glass',24)
            if closed:
                rod((x,y+s*.11,2.445),(x,y+s*.145,2.445),.134,'514e41',M,24,.124)
                rod((x,y+s*.146,2.445),(x,y+s*.167,2.445),.059,'73624c',M,16)
            if s<0 or k>0:
                for j in range(10):
                    a,b=j*pi/10,(j+1)*pi/10
                    _line((x+.177*cos(a),y+s*.123,2.445+.187*sin(a)),
                          (x+.177*cos(b),y+s*.123,2.445+.187*sin(b)),.016,'443d33')
        for x in (-24.7,24.7):
            _,y,deck=bitt_station(VESSELS[1],x,s)
            length=.674 if s<0 else 1.232
            foundation(VESSELS[1],x,y,length,.59,.123,'584938')
            for dx in ((-BITT_OFFSET,BITT_OFFSET) if s>0 else (0.,)):
                _post(x+dx,y,deck+.112,.051,.237,'5a4a3a',n=20)
                _post(x+dx,y,deck+.141,.393,.168,'443c34',.147,n=20)
                _post(x+dx,y,deck+.512,.081,.219,'5f503e',.208,n=20)
            for dx in (-.5*length+.074,.5*length-.074):
                for dy in (-.215,.215):
                    _post(x+dx,s*4.22+dy,deck+.109,.061,.041,'342d29',n=6)
        for x in (1.44,3.02,4.41):
            _post(x,s*4.23,6.28,2.23,.045,chalk,n=6)
            _post(x,s*3.52,8.61,2.23,.045,chalk,n=6)
        side_lamp(s)
        for x,phase,z in ((-8.29,.041,6.783),(-1.94,.218,6.81),(4.14,-.347,6.774)):
            y=s*(4.356 if x<0 else 4.487)
            _lifebuoy((x,y,z),0 if s>0 else pi,phase,.024*s,True)
        # Open bridge wing braces and a low, timber-capped rail.
        for x in (1.27,2.98,4.74):
            beam((x,s*4.01,5.43),(x,s*4.275,6.26),.11,.124,'ab9a82',M)
        rod((-1.064,4.59*s,9.438),(5.18,4.59*s,9.438),.043,teak,W,16)
        rod((5.031,4.59*s,9.438),(5.174,4.59*s,9.438),.049,'806e53',M,16)
        rod((5.18,4.448*s,9.438),(5.18,4.579*s,9.438),.049,'806e53',M,16)
        ell((5.18,4.59*s,9.438),(.052,.052,.052),'85704d',M,16)
        lifeboats.suspended(s)
    _deckhouse(-2.7,16,8,h,2.49,12)
    _deckhouse(2.06,5.8,8.74,6.25,2.20,5)
    from wheelhouse import pilothouse
    pilothouse(_cabin_door,_guard)
    # Vents, skylight, compass pedestal and short steam whistle break the
    # open roof line. No radio equipment of a later date or carrier marks.
    _post(3.75,0,10.78,.91,.177,'76604c',n=16)
    _post(3.75,0,11.69,.082,.315,'826c48',n=24)
    ell((3.75,0,11.77),(.28,.28,.204),'796549',M,16)
    for y in (-2.17,1.78):
        _post(1.57,y,10.76,.995,.121,'b3b09d',n=16)
        _post(1.57,y,11.73,.064,.214,'7d7767',n=16)
    box((2.34,-.84,10.91),(1.17,1.31,.26),'927a5c',W)
    for k in range(3):
        box((2.34,-1.227+k*.385,11.055),(.995,.347,.05),'495654','glass')
    _post(-2.39,-.36,6.24,7.31,.053,'75684a',n=12)
    _post(-2.39,-.36,13.55,.45,.119,'847153',.15,n=16)
    for z in (8.0,10.,12.8):_line((-2.39,-.36,z),(-2.88,-.36,z),.033,iron)
    for y in (-3.53,3.53):
        for k in range(2):
            a=(1.34+1.37*k,y,8.73)
            b=(a[0]+.58,y*.88,9.28)
            beam(a,b,.09,.16,'a99e86',M)
    # The NCPI ship has a solid bridge front with pale lifebuoys.
    # No company emblems, name or registry can be assigned to this composite.
    box((5.18,0,9.015),(.107,9.21,.85),'bfb9a7',M)
    rod((5.18,-4.59,9.438),(5.18,4.59,9.438),.043,'856e52',W,16)
    for y,z,phase,pitch in ((-3.372,9.014,.718,.061),(-2.17,9.062,.052,-.04),
                             (1.963,8.931,-.534,.041),(3.237,9.082,.286,-.059)):
        _lifebuoy((5.352,y,z),-pi/2,phase,pitch*.5)
    # Offset companionways, bridge wing knees and rainwater downpipes.
    for side in (-1,1):
        for xx in (-10.56,-4.11,1.32,5.2):
            _post(xx,side*4.152,h,2.46,.061,'9e9c8e',n=8)
            beam((xx,side*4.02,5.58),(xx,side*4.27,6.06),.077,.085,chalk,M)
    # Loose hawsers near the capstans. Each line is continuous, with
    # overlapped leads, an irregular centre and a trailing end.
    for number,(u,v,z,slope) in enumerate(((-28.71,-2.11,3.855,-.031),
                                            (-14.96,-4.055,3.671,-.004),(30.28,-1.67,4.079,.068))):
        rng=Random(42+number)
        length=(163,196,127)[number]
        shape=(1.08,1.29,1.17)[number]
        last=None
        for i in range(length):
            t=i*pi/16+number
            r=.149+.00249*i+.022*sin(3*t+.008*i)+.017*cos(5*t)
            dx=r*shape*cos(t)+.063*cos(t*.236)
            dy=r*.81*sin(t)+.082*cos(t*.17)+.061*sin(t*2)
            dz=.014*sin(2.1*t)+.026*cos(t*.37)+.054*max(0.,sin(t+.5))**12
            p=(u+dx,v+dy,z+.061+slope*dx+dz)
            if last:rod(last,p,.037,rng.choice(('66513c','715637','6e593c')),'straw',8)
            last=p
        for j in range(26):
            a=.048*j
            p=(u+dx-a,v+dy+.14*sin(5*a+number),z+.055+slope*(dx-a)+.064*max(0.,1.-a*2))
            rod(last,p,.036,'795e45','straw',8)
            last=p
    for (x,length,_),rise in zip(VESSELS[1].holds,(.12,0.,0.,.18)):
        _hatch(x,h+rise,length)
    fore=_derrick(18,h)
    after=_derrick(-18,h)
    for s in (-1,1):
        cargo_rig.wire(after.antenna(s),fore.antenna(s),.018,iron,.558+.036*s)
    # Use the dark stack and a single pale band in the NCPI photograph.
    # Neither the original paint colour nor the identity of this ship is known.
    uptake_shell(VESSELS[1],1,6.25)
    for y in (-.204,.204):_post(-5.47,y,6.25,7.85,.028,iron,n=6)
    for i in range(25):
        z=6.51+i*.31
        _line((-5.47,-.21,z),(-5.47,.21,z),.021,iron)
        if i%5==0:
            for y in (-.20,.20):_line((-5.47,y,z),(-5.24,y,z),.033,iron)
    for x in (-7.6,-1.81):
        for s in (-1,1):
            y=s*2.29
            cargo_rig.ventilator(x,y)
            cargo_rig.funnel_stay(s,x<-4)
    # The old tubes ended behind the flare of the bow. Model the cast
    # hawse rim in the tangent frame of the 33.2 m station and seat a
    # weathered stockless anchor against the hull beneath it.
    for s in (-1,1):
        with at((33.23,s*2.64,3.32),-.47*s):
            rod((0,-s*.39,0),(0,s*.139,0),.452,'473e37','dark',36)
            rod((0,s*.14,0),(0,s*.153,0),.348,'111517','dark',36)
            for j in range(36):
                a,b=j*pi/18,(j+1)*pi/18
                rod((.402*cos(a),.174*s,.402*sin(a)),(.402*cos(b),.174*s,.402*sin(b)),.071,
                    '4a4238' if j%5 else '524739','dark',8)
                if j%3==0:
                    rod((.414*cos(a),.213*s,.414*sin(a)),(.414*cos(a),.262*s,.414*sin(a)),.032,'5d5044','dark',6)
            # A cast shank in the hawse, with a pivot and broad flat palms.
            # The weathered iron gets a separate matte finish in Blender.
            cast='dark'
            beam((.022,.133*s,.127),(-.084,.423*s,-.948),.159,.186,'3c3935',cast)
            beam((-.011,.247*s,-.137),(-.026,.278*s,-.242),.189,.216,'48413b',cast)
            box((-.084,.43*s,-.921),(.498,.363,.272),'393633',cast)
            rod((-.084,.217*s,-.911),(-.084,.654*s,-.911),.153,'494238',cast,18)
            rod((-.084,.635*s,-.911),(-.084,.683*s,-.911),.099,'332f29',cast,12)
            for j in (-1,1):
                last=None
                # Each arm spreads into a palm and draws back toward the
                # hull at its tip, the shoulders slightly different in height.
                for dx,dy,z,w,r in ((.15,.435,-.935,.137,.121),(.288,.434,-.922,.128,.122),
                                    (.371,.418,-.899,.119,.119),(.443,.407,-.852,.109,.111),
                                    (.482,.392,-.805,.092,.108),(.508,.373,-.753,.082,.099),
                                    (.538,.339,-.695,.103,.088),(.553,.322,-.668,.147,.081),
                                    (.584,.306,-.636,.188,.07),(.616,.286,-.588,.178,.062),
                                    (.663,.247,-.493,.107,.048),(.717,.19,-.381,.056,.034),
                                    (.742,.17,-.326,.017,.012)):
                    tip=z+.051*j*dx
                    ring=[]
                    for k in range(16):
                        x1,y1=cos(k*pi/8),sin(k*pi/8)
                        ring.append((-.084+j*(dx+x1*w),s*(dy+y1*r),tip-.41*x1*w))
                    if last:
                        for i in range(16):
                            shade='3a3934' if i%4 else '403a35'
                            quad(last[i-1],last[i],ring[i],ring[i-1],shade,cast)
                    last=ring
                goods.g.poly(ring,'362f29',cast)
        for x in (30.07,30.93,33.43):
            y=(2.56 if x<33 else 1.62)*s
            foot=foundation(VESSELS[1],x,y,.63,.48,.137,'52473c',.044)
            for u in (-.243,.243):
                for w in (-.17,.17):
                    _post(x+u,y+w,foot,.031,.032,'66513c',n=6)
            _post(x,y,foot,.061,.191,'655449',.177,n=24)
            _post(x,y,foot+.057,.407,.149,'494643',.136,n=24)
            _post(x,y,foot+.464,.057,.18,'624d3a',.217,n=28)
            _post(x,y,foot+.521,.048,.217,'37342e',.213,n=28)
            _post(x,y,foot+.569,.012,.213,'564a3a',.189,n=28)
    _post(37.18,0,4.76,2.02,.043,iron,n=10)
    _line((37.18,0,6.71),(35.64,.71,5.47),.018,iron)
    _line((37.18,0,6.71),(35.64,-.71,5.47),.018,iron)
    for x in (-33,-30,-27):
        for s in (-1,1):
            h=foundation(VESSELS[1],x,s*2.21,.183,.171,.092,'655143')
            _post(x,s*2.21,h,6.56-h,.043,'776248',n=12)
        beam((x,-2.21,6.498),(x,0,6.941),.057,.094,'74553a',W)
        beam((x,0,6.941),(x,2.21,6.498),.057,.094,'74553a',W)
    _line((-33.16,0,6.934),(-26.84,0,6.934),.054,'725638')
    for s in (-1,1):
        def awning(i,j):
            u=i/48
            v=j/16
            free=sin(2*pi*u)**2
            wind=.53+.47*cos(14*u-3.*v*s)
            droop=(.172+.071*v)*free+.094*sin(pi*v)+.12*wind*v*free
            ridges=.035*sin(34*u+v*s*6.1)+.019*sin(68*u-17*v)+.009*cos(96*u+v*4)
            crease=.047*sin(23*v+u*5)*v*v
            y=(2.34-.072*free+.043*cos(22*u+s))*s*v
            return (-33.2+6.4*u,y,6.979-.401*v-droop+v*ridges+crease)
        def hem(i):
            a,b,c=awning(i,16)
            return a,b+.038*s*cos(2.19*i),c-.196-.059*sin(.28*i)-.027*cos(i*1.28)
        for i in range(48):
            for j in range(16):
                colour='98896e' if (i+1)//12%2 else 'a79a80'
                quad(awning(i,j),awning(i+1,j),awning(i+1,j+1),awning(i,j+1),colour,F)
                if i in (0,12,24,36,47):
                    _line(awning(i,j),awning(i,j+1),.012,'796e57')
            a,b=awning(i,16),awning(i+1,16)
            quad(a,b,hem(i+1),hem(i),'8a7e62',F)
            _line(hem(i),hem(i+1),.016,'735d41')
        for i in (0,24,48):
            x=-33+i*.125
            box((x,2.21*s,6.507),(.194,.148,.099),'594735',W)
            for dz in (5.073,5.132,5.191,5.25):
                _post(x,2.21*s,dz,.067,.064,'725c41',n=10)
            _line(awning(i,16),(x,s*2.21,5.179),.023,'75624e')
            latch=x+(-.289 if i==0 else -.516 if i==48 else .278)
            foot=deck_height(VESSELS[1],latch)
            eye_y=s*(2.543 if i==48 else 2.041)
            _line(hem(i),(latch,eye_y,foot+.137),.017,'918067',.088)
            box((latch,eye_y,foot+.081),(.18,.099,.177),iron,M)
    for side in (-1,1):
        capstan(VESSELS[1],side)


def _laid_line(turns,p,sag,forward,paired=False):
    """Continue the coil across the deck to the crown of the fairlead."""
    a=turns[-1]
    height=roller_height(p,a,sag,forward,paired)
    run=sqrt(sum((u-v)**2 for u,v in zip(a,p)))
    radius=.043 if paired else .061
    count=max(32,round(run/(.499*radius)))
    points=turns[:]
    for i in range(1,count+1):
        t=i/count
        x,y=(a[j]+t*(p[j]-a[j]) for j in (0,1))
        points.append((x,y,height(1.-t)))
    return points


def moor(distance=7.,offset=0.,seed=1):
    vessel=VESSELS[seed]
    for s in (-1,1):
        # Quay bollards repeat every 12.5 m. Pick the closest to each end of the hull.
        post=offset+6.25+12.5*round((.415*vessel.length*s-offset-6.25)/12.5)
        # A long breast line from the raised end deck to an outlying
        # shore bollard. The shorter springs below remain independently tied.
        x=(35.56 if s>0 else -35.79)*vessel.length/75.
        y,z=edge_at(vessel,x)
        lead=(x,y,z+1.056)
        turns=hawser_seat(vessel,s,lead)
        target=(post+12.5*s,distance+.48,1.952)
        direction=fairlead(goods.g,lead,turns[-1],target)
        line=_laid_line(turns,lead,.098,direction)
        spliced_eye(goods.g,lead,target,.889 if s>0 else .992,.061,s,direction,line,
                    lambda u:deck_height(vessel,u)+.013)
        # The two springs reach the same bollard at separate heights.
        # Keep the inner and outer legs apart as they leave the chock.
        a=25*s*vessel.length/75.
        b,h=edge_at(vessel,a)
        guide=(a,b,h+1.087)
        foot=bitt_station(vessel,24.7*s)
        fixed=(post,distance+.48,1.92)
        direction=fairlead(goods.g,guide,foot,fixed,True)
        for k in (-1,1):
            shift=.076*k
            pass_at=(a+shift*direction[1],b-shift*direction[0],guide[2])
            centre=(foot[0]+BITT_OFFSET*k,foot[1],foot[2])
            turns=bitt_eye(centre,pass_at,k,seed==1)
            line=_laid_line(turns,pass_at,.044,direction,True)
            end=(post,distance+.48,1.932+.055*k)
            spliced_eye(goods.g,pass_at,end,.266 if k>0 else .423,.043,k,direction,line)


def fishing(seed=0):
    lighters.fishing(seed,_line)


def _crane(seed):
    # Lattice runway, shore portal and diagonal bracing; the long truss bears on
    # the seaward columns and on the inland legs beside the transit shed.
    # Different reaches of the gantries and individual trolley positions.
    # Keep the end girders clear of both sets of derrick purchases.
    reach,cab,trolley,hook,upper,paint={
        13:  (8.20, -.126,-4.81, 6.18, 14.80, '776551'),
        73:  (6.71, 4.22,  2.88, 4.17, 13.54, '89765b'),
        109: (6.31,-.129,-4.54, 5.74, 14.29, '796a56'),
        169: (7.84, 2.966, 5.19, 7.33, 14.91, '565549'),
    }[seed]
    inland=9.81
    count=round((reach+inland)/1.408)
    step=(reach+inland)/count
    c=('504e47','564e44','53463a')[(seed//10)%3]
    edge='65584b' if seed<100 else '625a4c'
    def strut(a,b,w=.094): beam(a,b,w,w,c,M)
    for s in (-1,1):
        x=1.23*s
        for y in (1.39,9.37):
            gantries.plinth(x,y,c)
            for side in (-1,1):
                xx=x+side*.217
                strut((xx,y,.61),(xx,y,10.05),.146)
                for i in range(10):
                    z=.68+i*.89
                    v=y+.094*side
                    strut((xx,v,z),(x-side*.217,v,z+.89),.044)
            for z in (1,3,5,7,9,9.73):
                box((x,y,z),(.63,.249,.156),edge,M)
                for side in (-1,1):
                    u=x+side*.212
                    rod((u,y-.121,z),(u,y-.146,z),.033,'82705b',M,7,.026)
            strut((x,y,7.2),(x,y+(-2.4 if y>5 else 2.4),9.87),.128)
            if y>5.:strut((x,y,7.2),(-x*.14,y,9.87),.116)
        for z in (9.9,11.48):
            # Distinct web and flange shadows along the I-beams.
            box((x,(inland-reach)*.5,z),(.109,inland+reach,.238),c,M)
            for dh in (-.11,.11):
                box((x,(inland-reach)*.5,z+dh),(.234,inland+reach,.035),edge,M)
        for i in range(count+1):
            y=-reach+step*i
            strut((x,y,9.87),(x,y,11.45))
            if i<count:
                strut((x,y,9.87 if i%2 else 11.45),(x,y+step,11.45 if i%2 else 9.87))
            for z in (9.94,11.411):
                box((x+s*.077,y,z),(.038,.314,.285),edge,M)
                for dy in (-.108,.108):
                    rod((x+s*.089,y+dy,z),(x+s*.117,y+dy,z),.029,iron,M,6)
        if seed!=73:
            strut((x,1.39,11.54),(x,1.39,upper),.141)
            strut((x,1.39,upper),(x,-reach+1.33,11.48),.093)
            strut((x,1.39,upper),(x,8.22,11.48),.093)
            # Keep the entrance below the high end of each inclined tie.
            # The ladder side has a short brace opposite the cabin only.
            if s<0 or cab<1.39:strut((x,1.39,upper),(x,3.12,11.48))
            if s<0 or cab>1.39:strut((x,1.39,upper),(x,-.42,11.48))
        else:
            strut((x,-reach,9.87),(x,1.39,8.27),.127)
        # Narrow inspection walkway, handrail, and return run of the line.
        box((s*1.51,(inland-reach)/2,11.57),(.538,inland+reach,.094),'786248',W)
        runs=((-reach,inland),) if s<0 else ((-reach,1.029),(1.751,inland))
        for a,b in runs:
            _guard((s*1.77,a,11.61),(s*1.77,b,11.61),edge)
        for j in range(count+1):
            y=-reach+j*step
            strut((x,y,11.078),(s*1.77,y,11.555),.052)
    for y,d in ((-reach,1.),(inland,-1.)):
        box((0,y+.232*d,11.572),(3.04,.464,.093),'6f5b42',W)
        _guard((-1.77,y,11.61),(1.77,y,11.61),edge)
    # The inshore end is braced across its width. Leave the seaward
    # portal open, with the paired lattice legs outside the roller path.
    for y in (9.37,):
        for j in range(5):
            z=.67+j*1.84
            strut((-1.2,y,z),(1.2,y,z+1.84),.064)
            strut((1.2,y,z),(-1.2,y,z+1.84),.064)
            strut((1.2,y,z),(-1.2,y,z),.102)
    for i in range(count+1):
        y=-reach+i*step
        box((0,y,9.88),(2.62,.168,.178),c,M)
        box((0,y,11.48),(2.62,.125,.125),c,M)
        if i<count:strut((1.21*(-1)**i,y,9.9),(-1.21*(-1)**i,y+step,9.9),.069)
    if seed!=73:
        box((0,1.39,upper-.06),(2.63,.19,.175),c,M)
    gantries.runway(reach,c)
    gantries.return_line(reach,inland,c)
    gantries.carriage(trolley,hook,seed)
    gantries.ladder()
    gantries.cabin(seed,cab,paint,c,edge)


def _wagon(covered=True):
    # Unmarked four-wheel freight vehicles. Sliding doors and curved roof
    # after the NCPI waterfront photograph and Lafayette lw0149. Exact types,
    # the partial loading of the van and the second low body are inferred.
    rng=Random(25106+covered)
    # Narrower timber body on the low wagon. Keep the axleboxes, wheels
    # and track gauge fixed and the inboard curb clear of the aisle.
    half=1.091 if covered else .925
    box((0,0,.853),(7.10,2*half+.008,.226),soot,M)
    for i in range(11):
        box((0,(i-5)*(half-.029)/5.5,.966),(6.99,(half-.029)/5.5-.005,.068),rng.choice(('6c543b','75563a','5b4737')),W)
    from wagon_body import Body
    body=Body(covered,half)
    for s in (-1,1):
        box((3.61*s,0,.838),(.13,2*half+.068,.237),iron,M)
        coupler(s,covered,half)
        axle(s*2.02,covered)
        box((0,s*(half-.067),.749),(7.06,.118,.163),'39312b',M)
        box((0,s*(half-.059),.667),(7.06,.145,.027),'67523f',M)
        for j in range(14 if covered else 5):
            body.siding(s,j,rng)
        body.fixed_irons(s,2.17 if covered else .814)
        if covered:
            # Slide one door back on its rail. The opening has a real
            # threshold and interior cargo, with sightlines to the far wall.
            shift=1.974 if s<0 else -.396
            # Give the moving panels clearance over the fixed uprights
            # and bolt heads. Both rollers travel in the upper channel.
            with at((shift,.039*s,0)):
                body.sliding_door(s,rng)
                box((.882,s*1.252,1.782),(.211,.069,.063),'4c3c2e',M)
                for k in (-.056,.056):
                    rod((.883+k,s*1.281,1.783),(.883+k,s*1.311,1.783),.023,'746044',M,6)
                box((.889,s*1.299,1.701),(.039,.021,.173),'766046',M)
                rod((.85,s*1.299,1.631),(.927,s*1.299,1.631),.026,'54473a',M,8)
            box((.875,1.222*s,3.144),(4.52,.161,.071),soot,M)
            for u in (-1.08,1.08,2.25):
                box((u,s*1.143,3.126),(.103,.109,.093),iron,M)
            for t in (-1,1):
                x=2.975*t
                # Recess the pressed louvres behind the sliding door.
                # The door's inner face runs at 1.2075 m from centre.
                for sign in (-1,1):
                    box((x+sign*.331,s*half,2.75),(.027,.094,.464),'4d3f34',M)
                    box((x,s*half,2.75+sign*.222),(.677,.098,.025),iron,M)
                for j in range(6):
                    z=2.547+.071*j
                    def corner(sign,k):
                        return (x+sign*.324,s*(1.045+.093*k),z+.047*(1-k))
                    quad(corner(-s,0),corner(s,0),corner(s,1),corner(-s,1),'655245',M)
                    box((x,s*1.138,z-.006),(.648,.009,.014),'554135',M)
        boarding_step(3.218*s,half)
    if covered:
        def arch(x,y):
            return (x,y,3.413-.174*y*y)
        for j in range(18):
            a=(j-9)*.137
            b=a+.137
            for k in range(9):
                x=(k-4.5)*.813
                quad(arch(x,a),arch(x+.813,a),arch(x+.813,b),arch(x,b),
                     ('46443f','494640','403e3b','413e3a')[k%4],M)
                beam(arch(x,a),arch(x,b),.027,.022,'615446',M)
            for x in (-3.535,3.535):
                quad((x,a,3.12),(x,b,3.12),arch(x,b),arch(x,a),'493b31',W)
        for s in (-1,1):
            _line(arch(-3.694,s*1.23),arch(3.694,s*1.23),.034,iron)
        # The exposed edge has been partly unloaded. Keep the opening
        # unblocked, with a pair of compressed sacks beside the last lot.
        for i in range(3):
            for k in range(2+i%2):
                x=(-1.348,.0,1.247)[i]+(.008 if k else -.006)
                y=(-.248,.427,-.417)[i]+.023*sin(k+2*i)
                if i==1 and k==2:
                    # A narrower top case bridges both skids below on
                    # two loose battens, bearing on all four corners.
                    for sign in (-1.,1.):
                        box((x,y+.037+sign*.191,2.2055),(1.064,.117,.039),'8a6948',W)
                    goods.case(rng,(x-.16,y+.037,2.225),(.773,.623,.418),2)
                else:
                    goods.case(rng,(x,y,1.+k*.593),(1.149,.814,.593))
        goods.van_pair()
    else:
        for i in range(4):
            for j in (-1,1):
                for k in range(2):
                    goods.case(rng,(-2.457+i*1.15,j*.407,1.+k*.662),(1.111,.78,.662))
        goods.sheet(rng,(-.732,0,2.324),4.57,1.601,.629,wagon=True)
        for j in (-1,1):
            for k in range(2-(j>0)):
                goods.case(rng,(2.536,.407*j,1.+k*.739),(1.427,.78,.739),3 if k else 2)
        for u in (1.733,3.334):
            box((u,0,1.048),(.13,1.688,.096),'72523c',W)
        # Both lashings bear directly on the lid battens. The ends
        # return under transverse pins in the two drop sides.
        for x in (2.536-.6005,2.536+.6005):
            _case_lashing(x)


def _case_lashing(x):
    g=goods.g
    corner=.017
    radius=.039
    def leg(side,edge):
        y,z=side*1.037,1.846
        for i in (-1,1):
            u=x+.064*i
            box((u,side*.999,1.81),(.031,.159,.082),'514336',M)
            rod((u-.0155,y,z),(u+.0155,y,z),.042,'514336',M,16)
            rod((u,side*.946,1.845),(u,side*.946,1.865),.022,'756049',M,8)
        rod((x-.091,y,z),(x+.091,y,z),.022,'635344',M,16)
        # Common external tangent from the pin to the corner of the
        # timber. The binding remains taut between those two contacts.
        dy,dz=edge-y,2.478-z
        angle=atan2(dz,dy)-side*acos((radius-corner)/sqrt(dy*dy+dz*dz))
        normal=(0.,cos(angle),sin(angle))
        tangent=(0.,-side*sin(angle),side*cos(angle))
        def reach(distance,offset=0.):
            p=g.add((x,y,z),g.mul(tangent,distance))
            return g.add(p,g.mul(normal,radius-offset))
        # Fold the short end back alongside the standing part. Whip
        # together both legs just above the taper.
        points=[reach(.234,.033),reach(.202,.034),reach(.14,.04),reach(.076,.064)]
        a=reach(.174,.017)
        for i in range(7):
            b=g.add(a,g.mul(tangent,.0071))
            rod(a,b,.0348,'675334' if i%3 else '806b48','straw',14,.0336)
            a=b
        for i in range(10):
            t=angle-side*pi*(1.-i/9)
            points.append((x,y+radius*cos(t),z+radius*sin(t)))
        for i in range(5):
            t=angle+(pi*.5-angle)*(i/4)
            points.append((x,edge+corner*cos(t),2.478+corner*sin(t)))
        return points
    path=leg(-1,-.79)+leg(1,-.024)[::-1]
    tie_band(g,path,.017,'806b4b')


def _sleeper(x,y,length,rng):
    """Half-buried tie with a checked end, dirty bevel and a bed of fines."""
    base=tuple(bytes.fromhex(rng.choice(('615140','665441','685949','685845','645140','695747'))))
    h=rng.uniform(.0017,.0041)
    # Close to the lift the middle of the tie lies under compacted soil.
    # The two short pieces are its exposed shoulders, outside the gauge.
    short=length<.6
    end=length*.5
    stations=((-end,-.049,.029,.136,end) if short and y>5 else
              (-end,-.136,-.029,.049,end) if short else
              (-end,-.768,-.621,.621,.768,end))
    split=rng.uniform(-.055,.054)
    width=rng.uniform(.0011,.0043)
    ridge=(-.097,-.09,-.069,split-2*width,split-width,split,split+width,
           split+2*width,.069,.088,.097)
    chip=rng.choice((-1,1))
    profiles={}
    for s in (-1,1):
        profiles[s]=(rng.uniform(.0047,.0121),rng.uniform(-.086,.089),
                     rng.uniform(.009,.033),rng.uniform(.002,.016))
    colours=[]
    for k in range(len(ridge)-1):
        dirt=rng.randrange(-8,7)
        colours.append(tuple(max(0,int(c+dirt)) for c in base))
    rows=[]
    for j,t in enumerate(stations):
        side=1 if t>0 else -1
        lift,tilt,bite,loss=profiles[side]
        loaded=short and (y-5.)*side<0
        u=0. if loaded else max(0.,(abs(t)-end+.226)/.226)
        at_end=j in (0,len(stations)-1)
        row=[]
        for k,dx in enumerate(ridge):
            bevel=max(0.,(abs(dx)-.079)/.018)
            corner=max(0.,(chip*dx-.061)/.036)
            check=max(0.,1.-abs(dx-split)/width)
            recess=tilt*dx+bite*corner**1.5+check*loss
            offset=side*recess+rng.uniform(-.0009,.0009)
            p=y+t-(offset if at_end and not loaded else 0.)
            z=h+u*lift-.003*bevel-.003*corner*u
            z+=rng.uniform(-.00067,.00053)-u*check*.006
            # A drying check closes as it reaches sound timber.
            if 3<=k<=7:
                dx=split+(dx-split)*(.411+.589*u)+.0026*sin(37.*t+51.*x)
            row.append((x+dx,p,z))
        rows.append(row)
    for j,(a,b) in enumerate(zip(rows,rows[1:])):
        for k,shade in enumerate(colours):
            if k in (4,5) and j in (0,len(stations)-2):
                opening=profiles[1 if j else -1][-1]
                shade=tuple(c-round(1200*opening) for c in shade)
            quad(a[k],a[k+1],b[k+1],b[k],shade,W)
        for k in (0,-1):
            p,q=a[k],b[k]
            quad(p,q,(*q[:2],-.054),(*p[:2],-.054),'3d3023',W)
    for s,row in ((-1,rows[0]),(1,rows[-1])):
        for k,(a,b) in enumerate(zip(row,row[1:])):
            q=(b[0],b[1]+.0017*s,b[2]-.002)
            p=(a[0],a[1]+.0017*s,a[2]-.002)
            quad(a,b,q,p,'59432e',W)
            quad(p,q,(*q[:2],-.056),(*p[:2],-.056),'413120' if k not in (4,5) else '30291e',W)
        if short and (y-5.)*s<0:continue
        # Fine ballast piles against one end and laps over the timber.
        corner=rng.choice((-1.,1.))
        size=rng.uniform(.048,.139)
        amount=rng.uniform(.005,.017)
        centre=(x+corner*.079,y+s*(end-.018),-.0058+amount)
        rim=[]
        for j in range(10):
            a=.2*pi*j
            r=size*rng.uniform(.68,1.26)
            rim.append((centre[0]+r*.731*cos(a),centre[1]+r*sin(a),-.0077))
        # The same sand extends over the shoulder, feathered towards
        # the loading strip and sharing its continuous texture projection.
        mound=[]
        for j,(u,v,w) in enumerate(rim):
            t=.543+.103*sin(1.78*j+31*x)
            mound.append(((1.-t)*centre[0]+t*u,(1.-t)*centre[1]+t*v,
                          -.006+amount*(1.-t)**1.56))
        for j in range(10):
            tri(centre,mound[j-1],mound[j],'a0917b','dirt')
            quad(mound[j-1],rim[j-1],rim[j],mound[j],'a0917b','dirt')


def _rails(seed):
    rng=Random(70051+seed)
    for i in range(36):
        x=(i-17.5)*25/36+rng.uniform(-.017,.019)
        if seed!=96 or abs(x)>5.7:
            _sleeper(x,5.,1.885,rng)
        else:
            # Restrict the exposed sleepers to the stock rails on the walking strip.
            for side in (-1,1):_sleeper(x,5+side*.73,.425,rng)
        for side in (-1,1):
            y=5+side*.589
            plate=rng.choice(('453832','574237','4b4139','46382e'))
            box((x,y,.001),(.156,.155,.014),plate,M)
            _post(x,5+side*.634,.008,.003,.032,'69523c',n=14)
            _post(x,5+side*.634,.011,.009,.021,'494038',n=6)
            _post(x,5+side*.634,.020,.0024,.015,'635746',.013,n=6)
            box((x,5+side*.611,.011),(.061,.041,.008),'4c3b31',M)
            if seed==96:
                # Embedded aggregate, concentrated along the tie shoulders.
                for _ in range(33):
                    dx=rng.choice((-1,1))*rng.uniform(.071,.139)
                    dy=side*rng.uniform(.695,.986)
                    r=rng.uniform(.004,.019)
                    tint=rng.choice(('766854','8a7965','584a40','847662','6c6356'))
                    phase=rng.random()*pi
                    # Retain precisely one draw for orientation here.
                    # All other variation is local to this one fragment.
                    vals=[.5+.497*sin(phase*(j+3)+j*5.27) for j in range(10)]
                    pts,facets=ballast.fragment(r,.69*r,phase,vals)
                    offset=(.069+abs(dx)+.107*vals[2]**3)*(1 if dx>0. else -1.)
                    pts=[(x+offset+a,5+dy+b,-.006+c) for a,b,c in pts]
                    for face in facets:
                        goods.g.poly([pts[j] for j in face],tint,'stone')
    for side in (-1,1):
        y=5+side*.5335
        # Paired bars embrace the vertical web at each real break in
        # the rail. Only the crown and the upper edges clear the sand.
        for start in (-12.5,0.):
            mid=start+6.25
            box((mid,y,-.076),(12.496,.136,.014),'4a3930',M)
            box((mid,y,-.029),(12.496,.016,.080),'4f3b30',M)
            lo,hi=start+.002,start+12.498
            profile=((- .0345,.011),(-.0345,.019),(-.030,.022),(-.026,.0235),
                     (.026,.0235),(.030,.022),(.0345,.019),(.0345,.011))
            for j in range(len(profile)):
                a,b=profile[j-1],profile[j]
                tint=('4a3930','5b483a','655448','70665a','807765','726855','66574d','503f36')[j]
                quad((lo,y+a[0],a[1]),(hi,y+a[0],a[1]),(hi,y+b[0],b[1]),(lo,y+b[0],b[1]),tint,M)
                for end in (lo,hi):
                    tri((end,y,.016),(end,y+a[0],a[1]),(end,y+b[0],b[1]),'3f3329',M)
            for d in (-1,1):
                box((start,y+d*.018,-.029),(.487,.02,.080),'4f3d2c',M)
            for dx in (-.172,-.061,.061,.172):
                u=start+dx
                rod((u,y-.028,-.029),(u,y+.028,-.029),.0105,'392f29',M,8)
                rod((u,y+side*.028,-.029),(u,y+side*.046,-.029),.019,'624a37',M,6)
                rod((u,y-side*.028,-.029),(u,y-side*.041,-.029),.015,'44372f',M,8,.012)


def _rubbing_post(x,width,top,tone,key):
    """Wall post. A rebate behind its head clears the projecting coping."""
    rng=Random(key)
    half=width*.5
    # Check the end grain with a split near one edge. The outside face
    # stays at y = -.236 against the old straps and round-headed bolts.
    dx=rng.uniform(-.034,.034)
    def rim(height,rear,wear=0.,crown=False):
        a=half-wear
        front=-.236+wear
        cut=.014+.34*wear
        split=.004+wear*.295
        perimeter=[(-a+cut,front),(dx-split,front),(dx,front+split*1.48),(dx+split,front),
                   (a-cut,front),(a,front+cut),(a,rear-.009),(a-.009,rear),
                   (-a+.009,rear),(-a,rear-.009),(-a,front+cut)]
        return [(x+u,v,height+(rng.uniform(-.009,.006) if crown else 0.)) for u,v in perimeter]
    sections=[rim(top-1.938,-.024),rim(-.174,-.024),
              rim(-.163,-.075),rim(top-.028,-.075),rim(top,-.084,.012,True)]
    for j,(base,rise) in enumerate(zip(sections,sections[1:])):
        for i,p in enumerate(base):
            shade='422e20' if i in (2,3) else tone
            quad(base[i-1],p,rise[i],rise[i-1],shade,W)
    for i,p in enumerate(sections[-1]):
        tri(sections[-1][i-1],p,(x,-.149,top+.001),tone,W)
    for i,p in enumerate(sections[0]):
        tri(p,sections[0][i-1],(x,-.143,top-1.938),tone,W)


def quay(seed=0):
    """Centred on the water edge. 25 m across, 10 m inland. Rails centred at Y=5."""
    _rails(seed)
    if seed==87:  # one 25 m module west of the filmed lift, at X=-25
        with at((0,5,0)):
            _wagon()
        with at((7.891,5,0)):
            _wagon(False)
    for s in (-1,1):
        bollard(goods.g,s*6.25)
    # Timber rubbing posts at the pitched stone face. The strap ends
    # turn along the sides, with old fasteners and a split wood cap.
    rng=Random(seed*373+514)
    for i in range(5):
        x=(i-2)*5+.83+rng.uniform(-.119,.114)
        width=rng.uniform(.293,.379)
        top=rng.uniform(.012,.069)
        tone=rng.choice(('5d4633','695039','614f3f','715641','634733'))
        _rubbing_post(x,width,top,tone,seed*41+i)
        for z in (-.31+rng.uniform(-.049,.044),-1.22+rng.uniform(-.098,.104)):
            iron_colour=rng.choice(('453b30','5d4b3f','494439','534339'))
            box((x,-.247,z),(width+.029,.033,.081),iron_colour,M)
            for side in (-1,1):
                box((x+side*(width*.5+.007),-.159,z),(.019,.181,.079),iron_colour,M)
                a=x+side*width*.291
                rod((a,-.251,z),(a,-.281,z),.024,'83745d',M,8)
                rod((a,-.277,z),(a,-.293,z),.017,'473934',M,6)
        for _ in range(rng.randrange(7,14)):
            dx=rng.uniform(-.128,.128)
            start=top-rng.uniform(.031,1.41)
            depth=rng.uniform(.079,.332)
            tri((x+dx,-.237,start),(x+dx+rng.uniform(.003,.012),-.237,start-.033),
                (x+dx+.003,-.238,start-depth),'44362b',W)
    if seed%4==1:
        # Span the boundary with the next 25 m apron panel. Ship and crane
        # silhouettes stay apart throughout shot 09. Keep the 3.35 m base
        # clear of the two adjoining groups of cargo.
        with at((12.5 if seed==109 else 0.,0.,0.)):
            _crane(seed)
    goods.apron_loads(seed)
    if seed in (26,66,109,148,156,182):
        # A slack coil near selected bollards. Different spreads and lengths.
        rng=Random(1919+seed)
        sign=-1 if seed in (66,148,182) else 1
        last=None
        for j in range(21*rng.randrange(3,7)):
            angle=2*pi*j/21
            r=.109+j*.002+.033*sin(3*angle+seed)
            p=(sign*5.21+1.2*r*cos(angle),.436+r*.75*sin(angle),.026+.008*sin(2*angle))
            if last:_line(last,p,.024,rope)
            last=p


def _window(x,y,z,w,h):
    # Recess each pane within a dark timber rebate. Slightly different panes
    # reflect a different strip of the sky or the water in the foreground.
    rng=Random(str(tuple(round(v,2) for v in goods.g.transform((x,y,z)))))
    box((x,y,z),(w,.094,h),'393732',W)
    cols=max(3,round(w/.43))
    rows=3 if h>1.33 else 2
    m,n=(w-.146)/cols,(h-.157)/rows
    tilt=rng.randrange(cols) if rng.random()<.27 else None
    for j in range(cols):
        xx=x+(j+.5-cols/2)*m
        for i in range(rows):
            zz=z+(i+.5-rows/2)*n
            colour=rng.choice(('354241','4a504c','2d3334','3c4542','56605d','313a39'))
            if j==tilt and i==rows-1:
                with at((xx,y-.087,zz)):
                    for sign in (-1,1):
                        beam((sign*m*.46,-.177,-n*.462),(sign*m*.46,0,n*.462),.043,.041,'756654',W)
                    quad((-m*.47,-.177,-n*.462),(m*.47,-.177,-n*.462),
                         (m*.47,0,n*.462),(-m*.47,0,n*.462),colour,'glass')
                    box((0,-.177,-n*.46),(m,.048,.039),'65584b',W)
            else:
                box((xx,y-.058,zz),(m-.033,.023,n-.026),colour,'glass',rng.uniform(-.021,.021))
    for j in range(cols+1):
        box((x+(j-cols/2)*m,y-.089,z),(.049,.073,h-.087),'66584a',W)
    for i in range(rows+1):
        box((x,y-.089,z+(i-rows/2)*n),(w-.062,.075,.048),'736551',W)
    box((x,y-.12,z-h*.5),(w+.19,.26,.083),'b9ac95','concrete')


def _door(x,y,h,w,closed=True,working=False):
    # Doors slide outboard on two hangers. Stock inside is only visible
    # through a true opening. The closed leaves have a shadowed centre seam.
    rng=Random(str(tuple(round(v,2) for v in goods.g.transform((x,y,h)))))
    backing=rng.choice(('724e3a','614632','654931','805e47','695042'))
    brace=rng.randrange(4)
    for side in (-1,1):
        box((x+side*w/2,y+.058,h*.5+.118),(.132,.242,h+.075),'54473b',W)
    if closed:
        box((x,y+.054,h/2+.12),(w,.087,h),'272724','dark')
    else:
        # Staggered cases break up the light behind the door. The low
        # front stack leaves the darker handling aisle visible above it.
        for j in (-1,1):
            for i in range(rng.randint(1,3)):
                goods.case(rng,(x+j*.67,y+1.92+(j+1)*.45,.119+i*.719),(1.28,1.023,.719))
        box((x,y+3.81,1.767),(w+.02,.119,3.327),'514237',W)
        for t in (-1,1):
            box((x+t*w*.42,y+3.697,1.743),(.125,.15,3.228),'675043',W)
    slide=rng.choice((-1,1))
    span=0 if closed else rng.uniform(.155,.243)
    fittings=Random(str(goods.g.transform((x+.19,y,h*.885))))
    if working and not closed:
        span=fittings.uniform(.182,.266)
        # One near the opening picks up sidelight, leaving a narrow
        # dark return around it. Cases in the next bay are further back.
        for j in range(fittings.randrange(1,3)):
            goods.case(fittings,(x+slide*.233,y+.609,.118+j*.608),(.944,.634,.608))
    pull=fittings.uniform(.077,.186)
    length=fittings.uniform(.145,.312)
    grip_z=fittings.uniform(.917,1.303)
    finish=fittings.choice(('514231','6c5240','403833','665540'))
    for side in (-1,1):
        offset=(span if side==slide else .021) if not closed else 0.
        xx=x+side*w*(.247+offset)
        # Uneven boards between battens, one darker face on the jamb side.
        base=tuple(bytes.fromhex(backing))
        n=max(7,round(w/.354))
        for j in range(n):
            shift=rng.randrange(-8,8)
            tint=tuple(c+shift for c in base)
            box((xx+(j+.5-.5*n)*w*.494/n,y-.096,.126+h/2),
                (w*.494/n-.004,.085,h-.017),tint,W)
        for j in (-1,0,1):
            box((xx,y-.151,.126+h*(.5+.454*j)),(w*.492,.064,.135),'544032',W)
        for j in (-1,1):
            u=xx+j*.228*w
            box((u,y-.163,.12+h*.5),(.105,.086,h),'63503e',W)
            box((u,y-.174,h+.113),(.091,.086,.306),iron,M)
            rod((u,y-.218,h+.245),(u,y-.098,h+.245),.081,iron,M,10)
            for z in (.126+.046*h,.126+.50*h,.126+.954*h):
                rod((u,y-.199,z),(u,y-.226,z),.031,'493d36',M,6)
        if brace in (0,1):
            v=side*(1 if brace==0 else -1)
            beam((xx-v*.215*w,y-.149,.11+.066*h),(xx+v*.215*w,y-.149,.11+.93*h),.068,.117,'604734',W)
        elif brace==2:
            box((xx,y-.154,.121+.5*h),(.095,.062,h-.046),'584332',W)
        u=xx-(.247*w-pull)*side
        if working and side!=slide:
            box((u,y-.19,grip_z),(.099,.037,.188),finish,M)
            rod((u,y-.201,grip_z),(u,y-.282,grip_z),.026,rail,M,9)
            _line((u,y-.279,grip_z),(u+side*.116,y-.28,grip_z-.037),.019,finish)
        else:
            rod((u,y-.239,grip_z-length*.5),(u,y-.239,grip_z+length*.5),.018,finish,M,9)
            for z in (grip_z-length*.5,grip_z+length*.5):
                rod((u,y-.161,z),(u,y-.239,z),.021,finish,M,8)
                box((u,y-.148,z),(.072,.032,.074),iron,M)
    box((x,y-.119,h+.241),(w*(1+2*span)+.276,.144,.109),iron,M)
    box((x,y-.011,h+.124),(w+.268,.243,.127),'6b5647',W)


def _sheet(width,z0,z1,tint,apertures=()):
    # Build the corrugated sheets around loading doors and upper shutters.
    # Apertures are centred in the bay, as (width, sill, head).
    n=round(width/.118)
    for k in range(n):
        a=width*(k/n-.5)
        b=width*((k+1)/n-.5)
        mid=(a+b)/2
        spans=[]
        low=z0
        for w,sill,head in apertures:
            if abs(mid)<w/2:
                if sill>low:spans.append((low,sill))
                low=head
        spans.append((low,z1))
        shift=3*sin(3.2*(k//6)+z0)+2*cos(4.1*(k//9))
        shade=tuple(v+round(shift) for v in bytes.fromhex(tint))
        for lo,hi in spans:
            for x,y,u,v in ((a,0,mid,-.020),(mid,-.020,b,0)):
                quad((x,y,lo),(u,v,lo),(u,v,hi),(x,y,hi),shade,M)
    for z in (1.76,3.53,5.30,7.07):
        if z0<z<z1:
            opening=next((w for w,a,b in apertures if a<z<b),0)
            for side in (-1,1):
                box((side*(width+opening)/4,-.022,z),((width-opening)/2,.024,.043),'757873',M)


# Each yard retains a separate group and the same wharf clearance. The
# openings and roof repairs are conjectural. Do not number sheds as if surveyed.
def _open_yard(seed):
    rng=Random(191205+seed)
    width,depth,eave=OPEN_SIZE[seed]
    front=1.42
    peak=eave+1.37
    half=width/2
    mid=front+depth/2
    box((0,mid,.049),(width+.48,depth+.52,.133),'847969','stone')
    timber=seed!=6
    frame,mat=('73533d',W) if timber else ('594f46',M)
    for j in range(6):
        x=width*(j/5-.5)
        for s in (-1,1):
            y=mid+s*depth/2
            box((x,y,eave/2),(.155,.192,eave),frame,mat)
            box((x,y,.23),(.34,.34,.46),'afa694','stone')
            beam((x,y,eave-.97),(x,y-1.32*s,eave),.086,.145,frame,mat)
            beam((x,y,eave),(x,mid,peak),.145,.18,frame,mat)
            beam((x,y-1.58*s,eave),(x,mid,peak-.07),.076,.134,frame,mat)
            if j<5:
                u=x+width/5
                if j==0:
                    beam((x,y,.5),(u,y,eave),.086,.111,frame,mat)
                beam((x,y,eave),(u,y,eave),.15,.21,frame,mat)
        beam((x,front,eave),(x,front+depth,eave),.177,.19,frame,mat)
        rod((x,mid,eave),(x,mid,peak),.03,iron,M)
    for s in (-1,1):
        y=mid+s*(depth/2+.54)
        for j in range(34):
            x=(width+.61)*(j/34-.5)
            u=x+(width+.61)/34
            shade=rng.choice(('746960','806f66','827871','756860','746460') if timber else
                             ('7c7870','838079','837e72','77766d','777770'))
            quad((x,mid,peak),(u,mid,peak),(u,y,eave-.12),(x,y,eave-.12),shade,M)
            beam((x,mid,peak),(x,y,eave-.12),.032,.047,rail,M)
        box((0,y,eave-.155),(width+.66,.1,.158),frame,mat)
    box((0,mid,peak+.038),(width+.65,.235,.12),frame,mat)
    # Separate stacks leave an aisle in the centre. Restrict the tarpaulins
    # to a few piles and carry their weight on the top layer.
    for j in range(5):
        xx=width*((j+.5)/5-.5)
        if j in (seed%5,):continue
        for k in range(rng.randrange(2,6)):
            yy=front+1.13+1.58*k
            if (k+j+seed)%3:
                layers=rng.randrange(2,5)
                for t in range(layers):
                    for q in (-1,1):
                        goods.case(rng,(xx+q*.74+rng.uniform(-.024,.024),yy,.116+t*.613),(1.397,1.19,.613))
                if rng.random()<.36:
                    goods.sheet(rng,(xx,yy,.116+layers*.613),2.951,1.224,.69*layers*.613)
            else:
                for l in (-1,0,1):
                    for h in (-1,1):
                        count=rng.randrange(4,9)
                        for t in range(count):
                            goods.bag(goods.g,rng,(xx+l*.86+.034*sin(t+j),yy+h*.29,.113+.173*t),
                                      rng.uniform(-.12,.12),count-1-t)
    # Timber stacks alongside the shorter open shed, within the same lot.
    if width<21.:
        for h in range(8):
            for j in range(6):
                box((half+.56+.246*j,mid,.145+.205*h),(.235,rng.uniform(6.8,10.3),.197),
                    rng.choice(('956a44','b2895d','885d45','986f53')),W)


def _loft(xx,seed,bay,side,offsets):
    """Hanging upper leaves. Keep the track inside the two canopy stays."""
    rng=Random(2169+seed*344+side*17+bay*6)
    opened=[sign for sign,d in zip((-1,1),offsets) if d>1.]
    if opened:
        # Place goods on the gallery in the light at the opening. The
        # back row is always inside the 1.69 m edge of the boarded floor.
        half=len(opened)==1
        dx=(.426*opened[0] if half else rng.uniform(-.51,.46))
        if (bay+seed+side)%4!=2:
            lim=2 if rng.random()<.34 else 1
            for j in range(lim):
                goods.case(rng,(xx+dx,.486,4.563+j*.574),(.836,.693,.574))
        if not half:
            goods.case(rng,(xx-dx,1.218,4.563),(1.259,.727,.733))
    # The original external roller track stays continuous above both
    # leaves. Return the corner irons along the end grain of the sill.
    box((xx,-.123,7.211),(4.77,.121,.094),iron,M)
    box((xx,-.164,7.265),(4.79,.074,.026),rail,M)
    box((xx,-.105,4.531),(4.638,.092,.053),'544a42',M)
    style=(seed+bay+2*side)%4
    base=tuple(bytes.fromhex(('846951','8e765d','6b5844','72604b')[style]))
    trim=('5c4c3b','756249','574434','5e4b3a')[style]
    for sign,d in zip((-1.,1.),offsets):
        x=xx+sign*d
        box((x,-.084,5.84),(1.14,.041,2.558),'4e3e2e',W)
        n=7 if style!=1 else 6
        for j in range(n):
            offset=(j+.5-.5*n)*1.135/n
            tint=rng.randint(-11,10)
            colour=tuple(c+tint for c in base)
            box((x+offset,-.121,5.84),(1.135/n-.007,.041,2.557),colour,W)
        for z in (4.673,5.847,7.006):
            box((x,-.161,z),(1.133,.043,.129),trim,W)
        if style in (0,3):
            beam((x-sign*.458,-.157,4.734),(x+sign*.46,-.157,5.795),
                 .045,.098,trim,W)
        for k in (-1.,1.):
            box((x+.548*k,-.142,5.84),(.044,.101,2.56),'5c5043',M)
            u=x+k*.415
            box((u,-.198,7.099),(.085,.03,.284),iron,M)
            rod((u,-.183,7.226),(u,-.227,7.226),.065,'675846',M,10)
            rod((u,-.225,7.226),(u,-.244,7.226),.027,'403730',M,6)
            if not side and seed in (3,4,5,7,8):
                for z in (4.672,5.845,7.001):
                    rod((u,-.176,z),(u,-.198,z),.018,'47392e',M,6)
        u=x-.416*sign
        z=5.564+rng.uniform(-.061,.062)
        rod((u,-.21,z-.088),(u,-.21,z+.088),.017,'40382e',M,8)
        for h in (z-.088,z+.088):
            rod((u,-.138,h),(u,-.21,h),.016,'4d4034',M,8)


def warehouse(seed=0):
    """Transit sheds. Retain the gabled section and the seaward canopies."""
    if seed in OPEN_SIZE:
        return _open_yard(seed)
    c=('aea795','aaa49a','a4a49d','9a9182','b7afa1','97958a','87817c','c0bab0','aba59c','a19b91','a3928a')[seed]
    roof=('756b5c','867666','696b6a','726355','958c7b','636969','87817c','7d7264','726f6a','977967','a3928a')[seed]
    rng=Random(193412+seed)
    # Low loading sill, no brick wainscot or concrete parapet.
    box((0,7,.052),(25.92,14.11,.11),'786f62','stone')
    box((0,7,.109),(25.85,14.06,.014),'ada89b','plaster')
    # The tops of the steel rafters follow the zinc slope. Allow for
    # half the steel section along the roof normal and 3 mm of bedding.
    high=9.71-.0685*sqrt(1.+.221**2)-.003
    for xx in (-12.85,-6.425,0.,6.425,12.85):
        box((xx,7,8.04),(.147,13.98,.143),iron,M)
        for sign in (-1,1):
            beam((xx,7+sign*6.93,high-.221*6.93),(xx,7,high),.132,.137,iron,M)
    shafts={0:(-8.,0.,8.),2:(-9.65,-3.215,3.215,9.65),3:(-7.6,7.6),4:(-9.5,-3.3,2.9,9.1),
            5:(-7.,0.,7.),7:(-8.6,8.6),8:(-9.5,-3.2,3.1,9.4),9:(-6.,0.,6.)}
    for s in (-1,1):
        # Gable ends and pitched metal roof. The low eaves clear the original
        # gutter fittings. The monitors admit light through the open bays.
        with at((s*12.91,7,0),s*pi/2):
            _sheet(14,.11,8.17,c)
            tri((-7,0,8.17),(7,0,8.17),(0,0,9.71),c,M)
            for x in (-6.935,-3.5,0,3.5,6.935):
                box((x,-.044,4.06),(.15,.108,8.04),rail,M)
            for x in (-3.5,3.5):
                with at((x,-.068,0)):
                    _door(0,0,3.32,2.68,True)
                    _window(0,0,5.58,1.89,2.26)
            box((0,-.032,8.05),(14.12,.16,.14),iron,M)
        def slope(x,d):
            return (x,7+s*d,9.71-.221*d)
        # Lap joints, short replacement sheets and bands of zinc weathering.
        cols=[-13.16]+[.687*j for j in range(-18,19)]+[13.16]
        repair=rng.randrange(3,33)
        for j,(a,b) in enumerate(zip(cols,cols[1:])):
            f=rng.uniform(.91,1.062)
            for i in range(4):
                u,v=i*1.825,(i+1)*1.825
                tint=[min(255,round(k*f*rng.uniform(.971,1.022))) for k in bytes.fromhex(roof)]
                if repair<=j<repair+(1+seed%4) and i in (1,2):
                    tint=tuple(bytes.fromhex('aaa798' if seed%2 else '855f4e'))
                # Admit daylight through the real monitors. Trim only the
                # first roofing sheet beneath each raised glazing curb.
                if i==0 and any(abs(.5*(a+b)-sx)<2.074 for sx in shafts[seed]):u=.944
                quad(slope(a,u),slope(b,u),slope(b,v),slope(a,v),tuple(tint),M)
                if i==3 and rng.random()<.33:
                    x=rng.uniform(a,b-.11)
                    beam(slope(x,6.42+rng.random()*.61),slope(x,7.29),.087,.014,'815942',M)
        for j in range(-19,20):
            beam(slope(j*.687,0),slope(j*.687,7.3),.035,.053,rail,M)
        box((0,7+s*7.28,8.076),(26.36,.105,.152),iron,M)
        for x in (-13.16,13.16):
            beam(slope(x,0),slope(x,7.31),.11,.132,iron,M)
    box((0,7,9.73),(26.40,.24,.115),rail,M)
    for x in shafts[seed]:
        for side in (-1,1):
            box((x,7+side*1.028,9.69),(4.937,.127,.442),iron,M)
            box((x+side*2.398,7,9.694),(.136,2.044,.43),iron,M)
        for side in (-1,1):
            a,b=7+side*1.099,7.
            glaze=Random(73*seed+round(x*170)+side)
            for j in range(-4,4):
                u=x+j*.62
                tone=glaze.choice(('4a514e','2a353d','5a6462','4d524e','3e4343','687471','404338','544e42'))
                # Small pane-to-pane offsets break the uniform blue strip.
                dz=glaze.uniform(-.021,.022)
                lift=glaze.uniform(.087,.192) if glaze.random()<.173 else 0.
                edge=a+.13*lift*side
                if lift:
                    for xx in (u,u+.62):
                        beam((xx,edge,9.901+lift),(xx,b,10.41+dz),.036,.052,rail,M)
                    beam((u,edge,9.901+lift),(u+.62,edge,9.901+lift),.037,.091,'705f4d',M)
                    beam((u+.47,a,9.89),(u+.47,edge,9.9+lift),.024,.021,rail,M)
                quad((u,edge,9.901+lift),(u+.62,edge,9.901+lift),(u+.62,b,10.41+dz),(u,b,10.41+dz),tone,'glass')
                if glaze.random()<.34:
                    beam((u,a,9.911),(u+.62,a,9.911),.046,.053,'60554b',M)
            for j in range(-4,5):
                beam((x+j*.62,a,9.9),(x+j*.62,b,10.41),.055,.084,iron,M)
            u=x+side*2.49
            tri((u,5.901,9.9),(u,8.099,9.9),(u,7,10.41),roof,M)
        box((x,7,10.42),(5.08,.108,.082),iron,M)
    for xx in (-12.932,12.932):
        _post(xx,-.249,.061,8.01,.078,'736551',n=14)
        for z in (.3,2.31,4.45,6.4,7.93):
            _post(xx,-.249,z,.081,.093,iron,n=14)
            box((xx,-.145,z+.04),(.122,.132,.043),rail,M)
    for xx in (-6.43,6.43):
        _line((xx,-.12,3.85),(xx,-.687,3.85),.036,iron)
        _post(xx,-.687,3.49,.36,.044,iron)
        _post(xx,-.687,3.34,.16,.238,'364d45',.048)
        ell((xx,-.687,3.302),(.103,.103,.113),'c1bcab','glass',8)
    for side in (0,1):
        with at((0,14*side,0),pi*side):
            box((0,-.062,4.44),(25.96,.12,.17),iron,M)
            box((0,-.046,8.060),(25.96,.14,.22),iron,M)
            for i in range(5):
                x=6.425*(i-2)
                box((x,-.027,4.06),(.084,.27,8.04),iron,M)
                box((x,-.156,4.06),(.195,.028,8.04),rail,M)
                box((x,-.026,.163),(.327,.36,.122),iron,M)
                if i==4:continue
                xx=x+3.2125
                with at((xx,.055,0)):
                    _sheet(6.425,.113,8.18,c,((4.12,.12,3.73),(2.313,4.48,7.094)))
                closed=rng.random()<.54
                if not side and seed in (4,5,7,8):
                    opened={4:(1,),5:(0,2),7:(2,3),8:(0,1,3)}
                    closed=i not in opened[seed]
                _door(xx,-.047,3.61,4.12,closed,not side)
                # Aperture with a return, sill and a short interior gallery.
                box((xx,.827,4.52),(6.375,1.73,.086),'624e3c',W)
                box((xx,2.61,5.809),(4.54,.071,2.68),'50453a',W)
                for t in (-1,1):
                    box((xx+t*1.141,.11,5.801),(.112,.34,2.632),rail,M)
                    box((xx+t*1.536,1.12,5.757),(.13,2.35,2.566),'634f3c',W)
                offsets=tuple(1.71 if rng.random()<.36 else .576 for _ in range(2))
                _loft(xx,seed,i,side,offsets)
                if side==0:
                    box((xx,-.833,4.18),(6.39,2.30,.126),rng.choice((roof,'7f7c70','70675d')),M)
                    # Tie the roof to a continuous header over the rolling
                    # door. The two stays land outside the loading aperture
                    # and connect to the backing pieces in the upper wall.
                    box((xx,-.104,4.014),(6.386,.161,.113),iron,M)
                    for t in (-1,0,1):
                        a=xx+2.39*t
                        box((a,-.941,4.058),(.134,2.098,.126),iron,M)
                        if t:
                            box((a,.128,4.614),(.142,.208,.532),'65574a',M)
                    box((xx,-2.01,4.15),(6.41,.101,.21),rail,M)

def _mill(w,l,h,up,c,roof,front=True,closed=False):
    """Ridge running inland, near-white gables as seen across the water."""
    a=w/2
    if front and not closed:
        gap,rise=min(3.6,w*.35),min(3.78,h-.6)+.12
        # Deep jambs are part of the masonry. Retain the brick plinth but
        # split it under the partly open door so daylight can reach the sill.
        for side in (-1,1):
            x=side*(gap+w)/4
            box((x,l/2,h/2),((w-gap)/2,l,h),c,'plaster')
            box((x+.03*side,l/2,.57),((w-gap)/2+.06,l+.144,1.14),'8e614d','brick')
        box((0,l/2,(rise+h)/2),(gap,l,h-rise),c,'plaster')
        box((0,(l+4.28)/2,rise/2),(gap,l-4.28,rise),'544a3d','wood')
        box((0,2.11,.059),(gap+.013,4.49,.12),'8f836c','stone')
    else:
        box((0,l/2,h/2),(w,l,h),c,'plaster')
        box((0,l/2,.57),(w+.12,l+.144,1.14),'8e614d','brick')
    for yy in (0,l):
        tri((-a,yy,h),(a,yy,h),(0,yy,h+up),c,'plaster')
        for s in (-1,1):
            beam((0,yy,h+up-.37),(s*a,yy,h-.37),.17,.14,'b9ab93','plaster')
        box((0,yy,h-.078),(w+.18,.156,.162),'b9ac96','plaster')
        box((0,yy,h+.38),(1.33,.165,.91),oil,W)
        for k in range(5):
            box((0,yy,h+.064+.156*k),(1.28,.23,.074),'94856d',W)
    box((0,l/2,h+up+.071),(.265,l+1,.157),rail,M)
    for s in (-1,1):
        def slope(x,y):return (s*x,y,h+up-x*up/a+.033)
        span=a+.235
        p=[slope(0,-.42),slope(span,-.42),slope(span,l+.43),slope(0,l+.43)]
        quad(*p,roof,'roof')
        for j in (0,2,3):
            beam(p[j],p[(j+1)%4],.15,.15,oil,W)
        for j in range(1,int(l/1.18)+1):
            y=j*1.16-.25
            beam(slope(0,y),slope(span,y),.041,.062,rail,M)
        with at((s*a,l/2,0),s*pi/2):
            n=max(2,round(l/3.16))
            for i in range(n):
                x=((i+.5)/n-.5)*l
                _window(x,0,h*.59,1.6,min(2.51,.39*h))
                box((x-l/(2*n),-.068,h/2),(.27,.18,h),c,'plaster')
            for x in (-l*.455,l*.455):
                _post(x,-.077,.118,h-.1,.081,rail)
    if front:
        _door(0,-.091,min(3.78,h-.6),min(3.6,w*.35),closed)
        if h>5:
            for u in (-1,1):
                beam((u*1.91,-.082,4.53),(u*1.91,-1.22,4.22),.093,.11,iron,M)
                beam((u*1.91,-.082,3.79),(u*1.91,-1.22,4.22),.082,.094,iron,M)
            quad((-2.12,-.11,4.58),(2.12,-.11,4.58),(2.12,-1.39,4.22),(-2.12,-1.39,4.22),'5f655f',M)
            box((0,-1.39,4.20),(4.32,.081,.135),'4e5146',M)
            for j in range(-5,6):
                beam((j*.39,-.11,4.6),(j*.39,-1.39,4.24),.032,.033,'7b7568',M)
        for s in (-1,1):
            _window(s*w*.322,-.043,.49*h,1.25,h*.389)
            box((s*(a-.234),-.08,h/2),(.31,.27,h),c,'plaster')
            _post(s*(a-.66),-.116,.17,h-.146,.064,rail)
            if h>=6:
                _window(s*w*.322,-.043,.811*h,1.25,.87)
        if h>=6: _window(0,-.052,h-.99,2.88,1.21)
    else:
        for j in (-1,0,1):
            _window(j*w*.307,-.05,h*.523,1.53,min(h*.38,2.07))
    for j in (-1,0,1):
        with at((j*w*.315,l,0),pi):
            _window(0,-.05,h*.525,1.45,h*.371)

def _lean_to():
    # The low right wing falls away from the twin gables in NCL 002417468.
    # Under the eaves the picture is dark. Bay spacing and windows are inferred.
    w,l=13.08,23.74
    high,low=6.01,3.91
    def pitch(x,y):
        return (x,y,high+(low-high)*x/w)
    box((w/2,l/2,low/2),(w,l,low),'aa9f88','plaster')
    box((w/2,l/2,.27),(w+.035,l+.09,.54),'815844','brick')
    box((.035,l/2,high/2),(.07,l,high),'b5aa93','plaster')
    for y in (0,l):
        tri((0,y,low),(w,y,low),(0,y,high),'b5aa93','plaster')
        beam(pitch(0,y),pitch(w,y),.132,.135,oil,W)
    quad(pitch(-.16,-.63),pitch(w+.41,-.63),pitch(w+.41,l+.32),
         pitch(-.16,l+.32),'948a74','roof')
    for i in range(21):
        y=-.63+i*1.22
        beam(pitch(-.16,y),pitch(w+.41,y),.071,.088,'746758',W)
    beam(pitch(w+.41,-.63),pitch(w+.41,l+.32),.149,.148,oil,W)
    for i in range(5):
        x=w*i/4
        z=pitch(x,0)[2]
        box((x,-.075,z/2),(.153,.163,z),oil,W)
        if i<4:
            _window(x+w/8,-.082,2.16,2.75,1.86)
    with at((w,l/2,0),pi/2):
        for j in range(7):
            _window((j-3)*3.3,0,2.14,1.67,1.65)

def factory(seed=0):
    """Rong-machi works. Composite facade estimated from NCL 002417468."""
    rng=Random(seed+1910)
    box((0,17,-.037),(44.92,33.87,.101),'9b927e','dirt')
    for i,x in enumerate((-6.4,3.87)):
        with at((x,2.1,0)):
            _mill(10.24,24.3,6.63,2.53,('c7bca5','c2b49c')[i],('66645b','615d56')[i],closed=i==0)
    with at((9.035,6.18,0)):
        _lean_to()
    with at((-17.59,8.07,0)):
        _mill(9.33,13.32,4.21,1.83,'aa9176','625f58',False)
    with at((-17.44,22.17,0)):
        _mill(9.06,10.44,5.52,2.07,'bdaf97','736860')
    # A short lean-to connector ties the paired works to the side shed.
    for s in (-1,1):
        with at((s*16.72,5.4 if s>0 else 6.72,0)):
            for k in range(3):
                x=-3.04+k*3.04
                box((x,-.68,1.68),(.162,.162,3.36),oil,W)
                beam((x,-.68,3.28),(x,1.48,4.04),.172,.175,teak,W)
            quad((-3.41,-1,3.23),(3.42,-1,3.23),(3.42,1.53,4.18),(-3.41,1.53,4.18),'746557','roof')
    # Smokestack behind the twin gables, sombre cap and visible masonry bands.
    x,y=-8.93,29.76
    box((x,y,1.16),(4.27,4.27,2.32),'835840','brick')
    rod((x,y,2.32),(x,y,23.66),1.81,'b29176','brick',24,.86)
    for h in (2.4,5.2,8.04,11,14.2,17.3,20.4,22.82):
        _post(x,y,h,.091,1.881-.0445*(h-2.32),iron,n=24)
    for z,h,r,c in ((23.17,.26,.97,'97775c'),(23.43,.39,1.043,'805e4a'),
                    (23.82,.24,1.116,'675448'),(24.06,.04,.85,'272522')):
        _post(x,y,z,h,r,c,n=24)
    for i in range(53):
        z=2.62+.386*i
        box((x,y-1.96+.0445*(z-2.32),z),(.46,.08,.043),iron,M)
    for s in (-1,1):
        _line((x+.217*s,y-1.96,2.32),(x+.217*s,y-1.026,23.24),.033,iron)
    # Small tower behind the right wing. Purpose and roof pitch unknown.
    x,y=11.8,18.36
    box((x,y,7.87),(2.96,3.22,6.72),'b7ab91','plaster')
    for z in (9.33,11.08,11.28):
        box((x,y,z),(3.23,3.45,.144),rail,M)
    for side in range(4):
        with at((x,y,0),side*pi/2):
            depth=1.61 if side%2==0 else 1.48
            box((0,-depth-.06,10.22),(1.89,.157,1.36),oil,W)
            for k in range(7):
                box((0,-depth-.15,9.75+.16*k),(1.91,.137,.081),'95846c',W)
            tri((-1.94,-1.94,11.33),(1.94,-1.94,11.33),(0,0,12.89),'49504b','roof')
            beam((-1.94,-1.94,11.35),(0,0,12.91),.079,.09,'685e53',M)
    _post(x,y,12.88,1.19,.042)
    for i in range(2):
        _post(-2+5*i,29.86,0,5.19,2.06,'74685b',n=20)
        _post(-2+5*i,29.86,5.19,.64,2.09,'675948',.196,n=20)
        for h in (.24,1.42,2.81,4.18,5.16):
            _post(-2+5*i,29.86,h,.078,2.099,iron,n=20)
    for x in (-9.7,-2,5,12.1,18.75):
        _post(x,32.29,0,4.88,.122)
    for z in (4.18,4.64):
        _line((-9.7,32.29,z),(18.75,32.29,z),.146,rail)
    # The postcard caption names the company, but no sign is legible on the building.
    with at((-16.81,2.49,.016),-.08):
        goods._sacks(rng)
    with at((16.19,2.68,.016),.099):
        goods._cakes(rng)
    for u in (-9.84,7.46):
        for j in range(4):
            x=u+(j%2-.5)*.88
            y=.61+.55*(j//2)
            count=rng.randint(1,4)
            for i in range(count):
                goods.bag(goods.g,rng,(x,y,.017+.173*i),rng.uniform(-.13,.15),count-1-i)
