"""Render profile views of the actors already animated in the packed scene."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parents[1]/'src'))
from common import gpu
s=bpy.context.scene
A={o['actor_id']:o for o in s.objects if 'actor_id' in o}
assert len(A)==51, 'Open outputs/Takao-1930.blend first'
gpu(s)
s.cycles.samples=5
s.render.resolution_x=316;s.render.resolution_y=456
cam=s.camera.copy();cam.data=s.camera.data.copy()
s.collection.objects.link(cam)
cam.animation_data_clear();cam.data.animation_data_clear()
cam.rotation_mode="XYZ"
cam.data.lens=56;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=34
cam.data.dof.use_dof=False
s.camera=cam
for i in (69,66,71):
    for f in range(281,305,4):
        s.frame_set(f);ob=A[i];s.camera=cam
        point=ob.location.copy()+Vector([0,0,.85]);cam.location=point+Vector([-.94 if i==69 else 1.27,-3.06,.18])
        cam.rotation_euler=(point-cam.location).to_track_quat('-Z','Y').to_euler()
        s.render.filepath=str(out/f'side-{i}-{f}.png');bpy.ops.render.render(write_still=True)
