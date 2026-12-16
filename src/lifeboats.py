"""Open pulling boats, with ash oars, thwarts and two suspended falls.

These are conjectural details of the pale boats carried by our model.
Dimensions are in metres. The red bottom and the way the boat is slung
do not identify the steamer. Boat coordinates are local to the gunwale.
"""
from math import sin,cos,pi,acos
from random import Random
import geo as g
from geo import add,sub,mul,norm,rod,quad,beam,tri,box,at
from hawser import round_tube,sheave,smooth
from hatchwork import BOARDS

WOOD='wood'
IRON='metal'
TAR='463931'
BRASS='8b7049'
PAINT='d8cebb'
KEEL='633e2d'
WHITE=('c8bda8','d2c7b4','c9c1af','d5c8b2')
RED=('733629','7c382f','813a2e','883a2f','8c3f32')


class PullingBoat:
    def __init__(self,length,beam,depth,side,seed):
        self.half=length*.5
        self.hip=beam*.5
        self.depth=depth
        self.side=side
        self.seed=seed
        self.rng=Random(3618+85*seed+side)

    def rise(self,t):
        return .156*t*t+.092*t**4+.046*t**3

    def breadth(self,t):
        return self.hip*(1.-.943*abs(t)**2.46-.013*t**3)

    def mould(self,t,v,inner=False):
        # Keel amidships is the origin. Both stems rake out and the
        # breadth tapers towards the ends independently of the sheer.
        rad=abs(v)*1.543
        q=self.breadth(t)
        x=self.half*t-.413*t**3*(1.-abs(v))**1.67
        y=(q-(.022 if inner else .0))*sin(rad)
        h=self.rise(t)+self.depth*(1.-cos(rad))/.97221
        if inner:
            x-=.024*t
            h+=.032-.024*abs(v)
        return x,y if v>=0. else -y,h

    def offset(self,t,v,d):
        x,y,z=self.mould(t,v)
        return (x,y+d*sin(v*1.543),z-d*cos(v*1.543))

    def shell(self,colour=None):
        # Eight laps with a narrow bevel over each plank edge. The body
        # is hollow. The inner and outer skin meet along the gunwales.
        def section(t):
            q=[]
            for sign in (-1,1):
                edge=[]
                for j in range(8):
                    if colour is not None:
                        paint=colour if j!=7 else '574333'
                    else:paint=RED[j] if j<5 else WHITE[(j+self.side)%4]
                    a=j/8.
                    edge.extend([(self.mould(t,sign*a),paint),
                                 (self.offset(t,sign*(a+.117),.007),paint)])
                edge.append((self.mould(t,sign),'78614a'))
                if sign<0:q.extend(edge[::-1][:-1])
                else:q.extend(edge)
            for j in range(12,-13,-1):
                q.append((self.mould(t,j/12,True),'957456' if abs(j)>6 else '846447'))
            return q
        n=46
        for j in range(n+1):
            t=j*2/n-1.
            q=section(t)
            if j:
                for k in range(len(q)):
                    tone=(q[k-1][1] if k<=16 else q[k][1]) if k<33 else q[k][1]
                    if not k or k==33:tone='68503b'
                    # The exterior planks are painted. Use the opaque
                    # marine coating over both the bends and the stems.
                    quad(p[k-1][0],p[k][0],q[k][0],q[k-1][0],tone,IRON if 0<k<33 else WOOD)
            if j in (0,n):
                # Close each side of the end grain back to its inner
                # neighbour. The two stem posts below close the rake.
                for s in (-1,1):
                    def a(i):return q[16+s*i][0]
                    def b(i):return q[45-s*i][0]
                    for k in range(4):
                        i=4*k
                        m=3*k
                        A=(a(i),a(i+1),a(i+2),a(i+3),a(i+4))
                        B=(b(m),b(m+1),b(m+2),b(m+3))
                        for face in ((A[0],A[1],B[1],B[0]),(A[1],A[2],B[1]),
                                     (A[2],A[3],B[2],B[1]),(A[3],A[4],B[3],B[2])):
                            g.poly(face if (j==n)==(s>0) else face[::-1],'80583d',WOOD)
            p=q
        for s in (-1,1):
            path=[self.mould(i/36,s) for i in range(-36,37)]
            round_tube(g,path,.031,'765138',10,WOOD)
            path=[self.offset(i/36,s*.932,.014) for i in range(-36,37)]
            round_tube(g,path,.013,'75533f',7,WOOD)
            for j in range(8):
                # Use the same lands, including the bevel, at each end.
                def outside(k):
                    h=j/8
                    return (self.mould(s,h*k),self.offset(s,(h+.117)*k,.007),
                            self.mould(s,(h+.125)*k))
                shade=colour or (RED[j] if j<5 else WHITE[(j+self.side)%4])
                a,b=outside(s),outside(-s)
                if j:quad(a[0],b[0],b[1],a[1],shade,IRON)
                else:tri(a[0],b[1],a[1],shade,IRON)
                quad(a[1],b[1],b[2],a[2],shade,IRON)
        # Run a single timber under the forefoot and up both stems.
        # Adjacent sections share all corners even as the post turns up.
        path=[]
        for i in range(24,0,-1):
            x,_,h=self.mould(-1.,i/24)
            path.append((x,0.,h))
        path.extend(self.mould(j/23.,0.) for j in range(-23,24))
        for i in range(1,25):
            x,_,h=self.mould(1.,i/24)
            path.append((x,0.,h))
        for i,p in enumerate(path):
            u,_,v=norm(sub(path[min(len(path)-1,i+1)],path[max(0,i-1)]))
            w=.029+.014*min(1.,min(i,len(path)-1-i)/18.)
            ring=[add(p,(-v*y,x*w,u*y)) for x,y in ((-1,-.029),(-.87,-.036),(.87,-.036),
                      (1,-.029),(1,.022),(.85,.026),(-.85,.026),(-1,.022))]
            if i:
                for j in range(len(ring)):
                    quad(prev[j-1],prev[j],ring[j],ring[j-1],KEEL,WOOD if 22<i<73 else IRON)
            else:g.poly(ring[::-1],KEEL,WOOD)
            prev=ring
        g.poly(ring,KEEL,WOOD)

    def interior(self):
        # Bent ribs, side stringers and a narrow bottom board.
        for i in range(-7,8):
            t=i*.119
            if i in (-7,7):t*=.976
            ribs=[self.mould(t,j/14,True) for j in range(-14,15)]
            round_tube(g,ribs,.019,'77583d',7,WOOD)
        for side in (-1,1):
            path=[add(self.mould(j/24,side*.872,True),(0.,-.014*side,0.)) for j in range(-22,23)]
            round_tube(g,path,.026,'685038',8,WOOD)
        for j in range(-2,3):
            level=.243+.002*abs(j)
            length=(1.-.033*abs(j))*self.half*.64
            box((0.,.12*j,level),(2*length,.113,.036),'9c7c55' if j%3 else '8a6442',WOOD)
        for t in (-.474,-.171,.172,.481):
            z=self.rise(t)+.038
            box((t*self.half,0.,.5*(z+.227)),(.058,.213,.227-z),'715038',WOOD)
        # Five level thwarts. Scribe both ends to the inner skin.
        width=.237 if self.half>3. else .199
        seat=self.depth*.624
        def point(x,sign,z):
            t=x/self.half
            theta=acos(1.-.97221*(z-.012-self.rise(t))/self.depth)
            y=(self.breadth(t)-.025)*sin(theta)
            return (x,sign*y,z)
        for i,t in enumerate((-.557,-.279,-.013,.251,.524)):
            x=t*self.half
            p=[point(x+u*width*.5,s,seat) for u,s in ((-1,-1),(1,-1),(1,1),(-1,1))]
            q=[point(a,1 if b>0 else -1.,seat-.048) for a,b,_ in p]
            shade=BOARDS[(i+self.side)%len(BOARDS)]
            g.poly(p,shade,WOOD)
            g.poly(q[::-1],BOARDS[3],WOOD)
            for j in range(4):quad(p[j-1],q[j-1],q[j],p[j],BOARDS[5],WOOD)
            for s in (-1.,1.):
                u,y,z=point(x,s,seat)
                beam((x,y-.031*s,z-.031),(x,y-.16*s,z-.207),.043,.075,'5c4531',WOOD)
                rod((u,y-s*.082,z-.016),(u,y-s*.082,z+.004),.014,'635348',IRON,9)
                # Socket and paired thole pins stand proud of the rail.
                p=self.mould(t+.077,s)
                x0,y0,h0=p
                box(add(p,(0.,0.,.042)),(.139,.072,.047),'665139',WOOD)
                for delta in (-.049,.049):
                    rod((x0+delta,y0,h0+.019),(x0+delta,y0,h0+.123),
                        .0145,'816447',WOOD,9,.011)
        # Long stowed oars lie over the thwarts. Stagger both blades
        # so that the two boats do not share one flat set of highlights.
        for j in range(3):
            x0=self.rng.uniform(-.151,.169)
            y0=self.side*(.339-.142*j)
            a=self.rng.uniform(-.012,.009)+(pi if self.side*(j-1)>0 else 0.)
            self.oar(x0,y0,seat+.031,a,j)
        for s in (-1.,1.):
            t=s*.81
            x=self.half*t
            b=self.breadth(t)-.185
            box((x,0.,seat+.092),(.274,2*b,.056),BOARDS[4],WOOD)
            box((x,0.,seat-.098),(.208,.212,.341),'695137',WOOD)
            for j in range(2):
                box((x-.107,j*.102-.051,seat-.095),(.018,.094,.291),'816547',WOOD)

    def oar(self,x,y,z,a,j):
        length=self.half*.653
        paint=('997249','77553a','9d7a4f')[j]
        with at((x,y,z),a):
            rod((-length,0.,0.),(-length+.148,0.,0.),.017,'906d47',WOOD,9,.019)
            rod((-length+.141,0.,0.),(-length*.101,0.,0.),.021,paint,WOOD,12,.031)
            rod((-length*.106,0.,0.),(length*.614,0.,0.),.031,paint,WOOD,12,.021)
            rod((-.531,0.,0.),(-.331,0.,0.),.034,'71533a',WOOD,12)
            for k,(u,span,d) in enumerate(((.592,.02,.021),(.742,.056,.016),(.97,.063,.012),(1.,.057,.010))):
                p=[(u*length,span*c,d*s) for c,s in g.circle(10)]
                if k:
                    for i in range(10):quad(q[i-1],q[i],p[i],p[i-1],paint,WOOD)
                q=p
            g.poly(p,'644a34',WOOD)

    def grip(self,t,floor):
        s=self.side
        x=self.half*t
        y=-s*1.014
        z=self.mould(t,s)[2]
        # The strap on the inboard side returns over the gunwale and
        # under the keel. Its lower return is tensioned to the deck eye.
        def shape(w):
            rim=self.breadth(w)
            u=w*self.half
            p=[(u,y,floor+.078),(u,y,z-.228),(u,-s*(rim+.045),z+.003),
               (u,-s*(rim+.017),z+.062),(u,0.,z+.079),
               (u,s*(rim+.017),z+.062),(u,s*(rim+.047),z+.008)]
            for j in range(16,-14,-1):
                v=s*j/17.
                u,b,h=self.offset(w,v,.033+.016*max(0.,1.-abs(v)*8.))
                p.append((u,b,h))
            p.extend(((u,y,floor+.282),(u,y,floor+.078)))
            return p
        a,b=shape(t-.0083),shape(t+.0083)
        for i in range(1,len(a)):quad(a[i-1],b[i-1],b[i],a[i],'6c5140','fabric')
        for row in (a,b):round_tube(g,row,.006,'815d43',6,'straw')
        box((x,y,floor+.032),(.157,.142,.074),TAR,IRON)
        rod((x-.06,y,floor+.082),(x+.06,y,floor+.082),.026,BRASS,IRON,10)

    def cradles(self,floor):
        s=self.side
        for sign in (-1,1):
            t=.508*sign
            x,y=t*self.half,-s*1.037
            level=-.106
            base=(x,y,floor)
            box((x,y,floor+.022),(.224,.192,.053),'635745',IRON)
            rod(base,(x,y,level),.057,'928370',IRON,16)
            beam((x,y,level),(x,s*.591,level),.127,.112,'756758',IRON)
            beam((x,y,floor+.188),(x,.011*s,level),.074,.057,'504338',IRON)
            for c in (-1,1):
                station=self.offset(t,c*.177,.059)
                beam((x,.214*c,level),station,.139,.084,'6b523c',WOOD)
                for j in range(1,10):
                    a=self.offset(t,c*j*.052,.033)
                    b=self.offset(t,c*(j+1)*.052,.033)
                    beam(a,b,.121,.064,'73563e',WOOD)

    def davits(self,floor):
        for sign in (-1,1):
            x=sign*self.half*.768
            y=-self.side*1.238
            base=floor
            rod((x,y,base+.092),(x,y,2.183),.091,PAINT,IRON,20,.079)
            for start,end,lo,hi,shade in ((-.007,.047,.173,.173,'7b715e'),(.043,.158,.151,.11,'bcb29d'),
                                           (.138,.288,.113,.11,'a09983'),(.264,.296,.119,.118,TAR),
                                           (2.571,2.603,.096,.096,'807660')):
                rod((x,y,base+start),(x,y,base+end),lo,shade,IRON,22,hi)
            for k in range(6):
                a=k*pi/3.
                p=(x+.139*cos(a),y+.139*sin(a),base+.039)
                rod(p,add(p,(0.,0.,.039)),.017,BRASS,IRON,6)
            high=2.707
            p=(x,y,2.128)
            q=(x,0.,high)
            # Bend the davit into an inclined head above the boat.
            path=smooth([(x,y,1.771),p,(x,y*.951,2.235),(x,y*.828,2.307),q],.067)
            round_tube(g,path,.079,PAINT,16)
            rod((x,y,1.892),(x,y*.184,high-.101),.024,'867963',IRON,10)
            top=(x,0.,high-.188)
            bottom=(x,0.,1.731)
            for p in (top,bottom):
                sheave(g,p,.086,pi/2,hook=False,wrapped=False)
                d=1. if p==top else -1.
                around=[add(p,(.071*cos(pi*j/20.),0.,d*.071*sin(pi*j/20.))) for j in range(21)]
                round_tube(g,around,.011,'715940',9,'straw')
            for u in (-1,1):
                rod((x+.071*u,0.,top[2]),(x+.071*u,0.,bottom[2]),.011,'715940','straw',9)
                beam((x,.059*u,top[2]),(x,.059*u,high-.042),.016,.054,'675847',IRON)
                rod((x,.059*u,top[2]),(x,.059*u,top[2]+.043),.025,'675847',IRON,14)
                for z in (top[2],bottom[2]):
                    rod((x,.038*u,z),(x,.077*u,z),.019,BRASS,IRON,12)
                    rod((x,.068*u,z),(x,.081*u,z),.023,BRASS,IRON,12)
                    rod((x,.080*u,z),(x,.086*u,z),.013,'524632',IRON,6)
                end=self.mould(.768*sign,u)
                end=(x,u*.312,end[2]-.062)
                beam((x,u*.059,1.731),(x,u*.039,1.592),.019,.054,'68523e',IRON)
                rod((x,.039*u,1.592),end,.017,'6e533d','straw',10)
                rod((x,u*.312,end[2]-.257),end,.032,'4f4437',IRON,12)
                rod((x,u*.312,end[2]-.14),(x,u*(self.breadth(.768*sign)-.038),end[2]-.137),
                    .027,'675747',IRON,10)
            # Lead back over the side fairlead to a horn on the stem.
            guide=(x+.101,y*.167,high-.149)
            fair=(x+.107,y,1.981)
            path=[add(top,(.071,0.,0.)),(x+.095,y*.088,high-.165),guide,
                  (x+.102,.242*y,high-.188),(x+.107,.94*y,2.032),fair,
                  (x+.107,y,1.852),(x+.107,y,1.011),(x+.098,y+.029,.915),
                  (x+.087,y+.008,.868),(x+.108,y-.031,.897),(x+.137,y-.016,.932)]
            round_tube(g,smooth(path,.027),.011,'8f774f',9,'straw')
            rod((x,y,.899),(x+.153,y,.899),.027,'594b39',IRON,12)
            rod((x+.147,y,.899),(x+.162,y,.899),.043,BRASS,IRON,12)
            for j,(u,v,z) in enumerate((guide,fair)):
                # A narrow metal eye guides the fall, clear of the pipe.
                def ring(a):
                    d=.026*sin(a)
                    return (u+.026*cos(a),v+(d if j else -.25*self.side*d),z+(0. if j else d))
                round_tube(g,[ring(2*pi*k/16.) for k in range(17)],.007,'755c45',8,IRON)
                rod((x,v,z+(0. if j else .051)),ring(pi),.016,'6f5841',IRON,10)


def suspended(side):
    with at((-5.9,4.62*side,7.309)):
        boat=PullingBoat(6.6,1.83,1.128,side,1)
        boat.shell()
        boat.interior()
        floor=6.2575-7.309
        for t in (-.351,.342):boat.grip(t,floor)
        boat.cradles(floor)
        boat.davits(floor)
