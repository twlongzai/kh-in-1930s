"""Underslung carriages and cabins for the four shore portals.

The harbour records describe loading equipment. Flange-mounted wheels
are a period analogy. The lattice span, dimensions, bearings, access
and the return path are inferred.
"""
from math import sin,cos,pi,tau
from random import Random
import geo as g
from hawser import sheave

M,W='metal','wood'
DARK='393633'
IRON='574f43'
EDGE='72634e'
TOP=9.321
RADIUS=.178
HALF_TRACK=.75
HALF_BASE=.479
REAR=8.399


def _pin(x,y,z,side,r=.018):
    g.rod((x,y,z),(x+side*r*.582,y,z),r,'89745a',M,7,r*.818)


def plinth(x,y,tone):
    """Cast base sunk just below the apron with anchor rods and stiffeners."""
    def rim(z,u,v,c):
        return [(x+a,y+b,z) for a,b in (
            (u,-v+c),(u,v-c),(u-c,v),(-u+c,v),(-u,v-c),(-u,-v+c),(-u+c,-v),(u-c,-v))]
    layers=[rim(-.014,.449,.434,.044),rim(.083,.449,.434,.044),
            rim(.374,.419,.412,.043),rim(.402,.396,.387,.039)]
    concrete=('665e51','817765','938570')
    for shade,lower,upper in zip(concrete,layers,layers[1:]):
        for i in range(8):
            g.quad(lower[i-1],lower[i],upper[i],upper[i-1],shade,'concrete')
    g.poly(layers[0][::-1],DARK,'concrete')
    g.poly(layers[-1],'847965','concrete')
    g.box((x,y,.426),(.719,.701,.056),IRON,M)
    for side in (-1.,1.):
        u=x+side*.217
        # Box-ended shoe below each upright.
        g.box((u,y,.534),(.179,.202,.171),tone,M)
        for sign in (-1.,1.):
            v=y+sign*.274
            b=x+side*.274
            g.rod((b,v,.452),(b,v,.471),.051,'685643',M,10)
            g.rod((b,v,.469),(b,v,.509),.038,'665c4c',M,6)
            g.rod((b,v,.507),(b,v,.527),.021,'716554',M,9,.019)
            # A tapered web joins the edge of the foot to the post.
            p=(u,y+sign*.266,.453)
            q=(u,y+sign*.073,.658)
            g.beam(p,q,.044,.042,IRON,M)
            for dx in (-.016,.016):
                g.tri((u+dx,p[1],.451),(u+dx,q[1],.451),(u+dx,q[1],q[2]),tone,M)
    g.box((x,y,.537),(.308,.083,.072),IRON,M)


def runway(reach,tone):
    """Web beside each wheel. The paired bottom flanges carry the treads."""
    start=-reach+.023
    length=REAR-start
    mid=(REAR+start)*.5
    for side in (-1.,1.):
        def section(x,z,w,h,paint):
            g.box((side*x,mid,z),(w,length,h),paint,M)
        section(.961,9.764,.602,.063,tone)
        section(.901,9.512,.041,.453,tone)
        section(.795,9.283,.278,.049,IRON)
        section(HALF_TRACK,TOP-.009,.132,.018,'82725f')
        for i in range(round(length/1.86)+1):
            y=start+.126+(length-.252)*i/round(length/1.86)
            section_x=side*.948
            g.box((section_x,y,9.504),(.062,.036,.434),IRON,M)
            for h in (9.385,9.639):
                _pin(.98*side,y,h,side,.024)
        for y in (start+.068,REAR-.068):
            g.box((HALF_TRACK*side,y,TOP+.106),(.164,.074,.227),tone,M)
            g.rod((HALF_TRACK*side,y-.059,TOP+.132),(HALF_TRACK*side,y+.059,TOP+.132),.056,DARK,M,10)


