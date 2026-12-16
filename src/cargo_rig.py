"""Shipboard standing and running rigging for the three ships alongside.

Distances follow the foot of each mast at the waterline datum. The bands,
saddles, shackles and hook lashings are reconstructions. The general
arrangement of separate mast bands follows W. Veysey Lang, 1909, p. 75.
"""
from math import sin, cos, pi, hypot, dist, atan2, ceil
import geo as g
from geo import rod, beam, add, sub, mul, norm, cross
from hawser import round_tube, smooth

BLACK='3d3933'
BRONZE='877052'
LIP='6a5948'
HEEL='4c4339'
WIRE='4b4640'
PIN='79644e'


def wire(a,b,r=.019,shade=WIRE,sag=0.):
    """Round, continuous sections on a shallow catenary approximation."""
    if not sag:
        rod(a,b,r,shade,'straw' if dist(a,b)>.66 else 'metal',9)
        return
    n=min(22,max(6,ceil(9*dist(a,b)**.21*sag**.32)))
    path=[]
    for i in range(n+1):
        t=i/n
        x,y,h=add(a,mul(sub(b,a),t))
        path.append((x,y,h-4*t*(1-t)*sag))
    round_tube(g,path,r,shade,9,'straw')


def _toward(a,b,d):
    return add(a,mul(norm(sub(b,a)),d))


def _pin(c,p,r=.016,width=.044):
    """Turned crosspin with a raised head and a keeper at the far end."""
    rod(add(c,mul(p,-width)),add(c,mul(p,width)),r,PIN,'metal',10)
    for s in (-1,1):
        rod(add(c,mul(p,s*(width-.003))),add(c,mul(p,s*(width+.008))),r*1.31,
            BRONZE if s<0 else LIP,'metal',12 if s<0 else 6,r*1.19)


def _joint(root,tip,scale=1.):
    """Two tapered ears on the collar carry a common transverse pin."""
    p=norm(cross((0,0,1),sub(tip,root)))
    if p==(0.,0.,0.):p=(1.,0.,0.)
    for s in (-1,1):
        dy=mul(p,s*.029*scale)
        beam(add(root,dy),add(tip,dy),.015*scale,.075*scale,HEEL,'metal')
        rod(add(tip,mul(p,.022*s*scale)),add(tip,mul(p,.037*s*scale)),
            .0375*scale,HEEL,'metal',12)
    _pin(tip,p,.016*scale,.043*scale)
    return tip


def _ferrule(tip,lead,scale=1.):
    # A socket at the end of the stay, rounded off over the pin.
    rod(tip,_toward(tip,lead,.119*scale),.034*scale,BLACK,'metal',12,.025*scale)
    rod(_toward(tip,lead,.061*scale),_toward(tip,lead,.083*scale),
        .036*scale,LIP,'metal',12,.034*scale)


