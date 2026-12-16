"""Pure CPU checks on the car-body geometry and actual per-corner finish.

Run with .venv/bin/python -B tests/wagon_surface.py before packing. The
separate Blender test rolling_stock.py still checks the packed vehicles.
"""
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import random
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import geo
import hawser
import port
import wagon_body as body


def build():
    """Record part boundaries without relying on scene indices."""
    log={k:[] for k in ('_joinery','_sweep','_bolt','threshold')}
    def wrap(owner,key):
        fn=getattr(owner,key)
        def record(*args,**kw):
            first=len(geo.raw)//geo.triangle.size
            transform=geo.T
            fn(*args,**kw)
            last=len(geo.raw)//geo.triangle.size
            log[key].append((slice(first,last),transform,args))
        return patch.object(owner,key,record)
    before=random.getstate()
    with ExitStack() as stack:
        for key in log:stack.enter_context(wrap(body.Body if key=='threshold' else body,key))
        log['round_tube']=[]
        stack.enter_context(wrap(hawser,'round_tube'))
        log['van_pair']=[]
        stack.enter_context(wrap(port.goods,'van_pair'))
        stack.enter_context(geo.group('Two unmarked wagons'))
        for van,x in ((True,-25.),(False,-17.109)):
            with geo.at((x,-60.,0.)):port._wagon(van)
    assert random.getstate()==before
    blob=geo.batch.pop()[1]
    log['weave']=geo.patterns.pop(id(blob))
    data=np.frombuffer(blob,dtype=[('xyz','<f4',(3,3)),('rgbm','u1',4)])
    return log,data['xyz'].astype('d'),data['rgbm']


def closed(patches,xyz):
    """Every directed edge occurs once and has a reversed mate."""
    for span,position,args in patches:
        pts=xyz[span]
        q=pts-pts.mean((0,1))
        a,b,c=q.transpose(1,0,2)
        n=np.cross(b-a,c-a)
        assert np.linalg.norm(n,axis=1).min()>1.e-9,('degenerate face',position,span)
        assert (n*a).sum()>0.,('inward winding',position,span)
        ids=np.unique(pts.reshape(-1,3),axis=0,return_inverse=True)[1].reshape(-1,3)
        pairs=np.roll(ids,-1,axis=1)
        scale=1+ids.max()
        edges=np.sort((ids*scale+pairs).ravel())
        back=np.sort((pairs*scale+ids).ravel())
        assert np.array_equal(edges,back) and np.all(np.diff(edges)>0),('open edge',position,span)
    print('PASS',len(patches),'closed components, no collapsed or unpaired edges.')


def bearing(steel,bolts,xyz):
    """Pierce the parent metal at the centre and 12 rim points of every seat."""
    for span,_,_ in bolts:steel[span]=False
    tri=xyz[steel]
    low=tri.min(1)-.000025
    high=tri.max(1)+.000025
    checks=0
    for span,trans,(_,origin,axis,r,reach) in bolts:
        pos=np.asarray(trans[:3])+origin
        out=np.argmax(np.abs(axis))
        plane=[i for i in range(3) if i!=out]
        # The first ring sinks into the parent, the last is in front.
        h=(xyz[span]-pos)@np.array(axis)
        assert h.min()<-.0014 and h.max()>reach-.00002
        accept=(low[:,out]<pos[out])&(high[:,out]>pos[out])
        for i in plane:
            accept&=(low[:,i]<pos[i]+1.3*r)&(high[:,i]>pos[i]-1.3*r)
        wall=tri[accept]
        wall=wall[np.max(abs(wall[:,:,out]-pos[out]),axis=1)<.000025]
        assert len(wall)>0,('no washer seat',pos)
        profile=wall[:,:,plane]
        ring=xyz[span].reshape(-1,3)[h.ravel()<-.0014]
        ring=ring[np.linalg.norm(ring[:,plane]-pos[plane],axis=1)>r]
        sample=np.vstack((pos,np.unique(ring,axis=0)))[:,plane]
        assert len(sample)==13
        # Projection of the ring onto its backing plate. Its points may
        # fall on different triangles or on a shared triangulation edge.
        ab=np.roll(profile,-1,axis=1)-profile
        delta=sample[:,None,None,:]-profile
        signed=ab[:,:,0]*delta[:,:,:,1]-ab[:,:,1]*delta[:,:,:,0]
        inside=(signed.min(2)>-1.e-9)|(signed.max(2)<1.e-9)
        assert inside.any(1).all(),('overhanging washer',pos,sample[~inside.any(1)])
        checks+=len(sample)
    print('PASS',len(bolts),'washer seats,',checks,'centre and perimeter probes.')


