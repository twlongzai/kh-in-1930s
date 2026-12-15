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
    slope=(ridge*bevel+rough*sqrt(bevel))*base
    prom=59*exp(-((x+652)/181)**2-((y+105)/111)**2)
    land=max(slope,prom)
    if y<-63 or x<axis:
        return land-4.5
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
                tint=11*_n(xx,yy,47)+10*_n(xx,yy,110)+rng.uniform(-3,3)
                if z<.22 and southern:
                    col=(157+tint,142+tint,110+tint)
                    mat='sand'
                elif grade>.96 or (grade>.57 and _n(xx,yy,46)>.36):
                    col=(86+tint,96+tint,71+tint)
                    mat='stone'
                    if rng.random()<(.19 if southern else .075):
                        stone.append((xx,yy,z))
                else:
                    arid=19*_n(xx,yy,100)
                    col=(64+tint+arid,78+tint+.33*arid,53+.61*tint)
                    mat='grass'
                    if (z>1.2 and rng.random()<(.19 if southern else .141) and
                        (not southern or ((xx+492)**2+(yy+620)**2)>310)):
                        foliage.append((xx,yy,z))
                if rng.randrange(2):
                    quad(a,b,c,d,col,mat)
                else:
                    quad(b,c,d,a,col,mat)
        prev=row
    rng.shuffle(foliage)
    for x,y,z in foliage[:(580 if southern else 1190)]:
        k=rng.uniform(1.32,4.11) if southern else rng.uniform(2.46,7.68)
        _crown(x,y,z,k,rng)
        if rng.random()<.63:
            a=rng.uniform(0,2*pi)
            u,v=x+k*cos(a),y+.92*k*sin(a)
            _crown(u,v,fn(u,v)-.32,.61*k,rng)
    for x,y,z in stone[:140]:
        k=rng.uniform(1.86,4.23) if southern else rng.uniform(3.41,7.9)
        ell((x,y,z-.66),(k*1.66,k,k*.68),rng.choice(['7e735c','8e816e','767166']),
            'stone',5,rng.random()*pi)

def _crown(x,y,z,k,rng):
    # Irregular axes and a sloping crown keep scattered coastal scrub from
    # reading as regularly spaced cones against the open sky.
    c=rng.choice(['4c5f38','54603c','57663b','425434','6e7745','4a5e33','696f3f'])
    base=[]; rim=[]
    q=rng.uniform(0,2*pi)
    for j in range(6):
        a=q+j*pi/3
        r=rng.uniform(.81,1.19)*k
        base.append((x+r*cos(a),y+.91*r*sin(a),z-.58*k))
        rim.append((x+.79*r*cos(a+.25),y+.78*r*sin(a+.25),z+rng.uniform(.31,.76)*k))
    cap=(x+.23*k*cos(q),y+.23*k*sin(q),z+rng.uniform(.74,1.09)*k)
    for j in range(6):
        quad(base[j-1],base[j],rim[j],rim[j-1],c,'leaf')
        tri(rim[j-1],rim[j],cap,c,'leaf')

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
    # Successive ridges use relatively cool albedos to preserve the humid horizon.
    for layer,(cx,col) in enumerate(((1470,(93,110,98)),(2090,(110,125,124)),(2750,(127,140,143)))):
        old=None
        for k in range(13):
            x=cx+(k-6)*67
            row=[]
            for j in range(147):
                y=(j-72)*45
                profile=.86+.31*_n(y,cx,327)+.19*_n(y,cx,136)+.08*_n(y,cx,61)
                d=abs((k-6+1.79*_n(y,x,259))/6)
                z=(-5+(96+layer*101)*profile*max(0,1-d**1.41)+15*_n(y,x,117)+6*_n(y,x,54)
                    +17*_n(y,x,66)+7*_n(y,x,24)-18*abs(_n(y,x,114)))
                row.append((x,y,z if 0<k<12 else -5))
            if old:
                for a,b,c,d in zip(old,row,row[1:],old[1:]):
                    quad(a,b,c,d,col,'plain')
            old=row

def hills():
    rng=Random(192905)
    _terrain(range(-1544,-288,13),range(-392,2253,16),_shou,rng)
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
    for j in range(22):
        yy=293+45*j
        row=[]
        for i in range(65):
            xx=-398+31*i
            rise=_sat((yy-302)/390)
            z=(-.62+rise*(23+17*_n(xx,yy,178)+12*_n(xx,yy,104)+4*_n(xx,yy,46)))
            if j==21:z=-4.5
            row.append((xx,yy,z))
        if prev:
            for a,b,c,d in zip(prev,row,row[1:],prev[1:]):
                f=12*_n(a[0],a[1],106)
                quad(a,b,c,d,(90+f,100+f,70+f),'grass')
        prev=row
    _east()
