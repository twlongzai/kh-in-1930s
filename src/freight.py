"""Two-man lift on the quay. Coordinates in metres, one Blender unit per metre.
Joints solved at equal times and saved as absolute shape keys. There are no
drivers, render-time Python callbacks or external caches in the delivered file.
"""
from math import sin, cos, pi, sqrt, atan2, radians, exp
from pathlib import Path
from random import Random

BEGIN=985
END=1128
PX=-3.24
TRAVEL=2.58
LINE=-60.0
GROUND=-.006
LIFT=.412
GRIP=.332
TRESTLE=.095
HALF=.518
OFFSET=.952

def clamp(a): return max(0.,min(1.,a))
def smooth(a):
    a=clamp(a);return a*a*(3-2*a)
def interval(i,a,b):return smooth((i-a)/(b-a))
# Six weight transfers, eased over the first and last step. The middle
# four steps stay at constant speed. phase() counts the support changes.
DEPART=34
ARRIVE=114
STEPS=6
STEP=(ARRIVE-DEPART)/STEPS
def phase(i):return STEPS*clamp((i-DEPART)/(ARRIVE-DEPART))
def dist(i):
    p=phase(i)
    ramp=lambda t:t**3*(1.-.5*t)  # integral of smoothstep velocity
    if p<1.:return TRAVEL*ramp(p)/(STEPS-1)
    if p>STEPS-1:return TRAVEL*(1.-ramp(STEPS-p)/(STEPS-1))
    return TRAVEL*(p-.5)/(STEPS-1)
def cargo(i):
    a=interval(i,22,39)-interval(i,109,127)
    b=interval(i,DEPART,DEPART+8)-interval(i,ARRIVE-8,ARRIVE)
    p=pi*phase(i)
    # The carried mass peaks near mid-stance, lagging the hips slightly.
    return (PX+dist(i),LINE-.008*b*sin(p-.23),GROUND+TRESTLE+LIFT*a-.0065*b*cos(2*p-.32))
def camera(t):
    # Warehouse forecourt, rail pair in the foreground. Track the boat during the lift.
    x=cargo(143*t)[0];u=.58*t+.42*smooth(t)
    return (-1.70+.96*u,-55.61-.19*u,1.53-.25*u,
        x*.72+.28*(PX+TRAVEL*u)+.08,LINE-.12,1.005+.18*sin(pi*t),65-2.8*u)

def _init():
    global bpy, np, V, Quaternion, Euler, X,Y,Z, geo, porters
    import bpy,numpy as np
    from mathutils import Vector as V, Quaternion, Euler
    X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1))
    # Bring the existing project's exact heads and hats into Blender without
    # installing Pillow into Blender, and keep the geometry namespace private.
    import types,sys
    src=Path(__file__).resolve().parent
    geo=types.ModuleType('_freight_geo')
    porters=types.ModuleType('_freight_people')
    text=(src/'geo.py').read_text().replace('from PIL import Image, ImageFont, ImageDraw','').replace('from assets import names','')
    exec(compile(text,str(src/'geo.py'),'exec'),geo.__dict__)
    text=(src/'people.py').read_text().replace('from geo import','from _freight_geo import')
    sys.modules['_freight_geo']=geo
    try:exec(compile(text,str(src/'people.py'),'exec'),porters.__dict__)
    finally:del sys.modules['_freight_geo']

def _material(key):
    return next(m for m in bpy.data.materials if m.name.startswith('%02d '%geo.mats.index(key)))

def _make(name,points,faces,codes,coll,smooth=True,pigment=None,panels=None,cuts=None):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],faces)
    mesh.update()
    if smooth:
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=radians(57))
    ids={k:i for i,k in enumerate(dict.fromkeys(k for k,c in codes))}
    for k in ids:mesh.materials.append(_material(k))
    indices=np.array([ids[k] for k,c in codes],dtype='i')
    mesh.polygons.foreach_set('material_index',indices)
    cls=np.repeat(np.array([(*bytes.fromhex(c),255) for k,c in codes],'f')/255.,list(map(len,faces)),axis=0)
    if pigment:
        colors=np.zeros((len(points),3),'f')
        for vertex,rgb in pigment.items():
            colors[vertex]=rgb
        indices=np.empty(len(mesh.loops),dtype='i')
        mesh.loops.foreach_get('vertex_index',indices)
        mask=colors[indices,0]!=0
        cls[mask,:3]=colors[indices[mask]]/255.
    attr=mesh.color_attributes.new(name='Tint',type='BYTE_COLOR',domain='CORNER')
    attr.data.foreach_set('color_srgb',cls.ravel())
    # Project at rest, so grain and cloth stay locked to deformed surfaces.
    p=np.asarray(points,dtype='f'); vids=np.asarray([i for f in faces for i in f])
    a,b,c=(p[np.array([f[i] for f in faces])] for i in range(3))
    axis=np.repeat(np.abs(np.cross(b-a,c-a)).argmax(axis=1),list(map(len,faces)))
    uv=p[vids,:2].copy()
    uv[axis==0,0]=p[vids[axis==0],1]
    uv[axis!=2,1]=p[vids[axis!=2],2]
    scale=np.repeat(np.array([geo.scales[geo.mats.index(k)] for k,c in codes],'f'),list(map(len,faces)))
    if panels:
        # A per-polygon change of projection axis produces rectangular
        # dark patches on the back. Unwrap each sewn panel by arc length
        # in its first pose, continuing around the rolled sleeve returns.
        face_start=np.cumsum([0,*map(len,faces)],dtype=np.int64)
        for first,base,n,rows in panels:
            cloth=p[base:base+n*rows].reshape(rows,n,3)
            edges=np.linalg.norm(cloth-np.roll(cloth,-1,axis=1),axis=-1)
            step=np.linalg.norm(np.diff(cloth,axis=0),axis=-1).mean(axis=1)
            # Retain a consistent yarn width as the section narrows.
            # The back and sleeve sit across the unbroken middle of the UV.
            u=np.r_[0.,np.cumsum(edges.mean(0))]
            v=np.r_[0.,np.cumsum(step)]
            grid=np.stack(np.meshgrid(u,v),axis=-1)
            rows_uv=np.stack((grid[:-1,:-1],grid[:-1,1:],
                              grid[1:,1:],grid[1:,:-1]),axis=2)
            table=rows_uv.reshape(-1,4,2)
            if cuts and first in cuts:
                table=table[cuts[first]]
            lo,hi=face_start[first],face_start[first+len(table)]
            assert hi-lo==4*len(table)
            uv[lo:hi]=table.reshape(-1,2)+(.83+base*.000073,.13)
    uv/=scale[:,None]
    layer=mesh.uv_layers.new(name='Quay rest UV',do_init=False)
    layer.uv.foreach_set('vector',uv.ravel())
    obj=bpy.data.objects.new(name,mesh);coll.objects.link(obj)
    obj['freight']=True
    return obj

