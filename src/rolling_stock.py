"""Unmarked freight running gear and the iron-tyred quay barrows.

Wheelbase, springs, journal covers, shoes and unmarked central knuckles
are modelling inferences. The photograph doesn't identify wagon classes.
"""
from math import sin,cos,pi,tau
from random import Random

from geo import at, beam, box, quad, rod, tri

M='metal'
W='wood'
RUST='59493a'
IRON='413a34'
DARK='35302b'
OIL='272622'
RIM='817263'
CENTRE=.4035
HALF_GAUGE=.5335
DRAW_HEIGHT=.809


def _turn(x,y,z,profile,count,material,colour):
    """Revolve an axial section around Y, preserving its bevelled edges."""
    circles=[(cos(tau*j/count),sin(tau*j/count)) for j in range(count)]
    def ring(d,r):
        return [(x+r*c,y+d,z+r*s) for c,s in circles]
    clockwise=sum(d*v-u*r for (d,r),(u,v) in zip(profile,(*profile[1:],profile[0])))<0
    a=ring(*profile[-1])
    for j,row in enumerate(profile):
        b=ring(*row)
        for k in range(count):
            tint=colour(j,k) if callable(colour) else colour
            if clockwise:quad(a[k],a[k-1],b[k-1],b[k],tint,material)
            else:quad(a[k-1],a[k],b[k],b[k-1],tint,material)
        a=b


def _journal(x,side,van):
    """Arched leaves on the axle box, oiling lid and strap hangers."""
    y=side*(.926 if van else .821)
    with at((x,y,0),pi if side==1 else 0):
        # The oiling cover faces out along local -Y.
        shell='534538' if van else '564a41'
        box((0,0,.403),(.341,.181,.244),DARK,M)
        box((0,-.096,.408),(.311,.066,.228),shell,M)
        rod((0,-.128,.411),(0,-.147,.411),.102,IRON,M,20,.098)
        rod((0,-.146,.411),(0,-.151,.411),.082,'685744',M,20)
        rod((0,-.152,.411),(0,-.156,.411),.075,'544434',M,20)
        for dx in (-.127,.127):
            for dz in (-.078,.078):
                rod((dx,-.118,.412+dz),(dx,-.143,.412+dz),.019,'806957',M,6)
            box((dx,-.131,.489),(.034,.049,.052),IRON,M)
        rod((-.111,-.159,.512),(.111,-.159,.512),.019,RUST,M,10)
        box((0,-.158,.323),(.112,.076,.023),RUST,M)
        for sign in (-1,1):
            # Guides, keep plate and retaining bolts.
            box((sign*.207,-.021,.461),(.071,.102,.413),IRON,M)
            box((sign*.207,-.069,.458),(.102,.028,.427),RUST,M)
            box((sign*.206,-.021,.68),(.126,.111,.141),IRON,M)
            for z in (.278,.648):
                rod((sign*.207,-.081,z),(sign*.207,-.104,z),.022,'705943',M,6)
        box((0,-.021,.261),(.499,.128,.047),DARK,M)
        # Outer leaves return partway towards the middle. Full-length
        # leaves have bushed eyes and are hung from the solebar.
        for k in range(6):
            reach=.629-max(0,k-1)*.098
            def point(j):
                a=reach*j/6
                return (a,0,.626-.016*k+.174*a*a)
            for j in range(-6,6):
                beam(point(j),point(j+1),.117,.0136,('514338','47392e','594b3f')[k%3],M)
        box((0,0,.531),(.291,.174,.037),IRON,M)
        for dx in (-.11,.11):
            box((dx,0,.591),(.033,.163,.134),DARK,M)
            rod((dx,-.046,.636),(dx,-.046,.671),.022,RUST,M,6)
        for sign in (-1,1):
            for i in (-1,1):
                beam((sign*.614,.084*i,.68),(sign*.704,.084*i,.737),.044,.053,IRON,M)
            rod((sign*.629,-.116,.694),(sign*.629,.101,.694),.045,RUST,M,12)
            rod((sign*.629,-.137,.694),(sign*.629,-.111,.694),.026,'896e50',M,6)


