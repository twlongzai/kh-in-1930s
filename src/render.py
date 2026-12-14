import sys,bpy,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import ROOT,gpu
s=bpy.context.scene
gpu(s)
a=sys.argv[sys.argv.index('--')+1:]
if a[0]=='preview':
    (ROOT/'previews').mkdir(exist_ok=True)
    s.render.resolution_percentage=int(a[1]);s.cycles.samples=int(a[2])
    for f in map(int,a[3:]):
        s.frame_set(f)
        s.render.filepath=str(ROOT/'previews'/f'P{f:04d}.png')
        t=time.time();bpy.ops.render.render(write_still=True)
        print(f'FRAME {f}, {time.time()-t:.2f}s',flush=True)
else:
    folder=ROOT/a[0];folder.mkdir(exist_ok=True,parents=True)
    s.render.filepath=str(folder/'####')
    s.cycles.samples=int(a[1])
    for span in a[2:]:
        lo,hi=map(int,span.split('-'))
        s.frame_start=lo;s.frame_end=hi
        assert 1<=lo<=hi<=1440
        print('Range',lo,hi,'SPP',s.cycles.samples,flush=True)
        bpy.ops.render.render(animation=True)
