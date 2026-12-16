"""Triangle builder. Units are metres. Store triangles grouped by place for culling and editing."""
from contextlib import contextmanager
from math import sqrt,sin,cos,pi
from functools import lru_cache
import struct, numpy as np, json
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
from assets import names
mats='plain plaster brick wood roof stone metal glass fabric grass skin leaf dirt asphalt water dark concrete sand straw sign soil'.split()
maps=[0,1,2,3,4,5,6,0,7,8,0,8,9,10,0,0,11,12,13,0,14]
scales=[1,2.8,1.9,2.6,1.85,3.6,2,1,.65,4,1,2,2.85,3,1,1,3,3,1,1,4.2]
T=(0,0,0,1,0)
def transform(p):
    x,y,z,c,s=T
    u,v,w=p
    return x+c*u-s*v,y+s*u+c*v,z+w
@contextmanager
def at(p,rot=0):
    global T
    last=T
    x,y,z,c,s=T
    C,S=cos(rot),sin(rot)
    T=(*transform(p),C*c-S*s,C*s+S*c)
    try:yield
    finally:T=last
def add(a,b):return a[0]+b[0],a[1]+b[1],a[2]+b[2]
def sub(a,b):return a[0]-b[0],a[1]-b[1],a[2]-b[2]
def mul(a,v):return a[0]*v,a[1]*v,a[2]*v
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return mul(a,1/max(1e-10,sqrt(sum(i*i for i in a))))
def axes(a,b):
    z=norm(sub(b,a));x=norm(cross((0,0,1) if abs(z[2])<.999 else (0,1,0),z))
    return x,cross(z,x),z
def rgb(c):
    if type(c)==str: return tuple(bytes.fromhex(c.lstrip('#')))
    return tuple(round(max(0,min(255,v))) for v in c)
@lru_cache(None)
def code(c,m):
    r,g,b=rgb(c)
    return r|(g<<8)|(b<<16)|(mats.index(m)<<24)
triangle=struct.Struct('<9fI')
pack=triangle.pack
raw=bytearray()
batch=[]
labels={}
def tri(a,b,c,color,mat='plain'):
    raw.extend(pack(*transform(a),*transform(b),*transform(c),code(color,mat)))
def quad(a,b,c,d,color,mat='plain'):
    a,b,c,d=transform(a),transform(b),transform(c),transform(d)
    k=code(color,mat)
    raw.extend(pack(*a,*b,*c,k));raw.extend(pack(*a,*c,*d,k))
def poly(points,color,mat='plain'):
    for i in range(2,len(points)):tri(points[0],points[i-1],points[i],color,mat)
def _prism(p,x,y,z,k):
    a,b=sub(p,z),add(p,z)
    pts=[transform(add(h,d)) for h in (a,b) for d in (sub(mul(x,-1),y),sub(x,y),add(x,y),sub(y,x))]
    for a,b,c,d in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        raw.extend(pack(*pts[a],*pts[b],*pts[c],k));raw.extend(pack(*pts[a],*pts[c],*pts[d],k))
def box(p,size,color,mat='plain',rot=0):
    a,b,h=mul(size,.5);c,s=cos(rot),sin(rot)
    _prism(p,(a*c,a*s,0),(-b*s,b*c,0),(0,0,h),code(color,mat))
def beam(a,b,w,d,color,mat='plain'):
    x,y,z=axes(a,b)
    _prism(mul(add(a,b),.5),mul(x,w*.5),mul(y,d*.5),mul(sub(b,a),.5),code(color,mat))
@lru_cache(None)
def circle(n):return [(cos(i*2*pi/n),sin(i*2*pi/n)) for i in range(n)]
def rod(a,b,r,color,mat='plain',n=8,r2=None):
    x,y,z=axes(a,b)
    if r2 is None:r2=r
    ring=[add(mul(x,c),mul(y,s)) for c,s in circle(n)]
    P=[transform(add(a,mul(v,r))) for v in ring]
    Q=[transform(add(b,mul(v,r2))) for v in ring]
    k=code(color,mat)
    for i in range(n):
        raw.extend(pack(*P[i-1],*P[i],*Q[i],k));raw.extend(pack(*P[i-1],*Q[i],*Q[i-1],k))
    for i in range(2,n):
        raw.extend(pack(*P[0],*P[i],*P[i-1],k));raw.extend(pack(*Q[0],*Q[i-1],*Q[i],k))
