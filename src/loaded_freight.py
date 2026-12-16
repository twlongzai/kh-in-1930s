"""Contact-shaped jute bags for the foreground stack.

These points are generated once in the build. Work downwards from the free
crown of each bag, then put the next tier on the *rendered* surface below.
No cloth cache, post-render warping or frame-dependent displacement.
"""
from math import cos, sin, pi
from random import Random

import numpy as np
from mathutils.bvhtree import BVHTree


# Approximations in metres. The partially turned top bag bridges two files.
TIERS=(
    ((-3.79,-64.023, .047,2),(-2.789,-64.036,3.22,2),(-1.797,-63.989, .089,1),
     (-3.791,-63.321,3.172,2),(-2.752,-63.427,-.071,1),(-1.769,-63.431,3.009,1)),
    ((-3.691,-64.035,.06,1),(-2.657,-64.086,3.211,1),(-1.717,-63.726,1.342,0),
     (-3.702,-63.477,.067,1),(-2.713,-63.413,.146,0)),
    ((-3.652,-63.716,1.19,0),(-2.693,-63.946,.059,0)))
GROUND=-.006
N,M=72,42


def fabric(rng,x,y,yaw,load,layer,support):
    """Return the two joined skins of a full, gently distorted cloth sack."""
    u,v=np.mgrid[-1:1:(N+1)*1j,-1:1:(M+1)*1j]
    a,b,c=[rng.uniform(-pi,pi) for _ in range(3)]
    L=rng.uniform(.431,.462)
    W=rng.uniform(.23,.254)+.009*load
    shared=(layer==0 and x>-2.2) or (layer==1 and x<-3.4)
    if shared:
        # Both sacks under the crosswise one spread a little more as
        # their centres compress. The sewn edges remain independent.
        W+=.016+.004*layer
    H=rng.uniform(.156,.172) if load else rng.uniform(.207,.238)
    # Shoulder rounding, slightly skewed seams and puckering at the tied end.
    p=u*L*(1.-.119*v**4)+.012*v+.009*np.sin(2.61*v+b)
    p+=u**8*(1.-v**4)*(.005*np.cos(v*11+a)+.003*np.sin(v*19-c))
    q=v*W*(1.-.135*u**4+.029*u**3)+.016*np.sin(1.8*u+a)
    q+=v**8*(1.-u**4)*(.0035*np.sin(12*u+c)+.0017*np.sin(21*u+a))
    xx=x+p*cos(yaw)-q*sin(yaw)
    yy=y+p*sin(yaw)+q*cos(yaw)
    if shared:
        # A smooth one-sided compression against the neighbouring bag.
        # Keep two edges clear even where one gusset is slightly twisted.
        if layer:
            ridge=-63.755+.061*(xx+3.7)+.007*np.sin(12*xx)
        else:
            ridge=-63.708-.021*(xx+1.8)+.006*np.sin(11*xx)
        side=1. if y>-63.7 else -1.
        gap=side*(yy-ridge)
        yy=ridge+side*(.0041+.023*np.logaddexp((gap-.0041)/.023,0.))
    floor=np.full(u.shape,GROUND)
    if support:
        for k,(px,py) in enumerate(zip(xx.ravel(),yy.ravel())):
            hit=support.ray_cast((px,py,1.1),(0,0,-1.),1.3)[0]
            if hit is not None:floor.flat[k]=hit.z
    # Fill bridges narrow hollows, sags at a free lip and flattens where
    # it bears on the previous tier. The pressure field has no sharp edges.
    level=max(GROUND+layer*.143,float(np.percentile(floor,62)))
    stretch=np.clip(floor,level-.137,level+.05)
    # Grains bridge a narrow unsupported strip between adjacent shoulders.
    # Limit the fall over physical distance before averaging the pressure
    # along the cloth. The upper lip can still hang over a free edge.
    for axis,step in ((0,2*L/N),(1,2*W/M)):
        view=stretch.swapaxes(0,axis)
        rise=np.arange(len(view))[:,None]*(step*.69)
        for direction in (view,view[::-1]):
            direction[:]=np.maximum.accumulate(direction+rise,axis=0)-rise
    sag=np.pad(stretch,6,mode='edge')
    for _ in range(13):
        sag=(4*sag+np.roll(sag,1,0)+np.roll(sag,-1,0)+np.roll(sag,1,1)+np.roll(sag,-1,1))*.125
    sag=sag[6:-6,6:-6]
    strength=.33+.42*np.maximum(abs(v)**3,abs(u)**3)
    backing=level+(sag-level)*strength
    # Convex sack volume. A thin crease sweeps in from each gathered end,
    # splitting into finer folds in the band that carries the sewing.
    depth=np.maximum(0.,(1.-abs(u)**3.7)*(1.-abs(v)**3.38))
    puff=depth**(.316 if load else .387)
    end=abs(u)**4
    edge=abs(v)**4
    wrinkle=.0067*np.sin(5*u+3*v+c)+.0049*np.cos(9*v-1.3*u+b)
    wrinkle+=.0052*np.cos(13*u-5*v+b)*edge+.0021*np.sin(37*u+4*v-b)
    wrinkle+=end*(.0074*np.sin(13*v+9*u+a)+.004*np.cos(26*v-5*u+b))
    for side in (-1.,1.):
        t=side*u-.657+.168*np.sin(v*2.6+c+side)+.054*v
        wrinkle-=.014*np.exp(-(t/.053)**2)*(.57+.39*np.cos(3*v+a))
        length=np.maximum(0.,side*u-.468)
        for j in (-1,0,1):
            d=v-.411*j+.14*np.sin(3*u+a+j)-.43*length*j
            wrinkle-=.028*length*np.exp(-(d/(.056+.149*length))**2)
            wrinkle+=.012*length*np.exp(-((d+.094)/.062)**2)
    # The lip droops away from the load, but remains joined all the way
    # around. Lower cloth flattens against the exact supporting layer.
    seam=backing+.521*H-.027*end-.002*edge+wrinkle
    seam+=.021*v*np.cos(3*u+c)+.012*u*np.sin(4*v-b)
    seam=np.maximum(seam,floor+.0037)
    crown=backing+H+wrinkle+.018*np.sin(3*u+v+a)
    if load:
        crown=np.minimum(crown,level+H+.006*np.sin(8*u-v))
    else:
        crown+=.018*np.sin(4*v+u+b)-.031*np.exp(-((u+.31*v+.062)/.271)**2)
    upper=seam+puff*np.maximum(.004,crown-seam)
    lower=seam-puff*(seam-backing+.021+.012*np.cos(3*u+b))
    lower=np.minimum(seam,np.maximum(lower,floor-.00037))
    border=(depth==0)
    upper[border]=lower[border]=seam[border]
    assert np.all(upper>=lower)
    return np.stack((xx,yy,upper),axis=-1),np.stack((xx,yy,lower),axis=-1)


