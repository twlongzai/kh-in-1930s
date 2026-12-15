"""Takao harbour. Local origins at vessel waterline or on the quay surface.
Dimensions in metres. See refs/港灣與工業.md for the evidence and approximations.
"""
from math import pi, sin, cos, sqrt
from random import Random
from geo import at, box, beam, rod, ell, tri, quad

iron, rail, soot, coal, chalk, ochre, teak, oil, rope, pane = (
    '494441','726b5f','282927','24272a','ddd6c1','b88b56','916746','493b30','826c50','35434a')
M,W,F='metal','wood','fabric'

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

def _guard(a,b,c=chalk):
    num=max(1,round(sqrt(sum((p-q)**2 for p,q in zip(a,b)))/1.65))
    for k in range(num+1):
        x,y,z=[p+(q-p)*k/num for p,q in zip(a,b)]
        _post(x,y,z,.86,.027,c,n=5)
    for h in (.41,.86):
        _line((*a[:2],a[2]+h),(*b[:2],b[2]+h),.022,c)

def _form(L,B,H,small=False,paint=coal):
    # Waterlines lofted across transverse stations. Bow flares above water.
    ss=[(-1,.018,.70),(-.986,.183,.71),(-.94,.427,.56),(-.86,.711,.36),
        (-.76,.855,.20),(-.62,.959,.08),(-.46,.998,.02),(-.27,1,0),
        (.0,1,0),(.28,1,.02),(.5,.986,.05),(.66,.907,.13),(.78,.735,.31),
        (.87,.51,.53),(.935,.269,.77),(.98,.086,.99),(1,.008,1.10)]
    scale=.26 if small else 1
    levels=[(-2,.28,'6e3d30'),(-.5,.88,'974333'),(.13,.953,'764334'),
            (.28,.967,paint),(H/scale-.21,1,'bcb09b' if not small else '957554'),
            (H/scale-.12,1,paint),(H/scale,1,teak)]
    def pt(i,j,s):
        fx,fy,cam=ss[i]
        z,r,_=levels[j]
        return (L*.5*fx*(1-(1-r)*abs(fx)**3*.42),s*B*.5*r*fy,scale*(z+cam*(j/6)**2))
    for i in range(len(ss)-1):
        a,b,c,d=pt(i,6,-1),pt(i+1,6,-1),pt(i+1,6,1),pt(i,6,1)
        quad(a,b,c,d,'87684b' if small else '90785e',W)
        for s in (-1,1):
            for j in range(6):
                vv=[pt(i,j,s),pt(i+1,j,s),pt(i+1,j+1,s),pt(i,j+1,s)]
                if s>0: vv.reverse()
                quad(*vv,levels[j][2],W if small else M)
            x,y,z=pt(i,6,s)
            u,v,w=pt(i+1,6,s)
            h=.105 if small else (.72 if i in (0,1,2,3,4,11,12,13,14,15) else .28)
            beam((x,y,z+h/2),(u,v,w+h/2),.066 if small else .095,h,paint,W if small else M)
            _line((x,y,z+h),(u,v,w+h),.04 if small else .065,teak if small else iron)
            if not small and 5<=i<=10:
                _guard((x,y,z+.17),(u,v,w+.17),iron)
    for i in [0,len(ss)-1]:
        for j in range(6):
            quad(pt(i,j,-1),pt(i,j,1),pt(i,j+1,1),pt(i,j+1,-1),levels[j][2],M)

def _hatch(x,h,l):
    box((x,0,h+.30),(l,5.45,.62),'423934',M)
    box((x,0,h+.65),(l+.15,5.62,.14),'9b9077',F)
    for y in (-2.68,2.68):
        box((x,y,h+.735),(l+.2,.10,.08),teak,W)
    for k in range(1,6):
        box((x+l*(k/6-.5),0,h+.735),(.08,5.54,.08),oil,W)

def _deckhouse(x,w,d,z,h,windows):
    box((x,0,z+h/2),(w,d,h),chalk,M)
    box((x,0,z+h),(w+.58,d+.58,.14),'c9bfac',M)
    box((x,0,z+h+.09),(w+.44,d+.44,.055),'968269',W)
    for s in (-1,1):
        for i in range(windows):
            xx=x+w*((i+.5)/windows-.5)
            if i==1 and h>2.1:
                box((xx,s*(d/2+.026),z+1),(.83,.08,1.93),teak,W)
            box((xx,s*(d/2+.07),z+h-.77),(.71,.08,.67),oil,W)
            box((xx,s*(d/2+.12),z+h-.77),(.59,.038,.55),pane,'glass')
        for i in range(6):
            y=d*((i+.5)/6-.5)
            box((x+s*(w/2+.018),y,z+h-.72),(.066,d/6-.16,.73),oil,W)
            box((x+s*(w/2+.06),y,z+h-.72),(.03,d/6-.27,.61),pane,'glass')
        _guard((x-w/2-.22,s*(d/2+.22),z+h+.1),(x+w/2+.22,s*(d/2+.22),z+h+.1))
    _guard((x+w/2+.21,-d/2-.22,z+h+.1),(x+w/2+.21,d/2+.22,z+h+.1))

