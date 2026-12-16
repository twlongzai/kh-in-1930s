"""Small harbour craft modelled as planked working hulls.

The open boat and paired sweeps follow the factory postcard. Arrangement
of gear and longitudinal/transverse sections are inferred for the film.
The local origin stays on the waterline for the baked pitch and roll.
"""
from math import pi, tau, sin, cos
from random import Random

import geo as g
from bundles import bag
from hawser import INSHORE, painter

BOARD='775238'
DARK='463525'
PITCH='39332b'
CORD='8a7049'

# Fraction of half length, half breadth and rise above the deck.
SECTIONS=((-1.,.019,.197),(-.978,.264,.177),(-.94,.452,.145),
          (-.86,.709,.091),(-.76,.849,.046),(-.61,.952,.018),
          (-.47,.991,.006),(-.29,1.,0.),(0.,1.,0.),
          (.28,.996,.006),(.5,.977,.019),(.66,.903,.051),
          (.78,.747,.096),(.87,.537,.153),(.935,.317,.208),
          (.98,.114,.256),(1.,.012,.284))


def section(t):
    for i,((u,b,h),(v,d,k)) in enumerate(zip(SECTIONS,SECTIONS[1:])):
        if t<=v:
            a=max(0.,(t-u)/(v-u))
            def slope(j,c):
                first=SECTIONS[max(0,j-1)]
                last=SECTIONS[min(len(SECTIONS)-1,j+1)]
                return (last[c]-first[c])/(last[0]-first[0])
            def fair(f,l,c):
                return (f+(l-f)*a*a*(3-2*a)+(v-u)*a*(1-a)*((1-a)*slope(i,c)-a*slope(i+1,c)))
            return fair(b,d,1),fair(h,k,2)
    return SECTIONS[-1][1:]


def ring(centre,r,thickness,c,n=16):
    x,y,z=centre
    for i in range(n):
        a,b=tau*i/n,tau*(i+1)/n
        g.rod((x+r*cos(a),y+r*sin(a),z),(x+r*cos(b),y+r*sin(b),z),thickness,c,'straw',6)


def hamper(rng,x,y,z,big=False):
    """Open baskets with raised rims and bamboo staves."""
    r=.337 if big else .253
    h=.534 if big else .384
    with g.at((x,y,z),rng.random()*tau):
        g.rod((0,0,0),(0,0,.053),r*.83,DARK,'wood',20)
        for j in range(26):
            a,b=j*tau/26,(j+1)*tau/26
            shade=rng.choice(('86623a','88633a','98733d','78512e','a17a46'))
            g.quad((.83*r*cos(a),.83*r*sin(a),.021),(.83*r*cos(b),.83*r*sin(b),.021),
                   (r*cos(b),r*sin(b),h),(r*cos(a),r*sin(a),h),shade,'straw')
            if j%2:
                g.rod((.83*r*cos(a),.83*r*sin(a),0),(r*cos(a),r*sin(a),h),.009,'4e3a27','wood',5)
        for t in (.061,.299,.723,.954,1.):
            ring((0,0,t*h),r*(.846+.17*t),.012 if t<.9 else .016,'674427')
        if rng.random()<.69:
            p=(0,-r,h)
            for j in range(1,17):
                a=j*pi/16
                q=(.019*sin(a),-r*cos(a),h+.83*r*sin(a))
                g.rod(p,q,.014,CORD,'straw',6)
                p=q