class Mast:
    """The tapered mast and all the attachment points fixed to it."""
    def __init__(self,v,i,number,wood):
        self.v=v
        self.i=i
        x,height,booms=v.masts[number]
        self.x=x
        self.h=v.freeboard
        self.rise=height
        self.fore=number>0
        self.rake=0. if i==1 else -.023
        self.bottom=.22 if i==1 else .21 if booms else .122
        self.tip=.095 if i==1 else .069
        self.stock=wood
        self.direction=1 if number else -1
        self.main=i==1
        self.cap_h=height-.101
        self.shoulder=height-(.373 if self.main else .316)
        self.lift_h=13.807 if self.main else .82*height-.299
        self.side_h=14.092 if self.main else .82*height+.228
        self.bar_h=15.5 if self.main else .82*height
        self.spread=2.2 if self.main else (1.617 if i==0 else 2.087)
        self.paint='433c33' if i==0 else '4b453d' if i==1 else '373835'
        self.head()
        self.band(self.side_h,.103,.024)
        if booms:self.band(self.lift_h,.141,.044)
        if self.main:
            self.ladder()
            self.yard(12.7,.062)
        self.yard(self.bar_h,.054 if self.main else .061)

    def at(self,z,x=0.,y=0.):
        return (self.x+self.rake*z+x,y,self.h+z)

    def radius(self,z):
        return self.bottom+(self.tip-self.bottom)*z/self.rise

    def band(self,h,depth,thick):
        rim=self.radius(h)+thick
        a,b=h-.5*depth,h+.5*depth
        rod(self.at(a),self.at(b),rim,self.paint,'metal',24)
        # Lips turn inward at the top of the band. A single joint on
        # the forward face leaves the clearance around the ladder free.
        rod(self.at(a-.008),self.at(a+.012),rim-.008,BLACK,'metal',24,rim+.006)
        rod(self.at(b-.014),self.at(b+.007),rim+.005,LIP,'metal',24,rim-.012)
        if depth>.099:
            for s in (-1,1):
                g.box(self.at(h,rim+.018,s*.011),(.049,.016,depth*.79),HEEL,'metal')
            _pin(self.at(h,rim+.024),(0,1,0),.009,.026)

    def head(self):
        # The weathered upper portion of the mast meets a metal cap.
        # Both the cap and the bands follow the rake of the mast.
        h=self.rise
        tint=(('70614b','887252'),('877052','957a56'),('645744','856e4c'))[self.i][self.fore]
        cut=self.side_h-.036
        rod(self.at(0.),self.at(cut),self.bottom,self.stock,'metal',20,self.radius(cut))
        rod(self.at(cut),self.at(h),self.radius(cut),tint,'metal',18,self.tip)
        self.band(self.shoulder,.106,.028)
        self.band(self.cap_h,.089,.023)
        t=self.tip
        rim=t+.047 if self.main else t+.03
        top=(.029 if self.fore else .018)+(.021 if self.i==0 else .0)
        rod(self.at(h-.047),self.at(h-.012),t+.012,self.paint,'metal',22,rim)
        rod(self.at(h-.012),self.at(h+top),rim,'605443','metal',24,rim-.005)
        rod(self.at(h+top),self.at(h+top+.025),rim-.005,'71634d','metal',24,t*.71)
        rod(self.at(h+top+.024),self.at(h+top+.043),t*.43,'58493b','metal',14,t*.35)
        if self.fore and self.i!=2:
            rod(self.at(h+top+.039),self.at(h+top+.09),.021,BRONZE,'metal',10,.016)
            g.ell(self.at(h+top+.091),(.026,.026,.022),PIN,'metal',10)

    def ear(self,h,dx,dy,reach=.105,scale=1.):
        u,w=dx/hypot(dx,dy),dy/hypot(dx,dy)
        r=self.radius(h)+.013
        p=self.at(h,r*u,r*w)
        return _joint(p,self.at(h,(r+reach)*u,(r+reach)*w),scale)

    def antenna(self,s=0):
        # The principal ship has a pair of parallel wires above the bridge.
        a=self.ear(self.cap_h,-self.direction,.527*s,.094,.766)
        _ferrule(a,add(a,(-self.direction,0.,-.05)),.866)
        return a

    def stay(self,x,y,level,purchase):
        if level=='end':
            angle=self.direction if self.main else (1. if x>self.x else -1.)
            tip=self.ear(self.cap_h,angle,.439*(1 if y>0 else -1) if y else 0.,.124,1.083)
        elif level=='high':
            tip=self.ear(self.shoulder,x-self.x,y,.12,1.122)
        else:
            tip=self.ear(self.side_h,x-self.x,y,.137,1.142)
        _ferrule(tip,(x,y,self.h+.214),1.22)
        purchase(self.v,x,y,tip,wire)

    def lift(self,s,tip,heel):
        """The topping lift carries the boom independently of its fall."""
        h=self.lift_h
        collar=_toward(tip,heel,.128)
        x,y=tip[0]-self.at(h)[0],tip[1]
        # Keep the twin blocks clear of the mast and the ladder.
        azimuth=atan2(y,x)
        offset=.23*s if x>0 else -.23*s
        a=azimuth+offset
        arm=(cos(a),sin(a),0.)
        p=(-sin(a),cos(a),0.)
        out=self.ear(h,arm[0],arm[1],.162,1.341)
        if self.main:
            direction=norm(sub(tip,out))
            axis=norm(cross(direction,p))
            centre=add(out,mul(direction,.217))
            def rim(d):return add(centre,mul(axis,d))
            # The topping wire passes round one wheel. It runs between
            # the cheek plates and leaves the groove at opposite tangencies.
            rod(rim(-.03),rim(.03),.049,BLACK,'metal',20)
            for s in (-1,1):
                rod(rim(.018*s),rim(.029*s),.077,LIP,'metal',22)
                rod(rim(.034*s),rim(.05*s),.064,HEEL,'metal',20)
                beam(add(out,mul(axis,.042*s)),rim(.042*s),.021,.066,HEEL,'metal')
            _pin(centre,axis,.027,.056)
            path=[]
            for k in range(17):
                t=pi*k/16
                path.append(add(centre,add(mul(p,.065*cos(t)),mul(direction,-.065*sin(t)))))
            round_tube(g,path,.014,'51483c',9,'straw')
            for k,m in ((1,path[0]),(-1,path[-1])):
                ysign=k if x>0 else -k
                end=eye_at_tip(collar,ysign,m,.149)
                wire(m,end,.014,'4e4539',.059)
        else:
            anchor=eye_at_tip(collar,s,out,.146)
            _ferrule(out,tip,1.192)
            wire(out,anchor,.022,'4c4035',.073)

    def yard(self,h,r):
        # The spar sits on a forward saddle, clear of the upright.
        self.band(h,.136,.018)
        x=self.radius(h)+r+.032
        a=self.at(h,x)
        seat=self.at(h,x*.684)
        rod(seat,a,.091,HEEL,'metal',14)
        rod(add(a,(0.,-.144,0.)),add(a,(0.,.144,0.)),r+.026,self.paint,'metal',18)
        for s in (-1,1):
            def pos(y,dz=0.):return add(a,(0.,s*y,dz))
            rod(pos(.141),pos(self.spread+.044),r,self.stock,'metal',14,r*.685)
            rod(pos(.126),pos(.159),r+.036,LIP,'metal',16,r+.029)
            _pin(pos(.08),(1,0,0),.015,.087)
            if h==self.bar_h:
                start=self.ear(self.shoulder,.409 if self.main else -.533,s,.087,.811)
                if self.main:
                    rod(pos(1.494),pos(1.567),.058,self.paint,'metal',14)
                    _joint(pos(1.532,-.025),pos(1.532,-.11),.764)
            else:
                start=self.yard_point(self.bar_h,s,1.532,-.11)
            end=pos(self.spread)
            rod(pos(self.spread-.132),pos(self.spread+.036),r*.947,BLACK,'metal',16)
            rod(end,pos(self.spread+.057),r*1.072,LIP,'metal',16,r*.861)
            up=_joint(pos(self.spread-.072,.023),pos(self.spread-.072,.092),.721)
            wire(start,up,.014 if self.main else .017,'51493b',.023)
            if self.main:
                _joint(pos(self.spread-.072,-.023),pos(self.spread-.072,-.092),.721)

    def yard_point(self,h,s,y,z):
        r=.054 if h==self.bar_h else .062
        return self.at(h+z,self.radius(h)+r+.032,s*y)

    def yard_guys(self,purchase):
        for h in (12.7,self.bar_h):
            for s in (-1,1):
                end=self.yard_point(h,s,self.spread-.072,-.092)
                purchase(self.v,self.x+(.43 if h>13 else -.43),s*3.52,end,wire)

    def ladder(self):
        def rung(h,s):
            return self.at(h,-self.radius(h)-.087,s*.189)
        for s in (-1,1):
            wire(rung(2.39,s),rung(12.725,s),.0175,'565347')
        for i in range(33):
            h=2.42+i*.32
            wire(rung(h,-1),rung(h,1),.015,'6c6757')
            if i in (0,6,13,20,26,31):
                r=self.radius(h)
                for s in (-1,1):
                    beam(self.at(h,-.735*r,.63*r*s),rung(h,s),.026,.031,LIP,'metal')
                    rod(rung(h-.025,s),rung(h+.024,s),.024,HEEL,'metal',10)


