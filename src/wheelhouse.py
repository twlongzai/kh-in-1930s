"""The middle berth's timber sashes, steel pilothouse and helm.

Coordinates in the local frame of the vessel. Positive x is forward.
This is an interpretation for the wharf shot. The proportions come from
the exterior already in the scene, not a measured interior or a registry.
"""
from math import cos, pi, sin

import numpy as np

METAL, TIMBER = 'metal', 'wood'
CREAM, SHADE, BRASS = 'd4cebd', '493d30', '9e8051'
# Centre of outside face, wall rotation, bay width, sill level/height,
# the access door (if any), fraction of travel for the sliding half.
WALLS = (
    ((4.70,0.,8.55),-pi/2,1.12,1.095,.614,None,(0.,.39,0.,.815,0.,0.)),
    ((.80,0.,8.55),pi/2,1.12,1.095,.614,None,(0.,0.,0.,0.,.41,0.)),
    ((2.75,-3.36,8.55),pi,.975,1.073,.554,2,(.81,0.,0.,0.)),
    ((2.75, 3.36,8.55),0.,.975,1.073,.554,1,(0.,0.,.35,0.)),
)


def bays(wall):
    _,_,pitch,bottom,height,door,travel=wall
    width=.864 if door is None else .586
    for index,amount in enumerate(travel):
        x=pitch*(index+.5-len(travel)/2.)
        yield x,bottom,width,height,amount,index==door


def panels(x,width,travel):
    """The moving pane rides inside the fixed one on a second track."""
    span=.5*width+.023
    yield x-.25*width,.058,span
    yield x+.25*width-.5*width*travel,.008,span


def _wall(wall,door):
    from geo import at, box, quad, rod
    point,angle,pitch,_,_,_,travel=wall
    with at(point,angle):
        length=pitch*len(travel)
        for i,(x,sill,w,h,amount,entrance) in enumerate(bays(wall)):
            if entrance:
                door((x,0.,0.),0,True,1 if angle==0 else -1)
                # Only the strip around the frame is solid.
                for s in (-1.,1.):
                    box((x+s*(pitch+.823)/4,-.044,1.011),
                        ((pitch-.823)/2,.094,1.99),CREAM,METAL)
                box((x,-.045,2.027),(pitch,.093,.068),CREAM,METAL)
                continue
            # The sill, header and jambs surround a real aperture.
            # Wall planes stop beneath the timber moulding.
            lintel=sill+h
            box((x,-.052,(sill+.016)/2),(pitch,.104,sill-.016),CREAM,METAL)
            box((x,-.052,(2.052+lintel)/2),(pitch,.104,2.052-lintel),CREAM,METAL)
            for s in (-1.,1.):
                box((x+s*(pitch+w)/4,-.052,sill+h/2),((pitch-w)/2,.104,h),CREAM,METAL)
                box((x+s*(w+.036)/2,.004,sill+h/2),(.044,.187,h+.045),SHADE,TIMBER)
            if wall[5] is None:
                # Align the outer lips with the historic bridge silhouette.
                box((x,.084,lintel+.037),(pitch-.04,.299,.048),'bab5a4',METAL)
                box((x,.074,sill-.028),(w+.102,.196,.055),'826c52',TIMBER)
                box((x-pitch/2,.098,1.034),(.080,.202,2.044),'c6c1ae',METAL)
            else:
                box((x,.103,lintel+.064),(.79,.274,.048),'b4af9e',METAL)
                box((x,.058,sill-.036),(.75,.192,.06),'a0957e',TIMBER)
            # Two lower runners are fixed to the projecting sill.
            for y in (.008,.058):
                box((x,y,sill-.002),(w+.044,.016,.017),'675640',METAL)
            for k,(u,v,span) in enumerate(panels(x,w,amount)):
                shade=('806047','614837','76563c','66513b')[(i+2*k)%4]
                frame=.028
                for s in (-1.,1.):
                    box((u+s*(span-frame)/2,v,sill+h/2),(frame,.034,h),shade,TIMBER)
                    box((u,v,sill+h/2+s*(h-frame)/2),(span-2*frame,.034,frame),shade,TIMBER)
                # A slightly tilted pane seated in four grooves. The
                # two sashes can overlap without sharing a plane.
                tone=('a6b0a7','8c9c99','97a39b','9fa9a4','9ca7a1')[(3*i+k)%5]
                tilt=.0043*sin(2.91*i+.927*k+angle)
                def pane(a,b):
                    return (u+a*(span/2-frame+.004),v+b*tilt,sill+h/2+b*(h/2-frame+.004))
                quad(pane(-1,-1),pane(-1,1),pane(1,1),pane(1,-1),tone,'glass')
                if k:
                    # Brass finger lift fixed to the inner edge of the stile.
                    pu=u+span/2-.020
                    for level in (.12,.226):
                        rod((pu,v-.015,sill+level),(pu,v-.049,sill+level),.009,BRASS,METAL,8)
                    rod((pu,v-.048,sill+.12),(pu,v-.048,sill+.226),.008,'ac925d',METAL,8)
        # Timber rail inside the cabin, out of the door's path.
        if wall[5] is None:
            box((0.,-.134,.978),(length-.248,.102,.062),'806041',TIMBER)


