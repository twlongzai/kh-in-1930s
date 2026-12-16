"""Earlier civic buildings at Yamashita and Minato, directly informed by NCPI plates.
Coordinates in metres. South facade on the x axis, forecourts extending to y=-4.9.
"""
from math import pi, sin, cos
from random import Random
from geo import at, box, beam, rod, ell, tri, quad, sign
from shops import _arch
_WHITE='dfd6be'
_WALL='c5b89e'
_STONE='968e80'
_SILL='cfc5b1'
_WOOD='634733'
_EAVE='43372e'
_TILE='474949'
_BRICK='995943'
_IRON='464539'

def _b(x,y,z,w,d,h,c,m='plaster'):
    box((x,y,z),(w,d,h),c,m)

def _hip(x,y,z,w,d,h,clr=_TILE):
    """Two hips, a clay ridge and rake caps."""
    a,b=w*.5,d*.5
    l=max(.14,a-b*.77)
    with at((x,y,z)):
        for s in (-1,1):
            p,q=(s*a,-b,0),(s*a,b,0)
            peak=(s*l,0,h)
            tri(p,q,peak,clr,'roof')
            for t in (-1,1):
                rod((s*a,t*b,.023),peak,.114,'555755','roof',8)
            quad((-a,s*b,0),(a,s*b,0),(l,0,h),(-l,0,h),clr,'roof')
            _b(0,s*b,-.103,w,.158,.208,_EAVE,'wood')
            _b(s*a,0,-.103,.158,d,.208,_EAVE,'wood')
            _b(0,s*b,.008,w,.194,.059,clr,'roof')
        _b(0,0,-.136,w-.12,d-.12,.071,'735c44','wood')
        _b(0,0,h+.055,l*2+.311,.344,.159,'454645','roof')
        rod((-l-.226,0,h+.19),(l+.226,0,h+.19),.119,'575955','roof',8)

def _window(x,y,z,w,h,paint,rng,n=2,shade=False):
    """Narrow double-hung sashes and a lightly projecting moulded surround."""
    with at((x,y,z)):
        grey=rng.choice(('424944','48504d','37413f','313d39','525b57','5e5e4f'))
        _b(0,-.052,0,w+.061,.1,h+.047,'30291f','dark')
        _b(0,-.106,0,w,.017,h,grey,'glass')
        for i in range(n+1):
            _b(w*(i/n-.5),-.159,0,.067 if i in (0,n) else .039,.082,h+.084,paint,'wood')
        for i in range(7):
            _b(0,-.164,h*(i/6-.5),w,.08,.059 if i%3==0 else .024,paint,'wood')
        for s in (-1,1):
            _b(0,-.121,s*(h*.5+.084),w+.34,.28,.145,_WHITE,'stone')
        if shade or (n==3 and paint==_WOOD and rng.random()<.48):
            _curtains(w,h,shade,rng.randrange(1<<24))
        _b(0,-.174,-h*.5-.143,w+.404,.352,.057,_SILL,'stone')

def _door(y,w,z,h,paint):
    with at((0,y,z)):
        _b(0,-.085,h/2,w,.15,h,'26241e','dark')
        for i in (-1,1):
            _b(i*w*.493,-.16,h*.5,.144,.182,h+.139,paint,'wood')
            _b(i*w*.247,-.145,.373,w*.415,.119,.646,_EAVE,'wood')
            _b(i*w*.247,-.216,.373,w*.357,.044,.506,paint,'wood')
            _b(i*w*.24,-.16,h*.589,w*.421,.05,h*.543,'303837','glass')
            _b(i*w*.242,-.213,h*.585,.045,.049,h*.537,paint,'wood')
            rod((i*.086,-.279,.91),(i*.086,-.279,1.241),.024,'b99a5d','metal',6)
        for k in range(9):
            _b((k/8-.5)*w,-.21,h-.258,.046,.068,.51,paint,'wood')
        _b(0,-.212,h*.5,.086,.113,h,paint,'wood')
        for zz in (0,.724,h*.58,h-.511,h):
            _b(0,-.203,zz,w,.108,.085,paint,'wood')

