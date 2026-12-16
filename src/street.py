"""Street furniture for the Takao scene. Metres, positive X is vehicle front."""
from geo import at, box, ell, beam, rod, quad, poly, norm, sub, mul, add, cross
from math import pi, sin, cos, sqrt
from random import Random

_IRON='393939'
_PAINT='202a26'
_NICKEL='bfb8a7'
_BRASS='b79462'
_RUBBER='2c2b27'
_DARK='28241e'
_WOOD='815636'
_BAMBOO='c29861'
_M='metal'
_W='wood'
_F='fabric'
_TAU=2*pi

def _skin(slices,c,m,loop=False,seam=False):
    for u,v in zip(slices,slices[1:]+([slices[0]] if loop else [])):
        for j in range(len(u)-1+int(seam)):
            k=(j+1)%len(u)
            quad(u[j],u[k],v[k],v[j],c,m)

def _path(points,r,c,m=_M,n=5):
    for p,q in zip(points,points[1:]):
        rod(p,q,r,c,m,n)

def _ring(x,y,z,r,th,breadth,c,m=_M,n=28,p=6,a0=0,a1=_TAU,profile=None):
    # Axle is parallel to Y. A shaped section keeps wheels legible in silhouette.
    cross = profile or [(th*cos(_TAU*j/p),breadth*sin(_TAU*j/p)) for j in range(p)]
    slices=[]
    for i in range(n+1):
        t=a0+(a1-a0)*i/n
        slices.append([(x+(r+dr)*cos(t),y+dy,z+(r+dr)*sin(t)) for dr,dy in cross])
    _skin(slices,c,m,seam=True)

def _spokes(x,y,z,r,n,width,hub,lateral,c,wooden=False):
    for k in range(n):
        a=k*_TAU/n
        offset=0 if wooden else (-1 if k%2 else 1)
        near=(x+hub*cos(a+.40*offset),y+offset*lateral,z+hub*sin(a+.40*offset))
        far=(x+r*cos(a),y,z+r*sin(a))
        if wooden:
            rod(near,far,width,c,_W,6,width*.65)
        else:
            rod(near,far,width,c,_M,4)

def _bar(points,r,colour,n=12):
    """A rolled tube round its bend, with shared normals at the elbows."""
    for _ in range(3):
        keys=[points[0]]
        for a,b in zip(points,points[1:]):
            keys.extend((add(mul(a,.76),mul(b,.24)),add(mul(a,.24),mul(b,.76))))
        points=keys+[points[-1]]
    u=(0.,0.,1.)
    sections=[]
    for j,point in enumerate(points):
        d=norm(sub(points[min(j+1,len(points)-1)],points[max(j-1,0)]))
        if j==0 and abs(d[2])>.81:
            u=(0.,1.,0.)
        v=norm(cross(d,u))
        u=cross(v,d)
        sections.append([add(point,add(mul(u,r*cos(k*_TAU/n)),mul(v,r*sin(k*_TAU/n)))) for k in range(n)])
    _skin(sections,colour,_M,seam=True)
    poly(sections[0][::-1],colour,_M)
    poly(sections[-1],colour,_M)


def _saddle():
    # One leather cover narrows from the sprung cantle towards the nose.
    rows=[]
    for x,w,h in ((-.384,.013,.009),(-.376,.055,.017),(-.358,.081,.022),
                   (-.328,.092,.026),(-.285,.093,.025),(-.25,.076,.024),
                   (-.22,.051,.022),(-.193,.038,.019),(-.163,.032,.017),
                   (-.112,.029,.016),(-.088,.024,.014),(-.078,.014,.011),
                   (-.076,.006,.006)):
        def section(t):
            c,q=cos(t),sin(t)
            sag=.011*((x+.190)/.19)**2+.006*(x+.24)
            return (x,w*c,.908+sag+h*q-.007*c*c+.0017*cos(2*t))
        rows.append([section(_TAU*k/20.) for k in range(20)])
    _skin(rows,'5d3c2d',_F,seam=True)
    poly(rows[0][::-1],'563326',_F)
    poly(rows[-1],'674836',_F)
    for s in (-1,1):
        edge=[row[10 if s<0 else 0] for row in rows]
        _path(edge,.0024,'875d43',_F,6)
        for x,y,z in edge[1:5]:
            ell((x,y,z+.004),(.0038,.0037,.004),'927554',_M,9)
        _bar([(-.231,0.,.86),(-.30,s*.055,.837),(-.37,s*.062,.892)],.0056,_IRON)
        wire=[(-.308+.0182*cos(j*_TAU/12.),s*.052+.0182*sin(j*_TAU/12.),
               .846+.052*j/53.) for j in range(54)]
        _path(wire,.0038,'5e564c',_M,6)
    _bar([(-.24,0.,.874),(-.173,0.,.867),(-.11,0.,.894)],.0065,'38322a')


