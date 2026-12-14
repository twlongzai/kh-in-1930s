"""Inspect joint reach and porter geometry in the packed scene."""
import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
import freight as f
f._init()
ik=f._ik
vals=[]
def myik(a,b,pole,h1,h2):
    vals.append((i,sign,h1,(b-a).length/(h1+h2)))
    return ik(a,b,pole,h1,h2)
f._ik=myik
for sign in (1,-1):
    for i in range(144):
        f._body(i,sign,False)
for h in (.401,.287):
    x=[v for v in vals if v[2]==h];print(len([v for v in x if v[-1]>1.01]),sorted(x,key=lambda v:-v[-1])[:5])
for o in bpy.context.scene.objects:
    if o.get('group_index',-1) in range(230,238):
        print(o['group_index'],o['source_name'],o.location[:],o.dimensions[:],o.rotation_euler[:])
import numpy as np
o=next(o for o in bpy.context.scene.objects if o.get('group_index',-1)==235)
p=np.array([v.co[:] for v in o.data.vertices]);v=p[(p[:,2]<-.002+.03)]
print('feet',v.min(0),v.max(0),v.mean(0));print(v[:16])
for s in [-1,1]:
    x=[v for v in vals if v[2]==.287 and v[1]==s and v[0]>=19 and v[0]<=129];print(sorted(x,key=lambda v:-v[-1])[:4])