def surface(log,xyz,rgbm):
    uv=np.full((*xyz.shape[:2],2),np.nan,'f')
    before=np.broadcast_to(rgbm[:,None,:]/255.,(*xyz.shape[:2],4)).astype('f')
    tint=before.copy()
    wood=rgbm[:,3]==geo.mats.index('wood')
    panels=[row for row in log['_joinery'] if row[2][-1]!='steel']
    assert len(panels)==140
    expected=np.zeros(len(wood),bool)
    for span,_,_ in panels:expected[span]=True
    count=body.dress(xyz,wood,tint,uv)
    assert count==expected.sum()
    assert np.array_equal(expected,np.isfinite(uv).all((1,2)))
    assert np.array_equal(before[~expected],tint[~expected]),'tint leaked into cargo'
    assert np.all(tint[expected,:,3]==before[expected,:,3])
    # Timber around knots can turn slightly. With metric coordinates,
    # a rotated face or mirrored triangle fails these directional tests.
    minimum=1.
    total=0
    chips=0
    for span,_,(_,centre,size,_,axis,out,kind) in panels:
        q=xyz[span]
        a,b,c=q.transpose(1,0,2)
        n=np.cross(b-a,c-a)
        depth=np.sign(centre[out])*n[:,out]/np.linalg.norm(n,axis=1)
        broad=depth>.75
        cross=3-axis-out
        plane=q[:,:, [axis,cross]]
        delta=(plane[:,1:]-plane[:,:1])[broad]
        grain=uv[span]
        du=(grain[:,1:]-grain[:,:1])[broad]
        jac=np.linalg.solve(delta,du)
        minimum=min(minimum,np.linalg.det(jac).min())
        assert jac[:,0,0].min()>.55 and jac[:,1,1].min()>.41,('grain across stock',centre)
        total+=len(jac)
        # Isolated chips actually retreat into the exposed arris.
        # Their cut should leave the full stock width at the back.
        front=np.sign(centre[out])*q[:,:,out]
        retreat=front.max()-front
        pos=q[:,:,cross]
        lip=.5*size[cross]-abs(pos-.5*(pos.min()+pos.max()))
        assert np.ptp(pos)>=size[cross]-.00002
        along=q[:,:,axis]
        free=(along>along.min()+.01)&(along<along.max()-.01)
        if (free&(lip>.001)&(lip<.007)&(retreat>.0063)&(retreat<.018)).any():chips+=1
    assert minimum>.36 and 5<=chips<135,(minimum,chips)
    d=((tint-before)[expected,:,:3]*255).mean(2)
    assert -32<d.min()<-10 and 12<d.max()<32 and np.abs(d).mean()<6.
    print('PASS',count,'faces on',len(panels),'boards.',total,'outward triangles, minimum UV determinant',
          f'{minimum:.3f},',chips,'boards with deep edge wear.')


def clearances(log,xyz):
    for s in (-1,1):
        # Both moving panels must clear the actual stationary strap heads.
        leaves=[xyz[k] for k,_,a in log['_joinery'] if a[-1]=='door' and s*a[1][1]>0]
        assert len(leaves)==12
        xs=sorted((t[:,:,0].min(),t[:,:,0].max()) for t in leaves)
        gaps=np.array([b[0]-a[1] for a,b in zip(xs,xs[1:])])
        assert np.all(abs(gaps-.003)<.00001)
        fixed=[xyz[k] for k,t,a in log['_bolt'] if abs(t[0]+25.)<.001 and a[2][1]==s]
        clearance=(s*np.concatenate(leaves)[:,:,1]).min()-(s*np.concatenate(fixed)[:,:,1]).max()
        assert clearance>.014,('panel meets bolt',s,clearance)
        opening=xs[0][0]+25.+1.031 if s<0 else 1.031-(xs[-1][1]+25.)
        assert abs(opening-(1.9325 if s<0 else .3545))<.00001
        print('PASS',s,'door. Clear of stanchion heads by',round(1000*float(clearance),2),
              'mm. Opening to boards',round(1000*float(opening),2),'mm.')
    assert len(log['threshold'])==2
    for span,_,(_,s) in log['threshold']:
        strip=xyz[span]
        y=s*(strip[:,:,1]+60.)
        assert abs(y.min()-1.0595)<.00001 and abs(y.max()-1.095)<.00001
        assert abs(strip[:,:,2].min()-.966)<.00001 and .998<strip[:,:,2].max()<1.0
        assert np.max(abs(strip[:,:,0]+25.))<1.031