def _headlamp(paint):
    # Rounded pressed metal housing, a retaining ring and convex glass.
    def section(x,r):
        return [(x,r*cos(_TAU*i/36.),.877+r*sin(_TAU*i/36.)) for i in range(36)]
    rows=[section(x,r) for x,r in ((.463,.004),(.465,.016),(.472,.029),(.485,.042),
           (.504,.054),(.534,.061),(.567,.064),(.580,.064),(.583,.068),(.590,.067))]
    _skin(rows,paint,_M,seam=True)
    _skin([section(.586,.0675),section(.593,.068),section(.597,.065),section(.598,.058)],
          'aca58e',_M,seam=True)
    _skin([section(.595+.013*sin(i*pi/16.),.059*cos(i*pi/16.)) for i in range(9)],
          'd0c8ac','glass',seam=True)
    rod((.523,0.,.934),(.523,0.,.949),.009,_NICKEL,_M,12)
    rod((.441,0.,.877),(.471,0.,.877),.013,paint,_M,14)
    for s in (-1,1):
        _bar([(.367,.015*s,.835),(.449,.038*s,.835),(.524,.062*s,.877)],.005,paint)
        rod((.527,.060*s,.877),(.527,.064*s,.877),.008,'aba897',_M,8)


def _chainset(bb,axle,height,paint):
    # The two straight lengths follow the common external tangents of
    # the chainring and sprocket. Inner and outer plates share each pin.
    from math import atan2,acos
    y=-.0607
    wheels=[(-axle,height,.0401,20),(bb[0],bb[2],.1027,51)]
    for x,z,r,count in wheels:
        _ring(x,y,z,r-.009,.006,.0028,paint,_M,count,8)
        for j in range(count):
            a=(j+.5)*_TAU/count
            p=lambda b:(x+b*cos(a),y,z+b*sin(a))
            beam(p(r-.008),p(r+.0022),.0051,.0046,'665a47',_M)
        for i in range(5):
            a=i*_TAU/5+.21
            p=lambda b,t=0.:(x+b*cos(a+t),y,z+b*sin(a+t))
            beam(p(.021,-.083),p(.72*r),.013,.007,paint,_M)
            for side in (-1,1):
                beam(p(.69*r),p(r-.007,.191*side),.008,.0061,paint,_M)
            pin=p(.67*r)
            rod(add(pin,(0,-.005,0)),add(pin,(0,.005,0)),.0045,'a09278',_M,7)
    (a,h,r,_),(b,k,R,_)=wheels
    slope=atan2(k-h,b-a)
    sweep=acos((r-R)/sqrt((b-a)**2+(k-h)**2))
    def arc(x,z,r,start,end):
        n=max(1,round((end-start)*r/.0127))
        return [(x+r*cos(start+(end-start)*i/n),y,z+r*sin(start+(end-start)*i/n)) for i in range(n+1)]
    first=arc(a,h,r,slope+sweep,slope+_TAU-sweep)
    last=arc(b,k,R,slope-sweep,slope+sweep)
    def length(p,q):
        steps=round(sqrt(sum(t*t for t in sub(q,p)))/.0127)
        return [add(p,mul(sub(q,p),i/steps)) for i in range(1,steps)]
    chain=first+length(first[-1],last[0])+last+length(last[-1],first[0])
    for i,p in enumerate(chain):
        q=chain[(i+1)%len(chain)]
        lateral=.0034+.0013*(i%2)
        for side in (-1,1):
            dx=(0,lateral*side,0)
            beam(add(p,dx),add(q,dx),.0064,.0017,'42382d' if i%2 else '5f584a',_M)
        rod(add(p,(0,-.0058,0)),add(p,(0,.0058,0)),.00271,'807b6d',_M,6)


def _stirrup(axle,h,side):
    # The support runs inside the fork and ends at the rim. The shoe
    # follows the wheel instead of terminating at the mudguard.
    theta=1.836
    def point(off,y,r):
        return (axle+r*cos(theta+off),side*y,h+r*sin(theta+off))
    a=(.461,side*.042,.68)
    _bar([a,(.456,.043*side,.658),point(.019,.032,.304),point(0,.025,.301)],.0041,_NICKEL,9)
    _ring(axle,.026*side,h,.302,.005,.0045,'8c8069',_M,12,6,theta-.086,theta+.086)
    _ring(axle,.0191*side,h,.302,.0049,.0029,_RUBBER,'plain',12,6,theta-.074,theta+.074)
    rod(point(0,.023,.302),point(0,.033,.302),.0051,'8e8c7d',_M,6)
    rod(a,(.461,side*.049,.68),.0062,'88796c',_M,9)