def _globe(x,z):
    """Milk-glass globe seated in a dark cast socket on a weathered plinth."""
    with at((x,0,z)):
        brass='79654a'
        profile=((0.,.144),(.016,.144),(.024,.131),(.031,.113),
                 (.05,.109),(.057,.088),(.088,.076),(.12,.075),
                 (.126,.107),(.147,.105),(.152,.098))
        for j,((base,r),(top,b)) in enumerate(zip(profile,profile[1:])):
            rod((0,0,base),(0,0,top),r,brass if j in (1,7) else _IRON,'metal',28,b)
        ell((0,0,.269),(.148,.148,.155),'e4dfc4','glass',40)
        for j in range(4):
            a=j*pi/2+.785
            rod((.112*cos(a),.112*sin(a),.018),(.112*cos(a),.112*sin(a),.032),
                .011,'564936','metal',6)
        rod((0,0,.132),(0,0,.139),.11,'65543c','metal',28)


def _curtains(w,h,shade,seed):
    """Pleated fabric hanging from the lintel, gathered independently at each side."""
    rf=Random(seed)
    for side in (-1,1):
        top=rf.uniform(.292,.505)
        half=rf.uniform(.064,.145)
        at_tie=rf.uniform(.54,.742)
        lower=rf.uniform(.143,.266)
        gathered=rf.random()>.153
        fall=rf.uniform(.885,.971)
        phase=rf.uniform(-3.14,3.14)
        height=rf.uniform(.471,.493)
        waves=rf.choice((4,5,6,7))
        dye=rf.choice(('c8c0a9','b5b09f','c6bba4','bfb6a1') if shade else
                      ('8c8777','989381','9b907c','a8a28c'))
        def point(u,t):
            if t<at_tie:
                q=t/at_tie
                width=half+(top-half)*(1.-q*q)**1.5
            else:
                q=(t-at_tie)/(1.-at_tie)
                width=half+(lower-half)*(q*q*(3.-2.*q))**.53
            if not gathered:
                width=top*(1.-.079*t+.023*sin(4.65*t+phase))
            grain=(.028*sin(7.*u+phase)+.018*sin(14.9*u-phase))*sin(3.06*u)
            theta=2*pi*waves*(u+grain)+.481*cos(5.4*t+phase+u*4)+phase
            theta+=.097*sin(17.1*t+8.7*u)*sin(t*3.13)
            aperture=width+.005*sin(13*t+phase)
            xx=.482-aperture*(1.-u)
            yy=-.131-.0105*cos(theta)-.0021*sin(theta*2.016)-.002*cos(9*t+5*u)
            hem=.0055*sin(theta)+.0076*sin(9.7*u+phase)+.018*u
            return (side*w*xx,yy,h*(height-fall*t+hem*t**9))
        n=waves*6
        for j in range(n):
            for k in range(21):
                a,b=j/n,(j+1)/n
                p,q=k/21,(k+1)/21
                corners=(point(a,p),point(b,p),point(b,q),point(a,q))
                quad(*(corners if side<0 else corners[::-1]),dye,'fabric')
        if gathered:
            # The band lies in front of the folds and tapers into a knot at the jamb.
            for j in range(10):
                a,b=j/10,(j+1)/10
                def bound(u,s):
                    return (side*w*(.481-half*(1.-u)+.004*(2*u-1)),
                            -.15-.009*sin(u*pi),h*(height-fall*at_tie)+s*.022+.024*u)
                quad(bound(a,-1),bound(b,-1),bound(b,1),bound(a,1),'877453','fabric')


