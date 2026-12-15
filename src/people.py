"""People in the port city of Takao, c.1930. Foot origin, heading south, metres.
All poses have a stable planted foot. Hand cart's shafts point east.
"""
from math import sin,cos,pi,sqrt
from random import Random
from geo import at, rod, ell, quad, box, beam, poly, tri

F='fabric'
S='skin'
W='wood'
M='metal'
B='straw'
TAU=2*pi
DARK='292526'
INK='232226'
PAPER='ece3cb'

def tint(c,f):
    return ''.join('%02x'%min(255,round(int(c[i:i+2],16)*f)) for i in (0,2,4))

def mix(a,b,f):
    return tuple(u+(v-u)*f for u,v in zip(a,b))

def curve(p,r,c,mat=F,n=5):
    for a,b in zip(p,p[1:]):
        rod(a,b,r,c,mat,n)

def _mesh(rings,c,mat):
    for a,b in zip(rings,rings[1:]):
        for j in range(len(a)):
            quad(a[j-1],a[j],b[j],b[j-1],c,mat)
    poly(rings[0][::-1],c,mat)
    poly(rings[-1],c,mat)

def loft(levels,c,mat=F,n=14,fold=0,phase=0):
    """Cross-sections (z,rx,ry,x,y), alternating compression at folds."""
    rings=[]
    for i,(z,w,d,x,y) in enumerate(levels):
        ring=[]
        for j in range(n):
            t=j*TAU/n
            k=1+fold*(sin(5*t+phase+i*.35)+.5*cos(3*t-2*i))
            ring.append((x+w*k*cos(t),y+d*k*sin(t),z+fold*.047*sin(3*t+i)))
        rings.append(ring)
    _mesh(rings,c,mat)

def tube(a,b,knots,c,mat=F,n=10,fold=0):
    """Swept cross-sections normal to the long axis of each limb."""
    x,y,z=[v-u for u,v in zip(a,b)]
    d=sqrt(x*x+y*y+z*z)
    x,y,z=x/d,y/d,z/d
    h=sqrt(y*y+z*z)
    if h<.0001:
        rod(a,b,knots[0][1],c,mat,n,knots[-1][1])
        return
    u=(h,-x*y/h,-x*z/h)
    v=(0,z/h,-y/h)
    rings=[]
    for i,(f,r) in enumerate(knots):
        center=mix(a,b,f)
        ring=[]
        for j in range(n):
            t=j*TAU/n
            q=r*(1+fold*(sin(4*t+.26*i)+.5*sin(3*t+i)))
            ring.append(tuple(p+q*(a1*cos(t)+b1*sin(t)) for p,a1,b1 in zip(center,u,v)))
        rings.append(ring)
    _mesh(rings,c,mat)

