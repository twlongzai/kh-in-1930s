"""Adapt the openly licensed MakeHuman HM08 head to the metric clothes and existing hats."""
from pathlib import Path
import numpy as np
import gzip
from functools import lru_cache
D=Path(__file__).resolve().parents[1]/'assets'/'head'
@lru_cache(None)
def base():
    verts=[];uv=[];faces=[];by={}
    for line in (D/'base.obj').read_text().splitlines():
        if line.startswith('v '):verts.append(tuple(map(float,line.split()[1:4])))
        if line.startswith('vt '):uv.append(tuple(map(float,line.split()[1:3])))
        if line.startswith('g '):grp=line.split()[1]
        if line.startswith('f '):
            a=tuple(tuple(int(j)-1 for j in i.split('/')[:2]) for i in line.split()[1:])
            if grp=='body':faces.append(a)
            by.setdefault(grp,set()).update(q[0] for q in a)
    return np.array(verts),np.array(uv),faces,{k:np.array(sorted(v)) for k,v in by.items()}
@lru_cache(None)
def delta(name):
    dat=np.loadtxt(gzip.open(D/(name+'.target.gz')))
    result=np.zeros_like(base()[0]);result[dat[:,0].astype(int)]=dat[:,1:4]
    return result
def model(female,age=.21,seed=20):
    v,uv,f,groups=base()
    gender='female' if female else 'male'
    v=v+delta(f'asian-{gender}-young')*(1-age)+delta(f'asian-{gender}-old')*age
    v+=delta(['head-oval','head-round','head-diamond'][seed%3])*(.075+.13*((seed*71)%79)/78.)
    v+=delta('nose-width2-incr')*((seed%8-4)*.045)
    v+=delta('mouth-corner-puller')*(seed%5*.028)
    return v,uv,f,groups
if __name__=='__main__':
    for fem in (0,1):
        v,uv,f,g=model(fem)
        print(len(v),len(f),uv.shape)
        for k in ('body','joint-l-eye','helper-l-eye','joint-head','joint-neck','joint-mouth','joint-jaw','joint-tongue-1'):
            q=v[g[k]]
            print(k,q.shape,q.mean(0).round(4),q.min(0).round(4),q.max(0).round(4))
        q=v[g['body']]
        for y in np.arange(q[:,1].max()-.05,q[:,1].max()-2.66,-.1):
            a=q[abs(q[:,1]-y)<.05]
            if len(a):print('%.2f'%y,a[:,0].max().round(3),a[:,2].min().round(3),a[:,2].max().round(3),a[:,2].argmax())
