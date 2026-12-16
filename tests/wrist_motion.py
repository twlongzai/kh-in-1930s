"""Check sweeps before, during and after engaging the load. Run in Blender."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path.cwd()/'src'))
import freight as f
import grasp
from handmesh import palm
f._init()
build=grasp.attach
markers=[]
# Read the carpus and the mid-palm from the undeformed metric bind.
# Omit the first web when averaging sections of the other four rays.
xyz=palm()[0]
ulnar,longitudinal,depth=xyz.T
sections=[]
for t in np.linspace(-.021,.074,7):
    mask=(abs(longitudinal-t)<.0085)&(ulnar>-.031)&(abs(depth)<.036)
    assert mask.sum()>3
    sections.append(np.flatnonzero(mask))

def record(g,origin,forward,across,dorsal,elbow,skin,side,*motion):
    build(g,origin,forward,across,dorsal,elbow,skin,side,*motion)
    _,base,end=g.hands[-1]
    markers.append((base,end,forward,side))


def check():
    previous={}
    measures=[]
    for sign in (-1,1):
        for i in (*range(23),*range(125,144)):
            markers.clear()
            g,*_=f._body(i,sign,False)
            assert len(markers)==2
            for start,end,along,side in markers:
                posed=np.asarray(g.p[start:end])
                centers=np.array([posed[ids].mean(axis=0) for ids in sections])
                palm=np.asarray(along)
                old,axis=previous.get((sign,side),(centers,palm))
                for frac in (0.,.25,.5,.75,1.):
                    c=centers*(1-frac)+old*frac
                    direction=palm*(1-frac)+axis*frac
                    direction/=np.linalg.norm(direction)
                    # Distance projected along the hand detects a knuckle
                    # folding back through the wrist even when the mesh is closed.
                    advance=(c[-1]-c[0])@direction
                    step=np.min(np.diff(c,axis=0)@direction)
                    measures.append((advance,step,i+985-frac,sign,side))
                previous[(sign,side)]=(centers,palm)
            if i==22:
                previous.clear()
    a=np.array(measures)
    print('shortest palm projection (m), shortest interval (m), frame, actor, arm')
    for idx in (0,1):
        print(a[a[:,idx].argmin()])
    assert a[:,0].min()>.035, 'wrist compressed into finger roots'
    assert a[:,1].min()>0., 'palm folded back through wrist'

if __name__=='__main__':
    grasp.attach=record
    try:
        check()
        print('PASS wrist projection and palm continuity during pickup and release')
    finally:grasp.attach=build