def _derrick(x,h):
    top=(x,0,h+17.5)
    rod((x,0,h),top,.22,ochre,M,12,.095)
    for side in (-1,1):
        _line(top,(x-4,4.7*side,h),.036,iron,.16)
        _line((x,0,h+14),(x+5,side*4.23,h),.027,iron,.13)
        for t in (-1,1):
            p=(x,side*.38,h+1.91)
            q=(x+t*9.2,side*(3.35 if t==1 else 2.8),h+(8 if t==1 else 10))
            rod(p,q,.145,ochre,M,9,.103)
            _line(q,(x,0,h+13.8),.033)
            _line(q,(x+.8*t,side*.96,h+.65),.027)
            _line(q,(q[0],q[1],q[2]-1.25),.026)
            _post(q[0],q[1],q[2]-1.53,.3,.1)
            _post(x+1.52*t,side*.85,h,.83,.36)
    for z in (1.7,2.3,13.7,14.0):
        _post(x,0,h+z,.16,.26)
    for v in (12.7,15.5):
        rod((x,-2.2,h+v),(x,2.2,h+v),.062,ochre,M)
        for s in (-1,1):
            _line((x,2.2*s,h+v),top,.014)
            _line((x,2.2*s,h+v),(x,s*2.9,h+1),.016)

