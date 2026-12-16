"""Terrestrial skyline and inshore silhouettes, metres. Artistic relief, not a DEM."""
from math import sin,cos,exp,sqrt,pi,floor
from random import Random
from functools import lru_cache
from geo import tri,quad,rod,box,ell,at,beam

@lru_cache(131072)
def _hash(x,y):
    k=(x*325769+y*524683+37157)&0xffffffff
    k=((k^(k>>16))*0x7feb352d)&0xffffffff
    k=((k^(k>>15))*0x846ca68b)&0xffffffff
    return (k^(k>>16))/2147483648.-1.

def _n(x,y,scale):
    u,v=x/scale,y/scale
    i,j=floor(u),floor(v)
    a,b=u-i,v-j
    a=a*a*(3-2*a)
    b=b*b*(3-2*b)
    return ((1-a)*_hash(i,j)+a*_hash(i+1,j))*(1-b)+((1-a)*_hash(i,j+1)+a*_hash(i+1,j+1))*b

def _sat(k):return max(0,min(k,1))

def _shou(x,y):
    # Ridge runs N-S. A southern shelf narrows and drops into the mouth of the port.
    east=-326-134*exp(-((y+74)/143)**2)+45*_n(y,x,220)
    axis=-1060+258*exp(-((y+170)/468)**2)+61*_n(y,x,403)
    west=axis-383+55*_n(x,y,237)
    d=(x-axis)/max(1,east-axis if x>axis else axis-west)
    bevel=_sat(1-abs(d)**1.63)**1.54
    base=_sat((y+316+89*_n(x,y,253))/322)
    ridge=(99+211*exp(-((y-1180)/940)**2)+32*exp(-((y-243)/198)**2))
    rough=30*_n(x,y,224)+19*_n(x+60,y,104)+9.2*_n(x,y,47)+4.7*_n(x,y,19)+2.5*_n(x,y,9)
    # Small ridges and a patchy canopy break the silhouette between the
    # gullies. Keep relief in metres so the shore remains passable.
    rough+=1.93*_n(x,y,4.67)+1.18*_n(x,y,2.39)
    vegetation=(1.33+.96*_n(x,y,49))*(1+_n(x,y,5.1))
    slope=(ridge*bevel+rough*sqrt(bevel))*base
    prom=59*exp(-((x+652)/181)**2-((y+105)/111)**2)
    land=max(slope,prom+rough*.18*_sat(prom*.18))
    land+=vegetation*_sat(land*.059)
    if x<axis or y<-63:
        # A rough toe under the southern headland masks the otherwise
        # ruler-straight corner of the underlying ground plane.
        shore=-94-29*_n(x,y,79)-11*_n(x,y,21)-6*_n(x,y,4.72)
        toe=_sat((-x-290)/88)*_sat((y-shore+6)/11)
        bluff=toe*(5.28+1.74*_n(x,y,16)+1.36*_n(x,y,4.33))
        return max(land,bluff)-4.5
    return max(-.84,land-2.14)

def _qline(x):
    return -521-13*sin(.011*x)-.045*(x+460)-.181*max(x,0)-9*_n(x,459,137)

def _qihou(x,y):
    front=_qline(x)
    coast=min(front-y,x+710,y-front+254+54*_n(x,200,177))
    z=1.1+1.69*_n(x,y,67)+.6*_n(x,y,19)
    stony=44.5*exp(-abs((x+492)/142)**2.6-abs((y+620)/69)**2.1)
    outcrop=36.9*exp(-((x+601)/88)**2-((y+687)/67)**2)
    slope=max(stony,outcrop)
    smooth=_sat(((x+492)**2+(y+620)**2-148)/1470)
    z=(z+slope+(4.33*_n(x,y,27)+2.1*_n(x,y,11))*_sat(slope/11))*smooth+43.31*(1-smooth)
    return min(z,-3.85+coast*(.79+.39*_n(x,y,37)+.24*_n(x,y,14)))

