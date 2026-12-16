"""Continuous HM08 feet from heel and toes to the moving calf, in metres."""
from collections import Counter
from functools import lru_cache
import numpy as np
from headmesh import base


def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def unit(a):
    return a/np.maximum(1.e-12,np.linalg.norm(a,axis=-1,keepdims=True))


@lru_cache(None)
def sole():
    points,_,faces,groups=base()
    ankle=points[groups['joint-l-ankle']].mean(axis=0)
    foot=(points-ankle)[:,[2,0,1]]*.1
    keep=(points[:,0]>0)&(foot[:,2]<.045)
    quads=np.array([[i for i,_ in q] for q in faces if all(keep[i] for i,_ in q)])
    unique,idx=np.unique(quads,return_inverse=True)
    quads=idx.reshape(-1,4)
    pts=foot[unique].copy()
    edges=Counter((int(i),int(j)) for q in quads for i,j in zip(q,np.roll(q,-1)))
    trace={a:b for a,b in edges if (b,a) not in edges}
    assert len(trace)==20 and min(pts[i,2] for i in trace)>.03
    # Reverse the border so that it winds from forefoot towards outside.
    circle=[next(iter(trace))]
    for _ in range(19):
        circle.append(trace[circle[-1]])
    assert trace[circle[-1]]==circle[0] and len(set(circle))==20
    circle=np.array(circle[::-1])
    x,y,h=pts.T.copy()
    # Compensate for the donor's heel angle and place each pad on the
    # same footbed. The toe hinge and sandal stay at their authored stations.
    taper=ease((x+.028)/.130)
    lateral=y-.0024
    height=.0842+.931*h
    height+=.00087*ease((x-.128)/.052)
    # Keep the front of the foot fixed in the sandal, including its
    # lateral edge. A modest pad under the little toe rounds its outline.
    height+=.0024*ease((lateral-.027)/.013)*ease((x-.119)/.027)*ease((height-.017)/.012)
    length=x*(1.-.124*taper)
    # A comfortable space between the hallux and the second toe for the tie.
    gap=ease((x-.105)/.047)
    lateral+=.0038*gap*np.tanh((lateral+.021)/.004)
    # Walk off the small outward drift of the donor ankle.
    lateral-=.0019*ease((height-.043)/.065)
    height=np.maximum(height,.01682+.00091*ease((x-.133)/.049))
    pts=np.column_stack((length,lateral,height))
    angles=np.unwrap(np.arctan2(pts[circle,1],pts[circle,0]-.002))
    if angles[-1]<angles[0]:
        raise ValueError('Unexpected HM08 ankle orientation')
    ring=np.arange(20)*np.pi*.1+angles[0]
    phi=.68*angles+.32*ring
    target=np.stack((.001+.035*np.cos(phi),.029*np.sin(phi),np.full(20,.122)),axis=-1)
    # Ease the irregular ankle cross section onto the first calf ring.
    delta=target-pts[circle]
    close=np.flatnonzero(height>.076)
    relation=pts[close,None,:]-pts[None,circle,:]
    influence=np.exp(-np.sum(relation**2,axis=2)/.015**2)
    influence/=np.maximum(1.e-12,influence.sum(axis=1,keepdims=True))
    pts[close]+=(influence@delta)*ease((height[close]-.076)/.04)[:,None]
    pts[circle]=target
    # Smooth the turn of the extensor retinaculum under flexion. Hold
    # both the insertion into the shin and the tarsal creases fixed.
    row=quads.ravel()
    nbr=np.roll(quads,1,axis=1).ravel()
    count=np.bincount(row,minlength=len(pts))[:,None]
    relax=.33*np.exp(-((pts[:,2]-.082)/.025)**2)*ease((pts[:,0]-.005)/.023)
    relax[circle]=0.
    for _ in range(5):
        target=np.stack([np.bincount(row,weights=v[nbr],minlength=len(pts)) for v in pts.T],axis=-1)/count
        pts+=relax[:,None]*(target-pts)
    tint=np.ones_like(pts)
    # Start at each distal phalanx. The top nail rolls down into the cuticle,
    # leaving a muted rim separated from the fold by a darker strip.
    tips=[]
    for j in range(1,6):
        end=3 if j==1 else 4
        axis=foot[groups[f'joint-l-toe-{j}-{end}']].mean(axis=0)
        dist=np.linalg.norm(foot[unique]-axis,axis=1)
        tips.append(np.flatnonzero(dist<(.013 if j==1 else .009)))
        size=.0071 if j==1 else .00486 if j==2 else .00412
        u=(x-axis[0]+size*1.41)/size
        v=(y-axis[1])/(1.13*size)
        key=ease((h-axis[2]-.0011)/.0034)
        plate=ease((1.21-(abs(u)**2.5+abs(v)**2.54)**.397)/.51)*key
        tint+=plate[:,None]*np.array([.179,.237,.271])
        tint+=np.exp(-((u-.54)/.21)**2)[:,None]*plate[:,None]*np.array([.078,.074,.07])
        tint+=np.exp(-((u+1.62)/.78)**2-v*v)[:,None]*np.array([.021,-.034,-.041])*key[:,None]
    tint*=1.+.023*np.sin(79.*x+113.*y)[:,None]
    tri=quads[:,((0,1,2),(0,2,3))].reshape(-1,3)
    return pts,tri,circle,phi,tint,tips