def steamer(seed=0):
    """Riveted coastal steamer with derricks. Bow +X, centre at waterline."""
    h=3.65
    paint=(coal,'343735','272e34')[seed%3]
    _form(75,11,h,False,paint)
    for s in (-1,1):
        for k in range(-11,12):
            x=k*1.50
            y=s*(5.417-max(0,abs(x)-10)*.002)
            rod((x,y,2.68),(x,y+s*.095,2.68),.169,'89857b',M,10)
            rod((x,y+s*.094,2.68),(x,y+s*.111,2.68),.127,'151917',M,10)
        for x in (-24.7,24.7):
            _post(x,s*4.22,h+.09,.62,.19)
            _post(x,s*4.22,h+.63,.09,.235)
        for x in (-15.9,-10.5,-5.1,.3,5.7,11.1,16.5):
            # Vertical plating seams follow the outward rake of the topsides.
            _line((x,s*5.331,.38),(x,s*5.43,2.52),.018,'443c34')
        for x in (1.44,3.02,4.41):
            _post(x,s*4.23,6.28,2.23,.045,chalk,n=6)
            _post(x,s*3.52,8.61,2.23,.045,chalk,n=6)
        box((4.85,s*4.56,8.79),(.58,.28,.52),oil,W)
        _post(4.85,s*4.56,9.045,.24,.112,'804234' if s>0 else '39605b',n=8)
        for x in (-8.29,-1.94,4.14):
            y=s*(4.2 if x<0 else 4.46)
            for i in range(16):
                a=i*pi/8;b=a+pi/8
                _line((x+.31*cos(a),y,6.77+.31*sin(a)),(x+.31*cos(b),y,6.77+.31*sin(b)),.075,
                      'c99e78' if i%4 else chalk)
        # Open bridge wing braces and a low, timber-capped rail.
        for x in (1.27,2.98,4.74):
            beam((x,s*4.01,5.43),(x,s*4.275,6.26),.11,.124,'ab9a82',M)
        _line((-.8,4.59*s,9.39),(4.96,4.59*s,9.39),.046,teak)
        # Two lifeboats hanging from the davits beside the funnel.
        for x in (-8.7,-3.1):
            _post(x,s*3.5,6.1,3.3,.086,chalk)
            rod((x,s*3.5,9.4),(x,s*4.66,9.95),.082,chalk,M)
            _line((x,s*4.66,9.95),(x,s*4.66,8.34),.038)
        with at((-5.9,s*4.62,7.70)):
            _form(6.6,1.83,.55,True,'d8cdbb')
            for x in (-1.8,-.9,0,.9,1.8):
                box((x,0,.63),(.21,1.48,.09),'bba284',W)
    _deckhouse(-2.7,16,8,h,2.49,12)
    _deckhouse(2.06,5.8,8.74,6.25,2.20,5)
    _deckhouse(2.75,3.9,6.72,8.55,2.12,4)
    # The NCPI ship has a solid bridge front with pale lifebuoys.
    # No company emblems, name or registry can be assigned to this composite.
    box((5.18,0,9.015),(.107,9.21,.85),'bfb9a7',M)
    for y in (-3.61,-1.28,1.28,3.61):
        for i in range(24):
            a,b=i*pi/12,(i+1)*pi/12
            _line((5.291,y+.29*cos(a),9.025+.29*sin(a)),
                  (5.291,y+.29*cos(b),9.025+.29*sin(b)),.073,
                  '97856b' if i%6==0 else 'e6e1cd')
    _hatch(11,h,7.34)
    _hatch(25.5,h+.18,6.45)
    _hatch(-24.25,h+.12,6.20)
    _hatch(-13.58,h,4.1)
    _derrick(18,h)
    _derrick(-18,h)
    for x in (-18,18):
        _line((x,0,h+17.48),(35 if x>0 else -35,0,h+.98),.026,iron,.31)
    for y in (-.09,.09):
        _line((-18,y,h+17.45),(18,y,h+17.45),.024,iron,.58)
    # Use the dark stack and a single pale band in the NCPI photograph.
    # Neither the original paint colour nor the identity of this ship is known.
    for z,t,r,c in [(6.25,.67,1.62,iron),(6.92,3.94,1.33,'393938'),
                    (10.86,.65,1.33,'cec7b6'),(11.51,2.35,1.33,coal),(13.86,.19,1.39,soot)]:
        _post(-4,0,z,t,r,c,n=24)
    _post(-4,0,14.05,.024,1.23,'10100f',n=24)
    for x in (-7.6,-1.81):
        for s in (-1,1):
            y=s*2.29
            _post(x,y,6.1,2.65,.34,'c2b399')
            ell((x,y,8.75),(.35,.35,.35),'c2b399',M,10)
            rod((x,y,8.75),(x+.68,y,8.75),.34,'c2b399',M,12,.55)
            rod((x+.68,y,8.75),(x+.70,y,8.75),.487,'713d33',M,12)
            _line((-4,0,13.44),(x,y*1.39,6.33),.026)
    for s in (-1,1):
        for j in range(7):
            x=31.66+j*.56
            y=s*(2.89-.396*j)
            _post(x,y,4.11+j*.038,1.25,.046,iron,n=6)
            if j<6: _line((x,y,5.36+j*.038),(x+.56,y-s*.396,5.398+j*.038),.045,iron)
        # Lines to the forecastle and flared hawse pipes.
        rod((32.9,1.77*s,2.7),(33.15,2.44*s,2.7),.327,iron,M,12)
        rod((33.15,2.44*s,2.7),(33.159,2.456*s,2.7),.241,'151719',M,12)
    if seed%2:
        for x in (-33,-30,-27):
            for s in (-1,1): _post(x,s*2.21,4.17,2.37,.043,teak,n=6)
        for s in (-1,1):
            quad((-33.2,2.41*s,6.49),(-26.8,2.41*s,6.49),(-26.8,0,6.95),(-33.2,0,6.95),'bcab91',F)
    for x in (31,-31):
        _post(x,0,h+.23,1.15,.52)
        _post(x,0,h+1.38,.13,.70)
        for s in (-1,1):
            _line((x,s*.6,h+.84),(x*1.087,s*1.23,h+.65),.089)

def moor(distance=7.,offset=0.):
    for s in (-1,1):
        # Quay bollards repeat every 12.5 m. Pick the closest to each end of the hull.
        post=offset+6.25+12.5*round((31.25*s-offset-6.25)/12.5)
        for dx in (-.08,.08):
            guide=(25*s+dx,5.03,4.66)
            _line((24.7*s+dx,4.22,4.19),guide,.052,rope)
            # Separate hawsers run over adjacent fairleads. The slack line droops
            # below the taut one, showing the individual laid strands as it bends.
            end=(post+dx,distance+.48,1.93)
            slack=.23 if dx>0 else .47
            _line(guide,end,.049,'695341',slack)
            for strand in (0,pi):
                p=guide
                for k in range(1,84):
                    t=k/83
                    u=2*pi*13*t+strand
                    q=(guide[0]*(1-t)+end[0]*t+.012*cos(u),
                       guide[1]*(1-t)+end[1]*t+.043*cos(u),
                       guide[2]*(1-t)+end[2]*t-4*slack*t*(1-t)+.041*sin(u))
                    _line(p,q,.013,'91775a')
                    p=q