def bike(seed=0):
    """1.82 x .56 m roadster with rear stand, brake links and parcel carrier."""
    paint=['25312d','252526','38372c','322925'][seed%4]
    axle=.543
    h=.355
    for s in [-1,1]:
        x=s*axle
        _ring(x,0,h,.334,.021,.022,_RUBBER,'plain',88,14)
        _ring(x,0,h,.307,.011,.015,'8c8a7f',_M,80,8)
        _spokes(x,0,h,.302,32,.00168,.018,.024,'8c867b')
        for side in (-1,1):
            _ring(x,.0187*side,h,.329,.0018,.0017,'534739','plain',80,5)
            _ring(x,.0139*side,h,.314,.00165,.0014,'aea490',_M,80,5)
        for j in range(79):
            a=_TAU*(j+.115*(s+1.))/79.
            def p(d,t,r):
                return (x+r*cos(a+t),d,h+r*sin(a+t))
            rod(p(-.010,-.008,.352),p(.010,.008,.352),.00115,'37332d','plain',4)
        rod((x-.202,.002,h+.207),(x-.184,.002,h+.188),.0038,'635841',_M,8)
        rod((x,-.065,h),(x,.065,h),.021,_IRON,_M,8)
        for t in (-1,1):
            rod((x,t*.025,h),(x,t*.032,h),.035,_NICKEL,_M)
        # Enamel mudguards
        start,end=((.91,3.34) if s<0 else (.56,2.53))
        _ring(x,0,h,.38,.006,.033,paint,_M,54,10,start,end)
        seat_angle=start+.061 if s==1 else end-.124
        x1,z1=x+.379*cos(seat_angle),h+.379*sin(seat_angle)
        for t in (-1,1):
            rod((x,t*.045,h),(x1,t*.023,z1),.0039,_IRON,_M,9)
            rod((x1,t*.021,z1),(x1,t*.033,z1),.0059,'8a7c68',_M,11)
    bb=(-.102,0,.291)
    seat=(-.231,0,.813)
    stem=(.342,0,.869)
    neck=(.402,0,.704)
    for a,b,r in [(bb,seat,.018),(bb,neck,.018),(seat,stem,.016),(neck,stem,.024)]:
        rod(a,b,r,paint,_M,14)
    for s in (-1,1):
        rear=(-axle,s*.054,h)
        rod(seat,rear,.011,paint,_M,6)
        rod(bb,rear,.012,paint,_M,6)
        _path([neck,(.411,.044*s,.668),(.486,.055*s,.40),(axle,.055*s,h)],.014,paint,_M)
        _path([rear,(-.71,.107*s,.023),(-.759,.107*s,.010)],.008,paint)
        # Rear parcel rack with paired stays
        _path([rear,(-.702,.071*s,.776),(-.325,.071*s,.776),seat],.007,paint)
        rod(rear,(-.374,.064*s,.78),.006,paint,_M,5)
    rod((-.759,-.107,.01),(-.759,.107,.01),.009,paint,_M)
    for x in [-.697,-.562,-.445,-.335]:
        rod((x,-.075,.776),(x,.075,.776),.006,paint,_M,5)
    rod(seat,(-.25,0,.891),.015,_NICKEL,_M)
    _saddle()
    _bar([stem,(.31,0,.972),(.306,0,1.016),(.399,0,1.035),(.425,0,1.035)],.015,_NICKEL,16)
    rod((.425,-.022,1.035),(.425,.022,1.035),.0187,'8b877c',_M,16)
    for s in (-1,1):
        pts=[(.425,0,1.035),(.431,.145*s,1.04),(.391,.22*s,1.078),(.302,.242*s,1.084)]
        _bar(pts,.012,_NICKEL)
        a,b=pts[-1],(.182,.267*s,1.085)
        rod(a,b,.0155,'3c3027',_W,18,.0168)
        for j in range(13):
            q=add(a,mul(sub(b,a),.15+j*.061))
            rod(q,add(q,mul(sub(b,a),.018)),.0168,'544337',_W,14)
        rod(a,add(a,mul(sub(b,a),.084)),.0175,'8c8777',_M,16)
        ell(b,(.011,.0167,.0167),'302521',_W,16)
        _bar([(.341,0,.919),(.39,s*.16,1.019),(.313,.237*s,1.032),(.222,.252*s,1.029)],.005,_NICKEL)
        _bar([(.339,s*.022,.934),(.405,s*.041,.759),(.461,s*.042,.68)],.004,_NICKEL)
        _stirrup(axle,h,s)
        rod((.316,s*.236,1.028),(.316,s*.236,1.09),.0061,'9f9a88',_M,12)
        rod((.325,s*.236,1.085),(.301,s*.242,1.084),.0158,'887f6c',_M,15)
        rod((.317,s*.228,1.033),(.317,s*.246,1.033),.0095,_NICKEL,_M,12)
        ell((.222,.252*s,1.029),(.0062,.0061,.0065),'817967',_M,11)
    _headlamp(paint)
    # Chain, crankset, pedals
    _chainset(bb,axle,h,paint)
    for s in (-1,1):
        rod((bb[0],s*.071,bb[2]),(bb[0]-.091*s,s*.077,bb[2]+.142*s),.009,_NICKEL,_M,5)
        pivot=(bb[0]-.091*s,s*.129,bb[2]+.142*s)
        rod(add(pivot,(0.,-.055,0.)),add(pivot,(0.,.055,0.)),.009,'857464',_M,10)
        for x in (-.025,.025):
            box(add(pivot,(x,0.,0.)),(.019,.092,.022),_RUBBER)
        for y in (-.052,.052):
            box(add(pivot,(0.,y,0.)),(.072,.009,.019),'7d7665',_M)
    rod((bb[0],-.085,bb[2]),(bb[0],.085,bb[2]),.025,_IRON,_M,24)
    for side in (-1,1):
        rod((bb[0],.084*side,bb[2]),(bb[0],.088*side,bb[2]),.019,_NICKEL,_M,20)
        rod((bb[0],.088*side,bb[2]),(bb[0],.093*side,bb[2]),.012,'685f52',_M,6)