def _notice(x,y):
    """Papers pinned inside a timber case. The ink is illegible at filming distance."""
    rng=Random(round(1331*x))
    with at((x,y,0)):
        for s in (-1,1):
            _b(s*1.024,0,1.18,.126,.14,2.36,_WOOD,'wood')
            beam((s*1.024,.58,.021),(s*1.024,0,1.665),.086,.104,_WOOD,'wood')
        _b(0,0,1.52,2.355,.094,1.439,'765c44','wood')
        for i in range(11):
            _b((i-5)*.209,-.05,1.52,.205,.012,1.402,
               rng.choice(('866649','815f43','8a6e4e','775b43')),'wood')
        for s in (-1,1):
            _b(0,-.063,1.52+s*.677,2.351,.067,.071,'61452f','wood')
            _b(s*1.128,-.068,1.52,.086,.049,1.375,'715438','wood')
        # Different sheets share the pin rail. Fibres cup towards the edges
        # and a few lifted corners cast a narrow shadow onto the weatherboards.
        weights=[rng.uniform(.73,1.37) for _ in range(rng.choice((4,5)))]
        cursor=-1.017
        for i,weight in enumerate(weights):
            width=weight/sum(weights)*2.034-.033
            left=cursor+.015
            cursor+=width+.033
            top=rng.uniform(2.041,2.124)
            height=rng.uniform(.727,1.073)
            tilt=rng.uniform(-.021,.022)
            curl=rng.uniform(.009,.038)
            paper=rng.choice(('c8bc9e','d2c7af','c2b696','d7ccb1','d2c6ad'))
            pinned=x>7. and i in (0,len(weights)-1)
            def page(u,v,depth=0.):
                wav=.0026*sin(13*u+.33*sin(7*v+i))+.0017*cos(19*v+3*u)
                y=-.066-wav-curl*v**8*(.17+u**6)-.008*v*v*(1-u)**6
                if pinned:
                    y=-.071-.0011*sin(7*u+v)-.0012*v
                return (left+u*width+tilt*v*height,y-depth,top-v*height+tilt*width*u+.004*sin(u*12+i)*v**9)
            for j in range(12):
                for k in range(18):
                    u,v=j/12,k/18
                    quad(page(u,v),page(u,v+1/18),page(u+1/12,v+1/18),page(u+1/12,v),paper,'fabric')
            for u in (.067,.931):
                p=page(u,.034)
                rod((p[0],-.048,p[2]),(p[0],p[1]-.004,p[2]),.0075,'574232','metal',10)
            def mark(u,v,w,h,c,offset=.0017):
                quad(page(u,v,offset),page(u,v+h,offset),page(u+w,v+h,offset),
                     page(u+w,v,offset),c,'plain')
            # Fragmentary ink strokes only. No invented heading, date or decree.
            cols=max(4,round(width*rng.uniform(13.,19.)))
            for j in range(cols):
                size=width*.65/cols
                du=size/width
                dv=size/height
                u=.873-j*.796/cols
                rows=max(3,int(rng.uniform(.53,.79)/dv/1.18))
                leading=rng.uniform(.081,.118)
                if j==0:
                    rows=max(4,int(rows*.591))
                    dv*=1.21
                    du*=1.174
                for row in range(rows):
                    v=leading+row*dv*1.179
                    if rng.random()<.067 or v+dv>.876:continue
                    for _ in range(rng.randrange(3,7)):
                        a,b=rng.uniform(.08,.76),rng.uniform(.09,.77)
                        if rng.random()<.53:
                            da,db=rng.uniform(.09,.235),rng.uniform(.31,.82)
                        else:
                            da,db=rng.uniform(.34,.8),rng.uniform(.12,.234)
                        ink=rng.choice(('453e31','514736','685b47','6d6455'))
                        mark(u+du*min(a,1-da),v+dv*min(b,1-db),du*da,dv*db,ink)
            if rng.random()<.78:
                u,v=rng.uniform(.091,.23),rng.uniform(.891,.909)
                a,b=.044/width,.044/height
                for r in (0.,.842):
                    mark(u+r*a,v,.158*a,b,'985840')
                    mark(u,v+r*b,a,.158*b,'995038')
                for _ in range(8):
                    mark(u+a*rng.uniform(.2,.65),v+b*rng.uniform(.27,.58),a*.119,b*.273,'a55d44')
        for s in (-1,1):
            quad((-1.352,s*.349,2.286),(1.352,s*.349,2.286),(1.352,0,2.42),(-1.352,0,2.42),_TILE,'roof')
            _b(0,s*.344,2.26,2.691,.07,.08,_EAVE,'wood')
        rod((-1.39,0,2.41),(1.39,0,2.41),.063,_TILE,'roof',16)