def _wheel(x,side,van,spin):
    # The rolling circle meets the 23.5 mm rail head at both axles.
    # Only the inner flange projects lower and it clears the rail web.
    y=side*HALF_GAUGE
    profile=((-.069,.326),(-.069,.389),(-.066,.394),(-.052,.394),(-.047,.383),
             (-.039,.380),(.038,.380),(.056,.376),(.058,.347),(.051,.331),(.033,.323))
    tones=('4e4036','65574a','7c6d5b','877259','635449','766858','908573','716455','514639','604c3d','4f4137')
    _turn(x,y,CENTRE,[(side*d,r) for d,r in profile],48,M,lambda j,k:tones[j])
    rod((x,y-.096,CENTRE),(x,y+.096,CENTRE),.133,IRON,M,24,.125)
    rod((x,y+.082*side,CENTRE),(x,y+.129*side,CENTRE),.111,'675244',M,20,.102)
    for k in range(9 if van else 8):
        a=tau*k/(9 if van else 8)+spin
        def point(r):
            return (x+r*cos(a),y,CENTRE+r*sin(a))
        beam(point(.096),point(.338),.052,.049,'574738' if van else '584a3c',M)
        rod(point(.111),point(.181),.044,IRON,M,8,.029)
    # Hanger and a shoe following the tread, with a gap at rest.
    for sign in (-1,1):
        def shoe(t):
            return (x+.417*sign*cos(t),y+.016*side,CENTRE+.417*sin(t))
        for j in range(-3,3):
            beam(shoe(j*.128),shoe((j+1)*.128),.087,.047,DARK,M)
        pivot=shoe(.02)
        hang=(x+sign*.51,y+.037*side,.772)
        beam(hang,pivot,.069,.059,IRON,M)
        rod((pivot[0],y-.084,pivot[2]),(pivot[0],y+.084,pivot[2]),.037,RUST,M,10)
    _journal(x,side,van)


def axle(x,van):
    rod((x,-.959,CENTRE),(x,.959,CENTRE),.077,IRON,M,16)
    phase=.292 if van and x<0 else .107
    for side in (-1,1):
        _wheel(x,side,van,phase+x*.389+side*.102)


def _cheek(points,bottom,top,colour,worn=False):
    """A shallow bevel along the irregular perimeter of a casting."""
    if worn:
        # Round the corner in plan and in profile. Keep the opening
        # between the thrown knuckle and the guard completely clear.
        corners=[]
        for i,p in enumerate(points):
            a,b=points[i-1],points[(i+1)%len(points)]
            for u,v in ((.266,0.),(.089,.084),(0.,.266)):
                corners.append(tuple(c+u*(m-c)+v*(n-c) for c,m,n in zip(p,a,b)))
        points=corners
    n=len(points)
    mid=(sum(x for x,y in points)/n,sum(y for x,y in points)/n)
    rings=[]
    if worn:
        cross=((bottom,.201),(bottom+.003,.134),(bottom+.009,.072),(bottom+.022,.012),
               (bottom+.039,0.),(top-.039,0.),(top-.022,.012),(top-.009,.072),
               (top-.003,.134),(top,.201))
    else:
        cross=((bottom,.077),(bottom+.021,0),(top-.021,0),(top,.077))
    for z,t in cross:
        rings.append([(x+t*(mid[0]-x),y+t*(mid[1]-y),z) for x,y in points])
    for k,(row,prev) in enumerate(zip(rings[1:],rings)):
        for j in range(n):
            tint=colour
            if worn and k in (1,7):
                tint='948a78' if j%7 else '756857'
            if worn and k==4 and row[j][0]>4.02:tint='655d55'
            quad(prev[j-1],prev[j],row[j],row[j-1],tint,M)
    for j in range(n):
        tri((*mid,bottom),rings[0][j],rings[0][j-1],colour,M)
        tri((*mid,top),rings[-1][j-1],rings[-1][j],colour,M)


