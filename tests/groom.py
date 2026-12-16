"""Check the baked, renderable hair on the posed skull, independent of armature names."""
from pathlib import Path
import bpy
import numpy as np

root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
s=bpy.context.scene
objects=[o for o in s.objects if o.get('scalp_binding')]
assert len(objects)==81
assert {o.parent for o in objects}=={o for o in s.objects if o.get('base','').startswith('MakeHuman')}
for o in objects:
    assert o.type=='CURVES' and not o.hide_render and o.parent_type=='VERTEX_3'
    c=o.data
    assert len(c.curves)==o['root_count'] and len(c.points)==8*len(c.curves)
    r=np.empty(len(c.points),'f')
    c.attributes['radius'].data.foreach_get('value',r)
    assert np.all(np.isfinite(r)) and r.min()>0 and r.max()<.00018
    assert np.all(np.diff(r.reshape(-1,8),axis=1)<0)
    assert len(c.materials)==1 and any(n.type=='BSDF_HAIR_PRINCIPLED' for n in c.materials[0].node_tree.nodes)
samples=0
worst=(0.,None,None)
for f in sorted(set(range(1,1441,17))|set(range(985,1129))|{97,274,435,627,804,922,1205,1377,1440}):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    for o in objects:
        face=o.parent
        if 985<=f<=1128 and not face.parent.get('freight_head'):continue
        posed=face.evaluated_get(dg)
        for i in o.parent_vertices:
            err=(o.matrix_world@face.data.vertices[i].co-posed.matrix_world@posed.data.vertices[i].co).length
            if err>worst[0]:worst=err,o.name,f
            samples+=1
print('Hair roots',sum(o['root_count'] for o in objects),'landmarks',samples,'max error (m)',worst)
assert worst[0]<.00075,worst
print('PASS hair geometry, taper, shading, scalp attachment and 144 quay frames')
