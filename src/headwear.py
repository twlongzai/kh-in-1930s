"""Turned straw brims and felt cloches on the existing head animation."""
from math import cos,sin,pi,tau
from random import Random
from geo import quad,tri,rod


def shaped(style,color,seed):
    from people import tint
    felt=style=='cloche'
    field=style=='field'
    rng=Random(3181+seed)
    n=96
    k=rng.uniform(.92,1.065)
    brim={'panama':.141,'field':.175,'cloche':.116}[style]*k
    # The two men talking by the shop have different millinery.
    # A narrower grey brim turns up at the back above the dark jacket.
    grey=(seed==8485)
    if grey:
        color='878579'
        brim*=.923
    rise=rng.uniform(-.0015,.004)
    phase=rng.uniform(-pi,pi)
    # Interior lining, brim underside, rolled rim and crown, in head space.
    profile=[(.023,.024,.083),(.057,.064,.079),(.080,.092,.062),
             (.085,.099,.023),(.086,.101,-.004),
             (brim*.88,brim*.88+.011,-.010),(brim-.004,brim+.007,-.015),
             (brim,brim+.011,-.016),(brim+.0016,brim+.0126,-.014),
             (brim+.001,brim+.012,-.011),(brim-.002,brim+.009,-.009),
             (brim*.86,brim*.86+.011,-.005),(.096,.110,.001),
             (.094,.108,.005),(.093,.108,.012),(.092,.107,.027),
             (.092,.106,.040),(.091,.104,.051),(.089,.102,.061),
             (.086,.098,.071),(.082,.092,.078),(.076,.086,.084),
             (.068,.078,.089),(.057,.066,.093),(.043,.050,.096),
             (.026,.032,.097),(.017,.021,.0975),(.008,.011,.0975)]
    def ring(rx,ry,height):
        circle=[]
        for j in range(n):
            a=j*tau/n
            edge=max(0.,min(1.,(rx-.096)/(brim-.096)))
            crown=max(0.,min(1.,(height-.020)/.066))
            wiggle=.0018*sin(3*a+.41*phase)+.00071*cos(7*a-.95)
            wiggle*=min(1.,rx/.03)
            h=height+.0026*sin(a+.61*phase)*min(1.,rx/.06)+.00079*cos(2*a+.9)
            h+=edge*(.0051*sin(2*a+phase)+.00341*cos(3*a-.37*phase))
            if grey:
                h+=edge*(.0082+.0087*sin(a)+.0053*cos(2*a+.201))
                wiggle-=crown*.0027*cos(2*a)
            if felt:
                h-=edge*(.013+.004*cos(2*a+.45))
                h+=crown*(rise+.0045)
            else:
                # A crease along the ridge, fuller at the back and folded
                # in around the pinch above the forehead.
                if grey:
                    # The smaller brim belongs to a rounder, shallow
                    # crown. Keep its crease clear of the inner lining.
                    h-=crown*.0054*max(0.,1.-(rx*cos(a)/.050)**2)**2
                    h+=crown*(.0049-.0019*cos(2.*a))
                else:
                    h-=crown*(.012 if field else .021)*max(0.,1.-(rx*cos(a)/.029)**2)**2
                h+=crown*(rise+.003*sin(a))
                pinch=max(0.,-sin(a))**2*cos(a)**2
                wiggle-=crown*(1.-crown*.59)*.032*pinch
            circle.append(((rx+wiggle)*cos(a),.0017+(ry+wiggle)*sin(a),h))
        return circle
    def band(rows,base,kind='fabric',cover=True):
        rings=[ring(*s) for s in rows]
        for r,(a,b) in enumerate(zip(rings,rings[1:])):
            c=tint(base,.992+.011*sin(1.3*r+phase))
            if cover and r<5:c=tint(c,.79)
            if cover and 6<=r<=9:c=tint(c,.834 if felt else .89)
            for j in range(n):
                quad(a[j-1],a[j],b[j],b[j-1],c,kind)
        if cover:
            for row,up in [(rings[0],False),(rings[-1],True)]:
                mid=tuple(sum(q[i] for q in row)/n for i in range(3))
                for j in range(n):
                    a,b=row[j-1],row[j]
                    tri(mid,a if up else b,b if up else a,base,kind)
        return rings
    def sew(points,r,c):
        for j in range(n):
            rod(points[j-1],points[j],r,c,'fabric',5)
    shell=band(profile,color)
    ribbon_color=tint(color,.48) if felt else rng.choice(['49382d','4d3625','382a25','4f4336'])
    if grey:
        ribbon_color='3a3b39'
    ribbon=band([(.093,.108,.004),(.0951,.1094,.0045),(.0954,.1103,.0057),
                 (.0952,.1101,.0076),(.0948,.1097,.012),(.0943,.1096,.021),
                 (.0942,.1095,.028),(.09465,.1093,.0296),(.0936,.1084,.0307),
                 (.091,.106,.0305)],ribbon_color,cover=False)
    sew(ribbon[2],.00053,tint(ribbon_color,1.124))
    sew(ribbon[7],.00058,tint(ribbon_color,1.179))
    sew(shell[9],.00087,tint(color,.847))
    if felt:
        # The ribbon overlaps at one side. A short folded end turns back
        # against the body of the hat.
        for j in range(7):
            a=.047*j-.19
            b=a+.047
            def tab(u,v):
                return ((.098+.0014*sin(19*u))*cos(u),.002+.113*sin(u),v+.005*sin(6*u))
            quad(tab(a,.008),tab(b,.008),tab(b,.026),tab(a,.026),tint(ribbon_color,1.16),'fabric')
    else:
        for k,count in ((10,6),(11,5),(16,4),(17,3),(18,4),(19,4),(20,4),(21,4),(22,5),(23,5),(24,6),(25,3)):
            for j in range(count):
                t=(j+.5)/count
                profile_row=tuple(u+(v-u)*t for u,v in zip(profile[k],profile[k+1]))
                r,d,h=profile_row
                q=ring(r+.00033,d+.00033,h+.00056)
                sew(q,rng.uniform(.00046,.00082),tint(color,rng.uniform(.84,1.04)))