def _fern(x,y,size,rng):
    """Potted foliage in the forecourt, with folded, radiating leaf blades."""
    with at((x,y,0)):
        h=.4*size
        c=rng.choice(('92513d','9f6948','75613f','845740'))
        rod((0,0,.02),(0,0,h),.185*size,c,'concrete',14,.275*size)
        rod((0,0,h-.043),(0,0,h+.023),.3*size,c,'concrete',14)
        rod((0,0,h+.023),(0,0,h+.029),.263*size,'493626','soil',12)
        for j in range(23):
            a=2.4*j+rng.uniform(-.35,.35)
            s=sin(a)
            t=cos(a)
            l=size*rng.uniform(.154,.64)
            rise=size*rng.uniform(.277,.666)
            droop=rng.uniform(.183,.375)*size+l*.62
            c=rng.choice(('526335','525b2b','69763b','405939','69743e'))
            def v(u,k):
                width=.064*size*sin(pi*u)*k
                return (l*t*u-width*s,l*s*u+width*t,h+rise*u+droop*(.35*u-u*u)+abs(width)*.44)
            for k in (-1,1):
                tri(v(0,0),v(.35,0),v(.35,k),c,'leaf')
                quad(v(.35,0),v(.69,0),v(.69,k),v(.35,k),c,'leaf')
                tri(v(.69,0),v(1,0),v(.69,k),c,'leaf')

def _beds():
    from trees import pinna,shift,blend
    detail=Random(1713)
    rng=Random(1931)
    for side in (-1,1):
        with at((side*8.599,-.766,0)):
            _b(0,0,.059,9.75,1.485,.114,'6e5942','soil')
            for n in range(17):
                _b((n-8)*.568,-.75,.099,.553,.144,.199,'948575','concrete')
            for i in range(11):
                x=(i-5)*.823
                for j in range(3):
                    xx=x+rng.uniform(-.35,.35)
                    yy=rng.uniform(-.354,.354)
                    h=rng.uniform(.357,.94)
                    c=rng.choice(('506036','5f672d','586b34','405734'))
                    crown=shift((xx,yy,h),detail.random()*6.28,detail.uniform(.02,.108),0.)
                    base=(xx,yy,.103)
                    rod(base,crown,.022,'615039','wood',7,.009)
                    for k in range(16):
                        a=k*2.4
                        d=rng.uniform(.097,.44)
                        z=rng.uniform(-.044,.224)
                        fork=blend(base,crown,detail.uniform(.49,.97))
                        tip=shift(fork,a,.54*d,z*.71)
                        rod(fork,tip,.006,'504626','wood',5,.003)
                        for t in (-1,0,1):
                            hue=detail.choice((c,'56652d','495b32','657333'))
                            pinna(tip,a+t*1.47,.41*d+.073,detail.uniform(-.042,.095),
                                  detail.uniform(.039,.082),.54,hue,detail)
        _fern(side*2.887,-.987,1.255,rng)

def _gate(office):
    """The city had a brick screen wall, the prefecture stone piers and railings."""
    y=-4.201
    with at((0,y,0)):
        x0=2.098 if office else 1.766
        for s in (-1,1):
            if office:
                x=s*x0
                _b(x,0,1.192,.591,.651,2.384,_SILL,'stone')
                for z in (.492,1.028,1.54,2.048):
                    _b(x,0,z,.604,.659,.017,'83755f','stone')
                for z,h in ((.236,.465),(2.403,.242)):
                    _b(x,0,z,.707,.716,h,_WHITE,'stone')
                    for j in range(9):
                        _b(x+(j-4)*.072,-.36,z,.024,.045,h,'847864','stone')
                _b(x,0,2.532,.767,.762,.066,_WHITE,'stone')
                _globe(x,2.565)
                length=20-x0-.287
                mid=s*(20-length/2)
                for z,d,h,c,m in ((.181,.41,.35,_STONE,'stone'),(1.064,.342,1.424,'8c5641','brick'),(1.81,.423,.129,_STONE,'stone'),(1.947,.378,.151,_BRICK,'brick'),(2.041,.478,.082,_SILL,'stone')):
                    _b(mid,0,z,length,d,h,c,m)
                for j in range(1,5):
                    _b(x+s*(.256+j*length/4),0,1.034,.396,.45,2.066,'97604a','brick')
                if s==1:
                    _b(x,-.365,1.303,.376,.07,1.526,'926d48','wood')
                    sign((x,-.411,1.303),.341,1.475,'高雄市役所','352b23','cfa96c',True)
            else:
                for px in (s*x0,s*(x0+1.838)):
                    for z,w,h,c in ((.158,.799,.316,_STONE),(.439,.649,.269,_SILL),(1.161,.588,1.192,_SILL),(1.795,.661,.118,_WALL),(1.912,.793,.127,_WHITE),(2,.628,.061,_STONE)):
                        _b(px,0,z,w,w,h,c,'concrete')
                    if abs(px)==x0:
                        _globe(px,2.031)
                mid=s*(x0+.931)
                _b(mid,-.016,.558,1.289,.112,1.084,'c9bfa7','wood')
                # NCPI state hall: panelled gates with a double row of lights.
                for j in range(8):
                    xx=mid+(j-3.5)*.167
                    _b(xx,-.064,1.306,.036,.09,.471,'e1d7ba','wood')
                for j in (-1,0,1):
                    _b(mid+j*.585,-.084,.613,.071,.062,.945,_WHITE,'wood')
                for z in (.134,1.089,1.29,1.493):
                    _b(mid,-.062,z,1.261,.094,.061,_WHITE,'wood')
                _b(s*11.85,0,.219,16.195,.286,.438,_STONE,'stone')
                for z in (.894,1.132):
                    _b(s*11.85,0,z,16.18,.041,.041,_IRON,'metal')
                for j in range(7):
                    _b(s*(5.92+j*2.337),0,.658,.286,.277,1.317,_SILL,'stone')
                if s==1:
                    _b(x0,-.317,1.078,.446,.065,1.41,_WHITE,'stone')
                    sign((x0,-.358,1.078),.345,1.28,'高雄州廳','413a30','c9bda1',True)
    _notice(6.69 if office else 7.89,y-.368)
    _b(0,-1.793,.014,3.551 if office else 2.916,5.809,.064,'b9a98b','sand')