def fishing(seed=0):
    rng=Random(seed)
    L=rng.uniform(11.4,14.8)
    c=rng.choice(['694735','3d4740','523d2d','2f4142'])
    if seed in (0,6):
        # Open boat and two long sweeps in front of the works, NCL 002417468.
        # Retain the waterline and animation pivot. Stow the oars inboard.
        _form(8.22,1.97,.52,True,c)
        for j in range(-3,4):
            box((j*.86,0,.589),(.186,1.74-.047*j*j,.086),teak,W)
        for s in (-1,1):
            for j in (-1,1):
                rod((j*1.72,s*.82,.54),(j*1.72,s*.82,.78),.046,oil,W,8)
            rod((-2.35,s*.447,.69),(2.49,s*.59,.69),.049,'a2835f',W,9)
            beam((-2.98,s*.426,.68),(-2.27,s*.448,.69),.182,.059,'917252',W)
        return
    _form(L,3.03,.81,True,c)
    for j in range(-4,6):
        box((.82*j,0,.858),(.16,2.6-.034*j*j,.092),teak,W)
    for s in (-1,1):
        for j in (-3,0,3):
            _post(j,s*1.32,.8,.49,.064,oil)
        rod((-4,s*.8,1.12),(1,s*1.52,1.37),.043,'b99260',W,7)
        rod((-4,s*.8,1.12),(-4.59,s*.72,1.08),.113,'977044',W,7,.073)
        for x in (-1.8,-3.83):
            _post(x,s*1.09,.8,1.49,.045,oil)
        canvas=('927556','978a72','aa9973')[seed%3]
        for j in range(5):
            f=j/5
            g=(j+1)/5
            def cpt(x,t):
                return (x,1.19*s*t,2.22+.48*(1-t*t))
            quad(cpt(-4.2,f),cpt(-1.52,f),cpt(-1.52,g),cpt(-4.2,g),canvas,F)
    for x in (-1.8,-3.83):
        beam((x,-1.1,2.2),(x,1.1,2.2),.07,.07,oil,W)
    for x in (0,.83,1.66):
        ell((x,-.54,1.06),(.46,.66,.28),'6d6550',F,7)
        for i in range(4):
            ell((x-.27+.19*i,-.81,1.3),(.08,.11,.071),'ba925f',W,6)
    for s in (-1,1):
        x=-3.14
        for i in range(8):
            y=s*(.09+i*.14)
            _line((x,y,2.68-.48*(y/1.19)**2),(x,y+.14*s,2.68-.48*((y+.14*s)/1.19)**2),.027,oil)
    for x in (3.07,3.71):
        rod((x,.16,.95),(x,.16,1.38),.261,'996732','straw',10,.31)
        rod((x,.16,1.379),(x,.16,1.386),.26,oil,W,10)
        for z in (.98,1.18,1.351):
            rod((x,.16,z),(x,.16,z+.028),.277+(z-.98)*.11,'644129',W,10)
    if seed%3:
        rod((2.3,0,.85),(2.19,0,8.91),.099,'af885a',W,9,.051)
        for s in (-1,1):
            _line((2.2,0,8.55),(.13,s*1.39,1.03),.016,rope,.09)
        _line((2.2,0,8.65),(L*.47,0,1.14),.022,rope,.12)
        rod((2.27,.06,2.88),(-3.7,.06,3.27),.063,teak,W)
        rod((2.22,.06,3.02),(-3.57,.06,3.41),.125,'bbac8f',F)
        _line((2.2,0,8.65),(-3.7,.06,3.27),.017,rope,.07)

def _crate(x,y,z,rng):
    tone=rng.choice(['af8356','ac885d','a67e57','bc9d71','9f7f57'])
    trim=rng.choice(['876440','926c46','886948'])
    with at((x,y,z),rng.uniform(-.058,.058)):
        box((0,0,.377),(1.18,.821,.73),tone,W)
        for t in (-1,1):
            for h in (.066,.688):
                box((0,t*.425,h),(1.22,.054,.106),trim,W)
            for side in (-1,1):
                box((t*.546,side*.427,.377),(.106,.059,.56),trim,W)
            box((t*.42,0,.748),(.112,.869,.041),trim,W)
            beam((-.493,t*.449,.12),(.493,t*.449,.643),.047,.091,trim,W)
            box((t*.598,0,.373),(.039,.84,.103),trim,W)
            beam((t*.617,-.393,.069),(t*.617,.393,.691),.049,.097,trim,W)
            box((t*.625,-.286,.564),(.028,.133,.094),'bfb08d',F)
            for pos in (-.513,.513):
                box((pos,t*.462,.374),(.032,.021,.747),iron,M)
        for off in (-.23,0,.23):
            box((0,off,.745),(1.145,.012,.008),oil,W)

