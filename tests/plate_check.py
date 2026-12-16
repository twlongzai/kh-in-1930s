"""Check the actual geometry used when building the three quayside hulls."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import port
import geo
import coasters
import hull_lines


def inspect_hull(index):
    skin=port.VESSELS[index]
    ends=[]
    uprights={}
    belt=[]
    pins=[]
    def line(a,b,r=.019,c=port.soot,sag=.0):
        if c=='403f3b':ends.extend((a,b))
        if r==.0087:
            assert a not in uprights and a[2]>b[2], ('duplicate butt',index,a,b)
            uprights[a]=(b,c)
    def panel(a,b,c,d,tint,mat):
        if tint=='794439':
            belt.extend(sorted((a,b,c,d),key=lambda x:x[2])[-2:])
    def rod(a,b,r,c,mat='plain',n=8,r2=None):
        if r==.020 and r2==.012:pins.append((a,b))
    geo.raw.clear()
    with patch.object(port,'_line',line),patch.object(port,'quad',panel),patch.object(port,'rod',rod):
        port._steamer_shell(skin.hull,index)
    butt_ends={p[0] for p in uprights.values()}
    top=set(uprights)-butt_ends
    bottom=butt_ends-set(uprights)
    rows=(3,4,3)[index]
    n=len(port.LOFTS[skin])-1
    assert len(ends)==4*n*rows and len(pins)>1200
    assert len(top)==len(bottom)>40 and len(belt)==n*4+4
    ends=np.asarray(ends)
    # Every measured rivet line must follow an integer course. Intersect
    # the signed coordinates on each *actual* span with the outlet axis,
    # so an invented extra streak on an intervening plate fails the test.
    datum=(hull_lines.CENTRES[index],-72.,-1.65)
    channels=hull_lines.surface_coordinates(index,ends+datum)
    age=channels[:,0]
    assert np.abs(age-age.round()).max()<.006 and age.min()>.99
    assert np.isfinite(channels).all()
    centers=0
    for side in (-1,1):
        outlets=hull_lines.runoff_sources(index,side)
        assert len(outlets)==((5,5),(10,9),(7,7))[index][int(side>0)]
        expected=np.array([outlet[0] for outlet in outlets])
        for row in range(1,rows+1):
            match=(age[::2].round()==row)&(side*ends[::2,1]>0)
            lines=ends[:,0].reshape(-1,2)[match]
            lo,hi=channels[:,1].reshape(-1,2)[match].T
            hits=(lo*hi)<0
            positions=lines[hits,0]-np.diff(lines[hits],axis=1)[:,0]*lo[hits]/(hi[hits]-lo[hits])
            assert len(positions)==len(expected) and np.max(abs(positions-expected))<.001
            centers+=len(positions)
    print('PASS',index,len(age),'riveted endpoints and',centers,'outlet and hawse projections.')
    def gap(p):
        return min(np.linalg.norm(ends-p,axis=1))
    def lower_gap(p):
        return min(gap(p),min(np.linalg.norm(np.asarray(belt)-p,axis=1)))
    assert max(map(gap,top))<.010
    assert max(map(lower_gap,bottom))<.010
    chain_lengths=Counter()
    stripes=0
    for point in top:
        k=0
        while point in uprights:
            point,tint=uprights[point]
            if tint!='3e3e3b':
                assert tint==('393632','767668','8d8570')[index]
                stripes+=1
            k+=1
        chain_lengths[k]+=1
    assert sum(k*v for k,v in chain_lengths.items())==len(uprights)
    assert stripes>12
    print('PASS',index,len(pins),'rivets,',len(top),'butts follow plate boundaries,',stripes,'intersections painted through stripe.')


if __name__=='__main__':
    for index in range(3):
        inspect_hull(index)


def inspect_portlights(i):
    """Include a 235 mm radius around each opening for its frame and rain hood."""
    original=port.rod
    eyes=[]
    edges=[]
    def trace(a,b,r,c,mat='plain',n=8,r2=None):
        if (r,c) in ((.161,'565247'),(.171,'665844')):
            eyes.append([a[0],a[2],.235])
        original(a,b,r,c,mat,n,r2)
    def seam(a,b,r=.019,c=port.soot,sag=0.):
        if r==.0087 or c=='403f3b':
            edges.append([[a[0],a[2]],[b[0],b[2]],r])
    geo.raw.clear()
    with patch.object(port,'_line',seam),patch.object(port,'rod',trace),patch.object(coasters,'rod',trace):
        port.steamer(i)
    g=np.asarray([a for a,b,r in edges])
    d=np.asarray([b for a,b,r in edges])-g
    w=np.asarray([r for a,b,r in edges])
    near=[]
    for x,z,rad in eyes:
        a=(x,z)-g
        t=np.clip((a*d).sum(axis=1)/(d*d).sum(axis=1),0,1)
        gap=np.linalg.norm(a-t[:,None]*d,axis=1)-w-rad
        near.append(gap.min())
        assert gap.min()>0.,(i,x,z,'plate crossing porthole',edges[np.argmin(gap)])
    assert len(eyes)==(8,18,10)[i],(i,len(eyes))
    print('PASS',i,'portlights',len(eyes),'min reserve including brow and jamb',round(min(near)*1000,2),'mm')


if __name__=="__main__":
    for index in range(3):
        inspect_portlights(index)