def _terrain(xs,ys,fn,rng,southern=False):
    prev=None
    foliage=[]
    stone=[]
    for x in xs:
        row=[]
        for v in ys:
            y=v+(_qline(x) if southern else 0)
            z=fn(x,y)
            row.append((x,y,z))
        if prev:
            for a,b,c,d in zip(prev,row,row[1:],prev[1:]):
                xx=(a[0]+c[0])/2
                yy=(a[1]+c[1])/2
                z=(a[2]+b[2]+c[2]+d[2])/4
                if z<-2.3 and max(a[2],b[2],c[2],d[2])<-1.9: continue
                grade=max(abs(b[2]-a[2])/max(.1,b[0]-a[0]),abs(d[2]-a[2])/(d[1]-a[1]))
                tint=11*_n(xx,yy,47)+13*_n(xx,yy,110)+9*_n(xx,yy,8.6)+rng.uniform(-4,4)
                if z<.22 and southern:
                    col=(157+tint,142+tint,110+tint)
                    mat='sand'
                elif grade>1.38 or (grade>.64 and _n(xx,yy,46)>.36):
                    col=(79+tint,84+tint,68+tint)
                    mat='stone'
                    if rng.random()<(.19 if southern else .026):
                        stone.append((xx,yy,z))
                else:
                    arid=14*_n(xx,yy,100)+8*_n(xx,yy,21)
                    col=(53+tint+arid,70+tint+.33*arid,45+.74*tint)
                    mat='grass'
                    density=.20 if southern else (.048+.051*_n(xx,yy,47)+.038*_n(xx,yy,14))
                    if z>1.2 and rng.random()<density and (not southern or ((xx+492)**2+(yy+620)**2)>310):
                        # Offset the stems from the terrain grid and resample
                        # the local slope to avoid floating above steep banks.
                        u=xx+rng.uniform(-.34,.34)*(b[0]-a[0])
                        v=yy+rng.uniform(-.34,.34)*(d[1]-a[1])
                        foliage.append((u,v,min(z,fn(u,v))))
                if rng.randrange(2):
                    quad(a,b,c,d,col,mat)
                else:
                    quad(b,c,d,a,col,mat)
        prev=row
    rng.shuffle(foliage)
    for x,y,z in foliage[:(1200 if southern else 18500)]:
        k=rng.uniform(.87,2.31)
        _crown(x,y,z,k,rng)
        if rng.random()<.51:
            a=rng.uniform(0,2*pi)
            u,v=x+.81*k*cos(a),y+.74*k*sin(a)
            _crown(u,v,fn(u,v)-.41,.62*k,rng)
    rng.shuffle(stone)
    for x,y,z in stone[:330]:
        k=rng.uniform(.73,1.83)
        ell((x,y,z-.36),(k*1.44,k*.73,k*.265),rng.choice(['606153','686450','626458']),
            'stone',8,rng.random()*pi)


def _crown(x,y,z,k,rng):
    # Low overlapping shrubs with ragged tips. The broken shoulder and
    # sloping top are shared by adjacent faces and shade continuously.
    c=rng.choice(('36462d','415231','425234','33472b','4d5932','344932','485634'))
    q=rng.uniform(0,2*pi)
    dx,dy=rng.uniform(-.24,.24),rng.uniform(-.18,.21)
    top=rng.uniform(.38,.779)
    for i,(h,w) in enumerate(((-.86,.67),(.19,1.),(.54,.67))):
        ring=[]
        for j in range(7):
            a=q+2*pi*j/7+.14*h
            r=k*w*rng.uniform(.67,1.27)
            z1=z+k*(top*h+rng.uniform(-.21,.21)+.21*(j%2))
            ring.append((x+r*cos(a)+dx*h*k,y+.83*r*sin(a)+dy*h*k,z1))
        if i:
            for j in range(7):quad(last[j-1],last[j],ring[j],ring[j-1],c,'leaf')
        last=ring
    cap=(x+dx*k,y+dy*k,z+k*top)
    for j in range(7):tri(ring[j-1],ring[j],cap,c,'leaf')


def _house(x,y,z,rng):
    w,l,h=rng.uniform(5.1,9.67),rng.uniform(4.4,7.24),rng.uniform(2.84,4.38)
    with at((x,y,z),rng.uniform(-.26,.26)):
        box((0,0,h/2-.76),(w,l,h+1.52),rng.choice(['b1a082','957964','b69a7d','a4846a']),'plaster')
        w=w/2+.37
        l=l/2+.32
        c=rng.choice(['694b39','805343','695d4e','504e48','735145'])
        for s in (-1,1):
            quad((-w,0,h+1.55),(-w,s*l,h),(w,s*l,h),(w,0,h+1.55),c,'roof')
            tri((s*w,-l,h),(s*w,l,h),(s*w,0,h+1.55),'89735a', 'wood')
            box((s*w*.47,l-.31,h*.47),(.85,.15,1.72),'52493d','dark')

def _lighthouse():
    white='e1ddd0'
    # Before the reported post-war extension. Keep the adjoining service
    # building intact. Dimensions between the octagon and cap are estimates.
    pale='d5d1c3'
    for z,h,r,rr,c,n in [(0,4.2,3.07,2.91,white,8),(4.2,2.92,2.32,1.87,white,8),
                         (7.12,.45,1.91,2.55,white,16),(7.57,.28,2.55,2.55,white,16),
                         (7.85,.44,1.64,1.57,white,16),(8.29,1.72,1.51,1.51,'768487',16),
                         (10.01,.15,1.68,1.68,pale,16),(10.16,.69,1.62,.41,pale,16),
                         (10.85,.15,.42,.23,pale,12)]:
        rod((0,0,z),(0,0,z+h),r,c,'plaster' if c==white else 'metal',n,rr)
    for i in range(12):
        t=i*pi/6;u=(i+1)*pi/6
        rod((1.51*cos(t),1.51*sin(t),8.28),(1.51*cos(t),1.51*sin(t),10.03),.049,pale,'metal',5)
        rod((2.46*cos(t),2.46*sin(t),7.83),(2.46*cos(t),2.46*sin(t),8.81),.049,pale,'metal',5)
        rod((2.46*cos(t),2.46*sin(t),8.81),(2.46*cos(u),2.46*sin(u),8.81),.062,pale,'metal',5)
    box((0,4.82,2.05),(12.41,6.33,4.22),white,'plaster')
    box((0,4.82,4.21),(12.71,6.55,.36),'c1b6a0','stone')
    for i in (-2,-1,0,1,2):
        box((i*2.41,8,1.91),(1.19,.18,2.29),'505047','dark')
    box((0,8.14,3.96),(4.33,.36,1.25),white,'plaster')
    tri((-2.17,8.32,4.53),(2.17,8.32,4.53),(0,8.32,5.77),white,'plaster')
    box((0,0,-.43),(23.45,21.52,.86),'a29c83','stone')