def peaked(color,seed):
    """The dark band and the light crown share one return all around."""
    from people import tint
    rng=Random(8703+seed*13)
    phase=rng.uniform(-pi,pi)
    n=96
    # Each row starts a strip of the given colour. The dark upper welt
    # turns under the linen instead of overlapping a second tapered cone.
    rows=[(.077,.096,-.008,0.,'25211e'),(.082,.101,-.014,0.,'3e3630'),
          (.085,.104,-.014,0.,'3b3631'),(.0858,.1047,-.0134,0.,'34302c'),
          (.086,.105,-.012,0.,'2a2624'),(.086,.105,-.0098,0.,'302a26'),
          (.0895,.109,.003,-.0018,'302b28'),(.093,.1135,.014,-.003,'2e2925'),
          (.094,.1144,.016,-.0035,'423c35'),(.0944,.1146,.017,-.0036,'2c2825'),
          (.0938,.1144,.0178,-.0037,tint(color,.76)),
          (.095,.1156,.0182,-.0038,tint(color,.924)),
          (.097,.1173,.019,-.004,tint(color,.97)),
          (.1018,.1203,.0223,-.0048,color),(.1056,.1226,.0279,-.0057,color),
          (.1073,.1235,.0353,-.0062,color),(.1087,.1236,.0454,-.007,color),
          (.1084,.1232,.0506,-.0073,tint(color,.949)),
          (.1079,.1229,.0523,-.0072,tint(color,1.04)),
          (.106,.121,.054,-.007,color),(.101,.116,.0558,-.0068,color),
          (.092,.106,.0578,-.006,color),(.073,.086,.0596,-.004,color),
          (.053,.061,.0602,-.003,color),(.031,.037,.06061,-.0018,color),
          (.011,.013,.06068,0.,color)]
    prev=None
    for i,(rx,ry,z,dy,tone) in enumerate(rows):
        ring=[]
        for j in range(n):
            a=tau*j/n
            pressure=max(0.,1.-abs(z-.038)/.023)
            wrinkle=.0014*sin(7*a+phase)+.00063*sin(11*a+.37*phase+z*22)
            radial=pressure*wrinkle+.00064*cos(3*a+phase)*rx/.108
            h=z+(.00136*sin(2*a+.94*phase)+.00091*sin(3*a))*rx/.106
            h+=.00118*sin(a+phase)*max(0.,1.-abs(z-.045)/.038)*rx/.108
            ring.append(((rx+radial)*cos(a),(ry+radial)*sin(a)+dy,h))
        if prev is not None:
            for j in range(n):
                quad(prev[j-1],prev[j],ring[j],ring[j-1],rows[i-1][-1],'fabric')
        if i in (4,8,18):
            for j in range(n):
                rod(ring[j-1],ring[j],.00053,tint(tone,1.086),'fabric',6)
        if i in (0,len(rows)-1):
            for j in range(n):
                left,right=ring[j-1],ring[j]
                tri((0.,dy,z),left if i else right,right if i else left,tone,'fabric')
        prev=ring
    # Curve the bill over the brow, with a thin rolled outer lip.
    previous=None
    for j in range(57):
        t=(j-28)/28
        a=1.24*t
        off=.006+.049*(1.-t*t)**.78
        x=.084*sin(a)
        y=-.101*cos(a)
        base=-.0077-.0047*t*t+.00059*sin(a+phase)
        row=[]
        for u,w in ((0.,-.0038),(.8,-.0035),(.986,-.0029),(1.,-.0018),
                    (.995,-.00054),(.976,.00019),(.918,.00037),
                    (.87,.00018),(.62,.00041),(.22,.0008),(0.,.00038)):
            row.append((x+.191*u*off*t,y-u*off,base-.014*u*(1.-.68*t*t)+w))
        if previous is not None:
            for k in range(len(row)):
                tone='443d35' if 2<=k<=4 else '2d2926' if k<3 else '262324'
                quad(previous[k-1],previous[k],row[k],row[k-1],tone,'fabric')
        if j in (0,56):
            for k in range(1,len(row)-1):
                tri(row[0],row[k if j else k+1],row[k+1 if j else k],'25221f','fabric')
        previous=row
