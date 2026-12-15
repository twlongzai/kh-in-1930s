"""Takao, ca.1930. Selected streets in a geographically compressed harbour district."""
import os,sys,time,random,math,importlib
from geo import *
import street,shops,port,people,trees
from random import Random
r=Random(1930)
def put(name,x,y,z,rot,func,*args):
    with group(name,(x,y,z),rot):func(*args)
def human(x,y,role,rot=0,z=0):
    put('人物・'+role,x,y,z,rot,people.person,r.randrange(10000),role)
def tree(x,y,i,h,palm=False):
    put('椰樹' if palm else '行道樹',x,y,0,0,trees.palm if palm else trees.shade,i,h)
def cable(x,y,rot,positions):
    with group('配電・街燈',(x,y,0),rot):
        for i,t in enumerate(positions):
            with at((t,0,0)):street.pole(i)
            if i:street.wires((positions[i-1],0,0),(t,0,0))
def row(name,start,y,count,w,seed):
    for i in range(count):
        x=start+(i+.5)*w
        put(name+f' {seed+i:02d}',x,y,0,0 if y>0 else pi,shops.shop,seed+i,w,'horie')
def kerb(x,y,length,rot=0):
    with group('雨溝與石緣',(x,y,0),rot):
        box((length*.5,.52,.034),(length,1.03,.068),'958876','concrete')
        box((length*.5,-.18,.002),(length,.375,.014),'524d3c','soil')
        for i in range(round(length)):
            l=length/round(length)
            box(((i+.5)*l,.023,.052),(l-.012,.174,r.uniform(.093,.119)),r.choice(['968e80','888174','a29a87','9a9487']),'concrete')
            if i%6 in (1,2):box(((i+.5)*l,-.206,.044),(l-.009,.42,.065),'82796b','stone')
            elif i%7==0:
                for j in range(13):box((i*l+j*.075,-.17,.028),(.038,.36,.054),'554f44','metal')
        # Small stones and dry leaves collect near the gutter.
        for j in range(int(16*length)):
            q=r.uniform(.018,.075)
            with at((r.random()*length,-.37-r.random()**4*1.4,.004),r.random()*6):
                tri((-q*.6,0,0),(0,-q*.37,.002),(q*.5,0,r.random()*.013),r.choice(['988262','635743','847860','c4b293','b3905c']),'soil')