def _east():
    # Layers farther inland have cooler values. Folds are in the terrain
    # itself, so the apertures behind shoreline buildings change with travel.
    for layer,(cx,col) in enumerate(((1470,(72,92,80)),(2090,(92,108,107)),(2750,(112,129,136)))):
        old=None
        for k in range(35):
            x=cx+(k-17)*24
            row=[]
            for y in range(-3240,3320,10):
                profile=.86+.31*_n(y,cx,327)+.19*_n(y,cx,136)+.08*_n(y,cx,61)
                d=abs((k-17+4.93*_n(y,x,259))/17)
                z=(-5+(96+layer*101)*profile*max(0,1-d**1.41)+15*_n(y,x,117)+6*_n(y,x,54)
                    +17*_n(y,x,66)+7*_n(y,x,24)-18*abs(_n(y,x,114))+3.9*_n(x,y,12))
                row.append((x,y,z if 0<k<34 else -5))
            if old:
                for a,b,c,d in zip(old,row,row[1:],old[1:]):
                    if max(a[2],b[2],c[2],d[2])<-2:continue
                    f=13*_n(a[0],a[1],109)+9*_n(a[0],a[1],28)
                    quad(a,b,c,d,tuple(v+f for v in col),'grass')
            old=row


def _bank_cover():
    """Patchy ground cover by the low western bank below Shoushan."""
    rng=Random(133962)
    for centre in (-320.,-309.,-294.,-291.,-284.,-275.):
        for _ in range(rng.randrange(7,23)):
            x=centre+rng.uniform(-4.81,4.21)
            y=rng.uniform(-64.25,-61.07)
            z=max(-.017,_shou(x,y)) if x< -292. else -.021
            k=rng.uniform(.33,1.33)
            _crown(x,y,z+.044,k,rng)


def hills():
    rng=Random(192905)
    xs=(*range(-1544,-1034,5),*range(-1034,-288,2))
    ys=(*range(-392,-272,4),*range(-272,1008,2),*range(1008,2253,5))
    _terrain(xs,ys,_shou,rng)
    _bank_cover()
    _terrain([*range(-728,-198,7),*range(-195,2077,20)],range(-331,26,7),_qihou,rng,True)
    with at((-492,-620,43.31)):
        _lighthouse()
    for j in range(3):
        for i in range(81):
            x=-296+i*14.5+rng.uniform(-2.2,2.2)
            y=_qline(x)-24-j*17.2+rng.uniform(-2.3,2.3)
            if _n(x,y,83)+rng.random()>.32:
                _house(x,y,_qihou(x,y),rng)
    for j in range(2):
        for i in range(47):
            x=-343-j*17+rng.uniform(-2,2)
            y=-37+14.5*i+rng.uniform(-1.7,1.9)
            z=_shou(x,y)
            if z<8 and rng.random()>.28: _house(x,y,z,rng)
    # Low fields and wooded rises close the far edge of the aerial shot.
    # A low relief leaves the distant skyline visible above the plain.
    prev=None
    bushes=[]
    for yy in range(293,1244,7):
        row=[]
        for xx in range(-398,1588,5):
            rise=_sat((yy-302)/390)
            z=(-.62+rise*(21+17*_n(xx,yy,178)+12*_n(xx,yy,104)+5*_n(xx,yy,46)
                              +2.21*_n(xx,yy,17)+1.49*_n(xx,yy,7.6)))
            if yy>1235:z=-4.5
            row.append((xx,yy,z))
            if z>1.9 and rng.random()<.146+.09*_n(xx,yy,83):
                bushes.append((xx,yy,z))
        if prev:
            for a,b,c,d in zip(prev,row,row[1:],prev[1:]):
                f=14*_n(a[0],a[1],106)+9*_n(a[0],a[1],19)+rng.uniform(-4,4)
                quad(a,b,c,d,(66+f,86+f,56+f),'grass')
        prev=row
    for x,y,z in bushes:
        _crown(x,y,z,rng.uniform(1.36,2.74),rng)
    _east()
    from avenue import beyond_town
    beyond_town()
