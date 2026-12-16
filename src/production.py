"""Render disjoint frame intervals. Resume skips only closed, full-sized 4K PNG files."""
from pathlib import Path
import fcntl
import subprocess,sys,os,struct,time,json,hashlib,concurrent.futures as futures,itertools,datetime
root=Path(__file__).resolve().parents[1]
settings=json.loads((root/'src/render_settings.json').read_text())
SAMPLES=settings['samples']
frames=root/'frames';logs=root/'logs'
scene=root/'outputs/Takao-1930.blend'
binary=str(root/'src/queued_blender.py')
def complete(i):
    p=frames/f'{i:04d}.png'
    if not p.is_file() or p.stat().st_size<200000:return False
    with p.open('rb') as f:
        if f.read(8)!=b'\x89PNG\r\n\x1a\n':return False
        f.seek(16)
        if struct.unpack('>II',f.read(8))!=(3840,2160):return False
        f.seek(-8,2)
        return f.read(8)==b'IEND\xaeB`\x82'
def missing():return [i for i in range(1,1441) if not complete(i)]

def source_stamp():
    """Detect changes within a live batch. External resumes still need --check-resume."""
    files = (scene, root/'src/render.py', root/'src/common.py', root/'src/render_settings.json',
             root/'src/production.py', logs/'production.json')
    return json.dumps([(st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
                       for st in (path.stat() for path in files)])


def work(worker,frame_ids):
    spans=[]
    for _,group in itertools.groupby(enumerate(frame_ids),key=lambda kv:kv[1]-kv[0]):
        dates=[f for j,f in group];spans.append(f'{dates[0]}-{dates[-1]}')
    if not spans:return 0
    cmd=[binary,'-b','--factory-startup','--disable-autoexec',str(scene),'--python-exit-code','1','-P',str(root/'src/render.py'),'--','frames',str(samples),*spans]
    # A waiting worker has no Metal run. Open its evidence log only at launch.
    result=subprocess.run(cmd,cwd=root,env={**os.environ,'TAKAO_CYCLES_WORKER':str(worker),
                                            'TAKAO_SOURCE_STAMP':original})
    return result.returncode
if __name__=='__main__':
    workers=int(sys.argv[1]) if len(sys.argv)>1 else 1
    if not 1 <= workers <= 3:
        raise SystemExit("Production workers must be 1, 2 or 3")
    configured=os.environ.get('BLENDER')
    if configured:
        if Path(configured).resolve().name == 'queued_blender.py':
            binary=configured
        else:
            os.environ.setdefault('TAKAO_BLENDER_BIN', configured)
    limit=int(os.environ.get('TAKAO_PRODUCTION_LIMIT', workers))
    if not 1 <= limit <= 3:
        raise SystemExit("TAKAO_PRODUCTION_LIMIT must be 1, 2 or 3")
    workers=min(workers,limit)
    os.environ['TAKAO_PRODUCTION_LIMIT']=str(workers)
    samples=int(sys.argv[2]) if len(sys.argv)>2 else SAMPLES
    if samples != SAMPLES:
        raise SystemExit(f'Use {SAMPLES} samples per pixel')
    start=time.monotonic();frames.mkdir(exist_ok=True);logs.mkdir(exist_ok=True)
    # Hold across discovery, all waits, and retries. Another controller must
    # never queue a stale copy of this batch's missing-frame list.
    controller = (logs/'production.lock').open('a')
    try:
        fcntl.flock(controller, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("A production controller already owns this batch")
    index=logs/'production.json'
    with scene.open('rb') as stream:
        digest=hashlib.file_digest(stream,'sha256').hexdigest()
    manifest={'scene':scene.name,'sha256':digest,'samples':samples,'resolution':[3840,2160],'fps':24,'frame_count':1440}
    pending=missing()
    if len(pending)<1440:
        # Repacking a project may add source metadata. Never drop the source
        # record or accept a different Blender file when resuming a render.
        previous=json.loads(index.read_text())
        if any(previous.get(k)!=v for k,v in manifest.items()):
            raise ValueError('Existing frames belong to a different scene or sample count')
    else:
        index.write_text(json.dumps(manifest,indent=2)+'\n')
    original = source_stamp()
    print(datetime.datetime.now(),len(pending),'pending',flush=True)
    for attempt in range(2):
        if not pending:break
        batches=[[] for j in range(workers)]
        for j in range(0,len(pending),48):
            batches[(j//48)%workers].extend(pending[j:j+48])
        with futures.ThreadPoolExecutor(workers) as pool:
            todo=[pool.submit(work,j+1,items) for j,items in enumerate(batches)]
            while True:
                done,fresh=futures.wait(todo,timeout=30)
                print(datetime.datetime.now().isoformat(timespec='seconds'),1440-len(missing()),'elapsed',int(time.monotonic()-start),flush=True)
                if not fresh:break
            codes = [job.result() for job in todo]
            print('Processes:',codes,flush=True)
        if os.EX_TEMPFAIL in codes or original != source_stamp():
            raise SystemExit("Queue stopped. Check the logs and batch sources before resuming.")
        pending=missing()
    assert not pending,pending
    print('COMPLETE 1440 x 3840 x 2160',flush=True)
