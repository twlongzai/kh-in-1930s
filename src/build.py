"""Build the complete animated project without an input Blender file."""
import argparse, os
import bpy,sys,math,numpy as np
from mathutils import Vector
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import ROOT
import blend
import performers,portraits,facades,freight,streets,finish_quay

def animate(s):
    s.frame_set(1)
    assert not any('chin' in o for o in s.objects)
    performers.apply(s)
    freight.apply(s)
    portraits.apply(s)
    facades.apply(s)
    streets.apply(s)
    finish_quay.apply(s)
    import vessel, lifters, quay
    vessel.apply(s)
    lifters.apply(s)
    quay.apply(s)
    import transfer
    transfer.apply(s)
    # Soft daylight reflected by the loading apron, positioned on shore.
    lamp=s.objects['岸邊反射・碼頭']
    lamp.data.energy=639.
    lamp.data.color=(1.,.963,.915)
    lamp.data.size=5.4
    cam=s.camera;data=cam.data
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    rows=np.loadtxt(ROOT/'work/camera.txt')
    assert rows.shape==(1440,7)
    starts={1,193,385,553,745,865,985,1129,1273}
    ends={192,384,552,744,864,984,1128,1272,1440}
    cam.animation_data_clear();data.animation_data_clear()
    data.dof.use_dof=True;data.dof.aperture_fstop=7.1;data.dof.aperture_blades=8
    focus=[95.,9.,4.8,11.,23.,22.,4.43,31.,52.]
    # Focus pulls follow successive pedestrians. Interpolate lens power.
    pulls={1:[(206,4.3),(223,3.79),(240,3.13),(244,2.96),(274,9.63),(298,6.31),(307,5.07),(317,3.7),(339,6.38),(360,4.75),(380,7.4)],
           2:[(435,13.7),(477,9.34),(515,5.57),(539,6.0)],
           3:[(595,12.29),(627,8.03),(646,5.43),(652,4.60),(683,9.7),(702,8.68),(744,7.16)],
           4:[(750,18.35),(804,16.67)],5:[(868,22.04),(922,19.73)]}
    prev=None;shot=-1
    for f,row in enumerate(rows,1):
        p=Vector(row[:3]);q=(Vector(row[3:6])-p).to_track_quat('-Z','Y')
        if prev and prev.dot(q)<0:q.negate()
        prev=q
        cam.location=p;cam.rotation_quaternion=q;data.lens=18/math.tan(math.radians(row[6])*.5)
        if f in starts:shot+=1
        # Freeze the shutter overscan interval on both sides of each editorial cut.
        for frame in ([f-.26,f] if f in starts else [f,f+.26] if f in ends else [f]):
            cam.keyframe_insert('location',frame=frame)
            cam.keyframe_insert('rotation_quaternion',frame=frame)
            data.keyframe_insert('lens',frame=frame)
            if f in starts or f in ends:
                data.dof.aperture_fstop=4.5 if shot in pulls or shot==6 else 7.1
                data.dof.keyframe_insert('aperture_fstop',frame=frame)
            if shot in pulls:
                times,distances=zip(*pulls[shot])
                distance=1/np.interp(f,times,1/np.array(distances))
            else:
                distance=(Vector(row[3:6])-p).length if shot==6 else focus[shot]
            data.dof.focus_distance=distance
            data.dof.keyframe_insert('focus_distance',frame=frame)
    for block in (cam,data):
        an=block.animation_data
        for fc in an.action.layers[0].strips[0].channelbag(an.action_slot).fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.update()
    s.frame_set(1)
    s.render.filepath='//../frames/####'
    s['edition']='港區與市街考證修訂 • 約 1930 年高雄街景・3D 推想復原 • Cycles Metal'
    s['motion']='24 fps, 1440 time samples. No external cache or driver.'

def save(s,out):
    out=out.resolve()
    out.parent.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    images=[i for i in bpy.data.images if i.source=='FILE' and i.users]
    assert len(images)==54 and all(i.packed_file for i in images)
    for im in images:
        disk=Path(bpy.path.abspath(im.filepath))
        assert disk.is_file() and im.packed_file.data==disk.read_bytes(),im.name
        relative='//'+os.path.relpath(disk,out.parent)
        im.filepath_raw=relative
        im.packed_files[0].filepath=relative
    s.render.filepath='//'+os.path.relpath(ROOT/'frames',out.parent)+'/####'
    print(len(s.objects),'objects',len(images),'packed bitmaps',flush=True)
    result=bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)
    assert 'FINISHED' in result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'outputs/Takao-1930.blend')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    scene=blend.base_scene()
    animate(scene)
    save(scene,args.out)

if __name__=='__main__':main()