def awning(rng,seed,centre,length,width,h):
    """Tied canvas hoops. Each textile panel has its own tension and scroll."""
    shade=rng.choice(('816948','847154','91785c','877861','a48e6c'))
    phase=rng.uniform(-pi,pi)
    bend=rng.uniform(.331,.537)
    slack=rng.uniform(.077,.168)
    ribs=4 if length>2.9 else 3
    from hawser import round_tube
    def roof(u,v):
        cell=(ribs-1)*u
        # A tight span and a slack one share the same rib positions.
        # Shift the low point toward the end with more spare canvas.
        bias=.082*sin(phase+4.8*u+v)*sin(pi*cell)**2
        wave=sin((cell+bias)*pi)**2*(.684+.28*cos(6.24*u+phase+v))
        t=abs(v)
        y=.5*width*v*(1.-.041*wave)
        z=h+bend*(1.-t*t)-wave*slack*(.50+.24*t)
        z+=wave*(.021*sin(16*v+phase+10*u)+.013*sin(33*u-4*v))+t*.023*cos(17*u+phase)
        return (centre+length*(u-.5),y,z+.081*u)
    n,m=(ribs-1)*20,15
    for i in range(n):
        a,b=i/n,(i+1)/n
        for j in range(-m,m):
            p,q,r,s=roof(a,j/m),roof(b,j/m),roof(b,(j+1)/m),roof(a,(j+1)/m)
            g.quad(p,q,r,s,shade,'fabric')
            if i%20==0 or i==n-1:
                end=(q,r) if i==n-1 else (p,s)
                g.rod(*end,.023,'715f49','straw',6)
                g.rod(*[(u,v,w-.039) for u,v,w in end],.033,DARK,'wood',7)
    for side in (-1,1):
        # The skirt is a continuous returned piece of fabric. Its lower
        # hem follows the turned edge with a little extra at one corner.
        def edge(u,t):
            x,y,z=roof(u,side)
            fold=sin(8*u+phase*side)
            tuck=.5+.5*cos(5.1*u+phase*side)
            slack=.069+.025*fold+.017*cos(15*u+phase)
            slack+=.026*tuck*sin(24*u+phase)+.055*u**8
            x+=.012*t*fold-.027*t*u**7
            y+=side*(.009*sin(t*pi)+.013*t*sin(23*u+side*phase))
            z-=t*slack
            return x,y,z
        for i in range(n+1):
            row=[edge(i/n,j/4.) for j in range(5)]
            if i:
                for j in range(4):
                    g.quad(prev[j],row[j],row[j+1],prev[j+1],shade,'fabric')
            prev=row
        round_tube(g,[edge(i/n,1.) for i in range(n+1)],.007,'70553c',7,'straw')
    for i in range(ribs):
        u=i/(ribs-1)
        x,_,z=roof(u,1.)
        g.beam((x,-width*.49,z-.081),(x,width*.49,z-.081),.063,.061,BOARD,'wood')
        for side in (-1,1):
            _,y,z=roof(u,side)
            a=(x,y*.942,.44)
            b=(x,y*.982,z-.018)
            g.rod(a,b,.039,DARK,'wood',9,.029)
            g.beam((x,y*.963,z-.416),(x,y*.67,z-.076),.047,.051,BOARD,'wood')
            g.rod((x,y,z),(x,y*.968,z-.39),.017,CORD,'straw',6)
            for j in range(4):
                ring((x,y*.974,z-.317-j*.024),.046,.011,CORD,9)
    if seed in (3,7):
        # A rolled skirt hangs from the canvas hoops. Fit each turn
        # normal to the local roll so its upper and lower edges both grip.
        stations=[roof(i/n,-1.) for i in range(n+1)]
        def rolled_radius(i):
            return .045+.0038*cos(i/n*15.-phase)+.002*sin(i/n*25.)
        round_tube(g,stations,rolled_radius,'76604a',16,'fabric')
        for j in range(ribs):
            k=3 if j==0 else min(j*20-2,n-3)
            p=stations[k]
            a,b,along=g.axes(stations[k-1],stations[k+1])
            r=rolled_radius(k)+.0028
            turns=[]
            for i in range(35):
                t=i*tau/16.+1.48
                radial=g.add(g.mul(a,r*cos(t)),g.mul(b,r*sin(t)))
                turns.append(g.add(g.add(p,radial),g.mul(along,(i-17)*.001)))
            round_tube(g,turns,.008,'54402e',7,'straw')