def _cargo(x,y,rng,kind):
    with at((x,y,0),rng.uniform(-.055,.055)):
        vrng=Random(str((round(x,2),round(y,2))))
        if kind==0:
            plan=vrng.choice(((1,1,2,3,0,1),(2,1,3,2,1,1),(2,1,2,2,2,1),
                               (0,1,1,1,1,2),(3,2,2,2,2,2),(1,2,2,3,2,3)))
            for j in range(3):
                for k in range(2):
                    for layer in range(plan[2*j+k]):
                        _crate(1.32*(j-1),.99*(k-.5),.771*layer,vrng)

        elif kind==1:
            # Bundled bean cake discs, horizontal in piles and some upright.
            for j in range(4):
                for k in range(2):
                    x,y=.92*(j-1.5),.91*(k-.52)
                    for n in range(rng.randint(2,7)):
                        cx=x+rng.uniform(-.032,.032)
                        cy=y+rng.uniform(-.032,.032)
                        z=.208*n
                        rod((cx,cy,z),(cx,cy,z+.204),.405,rng.choice(['a38456','b29061','8f734d']),'straw',12,.39)
                        rod((cx,cy,z+.088),(cx,cy,z+.109),.41,'735436','straw',12)
        elif kind==2:
            summit=vrng.randrange(1,4)
            for j in range(4):
                for k in range(3):
                    base=((j-1.5)*.86,(k-1)*.575)
                    for i in range(max(1,vrng.randrange(4,7)-abs(j-summit)-abs(k-1))):
                        ell((base[0]+vrng.uniform(-.076,.076),base[1]+vrng.uniform(-.059,.059),.142+.231*i),
                            (.477,.329,.164),vrng.choice(['c5b191','b8a080','b89f73','a08e6e']),F,8,vrng.uniform(-.21,.21))
        else:
            for j in range(3):
                for k in range(2):
                    x,y=(j-1)*.87,(k-.5)*.83
                    if (j+k)%3==1 and vrng.random()<.43: continue
                    tone=vrng.choice(['775039','846248','967153','906844'])
                    for zz,hh,r,t in ((0,.27,.31,.356),(.27,.41,.356,.356),(.68,.27,.356,.31)):
                        rod((x,y,zz),(x,y,zz+hh),r,tone,W,20,t)
                    for z,r in ((.05,.335),(.26,.37),(.66,.37),(.85,.344)):
                        _post(x,y,z,.049,r,iron,n=20)
                    _post(x,y,.948,.028,.316,oil,n=20)
                    rod((x,y,.975),(x,y,.984),.291,tone,W,20)
                    for u in (-.171,-.054,.054,.171):
                        box((x+u,y,.985),(.007,2*sqrt(.29**2-u**2),.003),oil,W)
                    _post(x+.16,y+.03,.987,.03,.032,oil,n=7)
            _crate(1.95,-.22,0,rng)

