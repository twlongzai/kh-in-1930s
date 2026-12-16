"""The cuts are intentional. Interpolate position and gaze in world space within each shot."""
import numpy as np
from math import sin,pi
from pathlib import Path
from freight import camera as old_quay_camera, cargo

def quay_camera(t):
    # Leave room for the background porter, separate the skids from the feet,
    # and cross the track obliquely. The eye stays on the warehouse side.
    u=.58*t+.42*t*t*(3-2*t)
    x=cargo(143*t)[0]
    target=old_quay_camera(t)
    return (x-1.68+.93*u,-55.95-.13*u,1.72-.14*u,
            target[3]-.06,-60.08,.90+.10*sin(pi*t),58.4-1.55*u)

# seconds, title, positions, look-at endpoints, horizontal angle
shots=[
 (8,'高雄港與市街',(-64,-159,117),(-29,-128,61),(-5,-25,1),(8,-53,3),61),
 (8,'堀江町與鹽埕町',(-39,-.4,1.64),(-23.4,.46,1.61),(-22,4.5,2.5),(-9,4.1,2.62),71),
 (7,'騎樓與商店',(9.45,8.035,1.68),(19.3,8.04,1.72),(15,7.63,1.65),(23.5,6.73,1.74),82),
 (8,'山下町通',(-65.4,-14.8,1.67),(-66.1,2.6,1.66),(-72,1,2.95),(-72.7,15,2.6),73),
 (5,'原打狗公館',(-50.2,56.6,2.32),(-50,66.25,2.64),(-78,69.7,5.4),(-78,70,5.1),63),
 (5,'湊町市役所',(-156,-19,2.35),(-142,-18,2.4),(-141,8,3.6),(-139,8,3.5),61),
 (6,'碼頭鐵道・合力搬運',None,None,None,None,None),
 (6,'榮町工場',(78,-104,13),(103,-98,14),(119,-48,8),(129,-46,9),65),
 (7,'泊地・小船與蒸汽貨輪',(87,-94,1.1),(75,-108,2.17),(40,-72,4.5),(19,-72,5.2),54)]
def samples():
    frames=[]
    for sec,name,a,b,c,d,fov in shots:
        start=len(frames)
        for j in range(sec*24):
            t=j/(sec*24-1)
            if a is None:
                frames.append(quay_camera(t))
                continue
            u=.7*t+.3*t*t*(3-2*t)
            pos=np.array(a)*(1-u)+np.array(b)*u
            tar=np.array(c)*(1-u)+np.array(d)*u
            if start==0:pos[2]-=1.3*sin(u*pi)
            frames.append([float(f'{x:.7f}') for x in (*pos,*tar,fov)])
    assert len(frames)==1440
    return np.array(frames)

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    (root/'work').mkdir(exist_ok=True)
    (root/'logs').mkdir(exist_ok=True)
    start=1
    for seconds,title,*_ in shots:
        print(start,start+24*seconds-1,title)
        start+=24*seconds
    data=samples()
    for folder in ('work','logs'):
        np.savetxt(root/folder/'camera.txt',data,fmt='%.9f')