def _contacts(lower,upper):
    """Extrema of the gap over the overlap of projected triangle pairs.

    The two skins have unrelated triangulations. At their intersection
    the gap is linear, so test every enclosed corner and edge crossing.
    """
    def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
    def plane(t):
        a,b,c=t.transpose(1,0,2)
        n=np.cross(b-a,c-a)
        assert np.all(abs(n[:,2])>1.e-8)
        return -n[:,:2]/n[:,2:]
    def gap(a,b):
        # Height at points of b which lie within a, independent of winding.
        delta=b-a[:,:1]
        grad=plane(a)
        dist=delta[:,:,2]-(delta[:,:,:2]*grad[:,None]).sum(2)
        edges=np.roll(a,-1,1)-a
        sides=cross(edges[:,None],b[:,:,None]-a[:,None])
        within=(sides.min(2)>=-1e-11)|(sides.max(2)<=1e-11)
        return np.where(within,dist,np.inf)
    # Cull pairs whose projected bounds are disjoint.
    l0,l1=lower.min(1),lower.max(1)
    u0,u1=upper.min(1),upper.max(1)
    pairs=(l0[:,None,0]<=u1[:,0])&(l1[:,None,0]>=u0[:,0])
    pairs&=(l0[:,None,1]<=u1[:,1])&(l1[:,None,1]>=u0[:,1])
    i,j=np.nonzero(pairs)
    a,b=lower[i],upper[j]
    # Sample the underside vertices as in the separate packaged check.
    d=gap(a,b)
    gaps=np.full((len(upper),3),np.inf)
    np.minimum.at(gaps,j,d)
    # Also test every covered lower corner and crossing pair of edges.
    db=gap(b,a)
    a=a[:,:,None]
    b=b[:,None]
    du,dv=np.roll(a,-1,1)-a,np.roll(b,-1,2)-b
    det=cross(du,dv)
    safe=np.where(abs(det)>1.e-15,det,1.)
    u=cross(b-a,dv)/safe
    v=cross(b-a,du)/safe
    within=(abs(det)>1.e-15)&(u>=0.)&(v>=0.)&(u<=1.)&(v<=1.)
    z=b[...,2]+dv[...,2]*v-a[...,2]-du[...,2]*u
    values=[d[np.isfinite(d)],-db[np.isfinite(db)],z[within]]
    limit=np.full(len(upper),-np.inf)
    for val in (np.where(np.isfinite(d),d,-np.inf),-db,np.where(within,z,-np.inf)):
        np.maximum.at(limit,j,val.reshape(len(i),-1).max(1))
    return np.concatenate(values),gaps,limit