def coupler(sign,van,half):
    """Matched centre knuckles between cars. The outer two are released."""
    with at((0,0,DRAW_HEIGHT),pi if sign<0 else 0):
        engaged=van==(sign>0)
        box((3.652,0,0),(.138,.343,.278),IRON,M)
        box((3.705,0,0),(.132,.219,.203),DARK,M)
        # Opposing faces share an S-profile at the midway section.
        pts=[(3.696,-.088),(3.761,-.113),(3.826,-.171),(3.889,-.181),
             (3.984,-.154),(4.013,-.112),(4.016,-.077),(3.989,-.044),
             (3.946,0.),(3.902,.044),(3.875,.077),(3.878,.112),
             (3.907,.154),(3.847,.163),(3.778,.14),(3.722,.106),(3.696,.09)]
        if engaged:
            _cheek(pts,-.119,.112,'524439')
        else:
            # Two cheeks straddle the pivot, with daylight through the
            # throat between the opened knuckle and the fixed guard arm.
            core=((3.677,-.085),(3.733,-.119),(3.823,-.162),(3.857,-.092),
                  (3.829,.028),(3.846,.138),(3.763,.141),(3.681,.088))
            _cheek(core,-.103,.102,'4a3d33')
            guard=((3.79,.057),(3.907,.061),(3.951,.09),(4.008,.172),
                   (3.968,.201),(3.911,.189),(3.843,.15),(3.8,.14))
            _cheek(guard,-.083,.067,'4e4941',True)
            plate=((3.746,-.097),(3.814,-.172),(3.893,-.183),(3.939,-.121),
                   (3.925,-.052),(3.848,-.006),(3.784,-.011))
            for z in (-.127,.064):
                _cheek(plate,z,z+.055,'564537')
            # With the knuckle thrown, the pivot and the narrow waist
            # of the casting can be seen between the horns. The striking
            # face is worn bright, except in the recessed centre.
            _cheek(((3.808,-.118),(3.829,-.166),(3.875,-.193),(3.929,-.162),
                    (3.953,-.112),(3.889,-.037),(3.832,-.063)),
                   -.058,.061,'4e4033')
            root=((3.866,-.16),(3.913,-.197),(3.99,-.193),(4.025,-.151),
                  (3.997,-.1),(3.929,-.116),(3.885,-.122))
            _cheek(root,-.044,.044,'4b3d31')
            nose=((3.97,-.157),(4.009,-.178),(4.058,-.166),(4.098,-.133),
                  (4.105,-.094),(4.079,-.066),(4.031,-.063),(3.983,-.09))
            _cheek(nose,-.074,.077,'4a433c',True)
            for face in (-1,1):
                z=.047*face
                _cheek(((3.842,-.159),(3.87,-.209),(3.936,-.221),(4.018,-.184),
                        (4.065,-.151),(4.054,-.111),(3.964,-.114),(3.87,-.128)),
                       z-.023,z+.023,'544439')
            rod((4.065,-.129,-.078),(4.065,-.129,.074),.031,'735d47',M,14)
            rod((3.879,-.097,-.132),(3.879,-.097,.119),.038,DARK,M,12)
            box((3.858,-.021,0),(.061,.031,.061),OIL,M)
        for face in (-1,1):
            z=face*.106
            rod((3.879,-.097,z),(3.879,-.097,z+face*.034),.058,IRON,M,13)
            rod((3.879,-.097,z+face*.034),(3.879,-.097,z+face*.051),.037,RUST,M,8)
        # Release lever under the end plank, inboard of the grab rail.
        p=(3.684,-.039,.184)
        q=(3.687,-half+.171,.184)
        rod(p,q,.016,'826746',M,7)
        rod(q,(3.722,q[1]-.045,-.019),.016,RUST,M,7)
        for y in (-.178,-half+.222):
            box((3.669,y,.168),(.09,.031,.078),IRON,M)
        rod(p,(3.809,-.056,.129),.013,RUST,M,6)
        for side in (-1,1):
            for y in (.217,half-.098):
                for z in (-.047,.093):
                    rod((3.659,side*y,z),(3.706,side*y,z),.021,RUST,M,7)