def hook_haul(v,x,y,low,r,purchase):
    """A turned eye through the stowed hook, secured with fine marline."""
    u,w,h=low
    side=1 if y>w else -1
    p=(u-.044*r,w,h-2.991*r)
    radius=.362*r
    depth=.222
    tone='69573c'
    size=.015
    def axis(t):
        # Bring the hanging eye progressively round towards the belay.
        a=norm(sub((x,y,v.freeboard+.224),p))
        return add(p,add(mul(a,.513*depth*t*t),(0.,0.,-depth*t*(1.-.429*t))))
    def frame(t):
        tangent=norm(sub(axis(t+.001),axis(t-.001)))
        i=norm(cross((1.,0.,0.),tangent))
        i=mul(i,side)
        return i,cross(tangent,i)
    def branch(t,s):
        a=min(t/.626,1.)
        d=size+(radius-size)*(1.-a*a*(3.-2.*a))
        return add(axis(t),mul(frame(t)[0],s*d))
    eye=[branch(j/20,-1) for j in range(19,0,-1)]
    for k in range(23):
        a=pi*k/22
        eye.append(add(p,(0.,-side*radius*cos(a),radius*sin(a))))
    eye.extend(branch(j/20,1) for j in range(1,21))
    round_tube(g,eye,size,tone,10,'straw')
    binding=[]
    for k in range(115):
        t=.562+.347*k/114
        a=pi*k/9
        i,j=frame(t)
        # Oval turns stay on the outer face of both parts of the eye.
        d=1.-.17*max(0.,1.-min(k,114-k)/7.)
        du=.0339*d*cos(a)
        dv=.0197*d*sin(a)
        binding.append(add(axis(t),add(mul(i,du),mul(j,dv))))
    round_tube(g,binding,.00478,'826544',7,'straw')
    def steady(a,b,radius,c,sag=.0):
        if not sag:return wire(a,b,radius,c)
        amount=.097*min(2.83,hypot(a[0]-b[0],a[1]-b[1]))
        wire(a,b,size,'69573d',amount)
    purchase(v,x,y,branch(1.,1),steady)