def _crane():
    # Lattice runway, shore portal and diagonal bracing; the long truss bears on
    # the seaward columns and on the inland legs beside the transit shed.
    c='504e47'
    edge='635e4e'
    def strut(a,b,w=.094): beam(a,b,w,w,c,M)
    for s in (-1,1):
        x=1.23*s
        for y in (1.39,9.37):
            box((x,y,.24),(.89,.86,.48),'837d6e','concrete')
            box((x,y,.56),(.74,.74,.23),iron,M)
            for side in (-1,1):
                xx=x+side*.217
                strut((xx,y,.61),(xx,y,10.05),.146)
                for i in range(10):
                    z=.68+i*.89
                    strut((xx,y,z),(x-side*.217,y,z+.89),.044)
            for z in (1,3,5,7,9,9.73):
                box((x,y,z),(.63,.216,.156),edge,M)
            strut((x,y,7.2),(x,y+(-2.4 if y>5 else 2.4),9.87),.128)
            strut((x,y,7.2),(-x*.14,y,9.87),.116)
        for z in (9.9,11.48):
            box((x,.6,z),(.21,18.42,.226),c,M)
        for i in range(13):
            y=-8.61+1.414*i
            strut((x,y,9.87),(x,y,11.45))
            strut((x,y,9.87 if i%2 else 11.45),(x,y+1.414,11.45 if i%2 else 9.87))
        strut((x,1.39,11.54),(x,1.39,14.82),.141)
        strut((x,1.39,14.81),(x,-7.38,11.48),.093)
        strut((x,1.39,14.81),(x,8.22,11.48),.093)
        strut((x,1.39,14.81),(x,3.12,11.48))
        strut((x,1.39,14.81),(x,-.42,11.48))
    for y in (1.39,9.37):
        for j in range(5):
            z=.67+j*1.84
            strut((-1.2,y,z),(1.2,y,z+1.84),.064)
            strut((1.2,y,z),(-1.2,y,z+1.84),.064)
            strut((1.2,y,z),(-1.2,y,z),.102)
    for i in range(14):
        y=-8.61+i*1.414
        box((0,y,9.88),(2.62,.168,.178),c,M)
        box((0,y,11.48),(2.62,.125,.125),c,M)
        if i<13: strut((1.21*(-1)**i,y,9.9),(-1.21*(-1)**i,y+1.414,9.9),.069)
    box((0,1.39,14.76),(2.63,.19,.175),c,M)
    # Glazed hoist cab and suspension lines.
    box((0,-.64,12.08),(1.92,2.26,1.02),'877969',M)
    box((0,-.64,13.01),(1.86,2.19,.88),pane,'glass')
    box((0,-.64,13.56),(2.25,2.56,.182),c,M)
    for s in (-1,1):
        for v in (-1,0,1):
            box((s*.925,-.64+1.09*v,13.02),(.086,.082,1.01),edge,M)
    box((0,-3.38,9.51),(1.68,1.4,.49),iron,M)
    for s in (-1,1):
        _line((.44*s,-3.38,9.57),(.16*s,-3.38,6.39),.036)
    rod((-.23,-3.38,6.34),(.23,-3.38,6.34),.225,iron,M)
    _line((0,-3.38,6.33),(0,-3.29,6.10),.052)
    for i in range(10):
        t,u=(i/10-.2)*pi*1.5,((i+1)/10-.2)*pi*1.5
        _line((0,-3.38+.163*cos(t),5.975-.163*sin(t)),(0,-3.38+.163*cos(u),5.975-.163*sin(u)),.046)
    for x in (-.32,.32):
        _line((x,1.11,.27),(x,1.11,11.59),.044)
    for j in range(34):
        _line((-.32,1.11,.49+.33*j),(.32,1.11,.49+.33*j),.023)

def _covered_wagon():
    # One unmarked van. Curved roof and sliding side doors after the NCPI
    # waterfront photograph and Lafayette lw0149. No exact car type is implied.
    box((0,0,.853),(7.10,2.19,.226),soot,M)
    for s in (-1,1):
        box((3.61*s,0,.838),(.13,2.25,.237),iron,M)
        box((3.75*s,0,.803),(.39,.176,.198),soot,M)
        x=s*2.02
        rod((x,-.925,.4035),(x,.925,.4035),.077,iron,M,12)
        for v in (-1,1):
            y=v*.5335
            rod((x,y-.058,.4035),(x,y+.058,.4035),.38,iron,M,24)
            rod((x,y-v*.065,.4035),(x,y-v*.048,.4035),.395,soot,M,24)
            box((x,.858*v,.473),(.356,.186,.299),iron,M)
            for j in range(3):
                box((x,.85*v,.64+j*.035),(1.09-j*.13,.103,.032),soot,M)
        box((0,s*1.036,.712),(7.06,.113,.216),soot,M)
        for j in range(14):
            z=1.044+.155*j
            box((0,s*1.091,z),(7.052,.081,.151),'514135',W)
            box((3.51*s,0,z),(.085,2.16,.151),'4a3a30',W)
        for j in (-3.486,-2.25,-1.08,1.08,2.25,3.486):
            box((j,s*1.14,2.04),(.098,.056,2.18),soot,M)
        box((0,1.171*s,2.03),(2.146,.048,2.148),'392e29',W)
        for j in (-1,1):
            box((j*.991,s*1.20,2.03),(.081,.041,2.149),iron,M)
            box((0,s*1.207,2.03+j*.982),(2.177,.068,.091),iron,M)
        box((0,s*1.174,3.132),(4.52,.167,.071),soot,M)
        box((.83*s,s*1.244,1.86),(.037,.058,.351),rail,M)
    def arch(x,y):
        return (x,y,3.405-.174*y*y)
    for j in range(12):
        a=(j-6)*.205
        b=a+.205
        quad(arch(-3.665,a),arch(3.665,a),arch(3.665,b),arch(-3.665,b),'44423e',M)
        for x in (-3.535,3.535):
            quad((x,a,3.12),(x,b,3.12),arch(x,b),arch(x,a),'493b31',W)