def _legacy(name,fn,coll):
    geo.raw=bytearray();fn()
    a=np.frombuffer(geo.raw,dtype=[('p','<f4',(3,3)),('t','<u1',(4,))])
    p=a['p'];mask=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)>1e-10
    a=a[mask]
    pts,idx=np.unique(a['p'].reshape(-1,3),axis=0,return_inverse=True)
    keys=[(geo.mats[k],bytes([r,g,b]).hex()) for r,g,b,k in a['t']]
    return _make(name,pts.tolist(),idx.reshape(-1,3).tolist(),keys,coll)

def _sawn_end(rim,s,u):
    # One offset pith per length of timber. The latewood is part of the
    # cut face, not a separate wire on top of the wood.
    phase=1.9*s+.81*u
    pith=(s*.605+.0048*cos(phase),rim[0][1],GRIP+.0051*sin(phase))
    last=None
    for r,tone in ((.17,.87),(.21,.65),(.34,.97),(.38,.72),(.58,1.),
                   (.61,.76),(.71,.95),(.765,.70),(.94,.97),(.978,.78),(1.,.93)):
        band=[]
        for x,y,z in rim:
            a=atan2(z-pith[2],x-pith[0])
            t=r+r*(1.-r)*(.30*cos(a-phase)+.1*sin(3*a+phase+r)+.045*cos(7*a+2*r))
            band.append((pith[0]+t*(x-pith[0]),y,pith[2]+t*(z-pith[2])) if r<1. else (x,y,z))
        for k in range(len(rim)):
            colour=tuple(v*(tone+.026*cos(2*pi*k/len(rim)+phase)) for v in (106,76,52))
            if last is None:
                geo.tri(pith,band[k-1],band[k],colour,'wood')
            else:
                geo.quad(last[k-1],band[k-1],band[k],last[k],colour,'wood')
        last=band


def _crate():
    b,rod=geo.box,geo.rod
    rng=Random(119)
    dark='51432e';iron='514538';wood='82654c'
    def plank(): return rng.choice(['80624a','a2815c','886745','93765b','98795a'])
    # Slatted sides, framed ends and through-bolted iron grips.
    for s in [-1,1]:
        courses=(.001,.086,.184,.262,.365,.459)
        for a,z in zip(courses,courses[1:]):
            face=rng.uniform(.282,.284)
            shade=plank()
            b((0,s*face,(a+z)/2),(.979,.034,z-a-.003),shade,'wood')
            b((s*.488,0,(z+a)/2),(.03,.532,z-a-.003),plank(),'wood')
            for end in (-1,1):
                u=end*rng.uniform(.376,.395)
                h=rng.uniform(a+.016,z-.017)
                rod((u,s*.296,h),(u,s*.303,h),rng.uniform(.0035,.0057),iron,'metal',10)
                for n in range(2):
                    x=rng.uniform(-.34,.18)
                    k=rng.uniform(a+.009,z-.009)
                    # Shallow torn fibres end in a point. An extruded
                    # batten would float above the board and cast a line
                    # of shadow across the whole side of the crate.
                    run=rng.uniform(.031,.18)
                    tilt=rng.uniform(-.003,.003)
                    tint=rng.choice((.76,.91,1.083))
                    if abs(tilt)<.00046:continue
                    y=s*(face+.01713)
                    width=.00031+abs(tilt)*.069
                    wear=tuple(round(tint*c) for c in bytes.fromhex(shade))
                    geo.quad((x,y,k),(x+.27*run,y,k+.27*tilt+width*s),
                             (x+run,y,k+tilt),(x+.53*run,y,k+.53*tilt-.62*width*s),
                             wear,'wood')
        for j in range(5):
            height=(.463+rng.uniform(-.0019,.0015)) if s>0 else .012
            y=.108*(j-2)
            b((rng.uniform(-.003,.003),y,height),(.987,rng.uniform(.101,.106),.022),plank(),'wood')
            if s>0:
                for edge in (-1,1):
                    x=rng.uniform(.454,.475)*edge
                    yy=y+rng.uniform(-.016,.016)
                    rod((x,yy,height+.008),(x,yy,height+.012),rng.uniform(.004,.0065),iron,'metal',9)
                    geo.tri((x,yy,height+.0111),(x-.014*edge,yy+.0013,height+.0111),
                            (x-.026*edge,yy+.0018,height+.0111),'67503c','wood')
        for x in [-.458,.458]:
            b((x,s*.308,.237),(.081,.041,.474),wood,'wood')
            for z in [.042,.223,.427]:rod((x,s*.325,z),(x,s*.331,z),.007,iron,'metal',10)
        for z in (.039,.432):
            b((0,s*.311,z),(.832,.027,.067),plank(),'wood')
            b((s*.511,0,z),(.025,.556,.07),plank(),'wood')
        for u in [-1,1]:
            for off in (-.271,-.106):
                y=u*abs(off)
                b((s*.507,y,GRIP),(.017,.044,.083),iron,'metal')
                rod((s*.507,y,GRIP),(s*.605,y,GRIP),.0118,iron,'metal',12)
                for h in [-.027,.027]:rod((s*.508,y,GRIP+h),(s*.521,y,GRIP+h),.006,'82735c','metal',6)
            # A through-grain, eased end to the hardwood grip. Retain
            # the 17 mm radius between both load-bearing sockets.
            n=36
            rows=[]
            for y,r in ((.089,.012),(.0898,.0147),(.091,.0164),(.093,.017),
                        (.106,.017),(.267,.017),(.282,.017),(.284,.0161),
                        (.285,.0142),(.2853,.011)):
                rows.append([(s*.605+r*cos(k*2*pi/n),u*y,GRIP+r*sin(k*2*pi/n)) for k in range(n)])
            for j,(q,t) in enumerate(zip(rows,rows[1:])):
                for k in range(n):
                    near,far=(q,t) if u<0 else (t,q)
                    a=(k-.5)*2*pi/n
                    grain=.95+.052*cos(3*a+u)+.025*sin(8*a+s)+.019*sin(j+u)
                    shade=tuple(round(c*grain) for c in bytes.fromhex(dark))
                    geo.quad(near[k-1],near[k],far[k],far[k-1],shade,'wood')
            for ix in (0,-1):
                _sawn_end(rows[ix][::(u if ix==0 else -u)],s,u)
        # Cold-bent strap bends over the rim in one continuous strip.
        for x in (-.328,.328):
            profile=[(.326,.003),(.326,.433),(.326,.459)]
            for theta in np.linspace(0.,pi*.5,9):
                profile.append((.311+.015*cos(theta),.462+.015*sin(theta)))
            profile.extend([(.295,.477),(.000,.477)])
            rim=[]
            for j,(y,z) in enumerate(profile):
                dy=profile[min(j+1,len(profile)-1)][0]-profile[max(j-1,0)][0]
                dz=profile[min(j+1,len(profile)-1)][1]-profile[max(j-1,0)][1]
                scale=.003/sqrt(dy*dy+dz*dz)
                rim.append([(x+dx*.0135,s*(y+r*scale*dz),z-r*scale*dy)
                           for dx,r in ((-1,1),(1,1),(1,-1),(-1,-1))])
            for q,t in zip(rim,rim[1:]):
                near,far=(q,t) if s<0 else (t,q)
                for j in range(4):
                    geo.quad(near[j-1],near[j],far[j],far[j-1],iron,'metal')
            for z in (.038,.18,.405):
                rod((x,s*.325,z),(x,s*.3317,z),.0067,'615446','metal',16,.0052)
    b((0,0,.218),(.949,.513,.423),'483420','wood')

