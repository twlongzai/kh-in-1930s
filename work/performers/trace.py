# Recover named rigid anatomical regions using exactly the random seeds of the original, unrigged triangular models.
from pathlib import Path
import os, sys, math, json, numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
import takao,geo,people
body=(ROOT/'src/people.py').read_text()
def edit(expr,label):
    global body
    lines=body.splitlines()
    for i,line in enumerate(lines):
        if line.strip().startswith(expr):
            lines[i]=' '*(len(line)-len(line.lstrip()))+'tag('+label+',locals())\n'+line
    body='\n'.join(lines)+'\n'
edit('with at((ankle[0]',"'foot'+str(s)")
edit('if manual or skirt or boots:',"'shin'+str(s)")
edit('tube(knee,pelvis,',"'thigh'+str(s)")
edit('kim=role==',"'body'")
edit('loft([(hip-.048',"'body'")
edit('rod((0,lean,sh+.01)',"'neck'")
edit('_face(role,rng,skin,hat,coat)',"'head'")
edit('_load(rng,(.137,',"'cargo'")
edit('ell(shoulder,',"'arm'+str(s)")
edit('tube(elbow,wrist,[(-.07,',"'fore'+str(s)")
edit('tube(shoulder,elbow,[(.9,',"'cuff'+str(s)")
edit('tube(elbow,wrist,[(-.11,',"'fore'+str(s)")
edit('tube(wrist,hand,',"'hand'+str(s)")
edit('_bag((x,y,z-',"'bag'")
orig_put=takao.put
allpeople=[]
def put(name,x,y,z,rot,func,*args):
    global entry
    if name.startswith('人物'):
        entry=dict(x=x,y=y,z=z,rot=rot,role=args[1],seed=args[0],regions=[])
        allpeople.append(entry)
    orig_put(name,x,y,z,rot,func,*args)
    if name.startswith('人物'):
        raw=geo.batch[-1][1]
        a=np.frombuffer(raw,dtype=[('p','<f4',(3,3)),('k','<u4')])
        xyz=a['p'];n=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        ok=np.linalg.norm(n,axis=-1)>1e-9
        entry['regions']=[[name,int(ok[:offset].sum())] for name,offset in entry['regions']]
        entry['tris']=int(ok.sum())
def tag(label,meta):
    entry['regions'].append((label,len(geo.raw)//40))
    def copy(keys,sub):
        entry[sub]={k:meta[k] for k in keys.split()}
    if label.startswith('foot'):
        copy('ankle knee pelvis',label)
        for k in 'stride lean hip sh waist span shift manual carrier skirt'.split():
            entry[k]=meta[k]
    if label.startswith('arm'):
        copy('shoulder elbow wrist holding',label)
        entry['bag']=meta['bag']
    if label.startswith('hand'):entry[label]=meta['hand']
    if label=='head':
        xt,yt,zt,c,s=geo.T
        entry['chin']=[xt,yt,zt];entry['heading']=math.atan2(s,c)
takao.put=put;people.tag=tag
exec(compile(body,'tagged','exec'),people.__dict__)
# The district generator also discovers its civic geometry relative to the project.
cwd=Path.cwd()
try:
    os.chdir(ROOT)
    takao.district()
finally:
    os.chdir(cwd)
groups=json.loads((ROOT/'work/groups.json').read_text())
rows={}
for i,gg in enumerate(groups):
    if gg[0].startswith('人物') and gg[4]>-50:
        d=allpeople.pop(0)
        assert d['role'] in gg[0]
        assert d['tris']==gg[2]//3,(i,gg[0],d['tris'],gg[2]//3)
        rows[i]=d
assert not allpeople
print(rows[72])
import re
s=json.dumps(rows,separators=(',',':'))
s=re.sub(r'-?\d+\.\d+(?:e[+-]?\d+)?',lambda x:str(round(float(x.group()),7)),s)
Path(__file__).resolve().with_name('parts.json').write_text(s)