def _veranda():
    """State hall entrance as seen between palms in the government photo."""
    _b(0,1.071,.248,7.2,2.66,.495,_STONE,'stone')
    _b(0,1.046,4.379,7.34,2.755,.316,_WHITE,'stone')
    for side in (-1,1):
        x=side*2.681
        _b(x,.905,2.283,1.422,2.294,3.943,_WALL)
        _b(x,-.172,2.352,1.352,.168,3.899,_SILL,'stone')
        for dz in (.668,1.27,2.95,3.142,4.152):
            _b(x,-.256,dz,1.445,.165,.107,_WHITE,'stone')
        _b(x,-.195,6.534,1.395,.415,4.286,_WALL)
        rod((side*1.942,-.081,4.468),(side*1.942,-.081,8.185),.215,_SILL,'concrete',18,.174)
        for z,h,r in ((4.584,.285,.28),(4.807,.16,.246),(8.176,.112,.239),(8.287,.109,.259)):
            rod((side*1.942,-.081,z),(side*1.942,-.081,z+h),r,_WHITE,'stone',12)
    _arch(0,-.214,3.11,2.024,.793,.629,.21,_SILL,_WALL,'plaster')
    _b(0,.805,4.138,4.262,2.008,.396,_SILL,'stone')
    for i in range(13):
        x=(i-6)*.272
        rod((x,-.142,4.592),(x,-.142,4.814),.104,_WHITE,'stone',8,.062)
        rod((x,-.142,4.791),(x,-.142,4.974),.062,_WHITE,'stone',8,.116)
        rod((x,-.142,4.974),(x,-.142,5.078),.116,_WHITE,'stone',8,.067)
    _b(0,-.142,5.131,3.732,.343,.131,_WHITE,'stone')
    _b(0,-.142,4.58,3.68,.332,.142,_SILL,'stone')
    # Recessed panels in the attic parapet.
    _b(0,.816,8.465,6.814,2.856,.346,_WALL)
    _b(0,.795,8.728,7.074,2.996,.191,_WHITE,'stone')
    _b(0,-.075,9.453,6.65,.31,1.295,_SILL)
    for side in (-1,1):
        for j in range(3):
            _b(side*(1.834+j*.501),-.246,9.492,.379,.062,.801 if j==1 else .579,'a69b82','stone')
    # The photograph shows a recessed rectangular field edged by two
    # slim vertical recesses, without full-height bars or legible lettering.
    _b(0,-.24,9.48,2.33,.071,.824,'938671','stone')
    for side in (-1,1):
        _b(side*1.397,-.246,9.48,.184,.062,.824,'90846f','stone')
        _b(side*1.168,-.29,9.48,.072,.071,.917,_WHITE,'stone')
        _b(0,-.29,9.48+side*.422,2.403,.071,.073,_WHITE,'stone')
    _b(0,-.078,10.134,6.723,.397,.081,_WHITE,'stone')