def _supports():
    # Narrow skids outside the men's gait line and inside the track gauge.
    for x in (0.,TRAVEL):
        for s in (-1,1):
            geo.box((x,s*.274,TRESTLE/2),(.906,.091,TRESTLE),'795333','wood')
            for u in (-1,1):
                geo.box((x+.368*u,s*.274,TRESTLE/2),(.035,.097,TRESTLE+.001),'645a45','metal')

def _ik(a,b,pole,h1,h2):
    axis=b-a;length=axis.length;axis.normalize()
    up=(pole-axis*pole.dot(axis)).normalized()
    h=(h1*h1-h2*h2+length*length)/(2*max(1e-6,length))
    return a+axis*h+up*sqrt(max(.0001,h1*h1-h*h))

class Geometry:
    """Fixed topology. Each section uses a local orthonormal frame, not axis-aligned scaling."""
    def __init__(self,first=False):
        self.p=[];self.f=[];self.c=[];self.first=first
        self.pigment={}
        self.hands=[]
        self.feet=[]
        self.panels=[]
    def join(self,pts,n,rings,c,k):
        base=len(self.p);self.p.extend(pts)
        if not self.first:return
        if k=='fabric' and n>=20 and rings>=5:
            self.panels.append((len(self.f),base,n,rings))
        for i in range(rings-1):
            for j in range(n):
                a=base+i*n+j;b=base+i*n+(j+1)%n
                self.f.append((a,b,b+n,a+n))
        self.f.append(tuple(range(base+n-1,base-1,-1)))
        self.f.append(tuple(range(base+n*(rings-1),base+n*rings)))
        self.c.extend([(k,c)]*((rings-1)*n+2))
    @staticmethod
    def drape(a,t,phase,bend=0):
        # Long pulls follow the cut, shorter compression creases radiate
        # from the joint. Evaluate in material coordinates, not frame time.
        u=a+phase*.59
        bias=sin(u)*bend
        run=sin(6*u+2.4*t+1.9*sin(2*a-3.8*t))+.36*cos(11*u-3.2*t)
        lap=sin(24*t+3*sin(u)+1.5*sin(2*u+6*t)+bias)
        ridge=sin(41*t+4.5*sin(u-1.4*t)+1.7*cos(3*u-4*t)+bias)
        seam=max(0,cos(a*2+.12*sin(5*t+phase)))**36
        crease=sin(30*t+2.1*sin(2*u+1.4*t)+2.4*sin(u)+bias)
        pinched=max(0.,crease)**5-.45*max(0.,ridge)**3
        return .70*run+.72*lap+.59*ridge+.39*seam+1.14*pinched
    def tube(self,a,b,c,profile,k='skin',n=16,axis=None,fold=0,phase=0):
        d=b-a;unit=d.normalized()
        axis=axis if axis is not None else Y
        u=(axis-unit*axis.dot(unit)).normalized()
        v=unit.cross(u)
        points=[]
        if fold and len(profile)>9:
            # Give the diagonal creases real depth between pattern stations.
            profile=[tuple(x+(y-x)*j/3 for x,y in zip(a,b))
                     for a,b in zip(profile,profile[1:]) for j in range(3)]+[profile[-1]]
        for i,q in enumerate(profile):
            t,r=q[:2];h=r if len(q)==2 else q[2]
            center=a+d*t
            for j in range(n):
                theta=j*2*pi/n
                fac=1.
                if fold:
                    progress=(t-profile[0][0])/(profile[-1][0]-profile[0][0])
                    fac+=fold*self.drape(theta,progress if len(profile)>9 else progress*.24,phase)
                    center=a+d*t+unit*(fold*.17*(sin(theta*2+phase+progress*2)+.38*sin(5*theta-progress)))
                points.append(center+(u*(r*cos(theta))+v*(h*sin(theta)))*fac)
        self.join(points,n,len(profile),c,k)
    def sweep(self,path,axis,c,k,n=16,fold=0.,phase=0.,bend=0.):
        # Each ring follows the tangent half-way between adjoining bones.
        xyz=[]
        if fold and len(path)>18:
            dense=[]
            for row,nextrow in zip(path,path[1:]):
                p,r=row[:2];h=row[2] if len(row)>2 else r
                q,s=nextrow[:2];w=nextrow[2] if len(nextrow)>2 else s
                for j in (0.,.333,.667):
                    dense.append((p.lerp(q,j),r+(s-r)*j,h+(w-h)*j))
            path=dense+[path[-1]]
        tangents=[(b[0]-a[0]).normalized() for a,b in zip(path,path[1:])]
        for j,row in enumerate(path):
            center,r=row[:2];h=r if len(row)==2 else row[2]
            t=(tangents[max(0,j-1)]+tangents[min(j,len(tangents)-1)]).normalized()
            u=(axis-t*axis.dot(t)).normalized()
            v=t.cross(u)
            for l in range(n):
                a=l*2*pi/n
                puff=1+fold*self.drape(a,j/(len(path)-1),phase,bend) if fold else 1.
                offset=(u*(r*cos(a))+v*(h*sin(a)))*puff
                xyz.append(center+offset)
        self.join(xyz,n,len(path),c,k)
    def cord(self,a,b,r,c,k='fabric',axis=None,n=7):
        self.tube(a,b,c,[(0,r),(1,r)],k,n,axis)
    def oval(self,o,x,y,z,c,k='skin',a=None,b=None,n=15):
        a=a if a is not None else X;b=b if b is not None else Y
        d=a.cross(b)
        prof=[(-.99,.1),(-.81,.59),(-.4,.916),(0,1),(.4,.916),(.81,.59),(.99,.1)]
        self.tube(o,o+d*z,c,[(t,x*r,y*r) for t,r in prof],k,n,a)