def eye_at_tip(tip,side,aim,scale,anchor=False):
    """A pair of eyes on the band at the boom head."""
    q=add(tip,(0.,side*.562*scale,0.))
    end=add(tip,(0.,side*1.24*scale,(-.111 if anchor else .126)))
    axis=norm(cross((0.,0.,1.),sub(aim,end)))
    for s in (-1,1):
        shift=mul(axis,s*.037)
        beam(add(q,shift),add(end,shift),.018,.053,HEEL,'metal')
    _pin(end,axis,.018,.052)
    _ferrule(end,aim,1.025)
    return end


def ventilator(x,y):
    """Pressed rim round the flared mouth, rolled over an inset red interior."""
    paint='c2b399'
    n=56
    # The continuous elbow ends on an axis parallel to the deck. The
    # tightly bent intrados maintains positive radius at the narrowest part.
    z=8.751
    def ring(dx,h,r,a):
        return [(x+dx+r*c*cos(a),y+r*s,h-r*c*sin(a)) for c,s in g.circle(n)]
    def join(p,q,tone):
        for j in range(n):g.quad(p[j-1],p[j],q[j],q[j-1],tone,'metal')
        return q
    prev=ring(0.,6.19,.34,0.)
    g.poly(prev[::-1],'726857','metal')
    radius=.421
    for k in range(15):
        a=k*pi/28
        prev=join(prev,ring(radius*(1.-cos(a)),z-radius+radius*sin(a),
                           .34+.032*sin(a)**5,a),paint)
    for dx,r,tone in ((.464,.382,paint),(.527,.406,paint),(.589,.447,paint),
                      (.65,.505,paint),(.687,.543,paint),(.702,.551,'b5a68e'),
                      (.719,.549,'d2bea1'),(.729,.535,'b69d7f'),(.723,.521,'a08669'),
                      (.705,.514,'894936'),(.654,.469,'813c31'),(.596,.417,'813c31'),
                      (.514,.373,'813c31'),(.435,.344,'813c31'),(.368,.317,'813c31'),
                      (.252,.281,'813c31'),(.211,.246,'813c31')):
        prev=join(prev,ring(dx,z,r,pi*.5),tone)
    g.poly(prev,'2e231f','metal')
    for a,b,r,t in ((6.193,6.327,.451,'767065'),(6.312,6.381,.416,'a99d87'),
                    (7.09,7.132,.352,'95856e'),(7.131,7.142,.356,'cbb89b'),
                    (8.161,8.193,.352,'ad9d87')):
        rod((x,y,a),(x,y,b),r,t,'metal',28)
    for k in range(10):
        a=k*pi*.2
        u,w=x+.389*cos(a),y+.389*sin(a)
        rod((u,w,6.378),(u,w,6.417),.021,'78684f','metal',6)


