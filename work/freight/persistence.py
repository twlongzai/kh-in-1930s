"""Test the cargo animation across a transient library round trip in background mode."""
from pathlib import Path
import tempfile
import bpy

assert bpy.app.background, 'This test resets the Blender scene. Run with -b.'
scene = bpy.context.scene
group = bpy.data.collections.get('碼頭鐵道・抬運')
assert group is not None, 'Open outputs/Takao-1930.blend first'
porter = next(o for o in scene.objects if o.get('group_index', -1) == 235)
if porter.name not in group.objects:
    group.objects.link(porter)


def sample(scene, frame):
    scene.frame_set(frame)
    helper = next(o for o in scene.objects if o.get('group_index', -1) == 235)
    crate = scene.objects['榫板貨箱・雙耳鐵把']
    return (tuple(crate.location), helper.data.shape_keys.eval_time,
            scene.objects['東向搬運工'].data.shape_keys.eval_time)


frames = (985, 1007, 1047, 1062, 1096, 1112, 1128)
expected = {f: sample(scene, f) for f in frames}
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory)/'subset.blend'
    bpy.data.libraries.write(str(path), {group}, fake_user=True, compress=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.collections = src.collections
    scene = bpy.context.scene
    scene.collection.children.link(dst.collections[0])
    for frame in frames:
        actual = sample(scene, frame)
        assert actual == expected[frame], (frame, actual, expected[frame])
        print(frame, actual)
print('Cargo animation persisted.')