# Touchdown is followed by a short double-support interval. The other
# foot can still roll off its toes, but must not translate until unloaded.
# Times in frames about the nominal phase boundaries. The backward
# walker probes each landing slightly earlier, the follower catches up.
BEATS={1:(.52,.26,-.13,.31,.18,.44,.38),
       -1:(-.76,-.82,-.76,-.92,-.66,-.95,-.38)}
# Footprints on either side of the common path. These small asymmetries
# are in world metres; a stance foot always uses the same footprint.
TRACK={1:(.482,.998,1.509,2.042,2.534,2.566),
       -1:(.524,1.058,1.567,2.087,2.566,2.596)}
BALL=.109
HEEL=-.0568
def contacts(k,sign):
    origin=DEPART+STEP*k
    lag=BEATS[sign]
    return (origin+lag[k]+1.18,origin+STEP+lag[k+1]-1.19)

def footprint(i,side,sign):
    """Return a world footprint, clearance, pitch, toe flexion and splay.

    The two walkers travel along the same world axis. Their support
    mechanics are reversed: heel then forefoot going forward, ball then
    heel going backward. Leave each support fixed until the other lands.
    """
    lead=side*sign>0
    x=-.014 if lead else .014
    y=.108+.005*side
    splay=.076+.013*side
    pitch=air=flex=0.
    for k in range(0 if lead else 1,STEPS,2):
        leave,land=contacts(k,sign)
        u=(i-leave)/(land-leave)
        if u<-.4:break
        t=clamp(u)
        # C1 take-off and braking, with a broad peak and no carrier
        # running ahead of his own knee at the middle of a stride.
        gain=smooth(t)+1.14*t*t*(1.-t)**2*(1.-2*t)
        x+=(TRACK[sign][k]-x)*gain
        y+=(.107+.005*sin(2.43*k+sign)-y)*gain
        splay+=(.081+.024*cos(1.72*k+sign)-splay)*gain
        if u>1.4:continue
        v=u if sign==1 else 1.-u
        scale=.72 if k in (0,5) else 1.
        toe=(.406+.026*side)*(interval(v,-.35,.13)-interval(v,.13,.762))
        heel=(.138-.013*side)*(interval(v,.51,.902)-interval(v,.902,1.257))
        pitch=scale*(toe-heel)
        swing=sin(pi*t)**2
        # Fold the rush sandal at the metatarsals during toe support;
        # straighten it as the unloaded foot passes through.
        flex=max(0.,pitch)*(1.-.67*swing)
        air=.023*scale*swing*(1.+.21*cos(pi*v))
        air+=.069*sin(max(0.,pitch-flex))
        y+=.006*scale*swing
        splay+=.026*side*swing
        break
    return x,side*sign*y,air,pitch,flex,side*splay

def feet(i,sign):
    centres=[]
    for side in (-1,1):
        x,y,air,pitch,flex,yaw=footprint(i,side,sign)
        splay=Quaternion(Z,yaw)
        flat=splay@(sign*X);lateral=splay@(sign*Y)
        forward=flat*cos(pitch)-Z*sin(pitch)
        up=flat*sin(pitch)+Z*cos(pitch)
        # Roll about a fixed point of the heel or ball. In flight, soften
        # the clearance envelope as the pivot passes from one to the other.
        pivot=BALL if pitch>0 else HEEL
        sine=sin(pitch)
        smooth_z=.5*(BALL-HEEL)*(sqrt(sine*sine+(.105*sin(pi*clamp(air/.059)))**2)-abs(sine))
        origin=V((PX+x-sign*OFFSET,LINE+y,GROUND+air+smooth_z))
        base=origin+(flat-forward)*pivot
        centres.append((side,base+.083*up,base,forward,lateral,up,flex))
    return centres

def balance(i,sign,centres,squat):
    """Move the pelvis towards the supporting leg before lifting the other.

    A smooth height envelope accounts for the reach of both legs without
    snapping the pelvis up each time the farthest ankle changes sides.
    """
    a=i-BEATS[sign][0]
    p=phase(a)
    moving=interval(a,DEPART-4,DEPART+5)-interval(a,ARRIVE-5,ARRIVE+4)
    transfer=sin(pi*p)*moving
    hip=V((PX+dist(i)-sign*(OFFSET+.158*squat)+.004*sign*moving*cos(2*pi*p),
           LINE-(.037+.002*sign)*transfer,GROUND))
    # Peak near mid-stance. Allow slight independent pelvic rotation
    # before the shoulders follow, keeping the load centred.
    pelvis_axis=(Y*cos(.061*moving*cos(pi*p))-X*sin(.061*moving*cos(pi*p)))*sign
    height=.845-.298*squat+.003*cos(a*.098+sign)-moving*(.037+.016*cos(2*pi*p))
    hip.z+=height
    for side,ankle,*_ in centres:
        offset=ankle-hip-pelvis_axis*(side*.084)
        reach=ankle.z+sqrt(max(0.,.768**2-offset.x**2-offset.y**2))
        hip.z=.5*(hip.z+reach-sqrt((hip.z-reach)**2+.020**2))
    return hip,pelvis_axis,p,transfer,moving