def _face(role,rng,skin,hat,coat):
    # Origin at the base of the chin, cranium rises 219 mm.
    female=role in ('lady','kimono')
    hair=rng.choice(['241f1d','201f1c','302720','2c2823'])
    loft([(0,.023,.023,0,-.044),(.013,.042,.048,0,-.036),(.040,.060,.067,0,-.016),
          (.071,.069,.083,0,-.002),(.089,.073,.087,0,0),(.110,.074,.084,0,.002),
          (.128,.075,.089,0,.002),(.152,.076,.089,0,.003),(.184,.062,.072,0,.008),
          (.210,.034,.039,0,.012),(.219,.017,.021,0,.012)],skin,S,28)
    for s in (-1,1):
        ell((s*.073,.003,.093),(.012,.017,.031),skin,S,8)
        ell((s*.078,-.005,.092),(.008,.008,.015),tint(skin,.77),S,7)
        brow=[(s*.012,-.087,.122),(s*.035,-.080,.128),(s*.053,-.065,.123)]
        curve(brow,.0029,hair,F)
        # Narrow lid opening, warm sclera and small catch light within the iris.
        eye=[(s*.016,-.082,.106),(s*.031,-.079,.111),(s*.045,-.069,.107)]
        curve(eye,.00145,'4a3026',S)
        ell((s*.030,-.077,.106),(.014,.0029,.0046),'c6ab90',S,10,rot=s*.47)
        ell((s*.030,-.0794,.106),(.0048,.0023,.0047),'37251b',S,9)
        ell((s*.030+.0011,-.0817,.1071),(.0009,.0006,.0011),'dccaa7',S,5)
        # Slight alar flare and a recessed nostril on either side.
        ell((s*.010,-.088,.068),(.008,.010,.007),skin,S,8)
        ell((s*.008,-.096,.064),(.0034,.003,.0019),'633e31',S,6)
        curve([(s*.002,-.085,.043),(s*.010,-.0852,.043),(s*.019,-.081,.045)],.0019,'743f31',S)
        if role in ('teacher','gentry','lawyer','doctor') or role=="police":
            pts=[(s*.032+.023*cos(i*TAU/14),-.097+s*.0045*cos(i*TAU/14),.107+.021*sin(i*TAU/14)) for i in range(15)]
            curve(pts,.00165,DARK,M,4)
            rod((s*.055,-.092,.110),(s*.076,.005,.119),.0017,DARK,M,4)
            rod((s*.009,-.101,.11),(0,-.103,.113),.0017,DARK,M,4)
    loft([(.061,.008,.007,0,-.086),(.069,.014,.014,0,-.091),
          (.079,.012,.015,0,-.093),(.116,.006,.006,0,-.083)],skin,S,9)
    curve([(-.020,-.082,.044),(0,-.086,.043),(.020,-.082,.044)],.0026,'8a4d43' if female else '754739',S)
    if role=='gentry' and rng.random()>.4:
        ell((0,-.086,.055),(.023,.004,.0055),hair,F,8)
    # Hairline rises above temples, descends at the nape.
    # Contour follows the skull over the crown and around a side part.
    rings=[]
    for row in range(7):
        f=row/6
        ring=[]
        for j in range(27):
            u=TAU*j/27
            side,front=cos(u),-sin(u)
            part=sin(4*u+.55)*.004
            z=.107+.047*front+.013*max(0,front)**5+part
            v=(1-f)*((z-.122)/.111)+1.489*f
            x=.085*cos(v)*side
            y=.006-.104*cos(v)*front
            ring.append((x-.006*f**2,y,.122+.111*sin(v)))
        rings.append(ring)
    _mesh(rings,hair,F)
    for s in (-1,1):
        ell((s*.071,-.026,.133),(.009,.023,.031),hair,F,11)
    # Single swept fringe, offset away from the part.
    if hat=='none':
        ell((-.017,-.060,.186),(.053,.035,.026),hair,F,15,rot=.16)
    if female:
        for s in (-1,1):
            ell((s*.070,.023,.133),(.021,.062,.074),hair,F,10)
        if role=='kimono':
            ell((0,.093,.137),(.068,.047,.055),hair,F,10)
            rod((-.088,.103,.204),(.052,.113,.126),.004,'b18b47',W)
    with at((0,.002,.164)):
        if hat=='coolie':
            loft([(-.007,.223,.222,0,0),(0,.225,.224,0,0),(.089,.076,.075,0,0),
                  (.118,.023,.025,0,0)],'c9a265',B,24,.009)
            for i in range(12):
                t=TAU*i/12
                rod((.221*cos(t),.221*sin(t),.003),(.023*cos(t),.023*sin(t),.118),.002,'af8448',B,4)
        elif hat=='quay':
            # Takao bean-cake postcard, second man from left. Retain the field
            # hat's six rings and woven binding; flare the brim and taper the crown.
            cloth=rng.choice(['dbcdad','d1b781','bb9c60'])
            # Fold the first two rings into the hollow underside of the crown.
            loft([(.070,.073,.089,0,0),(.020,.095,.110,0,0),(-.004,.201,.207,0,0),
                  (.029,.105,.118,0,0),(.083,.083,.095,0,0),(.108,.047,.054,0,0)],cloth,B,18,.009)
            loft([(.084,.084,.096,0,0),(.091,.074,.084,0,0)],tint(cloth,.88),B,18)
        elif hat in ('panama','field','cloche'):
            w={'panama':.139,'field':.175,'cloche':.115}[hat]
            cloth=rng.choice(['dbcdad','d1b781','bb9c60']) if hat!='cloche' else tint(coat,.89)
            loft([(-.015,w,w+.009,0,0),(-.008,w,w+.009,0,0),(.003,.091,.104,0,0),
                  (.059,.086,.099,0,0),(.084,.072,.084,0,0),(.088,.054,.061,0,0)],cloth,B,18,.009)
            loft([(.006,.092,.106,0,0),(.028,.091,.105,0,0)],'514234',F,18)
        elif hat in ('visor','cloth'):
            cap=coat if hat=='visor' else rng.choice(['373637','575144','45504d'])
            loft([(-.013,.082,.103,0,0),(.032,.108,.124,0,-.006),
                (.052,.107,.123,0,-.008),(.061,.090,.105,0,-.006)],cap,F,16)
            loft([(-.014,.085,.104,0,0),(.019,.099,.122,0,-.004)],DARK,F,16)
            ell((0,-.087,-.015),(.079,.067,.009),INK,F,10)
            if role=='police':
                ell((0,-.122,.016),(.014,.006,.015),'c59b56',M,8)
                rod((-.063,-.090,-.007),(.063,-.090,-.007),.003,'9f854e',M)
        elif hat=='towel':
            loft([(-.023,.082,.096,0,.002),(.001,.089,.098,0,.002),
                  (.011,.084,.098,0,.004)],'ded8c7',F,15,.02)
            ell((.045,.084,-.026),(.021,.026,.029),PAPER,F,7)
            tube((.05,.095,-.025),(.067,.109,-.139),[(0,.009),(.85,.019),(1,.018)],PAPER,F,6,.07)