def district():
    with group('岸線・地被'):
        box((0,495,-2.55),(2800,1120,5.076),'9c8d73','soil')
        box((0,-57.2,-1.503),(540,15.6,2.994),'a0917b','dirt')
        box((0,-64.86,-1.51),(540,.27,2.97),'796f60','stone')
        for x in range(-269,270,2):box((x,-64.8,-.079),(1.988,.55,.162),'a79c88','concrete')
        for x in (-700,700):box((x,-62,-1.9),(860,6,3.78),'756b56','sand')
        box((0,0,-.062),(410,13.7,.124),'b2a187','dirt')
        box((-65,49,-.064),(15,197,.126),'ad9a83','dirt')
        box((2,15,-.069),(10,129,.13),'ac967e','dirt')
        box((0,-32,-.052),(458,13,.096),'a89478','dirt')
        for j in range(8):box((0,39+j*35,-.067),(690,10,.113),'a99981','dirt')
    row('堀江町・北',-52,6.9,8,6,18)
    row('堀江町・北',8,6.9,9,5.5,5)
    row('堀江町・南',-52,-6.9,8,6,34)
    row('堀江町・南',8,-6.9,9,5.5,49)
    row('堀江町・東',70,6.9,7,6,70)
    row('堀江町・東',70,-6.9,7,6,83)
    for x,l in [(-52,48),(8,49.5),(70,42)]:
        kerb(x,5.88,l);kerb(x+l,-5.88,l,pi)
    cable(0,5.38,0,[-50,-27,-5,17,39,55,78,102,125])
    cable(0,-5.44,pi,[-101,-77,-53,-29,-9,11,33,52])
    for i,t in enumerate([-36,-13,13,34,48,74,94]):
        put('自轉車',t,(-1)**i*4.91,0,.13+i%2*3.1,street.bike,i)
    for x,y,role,a in [(-44,4.1,'lady',1.36),(-43,4.5,'student',-1.42),(-38.6,3.4,'farmer',1.54),(-32,-2.7,'worker',1.7),(-27,-4.1,'sugar',-1.7),(-23,3.8,'clerk',-1.22),(-21,4.22,'merchant',1.85),(-18,-4.56,'lady',-1.35),(-14.6,2.35,'porter',-1.55),(-10,5,'merchant',.85),(-9.3,4.6,'clerk',-1.75),(-7.3,-2.4,'rail',-1.3),(-3.6,-4.2,'student',.5),(2.1,2.4,'police',-1.1),(4,-1.9,'teacher',-2.4),(8.5,5.1,'lady',-.3),(11,4.36,'kimono',-1.6),(14.55,4.93,'doctor',1.2),(17,-3.3,'builder',-1.1),(19.4,-4.6,'worker',1.6),(23,3.56,'porter',-1.52),(29,4.32,'farmer',1.57),(34,-4,'miner',-1.5),(40,2,'merchant',-1.6),(51,4.21,'gentry',1.5),(52,4,'lawyer',-1.8),(78,3,'rail',-1.3)]:
        human(x,y,role,a)
    for i,(x,y) in enumerate([(-40,-4.3),(-20,4.66),(12,-4.26),(27,4.6),(49,-4.06)]):
        put('荷車',x,y,0,-.17+i%2*3,people.cart,i+1)
    for i in range(12):
        y=-25.5+5.7*i
        put('山下町・商店 '+str(i),-72.5,y,0,pi/2,shops.shop,[6,11,5,8,0,1,15,24,9,13,28,29][i],5.7,'yamashita')
    kerb(-71.45,-28.35,68.4,pi/2)
    cable(-70.74,0,pi/2,[-44,-22,-.47,25,45,58,88,110,132])
    for i,y in enumerate([-39,-26,-14,-6,7,15,23,33,42,53,74,81,91,107,119]):
        tree(-58.2+r.uniform(-.45,.45),y,110+i,r.uniform(8.0,12.6),i%3!=0)
    for i,y in enumerate([-41,-21,-11,8,15,30,42,50,75,82,94]):
        tree(-55.1,y,162+i,r.uniform(6,9),False)
    for i,y in enumerate([-20,-13,-7,3,7,12,20,24,36,45,53,62,74,85]):
        human(-69.45 if i%3 else -60.1,y,['lady','worker','teacher','merchant','gentry','clerk','police','student','doctor','farmer','merchant','lawyer','clerk','police'][i],pi*(i%2)+.28)
    put('自轉車',-73.28,-2,.13,1.58,street.bike,3)
    put('荷車',-69.1,15,0,1.64,people.cart,2)
    if Path('src/civic.py').exists():
        import civic
        put('原打狗公館・高雄州廳',-78,70,0,pi/2,civic.hall)
        put('湊町・市役所',-139,8,0,0,civic.office)
        for k,yy in enumerate([58,63.5,76.5,82]):tree(-75.6,yy,942+k,12+k%2,True)
        for i in range(9):
            tree(-74.3 if i<5 else [-145,-132,-151,-155][i-5],[47,53,86,93,98,6,5.6,5.8,6.5][i],203+i,10+i%3,True)
        for x,y,role,a in [(-148,2,'teacher',1.42),(-146.75,1.94,'lawyer',-1.24),(-136.4,2.8,'police',-.65),(-132.1,.4,'lady',-1.04),(-130,2.4,'clerk',.9)]:human(x,y,role,a)
        for i in range(5):human([-72.05,-71.05,-72.085,-69.8,-72.29][i],[64,65,69,72,77][i],['gentry','clerk','police','kimono','merchant'][i],i*1.65)
