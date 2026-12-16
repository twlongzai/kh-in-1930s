"""Encode native-size motion picture with QuickTime chapter marks. No retiming."""
from pathlib import Path
from production import root,frames,missing,settings
from film_repeat import verify
import subprocess as sp, json
out=root/'outputs';work=root/'work'
name='Takao-1930-4K.mp4'
marks=work/'labels.ffmeta'
chapters=['高雄港與市街','堀江町與鹽埕町','亭仔腳・騎樓商店','山下町通','原打狗公館・高雄州廳','湊町・第一代高雄市役所','碼頭鐵道・合力搬運','榮町・肥料工場','泊地・小船與蒸汽貨輪']
cuts=(root/'logs/shots.txt').read_text().splitlines()
assert len(cuts)==len(chapters)==9
assert not missing()
verify()
meta=[';FFMETADATA1','title=高雄・一九三〇 | Takao, circa 1930','comment=約 1930 年高雄街景・3D 推想復原 | Interpretive 3D reconstruction. Blender Cycles on Apple Metal. 3840x2160 / 24p.']
keys=[]
for i,(title,line) in enumerate(zip(chapters,cuts),1):
    begin,end=map(int,line.split()[:2])
    keys.append(str((begin-1)/24))
    meta.extend(['[CHAPTER]','TIMEBASE=1/24',f'START={begin-1}',f'END={end}',f'title={i:02}　{title}'])
marks.write_text('\n'.join(meta)+'\n')
dest=work/name
cmd=['ffmpeg','-hide_banner','-v','warning','-stats','-y','-framerate','24','-start_number','1','-i',str(frames/'%04d.png'),'-i',str(marks),'-map','0:v:0','-map_metadata','1','-map_chapters','1','-frames:v','1440','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','hevc_videotoolbox','-allow_sw','0','-b:v',settings['hevc_bitrate'],'-spatial_aq','1','-g','48','-force_key_frames',','.join(keys),'-tag:v','hvc1','-colorspace','bt709','-color_trc','iec61966-2-1','-color_primaries','bt709','-movflags','+faststart',str(dest)]
sp.run(cmd,check=True)
info=json.loads(sp.check_output(['ffprobe','-v','error','-show_chapters','-show_streams','-of','json',str(dest)]))
assert len(info['chapters'])==9 and float(info['chapters'][-1]['end_time'])==60
assert int(info['streams'][0]['nb_frames'])==1440
dest.replace(out/name)
print('Movie:',out/name)
