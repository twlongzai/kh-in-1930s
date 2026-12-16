"""Reopen with auto-execution disabled, verify samples against the authored actions."""
from pathlib import Path
import math,sys,bpy,numpy as np
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
import freight
s=bpy.context.scene
def curves(block):
    a=block.animation_data
    return a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
a=[o for o in s.objects if o.get('base','').startswith('MakeHuman')]
assert len(a)==81
for face in a:
    if not face.parent.get('freight_head'):
        assert face.data.shape_keys.animation_data.action==face.parent.data.shape_keys.animation_data.action
        assert face.data.shape_keys.animation_data.action_slot==face.parent.data.shape_keys.animation_data.action_slot
assert len([i for i in bpy.data.images if i.packed_file])==54
assert not [i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]
assert '考證修訂' in s.get('edition','') and '3D 推想復原' in s['edition']
fibres=[o for o in s.objects if o.get('scalp_binding')]
assert len(fibres)==81 and {o.parent for o in fibres}==set(a)
reflected=[o for o in s.objects if o.name.startswith('店面反光・')]
assert len(reflected)==2 and all(o.type=='LIGHT' and o.data.type=='AREA' for o in reflected)
edge_groups={'郊外・低屋':1,'郊外・果林':1,'近郊行道樹':15}
for label,number in edge_groups.items():
    blocks=[o for o in s.objects if o.get('source_name')==label]
    assert len(blocks)==number and all(o.type=='MESH' and len(o.data.polygons)>100 for o in blocks),label
assert len(s.objects)==814+28+len(fibres)+len(reflected)+sum(edge_groups.values()),len(s.objects)
assert '港區與市街考證修訂' in s['edition']
assert len(s.objects['岸壁・錯縫與潮痕'].data.polygons)>12000
assert s.objects['貨輪・繫泊舷側']['vessel_detail']
assert len(s.objects['米糖麻袋與豆餅・候運'].data.polygons)>20000
for im in bpy.data.images:
    if im.source!='FILE':continue
    assert im.filepath.startswith('//') and im.packed_files[0].filepath==im.filepath,im.name
    path=Path(bpy.path.abspath(im.filepath)).resolve()
    assert path.is_relative_to(root) and path.read_bytes()==im.packed_file.data,(im.name,im.filepath)
print('All 54 packed images match their project-relative source files.')
assert not [m for m in bpy.data.libraries]
assert s.render.engine=='CYCLES' and s.cycles.device=='GPU'
assert (s.frame_start,s.frame_end,s.render.fps,s.render.resolution_x,s.render.resolution_y)==(1,1440,24,3840,2160)
print('Blender',bpy.app.version_string, 'Packed images 54. Animated face bindings',len(a))
assert s.render.use_motion_blur and abs(s.render.motion_blur_shutter-.20)<1e-6
for f,target in [(244,2.96),(274,9.63),(307,5.07),(515,5.57),(627,8.03),(646,5.43)]:
    s.frame_set(f)
    dof=s.camera.data.dof
    assert dof.use_dof and abs(dof.aperture_fstop-4.5)<.01 and abs(dof.focus_distance-target)<.01
s.frame_set(1)
c=s.camera;rows=np.loadtxt(root/'logs/camera.txt')
print('Camera curves',[(fc.data_path,len(fc.keyframe_points),fc.keyframe_points[5].interpolation) for fc in curves(c)])
def position(obj):
    return sorted([fc for fc in curves(obj) if fc.data_path=='location'],key=lambda fc:fc.array_index)
def pos(fs,f):return np.array([fc.evaluate(f) for fc in fs])
cc=position(c)
travel=np.array([pos(cc,f) for f in range(1,1441)])
err=np.max(np.abs(travel-rows[:,:3]))
assert err<.00015,err
worst=max(np.linalg.norm(pos(cc,f)-pos(cc,f+.16*h)) for cut in (192,384,552,744,864,984,1128,1272) for f,h in ((cut,1),(cut+1,-1)))
print('Camera maximum position error',err,'motion across cuts',worst)
assert worst<.005,worst
crate=position(bpy.data.objects['榫板貨箱・雙耳鐵把'])
errors=[np.max(np.abs(pos(crate,i+985)-np.array(freight.cargo(i)))) for i in range(144)]
assert max(errors)<1e-5
print('Quay: 144 samples, maximum crate error',max(errors),'m. Net travel',round(pos(crate,1128)[0]-pos(crate,985)[0],3))
for f in (270,323,471,650,1030,1101):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    for face in a:
        if not face.parent.get('freight_head'):
            src=face.parent.evaluated_get(dg).data.shape_keys.key_blocks
            dst=face.evaluated_get(dg).data.shape_keys.key_blocks
            assert len(src)==len(dst)
            assert all(abs(x.value-y.value)<1e-5 for x,y in zip(src,dst))
print('PASS')