def _torso(g,p,h,L,F,U,coat,skin,xr,frame,towel,trousers=None):
    # Anatomical cross sections through belt, ribcage, scapulae and collar.
    profile=[(-.089,.043,.029),(-.078,.091,.052),(-.061,.121,.076),(-.041,.146,.093),
             (-.017,.157,.105),(.010,.162,.11),(.041,.159,.106),(.072,.154,.107),
             (.092,.149,.112),(.133,.148,.112),(.16,.143,.105)]
    # The pole carrier still uses a separate waist. The lifters' trouser
    # panels continue up to the sash, already joined into a single mesh.
    if trousers is not None:
        g.tube(p,p+U,trousers,profile,'fabric',40,L,.024,.51)
    prof=[(.121,.129,.094),(.133,.131,.096),(.146,.132,.096),(.154,.137,.102),(.159,.150,.111),(.166,.158,.117),
          (.172,.158,.122),(.184,.168,.128),(.197,.167,.124),(.224,.16,.117),(.237,.16,.117),(.248,.163,.121),(.272,.166,.117),(.31,.18,.124),
          (.354,.191,.128),(.407,.199,.119),(.456,.202,.104),(.482,.18,.089),(.497,.14,.083),(.522,.07,.064)]
    tunic_start=len(g.p)
    from dock_human import panel
    panel(g,[(p+U*t,r,d) for t,r,d in prof],L,coat,68,'shirt',xr,clamp((.998-U.z)/.24))
    # The tucked front is under tension, the outer flanks hang freely.
    # Let the slack above the sash settle under gravity as the body pitches.
    for idx in range(tunic_start,len(g.p)):
        local=g.p[idx]-p
        across=local.dot(L)
        height=local.dot(U)
        slack=smooth((height-.154)/.036)*(1-smooth((height-.19)/.115))
        hem=slack*(.012+.007*sin(across*29+xr)+.004*cos(across*51-.09*frame))
        g.p[idx]+=L*(across*.047*slack)-Z*hem
    # One continuous sash wraps the tucked shirt and trouser waist.
    # Flat sash wound in two broad turns. Keep the oval waist under the
    # folds; its lap changes height across the back as the shirt is tucked.
    points=[]
    profile=[(.106,.153,.119),(.11,.163,.127),(.116,.165,.13),
             (.123,.165,.129),(.127,.162,.126),(.129,.166,.129),
             (.136,.165,.13),(.142,.164,.129),(.147,.166,.128),
             (.151,.165,.126),(.155,.157,.119)]
    for j,(z,w,d) in enumerate(profile):
        for k in range(64):
            a=k*pi/32
            shift=.006*sin(a+xr)+.004*cos(2*a+.24*j)+.002*cos(5*a-.10*j)
            puff=.003*sin(7*a+.18*j)+.002*cos(3*a-.29*j)
            points.append(p+U*(z+shift)+L*(w+puff)*cos(a)-F*(d+puff)*sin(a))
    g.join(points,64,len(profile),'504033' if towel else '584338','fabric')
    # Smooth transition from nape to jaw. The lower neck is fully enclosed
    # by the collar, and the jaw has no separate extruded muscle strips.
    neck=p+U*.493+F*.011
    # Build the two diagonal neck tendons in the same surface. Follow the
    # incline of the raised shoulder and ease the neck into the jaw volume.
    axis=h+.031*U-F*.016-neck
    side=(L-axis.normalized()*axis.normalized().dot(L)).normalized()
    back=axis.normalized().cross(side)
    points=[]
    for j in range(20):
        t=1.26*j/19
        w=.041+.016*(max(0.,1.-t/.77))**1.5-.004*max(0.,(t-.93)/.33)**2
        # Soften the sternomastoid as it passes under the ear. Slightly
        # fuller at the nape and narrower just below the jaw.
        w+=.0017*exp(-((t-.56)/.29)**2)-.0012*exp(-((t-.95)/.21)**2)
        depth=w+.0022-.0028*exp(-((t-.70)/.23)**2)
        for k in range(52):
            a=2*pi*k/52
            y=sin(a)
            # Sternal head crossing from the clavicle to the mastoid.
            band=max(0.,1.-((y+.97-1.19*t)/.47)**2)**2
            groove=max(0.,1.-((y+.55-1.21*t)/.34)**2)**2
            bulge=(.0029*band-.00104*groove)*sin(pi*t/1.26)
            throat=.0011*max(0.,-y)**10*exp(-((t-.64)/.25)**2)
            points.append(neck+axis*t+(w+bulge)*cos(a)*side+
                          (depth+bulge+throat+.00083*sin(18*t+2*y))*y*back)
    if trousers is None:
        # The passing porter has one continuous skin from skull to collar.
        g.join(points,52,20,skin,'skin')
    # An unfastened stand collar with a returned inner face. Rotate a
    # folded cross section around the neck, stopping either side of the
    # windpipe. The top lip is open and casts a shadow inside the band.
    edge='727c78' if towel else 'c9bda2'
    inside='485353' if towel else '90846d'
    profile=[(-.10,-.008),(.13,-.006),(.52,-.005),(.89,-.003),
             (.976,-.002),(1.,-.0006),(.98,.0012),(.915,.0019),
             (.839,.0014),(.612,.0012),(.38,.0031),(.205,.003),
             (.133,.0019),(.082,.003),(.02,.002),(-.069,.001)]
    points=[]
    first=len(g.f)
    for j in range(65):
        v=j/64
        taper=(1.-sin(pi*v))**7
        for t,dr in profile:
            gap=(.15+.25*t) if towel else (.212+.155*t)
            a=gap+(2*pi-2*gap)*v
            angle=a+.053*sin(1.24*a+xr)
            z=.494+.037*t+.0056*sin(a+.92*xr)+.00331*cos(3*a+.08*t)
            z-=.027*taper*(.59+.41*t)
            r=.057+.016*(1-t)**2+.0031*sin(4*a+.98*t+xr)+dr
            # Turn the flared base *inside* the shirt along its opening.
            # The unbuttoned tips flare above the clavicle, not below it.
            r-=.020*taper*(1.-smooth((t+.088)/.60))
            r+=.0024*sin(8*a+xr)*smooth(t)*sin(a)**2
            fwd=.010+.014*t+.004*taper
            points.append(p+U*z+L*(r*sin(angle))+F*(fwd+(r+.003)*cos(angle)))
    g.join(points,len(profile),65,coat,'fabric')
    if g.first:
        for j in range(64):
            for k in range(4):
                g.c[first+len(profile)*j+k]=('fabric',inside)
            g.c[first+len(profile)*j+5]=('fabric',edge)
    # Project the lapels, placket and buttons onto the *posed* shirt.
    # Each ring has one front point on either side of the horizontal cut.
    # Read the cloth itself, not a cylinder of the same nominal size.
    def chest(t,lat,off=.002):
        for ring,(left,right) in enumerate(zip(prof,prof[1:])):
            if t<=right[0]:
                at=clamp((t-left[0])/(right[0]-left[0]))
                width=left[1]+at*(right[1]-left[1])
                row=(ring+at)*3
                col=68*(.75+np.arcsin(np.clip(lat/width,-.99,.99))/(2*pi))
                i=min(int(row),3*(len(prof)-1)-1)
                k=int(col)
                start=tunic_start+i*68+k
                a=g.p[start].lerp(g.p[start+1],col-k)
                b=g.p[start+68].lerp(g.p[start+69],col-k)
                return a.lerp(b,row-i)+F*off
        return p+U*t+L*lat+F*.065
    # Continue one folded facing from the sash into the collar. The
    # lower layer peeks through only where the top button is undone.
    fold='626d6e' if towel else 'bdaf92'
    rolled='768482' if towel else 'd1c4a9'
    def bias(z):
        return .0018*sin(23.*z+xr)-.00079*cos(48.*z)
    def overlap(z):
        return smooth((z-.422)/.072)
    def flap(z,side):
        a=overlap(z)
        return bias(z)+side*(.00156+a*(.0183+.0012*side))
    def top(z,side):
        return (.0052 if side==1 else .0024)+.00141*overlap(z)-.0091*smooth((z-.488)/.022)
    # Follow every intermediate chest row, especially the turn in
    # the cloth just below the neck. Shape keys retain the same order.
    levels=sorted({round((a[0]*(6-i)+b[0]*i)/6.,7)
                   for a,b in zip(prof,prof[1:]) for i in range(6)
                   if .145<a[0]+(b[0]-a[0])*i/6.<.512})
    for side in (-1,1):
        points=[]
        # width and height on the rolled-over edge of the front opening
        section=((-1.,-.0031),(-1.,-.00068),(-.944,.00011),(-.79,.00039),
                 (-.51,.00036),(-.12,.00023),(.12,.00035),(.58,.00038),
                 (.86,.00017),(1.,-.00059),(1.,-.0026),(.16,-.0023))
        first=len(g.f)
        for z in levels:
            width=(.0129-.0016*overlap(z))*(1.-.52*smooth((z-.483)/.025))
            for pos,off in section:
                depth=top(z,side)+off-.0017*(1.-overlap(z))*(side==-1)
                points.append(chest(z,flap(z,side)+width*pos,depth))
        g.join(points,len(section),len(levels),coat,'fabric')
        if g.first:
            for j in range(len(levels)-1):
                k=first+len(section)*j
                g.c[k+1]=('fabric',fold)
                g.c[k+2]=('fabric',rolled)
                g.c[k+8]=('fabric',fold)
    # Turned wooden buttons sit on the upper facing; calculate their
    # outward direction on the posed chest, not the standing body axis.
    g.fasteners=[]
    for j,z in enumerate((.195,.249,.304,.36,.416,.454)):
        x=flap(z,1)+.0006*sin(7*j+xr)
        centre=chest(z,x,top(z,1)+.00071)
        up=(chest(z+.003,x)-chest(z-.003,x)).normalized()
        across=(chest(z,x+.003)-chest(z,x-.003)).normalized()
        axis=across.cross(up).normalized()
        r=.00523+.00028*sin(17.*j+xr)
        base=len(g.p)
        shape=[(-.0009,r*.71),(0.,r),(.0012,r),(.00181,r*.896),(.00182,r*.71),
               (.00141,.0031),(.00139,.0025)]
        g.tube(centre,centre+axis,'816646' if towel else '795d3e',shape,'wood',16,across)
        g.fasteners.append((base,len(g.p)))
        theta=1.29*j+xr+.71
        span=(across*cos(theta)+up*sin(theta))*.00142
        for sign in (-1,1):
            dot=centre+.00149*axis+span*sign
            g.oval(dot,.00085,.00088,.00017,'44301f','plain',across,up,n=9)
        site=centre+.00177*axis
        g.cord(site-span,site+span,.00044,rolled,'fabric',axis=axis,n=6)
    # Bind a narrow opening into the loose facing above the last
    # fastened button. Both lips follow the grain as the carrier bows.
    def binding(z,x,off):
        return chest(z,flap(z,-1)+x,top(z,-1)+off)
    slit=[]
    for j in range(21):
        t=j*.05
        z=.460+.0114*t
        x=-.0038+.00161*t
        slit.append((binding(z,x,.00045),.00022+.00067*sin(pi*t)**.43,.00026))
    g.sweep(slit,F,inside,'fabric',8)
    for sign in (-1,1):
        path=[]
        for j in range(25):
            t=j/24
            z=.4599+.0116*t
            x=-.0038+.00161*t+sign*.00098*sin(pi*t)**.26
            path.append((binding(z,x,.00047-.00049*abs(2*t-1)**7),.00038+.00006*cos(j*pi)))
        g.sweep(path,F,edge,'fabric',7)


