"""Compressed streets north of the quays, in metres.

The map provides street *relationships*, not coordinates for individual lots.
Breaks in the rows, side courts, roof profiles and cover materials are inferred.
Keep the frontage of the original shops and the measured camera corridors.
"""
from dataclasses import dataclass
from math import cos, pi, sin
from random import Random

from geo import at, beam, box, group, quad, rod, tri, rgb


TILE = ('504b46','555450','49494a','59564f','644e44','77614d','494844','585651')
WOOD = ('664833','594133','776352','665341','6c5142')
WALL = ('ac9c87','c1ac91','a08870','b9a58e','bdb29d','8c7d69')
# Primary north-south openings include Yamashita, the east end of the
# colonnade and the two original Horie crossroads. X at y=0, half width,
# northern displacement. The western and eastern margins are less regular.
AXES = ((-297,3.8,-18),(-244,3.2,-10),(-190,4.7,-6),(-121,3.7,-3),
        (-65,7.5,0),(2,5,0),(63.5,5.8,1),(118,4.8,8),(177,4.3,6),
        (231,4.6,11),(288,3.5,12),(334,3.5,15),(397,5.8,12),
        (456,4.4,19),(510,4.8,24))
STREETS = (39,74,109,144,179,214,249,284)


def road(i, y):
    x, half, offset = AXES[i]
    bend = max(0., y-95.)/190.
    if i <= 3:
        return x + offset*bend + 2.3*sin(y/42.)*bend, half
    return x + offset*y/284., half


def street_surfaces():
    # All A/B elevations stay under the apron at the two surveyed junctions.
    for y in STREETS:
        box((111,y,-.067),(842,10,.113),'a99981','dirt')
    # Split the broad, vacant service strip between the city and warehouses
    # into worn yard edges. Keep the municipal frontage and lens paths clear.
    rng=Random(1811)
    for left,right in ((-217,-89),(-52,-4),(8,57),(70,112),(123,171)):
        for side in (-1,1):
            y=-32+side*6.45
            last=(left,y+side*.48,-.002)
            for i in range(1,31):
                x=left+i*(right-left)/30
                nxt=(x,y+side*rng.uniform(.26,1.25),-.002)
                quad((last[0],y,-.002),(x,y,-.002),nxt,last,'89765e','soil')
                last=nxt
        if left<-80:
            for i in range(4):
                # The office tracking camera looks north of here. Keep the
                # ground clear below it, including at the turn near frame 908.
                x=left+(10,39,66,107)[i]
                span=(12.7,17.6,10.1,21.5)[i]
                y=-24.64+rng.uniform(.05,.44)
                depth=(4.76,3.97,2.38,4.95)[i]
                box((x,y,.592),(span,.186,1.194),'92765d','brick')
                box((x,y,1.19),(span,.245,.081),'5c5448','stone')
                box((x+span/2,y+depth*.5,.585),(.153,depth,1.18),'937961','brick')
                if i!=1:
                    lean_to(x-1.2,y+.08,2.23,span*.69,depth*.87,1,rng)
                else:
                    lean_to(x-4,y+.08,2.05,6.38,depth*.68,1,rng)
                    lean_to(x+2.2,y+.08,2.42,4.61,depth*.71,1,rng)
    # Cart wheels wear slightly wandering pairs of compacted tracks, split
    # by a rough central shoulder. Break their edges near intersections.
    scars=Random(1332)
    for k,y in enumerate(STREETS[:5]):
        for offset in (-1.73,1.61):
            for t in (-.67,.67):
                prev=None
                for j in range(162):
                    x=-233+j*3.32
                    ctr=y+offset+t+.225*sin(x*.091+k)+.197*sin(x*.049+offset)
                    radius=rng.uniform(.068,.186)*scars.uniform(.43,.96)
                    a,b=(x,ctr-radius,-.0052),(x,ctr+radius,-.0052)
                    if prev and rng.random()>.042:
                        color=rng.choice(('97886e','9b896f','a08f77','94836a'))
                        near_corner=min(abs(x-road(i,y)[0]) for i in range(len(AXES)))<7
                        if scars.random()>(.56 if near_corner else .145):
                            quad(prev[0],a,b,prev[1],color,'soil')
                    prev=a,b
    for i in range(len(AXES)):
        y0 = 18 if i<=3 else 6.85
        if i in (4,5):
            y0 = 147.5 if i==4 else 79.5
        if i==3:
            y0 = 35  # leave the original civic frontage clear
        while y0 < 285:
            y1 = min(285,y0+8)
            x0,b = road(i,y0)
            x1,_ = road(i,y1)
            z=-.0088-.0002*(i%4)
            quad((x0-b,y0,z),(x0+b,y0,z),(x1+b,y1,z),(x1-b,y1,z),'aa9a83','dirt')
            if i in (1,2,3,5,6,7,8) and (i!=5 or y0>=81):
                for side in (-1,1):
                    def bank(t,y):
                        cx,_=road(i,y)
                        return (cx+side*(b-t),y,-.0046)
                    a0=rng.uniform(.39,.73)
                    a1=rng.uniform(.39,.73)
                    if min(abs(y0-s) for s in STREETS)>5:
                        quad(bank(.014,y0),bank(a0,y0),bank(a1,y1),bank(.014,y1),'74634b','soil')
                    for line in (-.65,.65):
                        drift=1.67+line+.11*sin(y0*.22)
                        quad(bank(drift-.09,y0),bank(drift+.09,y0),
                             bank(drift+.13,y1),bank(drift-.13,y1),'8d795f','soil')
            y0=y1