def _bag(hand,case,leather):
    x,y,z=hand
    w,d,h=(.107,.368,.241) if case else (.095,.226,.159)
    with at((x,y,z-.072)):
        for s in (-1,1):
            rod((0,s*.048,0),(0,s*.043,.059),.008,leather,F)
        rod((0,-.044,.059),(0,.044,.059),.011,leather,F)
        box((0,0,-h*.5),(w,d,h),leather,F)
        box((0,0,-.034),(w+.009,d+.004,.066),tint(leather,1.15),F)
        for s in (-1,1):
            box((w*.5+.006,s*d*.29,-.064),(.009,.022,.024),'b2975c',M)

def _load(rng,shoulder,role):
    # Split bamboo flexing under two baskets. End lashings meet at four slings.
    x,y,z=shoulder
    for s in (-1,1):
        pts=[(x,y+s*.195*i,z-.082*(i/5)**2) for i in range(6)]
        for a,b in zip(pts,pts[1:]):
            beam(a,b,.055,.022,'ae8448',W)
        with at((x,y+s*.876,z-.97)):
            loft([(0,.150,.149,0,0),(.034,.174,.173,0,0),(.176,.221,.220,0,0),
                  (.207,.219,.218,0,0)],rng.choice(['b78d58','be9f66','bd935a']),B,16)
            for r,h in ((.178,.042),(.223,.166),(.226,.204)):
                rod((0,0,h),(0,0,h+.011),r,'8c653c',B,16)
            for i in range(8):
                t=i*TAU/8+.4
                c,d=cos(t),sin(t)
                rod((c*.155,d*.155,0),(c*.223,d*.223,.21),.005,'7e5936',W,4)
                if i%2==0:
                    rod((c*.223,d*.223,.21),(0,0,.905),.0045,'846640',B,5)
            if role=='farmer':
                for i in range(15):
                    t=i*2.4
                    r=0.16*sqrt(i/15)
                    ell((r*cos(t),r*sin(t),.244-.022*(i/15)),(.05,.048,.051),
                        rng.choice(['83974d','587144','98a95a','b19745']), 'leaf',7)
            else:
                for j in range(2):
                    rod((0,0,.216+j*.054),(0,0,.268+j*.054),.175,'916444',B,15,.17)