def quay(seed=0):
    """Centred on the water edge. 25 m across, 10 m inland. Rails centred at Y=5."""
    rng=Random(seed+1919)
    # Semi-buried sleepers as in 高雄港岸壁運輸作業. Leave the ground
    # under the lift level and keep the near railheads at their original Z.
    for i in range(36):
        x=(i-17.5)*25/36
        if seed!=96 or abs(x)>5.7:
            box((x,5,-.055),(.195,1.885,.104),('81725d','8f826d','796f5f')[i%3],W)
        else:
            # Infill the walking strip between rails, expose just the ends.
            for s in (-1,1):
                box((x,5+s*.73,-.055),(.195,.425,.104),'897b66',W)
        for s in (-1,1):
            box((x,5+s*.589,-.002),(.156,.155,.014),'544b42',M)
            _post(x,5+s*.634,.004,.012,.022,iron,n=6)
    for y in (4.4665,5.5335):
        box((0,y,-.001),(25,.136,.014),'53493f',M)
        box((0,y,.009),(25,.032,.009),'55463e',M)
        box((0,y,.017),(25,.069,.013),'8c8679',M)
    if seed==87:  # one 25 m module west of the filmed lift, at X=-25
        with at((0,5,0)):
            _covered_wagon()
    for s in (-1,1):
        x=s*6.25
        box((x,.48,.063),(.71,.64,.13),iron,M)
        _post(x,.48,.09,.34,.17,soot,.212)
        _post(x,.48,.422,.102,.264,soot)
        for i in (-1,1):
            for j in (-1,1):
                _post(x+i*.265,.48+j*.22,.128,.044,.033,iron,n=6)
    for i in range(5):
        x=(i-2)*5+.83
        box((x,-.10,-.89),(.355,.22,1.81),'665444',W)
        for z in (-.31,-1.22):
            box((x,-.22,z),(.39,.047,.083),iron,M)
    if seed%4==1:
        _crane()
    else:
        if seed%3: _cargo(-.19,1.82,rng,seed%4)
    for i in (-1,1):
        _cargo(i*rng.uniform(7.37,9.47),2.06,rng,rng.randrange(4))
        _cargo(i*rng.uniform(4.15,6.25),8.37,rng,rng.randrange(4))
        if rng.random()>.36:
            _cargo(i*10.31,8.38,rng,rng.randrange(3))
    for i in range(3):
        radius=.314-.05*i
        for j in range(12):
            t=j*pi/6
            u=(j+1)*pi/6
            _line((3.66+radius*cos(t),.81+radius*sin(t),.027),(3.66+radius*cos(u),.81+radius*sin(u),.027),.027,rope)

def _window(x,y,z,w,h):
    box((x,y,z),(w,.095,h),'393732',W)
    box((x,y-.058,z),(w-.153,.031,h-.15),'485455','glass')
    for j in (-1,0,1):
        box((x+j*w*.235,y-.085,z),(.055,.063,h-.09),'66584a',W)
    for i in (-1,1):
        box((x,y-.085,z+i*h*.15),(w-.064,.07,.056),'736551',W)
    box((x,y-.12,z-h*.5),(w+.19,.26,.083),'b9ac95','concrete')

def _door(x,y,h,w,closed=True):
    box((x,y,h/2+.12),(w,.12,h),'272724','dark')
    for s in (-1,1):
        if closed or s==1:
            c='705341' if closed else '835b43'
            xx=x+s*w*.245
            box((xx,y-.09,.12+h*.5),(w*.493,.096,h-.015),c,W)
            for j in (-1,0,1):
                box((xx,y-.148,.13+h*(.5+.44*j)),(w*.488,.085,.12),'594131',W)
            for j in (-1,1):
                box((xx+j*.221*w,y-.159,.12+h*.5),(.095,.08,h),'614733',W)
            beam((xx-.219*w,y-.152,.11+.06*h),(xx+.219*w,y-.152,.11+.92*h),.089,.13,'604734',W)
            box((xx-.165*s*w,y-.25,1.21),(.062,.039,.292),soot,M)
    box((x,y-.156,h+.24),(w+.53,.25,.131),iron,M)