def _body(i,sign,first,background=False):
    from math import exp
    from dock_human import lower_leg, panel, rolled, forearm, bend_toes, waistband, upper_sleeve
    g=Geometry(first)
    F=sign*X; L=sign*Y
    towel=(sign==1)
    skin='895e46' if towel else '996b52'
    coat='53636a' if towel else 'c9bd9f'
    slacks='4f5042' if towel else '3a4142'
    cuff='5f5c4d' if towel else '4d5453'
    a=i+(0 if sign>0 else .65)
    # Load path, crouch and grip hand-off have separate timing.
    rise=interval(i,22,39)-interval(i,109,127)
    weight=interval(a,2,19)-interval(a,129,143)
    squat=clamp(weight-rise)
    cargoCentre=V(cargo(i))
    centres=feet(i,sign)
    hip,pelvis_axis,p,swing,walking=balance(i,sign,centres,squat)
    # Bring the shoulders over the load during the carry. The two men
    # brace differently, and the grounded hip takes the lateral load.
    bodyTilt=(.054+.143*weight+.504*squat+.021*sin(2*pi*p)*walking
              +sign*.012*walking)
    U=F*sin(bodyTilt)+Z*cos(bodyTilt)
    f=F*cos(bodyTilt)-Z*sin(bodyTilt)
    # Each shin and thigh has a fixed IK length; asymmetry includes sideward knee clearance.
    edges=[]
    for side,ankle,base,forward,lateral,up,flex in centres:
        pelvis=hip+pelvis_axis*(side*.084)
        knee=_ik(pelvis,ankle,F+L*side*(.08+.38*squat),.401,.374)
        leg_start=len(g.p)
        lower_leg(g,base,forward,lateral,up,skin,side,ankle,knee)
        if flex:
            # Flex skin, sole, bindings and straps as a single piece. Do
            # not rotate the shin when the bent knee projects over the toe.
            bend_toes(g,leg_start,base,forward,up,BALL,flex)
        shin=knee-ankle; thigh=pelvis-knee
        # The inside of a bent knee gathers cloth, drawing the rolled
        # trouser leg upwards while pulling the front over the kneecap.
        bend=clamp((1.-shin.normalized().dot(thigh.normalized()))/.76)
        n=.489+.051*side+.029*sign+.023*bend
        path=[(ankle+t*shin,r) for t,r in [(n+.034,.046),(n+.076,.058),(n+.113,.067),(.75,.068),(.78,.070)]]
        # Round the trouser leg over a flexing knee instead of stacking rings at the joint.
        for j in range(1,7):
            t=j/7
            path.append((knee-.22*(1-t)**2*shin+.22*t*t*thigh,.069+.003*sin(t*pi),.075+.007*sin(t*pi)))
        path.extend((knee+t*thigh,r) for t,r in [(.22,.073),(.246,.075),(.28,.077),(.312,.078),
                     (.36,.081),(.51,.091),(.72,.097),(.88,.094),(.98,.084),(1.065,.07),(1.127,.052),(1.171,.033),(1.19,.014)])
        edges.append(panel(g,path,L,slacks,48,'trousers',side+.65*sign,bend,
                           seat=(hip,L,f,U,side)))
        rolled(g,ankle,knee,L,cuff,n-.011,n+.106,.077,side+.66*sign,bend)
    waistband(g,edges,hip,L,f,U,slacks)
    chin=hip+U*.567+f*(.059+.018*squat)
    g.across,g.up,g.forward=map(np.asarray,(L,U,f))
    g.cuts={}
    _torso(g,hip,chin,L,f,U,coat,skin,sign,i,towel)
    # Head compensates for trunk pitch. The backward walker checks the landing.
    yaw=sign*pi/2 + (-.065 if towel else .086)
    check=interval(i,50,66)-interval(i,80,95)
    yaw+=sign*.037*sin(i*.082)+(.147 if towel else -.076)*check
    tilt=.213+.296*squat+.15*(1-interval(i,28,42)+interval(i,104,114))+.014*sin(i*.108)
    tilt+=check*(.059 if towel else .087)
    head=Euler((tilt,sign*.024*sin(i*.072),yaw),'XYZ')
    for side in [-1,1]:
        # Keep four contacts until set-down. One hand remains around
        # the grip briefly while its partner withdraws from the load.
        delay=.68+.69*side*sign+.18*side
        local=a-delay*interval(i,119,127)*(1.-interval(i,136,143))
        approach=interval(local,0,9)-interval(local,137,143)
        settle=interval(local,9,15)-interval(local,132,137)
        grip=interval(local,14,20)-interval(local,128,133)
        reach_bias=.009*side*walking*sin(pi*p+.38)
        sh=hip+U*(.435+.006*side*sin(i*.12)-reach_bias)+L*(side*.183)+f*(.018+reach_bias)
        target=cargoCentre-F*.605+L*(side*.19)+Z*GRIP
        idle=sh+F*(.103+.028*side)+L*(side*.079)-Z*(.552+.011*sign*side)
        # Approach from above. The thumb and fingertips separate before
        # the palm leaves the shaft, rather than travelling through it.
        # Rotate about the carpus. The handle is the centre of a curled
        # grip, not the wrist joint. Preserve metacarpal length as the
        # fingers let go and carry their local frame with the palm.
        relax=1.-approach
        # Let the wrist turn a few degrees *about the handle*. Each side
        # yields a little under the load, especially just after lifting,
        # instead of fixing all four palms at the same rigid angle.
        pressure=grip*(.46+.35*rise+.11*walking*cos(2*pi*p-.67)
                       +.08*sin(.194*i+1.16*side+.57*sign))
        settle_turn=.108*pressure-.057*grip
        settle_turn+=grip*(.029*side*sign+.045*swing*side-.022*sin(2*pi*p+.48)*walking)
        drop_angle=1.21+.083*side-.047*sign
        pronation=1.22+.094*sign*side+.043*sin(.16*i+.719*side)
        orient=Quaternion(L,drop_angle*relax+settle_turn)@Quaternion(F,-side*pronation*relax)
        pf=orient@F
        pl=orient@L
        pz=orient@Z
        wrist=(idle-F*.019+Z*.058).lerp(target-F*.068+Z*.032,approach)
        wrist+=Z*(.093*approach*(1-settle))
        if grip>0.:
            # Anchor the carpus to the new grip frame during the turn.
            wrist+=(F-pf)*.068+(pz-Z)*.032
        hand=wrist+pf*.068-pz*.032
        # Preserve upper and lower arm lengths during the reach, before contact.
        if (wrist-sh).length>.532:
            limited=sh+(wrist-sh).normalized()*.532
            hand+=limited-wrist
            wrist=limited
        elbow=_ik(sh,wrist,-F+L*(side*.94)-Z*.31,.287,.249)
        # Pattern pieces share the armpit and gather into a turned hem.
        g.sleeve_side=side
        upper_sleeve(g,sh,elbow,wrist,L,coat,'66706c' if towel else 'baaa89',
                     .61*side+.31*sign,side-sign*.44)
        # One continuous skin surface from inside the rolled sleeve, round
        # the olecranon and through the forearm to the palm.
        fore=wrist-elbow
        path=[(elbow+(sh-elbow)*.269,.044,.047),(elbow+(sh-elbow)*.122,.043,.046),
              (elbow+(sh-elbow)*.036,.041,.046),(elbow,.042,.047)]
        path.extend((elbow+fore*t+L*side*offset,r,h) for t,r,h,offset in [
            (.058,.044,.047,.002),(.13,.046,.052,.005),(.20,.048,.054,.007),
            (.31,.047,.052,.005),(.42,.045,.048,.003),(.53,.039,.041,0),(.66,.033,.034,-.002),
            (.78,.031,.029,-.001),(.86,.030,.026,.001),(.92,.031,.027,.002),(.96,.032,.026,.002)])
        from grasp import attach
        path += [(wrist,.032,.025),(wrist.lerp(hand,.26)+pz*.009,.035,.023),
                 (wrist.lerp(hand,.48)+pz*.018,.039,.019),
                 (hand-pf*.025+pz*.034,.043,.016),
                 (hand-pf*.016+pz*.034,.044,.0135)]
        forearm(g,path,L,skin,side,sign,pl,pz,.54*grip+.46*pressure)
        attach(g,hand,pf,pl,pz,elbow,skin,side,sign,i,grip,1.-settle,relax,pressure)
    return g,chin,head,skin,coat

