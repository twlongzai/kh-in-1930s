"""Render isolated close views from the packed production scene."""
import sys,bpy,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
import portraits
from common import gpu
s=bpy.context.scene
gpu(s)
a={int(o['actor_id']):o for o in s.objects if 'actor_id' in o}
(root/'previews').mkdir(exist_ok=True)
s.render.use_motion_blur=False
s.camera.data.dof.use_dof=False
s.cycles.samples=16
s.render.resolution_x=684;s.render.resolution_y=800
for i,n in enumerate((64,68,72)):
    o=a[n];s.frame_set(252)
    obj=next(ob for ob in o.children if ob.get('actor')==n)
    m=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    p=portraits.coords(m.vertices)
    origin=obj.matrix_world@Vector(p.mean(0))
    t=o['heading']+o.rotation_euler.z+.31
    c=s.camera;c.animation_data_clear();c.data.animation_data_clear()
    c.location=origin+Vector((.7*math.sin(t),-.7*math.cos(t),.032))
    c.rotation_quaternion=(origin-c.location).to_track_quat('-Z','Y')
    c.data.lens=80
    s.render.filepath=str(root/f'previews/head{n}.png')
    bpy.ops.render.render(write_still=True)
