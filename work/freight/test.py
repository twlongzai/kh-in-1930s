"""Preview the packed cargo shot without modifying its camera or actors."""
import bpy
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]/'src'))
from common import gpu

s = bpy.context.scene
assert '碼頭鐵道・抬運' in bpy.data.collections, 'Open outputs/Takao-1930.blend first'
gpu(s)
s.cycles.samples = 5
s.render.resolution_percentage = 25
for frame in (985, 1007, 1024, 1053, 1085, 1112, 1128):
    s.frame_set(frame)
    print('key', frame, bpy.data.objects['東向搬運工'].data.shape_keys.eval_time, flush=True)
    s.render.filepath = str(here/f'f{frame}.png')
    bpy.ops.render.render(write_still=True)
