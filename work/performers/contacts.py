"""Compare baked walkers to the base geometry; use tests/gait_final.py for the full scene."""
from pathlib import Path
import sys,bpy,numpy as np,json
from math import sin,cos,pi
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
import performers as P
# mesh is static environment as imported. Shortlist nearby triangles, compare against the deforming shape, incl. crossed paths.
G=json.loads((ROOT/'work/groups.json').read_text());V=np.memmap(ROOT/'work/scene.bin',dtype='f',mode='r').reshape(-1,9)
static={}
for i,(g,a,n,x,y,z,X,Y,Z) in enumerate(G):
    if y< -48 or g.startswith(('人物','岸線')) or x>100 or z>2.:continue
    tri=V[a:a+n,:3].reshape((-1,3,3))
    tri=tri[tri[:,:,2].max(axis=1)>.008]
    if len(tri):static[i]=(tri,np.array([x,y,z]),np.array([X,Y,Z]))
s=bpy.context.scene
D=P.parts_data();actors={o['actor_id']:o for o in s.objects if 'actor_id' in o}
assert len(actors)==51, 'Open outputs/Takao-1930.blend first'
def aabb(p):
    return np.min(p,axis=0),np.max(p,axis=0)
def split(i,o):
    d=D[str(i)];m=o.data;count=len(m.vertices)
    coords=np.empty((len(m.shape_keys.key_blocks)-1,3*count),'f')
    corners=np.empty(len(m.loops),dtype='i')
    m.loops.foreach_get('vertex_index',corners)
    for j,k in enumerate(m.shape_keys.key_blocks[1:]):k.data.foreach_get('co',coords[j])
    coords=coords.reshape((len(coords),-1,3))
    if i in P.routes:
        m,x,y,ang,v,duration,start,end=P.routes[i]
        r=P.rz(ang*pi/180)
        a=P.rz(ang*pi/180-d['rot'])
        loc=np.array(G[i][3:6]);loc[:2]+=(np.array(G[i][6:8])-loc[:2])*.5
        tr=(loc-[d['x'],d['y'],d['z']])@a.T
        if -95<x<-55:tr[2]-=.002
        trig=np.array([sin(ang*pi/180),-cos(ang*pi/180),0])
        coords=coords@a.T+tr+np.array([x,y,0])
        offsets=(np.clip(np.arange(1001),start,end)-m)[:,None]*v/24*trig
        phase=((np.clip(np.arange(1001),start,end)-start)/duration+d['seed']*.637)%1.
    else:
        offsets=np.zeros((1001,3))
        start,end=(184,555) if i<100 else (540,864) if i<150 else (861,991) if i<172 else (737,868)
        phase=((np.clip(np.arange(1001),start,end)-start)/(109+i*53%46)+d['seed']*.637)%1.
        coords=coords+np.array(o.location)
    return coords,corners.reshape((-1,3)).tolist(),offsets,phase
prepared={i:split(i,o) for i,o in actors.items()}
collision={};near={}
def report(figA,figB,frame,t):
    if t:collision.setdefault((figA,figB),[]).append((frame,len(t)))
def mesh(head):
    p,r=head[0],head[1]
    return BVHTree.FromPolygons(p.tolist(),r,all_triangles=True)
camera=np.loadtxt(ROOT/'logs/camera.txt')
for f in range(1,985):
    objects={};trees={}
    for i,(q,polys,offsets,phase) in prepared.items():
        start,end=((1,384) if i<=78 else (193,552) if i<=90 else (553,864) if i<150 else (865,984) if i<172 else (745,864))
        if not start<=f<=end:continue
        j=phase[f]*len(q);k=int(j);t=j-k
        pp=q[k]*(1-t)+q[(k+1)%len(q)]*t+offsets[f]
        low,high=aabb(pp)
        objects[i]=(pp,polys,low,high)
        dist=np.linalg.norm(pp-camera[f-1,:3],axis=1).min()
        if (dist,f)<near.get(i,(1e6,9999)):near[i]=(dist,f)
    for i,(p,polys,lo,hi) in objects.items():
        for j,(q,po,a,b) in objects.items():
            if j<=i or np.any(lo>b) or np.any(hi<a):continue
            if i not in trees:trees[i]=mesh(objects[i])
            if j not in trees:trees[j]=mesh(objects[j])
            report(i,j,f,trees[i].overlap(trees[j]))
        for j,(tri,a,b) in static.items():
            if np.any(lo>b) or np.any(hi<a):continue
            ids=(tri.max(axis=1)>=lo).all(axis=1)&(tri.min(axis=1)<=hi).all(axis=1)
            if not ids.any():continue
            if i not in trees:trees[i]=mesh(objects[i])
            small=tri[ids].reshape(-1,3)
            tree=mesh((small,np.arange(len(small)).reshape(-1,3).tolist()))
            report(i,j,f,trees[i].overlap(tree))
print('nearest camera distances',sorted((round(d,2),i,f) for i,(d,f) in near.items())[:12])
for (a,b),detail in collision.items():print('Collision',a,G[a][0],b,G[b][0],len(detail),detail[0],detail[-1])
print('Done, contacts:',len(collision))