def barrow_wheels(seed,wood):
    """Wooden felloe joints, tapered spokes, hub hoops and a cotter."""
    rng=Random(seed*4171+163)
    axle=.39
    rod((0,-.619,axle),(0,.619,axle),.034,'574b3c',M,14)
    count=(12,10,12,12,14,12,10)[seed%7]
    phase=rng.uniform(-pi,pi)
    for side in (-1,1):
        y=side*.527
        # The two iron bands have their bottom vertices on the apron.
        # Felloe joints and spoke locations rotate independently of them.
        _turn(0,y,axle,((-.033,.379),(-.033,.387),(-.026,.390),(.026,.390),
                        (.033,.387),(.033,.379)),48,M,
              lambda j,k:('4f4435','58493f','766455','65574b','7c6a59','493c31')[j])
        shades=[rng.choice((wood,'805b3f','745236','886747','70523b')) for _ in range(count//2)]
        tint=lambda j,k:shades[(k//8)%len(shades)]
        _turn(0,y,axle,((-.026,.337),(-.03,.345),(-.03,.374),(-.025,.38),(.025,.38),
                        (.03,.374),(.03,.345),(.026,.337)),4*count,W,tint)
        for j in range(count):
            a=tau*j/count+phase
            def radial(r,dy=0.):
                return (r*cos(a),y+side*dy,axle+r*sin(a))
            rod(radial(.053),radial(.119),.025,wood,W,9,.021)
            rod(radial(.117),radial(.333),.021,wood,W,9,.014)
            rod(radial(.31),radial(.351),.015,wood,W,8,.019)
            if j%2==0:
                rod(radial(.358,.028),radial(.358,.034),.009,RUST,M,7)
        # Raised wood hub, inboard bearing sleeve and an iron retaining pin.
        def hub(a,b,r,t,c,mat):
            rod((0,y+side*a,axle),(0,y+side*b,axle),r,c,mat,16,t)
        hub(-.084,.061,.086,.079,wood,W)
        hub(-.076,-.057,.088,.088,IRON,M)
        hub(.036,.053,.084,.083,'5b4939',M)
        hub(.058,.071,.071,.067,RUST,M)
        hub(.07,.081,.057,.049,IRON,M)
        hub(.081,.108,.035,.033,'76604a',M)
        hub(.108,.113,.023,.022,'4e3a2e',M)
        rod((.011,y+side*.099,axle-.041),(-.014,y+side*.099,axle+.045),.006,'8e7858',M,8)
        # The axle is carried on a pair of straps under the shafts.
        y=.322*side
        box((0,y,.425),(.162,.084,.044),'4d4036',M)
        for dx in (-.055,.055):
            rod((dx,y,.346),(dx,y,.488),.013,IRON,M,7)
            rod((dx,y,.325),(dx,y,.35),.02,'79644e',M,6)
        box((0,y,.351),(.159,.063,.021),IRON,M)


def boarding_step(x,half):
    """Bent steel hangers pass behind the top fasteners and seat on the sill."""
    def p(u,d,z):return (u,-half-d,z)
    for side in (-1.,1.):
        u=x+side*.197
        # The inner cheek bears directly on the outermost web of the chassis.
        box(p(u,.016,.827),(.103,.024,.176),'473c33',M)
        box(p(u,.045,.827),(.064,.035,.149),'3f3830',M)
        box(p(u,.078,.683),(.062,.037,.384),'484036',M)
        rod(p(u,.054,.868),p(u,.0965,.868),.032,'484036',M,16)
        for z in (.786,.865):
            rod(p(u,-.016,z),p(u,.106,z),.017,'71614d',M,12)
            rod(p(u,.096,z),p(u,.103,z),.026,'594937',M,14)
            rod(p(u,.103,z),p(u,.117,z),.019,'826d54',M,6,.016)
        # Bent heel under the iron tread, fixed by a visible through-bolt.
        box(p(u,.099,.473),(.066,.155,.029),'514436',M)
        box(p(u,.084,.498),(.063,.053,.037),'554638',M)
        rod(p(u,.139,.449),p(u,.139,.527),.013,'766650',M,12)
        rod(p(u,.139,.519),p(u,.139,.531),.019,'8a7454',M,6,.016)
    box(p(x,.103,.5025),(.494,.203,.031),'65584a',M)
    box(p(x,.199,.506),(.492,.021,.027),'897764',M)
    for i in range(3):
        rod(p(x-.219,.116+.029*i,.52),p(x+.219,.116+.029*i,.52),.0046,'84715a',M,8)
    # A continuous round grab with feet and iron escutcheons on both ends.
    def q(d,z):return p(x,d,z)
    for z in (1.083,1.562):
        box(q(.046,z),(.083,.017,.119),'4e4438',M)
        for k in (-1.,1.):
            rod(q(.052,z+.041*k),q(.062,z+.041*k),.012,'877056',M,8)
        rod(q(.051,z),q(.144,z),.016,'705d49',M,12)
        rod(q(.043,z),q(.072,z),.023,'5d4c3c',M,12,.019)
    rod(q(.142,1.071),q(.142,1.575),.017,'836e55',M,14)
