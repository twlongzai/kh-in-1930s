"""Measure the shortest lens-centre to mesh distance at every sampled frame.

Run at project root with .venv/bin/python src/clearance.py. Output is TSV.
Read groups.json, scene.bin and camera.txt after scene generation has finished.
The result is the best frame per category and shot, in metres. Surface distance
is unsigned. Each finite triangle includes edges/vertices. Neither its supporting
plane nor a bounding box substitutes for the triangle. Camera cuts are not swept.
"""
from pathlib import Path
import argparse
import json
import numpy as np
from swell import DATUM, LIMIT

def category(label):
    key=label.split('・')[0].split()[0]
    if key in ('挑販','路旁'):return '路旁攤販與雜物'
    if key=='人物':return '人物'
    if key in ('棧橋荷車','荷車','自轉車'):return '車輛'
    if key=='碼頭':return '碼頭貨物、軌道與機具'
    if key in ('小船','繫泊貨輪','錨地'):return '船舶及纜繩'
    if key in ('配電','椰樹','行道樹'):return '配電及樹木'
    if key in ('岸線','雨溝與石緣','山海'):return '地面及地形'
    return '建築與附屬物'

def dot(a,b):return np.einsum('...i,...i->...',a,b)

def point_triangle_sq(p,t):
    """Squared distance to each non-degenerate triangle. p may be broadcast."""
    a,b,c=t[:,0],t[:,1],t[:,2]
    u,v,w=b-a,c-b,a-c
    n=np.cross(u,v)
    da,db,dc=p-a,p-b,p-c
    area2=dot(n,n)
    inside=((dot(np.cross(u,da),n)>=0)&(dot(np.cross(v,db),n)>=0)&
            (dot(np.cross(w,dc),n)>=0)&(area2>0))
    def edge(d,e):
        s=np.clip(dot(d,e)/np.maximum(dot(e,e),1e-30),0,1)
        q=d-s[...,None]*e
        return dot(q,q)
    return np.where(inside,dot(n,da)**2/np.maximum(area2,1e-30),
                    np.minimum(edge(da,u),np.minimum(edge(db,v),edge(dc,w))))

def box_gap_sq(a,b,c,d):
    delta=np.maximum(0,np.maximum(a-d,c-b))
    return dot(delta,delta)

def closest(frames,mesh,groups):
    """Conservatively cull disjoint group, triangle and camera-interval AABBs."""
    best=np.inf
    result=None
    def visit(frame_indices,ids):
        nonlocal best,result
        pts=frames[frame_indices]
        q=box_gap_sq(lo[ids],hi[ids],pts.min(0),pts.max(0))
        ids=ids[q<best]
        if not len(ids):return
        if len(frame_indices)>4 and len(ids)*len(frame_indices)>280:
            half=len(frame_indices)//2
            blocks=(frame_indices[:half],frame_indices[half:])
            if first>=frame_indices[half]:blocks=blocks[::-1]
            for block in blocks:visit(block,ids)
            return
        # Distances are computed in float64, using exactly the binary vertices
        # that the renderer sees. Group names include doors, rails and signs.
        sq=point_triangle_sq(pts[:,None,:],tris[ids].astype('f8'))
        i,j=np.unravel_index(sq.argmin(),sq.shape)
        if sq[i,j]<best:
            best=sq[i,j]
            result=(best,int(frame_indices[i]),label,int(start//3+ids[j]))

    lower=[]
    for group in groups:
        bounds=np.asarray(group[3:]).reshape(2,3)
        d=box_gap_sq(frames,frames,bounds[0],bounds[1])
        lower.append((d.min(),int(d.argmin()),group))
    for bound,first,(label,start,length,*_) in sorted(lower):
        if bound>=best:break
        tris=mesh[start:start+length,:3].reshape(-1,3,3)
        lo=tris.min(1).astype('f8')
        hi=tris.max(1).astype('f8')
        if not np.isfinite(best):
            # A finite upper bound even for the first and largest group.
            k=box_gap_sq(lo,hi,frames[first],frames[first]).argmin()
            best=float(point_triangle_sq(frames[first],tris[k:k+1].astype('f8'))[0])
            result=(best,first,label,start//3+int(k))
        visit(np.arange(len(frames)),np.arange(len(tris)))
    return result

def read_shots(path,frames):
    if path.is_file():
        shots=[]
        for row in path.read_text().splitlines():
            if row.strip():
                start,end,label=row.strip().split(maxsplit=2)
                shots.append((int(start)-1,int(end),label))
        if shots and shots[0][0]==0 and shots[-1][1]==len(frames) and all(
            a[1]==b[0] for a,b in zip(shots,shots[1:])):
            return shots
    cuts=[0,*list(np.where(np.linalg.norm(np.diff(frames,axis=0),axis=1)>2)[0]+1),len(frames)]
    return [(a,b,'鏡頭'+str(i+1)) for i,(a,b) in enumerate(zip(cuts,cuts[1:]))]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=Path('work'))
    parser.add_argument('--shots',type=Path,default=Path('logs/shots.txt'))
    args=parser.parse_args()
    groups=json.loads((args.work/'groups.json').read_text())
    mesh=np.fromfile(args.work/'scene.bin',dtype='<f4').reshape(-1,9)
    if groups[-1][1]+groups[-1][2]!=len(mesh) or len(mesh)%3:
        raise ValueError('scene.bin and groups.json do not agree. Wait for modelling to finish.')
    frames=np.loadtxt(args.work/'camera.txt',ndmin=2)[:,:3]
    if not np.isfinite(frames).all(): raise ValueError('Non-finite camera path')
    bycategory={}
    for group in groups:bycategory.setdefault(category(group[0]),[]).append(group)
    print('鏡頭\t影格區間\t類別\t最短距離（公尺）\t最近影格\t物件群\t三角形索引（從 0 起）')
    for start,end,label in read_shots(args.shots,frames):
        rows=[]
        for cat,g in bycategory.items():
            d,frame,name,index=closest(frames[start:end],mesh,g)
            rows.append((np.sqrt(d),start+frame+1,cat,name,index))
        over_water=np.where(frames[start:end,1]<-65)[0]
        if len(over_water):
            dist=np.abs(frames[start:end,2]-DATUM)
            i=over_water[np.argmin(dist[over_water])]
            rows.append((dist[i],start+i+1,'水面','港區解析水面','—'))
            # The displaced mesh lies inside this slab even between keys.
            # This is a lower bound, not a sampled point-to-mesh distance.
            rows.append((max(0.,dist[i]-LIMIT),start+i+1,'波面下限','波峰包絡保守距離','—'))
        for distance,frame,cat,name,index in sorted(rows):
            print(label,f'{start+1}–{end}',cat,f'{distance:.4f}',frame,name,index,sep='\t',flush=True)

if __name__=='__main__':main()
