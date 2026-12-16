"""Inspect the market, Yamashita street, government office and dock workers.

From the project root, pass a fresh checks subfolder and shot 02–05 or 07 frames.
Use --add 68:263 71:340 83:475,496 to include several actors in one process.
The pedestrians and dock porter follow the camera-to-head axis. For the
crate lifter use the wharf side, in the moving frame of the head. No camera,
constraint or other change is saved back into the scene.
"""
import argparse
import hashlib
import json
from math import cos, radians, sin
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from common import gpu
from production import settings as render_settings
from film_focus import film_point


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


MARKET={66:'farmer',67:'worker',68:'sugar',69:'assistant',70:'merchant',71:'lady',72:'porter',73:'client',74:'broker',75:'rail'}
STREET={138:'teacher',140:'gentry',141:'clerk',143:'student',146:'vendor'}
ROLE={**MARKET,83:'laborer',**STREET,172:'colleague',173:'official',202:'west',235:'dockporter'}
SHOTS=((193,384,66,MARKET),(385,552,83,{83}),(553,744,141,STREET),
       (745,864,173,{172,173}),(985,1128,202,{202,235}))


def performer(f,selected=None):
    for start,end,default,actors in SHOTS:
        if start<=f<=end and (selected is None or selected in actors):
            return selected or default
    raise ValueError(f'Actor {selected} and frame {f} do not match a portrait shot')


def requests(frames,selected=None,add=()):
    """Validate every camera before creating the folder or loading Metal."""
    pairs=[(performer(f,selected),f) for f in frames]
    for group in add:
        if not re.fullmatch(r'[0-9]+:[0-9]+(?:,[0-9]+)*',group):
            raise ValueError(f'Expected actor:frame[,frame] but received {group!r}')
        actor,numbers=group.split(':')
        for f in map(int,numbers.split(',')):
            pairs.append((performer(f,int(actor)),f))
    if not pairs:
        raise ValueError('Select one or more portrait frames')
    if len(set(pairs))!=len(pairs):
        raise ValueError('Use distinct actor and frame pairs')
    return pairs


def inspect(scene,film,camera,f,selected=None):
    scene.camera=film
    scene.frame_set(f)
    actor=performer(f,selected)
    key='group_index' if actor==235 else 'actor'
    face,=[o for o in scene.objects if o.get(key)==actor]
    graph=bpy.context.evaluated_depsgraph_get()
    posed=face.evaluated_get(graph)
    if actor!=202:
        xyz=np.empty((len(posed.data.vertices),3),'f')
        posed.data.vertices.foreach_get('co',xyz.ravel())
        if actor==235:
            # The whole body and the baskets share this mesh. Follow
            # the evaluated skin alone for the camera target.
            xyz=xyz[slice(*face['porter_skin'])]
        origin=posed.matrix_world@Vector(.5*(xyz.min(0)+xyz.max(0)))
        direction=film.matrix_world.translation-origin
        camera.location=origin+direction.normalized()*{141:.858,235:1.06}.get(actor,1.39)
        camera.data.lens=74. if actor==235 else 84.
        scene.render.resolution_x,scene.render.resolution_y=800,960
    else:
        origin=posed.matrix_world@Vector((-.039,0.,.04))
        theta=radians(-82.)
        offset=Vector((.72*sin(theta),-.72*cos(theta),-.01))
        camera.location=origin+posed.matrix_world.to_3x3()@offset
        camera.data.lens=95.
        scene.render.resolution_x,scene.render.resolution_y=768,768
    camera.rotation_euler=(origin-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.camera=camera
    bpy.context.view_layer.update()
    return actor,film_point(film,origin)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--actor',type=int,choices=tuple(ROLE),default=None,
                        help='Choose one actor for every requested frame')
    parser.add_argument('folder',help='unused name in checks/')
    parser.add_argument('frames',type=int,nargs='*',help='193–864 or 985–1128')
    parser.add_argument('--add',metavar='ACTOR:FRAMES',nargs='+',action='extend',default=[],
                        help='Additional close-ups, for example 68:263 83:475,496')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    path=ROOT/'outputs/Takao-1930.blend'
    folder=ROOT/'checks'/args.folder
    if not bpy.app.background or Path(bpy.data.filepath).resolve()!=path:
        parser.error('Open this project’s packed scene in background mode')
    if not re.fullmatch('[a-zA-Z0-9_-]+',args.folder) or folder.exists() or folder.is_symlink() or folder.parent.is_symlink():
        parser.error('Choose a fresh, local directory name')
    try:
        pairs=requests(args.frames,args.actor,args.add)
    except ValueError as err:
        parser.error(str(err))
    scene=bpy.context.scene
    gpu(scene)
    scene.render.use_motion_blur=False
    scene.cycles.samples=render_settings['portrait_samples']
    camera=bpy.data.objects.new('人物特寫',bpy.data.cameras.new('人物檢查鏡頭'))
    scene.collection.objects.link(camera)
    camera.data.dof.use_dof=False
    camera.data.clip_end=1500
    film=scene.camera
    sha=digest(path)
    folder.mkdir(parents=True)
    meta=dict(scene_sha256=sha,samples=scene.cycles.samples,motion_blur=False,dof=False,views={})
    for selected,f in pairs:
        actor,focus=inspect(scene,film,camera,f,selected)
        label=ROLE[actor]+f'-{f:04d}'
        image=folder/(label+'.png')
        scene.render.filepath=str(image)
        result=bpy.ops.render.render(write_still=True)
        if 'FINISHED' not in result or not image.is_file():
            raise RuntimeError(f'Failed to render {image}')
        meta['views'][label]=dict(frame=f,actor=actor,sha256=digest(image),film_point=focus,
            size=[scene.render.resolution_x,scene.render.resolution_y],
            projection='PERSP',field_m=None,lens_mm=camera.data.lens,
            matrix_world=[list(r) for r in camera.matrix_world])
    if digest(path)!=sha:
        raise RuntimeError('Source scene changed')
    (folder/'inspection.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('Verified portrait cameras',pairs,sha,flush=True)


if __name__=='__main__':
    main()