def person(seed=0,role='worker'):
    """Seeded portrait. -Y forward. Carriers need 1.27 m clearance ahead and behind."""
    rng=Random(seed*43+sum(map(ord,role)))
    skirt=role in ('kimono','lady')
    suit=role in ('clerk','doctor','teacher','gentry','lawyer','writer','official')
    uniform=role in ('police','student')
    carrier=role in ('farmer','porter')
    manual=carrier or role in ('worker','rail','miner','sugar','builder')
    slacks=rng.choice(['424540','454949','474337','383737','373d43','494c44'])
    coat=rng.choice(['d2cbb6','b6ad98','e2dcc5','889494','61665e','57605f','4d5863'])
    skin=rng.choice(['be8560','ca9670','bc805e','d29d74','c58f68','ad704e'])
    hat=rng.choice(['field','towel','cloth','none'])
    if suit:
        coat=rng.choice(['494843','45494a','7c7461','e4ddca','b5aa90','484746','36414a'])
        slacks=coat if rng.random()<.66 else slacks
        hat='panama' if role=='gentry' or rng.random()<.52 else 'none'
        if role=='doctor': coat='e5e0d2'
    if uniform:
        coat='e9e3d2' if role=='police' else rng.choice(['343940','454844','dcdaca'])
        slacks=coat
        hat='visor' if role=='police' or seed%2 else 'none'
    if carrier:
        hat='coolie' if role=='farmer' or seed%2 else 'field'
    if role=='merchant':
        coat=rng.choice(['454b4d','55616d','766a59','ded6b8'])
        hat=rng.choice(['none','panama'])
    if skirt:
        coat=rng.choice(['773f40','455359','727862','536273','75464b','b08a75','465662','a68d6f'])
        hat='cloche' if role=='lady' and seed%3 else 'none'
    if role in ('rail','miner'): hat='cloth'
    if role=='builder': hat='towel'
    # Small stature differences are shared between the torso and the legs.
    dh=rng.uniform(-.055,.062)-(.083 if skirt or role=='student' else 0)
    hip=.837+dh*.56
    sh=1.333+dh
    waist=hip+.143
    span=(.153 if skirt else .172)+rng.uniform(-.009,.009)
    stride=rng.choice([-.15,-.103,-.037,.055,.142,.073])
    if role in ('kimono','police','merchant'): stride*=.37
    elif role=='lady':stride*=.6
    lean=(-.082 if carrier else -.042 if manual else -.013)+rng.uniform(-.01,.01)
    shift=rng.uniform(-.025,.025)
    boots=role=='police'
    shoes=INK if uniform or suit or skirt else '5a4230'
    # Feet, fitted calf, varying crease profiles and rolled cuffs.
    for s in (-1,1):
        ankle=(s*(.078 if skirt else .108)+.19*shift,s*stride,.091)
        knee=(s*.091+shift*.6,ankle[1]*.52-.035,.442+dh*.25)
        pelvis=(s*.076+shift,0,hip)
        with at((ankle[0],ankle[1],0),s*rng.uniform(.03,.22)):
            if manual or role=='kimono':
                box((0,-.05,.012),(.088,.222,.024),'785130',W)
                toe=skin if manual else PAPER
                ell((0,-.054,.053),(.046,.113,.035),toe,S,10)
                for t in (-1,1):
                    rod((.041*t,-.036,.022),(0,-.120,.075),.009,'43392e',F,6)
                ell((0,.006,.076),(.038,.049,.053),toe,S,8)
            else:
                ell((0,-.059,.026),(.054,.129,.026),'211f1c',F,12)
                ell((0,-.074,.051),(.054,.116,.041),shoes,F,12)
                ell((0,.001,.081),(.05,.069,.063),shoes,F,10)
                for j in range(3):
                    rod((-.025,-.076+j*.012,.088+j*.005),(.025,-.076+j*.012,.088+j*.005),.0025,'54473b',F,4)
        if manual or skirt or boots:
            if boots:
                # Plate 9 of the 1920 uniform chart shows full-length light
                # trousers over dark footwear. Keep all three shin sections
                # and their counts for the existing limb and pose bindings.
                tube(ankle,knee,[(-.07,.038),(-.01,.041),(.02,.045),(.05,.047),(.09,.048),(.12,.047)],shoes,F,10)
                tube(ankle,knee,[(-.041,.077),(-.023,.079),(.010,.077)],tint(slacks,.95),F,10,.018)
            else:
                tube(ankle,knee,[(-.07,.034),(.06,.038),(.35,.046),(.64,.061),(.86,.054),(1.14,.052)],skin,S,10)
        if not skirt:
            if boots:
                tube(ankle,knee,[(-.018,.076),(.087,.079),(.20,.071),(.87,.075),(1.085,.077)],slacks,F,12,.028)
            elif manual:
                cut=rng.uniform(.52,.88)
                tube(ankle,knee,[(cut,.08),(cut+.042,.085),(cut+.06,.078),(1.02,.085),(1.12,.077)],slacks,F,12,.045)
            else:
                tube(ankle,knee,[(-.035,.077),(.037,.076),(.071,.068),(.13,.080),(.48,.075),(.86,.072),(.92,.077),(1.06,.072)],slacks,F,12,.034)
            tube(knee,pelvis,[(-.02,.073),(.035,.078),(.094,.075),(.16,.082),(.62,.092),(.97,.091),(1.09,.078),(1.21,.062)],slacks,F,12,.028)
    if skirt:
        kim=role=='kimono'
        r=.186 if kim else .227
        edge=.122 if kim else .341+dh*.25
        loft([(edge,r,r*.81,0,-.018),(edge+.017,r*.99,r*.81,0,-.018),(.58+dh,r*.96,r*.76,0,-.009),
              (hip,.161,.135,shift,0),(waist+.03,.128,.095,shift,0)],coat,F,24,.025 if kim else .047)
        if kim:
            curve([(.069,-.161,edge),(.081,-.104,.60+dh),(.074+shift,-.115,hip),(.086+shift,-.077,waist)],.005,tint(coat,1.32))
    else:
        loft([(hip-.048,.149,.105,shift,0),(hip+.059,.154,.112,shift,0),
              (waist+.015,.139,.112,shift,0)],slacks,F,16,.02)

    def core(z):
        return (shift*(sh-z)/(sh-hip),lean*(z-hip)/(sh-hip))
    hem=hip-.057 if role=='doctor' else hip-.017 if suit or uniform or role=='merchant' else waist-.055
    chest=sh-.105
    shape=[(hem,.178 if hem<hip else .149,.14 if hem<hip else .117),
           (hem+.023,.175 if hem<hip else .152,.138 if hem<hip else .122),
           (waist+.015,.132 if skirt else .146,.111),(waist+.043,.132 if skirt else .144,.108),
           (waist+.077,.144,.114),(chest,.168 if skirt else .181,.126),
           (sh-.044,span+.030,.107),(sh-.001,span+.019,.089),
           (sh+.031,.141,.075),(sh+.065,.064,.064)]
    loft([(z,w,d,*core(z)) for z,w,d in shape],coat,F,20,.017,seed)
    # Sewn details conform to front surface at each level.
    def front(x,z,lift=.006):
        for (z0,w0,d0),(z1,w1,d1) in zip(shape,shape[1:]):
            if z<=z1:
                t=max(0,(z-z0)/(z1-z0))
                w=w0+(w1-w0)*t
                d=d0+(d1-d0)*t
                cx,cy=core(z)
                return (cx+x,cy-d*sqrt(max(0,1-(x/w)**2))-lift,z)
        return (x,lean-.07,z)
    def ribbon(path,width,col,off=.009):
        for (x,z),(x1,z1) in zip(path,path[1:]):
            a=((x+x1)*.5,(z+z1)*.5)
            for (ax,az),(bx,bz) in (((x,z),a),(a,(x1,z1))):
                for f in (-1,0):
                    quad(front(ax+f*width,az,off),front(ax+(f+1)*width,az,off),
                         front(bx+(f+1)*width,bz,off),front(bx+f*width,bz,off),col,F)
    if suit:
        ribbon([(0,sh+.04),(0,sh-.027),(0,chest),(0,chest-.055)],.046,PAPER)
        tie=rng.choice(['593631','354450','785b38','442e2f'])
        ribbon([(0,sh+.03),(0,chest),(0,chest-.072)],.015,tie,.015)
        for s in (-1,1):
            ribbon([(s*.063,sh+.04),(s*.077,sh-.012),(s*.049,chest),(s*.012,chest-.085)],.025,tint(coat,1.14),.018)
            curve([front(s*.040,waist-.027),front(s*.081,waist-.029),front(s*.122,waist-.029)],.007,tint(coat,.83))
    elif role=='kimono':
        for s in (-1,1):
            ribbon([(s*.067,sh+.039),(.016*s,chest+.018),(-s*.044,chest-.104)],.015,'d6c7a6',.009)
        sash=rng.choice(['ae8143','97563c','64443d'])
        loft([(waist,.149,.124,*core(waist)),(waist+.133,.164,.128,*core(waist+.133))],sash,F,18)
        ell((shift,.114,waist+.076),(.139,.066,.102),sash,F,10)
    elif role=='lady':
        loft([(waist,.148,.121,*core(waist)),(waist+.043,.146,.119,*core(waist+.043))],tint(coat,.7),F,18)
        for s in (-1,1):
            ribbon([(s*.060,sh+.045),(s*.076,sh-.008),(s*.022,chest+.017)],.023,PAPER,.011)
    elif role=='merchant':
        ribbon([(.063,sh+.026),(0,chest),(-.093,chest-.075),(-.107,waist)],.005,tint(coat,.84))
        for j in range(3):
            z=chest-.085*j
            x=max(-.105,-.087*j)
            curve([front(x-.022,z),front(x,z),front(x+.023,z)],.004,tint(coat,1.24))
    if not skirt and role!='merchant':
        start=chest-.108 if suit else sh+.020
        end=hem+.061
        ribbon([(0,start-i*(start-end)/7) for i in range(8)],.005,tint(coat,.866))
        for i in range(3 if suit else 5):
            z=start-(start-end)*i/(2 if suit else 4)
            ell(front(0,z,.013),(.009,.006,.009),'b49355' if uniform else tint(coat,.57),M,6)
    if uniform:
        loft([(sh+.023,.083,.079,0,lean),(sh+.087,.070,.069,0,lean-.009)],coat,F,14)
        for s in (-1,1):
            ribbon([(.097*s,chest-.094),(.097*s,chest-.019),(.097*s,chest)],.038,tint(coat,.95),.012)
            curve([front(x*s,chest-.022,.013) for x in (.057,.096,.135)],.005,tint(coat,.79))
    if manual:
        # Narrow, doubled towel or open collar, hand-sewn placket and neck trim.
        linen='dbd4be' if role in ('worker','builder','sugar') else tint(coat,.84)
        for side in (-1,1):
            ribbon([(side*.053,sh+.051),(side*.072,sh+.007),(side*.028,sh-.058)],.014,linen,.012)
        if role in ('worker','builder','sugar'):
            ribbon([(-.067,sh+.053),(-.105,sh),(-.102,sh-.148),(-.079,sh-.236)],.028,linen,.022)
        loft([(waist-.040,.161,.130,*core(waist-.04)),(waist-.011,.158,.130,*core(waist-.011))],'554334',F,15)
    if role=='merchant' and seed%2:
        quad(front(-.133,waist),front(.133,waist),(.173,-.126,.51),(-.173,-.129,.51),'394145',F)

    # Shoulder and head yaw break bilateral symmetry even on standing figures.
    rod((0,lean,sh+.01),(0,lean-.021,sh+.153),.058,skin,S,12,.049)
    with at((0,lean-.034,sh+.102),rng.uniform(-.46,.46)):
        _face(role,rng,skin,hat,coat)
    bag=(suit or role in ('lady','student')) and (seed%3!=0 or role in ('doctor','lawyer'))
    if carrier:
        _load(rng,(.137,lean,sh+.046),role)
    for s in (-1,1):
        shoulder=(s*(span-.012),lean,sh-.044+.007*s*cos(seed))
        elbow=(s*(span+.046),lean+.055-s*stride*.64,sh-.303)
        wrist=(s*(span+.057),lean-.044-s*stride*1.22,sh-.535+abs(stride)*.33)
        holding=carrier and s==1
        if holding:
            elbow=(.238,lean-.176,sh-.219)
            wrist=(.159,lean-.305,sh+.015)
        elif role=='police' or (s==-1 and role=='merchant' and seed%2):
            elbow=(s*.235,lean+.131,sh-.282)
            wrist=(s*.040,lean+.177,sh-.451)
        elif bag and s==1:
            elbow=(.234,lean+.046,sh-.311)
            wrist=(.268,lean-.021,sh-.543)
        elif role=='kimono' or (s==-1 and role=='lady') or (s==-1 and seed%4==1 and not carrier):
            elbow=(s*(span+.039),lean-.013,sh-.302)
            wrist=(s*.062,lean-.185,sh-.386+s*.013)
        # Rounded shoulders, tapered sleeves; elbow folds and exposed forearms.
        ell(shoulder,(.067,.077,.065),coat,F,12)
        tube(shoulder,elbow,[(-.11,.057),(.06,.071),(.21,.069),(.72,.061),(.81,.066),(.9,.06),(1.09,.063)],coat,F,12,.032)
        if manual or role=='lady':
            tube(elbow,wrist,[(-.07,.046),(.23,.054),(.5,.047),(.86,.031),(1.05,.030)],skin,S)
            tube(shoulder,elbow,[(.9,.060),(.91,.067),(1.04,.069),(1.07,.057)],tint(coat,1.07),F,12,.033)
        else:
            tube(elbow,wrist,[(-.11,.059),(.064,.064),(.116,.059),(.201,.064),(.75,.052),(.90,.049),(.98,.051)],coat,F,12,.034)
            tube(elbow,wrist,[(.94,.049),(1.036,.045)],PAPER if suit else coat,F,10)
            if role=='kimono':
                x,y,z=elbow
                a,b,c=wrist
                loft([(z-.227,.072,.112,(x+a)*.5,(y+b)*.5),(z-.184,.078,.120,(x+a)*.5,(y+b)*.5),
                      (z+.015,.079,.107,x*.9,y)],coat,F,12,.02)
        hand=mix(elbow,wrist,1.18)
        if holding:
            hand=(.137,lean-.337,sh+.041)
        tube(wrist,hand,[(-.22,.028),(.65,.037),(1.12,.035)],skin,S,8)
        ell(hand,(.032,.045,.040),skin,S,9)
        x,y,z=hand
        curl=holding or (bag and s==1)
        for j in range(4):
            d=.018*(j-1.5)
            p=(x+.005*s,y+d,z-.011)
            q=(x-.011*s,y+d-.003,z-(.024 if curl else .048)+.005*abs(j-1))
            rod(p,q,.010,skin,S,6,.008)
        rod((x-s*.012,y-.020,z+.022),(x-s*.024,y-.039,z-.010),.012,skin,S,6,.009)
        if role in ('clerk','teacher','writer') and s==-1 and seed%4==1:
            # A folded stock list or ledger held across the waist.
            with at((x,y-.013,z+.012),-.27):
                box((0,-.008,.059),(.134,.022,.182),'6b4731',F)
                box((0,-.020,.059),(.124,.006,.174),'dfd5b9',F)
                for j in range(5):
                    box((.005,-.024,.073+j*.009),(.084,.0014,.0017),'7a7160',F)
                box((-.060,-.024,.059),(.013,.007,.183),'553b2c',F)
        if bag and s==1:
            _bag((x,y,z-.012),suit or role=='student',rng.choice(['5b3b29','442e20','3b2a25']))

