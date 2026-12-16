"""Check planned envelopes and the output roof meshes after src/make.sh.

Use the project's .venv/bin/python from the batch root. The scene is a spatial
interpretation: these checks verify the model, not the historical evidence.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import roofscape as town


def check_geometry(block, verts, tags):
    # The full geometry must fit the buildable trapezoid's interior rectangle,
    # including projecting eaves and the diagonal boundary of each corner yard.
    lo,hi=verts.min(axis=0),verts.max(axis=0)
    assert (lo[0]>=block.left-.0001 and hi[0]<=block.right+.0001 and
            lo[1]>=block.south-.0001 and hi[1]<=block.north+.0001), (block,lo,hi)
    for y in (block.south,block.north):
        a,w=town.road(block.column,y)
        b,z=town.road(block.column+1,y)
        assert lo[0]>a+w and hi[0]<b-z, ('longitudinal road',block)
    for y in town.STREETS:
        assert hi[1]<y-5 or lo[1]>y+5, ('transverse road',block)
    # A separate joinery pass detects the main floor plates by their footing.
    lots=list(town.plots(block))
    base=np.unique(verts[verts[:,2]<-.01,:2],axis=0)
    planned=np.unique([(x,y) for p in lots for x in (p.west,p.east)
                       for y in (p.south,p.north)],axis=0)
    np.testing.assert_allclose(base,planned,atol=.0001,rtol=0)
    assert ((hi[1]+lo[1]<=238 and abs(hi[0]+lo[0])<=424)==block.detailed)
    # Distinguish a slope from a level parapet using the actual upper vertices.
    for p in lots:
        xy=(verts[:,0]>p.west-.227)&(verts[:,0]<p.east+.227)
        roof=verts[xy&(tags==4)&(verts[:,2]>p.height+.41)]
        if p.form=='flat':
            assert not len(roof),('unplanned ridge',p)
            continue
        assert len(roof),('missing ridge',p)
        crest=roof[roof[:,2]>roof[:,2].max()-.155]
        axis=int(p.across)
        assert np.ptp(crest[:,axis])>np.ptp(crest[:,1-axis]),('wrong ridge',p)
    return lots


def main():
    groups=json.loads((ROOT/'work/groups.json').read_text())
    scene=np.memmap(ROOT/'work/scene.bin',dtype='<f4',mode='r').reshape(-1,9)
    rows=[v for v in groups if v[0]=='市街・遠景']
    blocks=list(town.blocks())
    assert len(rows)==len(blocks) and rows
    all_lots=[]
    protected=[g for g in groups if g[0].startswith(('原打狗公館','湊町・市役所','堀江町','山下町'))]
    for block,(_,start,count,*bounds) in zip(blocks,rows):
        vertices=scene[start:start+count]
        lots=check_geometry(block,vertices[:,:3],vertices[:,8].view('<u4')>>24)
        all_lots.extend(lots)
        for label,_,_,x0,y0,_,x1,y1,_ in protected:
            assert x1<bounds[0] or y1<bounds[1] or x0>bounds[3] or y0>bounds[4],(label,block)
    forms=Counter((p.form,p.across) for p in all_lots)
    assert {('gable',False),('gable',True),('flat',False),('hip',False)}<=set(forms)
    for x,y,*_ in town.planted_verge():
        assert all(x<p.west or x>p.east or y<p.south or y>p.north for p in all_lots)
    for j,b in enumerate(blocks):
        for a in blocks[:j]:
            assert a.right<b.left or b.right<a.left or a.north<b.south or b.north<a.south,(a,b)
    print('PASS',len(rows),'street frontages,',len(all_lots),'lots,',dict(forms))
    print('Main buildings and roof overhangs clear of roads, shops and civic buildings.')


if __name__=='__main__':
    main()
