"""Peddlers' timber trays, mats, rattan, water jars, calabashes and a canvas shade."""
from geo import *
from random import Random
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
                ell(p,(f,f*.94,f),c,'plain',7)
                if h in (1,2,3) and k in (1,2):ell(add(p,(.05,.04,.108)),(f,f,f),c,'plain',7)
    for i in range(2):
        x=-.36+i*.75
        rod((x,-.09,0),(x,-.09,.442),.179,wood,'straw',14,.23)
        for j in range(6):rod((x,-.09,.08*j),(x,-.09,.08*j+.018),.189+j*.009,'ab834f','straw',16)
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
def roadsides():
    r=Random(1942)
    for i,(x,y,a) in enumerate([(-45,4.98,0),(-30,4.91,0),(-15,-4.92,pi),(27,-4.92,pi),(38,4.9,0),(-69.69,29,pi/2)]):
        with group('挑販・青果',(x,y,0),a):stall(30+i,i%3!=2)
    for X,Y,z,rot,L in [(-74,46,0,pi/2,47),(-160,2.6,0,0,42)]:
        with group('官舍・道路側溝',(X,Y,z),rot):
            for j in range(L):
                box((j,-1,.034),(.992,.24,.089),'9c927d','concrete')
                box((j,-1.26,.016),(.99,.26,.038),'665e48','soil')
                if L//2-2<=j<=L//2+2:box((j,-1.16,.066),(.985,.56,.104),'928575','concrete')
            for j in range(2600):
                x=r.uniform(-.5,L-.5);y=-1.43-r.random()**2*1.8
                a=r.uniform(.009,.064)
                tri((x,y,.004),(x+a,y-.36*a,.005),(x+1.3*a,y+a*.5,.012),r.choice(['766441','988c67','c59a61','746754']),'soil')
    with group('路旁・雜草'):
        for i in range(380):
            x=r.choice([-1,1])*r.uniform(9,51);y=r.choice([-1,1])*r.uniform(5.32,5.64)
            for j in range(9):
                a=r.random()*6.28;v=r.uniform(.03,.146)
                tri((x-.009,y,.001),(x+.007,y,.001),(x+v*cos(a),y+v*sin(a),v*r.uniform(.5,1.3)),r.choice(['6e6a34','5d6038','73723c','927b42']),'leaf')
