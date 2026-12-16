"""A cloth-bound ledger supported along its bottom edge by the left hand."""
import numpy as np
from math import cos,sin
from grasp import articulate,bind,fit_wrist,ease
from handmesh import palm,unit

COVER=.0126
BASE=-.0138


def held(d):
    return d['role'] in ('clerk','teacher','writer') and d['seed']%4==1


def pose(data):
    """Return a wrist, palm and a book plane slightly tilted towards the chest."""
    seed=data['seed']
    arm=data['arm-1']
    wrist=np.array(arm['wrist'])
    elbow=np.array(arm['elbow'])
    yaw=.399+.091*cos(.412*seed)
    slope=.206+.037*sin(seed*.38)
    forward=np.array((sin(yaw)*cos(slope),-cos(yaw)*cos(slope),sin(slope)))
    across=np.array((-cos(yaw),-sin(yaw),0.))
    dorsal=np.cross(forward,across)
    anchor=wrist+.068*forward-.032*dorsal
    frame=np.array((-across,forward,-dorsal))
    hand=articulate(.218,0.,0.,.06,2.,-1,1)
    # Flex the distal fingers round the bottom and draw the opposing
    # thumb towards the back cover. The pads remain on opposite planes.
    for j,(ids,w,s,u,v,st) in enumerate(bind()[1]):
        z=hand[ids,2]
        weight=w*ease((s-.003)/.028)*ease((z+.026)/.026)
        sign=1 if j else -1
        hand[ids,1]-=sign*weight*(.0068,.0169,.0141,.0151,.0103)[j]
    # The inner surfaces follow the profile of the book. Keep clearance
    # along the rounded heel of the binding and the paper fore-edge.
    z=hand[:,2]
    y=hand[:,1]
    press=COVER+.00087-abs(y)
    strength=ease((z-BASE+.005)/.006)
    hand[:,1]+=np.sign(y)*strength*.5*(press+np.hypot(press,.00076))
    points,_,_,_=fit_wrist(hand,anchor,forward,across,dorsal,elbow,-1)
    return points,anchor,frame


def append(pattern):
    points,anchor,frame=pose(pattern.d)
    if pattern.suit:
        from street_cloth import linen_wrist
        points=linen_wrist(points,pattern.d['arm-1'])
    _,faces,uv,_,_=palm()
    faces=faces[:,::-1]
    pattern.fcount+=len(faces)
    if pattern.src is not None:
        tint=np.ones((len(faces),3,4),'f')
        colour=(1.+bind()[3])*pattern.skin*np.array([.88,.846,.823])
        tint[:,:,:3]=np.clip(colour[faces],0,255)
        slot=np.full(len(faces),pattern.src['skin'],dtype='i')
        pattern.sections.append((points,faces+pattern.vcount,slot,tint,uv[:,::-1]))
        pattern.vcount+=len(points)

    def slab(x,y,z,w,b,h,r,colour,mat='cloth'):
        def layer(f,delta):
            u,v=w*.5-delta,b*.5-delta
            c=min(.43*v,r)
            return np.array([[x+a,y+q,z+f] for a,q in
                      ((-u+c,-v),(u-c,-v),(u,-v+c),(u,v-c),
                       (u-c,v),(-u+c,v),(-u,v-c),(-u,-v+c))])
        a=min(r,.26*h,.28*b)
        levels=np.stack([layer(0.,a),layer(a,0.),layer(h-a,0.),layer(h,a)])
        pattern.sheet(anchor+levels@frame,np.array(colour),mat)

    seed=pattern.d['seed']
    width=.139+.003*sin(seed*.627)
    height=.179+.007*cos(seed*.217)
    tone=np.array(((105,70,41),(65,65,49),(81,50,35),(72,57,44))[seed//4%4])
    slab(0,0,BASE+.0032,width-.0056,.0198,height-.0064,.00089,[197,182,151])
    covering='binding' if pattern.src and 'binding' in pattern.src else 'hide'
    for sign in (-1,1):
        slab(0,sign*.01125,BASE,width,.0027,height,.00063,tone,covering)
    slab(-width*.5+.0021,0,BASE+.00061,.006,.0265,height-.0012,.0011,tone*.697,covering)
    # Narrow paper label. It carries no invented legible text.
    slab(-.043,COVER+.00021,BASE+height-.078,.016,.00054,.062,.00011,[192,172,124])
    for k in range(3):
        slab(-.0423,COVER+.00054,BASE+height-.031-.0074*k,.0084-.0007*k,.00019,.00137,.00005,tone*.86)
    for j in (-.007,-.0055,-.0023,.0011,.0044,.0062,.0091):
        slab(.5*width-.00277,j,BASE+.0044,.00036,.00036,height-.009,.000071,[123,101,77])