def hull(L,B,H,paint,rng,seed):
    """Station-faired hull with horizontal plank lands and an open cockpit."""
    stations=[u+(v-u)*j/4 for (u,*_),(v,*_) in zip(SECTIONS,SECTIONS[1:]) for j in range(4)]+[1.]
    side_count=6 if H>.6 else 4
    tone=tuple(bytes.fromhex(paint))
    colours=[tuple(c+rng.randrange(-1,2)+shift for c in tone) for shift in
             (rng.randrange(-6,8) for _ in range(side_count))]
    deck=.415*H
    def pt(t,side,z):
        w,h=section(t)
        r=max(.215,1.-.071*(1.-z)-2.03*min(0.,z)**2)
        return (.5*L*t*(1.-.287*(1-r)*abs(t)**3),
                side*.5*B*r*w,H*z+h*max(.0,z)**2)
    for i,(t,u) in enumerate(zip(stations,stations[1:])):
        for s in (-1,1):
            def qlevel(a,b,tint):
                p,q,r,l=pt(t,s,a),pt(u,s,a),pt(u,s,b),pt(t,s,b)
                if s==1:g.quad(l,r,q,p,tint,'wood')
                else:g.quad(p,q,r,l,tint,'wood')
            qlevel(-.59,-.19,'3f322a')
            qlevel(-.19,.079,'603628' if seed%2 else '643d2d')
            for j in range(side_count):
                a=.079+.857*j/side_count
                b=.079+.857*(j+1)/side_count
                qlevel(a,b,colours[j])
                g.rod(pt(t,s,b),pt(u,s,b),.006,'2c2c26','wood',5)
                if i%4==1:
                    a1=pt(t,s,b-.037)
                    g.rod(a1,(a1[0],a1[1]+.015*s,a1[2]),.011,'3a352c','metal',6)
            qlevel(.936,.974,'89684a')
            qlevel(.974,1.,paint)
            p,q=pt(t,s,1.),pt(u,s,1.)
            g.beam(p,q,.103,.084,'593d2d','wood')
            g.rod((p[0],p[1],p[2]+.053),(q[0],q[1],q[2]+.053),.033,'927355','wood',9)
            if seed in (2,3,4,9):
                g.beam(pt(t,s,.831),pt(u,s,.831),.044,.057,'514338','wood')
            # Allow the depth of the member at the narrows. A constant
            # fraction of the breadth leaves the frames outside the planking.
            if i%2==0 and abs(t)<.916:
                xx,yy,zz=pt(t,s,.415)
                inset=.081+.168*abs(t)**4
                g.beam((xx,yy-s*inset,zz),(p[0],p[1]-s*inset,p[2]-.022),
                       .087,.078,'6e4d34','wood')
                if i%6==0 and abs(t)<.787:
                    pin=(p[0],p[1]-s*inset,p[2]+.117)
                    g.beam((xx,yy-s*inset,zz),pin,.091,.089,'5d412e','wood')
                    g.rod((pin[0],pin[1]-.074,pin[2]-.055),(pin[0],pin[1]+.074,pin[2]-.055),.016,DARK,'metal',7)
        left,right=pt(t,-1,.415),pt(u,-1,.415)
        a,b=pt(t,1,.415),pt(u,1,.415)
        g.quad(left,right,b,a,'483626','wood')
        for j in range(13):
            def strip(a,b,k):
                y=B*(k/13-.5)
                return (a[0],max(a[1],min(y,b[1])),a[2]+.009)
            p,q=strip(left,a,j+.018),strip(right,b,j+.018)
            r,l=strip(right,b,j+.982),strip(left,a,j+.982)
            if p!=l or q!=r:
                g.quad(p,q,r,l,('876243','71553d','805d41','745840','856546')[j%5],'wood')
    wear=Random(941786+seed)
    for s in (-1,1):
        # Paint worn thin along the rubbing strake, torn grain at fasteners.
        for k in range(140):
            at=wear.uniform(-.856,.872)
            reach=wear.uniform(.001,.016)
            z=wear.choice((wear.uniform(.781,.939),wear.uniform(.116,.373)))
            gap=wear.uniform(.0026,.0163)
            def spot(t,v):
                xx,yy,zz=pt(t,s,v)
                return (xx,yy+s*.004,zz)
            tint=wear.choice(('775334','67482d','806347','43372a','564333','80614a'))
            g.tri(spot(at,z),spot(at+reach,z+.22*gap),spot(at+reach*.42,z+gap),tint,'wood')
    for t in (-1,1):
        a,b=pt(t,0,-.12),pt(t,0,1.)
        g.beam(a,(*b[:2],b[2]+.116),.119,.113,'67452e','wood')
        for s in (-1,1):
            edge=pt(t*.899,s,1.)
            g.beam(edge,b,.089,.08,'573823','wood')
    return deck