def sewing(g,rng,top,phase):
    """Perimeter seam, raised coarse stitches, frayed thread under the knot."""
    front=top[-1,::-1]
    back=top[0]
    sides=(top[:,0],top[::-1,-1])
    for side,row in enumerate((front,back,*sides)):
        radius=.0047 if side<2 else .0034
        for j,(p,q) in enumerate(zip(row,row[1:])):
            g.rod(p,q,radius,'90724b','straw',5)
            if side<2 or j%2:
                ledge=top[-2,-1-j] if side==0 else top[1,j] if side==1 else top[j,1] if side==2 else top[-1-j,-2]
                t=.32+rng.uniform(-.11,.24)
                a=p+(q-p)*t+np.array([0.,0.,radius*.875])
                # A stitch pierces at the seam, not a whole grid cell up
                # the inflated face. Bound its reach in physical millimetres.
                d=ledge-a
                shift=min(.391,(.0047+.0019*sin(j*2.31+phase))/max(1e-6,np.linalg.norm(d)))
                b=a+shift*d+(.274+.122*cos(j+phase))*(q-p)
                g.rod(a,b,rng.uniform(.00102,.00143),'ac8c5f','straw',5)
    p=front[0 if phase%2 else -1]
    for j in range(3):
        drift=p-front[1 if phase%2 else -2]
        a=p
        for i in range(5):
            b=a+drift*rng.uniform(.18,.64)+np.array([.004*sin(i*.82+j),.003*cos(i+j),.003-.003*i])
            b[2]=max(GROUND+.001,b[2])
            g.rod(a,b,.00147,'a48958','straw',5)
            a=b


def pile(g):
    rng=Random(1930087)
    shades=('927959','866d4c','a38e6b','9d815b','836c4e','9a815d','978563')
    support=None
    for layer,placements in enumerate(TIERS):
        pts,indices=[],[]
        for i,(x,y,yaw,load) in enumerate(placements):
            top,bottom=fabric(rng,x,y,yaw,load,layer,support)
            tint=rng.choice(shades)
            start=len(pts)
            pts.extend(top.reshape(-1,3).tolist())
            for j in range(N):
                for k in range(M):
                    a=start+j*(M+1)+k
                    b=a+M+1
                    # At two corners the usual diagonal joins two shared
                    # seam points. Rotate this split so the opposite cloth
                    # faces each run to their own first interior stitch.
                    if (j==0 and k==M-1) or (j==N-1 and k==0):
                        indices.extend(((b,b+1,a+1),(b,a+1,a)))
                        g.quad(top[j+1,k],top[j+1,k+1],top[j,k+1],top[j,k],tint,'fabric')
                        g.quad(bottom[j+1,k],bottom[j,k],bottom[j,k+1],bottom[j+1,k+1],tint,'fabric')
                    else:
                        indices.extend(((a,b,b+1),(a,b+1,a+1)))
                        g.quad(top[j,k],top[j+1,k],top[j+1,k+1],top[j,k+1],tint,'fabric')
                        g.quad(bottom[j,k],bottom[j,k+1],bottom[j+1,k+1],bottom[j+1,k],tint,'fabric')
            sewing(g,rng,top,i+layer)
        support=BVHTree.FromPolygons(pts,indices,all_triangles=True)