def carriage(y,hook,seed):
    """Four plain rollers, wheel bearings and two pairs of vertical falls."""
    skin='574c40' if seed in (13,109) else '494941'
    axle=TOP+RADIUS
    with g.at((0.,y,0.)):
        for side in (-1.,1.):
            # Long hanging cheeks leave a clear channel for the cables.
            g.box((.551*side,0.,9.342),(.085,1.477,.247),skin,M)
            g.box((.55*side,0.,9.212),(.151,1.505,.045),IRON,M)
            for t in (-1.,1.):
                pos=HALF_BASE*t
                g.box((.551*side,pos,axle-.069),(.108,.196,.204),skin,M)
                def ring(a,b,r,tint,n=16,r2=None):
                    g.rod((a*side,pos,axle),(b*side,pos,axle),r,tint,M,n,r2)
                ring(.479,.63,.129,IRON)
                ring(.423,.846,.058,DARK)
                ring(.626,.699,.085,EDGE)
                ring(.676,.689,.163,'665c51',24,RADIUS)
                ring(.689,.811,RADIUS,'8a7e6d',24)
                ring(.811,.823,RADIUS,'716556',24,.164)
                ring(.823,.834,.119,skin)
                ring(.834,.848,.074,'88745a')
                ring(.848,.865,.051,'433d35',6)
                for j in range(5):
                    a=j*tau/5.
                    _pin(.834*side,pos+.096*cos(a),axle+.096*sin(a),side,.012)
                for z in (9.283,9.373):
                    _pin(side*.594,pos,z,side,.021)
            # An oil cup is retained on one bearing housing.
            u=.534*side
            g.box((u,0.,9.462),(.136,.202,.208),skin,M)
            g.rod((u,0.,9.55),(u,0.,9.628),.036,EDGE,M,10,.054)
            g.rod((u,0.,9.628),(u,0.,9.648),.056,IRON,M,10)
        for pos in (-.635,.635):
            g.box((0.,pos,9.246),(1.115,.126,.132),skin,M)
            g.box((0.,pos,9.313),(1.129,.141,.021),EDGE,M)
        # The lead matches the tangent on both upper and lower blocks.
        line=.236*.833
        z=9.478
        g.rod((-.614,0,z),(.614,0,z),.058,'6e5f4a',M,14)
        for side in (-1.,1.):
            x=.236*.56*side
            g.rod((x-.063,0.,z),(x+.063,0.,z),line-.023,'5f5345',M,18)
            for sign in (-1.,1.):
                g.rod((x+sign*.042,0.,z),(x+sign*.064,0.,z),.226,IRON,M,18)
                g.rod((x,sign*line,z),(x,sign*line,hook+.464),.023,'302f2b',M,8)
            for j in range(12):
                a,b=j*pi/12.,(j+1)*pi/12.
                g.rod((x,line*cos(a),z+line*sin(a)),(x,line*cos(b),z+line*sin(b)),.023,'302f2b',M,6)
        sheave(g,(0.,0.,hook+.464),.236,double=True)


def return_line(reach,inland,tone):
    """Two paired returns inside the truss, below the machinery deck."""
    z,r=10.763,.226
    ends=(-reach+.287,inland-.287)
    for y in ends:
        g.box((0.,y,10.014),(2.466,.164,.162),tone,M)
    for side in (-1.,1.):
        x=.769*side
        for sign,y in zip((-1.,1.),ends):
            for dx in (-.169,.169):
                a=x+dx
                g.box((a,y,10.407),(.071,.177,.697),tone,M)
                g.beam((a,y,10.66),(a,y-sign*.243,10.087),.059,.079,IRON,M)
                g.box((a,y,10.126),(.145,.549,.097),IRON,M)
                g.rod((a-.046,y,z),(a+.046,y,z),.121,IRON,M,16)
            g.rod((x-.26,y,z),(x+.26,y,z),.047,'837052',M,12)
            g.rod((x-.096,y,z),(x+.096,y,z),r-.019,DARK,M,28)
            for k in (-1.,1.):
                g.rod((x+k*.049,y,z),(x+k*.082,y,z),.261,EDGE,M,32,.243)
                g.rod((x+k*.082,y,z),(x+k*.093,y,z),.175,'51483d',M,24)
                g.rod((x+k*.241,y,z),(x+k*.276,y,z),.061,IRON,M,6)
            for i in range(12):
                a,b=i*pi/12.,(i+1)*pi/12.
                g.rod((x,y+sign*r*sin(a),z+r*cos(a)),(x,y+sign*r*sin(b),z+r*cos(b)),.019,'372f23',M,6)
        for h in (z-r,z+r):
            a,b=ends
            p=(x,a,h)
            for j in range(1,10):
                t=j/9.
                q=(x,a+t*(b-a),h-.176*t*(1.-t))
                g.rod(p,q,.019,'372f23',M,6)
                p=q


