"""Check each PNG's original Cycles metadata, then decode every movie frame independently."""
from pathlib import Path
import numpy as np, subprocess as sp,json,hashlib,sys,csv
from PIL import Image
from collections import Counter
root=Path(__file__).resolve().parents[1];logs=root/'logs'
sys.path.insert(0,str(root/'src'))
from production import complete,SAMPLES
original=json.loads((logs/'production.json').read_text())
blend=root/'outputs'/original['scene']
assert hashlib.sha256(blend.read_bytes()).hexdigest()==original['sha256']
assert original['samples']==SAMPLES
hardware=set()
for log in logs.glob('cycles-*.log'):
    records=log.read_text().splitlines()
    assert any(line.startswith('DEVICE ') and ' METAL True' in line for line in records)
    assert not any(line.startswith('DEVICE ') and ' CPU True' in line for line in records)
    hardware.update(line for line in records if line.startswith('DEVICE '))
print('Devices',sorted(hardware))
p=[]
for n in range(1,1441):
    if '--partial' in sys.argv and not complete(n):continue
    assert complete(n),n
    path=root/'frames'/f'{n:04d}.png'
    with Image.open(path) as im:
        data=im.info
        assert im.size==(3840,2160) and im.mode=='RGB'
        assert 'srgb' in data and abs(data['gamma']-.45455)<.0002
        assert int(data['Frame'])==n,(n,data['Frame'])
        assert Path(data['File']).name in {original['scene'],original.get('render_source',original)['scene']}
        assert int(data['cycles.ViewLayer.samples'])==SAMPLES
        p.append([n,im.width,im.height,data['cycles.ViewLayer.samples'],data['Date'],data['RenderTime'],data['cycles.ViewLayer.render_time'],data['cycles.ViewLayer.synchronization_time']])
print('Cycles PNG metadata verified',len(p),f'at {SAMPLES} spp 3840x2160')
if '--partial' in sys.argv:sys.exit(0)
assert len(p)==1440
with open(logs/'frame-data.csv','w') as fp:
    w=csv.writer(fp)
    w.writerow(['frame','width','height','samples','time','total','cycles_render','cycles_sync'])
    w.writerows(p)
movie=root/'outputs/Takao-1930-4K.mp4'
def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams','-show_format','-show_chapters',str(path)]))
info=probe(movie)
(logs/'ffprobe.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
s=info['streams'][0]
assert not any(x['codec_type']=='audio' for x in info['streams'])
assert (s['codec_name'],s['codec_tag_string'],s['width'],s['height'],s['avg_frame_rate'],int(s['nb_frames']),float(s['duration']))==('hevc','hvc1',3840,2160,'24/1',1440,60)
# The PNGs are display-referred sRGB. RGB -> YUV changes the matrix and range,
# leaving their transfer function in place. Verify the track and raw bitstream.
assert s['color_space']==s['color_primaries']=='bt709' and s['color_transfer']=='iec61966-2-1'
assert s['color_range']=='tv'
raw=sp.check_output(['ffmpeg','-v','error','-i',str(movie),'-map','0:v:0','-c','copy','-bsf:v','hevc_mp4toannexb','-frames:v','2','-f','hevc','-'])
vui=json.loads(sp.check_output(['ffprobe','-v','error','-f','hevc','-show_streams','-of','json','-'],input=raw))['streams'][0]
for k in ('color_primaries','color_space','color_transfer','color_range'):assert s[k]==vui[k]
print('PNG sRGB, MP4 + HEVC VUI agree:',s['color_primaries'],s['color_space'],s['color_transfer'],s['color_range'])
chapters=info['chapters'];cuts=[192,384,552,744,864,984,1128,1272]
expected = [
    '高雄港與市街', '堀江町與鹽埕町', '亭仔腳・騎樓商店', '山下町通', '原打狗公館・高雄州廳',
    '湊町・第一代高雄市役所', '碼頭鐵道・合力搬運', '榮町・肥料工場', '泊地・小船與蒸汽貨輪',
]
assert [c['tags']['title'] for c in chapters] == [f'{i:02}　{label}' for i,label in enumerate(expected,1)]
assert '3D 推想復原' in info['format']['tags']['comment']
for entry,start,end in zip(chapters,[0]+cuts,cuts+[1440]):
    assert abs(float(entry['start_time'])-start/24)<.001 and abs(float(entry['end_time'])-end/24)<.001
    print(entry['start_time'],entry['tags']['title'])
print('MP4',s['codec_name'],s['codec_tag_string'],s['width'],s['height'],s['avg_frame_rate'],s['duration'],movie.stat().st_size,'bytes')
# Independent full decode, before the montage is taken. Scale only in this QA process.
args=['ffmpeg','-xerror','-v','error','-hwaccel','videotoolbox','-i',str(movie),'-map','0:v:0','-vf','scale=240:135:flags=area','-pix_fmt','gray','-f','rawvideo','-']
x=np.frombuffer(sp.check_output(args),dtype='uint8').reshape(-1,135,240)
assert len(x)==1440,len(x)
lum=x.mean((1,2));sd=x.std((1,2))
delta=np.abs(np.diff(x.astype('f'),axis=0)).mean((1,2))
rank=np.argsort(delta)[-8:]+1
print('Decoded samples',len(x),'Luma',round(lum.min(),3),round(lum.max(),3),'Minimum standard deviation',round(sd.min(),2))
print('Largest eight changes after frames',sorted(map(int,rank)))
print('Within-shot delta min/max',delta.min(),np.delete(delta,np.array(cuts)-1).max(),'static pairs',(delta==0).sum())
assert sd.min()>9 and delta.min()>.001
assert sorted(map(int,rank))==cuts
# Compare decoded samples to source color values. No generated visual assets here.
ids=[97,274,435,627,804,922,1052,1205,1377]
def rgb(args):
    v=sp.check_output(['ffmpeg','-v','error',*args,'-frames:v','1','-vf','scale=480:270:flags=area','-pix_fmt','rgb24','-f','rawvideo','-'])
    return np.frombuffer(v,dtype='uint8').reshape(270,480,3).astype('f')
delta=[]
for n in ids:
    a=rgb(['-i',str(root/'frames'/f'{n:04d}.png')])
    b=rgb(['-ss',str((n-1)/24),'-i',str(movie)])
    delta.append(np.abs(a-b).mean((0,1)))
worst=np.max(delta,axis=0)
print('Worst mean absolute error per RGB channel, 9 frames at 480 x 270',worst.round(3),'of 255')
assert worst.max()<5.
print('sha256',hashlib.sha256(movie.read_bytes()).hexdigest())
print('PASS')