def fishing(seed,line):
    """Maintain the master scene's twelve ordered launch identities."""
    rng=Random(seed)
    L=rng.uniform(11.4,14.8)
    paint=rng.choice(('694735','3d4740','523d2d','2f4142'))
    pair=seed in (0,6)
    if pair:
        L,B,H=8.22,1.97,.52
    else:
        B,H=3.03,.81
    deck=hull(L,B,H,paint,rng,seed)
    if seed in INSHORE:painter(g,L,H)
    if pair:
        for j in range(-3,4):
            g.box((j*.86,0,.478),(.197,1.763-.038*j*j,.068),BOARD,'wood')
        for s in (-1,1):
            for j in (-1,1):
                g.rod((j*1.72,s*.82,.445),(j*1.72,s*.82,.767),.046,DARK,'wood',9)
            g.rod((-2.35,s*.447,.563),(2.49,s*.59,.563),.047,'957654','wood',10)
            g.beam((-2.98,s*.426,.556),(-2.27,s*.448,.563),.18,.053,'806347','wood')
        return
    for x in (-.365*L,-2.13,-.97,2.11,.362*L):
        breadth=section(2*x/L)[0]*B*.932
        g.box((x,0,.687),(.294,breadth,.073),'896647','wood')
        for side in (-1,1):
            g.beam((x,side*breadth*.351,deck),(x,side*breadth*.436,.661),.082,.073,DARK,'wood')
    for side in (-1,1):
        # Outboard fenders hang from the rail, with separate eyes and lashings.
        for x in ((-1.91,.72) if seed%2 else (-2.02,2.21)):
            y=section(2*x/L)[0]*B*.5*side
            for u in (-.052,.052):
                line((x+u,y*.939,.816),(x+u,y,.912),.013,CORD)
                line((x+u,y,.912),(x,y+side*.107,.65),.016,CORD)
            g.ell((x,y+side*.103,.519),(.099,.097,.213),'70533b','straw',14)
            for dz in (-.095,.056):ring((x,y+side*.103,.52+dz),.101,.014,DARK,12)
        # A sweep rests in saddles, rather than passing through the cargo.
        y=side*1.297
        for x in (-2.18,1.31):
            g.box((x,y,.723),(.109,.156,.565),DARK,'wood')
            g.box((x,y,1.018),(.13,.224,.061),BOARD,'wood')
            for h in (-1,1):g.rod((x,y+.084*h,1.),(x,y+.084*h,1.172),.024,DARK,'wood',7)
        g.rod((-3.92,y,1.092),(1.89,y,1.094),.044,'987450','wood',9,.049)
        g.beam((-4.53,y,1.093),(-3.72,y,1.092),.176,.044,'886542','wood')
        for x in (-2.18,1.31):
            for dx in (-.014,.014):
                g.rod((x+dx,y-.079,1.059),(x+dx,y+.078,1.153),.019,CORD,'straw',6)
    if seed not in (4,10):
        awning(rng,seed,-2.78+rng.uniform(-.29,.16),rng.uniform(2.43,3.27),2.261,rng.uniform(1.965,2.188))
    if seed in (3,8,9):
        # Low cargo at the foot of the mast. Pack crosswise against the
        # earlier bags. Twine and pinched seams are shared with the quay.
        for j in range(3):
            for i in range(2):
                bag(g,rng,(-.401+.81*i,-.669+.58*j,deck+.015),.083,1)
        for j in range(3):
            bag(g,rng,(.04,-.655+.601*j,deck+.187),.2,0)
        if seed==3:
            bag(g,rng,(-.137,.151,deck+.374),1.38,0)
    else:
        for x,y in ((-.42,-.584),(.352,-.468),(.14,.527)):
            hamper(rng,x,y,deck+.022,seed%2)
        for i in range(4):
            ring((1.18,-.194,deck+.065+.031*i),.276-.038*i,.031,CORD,20)
    for x,y in ((2.824,-.49),(3.416,.13)):
        hamper(rng,x,y,deck+.015,True)
    if seed%3:
        base=(2.3,0,deck)
        top=(2.19,0,8.41+rng.uniform(-.69,.792))
        g.box((2.3,0,deck+.214),(.323,.373,.483),DARK,'wood')
        g.rod(base,top,.098,'9f7752','wood',12,.047)
        for side in (-1,1):line(top,(.16,side*1.437,.887),.016,CORD,.083)
        line(top,(L*.477,0,1.06),.022,CORD,.104)
        g.rod((2.27,.059,2.933),(-3.716,.052,3.204),.061,BOARD,'wood')
        g.rod((2.226,.059,3.069),(-3.605,.052,3.339),.124,'9b886c','fabric',13)
        for i in range(9):
            x,z=2.11-i*.663,3.077+.031*i
            g.rod((x-.018,.057,z),(x+.018,.057,z),.135,'705941','straw',10)
        line(top,(-3.71,.056,3.209),.017,CORD,.073)