def _sheet(width,z0,z1,tint):
    # Vertical folds in thin zinc sheeting, as visible on the NCPI gable.
    # The pitch, gauge, overlap and colours are design estimates.
    n=round(width/.118)
    for k in range(n):
        a=width*(k/n-.5)
        b=width*((k+1)/n-.5)
        mid=(a+b)/2
        for x,y,u,v in ((a,0,mid,-.020),(mid,-.020,b,0)):
            quad((x,y,z0),(u,v,z0),(u,v,z1),(x,y,z1),tint,M)
    for z in (1.76,3.53,5.30,7.07):
        if z0<z<z1:
            box((0,-.022,z),(width,.024,.043),'757873',M)

def warehouse(seed=0):
    """Steel transit shed. NCPI 高雄港岸壁運輸作業, NCL 002417421."""
    c=('aaa99c','a5a69f','979994','b2b1a4')[seed%4]
    roof=('757875','787a74','727674','7c7d75')[seed%4]
    # Low loading sill, no brick wainscot or concrete parapet.
    box((0,7,.052),(25.92,14.11,.11),'786f62','stone')
    box((0,7,.109),(25.85,14.06,.014),'ada89b','plaster')
    box((0,7,8.04),(25.82,13.98,.08),iron,M)
    for s in (-1,1):
        # Gable ends and pitched metal roof. The low eaves clear the original
        # gutter fittings. Rooflights are externally modelled, not interior views.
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
        quad(slope(-13.16,0),slope(13.16,0),slope(13.16,7.3),slope(-13.16,7.3),roof,M)
        for j in range(-19,20):
            beam(slope(j*.687,0),slope(j*.687,7.3),.035,.053,rail,M)
        box((0,7+s*7.28,8.076),(26.36,.105,.152),iron,M)
        for x in (-13.16,13.16):
            beam(slope(x,0),slope(x,7.31),.11,.132,iron,M)
    box((0,7,9.73),(26.40,.24,.115),rail,M)
    for x in (-9.65,-3.215,3.215,9.65):
        box((x,7,9.73),(4.91,2.095,.32),iron,M)
        for side in (-1,1):
            a,b=7+side*1.099,7.
            quad((x-2.49,a,9.9),(x+2.49,a,9.9),(x+2.49,b,10.41),(x-2.49,b,10.41),'566668','glass')
            for j in range(-4,5):
                beam((x+j*.62,a,9.9),(x+j*.62,b,10.41),.055,.084,iron,M)
            u=x+side*2.49
            tri((u,5.901,9.9),(u,8.099,9.9),(u,7,10.41),roof,M)
        box((x,7,10.42),(5.08,.108,.082),iron,M)
    for xx in (-12.61,12.61):
        _post(xx,-.12,.061,8.01,.088,'736551')
        for z in (.3,2.31,4.45,6.4,7.93):
            _post(xx,-.12,z,.081,.115,iron)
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
                    _sheet(6.425,.113,8.18,c)
                _door(xx,-.047,3.61,4.12,(i+seed+side)%3!=0)
                # Metal shutters at the higher opening, not a row of office windows.
                box((xx,-.01,5.805),(2.31,.071,2.61),'292824','dark')
                for t in (-1,1):
                    u=xx+t*(1.71 if (i+side+seed)%3==1 else .576)
                    box((u,-.090,5.81),(1.146,.09,2.62),c,M)
                    for z in (4.55,5.17,5.8,6.43,7.07):
                        box((u,-.15,z),(1.135,.046,.057),rail,M)
                box((xx,-.119,7.212),(4.77,.12,.101),iron,M)
                if side==0:
                    box((xx,-.833,4.18),(6.39,2.30,.126),'7f7c70',M)
                    for t in (-1,0,1):
                        a=xx+2.39*t
                        beam((a,.02,3.47),(a,-1.65,4.10),.111,.13,iron,M)
                        box((a,-.87,4.044),(.134,2.12,.129),iron,M)
                    box((xx,-2.01,4.15),(6.41,.101,.21),rail,M)

def _mill(w,l,h,up,c,roof,front=True,closed=False):
    """Ridge running inland, near-white gables as seen across the water."""
    a=w/2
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
    _cargo(-16.81,2.54,rng,2)
    _cargo(16.19,2.54,rng,1)
    for u in (-9.84,7.46):
        for j in range(4):
            x=u+(j%2-.5)*.74
            y=.61+.65*(j//2)
            for i in range(rng.randint(1,3)):
                ell((x,y,.153+.243*i),(.418,.295,.177),'b39b75',F,8,rng.uniform(-.13,.15))
