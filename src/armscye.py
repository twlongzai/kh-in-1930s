"""Sew the two fitted upper sleeves into the shirt of each freight lifter."""
from math import pi
import numpy as np


def cut(g, xyz):
    """Cut paired shoulder openings with the same 44 stations as the sleeves."""
    rows,n,_=xyz.shape
    assert (rows,n)==(58,68)
    lower,upper=42,54
    g.rims={}
    g.seam_checks=[]
    keep=np.ones((rows-1,n),bool)
    axis=g.across
    # Underarm intake. Keep the sides free of the descending sleeve.
    for sign,col in ((1,0),(-1,n//2)):
        around=(np.arange(n)-col+n//2)%n-n//2
        width=np.exp(-(around/7.75)**4)
        row=np.arange(rows)[:,None]
        amount=(.0345*np.exp(-((row-37.)/11.5)**4)+.0093*np.exp(-((row-30.)/8.)**2))*width
        xyz-=sign*amount[:,:,None]*axis
        lo,hi=col-5,col+5
        keep[lower:upper,np.arange(lo,hi)%n]=False
        path=[(lower,j) for j in range(lo,hi)]
        path+=[(i,hi) for i in range(lower,upper)]
        path+=[(upper,j) for j in range(hi,lo,-1)]
        path+=[(i,lo) for i in range(upper,lower,-1)]
        index=path.index((upper if sign>0 else lower,col))
        ids=np.roll(path,-index,axis=0)
        ids=ids[:,0]*n+ids[:,1]%n
        count=len(ids)
        p=xyz.reshape(-1,3)
        rim=p[ids].copy()
        for _ in range(8):
            rim=.50*rim+.25*(np.roll(rim,1,0)+np.roll(rim,-1,0))
        p[ids]=rim
        g.rims[sign]=(ids+len(g.p),rim)
    return keep.ravel()


def arm(g,xyz,phase,bend):
    """Round a sleeve from the actual armscye to the bend of the elbow."""
    side=g.sleeve_side
    ids,rim=g.rims[side]
    axis=g.across
    vertical=g.up
    forward=g.forward
    end=27
    a=np.arange(len(ids))*2*pi/len(ids)
    up=(.5+.5*side*np.cos(a))[None,:]
    fold=(1-up)**2.4
    # The armpit is compressed between arm and rib cage.
    steps=np.arange(len(xyz))[:,None]
    taper=np.clip((51.-steps)/17.,0.,1.)
    lift=(.031*fold+.012*(1-up))*taper*taper*(3.-2.*taper)
    along=xyz[-1].mean(0)-xyz[0].mean(0)
    along/=np.linalg.norm(along)
    shift=axis-along*axis.dot(along)
    xyz+=lift[:,:,None]*side*shift
    cap=xyz[end]
    span=np.linalg.norm(cap-rim,axis=1)[None,:]
    arc=up**1.41
    centerline=(xyz[end+2].mean(0)-xyz[end-1].mean(0))
    centerline/=np.linalg.norm(centerline)
    def P(x):
        return x[:,:,None]
    c=rim+P(.078*arc+.016*up)*side*axis+P(.009*np.sin(a)[None,:]*up)*forward
    c-=P(.032*arc+.0018+.013*(1-up))*vertical
    d=cap-P((.015+.076*arc+.016*up)*np.clip(span/.145,.2,1.))*centerline
    d+=P(.010*arc)*side*axis
    t=np.linspace(0.,1.,end+1)[:,None]
    q=P((1-t)**3)*rim+P(3*t*(1-t)**2)*c+P(3*t*t*(1-t))*d+P(t**3)*cap
    under=(1.-np.clip((up-.07)/.45,0.,1.))**1.18
    basic=P(1-t)*rim+P(t)*cap
    q+=P(under)*(basic-q)+P(.007*under*np.sin(pi*t))*side*axis
    q+=P(.014*under*(1.-np.exp(-t/.069))*np.exp(-(t/.395)**2))*side*axis
    seam=t-.273-.041*np.sin(a+.56*side)
    wrinkle=.00194*np.sin(3*a+phase+t)+.00129*np.cos(7*a+1.68*t)
    wrinkle+=.0051*np.exp(-((t-.65+.21*np.cos(a)+.039*side)/.121)**2)*np.sin(a)**4
    wrinkle+=.00185*np.exp(-((seam-.047)/.049)**2)-.0017*np.exp(-(seam/.044)**2)
    pressure=wrinkle*np.maximum(0.,np.sin(pi*t))**.68
    q+=P(pressure*np.cos(a))*axis+P(pressure*np.sin(a))*forward+P(pressure*arc)*vertical
    blend=np.maximum(np.sin(pi*t),0.)[:,:,None]**.46
    for _ in range(7):
        q+=.37*blend*(.5*(np.roll(q,1,1)+np.roll(q,-1,1))-q)
    xyz[:end]=q[:end]
    weight=np.exp(-((np.arange(len(xyz))-end)/3.4)**4)
    for _ in range(9):
        xyz[1:-1]+=.412*weight[1:-1,None,None]*(.5*(xyz[2:]+xyz[:-2])-xyz[1:-1])
    # Ease the cloth along both diagonals of the side seam.
    weight=np.exp(-((np.arange(len(xyz))-8)/13.)**4)
    for _ in range(14):
        xyz[1:-1]+=weight[1:-1,None,None]*(.31*(.5*(xyz[2:]+xyz[:-2])-xyz[1:-1])+
            .25*(.5*(np.roll(xyz[1:-1],1,1)+np.roll(xyz[1:-1],-1,1))-xyz[1:-1]))
    weight=np.exp(-((np.arange(len(xyz))-39)/6.4)**4)
    for _ in range(9):
        xyz[1:-1]+=.44*weight[1:-1,None,None]*(.5*(xyz[2:]+xyz[:-2])-xyz[1:-1])
    # Let slack taper down from the upper arm into the roll. Run two
    # offset diagonal tucks towards the crook without pinching the welt.
    row=np.arange(len(xyz))[:,None]
    ang=a[None,:]
    middle=np.exp(-((row-32.)/9.6)**4)
    for _ in range(18):
        before=xyz.copy()
        along=.5*(before[2:]+before[:-2])-before[1:-1]
        around=.5*(np.roll(before,1,axis=1)+np.roll(before,-1,axis=1))-before
        xyz[1:-1]+=P(middle[1:-1])*(.43*along+.091*around[1:-1])
    radial=xyz-xyz.mean(axis=1,keepdims=True)
    radial-=P(radial@centerline)*centerline
    n=radial/np.linalg.norm(radial,axis=2,keepdims=True).clip(1.e-6)
    toward=np.clip(n@forward+.19,0.,1.)
    outer=np.clip(n@(side*axis)+.04,0.,1.)
    relief=-.0044*middle*(.32+.61*outer+.49*toward)
    # Two folds meet above the inside of the roll. The lower one
    # gathers from the seam, the upper one dies out under the shoulder.
    lateral=side*np.cos(ang)
    for j in range(2):
        centre=30.+j*7.32+2.52*np.sin(ang+phase*.5)+(2.54-j*.93)*lateral
        centre+=np.sin(2.28*ang+.7*j)*np.sin(ang)**2*.59
        centre+=(1.-2*j)*(1.47*lateral+.78*np.sin(3*ang+phase)+.51*bend)
        centre+=.67*np.cos(phase*2.1+j)
        width=1.59-.43*j+.24*np.sin(ang+phase)
        valley=np.exp(-((row-centre)/width)**2)
        fold=np.exp(-((row-centre+1.53*width)/(1.46*width))**2)
        slack=.72+.31*np.cos(2*ang+1.3*j+phase)
        relief+=slack*(.00278*fold-.00332*valley)*toward**1.37*(.34+.66*bend)*middle
    # A subtler oblique pull traverses the welt rather than wrapping the arm.
    pull=row-34.8+6.9*np.sin(ang)-1.52*np.sin(3*ang+phase)-1.46*bend
    split=np.exp(-((pull+2.34)/3.25)**2)-.81*np.exp(-(pull/1.94)**2)
    relief+=.00249*split*middle*outer**2*(.61+.39*bend)
    xyz+=P(relief)*n
    xyz[0]=rim
    return ids


def trim(g, first, keep):
    """Cut the unrolled UV rectangles at the same material coordinates."""
    if g.first:
        n=len(keep)
        g.cuts[first]=keep
        for values in (g.f,g.c):
            values[first:first+n]=[v for v,k in zip(values[first:first+n],keep) if k]


def weld(g, first, start, rim, rows):
    """Share all armhole edges. Leave the grid samples for the pose and UV solver."""
    if g.first:
        n=len(rim)
        g.seam_checks.append((rim,start))
        for j in range(n):
            g.f[first+j]=(int(rim[j]),int(rim[(j+1)%n]),start+(j+1)%n+n,start+j+n)
        cap=first+n*(rows-1)
        del g.f[cap],g.c[cap]