def ell(p,r,color,mat='plain',n=10,rot=0):
    x,y,z=r;L=max(3,(n+1)//2);k=code(color,mat)
    with at(p,rot):
        for j in range(L+1):
            v=pi*(j/L-.5)
            Q=[transform((x*cos(v)*c,y*cos(v)*s,z*sin(v))) for c,s in circle(n)]
            if j:
                for i in range(n):
                    if j>1:raw.extend(pack(*P[i-1],*P[i],*Q[i],k))
                    if j<L:raw.extend(pack(*P[i-1],*Q[i],*Q[i-1],k))
            P=Q
def sign(p,w,h,text,fg,bg,vertical=False,rot=0):
    key=(text,fg,bg,vertical,round(w/h,2)); idx=labels.setdefault(key,len(labels))
    with at(p,rot):
        quad((-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2),(idx%256,idx//256,0),'sign')
def atlas(folder):
    from PIL import ImageChops
    # Signs have separate UVs to allow vertical boards with traditionally oriented characters.
    page=Image.new('RGB',(8192,8192));font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Songti.ttc',165,index=1)
    for (text,fg,bg,vert,aspect),i in labels.items():
        a=max(1,len(text));w,h=(210,195*a) if vert else (195*a,210)
        m=Image.new('RGB',(w,h),rgb(bg));d=ImageDraw.Draw(m)
        for j,ch in enumerate(text):
            x,y=(w/2,h/a*(j+.5)) if vert else (w/a*(j+.5),h/2)
            bb=font.getbbox(ch)
            d.text((x-(bb[2]+bb[0])/2,y-(bb[3]+bb[1])/2),ch,font=font,fill=rgb(fg),stroke_width=1)
        page.paste(m.resize((512,512),Image.Resampling.LANCZOS),(i%16*512,i//16*512))
    assert len(labels)<=256
    page.save(folder/'letters.png',compress_level=2)
    (folder/'signs.json').write_text(json.dumps(list(labels),ensure_ascii=False,indent=1))
# Most faces use world projection. Reserve coordinates on the few
# curved cloth sheets which have a real, uninterrupted grain direction.
patterns={}
def cloth_uv(layout):
    patch=np.asarray(layout,dtype='f').reshape(-1,3,2)
    patterns.setdefault(id(raw),[]).append((len(raw)//triangle.size,patch))


def save(folder=Path('work')):
    out=open(folder/'scene.bin','wb');groups=[];start=0
    for name,arr in batch:
        a=np.frombuffer(arr,dtype=[('p','<f4',(3,3)),('k','<u4')])
        xyz=a['p'];n=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        mag=np.linalg.norm(n,axis=-1);ok=mag>1e-9
        a=a[ok];xyz=a['p'];n=n[ok]/mag[ok,None]
        if not len(a):continue
        idx=(a['k']>>24).astype(int)
        f=np.abs(n).argmax(axis=1)
        uv=xyz[:,:,[0,1]].copy()
        uv[f==0,:,0]=xyz[f==0,:,1]
        uv[f!=2,:,1]=xyz[f!=2,:,2]
        uv[:,:,1]*=-1
        # tile courses run parallel to the ridge
        I=(idx==4)&(abs(n[:,0])>abs(n[:,1]))
        uv[I]=uv[I,:,::-1]
        uv/=np.asarray(scales,dtype='f')[idx,None,None]
        if id(arr) in patterns:
            # Degenerate faces are culled at export. Convert both ends
            # of the original span into indices in the surviving list.
            rank=np.r_[0,np.cumsum(ok)]
            for lo,panel in patterns[id(arr)]:
                hi=lo+len(panel)
                assert np.all(idx[rank[lo]:rank[hi]]==mats.index('fabric'))
                uv[rank[lo]:rank[hi]]=panel[ok[lo:hi]]
        pick=np.where(idx==19)[0]
        if len(pick):
            ids=(a['k'][pick]&65535).astype(int)
            uv[pick]=(np.stack((ids%16,ids//16),-1)[:,None,:]+np.array([[[.01,.99],[.99,.99],[.99,.01]],[[.01,.99],[.99,.01],[.01,.01]]])[np.arange(len(pick))%2])/16
        v=np.empty((len(a),3,9),dtype='f');v[:,:,:3]=xyz;v[:,:,3:6]=n[:,None,:];v[:,:,6:8]=uv;v.view('u4')[:,:,8]=a['k'][:,None]
        assert np.isfinite(v).all()
        v.tofile(out)
        groups.append([name,start,len(a)*3,*xyz.min((0,1)).tolist(),*xyz.max((0,1)).tolist()])
        start+=len(a)*3
    out.close()
    (folder/'groups.json').write_text(json.dumps(groups,ensure_ascii=False,indent=1))
    (folder/'groups.txt').write_text(''.join(' '.join(map(str,g[1:]))+'\n' for g in groups))
    atlas(folder); print(f'{len(groups)} groups {start//3:,} triangles {len(labels)} signs',flush=True)
@contextmanager
def group(name,p=(0,0,0),rot=0):
    global raw
    last=raw;raw=bytearray()
    with at(p,rot): yield
    batch.append((name,raw));raw=last
