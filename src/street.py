"""Street furniture for the Takao scene. Metres, positive X is vehicle front."""
from geo import at, box, ell, beam, rod, quad, poly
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

def bike(seed=0):
    """1.82 x .56 m roadster with rear stand, brake links and parcel carrier."""
    paint=['25312d','252526','38372c','322925'][seed%4]
    axle=.543
    h=.355
    for s in [-1,1]:
        x=s*axle
        _ring(x,0,h,.334,.021,.022,_RUBBER,'plain',32,6)
        _ring(x,0,h,.307,.011,.015,'8c8a7f',_M,32,4)
        _spokes(x,0,h,.302,24,.0028,.016,.024,'9d978a')
        rod((x,-.065,h),(x,.065,h),.021,_IRON,_M,8)
        for t in (-1,1):
            rod((x,t*.025,h),(x,t*.032,h),.035,_NICKEL,_M)
        # Enamel mudguards
        start,end=((.91,3.34) if s<0 else (.56,2.53))
        _ring(x,0,h,.38,.006,.033,paint,_M,15,4,start,end)
        z1=.55 if s==1 else .33
        x1=x+sqrt(.377**2-(z1-h)**2)*s
        for t in (-1,1): rod((x,t*.045,h),(x1,t*.028,z1),.004,_IRON,_M,4)
    bb=(-.102,0,.291)
    seat=(-.231,0,.813)
    stem=(.342,0,.869)
    neck=(.402,0,.704)
    for a,b,r in [(bb,seat,.018),(bb,neck,.018),(seat,stem,.016),(neck,stem,.024)]:
        rod(a,b,r,paint,_M)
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
    for y in (-.057,.057): rod((-.28,y,.84),(-.30,y,.908),.021,_IRON,_M)
    ell((-.27,0,.91),(.119,.096,.034),'694534',_F,10)
    ell((-.169,0,.909),(.092,.037,.025),'644330',_F,8)
    _path([stem,(.304,0,1.012),(.425,0,1.035)],.015,_NICKEL)
    for s in (-1,1):
        pts=[(.425,0,1.035),(.431,.145*s,1.04),(.391,.22*s,1.078),(.302,.242*s,1.084)]
        _path(pts,.012,_NICKEL)
        rod(pts[-1],(.182,.267*s,1.085),.016,'3c3027',_W)
        _path([(.341,0,.919),(.39,s*.16,1.019),(.22,.235*s,1.034)],.005,_NICKEL)
        _path([(.339,s*.022,.934),(.405,s*.041,.759),(.461,s*.042,.68)],.004,_NICKEL)
    rod((.345,0,.88),(.504,0,.872),.008,_IRON,_M,6)
    rod((.48,0,.877),(.59,0,.877),.044,paint,_M,10,.066)
    rod((.59,0,.877),(.599,0,.877),.056,'f2e5bd','glass',10)
    # Chain, crankset, pedals
    _ring(bb[0],-.056,bb[2],.104,.009,.009,paint,_M,18,4)
    _spokes(bb[0],-.056,bb[2],.102,5,.006,.0,.0,_IRON)
    for s in (-1,1):
        rod((-axle,-.056,h+s*.039),(bb[0],-.056,bb[2]+s*.104),.006,_DARK,_M,5)
        rod((bb[0],s*.071,bb[2]),(bb[0]-.091*s,s*.077,bb[2]+.142*s),.009,_NICKEL,_M,5)
        box((bb[0]-.091*s,s*.129,bb[2]+.142*s),(.065,.111,.026),_IRON,_M)
    rod((bb[0],-.085,bb[2]),(bb[0],.085,bb[2]),.025,_IRON,_M)

def pole(seed=0):
    """Crossarms from the Yamashita-cho street postcard, with projecting lamp."""
    c=['6e5138','66503d','74573b'][seed%3]
    rod((0,0,-.025),(0,0,9.265),.145,c,_W,10,.094)
    rod((0,0,0),(0,0,.31),.149,'474034',_W,10,.144)
    rod((0,0,9.245),(0,0,9.30),.108,_IRON,_M,10,.105)
    for z in [.37,3.60,4.39,5.06]:
        rr=.152-.0057*z
        rod((0,0,z),(0,0,z+.036),rr,_IRON,_M,9)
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