def hall():
    """山下町打狗公館 serving as 高雄州廳 in 1930."""
    rng=Random(1920)
    _b(0,9.225,.261,24.546,14.243,.522,_STONE,'stone')
    _b(0,9.225,4.531,24.19,14.015,8.06,_WALL)
    for zz,ext,h,c in ((.632,.37,.238,_SILL),(1.348,.23,.148,_WHITE),(4.209,.42,.214,_WHITE),(4.47,.31,.219,_SILL),(8.255,.314,.237,_SILL),(8.458,.547,.161,_WHITE)):
        _b(0,9.221,zz,24.19+ext,14.021+ext,h,c,'stone')
    _hip(0,9.168,8.617,25.374,15.228,3.335,'565754')
    for x,y,angle,n,step in ((0,2.225,0,9,2.634),(0,16.225,pi,9,2.634),(-12.09,9.225,-pi/2,5,2.647),(12.09,9.225,pi/2,5,2.647)):
        with at((x,y,0),angle):
            for i in range(n):
                xx=(i-n//2)*step
                if angle==0 and abs(xx)<3.4:
                    continue
                _window(xx,0,2.619,1.54,2.187,_WOOD,rng,3)
                _window(xx,0,6.444,1.606,2.438,_WOOD,rng,3)
                _b(xx,0,1.001,1.65,.108,.361,'b4a58c')
            for j in range(n+1):
                xx=(j-n/2)*step
                _b(xx,-.061,4.424,.347,.217,7.579,_SILL)
                for z in (.803,3.802,4.831,8.029):
                    _b(xx,-.138,z,.474,.233,.244,_WHITE,'stone')
    _door(2.176,2.526,.491,3.097,_WOOD)
    _door(2.176,2.314,4.539,3.125,_WOOD)
    for i in range(3):
        tread=.1865+i*.151
        _b(0,-.367-(2-i)*.308,(tread-.033)/2,4.766,.344,tread+.033,_SILL,'stone')
    _veranda()
    _beds()
    _gate(False)

def office():
    """湊町 first 高雄市役所, a converted steamship company residence."""
    rng=Random(1924)
    # Single-storey timber wings with a narrow lap on each weatherboard.
    _b(0,6.904,.262,29.647,11.65,.525,_STONE,'stone')
    _b(0,6.91,2.249,29.335,11.357,3.495,'70523e','wood')
    for i in range(19):
        _b(0,6.91,.632+i*.179,29.38+(i%2)*.023,11.474+(i%2)*.021,.169,'85664b' if i%3 else '846147','wood')
    _hip(0,6.861,4.176,30.66,12.592,2.145)
    for x,y,angle,n,step in ((0,1.145,0,13,2.202),(0,12.671,pi,13,2.202),(-14.7,6.91,-pi/2,5,2.159),(14.7,6.91,pi/2,5,2.159)):
        with at((x,y,0),angle):
            for i in range(n):
                xx=(i-n//2)*step
                if n==13 and abs(xx)<3.394:
                    continue
                _window(xx,0,2.384,1.412,1.985,'cabc9e',rng,3)
            for i in range(n+1):
                _b((i-n*.5)*step,-.057,2.256,.127,.211,3.451,_EAVE,'wood')
    # The printed photographs show a rough, dark, rendered brick centre block.
    # Keep the doorway open to the actual front room, in shadow under
    # the canopy. The threshold meets the top riser rather than masking it.
    _b(0,6.449,.219,5.623,13.149,.438,_STONE,'stone')
    for s in (-1,1):
        _b(s*1.815,6.449,.511,1.993,13.149,.146,_STONE,'stone')
        _b(s*1.815,6.44,1.639,1.727,12.874,2.195,'827769','plaster')
    _b(0,6.44,5.384,5.357,12.874,5.305,'827769','plaster')
    with at((0,6.462,7.883),pi/2):
        _hip(0,0,0,13.233,5.555,1.729)
    for y,ang in ((0,0),(12.859,pi)):
        with at((0,y,0),ang):
            _b(0,.185,7.927,5.457,.466,.538,'968a78','plaster')
            for z in (5.045,7.985,8.193):
                _b(0,-.03,z,5.554,.272,.107,_SILL,'stone')
            for j in (-1,0,1):
                _window(j*1.385,0,6.432,.981,2.408,'bcae92',rng,2,True)
            for side in (-1,1):
                _b(side*2.636,-.013,4.298,.142,.191,7.42,_SILL,'stone')
    # NCPI first city office: a dark open entrance below a glazed transom.
    # Timber vestibule, shallow inner screen and stacked open leaves. The
    # survey does not give the internal layout beyond this first threshold.
    _b(0,.456,.453,1.887,1.148,.032,'766048','wood')
    _b(0,.928,1.604,1.913,.081,2.296,'332b24','wood')
    _b(0,.89,1.979,1.774,.027,1.159,'283132','glass')
    for j in range(-4,5):
        _b(j*.219,.848,1.983,.043 if j%4==0 else .021,.054,1.258,'553c2c','wood')
    for zz in (.535,1.31,1.827,2.228,2.589):
        _b(0,.829,zz,1.774,.082,.077 if zz<1.6 else .024,'614732','wood')
    for j in range(-3,4):
        _b(j*.232,.87,.929,.206,.037,.651,'423327','wood')
    for s in (-1,1):
        for j in range(4):
            _b(s*.917,.149+.199*j,1.591,.065,.194,2.226,'634937','wood')
        _b(s*.877,.405,1.604,.037,.848,2.251,'4f3729','wood')
        for z in (.521,1.274,1.944,2.609):
            _b(s*.848,.411,z,.035,.848,.076,'82644a','wood')
        for z in (.778,2.317):
            rod((s*.887,-.052,z-.064),(s*.887,-.052,z+.064),.016,'8d7146','metal',12)
        _b(s*.849,.064,1.462,.026,.069,.211,'836b46','metal')
        rod((s*.805,.066,1.395),(s*.805,.066,1.524),.011,'a08149','metal',12)
        for z in (1.394,1.524):
            rod((s*.809,.066,z),(s*.852,.066,z),.009,'886d3e','metal',10)
        _b(s*.821,-.05,1.601,.11,.073,2.233,'644934','wood')
        _b(s*.814,-.092,1.601,.06,.019,2.231,'7a5e42','wood')
    _b(0,.437,2.684,1.811,1.037,.092,'513a2a','wood')
    for s in (-1,1):
        _b(s*1.012,-.147,1.842,.123,.289,2.79,'735941','wood')
        _b(s*.944,-.131,1.59,.043,.213,2.283,'4d3c2d','wood')
    _b(0,-.135,.443,1.916,.293,.041,_SILL,'stone')
    _b(0,-.123,2.975,1.94,.033,.459,'403d36','glass')
    for j in range(-4,5):
        _b(j*.225,-.163,2.975,.052 if j==0 else .027,.074,.472,_WOOD,'wood')
    for z in (2.739,2.974,3.212):
        _b(0,-.173,z,1.955,.081,.029 if z==2.974 else .068,_WOOD,'wood')
    for i in range(3):
        _b(0,-.234-(2-i)*.32,.105+i*.14,2.18,.395,.154,_SILL,'stone')
    # Shallow gabled timber hood braced directly back to the wall.
    for s in (-1,1):
        quad((0,-1.52,4.002),(s*1.736,-1.52,3.259),(s*1.736,.04,3.259),(0,.04,4.002),_TILE,'roof')
        beam((0,-1.518,3.97),(s*1.781,-1.518,3.214),.137,.152,_WHITE,'wood')
        beam((s*1.173,-.162,2.687),(s*1.173,-1.401,3.477),.108,.095,_WOOD,'wood')
        _b(s*1.173,-.772,3.43,.113,1.434,.116,_WOOD,'wood')
    tri((-1.641,-1.432,3.264),(1.641,-1.432,3.264),(0,-1.432,3.951),'87684a','wood')
    _b(0,-1.482,3.619,.065,.067,.669,_SILL,'wood')
    _b(0,-1.438,3.26,3.353,.086,.096,_EAVE,'wood')
    rod((0,-1.582,4.003),(0,.02,4.003),.076,_TILE,'roof',8)
    for s,title in ((-1,'高雄方面委員會事務所'),(1,'帝國在鄉軍人會高雄分會')):
        _b(s*1.364,-.136,1.999,.267,.109,1.983,'866445','wood')
        sign((s*1.364,-.199,1.999),.236,1.926,title,'392f22','bc9d71',True)
    _gate(True)
    for x in (-2.743,-2.11,2.19):
        _fern(x,-.78,1.16 if x< -2.5 else .86,rng)