def hoist(tip,foot,drum,low_h,r,small):
    """Reeve the cargo runner over the upper sheave and round the hook block.

    The boom is above the pair of falls. The winch line meets the upper
    groove tangentially. A short becket below the fixed axle receives the
    returning end, leaving clear space between the two parts of the fall.
    """
    from hawser import sheave
    side=1 if tip[0]>foot[0] else -1
    direction=norm(sub(tip,foot))
    # Band and forged suspension cheeks on either side of the timber.
    heel=add(tip,mul(direction,-.085))
    # Turn the end cover in one piece, with a rolled edge. Terminate
    # the suspension plates on the band behind this face.
    u,w,_=g.axes(heel,tip)
    for i,(d,rim,tone) in enumerate(((-.123,.118,BLACK),(-.018,.126,BLACK),
                                    (.021,.126,BLACK),(.028,.124,LIP),
                                    (.033,.117,LIP),(.034,.102,PIN))):
        centre=add(tip,mul(direction,d))
        ring=[add(centre,add(mul(u,rim*c),mul(w,rim*s))) for c,s in g.circle(32)]
        if i:
            for k in range(32):g.quad(prev[k-1],prev[k],ring[k],ring[k-1],tone,'metal')
        else:g.poly(ring[::-1],BLACK,'metal')
        prev=ring
    g.poly(prev,'72624e','metal')
    _pin(heel,(0.,1.,0.),.031,.153)
    upper=add(heel,(side*.211,0.,-.362))
    up=.845*r
    down=.845*small
    lower=(upper[0]+side*(up-down),upper[1],min(upper[2]-.873,low_h))
    dead=add(upper,(side*(up-2*down),0.,-r-.067))
    for s in (-1,1):
        shift=(0.,s*.062,0.)
        c=add(upper,shift)
        y=add(heel,(0.,s*.132,0.))
        elbow=add(heel,(side*.136,s*.132,-.197))
        beam(y,elbow,.024,.063,BLACK,'metal')
        beam(elbow,c,.022,.058,HEEL,'metal')
        for p in (y,elbow):
            rod(add(p,(0.,-.033,0.)),add(p,(0.,.033,0.)),.044,HEEL,'metal',16)
        _pin(elbow,(0.,1.,0.),.019,.037)
        beam(c,add(dead,(0.,s*.031,0.)),.016,.046,HEEL,'metal')
    _pin(dead,(0.,1.,0.),.015,.051)
    # A short socket seizes the return eye through the becket pin.
    rod(dead,add(dead,(0.,0.,-.089)),.025,LIP,'metal',12,.018)
    sheave(g,upper,r,pi/2,hook=False,wrapped=False)
    sheave(g,lower,small,pi/2,wrapped=False)
    runner(drum,upper,lower,dead,side,up,down)
    return lower


def runner(drum,upper,lower,dead,side,up,down):
    """One unbroken runner from nine turns on the drum to the becket."""
    x,y,h=drum
    transverse=1 if y>0 else -1
    alpha=beta=atan2(upper[2]-h,side*(upper[0]-x))
    sag=.085
    # Match the slope at each end of the belly to the tangent of
    # the corresponding winding in side elevation.
    def contact(centre,r,angle):
        return add(centre,(-side*r*sin(angle),0.,r*cos(angle)))
    diameter=.033
    outer=.226+diameter/2.
    for i in range(11):
        a=contact(drum,outer,alpha)
        b=contact(upper,up,beta)
        run=side*(b[0]-a[0])
        height=b[2]-a[2]
        alpha=atan2(height-4*sag,run)
        beta=atan2(height+4*sag,run)
    d=.179
    path=[]
    for k in range(271):
        t=k/270
        cy=y+transverse*d*(1.-2.*t)
        path.append(contact((x,cy,h),outer,alpha+18*pi*(1.-t)))
    # The varying transverse lead flattens before it enters the groove.
    p=path[-1]
    drift=-transverse*d*hypot(run,height)/(9*pi*outer)
    for k in range(1,19):
        t=k/19
        q=add(p,mul(sub(b,p),t))
        cy=p[1]+(b[1]-p[1])*t*t*(3.-2.*t)+drift*t*(1.-t)**2
        path.append((q[0],cy,q[2]-4*t*(1.-t)*sag))
    for k in range(23):
        angle=beta-(beta+pi*.5)*k/22.
        path.append(contact(upper,up,angle))
    for k in range(23):
        angle=pi*k/22.
        path.append(add(lower,(side*down*cos(angle),0.,-down*sin(angle))))
    path.append(dead)
    round_tube(g,path,diameter*.5,'614e37',10,'straw')


