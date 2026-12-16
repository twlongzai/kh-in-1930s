"""Technical stills from the saved scene, separate from its animated film camera."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector

ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/'src'))
from common import gpu
from film_focus import film_point
from port_views import PORT, view


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('name', help='new subdirectory in checks')
    ap.add_argument('views',nargs='+',choices=('blocks','roofs','east','west','feet','carry',*PORT))
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder=ROOT/'checks'/args.name
    path=ROOT/'outputs/Takao-1930.blend'
    if not bpy.app.background or Path(bpy.data.filepath).resolve()!=path:
        ap.error('Load the packed scene in its own batch')
    if (not re.fullmatch('[A-Za-z0-9_-]+',args.name) or (ROOT/'checks').is_symlink()
            or folder.exists() or folder.is_symlink() or len(set(args.views))!=len(args.views)):
        ap.error('Use a new local directory and unique views')
    def digest():
        with path.open('rb') as f:
            return hashlib.file_digest(f,'sha256').hexdigest()
    sha=digest()
    s=bpy.context.scene
    gpu(s)
    film=s.camera
    folder.mkdir(parents=True)
    cam=bpy.data.objects.new('街廓與人物核對',bpy.data.cameras.new('檢查用鏡頭'))
    s.collection.objects.link(cam)
    cam.data.dof.use_dof=False
    cam.data.clip_end=2500.
    cam.data.sensor_width=36.
    s.render.use_motion_blur=False
    meta={'scene_sha256':sha,'samples':s.cycles.samples,'motion_blur':False,'dof':False,'views':{}}
    for name in args.views:
        f=97 if name in ('blocks','roofs') or name in PORT else 1052
        s.frame_set(f)
        s.camera=cam
        cam.data.type='PERSP'
        cam.data.lens=68.
        s.render.resolution_x,s.render.resolution_y=(3840,2160) if f==97 else (1440,1080)
        if name in PORT:
            pos,target,cam.data.lens=view(name)
            s.render.resolution_x,s.render.resolution_y=1744,980
        elif name=='blocks':
            cam.data.type='ORTHO'
            cam.data.ortho_scale=398.
            pos,target=(4.,31.,322.),(4.,31.,0.)
        elif name=='roofs':
            pos,target=(77.,-90.,107.),(-10.,37.,3.)
            cam.data.lens=42.
        else:
            case=s.objects['榫板貨箱・雙耳鐵把'].matrix_world.translation
            if name in ('east','west'):
                east=name=='east'
                head=s.objects[('東向' if east else '西向')+'搬運工・頭'].matrix_world
                target=head@Vector((0,0,.045))
                pos=target+Vector((.83 if east else -.83,1.25,.155))
            elif name=='feet':
                target=Vector((case.x-.855,-60.,.18))
                pos=target+Vector((-.22,2.05,.59))
            else:
                target=Vector((case.x-.694,-60.,.998))
                pos=target+Vector((.75,1.80,.20))
        cam.location=pos
        cam.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        bpy.context.view_layer.update()
        out=folder/(name+'.png')
        s.render.filepath=str(out)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True) and out.is_file()
        with out.open('rb') as stream:
            image_hash=hashlib.file_digest(stream,'sha256').hexdigest()
        meta['views'][name]=dict(frame=f,sha256=image_hash,film_point=film_point(film,target),size=[s.render.resolution_x,s.render.resolution_y],
            projection=cam.data.type,field_m=cam.data.ortho_scale if cam.data.type=='ORTHO' else None,
            lens_mm=cam.data.lens if cam.data.type=='PERSP' else None,matrix_world=[list(r) for r in cam.matrix_world])
    if digest()!=sha:
        raise RuntimeError('Source scene changed')
    (folder/'inspection.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('Verified detail views',args.views,sha)

if __name__=='__main__':
    main()
