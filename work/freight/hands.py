"""Render a small CPU crop around the grip using the packed scene's tracked camera."""
import bpy
from pathlib import Path

here = Path(__file__).resolve().parent
s = bpy.context.scene
assert '碼頭鐵道・抬運' in bpy.data.collections, 'Open outputs/Takao-1930.blend first'
s.render.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.samples = 3
s.cycles.max_bounces = 2
s.render.resolution_percentage = 100
s.render.use_persistent_data = True
s.render.use_border = s.render.use_crop_to_border = True
s.render.border_min_x, s.render.border_max_x = .554, .701
s.render.border_min_y, s.render.border_max_y = .30, .48
s.render.image_settings.file_format = 'PNG'
for frame in (1085, 1053):
    s.frame_set(frame)
    print('key', frame, bpy.data.objects['東向搬運工'].data.shape_keys.eval_time, flush=True)
    s.render.filepath = str(here/f'hand{frame}.png')
    bpy.ops.render.render(write_still=True)
