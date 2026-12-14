"""Verify baked actor weights. Optional frame arguments render small previews."""
from pathlib import Path
import sys
import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]/'src'))
from common import gpu

s = bpy.context.scene
actors = {o['actor_id']: o for o in s.objects if 'actor_id' in o}
assert len(actors) == 51, 'Open outputs/Takao-1930.blend first'
for frame in (1, 193, 201, 238, 265, 277, 331, 384, 400, 428, 452, 474, 492, 519, 630, 680, 720, 776, 883):
    s.frame_set(frame)
    bpy.context.view_layer.update()
    for index, ob in actors.items():
        total = sum(key.value for key in ob.data.shape_keys.key_blocks[1:])
        assert abs(total - 1.) < .001, (index, frame, total)
print('Verified shape key blends')
frames = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if frames:
    gpu(s)
    s.cycles.samples = 4
    s.render.resolution_percentage = 25
    for frame in map(int, frames):
        s.frame_set(frame)
        s.render.filepath = str(here/f'frame-{frame:04}.png')
        bpy.ops.render.render(write_still=True)