def winch_face(x,y,z,s,eastern):
    """Brake drum, turned cap and pivoted handle on the outboard cheek."""
    from rolling_stock import _turn
    def spin(profile,colours,n):
        _turn(x,y,z,[(s*u,r) for u,r in profile],n,'metal',
              lambda i,j:colours[i] if isinstance(colours,tuple) else colours)
    # A lip above the shallow dished cover, with a dark joint set back
    # from the polished rim. A fold catches light at its outside corner.
    casing='51483d' if eastern else '574938'
    spin(((.476,.126),(.477,.326),(.494,.349),(.556,.349),(.564,.34),
          (.565,.309),(.554,.3),(.551,.275),(.547,.267),(.552,.191),
          (.563,.143),(.573,.137),(.587,.101),(.57,.084),(.478,.086)),
         (casing,BLACK,LIP,casing,'74624b','604f3b',LIP,BLACK,'433b30',
          '524638','5c503e',casing,LIP,BLACK,BLACK),40)
    spin(((.58,.067),(.612,.067),(.616,.078),(.611,.101),(.585,.109),(.566,.081)),
         (LIP,BLACK,'685540',LIP,casing,HEEL),28)
    rod((x,y+s*.547,z),(x,y+s*.632,z),.067,'756043','metal',24,.061)
    rod((x,y+s*.63,z),(x,y+s*.643,z),.043,BLACK,'metal',8,.041)
    rod((x,y+s*.64,z),(x,y+s*.663,z),.018,BRONZE,'metal',8,.013)
    stops=7 if eastern else 8
    for j in range(stops):
        a=2*pi*(j+.064*s)/stops
        xx,zz=x+.223*cos(a),z+.223*sin(a)
        rod((xx,y+s*.545,zz),(xx,y+s*.562,zz),.041,BLACK,'metal',14)
        rod((xx,y+s*.561,zz),(xx,y+s*.587,zz),.028,PIN if j%3 else LIP,'metal',6,.026)
        rod((xx,y+s*.584,zz),(xx,y+s*.596,zz),.014,HEEL,'metal',9,.012)
    # A short curved casting joins the side plate to the handle.
    a=(x-.291,y+s*.488,z-.286)
    b=(x-(.51 if eastern else .475),y+s*.492,z+.513)
    rod((a[0],y+s*.393,a[2]),(a[0],y+s*.527,a[2]),.063,BLACK,'metal',18)
    _pin(a,(0.,1.,0.),.027,.057)
    rod(a,_toward(a,b,.477),.028,HEEL,'metal',14,.019)
    rod(_toward(a,b,.448),b,.021,'6a5846','metal',12,.016)
    grip=((-.153,.024),(-.139,.039),(-.126,.037),(-.095,.029),
          (-.033,.027),(.003,.037),(.021,.034),(.03,.021))
    def point(d):return add(b,mul(norm(sub(b,a)),d))
    for j,((u,r),(w,t)) in enumerate(zip(grip,grip[1:])):
        rod(point(u),point(w),r,LIP if j==0 else '48382d','metal' if j==0 else 'wood',16,t)


def funnel_stay(sign,aft):
    """Brace the uptake clear of the cowls and seat the lower eye on deck."""
    dx=-1 if aft else 1
    eye=(-4+.878*dx,sign*1.152,13.44)
    root=(-4+.762*dx,sign*1.013,13.44)
    rod(root,eye,.059,'3a332d','metal',14)
    _pin(eye,(.8,-.6*sign*dx,0.),.024,.064)
    x,y=(-7.287 if aft else -1.194),sign*3.739
    base=6.2575
    g.box((x,y,base+.022),(.211,.147,.049),BLACK,'metal')
    seat=(x,y,base+.136)
    for side in (-1,1):
        g.box((x,y+side*.038,base+.097),(.09,.018,.118),HEEL,'metal')
        rod((x+.067*side,y,base+.042),(x+.067*side,y,base+.062),.019,PIN,'metal',6)
    _pin(seat,(0.,1.,0.),.019,.063)
    _ferrule(seat,eye)
    _ferrule(eye,seat)
    wire(eye,seat,.019,'4d483f',.077)
