"""Inspect the existing facade details and preview the given frame numbers."""
import bpy
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]/'src'))
from common import gpu

s = bpy.context.scene
details = [ob for ob in s.objects if ob.type == 'MESH' and ob.name.startswith('附屬・')]
assert details, 'Open outputs/Takao-1930.blend first'
print('Detail meshes', len(details), 'Triangles', sum(len(ob.data.loop_triangles) for ob in details))
frames = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if frames:
    gpu(s)
    s.render.resolution_percentage = 32
    s.cycles.samples = 6
    for f in map(int, frames):
        s.frame_set(f)
        s.render.filepath = str(here/f'{f}.png')
        bpy.ops.render.render(write_still=True)