def pose(base,forward,lateral,up,side,ankle,knee):
    base,forward,lateral,up,ankle,knee=map(np.asarray,(base,forward,lateral,up,ankle,knee))
    points,faces,circle,phi,tone,_=sole()
    axis=unit(knee-ankle)
    along=unit(np.cross(lateral,axis))
    cross=np.cross(axis,along)
    x,y,z=points.T
    # Follow the planted foot up to the ankle, the tibia above it. Blend
    # the tangent, not just two vertex positions, around the flexion axis.
    anchor=np.dot(ankle-base,up)
    tangent=ease((z-.024)/.093)*(1.-ease((x-.049)/.059)*(1.-ease((z-.043)/.025)))
    tip=unit(forward+tangent[:,None]*(along-forward))
    across=unit(lateral+tangent[:,None]*(cross-lateral))
    centre=base+z[:,None]*up+((z-anchor)*tangent)[:,None]*(axis-up)
    centre+=tangent[:,None]*(ankle-base-anchor*up)
    p=centre+x[:,None]*tip+(side*y)[:,None]*across
    rows=[]
    tones=[]
    a=phi
    c,s=np.cos(a),np.sin(a)
    for f,front,back,w in ((.125,.034,.036,.0285),(.148,.033,.037,.028),
            (.177,.032,.038,.027),(.215,.033,.039,.027),(.272,.035,.041,.032),
            (.341,.036,.047,.035),(.40,.038,.053,.039),(.474,.040,.059,.044),
            (.528,.043,.059,.047),(.58,.044,.056,.047),(.62,.038,.05,.043),
            (.684,.031,.036,.033),(.73,.021,.03,.024)):
        heel=.0035*np.maximum(-c,0.)**13*np.exp(-((f-.21)/.147)**2)
        bone=.0028*np.maximum(np.cos(a+.42),0.)**13*np.exp(-((f-.286)/.172)**2)
        volume=.0042*np.exp(-((f-.398-.048*s)/.154)**2)*s*s*np.maximum(0.,-c)
        width=(w+volume)*s
        length=c*np.where(c>0,front,back)+bone-heel
        rows.append(ankle+f*(knee-ankle)+along*length[:,None]+cross*(side*width)[:,None])
        tones.append(np.ones((len(a),3))*(1.+volume*6.5-.012*np.maximum(0.,-c))[:,None])
    n=len(circle)
    start=len(p)
    chain=np.vstack((circle,start+np.arange(n*len(rows)).reshape(-1,n)))
    a,b=chain[:-1],np.roll(chain[:-1],-1,axis=1)
    d,c=chain[1:],np.roll(chain[1:],-1,axis=1)
    strip=np.stack((a,b,c,a,c,d),axis=-1).reshape(-1,3)
    end=chain[-1,0]
    cap=np.column_stack((np.full(n-2,end),end+np.arange(1,n-1),end+np.arange(2,n)))
    skin=np.vstack((p,*rows))
    triangles=np.vstack((faces,strip,cap))
    if side<0:
        triangles=triangles[:,::-1]
    return skin,triangles,np.vstack((tone,*tones)),chain
