"""Measure cargo bases and layers on the generated quay after src/make.sh.

Use .venv/bin/python. A replay supplies triangle ranges for each parcel.
All measurements use the vertices actually written into work/scene.bin.
"""
from collections import Counter
from contextlib import contextmanager,ExitStack
from itertools import combinations
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import geo
import port_goods as goods


def tiles(seed,position):
    # Keep parcel boundaries even when two orders share the same colour.
    marks=[]
    depth=0
    original=geo.at
    @contextmanager
    def lot(*args,**kw):
        nonlocal depth
        with original(*args,**kw):
            depth+=1
            start=len(geo.raw)//40
            yield
            if depth==1:
                marks.append(('lot',start,len(geo.raw)//40))
            depth-=1
    def trace(name):
        build=getattr(goods,name)
        def collect(*args,**kw):
            start=len(geo.raw)//40
            build(*args,**kw)
            end=len(geo.raw)//40
            marks.append((name,start,end))
            if name=='cake' and kw.get('press'):
                if kw.get('upright'):
                    marks.append(('upright',start,end))
                else:
                    # Capture the stack axes before entering the next order.
                    plan=(geo.transform(args[2]),geo.T[3:],kw['press'],kw['loaded'])
                    marks.append((plan,start,end))
        return collect
    geo.raw=bytearray()
    with original(position),ExitStack() as stack:
        stack.enter_context(patch.object(geo,'at',lot))
        for name in ('case','cake','bag','_emit_sack','_crib'):
            stack.enter_context(patch.object(goods,name,trace(name)))
        goods.apron_loads(seed)
    raw=np.frombuffer(geo.raw,dtype=[('p','<f4',(3,3)),('k','<u4')])['p']
    # The triangle exporter discards zero-area faces.
    n=np.cross(raw[:,1]-raw[:,0],raw[:,2]-raw[:,0])
    ok=np.linalg.norm(n,axis=1)>1.e-9
    offset=np.r_[0,np.cumsum(ok)]
    return raw[ok],[(key,offset[a],offset[b]) for key,a,b in marks]


def metric(skin,triangles):
    """Count lower-skin vertices bearing on the previous layer."""
    lo,hi=skin.min(0),skin.max(0)
    keep=(triangles.max(1)>=lo-.004).all(1)&(triangles.min(1)<=hi+.004).all(1)
    a,b,c=triangles[keep].astype(float).transpose(1,0,2)
    assert len(a)>0,('unsupported bag',lo,hi)
    b-=a
    c-=a
    d=skin[:,None,:]-a
    def cross(x,y):return x[...,0]*y[...,1]-x[...,1]*y[...,0]
    area=cross(b,c)
    assert np.all(area>1.e-8)
    u=cross(d,c)/area
    v=cross(b,d)/area
    inside=(u>=-.0001)&(v>=-.0001)&(u+v<=1.0001)
    gap=d[:,:,2]-(u*b[:,2]+v*c[:,2])
    assert np.all(gap[inside]>=-.0002),('interpenetrating layers',gap[inside].min(),lo)
    return np.any(inside&(gap<=.003),1)


def press_contacts(cargo,marks,z,stats):
    """Check actual cut surfaces against their tilted supports and chocks."""
    upright=[]
    previous=None
    for key,a,b in marks:
        if key=='upright':
            points=np.unique(cargo[a:b].reshape(-1,3),axis=0)
            assert abs(points[:,2].min()-z)<.0001,('standing cake',points.min(0))
            upright.append(points)
        elif key=='_crib' and upright:
            # Both wedges touch every cake in this row. Discard vertical
            # end grain and the flat undersides of the two separate chocks.
            for block in np.split(cargo[a:b].astype(float),2):
                normals=np.cross(block[:,1]-block[:,0],block[:,2]-block[:,0])[:,2]
                mask=(abs(normals)>1.e-7)&(block[:,:,2].max(1)>z+.03)
                slopes=block[mask]
                reverse=normals[mask]<0.
                slopes[reverse]=slopes[reverse,::-1]
                for rim in upright:
                    assert metric(rim,slopes).any(),('free rim',rim.min(0))
            stats['on edge']+=len(upright)
            upright.clear()
        elif isinstance(key,tuple):
            origin,(c,s),(height,lower,upper),loaded=key
            tri=cargo[a:b].astype(float)
            relative=tri-origin
            xy=relative[:,:,:2]@np.array(((c,-s),(s,c)))
            under=relative[:,:,2]-xy@lower
            over=relative[:,:,2]-xy@upper-height
            assert under.min()>-.00005,('below bearing surface',origin)
            if loaded:assert over.max()<.00005,('binding above bearing surface',origin)
            face=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]
            bottom=(np.max(abs(under),1)<.00005)&(face<-1.e-6)
            top=(np.max(abs(over),1)<.00005)&(face>1.e-6)
            assert -face[bottom].sum()>.08 and face[top].sum()>.08,('lost press face',origin)
            if previous is None:
                assert abs(origin[2]-z)<.0001
            else:
                base=np.unique(tri[bottom].reshape(-1,3),axis=0)
                assert metric(base,previous).mean()>.21,('unsupported cake',origin)
                stats['interfaces']+=1
            previous=tri[top] if loaded else None
            stats['flat']+=1
    assert not upright and previous is None


def check():
    groups=json.loads((ROOT/'work/groups.json').read_text())
    mesh=np.memmap(ROOT/'work/scene.bin',mode='r',dtype='<f4').reshape(-1,9)
    floor=mesh[:groups[0][2],:3].reshape(-1,3,3)
    apron=floor[(np.ptp(floor[:,:,0],axis=1)>539.9)&
                (np.ptp(floor[:,:,2],axis=1)<.0001)&
                (np.abs(.5*(floor[:,:,1].max(1)+floor[:,:,1].min(1))+57.2)<.001)]
    z=float(apron[:,:,2].max())
    counts=Counter()
    press=Counter()
    piles=[]
    contacts=[]
    area_share=[]
    for i,seed in enumerate(goods.APRON):
        label,start,count,*_=groups[i+177]
        assert label=='碼頭・貨棧 '+str(i-8),label
        panel=mesh[start:start+count,:3].reshape(-1,3,3)
        raw,marks=tiles(seed,((i-8)*25.,-65.,0.))
        hits=np.flatnonzero((panel==raw[0]).all((1,2)))
        matches=[j for j in hits if np.array_equal(raw,panel[j:j+len(raw)])]
        assert len(matches)==1,('mismatched cargo range',seed,hits)
        cargo=panel[matches[0]:matches[0]+len(raw)]
        press_contacts(cargo,marks,z,press)
        skins=[]
        for kind,a,b in marks:
            if isinstance(kind,tuple) or kind in ('upright','_crib'):continue
            points=cargo[a:b].reshape(-1,3)
            lo,hi=points.min(0),points.max(0)
            if kind=='lot':
                piles.append((lo,hi))
                assert lo[1]>-64.97 and hi[1]<-49.4,(seed,lo,hi)
                # The cross-bonded lots have many closed skins. The
                # smaller mixed order may have one loose bag on canvas.
                if len(skins)>1:
                    for j,(base,crown,area) in enumerate(skins):
                        if base[:,2].min()<z+.001:continue
                        support=metric(base,np.concatenate([t for _,t,_ in skins[:j]]))
                        contacts.append(support.mean())
                        area_share.append(np.average(support,weights=area))
                skins=[]
            elif kind=='_emit_sack':
                faces=cargo[a:a+4*goods.SACK_DEPTH*goods.SACK_LENGTH].reshape(-1,4,3,3)
                base,idx=np.unique(faces[:,2:].reshape(-1,3),axis=0,return_inverse=True)
                top=faces[:,:2].reshape(-1,3,3)
                assert len(base)==(goods.SACK_LENGTH+1)*(goods.SACK_DEPTH+1),len(base)
                # Nonuniform spacing places many vertices at the seam.
                # Report support by both raw count and the projected area
                # of neighbouring patches. Each corner receives one third.
                bottom=base[idx].reshape(-1,3,3)
                area=np.cross(bottom[:,2]-bottom[:,0],bottom[:,1]-bottom[:,0])[:,2]
                assert area.min()>1.e-8,('folded parcel',seed,lo,area.min())
                weight=np.bincount(idx.ravel(),weights=np.repeat(area,3))
                skins.append((base,top,weight))
            if kind=='lot' or lo[2]<z+.068:
                assert abs(lo[2]-z)<.0002,('off the apron',seed,kind,lo[2]-z)
                counts[kind]+=1
    for (lo,hi),(a,b) in combinations(piles,2):
        assert np.any(np.minimum(hi,b)<=np.maximum(lo,a)),('overlapping lots',lo,a)
    assert len(piles)==104
    expected=[n for lot in goods.MEAL_ORDERS.values() for pair in lot for n in pair]
    assert press['flat']==sum(max(n,0) for n in expected)
    assert press['interfaces']==sum(max(n-1,0) for n in expected)
    assert press['on edge']==sum(max(-n,0) for n in expected)
    print('PASS pressed cakes and chocks',dict(press))
    assert min(contacts)>.12,min(contacts)
    assert min(area_share)>.2,min(area_share)
    print('PASS Minimum area-weighted contact',round(100*min(area_share),1),'per cent.')
    print('PASS cargo bases on the loading strip',dict(counts))
    print('PASS',len(contacts),'bags above the base layer. At least',
          round(100*min(contacts),1),'per cent of lower vertices bear within 3 mm.')


if __name__=='__main__':
    check()
