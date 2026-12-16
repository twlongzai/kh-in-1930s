"""Peddlers' timber trays, mats, rattan, water jars, calabashes and a canvas shade."""
from geo import *
from random import Random
import stall_goods
def stall(seed,cover=True):
    r=Random(seed)
    wood='765332'
    for x in [-.86,.86]:
        for y in [-.34,.34]:box((x,y,.39),(.061,.061,.78),wood,'wood')
        beam((x,-.38,.25),(x,.38,.25),.047,.044,'946842','wood')
    for j in range(6):box((0,(j-2.5)*.158,.77),(1.99,.151,.051),'926a46','wood')
    for s in [-1,1]:beam((-.94,s*.38,.70),(.94,s*.38,.70),.062,.122,wood,'wood')
    for j in range(3):
        x=(j-1)*.636
        for s in [-1,1]:
            box((x,s*.344,.876),(.60,.035,.143),'a67c51','wood')
            box((x+s*.30,0,.881),(.027,.69,.178),'a87f57','wood')
        for k in range(4):
            for h in range(5):
                f=r.uniform(.063,.083)
                c=r.choice([['ad5427','c9882a','d19a36'],['69803d','a1a355','7c8c32'],['92532d','d5ae4b','9b9237']][(seed+j)%3])
                p=(x+.134*(k-1.5)+.012*r.random(),(h-2)*.135,.804+f+r.random()*.023)
                phase=seed*.73+j*2.74+k*.168+h*3.771
                stall_goods.citrus(*p,f*.924,c,phase,sin(phase)>-.348)
                if h in (1,2,3) and k in (1,2):
                    delta=(.052+.009*cos(phase),.042+.013*sin(phase),.098+.012*cos(phase))
                    stall_goods.citrus(*add(p,delta),f*.92,c,phase+.77,True)
    for i in range(2):
        stall_goods.wicker(-.36+i*.75,-.09,.003,.179,.222,.425+.009*i,seed+i)
    if not cover:return
    for x in (-1.15,1.15):
        rod((x,.47,0),(x,.47,2.82),.03,'886139','wood',9,.022)
        beam((x,.56,2.71),(x,-.96,2.21),.046,.06,wood,'wood')
        rod((x,.47,1.62),(x,-.66,2.295),.014,wood,'wood')
    for y,z in [(.51,2.76),(-.97,2.25)]:rod((-1.21,y,z),(1.21,y,z),.023,wood,'wood')
    color=r.choice(['8d5933','7f4f38','a68a65','485f65'])
    def edge(t,u):
        return (2.55*(t-.5),.55-u*1.58,2.8-.52*u-.065*sin(u*pi)-.065*sin(t*pi)+.008*sin(t*57))
    for j in range(32):
        t,v=j/32,(j+1)/32;c='c9b998' if j in [2,3,28,29] else color
        for k in range(6):quad(edge(t,k/6),edge(v,k/6),edge(v,(k+1)/6),edge(t,(k+1)/6),c,'fabric')
        a,b=edge(t,1),edge(v,1)
        quad(a,b,add(b,(0,-.018,-.143)),add(a,(0,-.018,-.143)),c,'fabric')
def paving(x,y,w,d,height,base,seed):
    """A supported cover with eased edges and a few chips at the arrises."""
    r=Random(seed)
    hw,hd=w/2,d/2
    nick=[r.uniform(.004,.016) for j in range(4)]
    lap=r.uniform(.005,.009)
    def loop(inset):
        a,b=hw-inset,hd-inset
        q=[max(.002,c-inset*.536) for c in nick]
        return [(-a+q[0],-b),(a-q[1],-b),(a,-b+q[1]),(a,b-q[2]),
                (a-q[2],b),(-a+q[3],b),(-a,b-q[3]),(-a,-b+q[0])]
    def ring(inset,h):
        return [(x+a,y+b,h) for a,b in loop(inset)]
    rows=[ring(0.,-.023),ring(.00041,height-lap),ring(.0031,height-.0018),ring(lap,height)]
    tone=tuple(bytes.fromhex(base))
    def colour(delta):
        return tuple(max(0,min(255,c+delta)) for c in tone)
    for k,(a,b) in enumerate(zip(rows,rows[1:])):
        for j in range(8):
            value=r.choice((-1,0,1))+(-7,1,3)[k]
            quad(a[j-1],a[j],b[j],b[j-1],colour(value),'concrete')
    for k in range(1,7):
        tri(rows[-1][0],rows[-1][k],rows[-1][k+1],base,'concrete')
        tri(rows[0][0],rows[0][k+1],rows[0][k],colour(-21),'concrete')


def roadsides():
    r=Random(1942)
    for i,(x,y,a) in enumerate([(-45,4.98,0),(-30,4.91,0),(-15,-4.92,pi),(27,-4.92,pi),(38,4.9,0),(-69.69,29,pi/2)]):
        with group('挑販・青果',(x,y,0),a):stall(30+i,i%3!=2)
    for X,Y,z,rot,L in [(-74,46,0,pi/2,47),(-160,2.6,0,0,42)]:
        with group('官舍・道路側溝',(X,Y,z),rot):
            for j in range(L):
                local=Random(2971*L+j)
                if L//2-2<=j<=L//2+2:
                    paving(j,-1.16,.993,.562,.117+local.uniform(-.001,.001),
                           local.choice(('908372','8d816d','948773','968a7a')),2224+j)
                else:
                    paving(j,-1,.992,.24,.0785,'9c927d',8376+j)
                    box((j,-1.26,.009),(.99,.26,.052),'665e48','soil')
            for j in range(2600):
                x=r.uniform(-.5,L-.5);y=-1.43-r.random()**2*1.8
                a=r.uniform(.009,.064)
                tri((x,y,.004),(x+a,y-.36*a,.005),(x+1.3*a,y+a*.5,.012),r.choice(['766441','988c67','c59a61','746754']),'soil')
    with group('路旁・雜草'):
        for i in range(380):
            x=r.choice([-1,1])*r.uniform(9,51)
            y=r.choice([-1,1])*r.uniform(5.32,5.64)
            # A few seedlings grow in a crack, others trail over the
            # drain lip. Their tips taper and bend down independently.
            local=Random(41341+i*1367)
            vigour=local.uniform(.39,1.03)
            length=local.randint(4,12)
            heading=local.random()*2*pi
            for j in range(length):
                a=heading+j*2.39996+local.uniform(-.62,.62)
                c,b=cos(a),sin(a)
                h=vigour*local.uniform(.061,.174)
                w=vigour*local.uniform(.0027,.0064)
                x0=x+local.uniform(-.015,.017)
                y0=y+local.uniform(-.013,.013)
                reach=local.uniform(.29,.89)
                droop=local.uniform(.1,.79)
                bend=local.uniform(-.25,.19)
                col=local.choice(['788048','64693a','868445','927c47','62703a'])
                rows=[]
                for t,width in ((0.,.63),(.31,1.),(.68,.59),(.891,.23),(1.,0.)):
                    d=h*reach*t*(.31+.82*t)
                    z=h*(t-droop*t**3)-.0025
                    turn=h*bend*t*t
                    rows.append([(x0+c*d-b*(turn+k*w*width),
                                  y0+b*d+c*(turn+k*w*width),
                                  z+.18*k*w*width) for k in (-1,1)])
                for k,shade in enumerate((.61,.87,1.036)):
                    quad(*rows[k],*rows[k+1][::-1],stall_goods.tint(col,shade),'leaf')
                tri(*rows[-2],rows[-1][0],stall_goods.tint(col,1.17),'leaf')
