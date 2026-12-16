"""Trace the packed photo sources through the actual animation materials."""
import bpy, hashlib, numpy as np
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene
lib=root/'assets/transfer'
orig={n:hashlib.sha256((lib/(n+'.png')).read_bytes()).digest() for n in ('portrait','grip','step','pair')}
assert len(set(orig.values()))==4

def read(group,name,size=1):
    a=np.empty((len(group),size),'f')
    group.foreach_get(name,a.ravel())
    assert np.isfinite(a).all()
    return a

def upstream(socket):
    seen=set()
    stack=[link.from_node for link in socket.links]
    while stack:
        node=stack.pop()
        if node in seen:continue
        seen.add(node)
        stack.extend(link.from_node for field in node.inputs for link in field.links)
    return seen

first=set()
counts=Counter()
targets={'east','west','band','porter','town','face','landmarks'}
for actor in s.objects:
    if actor.type!='MESH':continue
    kind=actor.get('print_binding')
    should=actor.get('base','').startswith('MakeHuman') or actor.get('source_name','').startswith('人物・')
    if should:assert kind,actor.name
    if not kind:continue
    assert kind in targets
    counts[kind]+=1
    if kind in ('town','porter','east','west'):
        joint=actor.data.attributes['FingerFold']
        assert joint.domain=='POINT' and joint.data_type=='FLOAT_VECTOR'
        rest=actor.data.attributes['FingerRest']
        assert rest.domain=='POINT' and rest.data_type=='FLOAT_VECTOR'
        positions=read(rest.data,'vector',3)
        assert len(positions)==len(actor.data.vertices) and np.ptp(positions,axis=0).min()>.02
        field=read(joint.data,'vector',3)
        assert len(field)==len(actor.data.vertices)
        assert (field[:,1]>.4).sum()>55 and (field[:,2]>.43).sum()>12
        skin=[slot.material for slot in actor.material_slots if 'FingerFold' in
              [getattr(n,'attribute_name','') for n in slot.material.node_tree.nodes]]
        assert skin,actor.name
        for mat in skin:
            shader=mat.node_tree.nodes['Principled BSDF']
            for pin in ('Base Color','Normal','Roughness'):
                names={getattr(n,'attribute_name','') for n in upstream(shader.inputs[pin])}
                assert {'FingerFold','FingerRest'}<=names,(actor.name,pin)
    printed=[slot.material for slot in actor.material_slots if slot.material.get('paint_source')]
    assert printed
    m=actor.data
    if kind=='landmarks':
        layer=m.uv_layers['PhotoFace']
        assert m.uv_layers.active.name=='Face atlas' and m.uv_layers['Face atlas'].active_render
        uv=read(layer.uv,'vector',2)
        weight=read(m.attributes['PhotoMask'].data,'value')
        assert weight.min()==0 and .55<weight.max()<1.001 and (weight>.25).sum()>4800
        assert 0<=uv.min() and uv.max()<=1
        assert m.shape_keys and len(m.shape_keys.key_blocks)>=8
        keys=m.shape_keys.key_blocks
        for label in ('Blink','Check the landing'):
            assert np.max(np.abs(read(keys[label].data,'co',3)-read(keys[0].data,'co',3)))>.0001
        print(actor.name, int((weight>.25).sum()),'landmarks above 0.25',len(keys),'keys')
    else:
        uv=read(m.attributes['PrintUV'].data,'vector',3)
        amount=read(m.attributes['PrintAmount'].data,'value')
        assert len(uv)==len(m.loops)==len(amount)
        assert uv.min()>=0 and uv.max()<=1 and amount.max()>0.
        assert np.count_nonzero(amount)==actor['bound_corners']
        if kind in ('east','west'):
            assert len(m.shape_keys.key_blocks)==144 and np.ptp(uv,axis=0)[:2].min()>.2
            low=read(m.attributes['LowerPrint'].data,'value')
            assert (low==1.).sum()>12000
    for mat in printed:
        shader=mat.node_tree.nodes.get('Principled BSDF')
        for pin in ('Base Color','Normal'):
            found=set()
            nodes=upstream(shader.inputs[pin])
            assert any(n.type in ('ATTRIBUTE','UVMAP') for n in nodes)
            assert not any(n.type=='TEX_COORD' and n.outputs['Camera'].is_linked for n in nodes)
            for n in nodes:
                if n.type!='TEX_IMAGE':continue
                img=n.image
                stem=Path(img.filepath).stem
                if stem not in orig:continue
                if img not in first:
                    assert img.packed_file and hashlib.sha256(img.packed_file.data).digest()==orig[stem]
                    first.add(img)
                found.add(stem)
            assert found==set(mat['paint_source'].split(' + ')),(actor.name,mat.name,pin,found)
assert counts==dict(town=79,porter=1,face=79,east=1,west=1,band=1,landmarks=2),counts
assert len(first)==4
assert all(o.type!='EMPTY' or o.empty_display_type!='IMAGE' for o in s.objects)
print('PASS',counts,'four embedded source images connected to local coordinates, albedo and relief')