def ladder():
    """Stand the ladder off the seaward truss and leave the guard open."""
    y=1.39
    x=1.944
    for i in range(6):
        z=.632+2.157*i
        u=1.736 if i==5 else 1.42
        if i==5:z=11.51
        g.box(((u+x)*.5,y,z),(x-u,.102,.086),IRON,M)
        g.box((x-.04,y,z),(.082,.742,.061),IRON,M)
        for side in (-1.,1.):
            _pin(x,y+.318*side,z,1.,.026)
    for side in (-1.,1.):
        v=y+.321*side
        g.box((x,v,6.254),(.064,.058,11.912),IRON,M)
        g.beam((x,v,12.167),(1.77,y+side*.361,12.474),.054,.059,IRON,M)
    for i in range(36):
        z=.449+.31*i
        g.rod((x,y-.339,z),(x,y+.339,z),.022,'6f6555',M,8)


def cabin(seed,cab,paint,c,edge):
    a,b,foot,light,panes,crown,shift={
        13:(.882,.976,1.146,.727,2,.306,-.079),
        73:(.938,1.104,.936,.946,4,.138,.064),
        109:(.954,1.136,1.006,.909,3,.069,.0),
        169:(.819,1.043,.831,1.152,2,.246,-.058),
    }[seed]
    top=foot+light
    rng=Random(seed+64532)
    timber=seed in (13,169)
    # A fixed deck over the truss. The two outboard walkways overlap
    # its edges. The entry is on the same side as the access ladder.
    g.box((0.,cab,11.632),(3.07,2.*b+.381,.064),IRON,M)
    with g.at((shift,cab,11.664)):
        g.box((0.,0.,.049),(2.*a,2.*b,.098),edge,M)
        # Upper windows are individual panes. Slightly open one upper
        # light on the sheltered side of two cabins.
        tints=('303a3f','3a4549','364145','4d534f','4b534e','35444a','39494b')
        for side in (-1.,1.):
            for lateral in (False,True):
                size=a if not lateral else b
                def local(u,z,dy=.0):
                    return ((a+dy)*side,u,z) if lateral else (u,(b+dy)*side,z)
                def rail(u,v,z,r,d,h,shade,mat=M):
                    dim=(d,v-u,h) if lateral else (v-u,d,h)
                    g.box(local((u+v)*.5,z,r),dim,shade,mat)
                count=2 if lateral else panes
                rail(-size,size,.5*foot,0.,.066,foot,paint)
                for j in range(count+1):
                    u=size*(j*2/count-1.)
                    rail(u-.036,u+.036,foot+light*.5,0.,.087,light+.083,edge)
                for h in (foot,foot+.686*light,top):
                    rail(-size-.052,size+.052,h,.012,.085,.055,edge)
                for j in range(count):
                    u=size*(j*2/count-1.)
                    v=u+2*size/count
                    lift=(not lateral and j==1 and side<0. and seed in (73,109))
                    for k,(lo,hi) in enumerate(((foot,foot+light*.686),(foot+light*.686,top))):
                        out=.119 if lift and k else rng.uniform(-.012,.005)
                        panel=[local(u,lo,out),local(v,lo,out),local(v,hi),local(u,hi)]
                        if (side>0.)!=lateral:panel.reverse()
                        g.quad(*panel,rng.choice(tints),'glass')
                        if lift and k:
                            rail(u,v,lo,.119,.044,.047,IRON)
                            for f in (u,v):
                                g.beam(local(f,lo,out),local(f,hi),.037,.033,edge,M)
                if not lateral:
                    rail(-a-.043,a+.043,.103,.023,.054,.077,edge)
                    for j in range(5 if timber else 4):
                        pitch=2*a/(5 if timber else 4)
                        left=-a+j*pitch
                        if timber:
                            rail(left+.004,left+pitch-.004,.5*foot,.041,.027,foot*.866,
                                 rng.choice(('765a40','6d513c','826648')),W)
                        else:
                            rail(left-.017,left+.017,foot*.5,.039,.029,foot*.827,c)
                    if seed in (73,109) and side<0.:
                        for k in (-1.,1.):
                            g.beam((k*a,-b,foot+.68*light),(k*a,-b-.382,top-.024),.052,.062,c,M)
                        g.box((0.,-b-.174,top+.017),(2.*a+.1,.467,.079),edge,M)
                else:
                    # The entry is closest to the ladder and clear of
                    # the inclined upper tie. Put the vent in the other bay.
                    entry=1. if cab<1.39 else -1.
                    dy=-entry*b*.466
                    rail(dy-.373,dy+.373,foot*.504,.038,.047,.478,DARK)
                    for j in range(6):
                        z=foot*.504-.185+.075*j
                        # Folded blades drop towards the outer edge.
                        g.quad(local(dy-.373,z+.014,.058),local(dy+.373,z+.014,.058),
                               local(dy+.373,z-.023,.114),local(dy-.373,z-.023,.114),edge,M)
                        rail(dy-.379,dy+.379,z-.029,.115,.014,.015,c)
                    for t in (-1.,1.):
                        u=dy+t*.387
                        rail(u-.017,u+.017,foot*.504,.079,.094,.504,c)
                        for z in (foot*.504-.21,foot*.504+.21):
                            g.rod(local(u,z,.122),local(u,z,.134),.013,EDGE,M,7,.009)
                    if side>0.:
                        dy=entry*b*.483
                        for t in (-1.,1.):
                            u=dy+t*.412
                            rail(u-.032,u+.032,top*.5,.052,.084,top+.02,IRON)
                        rail(dy-.401,dy+.401,foot*.5,.049,.052,foot-.069,'775d45' if timber else '695c48',W if timber else M)
                        for z in (.142,foot-.133,foot+.014,top-.068):
                            rail(dy-.415,dy+.415,z,.077,.068,.067,IRON)
                        for z in (.286,.854,top-.243):
                            rail(dy+.292,dy+.437,z,.109,.023,.058,'635442')
                            x,u,h=local(dy+.397,z,.132)
                            g.rod((x,u,h-.041),(x,u,h+.041),.016,EDGE,M,10)
                            g.rod((x,u,h+.039),(x,u,h+.048),.018,IRON,M,10,.014)
                            for step in (.312,.353):
                                g.rod(local(dy+step,h,.12),local(dy+step,h,.128),.01,IRON,M,7,.007)
                        x,u,h=local(dy-.288,.873,.082)
                        g.rod((x-.03,u,h),(x+.026,u,h),.044,'6c5c43',M,16,.039)
                        g.rod((x+.026,u,h),(x+.054,u,h),.022,'806848',M,12,.017)
                        g.rod((x+.051,u,h),(x+.051,u+.144,h-.008),.018,'988262',M,12,.013)
                        g.ell((x+.051,u+.142,h-.008),(.014,.016,.013),'8e7050',M,12)
        # Instruments and a seat inside the dark cabin. Nothing protrudes
        # through the glazing or the end braces.
        g.box((-.264,.291,.343),(.289,.278,.592),IRON,M)
        g.box((-.264,.291,.655),(.481,.496,.089),'594738',W)
        g.box((-.264,.524,.839),(.481,.071,.383),'524337',W)
        g.box((-.171,-b+.261,.467),(1.004,.397,.893),'4a473e',M)
        for j in range(3):
            x=-.471+j*.274
            p=(x,-b+.226,.926)
            q=(x+.03,-b+.266+j*.039,1.127+.057*j)
            g.rod(p,q,.024,EDGE,M,8)
            g.ell(q,(.04,.04,.057),'372e2a',W,10)
        # Raised ridge and framed zinc roof. Trim the lateral overhang
        # inside both inclined ties at the cab's elevation.
        roof_width=min(a+.132,1.113-abs(shift))
        for sign in (-1.,1.):
            def end(u,t):
                return (u,(b+.147)*t*sign,top+.089+crown*(1.-t))
            g.quad(end(-roof_width,0.),end(roof_width,0.),end(roof_width,1.),end(-roof_width,1.),c,M)
            g.beam(end(-roof_width,1.),end(roof_width,1.),.096,.082,edge,M)
            for k in (-1.,1.):
                x=k*roof_width
                g.beam(end(x,0.),end(x,1.),.054,.078,c,M)
            for j in (-1,0,1):
                x=j*a*.558
                g.beam(end(x,0.),end(x,1.),.024,.029,edge,M)
            h=top+.089+crown*.147/(b+.147)
            g.quad((a*sign,-b,top),(a*sign,b,top),(a*sign,b,h),(a*sign,-b,h),paint,M)
            g.tri((a*sign,-b,h),(a*sign,b,h),(a*sign,0.,top+.089+crown),paint,M)
            g.box((0.,b*sign,top+.058),(2.*a+.057,.128,.119),edge,M)
        g.rod((-roof_width,0.,top+.09+crown),(roof_width,0.,top+.09+crown),.047,IRON,M,10)