def cart(seed=0):
    """Two-wheel wooden freight barrow with iron tyres, parked, +X."""
    rng=Random(43*seed)
    wood=rng.choice(['885d38','825637','775535'])
    tire='4d4940'
    rod((0,-.614,.39),(0,.614,.39),.035,tire,M,10)
    for s in (-1,1):
        y=s*.527
        def rim(t,r):
            return (r*cos(t),y,.390+r*sin(t))
        for i in range(36):
            a=TAU*i/36
            b=TAU*(i+1)/36
            beam(rim(a,.361),rim(b,.361),.060,.038,wood,W)
            beam(rim(a,.385),rim(b,.385),.064,.010,tire,M)
            if i%3==0:
                rod(rim(a,.05),rim(a,.351),.021,tint(wood,1.1),W,6,.014)
        rod((0,y-.074,.39),(0,y+.074,.39),.078,wood,W,14)
        rod((0,y+s*.055,.39),(0,y+s*.078,.39),.08,tire,M,14)
        rod((0,y+s*.07,.39),(0,y+s*.101,.39),.028,INK,M)
        beam((-.709,s*.330,.457),(.637,s*.310,.457),.067,.086,wood,W)
        beam((.630,s*.310,.457),(1.337,s*.290,.693),.067,.086,wood,W)
        rod((1.31,s*.29,.69),(1.523,s*.284,.715),.028,tint(wood,.86),W)
        beam((.489,s*.315,.457),(.554,s*.324,.004),.042,.051,wood,W)
        beam((.190,s*.32,.456),(.548,s*.324,.231),.028,.033,wood,W)
        for k in range(3):
            box((-.019,s*.413,.593+k*.082),(1.313,.030,.078),tint(wood,rng.uniform(.89,1.17)),W)
            box((k*.62-.642,s*.437,.641),(.045,.026,.295),wood,W)
            for j in range(2):
                rod((k*.62-.642,s*.446,.599+j*.131),(k*.62-.642,s*.456,.599+j*.131),.008,tire,M,5)
    for i in range(8):
        box((-.599+i*.166,0,.525),(.162,.847,.047),tint(wood,rng.uniform(.92,1.14)),W)
    for i in range(3):
        box((-.659,0,.593+i*.082),(.035,.819,.078),wood,W)
    if seed%3==0:
        return
    if seed%3==1:
        for i in range(2):
            for j in range(2):
                with at((i*.57-.292,j*.37-.185,.551)):
                    for k in range(3):
                        box((0,0,.053+.103*k),(.551,.36,.100),rng.choice(['a47f56','b58c5b','b2956d']),W)
                    for s in (-1,1):
                        box((s*.190,0,.155),(.043,.378,.332),'85704f',W)
    else:
        for k in range(2):
            for j in range(3-k):
                with at((k*.205+j*.404-.417,.008,.681+.192*k),rng.uniform(-.08,.08)):
                    cloth=rng.choice(['b59d73','c9b789','b5a381'])
                    phase=rng.random()*6
                    # Filled sacks flatten on the bed. Gathering toward the
                    # single knotted end increases the depth of the folds.
                    rings=[]
                    for y,w,h,fold in [(-.373,.042,.031,.17),(-.325,.139,.082,.105),
                                        (-.256,.184,.122,.051),(-.118,.213,.135,.037),
                                        (.065,.215,.143,.043),(.239,.192,.122,.041),
                                        (.304,.175,.106,.034),(.347,.149,.078,.061),
                                        (.357,.119,.039,.092)]:
                        ring=[]
                        for i in range(16):
                            t=TAU*i/16
                            q=1+fold*(cos(5*t+phase+y)+.69*sin(7*t+1.4*y))
                            ring.append((w*cos(t)*q,.89*y,-h*sin(t)*q+.015*cos(4*y+phase)))
                        rings.append(ring)
                    _mesh(rings,cloth,B)
                    rod((0,-.329,.002),(0,-.341,.003),.039,'82613b',B,10,.032)
                    rod((0,-.341,.003),(.009,-.367,.012),.025,cloth,B,10,.042)
                    for side in (-1,1):
                        curve([r[0 if side==1 else 8] for r in rings],.004,tint(cloth,.75),B,4)
