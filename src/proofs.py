"""Extract chapter samples from the encoded animation, plus two motion sequences."""
from pathlib import Path
import subprocess as sp
root=Path(__file__).resolve().parents[1];out=root/'outputs'
movie=out/'Takao-1930-4K.mp4'
def proof(name,times,cols,width,crop=""):
    ids='+'.join('eq(n\\,%d)'%(n-1) for n in times)
    vf=f'select={ids},{crop}scale={width}:-2:flags=lanczos,tile={cols}x{len(times)//cols}:margin=0:padding=4:color=0x181716'
    sp.run(['ffmpeg','-v','error','-y','-hwaccel','videotoolbox','-i',str(movie),'-map','0:v:0','-vf',vf,'-frames:v','1','-q:v','2',str(out/name)],check=True)
    print(name,times)
if __name__=='__main__':
    proof('九景預覽.jpg',[97,274,435,627,804,922,1052,1205,1377],3,848)
    proof('搬運動作.jpg',[985,1012,1026,1048,1065,1087,1106,1114,1128],3,720)
    proof('步行動作.jpg',[259,266,273,280,287,294],3,704,"crop=1152:1008:1092:986,")