def _stitched(top,bottom,cords,xyz,start,stop):
    """Project the actual ends of each overcast stitch into its own sack."""
    stitches=[]
    for span,_,args in cords:
        if not (start<=span.start<stop):continue
        n=args[4]
        if n!=6:continue
        # Omit the end caps. Recover the thread axis at each ring.
        rows=xyz[span][n-2:-(n-2)].reshape(-1,n,2,3,3)
        centres=np.concatenate((rows[:1,:,0,1],rows[:,:,0,2])).mean(1)
        stitches.append(centres[[0,len(centres)//2,-1]])
    assert len(stitches)>=90
    points=np.asarray(stitches).reshape(-1,3)
    def heights(faces):
        a,b,c=faces.transpose(1,0,2)
        e,f=b-a,c-a
        d=points[:,None]-a
        nz=np.cross(e,f)[:,2]
        u=(d[:,:,0]*f[:,1]-d[:,:,1]*f[:,0])/nz
        v=(e[:,0]*d[:,:,1]-e[:,1]*d[:,:,0])/nz
        within=(u>=-1.e-7)&(v>=-1.e-7)&(u+v<=1.0000001)
        dz=d[:,:,2]-e[:,2]*u-f[:,2]*v
        return np.where(within,dz,np.inf).min(1)
    high,low=heights(top),heights(bottom)
    enclosed=(high<0.)&(low>0.)&np.isfinite(low)
    assert (enclosed.reshape(-1,3)==[True,False,True]).all(),'unseated or buried stitch'
    return len(stitches)


def van_sacks(log,xyz,rgbm):
    """Check cloth, UVs and sewing in the same car as the packed test."""
    ((span,origin,_),)=log['van_pair']
    pieces=xyz[span]
    pigment=rgbm[span]
    cloth=pigment[:,3]==geo.mats.index('fabric')
    starts=np.flatnonzero(cloth&~np.r_[False,cloth[:-1]])
    assert len(starts)==2 and starts[0]==0
    count=36*24*4
    assert cloth.sum()==2*count
    assert np.all(pigment[~cloth,3]==geo.mats.index('straw'))
    stitches=0
    bags=[]
    thread=[]
    assert len(log['weave'])==2
    for k,(start,stop) in enumerate(zip(starts,(*starts[1:],len(pieces)))):
        assert np.all(cloth[start:start+count])
        data=pieces[start:start+count].reshape(-1,4,3,3)
        high,low=(data[:,i:i+2].reshape(-1,3,3) for i in (0,2))
        bags.append((high,low))
        thread.append(pieces[start+count:stop])
        first,uv=log['weave'][k]
        assert first==span.start+start and uv.shape==(count,3,2)
        # Keep both faces on plain cloth, clear of the donor's seams.
        lower,upper=(.48,.85) if k else (.05,.36)
        assert uv[:,:,0].min()>lower and uv[:,:,0].max()<upper
        delta=uv[:,1:]-uv[:,:1]
        orient=np.linalg.det(delta).reshape(-1,4)
        assert np.all(orient[:,:2]<0.) and np.all(orient[:,2:]>0.)
        for side,sign in ((high,1.),(low,-1.)):
            normal=np.cross(side[:,1]-side[:,0],side[:,2]-side[:,0])
            assert np.all(normal[:,2]*sign>1.e-8),'folded through surface'
        stitches+=_stitched(high,low,log['round_tube'],xyz,first+count,span.start+stop)
    closed([(slice(start,start+count),origin,None) for start in starts],pieces)
    # No penetration between the top and bottom of each casing, or
    # between the independently slanted casings. Skins meet at their rim.
    for top,bottom in bags:
        distance,_,_=_contacts(bottom,top)
        assert min(distance)>-1.e-6
    down=bags[1][1]
    gap,vertices,limit=_contacts(bags[0][0],down)
    assert 0.<=min(gap)<.0001,('gap between sacks',min(gap))
    unique=np.unique(down.reshape(-1,3),axis=0,return_index=True)[1]
    fraction=np.mean(vertices.ravel()[unique]<.002)
    area=np.cross(down[:,2]-down[:,0],down[:,1]-down[:,0])[:,2]
    contact=np.sum(area[(vertices<.002).all(1)&(limit<.002)])/np.sum(area)
    assert fraction>.44 and contact>.61,('poor support',fraction,contact)
    floor=np.unique(bags[0][1].reshape(-1,3),axis=0)
    feet=np.mean(abs(floor[:,2]-1.)<.00001)
    assert feet>.45 and pieces[:,:,2].min()>=.99999
    # Establish actual bearing on the planks, accounting for their gaps.
    deck=xyz[(rgbm[:,3]==geo.mats.index('wood'))&(abs(xyz[:,:,2]-1.)<.00001).all(1)]
    assert len(deck)>0
    support=floor[abs(floor[:,2]-1.)<.00001,:2]
    covered=((support[:,None]>=deck.min(1)[None,:,:2])&(support[:,None]<=deck.max(1)[None,:,:2])).all(2)
    assert np.mean(covered.any(1))>.9
    # The closing cord and two cut ends stay outside the opposite bag.
    # Reject even a shared bounding box between opposite components.
    def disjoint(a,b):
        lo,hi=a.min(1),a.max(1)
        left,right=b.min(1),b.max(1)
        mask=(hi[:,2]>=left[:,2].min())&(lo[:,2]<=right[:,2].max())
        lo,hi=lo[mask],hi[mask]
        for i in range(0,len(lo),256):
            keep=np.ones((len(lo[i:i+256]),len(left)),bool)
            for d in (2,1,0):
                keep&=lo[i:i+256,d,None]<=right[:,d]
                keep&=hi[i:i+256,d,None]>=left[:,d]
                if not keep.any():break
            assert not keep.any(),'stitch may catch adjoining surface'
    disjoint(thread[0],thread[1])
    for k,fibre in enumerate(thread):
        disjoint(fibre,np.concatenate(bags[1-k]))
        a,b,c=fibre.transpose(1,0,2)
        assert np.linalg.norm(np.cross(b-a,c-a),axis=1).min()>1.e-9,'collapsed thread'
    other=np.concatenate((xyz[:span.start],xyz[span.stop:]))
    pile=pieces.reshape(-1,3)
    near=(other.max(1)>pile.min(0)+[0,0,.0001]).all(1)&(other.min(1)<pile.max(0)).all(1)
    assert not near.any(),'obstruction at the sacks in the wagon'
    print('PASS two sacks,',stitches,'stitches,',len(gap),'bearing probes, minimum gap',
          round(float(min(gap))*1000,3),'mm. Vertex contact with lower sack and floor',
          round(float(fraction)*100,1),'% and',round(float(feet)*100,1),'%. Projected support',
          round(float(contact)*100,1),'%.')


if __name__=='__main__':
    log,points,tags=build()
    closed(log['_sweep'],points)
    bearing(tags[:,3]==geo.mats.index('metal'),log['_bolt'],points)
    surface(log,points,tags)
    clearances(log,points)
    van_sacks(log,points,tags)
