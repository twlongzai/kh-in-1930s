"""Check both rails and the shared stanchions of the seven coastal steamers."""
from collections import Counter, defaultdict
from math import dist
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import coasters, geo, port, shiphouses


def station(p, dz=0.):
    x,y,z=geo.transform(p)
    return round(x,6),round(y,6),round(z+dz,6)


def inspect(seed):
    detail=seed in (0,2)
    timber=seed in (0,3)
    draw=shiphouses.handrail if detail else port._guard
    runs=defaultdict(list)
    expected={}
    actual=Counter()
    sockets=Counter()
    caps=Counter()
    rail_ends=Counter()
    rails=Counter()
    faces=bytearray()

    def rod(a,b,r,colour,*args,**kwargs):
        if a[2]==b[2]:
            rails[station(a),station(b)]+=1
            return geo.rod(a,b,r,colour,*args,**kwargs)
        # Collect the actual vertical surfaces, including socket and cap.
        if r in (.025,.027):
            foot=station(a,-.051 if detail else 0.)
            assert station(b)==(*foot[:2],round(foot[2]+(.857 if detail else .86),6))
            actual[foot,colour]+=1
        if r==.043:
            sockets[station(a,-.031)]+=1
        with patch.object(geo,'raw',faces):
            geo.rod(a,b,r,colour,*args,**kwargs)

    def cap(p,*args):
        caps[station(p,-.861)]+=1
        with patch.object(geo,'raw',faces):
            geo.ell(p,*args)

    def guard(a,b,colour,**kwargs):
        u,v=station(a),station(b)
        runs[u].append(v)
        runs[v].append(u)
        n=max(1,round(dist(u,v)/(1.533 if detail else 1.65)))
        for j in range(n+1):
            p=station(tuple(x+(y-x)*j/n for x,y in zip(a,b)))
            expected.setdefault(p,colour)
        for h in (.41,.86):
            rail_ends[station(a,h),station(b,h)]+=1
        with patch.object(shiphouses,'rod',rod),patch.object(port,'rod',rod),\
             patch.object(shiphouses,'ell',cap):
            draw(a,b,colour,**kwargs)

    with patch.object(shiphouses,'handrail',guard),patch.object(geo,'raw',bytearray()):
        shiphouses.casing(coasters.VESSELS[seed],seed,port._line,guard)
    # Count straight joins and elbows separately. A missing return should
    # fail the test even if its former post happens to be supported.
    joins=[(u,*ends) for u,ends in runs.items() if len(ends)==2]
    elbows=sum(abs(np.dot(np.subtract(p,u),np.subtract(q,u)))<1e-6 for u,p,q in joins)
    assert len(joins)==(5 if timber else 7) and elbows==(2 if timber else 4),seed
    assert rails==rail_ends and len(rails)==(16 if timber else 24),('broken rail',seed)
    assert actual==Counter(expected.items()),('post missing or doubled',seed,actual-Counter(expected.items()))
    if detail:
        assert sockets==caps==Counter(expected.keys()),('base or cap',seed)
    # Match triangle vertex sets independently of face winding and colour.
    triangles=np.frombuffer(faces,dtype=[('xyz','<f4',(3,3)),('paint','<u4')])
    key=np.ascontiguousarray(triangles['xyz']).view('V12').reshape(-1,3)
    key.sort(axis=1)
    assert len(np.unique(key.view('V36')))==len(key),('overlapping stanchion faces',seed)
    print('PASS',seed,len(expected),'posts,',elbows,'corners,',len(rails),'rail spans.')


if __name__=='__main__':
    for index in (0,2,3,4,5,6,7):
        inspect(index)