def _keys(o,i,loc,rot=None):
    o.location=loc;o.keyframe_insert(data_path='location',frame=BEGIN+i)
    if rot is not None:
        o.rotation_euler=rot;o.keyframe_insert(data_path='rotation_euler',frame=BEGIN+i)

def _man(sign,coll):
    # Absolute keys use one active interpolation interval at a time.
    label='東向搬運工' if sign==1 else '西向搬運工'
    # Match the crate at every sample. Interpolating alternate poses left the
    # hands several millimetres behind a nonlinear lift at the start and end.
    ts=range(END-BEGIN+1)
    for j,i in enumerate(ts):
        g,chin,att,skin,coat=_body(i,sign,j==0)
        pts=np.array(g.p,dtype='f')-np.array([PX,LINE,0],dtype='f')
        if not j:
            o=_make(label,pts.tolist(),g.f,g.c,coll,pigment=g.pigment,panels=g.panels,cuts=g.cuts)
            o['cloth_panels']=len(g.panels)
            from grasp import nail_plates,lift_field
            keratin=np.zeros(len(pts),'f')
            for _,start,stop in g.hands:
                keratin[start:stop]=lift_field(nail_plates())
            field=o.data.attributes.new('NailPlate','FLOAT','POINT')
            field.data.foreach_set('value',keratin)
            from knuckles import mark,creases
            mark(o.data,[(start,lift_field(creases())) for _,start,stop in g.hands])
            o.location=(PX,LINE,0)
            o['source_name']='碼頭・'+label
            def face():
                role='builder' if sign==1 else 'worker'
                from lifters import headwear
                headwear(geo,porters,role,skin,coat,sign)
            h=_legacy(label+'・頭',face,coll)
            h['freight_head']=1;h['chin']=(0.,0.,0.);h['heading']=0.
            h['source_name']='碼頭・頭'
            o.shape_key_add(name='Lift 000',from_mix=False)
            data=o.data.shape_keys;data.use_relative=False
            data.key_blocks[0].interpolation='KEY_LINEAR'
        else:
            shape=o.shape_key_add(name='Lift %03d'%i,from_mix=False)
            shape.data.foreach_set('co',pts.ravel());shape.interpolation='KEY_LINEAR'
        data.eval_time=data.key_blocks[-1].frame
        data.keyframe_insert('eval_time',frame=BEGIN+i)
        _keys(h,i,chin,att)
    return o,h

