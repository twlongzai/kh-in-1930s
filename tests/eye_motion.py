"""Read-only inspection of the faces in the packed animation.

blender -b --factory-startup --disable-autoexec outputs/Takao-1930.blend \
    --python-exit-code 1 -P tests/eye_motion.py

Each eye is sampled from local -Y, independently of camera, lighting and
lash shadows. The probes test occlusion and continuity, not photorealism.
"""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

FRAMES = range(985, 1129)
BLINKS = {201: [1000, 1076], 202: [1033, 1105]}
EXPRESSIONS = {'Blink', 'Check the landing', 'Gather the brow and cheek',
               'Press lips', 'Watch the grips', 'Exhale on set-down', 'Under load'}
SKIN, SCLERA, IRIS, PUPIL, MISS = range(5)
SAMPLES = [[(side * x, -.129, z)
            for x in np.arange(.018, .044, .0016)
            for z in np.arange(.098, .111, .0008)]
           for side in (-1, 1)]


def array(data, field, width=1, dtype='f'):
    a = np.empty((len(data), width), dtype=dtype)
    data.foreach_get(field, a.ravel())
    assert np.isfinite(a).all(), field
    return a.ravel() if width == 1 else a


def check_street(faces):
    assert len(faces) == 79
    gains = []
    for face in faces:
        mesh = face.data
        color = array(mesh.attributes['StreetPigment'].data, 'vector', 3)
        assert .4 < color.min() and color.max() < 1.3, face.name
        gains.append(color.mean(0))
        body = face.parent.data.shape_keys
        keys = mesh.shape_keys
        assert keys.key_blocks.keys() == body.key_blocks.keys(), face.name
        assert keys.animation_data.action == body.animation_data.action, face.name
        assert keys.animation_data.action_slot == body.animation_data.action_slot, face.name
    print(len(faces), 'linked street and dock portraits, pigment range',
          np.min(gains, axis=0), np.max(gains, axis=0))


def motion(mesh, indices, rest):
    # Sample the packed action directly to avoid evaluating the entire city
    # for every frame. This assumes a single relative-key action, no drivers.
    keys = mesh.shape_keys
    anim = keys.animation_data
    assert keys.use_relative and not anim.drivers and not anim.nla_tracks
    layer, = anim.action.layers
    strip, = layer.strips
    curves = {fc.data_path: fc for fc in strip.channelbag(anim.action_slot).fcurves}
    shapes = list(keys.key_blocks)[1:]
    assert EXPRESSIONS == {key.name for key in shapes}
    weights, offsets = {}, []
    for key in shapes:
        assert key.relative_key == keys.reference_key and not key.mute and not key.vertex_group
        curve = curves[key.path_from_id('value')]
        assert not curve.mute and (not curve.group or not curve.group.mute)
        weights[key.name] = np.array([curve.evaluate(frame) for frame in FRAMES])
        assert np.ptp(weights[key.name]) > .1, key.name
        offsets.append(array(key.data, 'co', 3)[indices] - rest)
    poses = rest + np.einsum('kf,knx->fnx', list(weights.values()), offsets)
    assert np.isfinite(poses).all()
    return poses, weights['Blink']


def check_worker(face):
    mesh = face.data
    actor = face['actor']
    mask = array(mesh.attributes['PhotoMask'].data, 'value')
    uv = array(mesh.uv_layers['PhotoFace'].uv, 'vector', 2)
    corners = array(mesh.loops, 'vertex_index', dtype='i')
    vertices = array(mesh.vertices, 'co', 3)
    tris = array(mesh.loop_triangles, 'vertices', 3, 'i')
    slots = array(mesh.loop_triangles, 'material_index', dtype='i')
    # Mask out real eyeballs, lashes, brows and scalp. The portrait
    # reference is registered to the skin around the moving apertures.
    assert not mask[tris[slots != SKIN]].any(), face.name
    px = uv[mask[corners] > .25].copy()
    px[:, 1] = 1 - px[:, 1]
    px *= [1122., 1402.]
    assert (px.min(0) > [490, 240]).all() and (px.max(0) < [635, 435]).all(), face.name
    print(face.name, 'skin sample bounds in portrait.png (top left origin)',
          px.min(0).round(2), px.max(0).round(2))

    # Keep a margin around the probe grid for the entire blink excursion.
    x, y, z = vertices[tris].mean(1).T
    keep = ((abs(x) > .01) & (abs(x) < .06) & (z > .080) &
            (z < .124) & (y < -.063) & (slots <= PUPIL))
    indices, inverse = np.unique(tris[keep], return_inverse=True)
    clipped = inverse.reshape(-1, 3).tolist()
    codes = slots[keep]
    poses, blink = motion(mesh, indices, vertices[indices])
    counts = np.zeros((len(FRAMES), 2, 5), dtype=int)
    for i, pose in enumerate(poses):
        tree = BVHTree.FromPolygons(pose.tolist(), clipped, all_triangles=True)
        for side, grid in enumerate(SAMPLES):
            for origin in grid:
                hit = tree.ray_cast(origin, (0, 1, 0))[2]
                counts[i, side, MISS if hit is None else codes[hit]] += 1

    closed = blink > .99
    opened = blink < .1
    shut_frames = np.arange(FRAMES.start, FRAMES.stop)[closed].tolist()
    assert shut_frames == BLINKS[actor], (face.name, shut_frames)
    assert not counts[:, :, MISS].any(), (face.name, 'surface gap')
    assert not counts[closed, :, SCLERA:PUPIL+1].any(), (face.name, 'incomplete blink')
    white = counts[opened, :, SCLERA]
    iris = counts[opened, :, IRIS:PUPIL+1].sum(-1)
    assert white.min() > 0 and iris.min() > 0, (face.name, 'obstructed eye')
    print('Fully shut at', shut_frames, 'open-eye minima per side',
          'sclera', white.min(0), 'iris including pupil', iris.min(0),
          'missed rays', counts[:, :, MISS].sum())


scene = bpy.context.scene
check_street([o for o in scene.objects if o.get('print_binding') == 'face'])
workers = [o for o in scene.objects if o.get('print_binding') == 'landmarks']
assert sorted(o['actor'] for o in workers) == sorted(BLINKS)
for worker in workers:
    check_worker(worker)
print('PASS', len(FRAMES), 'frames,', len(workers) * len(FRAMES) * sum(map(len, SAMPLES)),
      'eye probes in head space')
