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
        _b(0,-.109,0,w,.026,h,grey,'glass')
        for i in range(n+1):
            _b(w*(i/n-.5),-.159,0,.067 if i in (0,n) else .039,.082,h+.084,paint,'wood')
        for i in range(7):
            _b(0,-.164,h*(i/6-.5),w,.08,.059 if i%3==0 else .024,paint,'wood')
        for s in (-1,1):
            _b(0,-.121,s*(h*.5+.084),w+.34,.28,.145,_WHITE,'stone')
        if shade or (n==3 and paint==_WOOD and rng.random()<.48):
            # Slightly different tied curtains in each room, behind the timber sash.
            for side in (-1,1):
                spread=rng.uniform(.31,.46)
                tie=rng.uniform(.07,.142)
                leg=rng.uniform(.124,.239)
                shade_colors=('bfb49c','afa893','c6bea6','b5ac91') if shade else ('9c9989','9e9983','a8a28c','8b8775')
                def point(k,j):
                    height=(.48,.379,.206,-.117,-.201,-.454)[k]
                    width=(spread,spread*.96,spread*.79,tie,tie*.97,leg)[k]
                    xx=.481-width*(1-j/9)
                    return side*w*xx,-.138-.009*(j%2),h*height
                for j in range(9):
                    for k in range(5):
                        quad(point(k,j),point(k,j+1),point(k+1,j+1),point(k+1,j),shade_colors[(j+1)%4],'fabric')
                _b(side*w*(.481-tie*.5),-.15,-.153*h,w*tie,.012,.051,'826546','fabric')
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

def _notice(x,y):
    """Timber noticeboard with shallow eaves, pinned papers and printed rules."""
    with at((x,y,0)):
        for s in (-1,1):
            _b(s*1.024,0,1.18,.126,.14,2.36,_WOOD,'wood')
            beam((s*1.024,.58,.021),(s*1.024,0,1.665),.086,.104,_WOOD,'wood')
        _b(0,0,1.52,2.355,.094,1.439,'765c44','wood')
        for i in range(5):
            x=(i-2)*.439
            h=1.068-(i%3)*.136
            _b(x,-.05,2.107-h*.5,.406,.03,h,'d5c9a8','fabric')
            for j in range(6):
                k=(j-2.5)*.05
                for n in range(4):
                    line=h*.771-.087*((j+i)%3)
                    _b(x+k,-.074,2.017-(n+.5)*line/4,.014,.012,line/4-.022,'9d8e70','plain')
            _b(x+.103,-.08,2.158-h,.054,.014,.051,'a4523e','plain')
        for s in (-1,1):
            quad((-1.352,s*.349,2.286),(1.352,s*.349,2.286),(1.352,0,2.42),(-1.352,0,2.42),_TILE,'roof')
            _b(0,s*.344,2.26,2.691,.07,.08,_EAVE,'wood')
        rod((-1.39,0,2.41),(1.39,0,2.41),.063,_TILE,'roof',7)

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
                    rod((xx,yy,.109),(xx,yy,h),.042,'615039','wood',5,.013)
                    for k in range(16):
                        a=k*2.4
                        d=rng.uniform(.097,.44)
                        tip=(xx+d*cos(a),yy+d*sin(a),h+rng.uniform(-.044,.224))
                        mid=(xx+d*.55*cos(a),yy+d*.55*sin(a),h+.095)
                        for side2 in (-1,1):
                            b=(mid[0]-.112*sin(a)*side2,mid[1]+.112*cos(a)*side2,mid[2]-.032)
                            quad((xx,yy,h-.025),b,tip,mid,c,'leaf')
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
                _b(x,0,2.646,.169,.172,.21,_IRON,'metal')
                ell((x,0,2.835),(.146,.146,.151),'ede3c3','glass',12)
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
                        _b(px,0,2.147,.172,.173,.251,_IRON,'metal')
                        ell((px,0,2.37),(.149,.149,.153),'eee8ce','glass',12)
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
        _b(0,-.367-(2-i)*.308,.106+i*.151,4.766,.344,.161,_SILL,'stone')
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
    _b(0,6.449,.292,5.623,13.149,.588,_STONE,'stone')
    _b(0,6.44,4.289,5.357,12.874,7.495,'827769','plaster')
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
    # Only the forepart is reconstructed. The dark recess masks the shell.
    _b(0,-.028,1.842,2.14,.046,2.79,'211f1d','dark')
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