def _porter(o,pts):
    # Carry a shoulder pole west behind the loading team.  The baskets stay
    # rigid; the suspended load picks up a small angular lag at each footfall.
    x,y,z=pts.T
    leg=np.clip((.841-z)/.74,0,1)*np.clip((.48-np.abs(x))/.14,0,1)
    # The porter's hanging hand crosses hip height. Exclude its
    # vertices from the leg weight field and swing from the elbow.
    arm=slice(*o['free_arm'])
    leg[arm]=0.
    side=(y>.04)
    # Each basket rotates about its own lashing; the baskets retain their
    # circular section and the loads do not shear relative to the rope.
    suspended=(np.abs(x)>.57)&(z<np.where(x>0,1.21,1.31))
    stride=.54
    o.shape_key_add(name='Rest',from_mix=False)
    data=o.data.shape_keys
    data.use_relative=False
    times=[]
    for j in range(13):
        a=j/6
        d=o.shape_key_add(name='Gait %02d'%j,from_mix=False)
        d.interpolation='KEY_LINEAR'
        q=pts.copy()
        for k in range(2):
            u=(a+k)%2
            dx=stride*(u-.5-2*smooth(u-1))
            lift=max(0.,sin(pi*(u-1)))
            mask=leg*(side==bool(k))
            q[:,0]+=mask*(dx+(.024 if k==0 else -.086))-.102*lift*mask*(1-leg)*3
            q[:,2]+=mask*.093*lift
        theta=(.131*sin(pi*a-.29)-.041)*np.clip((1.125-z[arm])/.13,0.,1.)
        dx=x[arm]-.104
        dz=z[arm]-1.089
        q[arm,0]+=dx*(np.cos(theta)-1.)-dz*np.sin(theta)
        q[arm,2]+=dx*np.sin(theta)+dz*(np.cos(theta)-1.)
        q[:,2]+=(1-leg)*(-.008-.019*cos(2*pi*a))
        q[:,1]+=(1-leg)*.028*sin(pi*a)
        for end in (-1,1):
            mask=suspended&(x*end>0)
            angle=.051*sin(pi*a-.68+.14*end)+.011*sin(2*pi*a-.4)
            dx=x[mask]-.876*end
            dz=z[mask]-(1.206 if end>0 else 1.304)
            q[mask,0]+=dx*(cos(angle)-1)-dz*sin(angle)
            q[mask,2]+=dx*sin(angle)+dz*(cos(angle)-1)
        # Attenuate the sway at the waist. A slight twist brings the
        # unsupported shoulder forward with the opposite foot.
        twist=.063*sin(pi*a+.34)*np.clip((z-.85)/.27,0,1)
        twist[suspended]=.063*sin(pi*a+.34)
        qx=q[:,0].copy()
        q[:,0]=qx*np.cos(twist)-q[:,1]*np.sin(twist)
        q[:,1]=qx*np.sin(twist)+q[:,1]*np.cos(twist)
        d.data.foreach_set('co',q.ravel())
        times.append(d.frame)
    for j in (0,24):
        data.eval_time=times[j//2]
        data.keyframe_insert('eval_time',frame=960+j)
    keys=data.animation_data
    fc=keys.action.layers[0].strips[0].channelbag(keys.action_slot).fcurves[0]
    for k in fc.keyframe_points:k.interpolation='LINEAR'
    repeat=fc.modifiers.new(type='CYCLES')
    repeat.mode_before='NONE';repeat.cycles_after=7
    for j in (0,192):
        # The porter passes the left shoulder in the final strides and
        # appears between the men on set-down. Keep his original foot speed.
        _keys(o,960+j-BEGIN,(7.29-stride*j/12,-61.90,GROUND))
    # The movement belongs to the object's slot, independent of the
    # shape keys. Bezier ease here makes the stance foot drift on the dock.
    move=o.animation_data
    for fc in move.action.layers[0].strips[0].channelbag(move.action_slot).fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
        fc.update()
        if fc.array_index==0:
            assert abs(fc.evaluate(1052)-(7.29-stride*92/12))<1e-5

def _secondary(s):
    # The passing basket carrier follows a longer path in the lift shot.
    # All other quay figures use the same garment cuts as the street.
    from lifters import porter_mesh
    porter,=[o for o in s.objects if o.get('group_index')==235]
    _porter(porter,porter_mesh(porter))


def apply(scene):
    _init()
    if '碼頭鐵道・抬運' in bpy.data.collections:raise RuntimeError('Freight actors already installed')
    coll=bpy.data.collections.new('碼頭鐵道・抬運')
    scene.collection.children.link(coll)
    # Diffuse light bounced from the open quay in front of the warehouse.
    fill=bpy.data.lights.new('岸邊反射・碼頭',type='AREA')
    fill.energy=470.
    fill.shape='DISK';fill.size=6.0
    fill.color=(1.,.93,.85)
    bounce=bpy.data.objects.new('岸邊反射・碼頭',fill)
    coll.objects.link(bounce)
    bounce.location=(-1.8,-56.5,4.3)
    bounce.rotation_euler=(V((-2.,-60.,1.))-bounce.location).to_track_quat('-Z','Y').to_euler()
    _secondary(scene)
    # The old empty barrow on the centre line is parked beside the staging area.
    for o in scene.objects:
        if o.get('group_index',-1)==257:o.location.x+=2.03
    box=_legacy('榫板貨箱・雙耳鐵把',_crate,coll)
    timbers=_legacy('卸貨墊木',_supports,coll)
    timbers.location=(PX,LINE,GROUND)
    # In background mode the keyframe-insertion preference can be
    # ignored. Set authored samples explicitly on each saved action.
    for i in range(144):
        _keys(box,i,cargo(i))
    pair=[_man(s,coll) for s in (1,-1)]
    for block in [box]+[obj for body,head in pair for obj in (body.data.shape_keys,head)]:
        anim=block.animation_data
        for curve in anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves:
            for key in curve.keyframe_points:
                key.interpolation='LINEAR'
            curve.update()
    for obj in (box,timbers):
        mod=obj.modifiers.new('Edges worn smooth','BEVEL');mod.width=.0027;mod.segments=2
        mod.limit_method='ANGLE';mod.angle_limit=radians(36)
    scene.frame_set(scene.frame_current)
    print('Quay: two synchronised lifters, contact frames 1007–1112, six planted steps, %.2f m'%TRAVEL,flush=True)