def pole(seed=0):
    """Crossarms from the Yamashita-cho street postcard, with projecting lamp."""
    c=['6e5138','66503d','74573b'][seed%3]
    rod((0,0,-.025),(0,0,9.265),.145,c,_W,36,.094)
    rod((0,0,0),(0,0,.31),.149,'474034',_W,36,.144)
    rod((0,0,9.245),(0,0,9.30),.108,_IRON,_M,36,.105)
    for z in [.37,3.60,4.39,5.06]:
        rr=.145-.051*(z+.025)/9.29
        rod((0,0,z),(0,0,z+.036),rr+.007,_IRON,_M,36,rr+.0068)
        # The clip returns to the same tapered radius at both edges.
        for h in (z-.002,z+.034):
            rod((0,0,h),(0,0,h+.004),rr+.008,'61594c',_M,36)
        theta=seed*.736+.29*z
        with at((0,0,z+.017),theta):
            box((0,-rr-.008,0),(.046,.027,.033),'504943',_M)
            rod((0,-rr-.017,0),(0,-rr-.029,0),.013,'726759',_M,6)
    for j in range(5):
        z=6.05+.707*j
        box((0,0,z),(.10,1.66,.093),c,_W)
        if j in [0,3]:
            for s in [-1,1]:
                rod((0,.11*s,z-.50),(0,.55*s,z-.03),.019,_IRON,_M,5)
        for y in [-.73,-.383,.383,.73]:
            rod((0,y,z+.03),(0,y,z+.19),.025,_IRON,_M,5)
            rod((0,y,z+.104),(0,y,z+.162),.075,'d8d9c7','plain',7,.045)
            rod((0,y,z+.19),(0,y,z+.214),.058,'ccc9b7','plain',7,.046)
    for i in range(5):
        s=(-1)**i
        rod((0,.10*s,3.89+i*.38),(0,.268*s,3.89+i*.38),.014,_IRON,_M,5)
    # Lamp arm, brace, pressed shade and opal glass.
    _path([(0,-.10,5.05),(0,-.63,5.05),(0,-.84,4.98),(0,-.90,4.89),(0,-.90,4.75)],.022,_IRON)
    rod((0,-.1,4.4),(0,-.62,5.05),.019,_IRON,_M,5)
    rod((0,-.90,4.81),(0,-.90,4.66),.056,_IRON,_M,8,.095)
    rod((0,-.90,4.66),(0,-.90,4.595),.087,'455044',_M,12,.224)
    rod((0,-.90,4.59),(0,-.90,4.58),.218,'d7cfb4','plain',12)
    ell((0,-.90,4.505),(.102,.102,.136),'e4dfc9','glass',10)

def wires(a,b):
    """Catenary approximation. a,b are pole bases, east-west spans."""
    length=sqrt((b[0]-a[0])**2+(b[1]-a[1])**2)
    for j in range(5):
        for side in (-1,1):
            y=side*(.73 if j%2==0 else .383)
            z=6.05+.707*j+.17
            sag=length*(.018+.004*cos(j*16.7+side))
            pts=[]
            for t in range(9):
                u=t/8
                pts.append((a[0]*(1-u)+b[0]*u,a[1]*(1-u)+b[1]*u+y,
                            a[2]*(1-u)+b[2]*u+z-4*u*(1-u)*sag))
            _path(pts,.008 if j%2 else .0095,'423e36',_M,4)