def _helm():
    """Wheel, column, forward shelf and aft chart table, all bearing on the deck."""
    from geo import box, rod
    deck=8.5675
    x,y,z=3.394,0.,9.714
    box((x+.201,y,deck+.047),(.428,.472,.098),'514f46',METAL)
    rod((x+.201,y,deck+.078),(x+.201,y,z),.145,'73674e',METAL,20,.102)
    rod((x+.334,y,z),(x+.128,y,z),.166,'766145',METAL,24)
    rod((x+.145,y,z),(x-.053,y,z),.051,'493e35',METAL,20)
    rod((x+.054,y,z),(x-.064,y,z),.095,BRASS,METAL,24,.078)
    def reach(k,r):
        t=2*pi*k/64+.143
        return x,y+r*cos(t),z+r*sin(t)
    for k in range(64):
        rod(reach(k,.345),reach(k+1,.345),.023,'785136',TIMBER,9)
        if not k%8:
            rod(reach(k,.067),reach(k,.347),.023,'73533d',TIMBER,9,.0145)
            rod(reach(k,.333),reach(k,.374),.026,BRASS,METAL,10)
            rod(reach(k,.361),reach(k,.467),.017,'67482f',TIMBER,10,.023)
    # Tables sit against the bulkheads. Leave a clear passage between doors.
    for u,v,w,d,h in ((4.353,1.873,1.675,.464,.937),(1.361,-1.701,1.84,.683,.851)):
        box((u,v,deck+h-.029),(d,w,.058),'674c36',TIMBER)
        for du in (-1,1):
            for dv in (-1,1):
                box((u+du*(d/2-.067),v+dv*(w/2-.063),deck+(h-.055)/2),
                    (.081,.078,h-.055),'694a33',TIMBER)
        box((u,v,deck+h+.001),(d-.014,w-.014,.01),'987855',TIMBER)


def pilothouse(door,guard):
    from geo import box
    for wall in WALLS:
        _wall(wall,door)
    for x in (.80,4.70):
        for y in (-3.36,3.36):
            box((x,y,9.579),(.154,.147,2.035),'bdb7a5',METAL)
    _helm()
    # Retain the original overhang, roof and inspection gallery.
    box((2.75,0.,10.67),(4.48,7.30,.14),'c9bfac',METAL)
    box((2.75,0.,10.76),(4.34,7.16,.055),'968269',TIMBER)
    posts=set()
    for s in (-1.,1.):
        guard((.58,s*3.58,10.77),(4.92,s*3.58,10.77),posts=posts)
    guard((4.92,-3.58,10.77),(4.92,3.58,10.77),posts=posts)


GLAZING = '中船・駕駛室橫拉窗'


def panes(local_glass):
    """Match only the thin sliding panes, excluding doors and skylight."""
    x,y,z=local_glass.mean(axis=1).T
    end=abs(abs(x-2.75)-1.95)<.078
    side=abs(abs(y)-3.36)<.078
    return (z>9.62)&(z<10.27)&(end|side)