@dataclass(frozen=True)
class Block:
    row: int
    column: int
    left: float
    right: float
    south: float
    north: float

    @property
    def detailed(self):
        return self.row < 6 and 2 <= self.column <= 8

    @property
    def seed(self):
        return 193100+self.row*100+self.column


def blocks():
    for j in range(16):
        # Paired strips have a central rear passage and face opposite streets.
        first=STREETS[0]-35 if j<2 else STREETS[j//2-1]
        south,north=((first+5.45,first+16.35) if j%2==0
                     else (first+18.65, first+29.55))
        if j==0:
            south,north=12.8,20.35
        for i in range(len(AXES)-1):
            if j==0 and i in (4,5,6,12,13):
                continue  # shop rows, plus the open outlying yards
            x,w=road(i,south)
            l=max(x,road(i,north)[0])+w+.38
            x,w=road(i+1,south)
            r=min(x,road(i+1,north)[0])-w-.38
            if i==2 and south < 42:
                r=-163.8  # city office and its garden
            if i==3 and south < 42:
                r=-87.4  # service passage behind Yamashita
            if i==3 and 42 < south < 104:
                r=-101.6  # old consular residence and tree belt
            if i==4 and south < 105:
                l=-40. if j>=2 else -52.
            if i==7 and j==0:
                l=124.5
            yield Block(j,i,l,r,south,north)


def tone(base, bias):
    return tuple(max(0,min(255,round(c+bias))) for c in rgb(base))


def slope(a,y,z,crest,high,tile,rng):
    """One shophouse roof plane with real overlapping tile noses.

    Course lips are shallow and dark. Runs of cover tiles climb the slope over
    their joints. Breaks in colour stay local to the same roof and seed.
    """
    front=y<crest
    rows=max(5,round(abs(crest-y)/.273))
    cols=max(10,round(2*a/.231))
    step=2*a/cols
    def pos(x,t,lift=0):
        return (x, y+(crest-y)*t, z+(high-z)*t+lift)
    washes=[rng.uniform(-5,5) for _ in range(cols)]
    patch=Random(round(washes[0]*1000)+round(crest*100))
    col,row=patch.randint(1,cols-5),patch.randint(1,rows-4)
    dk=patch.choice((-13.,-7.,-4.,3.,7.,11.,14.))
    damp=patch.uniform(-8.,-3.)
    for i in range(rows):
        lo,hi=i/rows,(i+1)/rows
        # Relatively new courses lie alongside areas of retained, dark tile.
        course=rng.uniform(-2.8,2.8)-max(0,3-i)*1.4
        for j in range(cols):
            x0=-a+j*step
            x1=x0+step
            amount=dk if col<=j<col+4 and row<=i<row+4-(j%3==0) else 0.
            amount+=damp*max(0.,1.-min(j,cols-j-1)/4.)**2
            clr=tone(tile,washes[j]+course+rng.uniform(-3,3)+amount)
            p=(pos(x0,lo,.016),pos(x1,lo,.016),pos(x1,hi,.002),pos(x0,hi,.002))
            quad(*(p if front else p[::-1]),clr,'roof')
        edge=(pos(-a,lo,.001),pos(a,lo,.001),pos(a,lo,.016),pos(-a,lo,.016))
        quad(*(edge if front else edge[::-1]),tone(tile,-18),'roof')
    for i in range(1,cols):
        x=-a+i*step
        # Open-bottom convex cover, not a raised solid tube above the tiles.
        for (u,v),(s,t) in zip(ARC,ARC[1:]):
            strip=(pos(x+u,0,v),pos(x+s,0,t),pos(x+s,1,t),pos(x+u,1,v))
            quad(*(strip if front else strip[::-1]),tone(tile,washes[i]+3),'roof')
        for sign in (-1,1):
            tri(pos(x,0,.007),pos(x+.051*sign,0,.007),pos(x,0,.049),
                tone(tile,-14),'roof')


ARC=((-0.048,.004),(-.027,.035),(0,.047),(.027,.035),(.048,.004))


def shop_cap(a,crest,high,tile,rng):
    # Uneven ridge pieces are individually capped and bedded in pale mortar.
    box((0,crest,high+.045),(2*a,.222,.094),'868075','stone')
    n=round(2*a/.42)
    for i in range(n):
        x0=-a+i*2*a/n
        x1=x0+2*a/n-.006
        z=high+.116+rng.uniform(-.003,.003)
        rod((x0,crest,z),(x1,crest,z),.091,tone(tile,rng.uniform(-4,5)),'roof',8,.089)


def roof(w,d,h,form,clr,wall,mat,rng,near,party=False):
    """Ridge parallel to local x, sometimes rotated with its entire footprint."""
    a=w/2+(.194 if party else .086)
    b=d/2+.173
    rise=min(2.22,b*(.327 if party else rng.uniform(.275,.453)))
    top=h+rise
    cap=max(.31,a-min(b,a*.8)) if form=='hip' else a
    if form=='flat':
        box((0,0,h+.04),(w+.07,d+.07,.11),'9b9487','concrete')
        for s in (-1,1):
            box((0,s*(d-.1)/2,h+.27),(w,.139,.51),wall,mat)
            box((s*(w-.1)/2,0,h+.27),(.139,d,.51),wall,mat)
            box((0,s*(d-.1)/2,h+.55),(w+.08,.203,.061),'9d9283','stone')
        return
    for s in (-1,1):
        plane=((-a,s*b,h),(a,s*b,h),(cap,0,top),(-cap,0,top))
        quad(*(plane if s<0 else plane[::-1]),tone(clr,rng.uniform(-4,4)),'roof')
        box((0,s*b,h-.055),(a*2,.10,.143),'504034','wood')
        if near:
            # Exposed tile joints on both pitches. Keep the rolls under the
            # ridge, and shrink the rows towards the mitres on a hipped roof.
            box((0,s*(b-.044),h-.151),(2*a-.075,.134,.075),'352c25','wood')
            if w>3.5:
                n=max(4,round(2*a/.248))
                for j in range(1,n):
                    x=(2*j/n-1)*a
                    reach=1 if cap==a else min(1,(a-abs(x))/(a-cap))
                    y=s*b*(1-reach)
                    z=h+rise*reach
                    sw=.042
                    for t in (-1,1):
                        quad((x,s*b,h+.043),(x+t*sw,s*b,h+.003),
                             (x+t*sw,y,z+.003),(x,y,z+.043),tone(clr,5),'roof')
            n=max(2,round(b/.327))
            for j in range(1,n):
                t=j/n
                x=a+(cap-a)*t
                y=s*b*(1-t)
                z=h+rise*t
                quad((-x,y,z+.016),(x,y,z+.016),(x,y-s*.035,z+.018),(-x,y-s*.035,z+.018),
                     tone(clr,-19),'roof')
        if cap<a:
            end=((s*a,-b,h),(s*a,b,h),(s*cap,0,top))
            tri(*(end if s>0 else end[::-1]),clr,'roof')
            for k in (-1,1):
                beam((s*a,k*b,h+.018),(s*cap,0,top+.026),.125,.14,clr,'roof')
        else:
            x=s*w*.5
            end=((x,-b,h-.01),(x,b,h-.01),(x,0,top))
            tri(*(end if s>0 else end[::-1]),wall,mat)
            if near:
                for k in (-1,1):
                    beam((s*a,k*b,h-.02),(s*a,0,top),.095,.117,'644d39','wood')
                box((x,0,h+.28),(.084,.59,.31),'392f27','dark')
                box((x,0,h+.28),(.091,.62,.048),'79614c','wood')
    box((0,0,top+.048),(2*cap+(.032 if party else .105),.197,.141),tone(clr,-3),'roof')
    if near:
        box((0,0,top+.017),(cap*2,.335,.052),'362e27','stone')
        rod((-cap,0,top+.137),(cap,0,top+.137),.079,clr,'roof',7)


def lean_to(x,y,z,w,depth,side,rng):
    """Small rear lean-to. The house is to the opposite side of side."""
    end=y+side*depth
    top=z+min(.53,.208*depth)
    colour=rng.choice(('71665b','706555','605953','5f625f','645548','827769'))
    m=rng.choice(('roof','metal','metal'))
    quad((x-w/2,y,top),(x+w/2,y,top),(x+w/2,end,z),(x-w/2,end,z),colour,m)
    box((x,end,z-.062),(w,.114,.123),'5c4836','wood')
    for k in (-1,1):
        box((x+k*(w/2-.107),end,z*.5),(.10,.10,z),'644f3c','wood')
    for k in range(1,round(w/.65)):
        t=x-w/2+k*w/round(w/.65)
        beam((t,y,top+.018),(t,end,z+.018),.029,.043,colour,m)


def service_wing(w,seed):
    """Small rear additions and walled courts on the harbour-facing row."""
    rng=Random(22000+seed)
    width=w*rng.uniform(.41,.68)
    side=rng.choice((-1,1))
    length=rng.uniform(2.02,3.66)
    x=side*(w/2-width/2-.19)
    wall=rng.choice(WALL)
    annex=rng.random()<.45
    if annex:
        depth=12.1+length/2
        height=rng.uniform(2.55,3.21)
        box((x,depth,height/2),(width,length,height),wall,rng.choice(('wood','brick','plaster')))
        finish=Random(80189+seed)
        if finish.random()<.41:
            # A low service room with a single outward fall. Give its
            # visible end a real fascia board, rafters and a shadow line.
            y0,y1=depth-length/2,depth+length/2
            high=height+.195*length
            for sign in (-1,1):
                xx=x+(width/2-.025)*sign
                tri((xx,y0,height),(xx,y0,high),(xx,y1,height),wall,'plaster')
            box((x,y0+.038,(height+high)*.5),(width,.082,high-height),wall,'plaster')
            lean_to(x,y0,height,width+.245,length+.18,1,rng)
        else:
            with at((x,depth,0),pi/2):
                roof(length,width,height,'gable',rng.choice(TILE),wall,'plaster',rng,True)
        for i in (-1,1):
            box((x+i*width*.217,depth+length/2,1.40),(width*.29,.085,1.12),'453c33','wood')
            xx=x+i*width*.217
            yy=depth+length/2
            box((xx,yy,1.99),(width*.36,.19,.086),'83674c','wood')
            box((xx,yy+.05,.83),(width*.32,.126,.069),'564135','wood')
            if finish.random()<.53:
                for k in range(4):
                    box((xx+width*(k-1.5)*.07,yy+.078,1.397),(width*.07-.007,.046,1.09),
                        tone('74563f',finish.randint(-8,8)),'wood')
                box((xx,yy+.114,1.21),(width*.31,.049,.064),'524132','wood')
            else:
                for k in (-1,0,1):
                    box((xx+width*k*.088,yy+.061,1.416),(.037,.054,1.096),'7f6956','wood')
                box((xx,yy+.091,1.61),(width*.302,.039,.062),'856649','wood')
    elif rng.random()<.66:
        lean_to(-x*.21,11.42,2.27,w*rng.uniform(.47,.92),length*.85,1,rng)
    else:
        # Open rear courts with an offset bamboo fence and patch of packed soil.
        box((x,13.06,.732),(.084,2.95,1.472),'70604e','wood')
        box((0,13.06,-.002),(w-.44,3.58,.008),'86735b','soil')
    # Leave an opening to the service yard at the quay end.
    end=12.13+length
    box((side*(w*.5-.095),11.24+(end-11.24)*.5,.72),(.121,end-11.24,1.44),wall,'brick')
    if annex:
        # The outbuilding itself closes the yard along this side of
        # the frontage. Only the narrow strip beside it needs a return.
        start=w*.5-width-.19
        box((side*(w*.5-.102),end-.067,.72),(.184,.141,1.44),wall,'brick')
        box((side*(w*.5-.101),end-.067,1.471),(.198,.183,.098),'857765','stone')
    else:
        start=-w*.115
        box((side*.18*w,end,.72),(.59*w,.123,1.44),wall,'brick')
        box((side*.18*w,end,1.47),(.605*w,.199,.091),'817567','stone')
    if seed%3:
        gate=Random(143809+seed)
        limit=-w*.5+.118
        mid=side*(limit+start)/2
        span=start-limit-.177
        assert .98<span<w*.51
        for sign in (-1,1):
            box((mid+span*.5*sign,end,.873),(.132,.151,1.744),'6e543f','wood')
        for k in range(12):
            box((mid+span*((k+.5)/12-.5),end,.746),(span/12-.017,.052,1.341+gate.uniform(-.024,.046)),
                tone('69553f',gate.randint(-17,12)),'wood')
        for h in (.243,1.221):
            box((mid,end+.044,h),(span,.068,.084),'594531','wood')


@dataclass(frozen=True)
class House:
    west: float
    east: float
    south: float
    north: float
    height: float
    form: str
    across: bool
    wall: str
    mat: str
    tile: str


def plots(block):
    """Partition by lot width. Adjacent lots can share a ridge and materials."""
    rng=Random(block.seed)
    width=block.right-block.left
    depth=block.north-block.south
    n=max(1,round(width/rng.uniform(5.75,8.8)))
    # The cross lane and the bevelled corner yards are breaks in the row,
    # not missing houses on a rectangular array.
    gap_at=rng.randint(1,n-1) if n>=4 and rng.random()<.67 else -1
    lane=rng.uniform(2.37,3.6) if gap_at>0 else 0
    widths=[rng.uniform(.79,1.16) for _ in range(n)]
    if n>=4:
        widths[rng.randrange(n)]*=rng.uniform(1.43,1.97)
    unit=(width-lane)/sum(widths)
    x=block.left
    remaining=0
    form=None
    for j,k in enumerate(widths):
        dx=k*unit
        if j==gap_at:
            x+=lane
            remaining=0
        x0=x
        x+=dx
        if remaining==0:
            remaining=rng.choice((1,1,1,2,2,2,3))
            setback=rng.uniform(.5,1.22)
            h=rng.choice((3.24,3.45,3.65,3.95,5.95,6.22,6.36,6.7))
            prior=form
            form=rng.choices(('gable','hip','flat'),(80,16,4))[0]
            if form==prior and form!='gable':
                form='gable'
            if form!='gable':
                remaining=1
            if form=='hip':
                h+=.54
            if form=='flat':
                h=max(h,6.1)
            across=form=='gable' and rng.random()<.29
            mat=rng.choice(('plaster','plaster','wood','brick'))
            wall=rng.choice(WOOD if mat=='wood' else WALL)
            clay=rng.choice(TILE)
            deep=rng.uniform(.60,.92)
        remaining-=1
        # Only the actual corner plot is cut back. Joined double-pitch
        # houses share a ridge while deeper narrow wings turn into the block.
        indent=rng.uniform(1.89,2.49) if j in (0,n-1) else setback
        drift=0 if form=='gable' and not across else rng.uniform(-.87,.73)
        d=min(depth-indent-.28,max(4.12,depth*deep+drift))
        y0=block.south+indent if block.row%2==0 else block.north-indent-d
        yield House(x0+.25,x-.25,y0,y0+d,h,form,across,wall,mat,clay)


def flank(p, side, rng):
    # At street corners and through lanes these side walls catch grazing
    # light from the harbour. Recesses are backed by dark timber shutters.
    x=p.east if side==1 else p.west
    y=(p.south+p.north)*.5
    d=p.north-p.south
    h=p.height
    wood=rng.choice(WOOD)
    box((x+side*.038,y,.282),(.091,d,.563),'827361','stone')
    box((x+side*.062,y,h-.212),(.135,d,.122),wood,'wood')
    if h>5:
        box((x+side*.044,y,3.032),(.130,d,.143),wood,'wood')
    n=max(2,round(d/2.76))
    for k in range(n):
        cy=p.south+(k+.5)*d/n
        for z in ((1.64,4.57) if h>5 else (1.64,)):
            if rng.random()<.18:continue
            width=min(1.24,d/n-.54)
            box((x+side*.046,cy,z),(.106,width+.102,1.394),wood,'wood')
            box((x+side*.104,cy,z),(.025,width,1.27),'3a322b','dark')
            box((x+side*.119,cy,z+.148),(.032,width,.069),wood,'wood')
            for q in (-.25,0,.25):
                box((x+side*.127,cy+q*width,z),(.033,.04,1.287),wood,'wood')
            box((x+side*.088,cy,z-.743),(.252,width+.23,.11),'9d8a73','stone')
            box((x+side*.113,cy,z+.737),(.242,width+.211,.079),'554739','wood')
    y=p.south+.245
    xx=x+side*.121
    rod((xx,y,.19),(xx,y,h-.229),.047,'524f45','metal',7)
    rod((xx,y,.19),(x+side*.185,y,.085),.05,'443e35','metal',7)
    for z in (.75,h*.59,h-.44):
        rod((xx,y,z),(xx,y,z+.056),.061,'93816e','metal',7)


def build_block(block):
    rng=Random(81800+block.seed)
    houses=list(plots(block))
    # Rain gutters, ragged margins and an open passage behind the terrace.
    side=1 if block.row%2==0 else -1
    front=block.south if side>0 else block.north
    rim=Random(block.seed+477)
    strip=block.right-block.left
    box((block.left+strip*.5,front+.096*side,.027),(strip-.38,.137,.062),
        '776d5c','stone')
    if block.detailed:
        box((block.left+strip*.5,front+.237*side,.003),(strip-.37,.16,.017),
            '645846','soil')
        for i in range(round(strip)):
            dx=(strip-.267)/round(strip)
            u=block.left+.13+(i+.5)*dx
            box((u,front+.394*side,.059),(dx-.012,.155,.124),
                rim.choice(('827969','9a8a72','756c5d')),'stone')
    high=block.north if side>0 else block.south
    for p in houses:
        old=(p.west,front+side*.53,-.006)
        for t in range(1,7):
            u=p.west+t*(p.east-p.west)/6
            new=(u,front+side*rim.uniform(.31,1.47),-.006)
            quad(old,new,(u,high,-.006),(old[0],high,-.006),rim.choice(('87755d','917b63','8b795e')),'soil')
            old=new
    for j,p in enumerate(houses):
        w=p.east-p.west
        d=p.north-p.south
        x,y=(p.west+p.east)*.5,(p.south+p.north)*.5
        z=p.height
        # Only the principal building touches z=-.02, so the joinery pass
        # can recover the exact front corners without a parallel plot file.
        box((x,y,z*.5-.01),(w,d,z+.02),p.wall,p.mat)
        with at((x,y,0),pi/2 if p.across else 0):
            rw,rd=(d,w) if p.across else (w,d)
            roof(rw,rd,z,p.form,p.tile,p.wall,p.mat,rng,block.detailed,
                 party=(p.form=='gable' and not p.across))
        if block.detailed:
            if j==0 or p.west-houses[j-1].east>1.6:
                flank(p,-1,rim)
            if j==len(houses)-1 or houses[j+1].west-p.east>1.6:
                flank(p,1,rim)
            # Stone strips along the two flanks return into the gutter.
            if j in (0,len(houses)-1):
                u=p.west-.145 if j==0 else p.east+.145
                box((u,y,.033),(.166,d,.069),'625442','stone')
        # A few bay-width cloth shades. Leave the passage open and keep
        # upper-storey lintels visible between adjacent properties.
        if block.detailed and j%3==1:
            aw=Random(131*block.seed+j)
            u=p.south if side==1 else p.north
            length=min(abs(u-front)-.175,1.44)
            width=w*aw.uniform(.59,.95)
            drop=aw.uniform(.18,.43)
            base=aw.choice(('85664b','836659','908671','84765a','525e59','595a4f'))
            if length>.41:
                for k in range(9):
                    a=x+width*(k/9-.5)
                    b=a+width/9
                    edge=u-side*length
                    h=2.76-drop
                    quad((a,u,2.76),(b,u,2.76),(b,edge,h),(a,edge,h),tone(base,aw.uniform(-7,7)),'fabric')
                    quad((a,edge,h),(b,edge,h),(b,edge,h-.137),(a,edge,h-.137),base,'fabric')
                    if k in (0,4,8):
                        rod((a,u,1.97),(a,edge,h),.028,'53493d','wood',6)
        if not block.detailed:
            # The south elevations across the northern passage remain
            # visible in the high view. Preserve each original footprint.
            lot=Random(92871+block.seed*99+j)
            near=block.row<11 and 1<=block.column<=9
            num=max(2,min(5,round(w/lot.uniform(2.12,3.18)))) if near else 3
            pitch=(w-.42)/num
            door=lot.randrange(num)
            wood=lot.choice(WOOD)
            ratio=lot.uniform(.474,.704)
            sill=lot.uniform(4.31,4.7)
            y0=p.south
            if near:
                box((x,y0-.041,z-.233),(w-.026,.132,.136),wood,'wood')
                box((x,y0-.056,.31),(w-.023,.131,.617),'796756','stone')
                if z>5:box((x,y0-.054,3.014),(w-.041,.143,.139),wood,'wood')
            for k in range(num):
                xx=x+(k-(num-1)*.5)*pitch
                ww=pitch*ratio
                for t in range(2 if z>5 else 1):
                    opening=k==door and t==0
                    h=1.25 if opening else sill if t else 1.59
                    ht=2.42 if opening else 1.455
                    back=lot.choice(('57483d','423b31','45433a','413d34'))
                    box((xx,y0-.035,h),(ww,.093,ht),back,'wood' if opening else 'glass')
                    if near:
                        box((xx,y0-.108,h+ht*.5),(ww+.12,.18,.097),wood,'wood')
                        box((xx,y0-.094,h),(.074,.068,ht),wood,'wood')
                        if not opening:
                            box((xx,y0-.089,h+.234),(ww,.079,.064),wood,'wood')
                            box((xx,y0-.107,h-ht*.5),(ww+.129,.197,.109),wood,'wood')
                        if lot.random()<.3:
                            box((xx-ww*.245,y0-.124,h),(ww*.46,.071,ht-.084),lot.choice(WOOD),'wood')
        side=1 if block.row%2==0 else -1
        spare=block.north-p.north if side>0 else p.south-block.south
        yard=p.north if side>0 else p.south
        facing=p.south if side>0 else p.north
        if block.detailed and j%3!=1 and abs(facing-front)>.75:
            lean_to(x,facing,2.46,w*rng.uniform(.52,.88),abs(facing-front)-.19,-side,rng)
        if spare>1.08:
            # A narrow wing behind the shop and a wall with a gate.
            end=yard+side*(spare-.18)
            wall=rng.choice(WALL)
            span=w*rng.uniform(.43,.78)
            u=p.west+.05
            box((u,yard+side*(spare-.18)/2,.71),(.096,spare-.18,1.421),wall,'brick')
            box((u+span/2,end,.686),(span,.129,1.382),wall,'brick')
            box((u+span/2,end,1.385),(span,.18,.067),'766654','stone')
            if spare>2.63 and rng.random()<.53:
                sw=min(4.15,w*.57)
                cx=p.east-sw*.5-.26
                cy=end-side*1.11
                box((cx,cy,1.083),(sw,1.71,2.171),wall,'wood')
                with at((cx,cy,0)):
                    roof(sw,1.71,2.17,'gable',rng.choice(TILE),wall,'wood',rng,False)
            elif rng.random()<.56:
                lean_to(x,yard,2.28,w*rng.uniform(.43,.90),spare-.32,side,rng)
            elif block.detailed and spare>1.81 and w>4.4:
                # Compact banana clumps inside the court, away from shared eaves.
                with at((x,yard+side*spare*.5,0)):
                    fan=Random(block.seed+j*325)
                    for stem in (-.52,.46):
                        h=fan.uniform(2.38,4.12)
                        top=(stem+.13,0,h)
                        rod((stem,0,.013),top,.09,'6f7542','wood',7,.058)
                        for n in range(13):
                            angle=n*2.4
                            rise=fan.uniform(.31,1.25)
                            length=fan.uniform(.77,1.14)
                            shade=fan.choice(('57602b','515c32','727a43','445934','6e7031'))
                            for q in range(8):
                                t=q/7
                                point=(top[0]+cos(angle)*t*length,sin(angle)*t*spare*.34,
                                       top[2]+rise*sin(t*2.54)-.23*t)
                                w=.119*sin(pi*t)
                                tip=(point[0]+w*sin(angle),point[1]-w*cos(angle),point[2]-.051)
                                back=(point[0]-w*sin(angle),point[1]+w*cos(angle),point[2]-.051)
                                if q:
                                    quad(prior[0],prior[1],point,tip,shade,'leaf')
                                    quad(prior[1],prior[2],back,point,shade,'leaf')
                                prior=tip,point,back
        if j in (0,len(houses)-1):
            # The oblique return leaves a small triangular setback for a gate.
            k=1 if j==0 else -1
            u=p.west if k>0 else p.east
            v=block.south+.17 if side>0 else block.north-.17
            for h,t,c in ((.555,1.09,p.wall),(1.13,.076,'706557')):
                beam((u,v+side*1.62,h),(u+1.62*k,v,h),.131,t,c,'stone')
                beam((u+1.62*k,v,h),(u+w*k*.76,v,h),.131,t,c,'stone')


def planted_verge():
    """Place trees on lane edges instead of inside the new roofs."""
    rng=Random(192604)
    chosen=[]
    for j in range(43):
        y=STREETS[j%3]
        x=-177+(j//3)*25.2+rng.uniform(-7.,7.)
        x+=rng.uniform(10,19) if x<-125 and y==39 else 0
        if -119<x<-52:
            x+=208
        side=(-1 if rng.random()<.5 else 1)
        y+=side*rng.uniform(3.46,4.17)
        while any((x-u)**2+(y-v)**2<20.25 for u,v in chosen):
            x+=5.1
        chosen.append((x,y))
        yield x,y,rng.uniform(7.4,12.7),j%4!=0