def docks():
    for i in range(-8,9):
        put('碼頭・貨棧 '+str(i),25*i,-65,0,0,port.quay,[0,1,2,3,4,6,1,3,0,1,2,7,4,0,1,2,3][i+8]+12*(i+8))
    for i,x in enumerate([-190,-158,-125,-93,-45,-15,18,49,80,173,204]):
        put('岸壁上屋 '+str(i),x,-52.2,0,0,port.warehouse,i)
    put('榮町・肥料工場',124,-52,0,0,port.factory,0)
    for i,x in enumerate([-137.5,12.5,162.5]):
        with group('繫泊貨輪 '+str(i),(x,-72,-1.65)):
            port.steamer(i);port.moor(7,-12.5)
    for i,(x,y,a) in enumerate([(-84,-69,.05),(-65,-68,-.15),(-43,-75,.36),(58,-68,-.07),(75,-72,.32),(89,-76,-.84),(-22,-98,-.62),(-62,-125,.2),(107,-109,-.5),(134,-160,-.23),(-148,-212,.31),(-176,-119,1)]):
        put('小船 '+str(i),x,y,-1.65,a,port.fishing,i)
    for j in range(5):put('錨地',-290+j*148,-230-j%3*74,-1.65,.34-j*.13,port.steamer,j+2)
    for i,x in enumerate([-81,-75,-53,-40,-33,-19,-16,-10,-4,3,7,12,22,28,31,37,44,51,59,71,86,92,98,106,112,118,131,139,144]):
        human(-20 if x==-19 else x,(-58.25 if x==-19 else -61.30 if x in (-10,92,106,118) else -61.93 if i%2 else -58.59),['worker','porter','rail','sugar','worker','clerk','merchant','builder'][i%8],(-1)**i*1.57,.01)
    for i,x in enumerate([-56,-32,1,41,72,101,157]):put('棧橋荷車',x,-59.92,.012,pi if i%2 else 0,people.cart,i)
    cable(0,-34,0,list(range(-190,216,26)))
def filler(x,y):
    w=r.uniform(5,8);d=r.uniform(7.4,11.8);h=r.choice([3.25,3.54,3.9,5.8,6.4,6.6])
    c=r.choice(['866551','957261','ac9a80','ad694e','d2c3ac','bfb394','c5bca9','78624f'])
    m=r.choice(['wood','plaster','brick'])
    box((x,y,h/2-.02),(w,d,h),c,m)
    c=r.choice(['5b514a','594f49','4d4842','66594a','6d6057','584e42','594e4c'])
    H=h+r.uniform(1.25,2.4)
    for k in [-1,1]:
        e=y+k*(d*.5+.45);a=x-w/2-.25;b=x+w/2+.25
        quad((a,e,h-.02),(b,e,h-.02),(b,y,H),(a,y,H),c,'roof')
        tri((a,e,h-.02),(a,y,H),(a,y,h-.02),'776251','wood')
        tri((b,e,h-.02),(b,y,H),(b,y,h-.02),'776251','wood')
        for j in range(3):
            box((x+(j-1)*w*.29,y+k*(d*.5+.016),1.57),(1.24,.07,1.75),'483c33','wood')
            if h>4:box((x+(j-1)*w*.29,y+k*(d*.5+.016),4.24),(1.1,.07,1.34),'49413b','glass')
    box((x,y,H),(w+.62,.21,.145),c,'roof')
def town():
    for j in range(-1,16):
        for k in range(-5,9):
            with group('市街・遠景'):
                for l in range(6):
                    x=k*54+l*8.15-17.5
                    y=19+j*17.5+r.uniform(-.55,.55)
                    if j==-1 or (j==0 and -177<x<117):continue
                    if -99<x<-40 and y<107:continue
                    if -120<x<-73 and 38<y<104:continue
                    if -170<x<-110 and -8<y<51:continue
                    if (-11<x<11 and y<150) or (58<x<68 and y<100):continue
                    if abs(y-36.5)<1.2 and abs(x)<55:y=27
                    if r.random()<.87:filler(x,y)
    for i in range(48):
        x=r.uniform(-194,202);y=r.uniform(43,130)
        if -118<x<-51 and y<106:continue
        tree(x,y,1120+i,r.uniform(8.6,13.6),i%4!=0)
    for i in range(18):
        tree(119+i*10,(-1)**i*(6.8+i%3),430+i,7.3+r.random()*4,i%3==0)
    for i in range(9):
        tree(-99-i*7,[-7,26,22,24,27,26,26,25,25][i],635+i,8+i%4)
    for i in range(10):
        tree(-85-i*4,41+sin(i)*3,930+i,r.uniform(7,11),i%3==0)
    if Path('src/background.py').exists():
        import background
        with group('山海・遠景'):background.hills()
if __name__=='__main__':
    from wayside import roadsides
    for fn in (district,docks,town,roadsides):
        t=time.time();fn();print(fn.__name__,len(batch),sum(len(b) for _,b in batch)//40,round(time.time()-t,2),flush=True)
    save()
