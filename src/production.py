"""Render disjoint frame intervals. Resume skips only closed, full-sized 4K PNG files."""
from pathlib import Path
import subprocess,sys,os,struct,time,json,hashlib,concurrent.futures as futures,itertools,datetime
root=Path(__file__).resolve().parents[1]
frames=root/'frames';logs=root/'logs'
scene=root/'outputs/Takao-1930.blend'
binary=os.environ.get('BLENDER','/Applications/Blender.app/Contents/MacOS/Blender')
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
def work(worker,frame_ids):
    spans=[]
    for _,group in itertools.groupby(enumerate(frame_ids),key=lambda kv:kv[1]-kv[0]):
        dates=[f for j,f in group];spans.append(f'{dates[0]}-{dates[-1]}')
    if not spans:return 0
    cmd=[binary,'-b','--factory-startup','--disable-autoexec',str(scene),'--python-exit-code','1','-P',str(root/'src/render.py'),'--','frames',str(samples),*spans]
    with (logs/f'cycles-{worker}.log').open('a') as out:
        print(datetime.datetime.now().isoformat(),' '.join(cmd),file=out,flush=True)
        result=subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT)
    return result.returncode
if __name__=='__main__':
    workers=int(sys.argv[1]) if len(sys.argv)>1 else 3
    samples=int(sys.argv[2]) if len(sys.argv)>2 else 16
    start=time.monotonic();frames.mkdir(exist_ok=True);logs.mkdir(exist_ok=True)
    index=logs/'production.json'
    digest=hashlib.sha256(scene.read_bytes()).hexdigest()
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
            print('Processes:',[job.result() for job in todo],flush=True)
        pending=missing()
    assert not pending,pending
    print('COMPLETE 1440 x 3840 x 2160',flush=True)
