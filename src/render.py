import os,sys,bpy,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import ROOT,gpu


def allow_frame(gate):
    """Never interrupt a write. A controlled yield ends this process cleanly."""
    while True:
        if not gate.is_dir() or os.getppid() == 1:
            raise RuntimeError("Lost Blender queue launcher")
        if (gate / "retire").exists():
            (gate / "yielded").touch()
            return False
        if not (gate / "pause").exists():
            return True
        time.sleep(0.5)


def production_frames(scene, spans, gate):
    for span in spans:
        lo, hi = map(int, span.split("-"))
        assert 1 <= lo <= hi <= 1440
        for frame in range(lo, hi + 1):
            if not allow_frame(gate):
                return
            # Keep the animation writer, metadata, frame numbering and persistent scene.
            scene.frame_end = frame
            scene.frame_start = frame
            if 'FINISHED' not in bpy.ops.render.render(animation=True):
                raise RuntimeError(f"Render did not finish frame {frame}")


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
    if a[0] == 'frames':
        production_frames(s, a[2:], Path(os.environ['TAKAO_FRAME_GATE']))
    else:
        for span in a[2:]:
            lo,hi=map(int,span.split('-'))
            s.frame_start=lo;s.frame_end=hi
            assert 1<=lo<=hi<=1440
            print('Range',lo,hi,'SPP',s.cycles.samples,flush=True)
            bpy.ops.render.render(animation=True)
