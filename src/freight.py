"""Two-man lift on the quay. Coordinates in metres, one Blender unit per metre.
Joints solved at equal times and saved as absolute shape keys. There are no
drivers, render-time Python callbacks or external caches in the delivered file.
"""
from math import sin, cos, pi, sqrt, atan2, radians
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
def dist(i):
    # Six short steps with finite acceleration/braking.
    q=clamp((i-37)/74)
    d=1/6
    if q<d:return TRAVEL*q*q/(2*d*(1-d))
    if q>1-d:return TRAVEL*(1-(1-q)**2/(2*d*(1-d)))
    return TRAVEL*(q-d/2)/(1-d)
def phase(i):return 6*clamp((i-37)/74)
def cargo(i):
    a=interval(i,22,39)-interval(i,109,127)
    b=interval(i,37,43)-interval(i,105,111)
    return (PX+dist(i),LINE+.012*b*sin(pi*phase(i)),GROUND+TRESTLE+LIFT*a+.013*b*cos(2*pi*phase(i)))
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
    # Widen the lower hem over the hairline and roll the upper edge.
    text=text.replace('(-.023,.082,.096,0,.002),(.001,.089,.098,0,.002)',
                      '(-.023,.089,.105,0,.001),(-.021,.091,.107,0,.001),(-.015,.090,.106,0,.001),(.001,.091,.105,0,.002)')
    text=text.replace("(.011,.084,.098,0,.004)],'ded8c7',F,15,.02)",
                      "(.009,.09,.102,0,.003),(.011,.086,.099,0,.004)],'ded8c7',F,28,.008)")
    sys.modules['_freight_geo']=geo
    try:exec(compile(text,str(src/'people.py'),'exec'),porters.__dict__)
    finally:del sys.modules['_freight_geo']

def _material(key):
    return next(m for m in bpy.data.materials if m.name.startswith('%02d '%geo.mats.index(key)))

def _make(name,points,faces,codes,coll,smooth=True):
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

def _crate():
    b,rod=geo.box,geo.rod
    rng=Random(119)
    dark='51432e';iron='46443a';wood='996b3f'
    def plank(): return rng.choice(['97693f','b58952','a07445','976e47','af8254'])
    # Slatted sides, framed ends and through-bolted iron grips.
    for s in [-1,1]:
        for j in range(5):
            b((0,s*.283,.047+j*.092),(.979,.034,.089),plank(),'wood')
            b((s*.488,0,.047+j*.092),(.03,.532,.089),plank(),'wood')
        for j in range(5):b((0,.108*(j-2),.463 if s>0 else .012),(.987,.104,.022),plank(),'wood')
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
            rod((s*.605,u*.09,GRIP),(s*.605,u*.285,GRIP),.017,dark,'wood',16)
        # No documented consignee or shipping mark. Reuse these seven
        # prisms for short, irregular streaks along the plank grain.
        for x,xx,z in ((-.25,-.074,.073),(.083,.291,.152),(-.23,.114,.212),(-.083,.243,.407)):
            geo.beam((x,s*.3002,z),(xx,s*.3002,z+.002),.0009,.0023,'896338','wood')
        for x,z,w in ((.19,.104,.085),(-.125,.314,.184),(.048,.35,.115)):
            b((x,s*.3002,z),(w,.0009,.002),'91673d','wood')
        for x in (-.328,.328):
            b((x,s*.326,.238),(.027,.007,.465),iron,'metal')
            b((x,0,.477),(.027,.656,.006),iron,'metal')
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
    def join(self,pts,n,rings,c,k):
        base=len(self.p);self.p.extend(pts)
        if not self.first:return
        for i in range(rings-1):
            for j in range(n):
                a=base+i*n+j;b=base+i*n+(j+1)%n
                self.f.append((a,b,b+n,a+n))
        self.f.append(tuple(range(base+n-1,base-1,-1)))
        self.f.append(tuple(range(base+n*(rings-1),base+n*rings)))
        self.c.extend([(k,c)]*((rings-1)*n+2))
    def tube(self,a,b,c,profile,k='skin',n=16,axis=None,fold=0,phase=0):
        d=b-a;unit=d.normalized()
        axis=axis if axis is not None else Y
        u=(axis-unit*axis.dot(unit)).normalized()
        v=unit.cross(u)
        points=[]
        for i,q in enumerate(profile):
            t,r=q[:2];h=r if len(q)==2 else q[2]
            center=a+d*t
            for j in range(n):
                theta=j*2*pi/n
                fac=1+fold*(sin(theta*5+phase+i*.47)+.36*cos(theta*9+i*1.27+phase))
                points.append(center+(u*(r*cos(theta))+v*(h*sin(theta)))*fac)
        self.join(points,n,len(profile),c,k)
    def sweep(self,path,axis,c,k,n=16,fold=0.):
        # Each ring follows the tangent half-way between adjoining bones.
        xyz=[]
        tangents=[(b[0]-a[0]).normalized() for a,b in zip(path,path[1:])]
        for j,row in enumerate(path):
            center,r=row[:2];h=r if len(row)==2 else row[2]
            t=(tangents[max(0,j-1)]+tangents[min(j,len(tangents)-1)]).normalized()
            u=(axis-t*axis.dot(t)).normalized()
            v=t.cross(u)
            for l in range(n):
                a=l*2*pi/n
                xyz.append(center+(u*(r*cos(a))+v*(h*sin(a)))*(1+fold*(sin(5*a+.7*j)+.6*sin(9*a-j))))
        self.join(xyz,n,len(path),c,k)
    def cord(self,a,b,r,c,k='fabric',axis=None,n=7):
        self.tube(a,b,c,[(0,r),(1,r)],k,n,axis)
    def oval(self,o,x,y,z,c,k='skin',a=None,b=None,n=15):
        a=a if a is not None else X;b=b if b is not None else Y
        d=a.cross(b)
        prof=[(-.99,.1),(-.81,.59),(-.4,.916),(0,1),(.4,.916),(.81,.59),(.99,.1)]
        self.tube(o,o+d*z,c,[(t,x*r,y*r) for t,r in prof],k,n,a)

def _ankle(p,leader):
    j=0 if leader else 1
    x=0.;z=0.;tilt=0.
    for k in range(j,6,2):
        q=clamp(p-k)
        if q<=0:break
        x+=(TRAVEL*min(5,k+1)/5-x)*smooth(q)
        z=.088*sin(pi*q)**1.65
        tilt=.195*sin(2*pi*q)
    return x,z,tilt

def _torso(g,p,h,L,F,U,coat,skin,xr,frame,towel):
    # Anatomical cross sections through belt, ribcage, scapulae and collar.
    points=[]
    profile=[(-.042,.143,.107),(-.015,.164,.109),(.026,.161,.104),(.092,.149,.112),(.133,.148,.112),(.164,.148,.114)]
    g.tube(p,p+U,'403933' if towel else '353630',profile,'fabric',26,L,.024,.51)
    prof=[(.096,.148,.11),(.102,.152,.118),(.12,.151,.116),(.129,.158,.123),(.135,.155,.121),(.158,.145,.106),
          (.172,.145,.112),(.224,.154,.117),(.237,.16,.117),(.241,.164,.122),(.272,.166,.117),(.31,.18,.124),
          (.354,.191,.128),(.407,.199,.119),(.456,.202,.104),(.482,.18,.089),(.497,.14,.083),(.522,.07,.064)]
    g.tube(p,p+U,coat,prof,'fabric',36,L,.018,xr)
    g.tube(p,p+U,'644531',[(.113,.158,.125),(.117,.165,.128),(.144,.164,.129),(.15,.158,.123)],'fabric',26,L,.01)
    g.tube(p+U*.486,h+.021*U,skin,[(0,.068),(.45,.059),(.97,.053),(1.25,.045)],'skin',20,L)
    def chest(t,lat,off=.005):
        for (z0,b0,d0),(z1,b1,d1) in zip(prof,prof[1:]):
            if t<=z1:
                f=clamp((t-z0)/(z1-z0));r=b0+(b1-b0)*f;dep=d0+(d1-d0)*f
                return p+U*t+L*lat+F*(dep*sqrt(max(.001,1-(lat/r)**2))+off)
        return p+U*t+L*lat+F*.065
    for j in range(5):
        g.oval(chest(.19+.058*j,0,.007),.006,.008,.008,'8c7450','wood',F,L,8)
    for a,b in zip(prof[5:-1],prof[6:]):
        g.cord(chest(a[0],-.009),chest(b[0],-.009),.003,'897d65','fabric',axis=L,n=5)
    for side in (-1,1):
        # Loose woven towel ends and collar form a small overhang over the tunic.
        path=[]
        for i in range(7):
            t=i/6
            path.append(chest(.512-t*.108,side*(.057+.025*sin(t*pi)-t*.049),.011))
        for a,b in zip(path,path[1:]):
            g.tube(a,b,'dfd7bd' if towel else '49483f',[(-.05,.017,.008),(1.07,.017,.008)],'fabric',8,L)
        path=[]
        for i in range(9):
            t=i/8;z=.518-t*(.235+.036*side)
            path.append(chest(z,side*(.065+.015*sin(t*3)),.018+t*t*(.017+.015*sin(frame*.18+side))))
        if towel or side==1:
            for a,b in zip(path,path[1:]):
                g.tube(a,b,'dbd0b7' if towel else 'beb49e',[(-.07,.03,.009),(1.08,.03,.009)],'fabric',8,L,.026)

def _foot(g,base,front,lateral,up,skin):
    # Sandal sole is flat in the support phase. Centre and thickness define ground contact.
    sole=[]
    for z,w in [(0,.91),(.003,1),(.015,1),(.02,.98)]:
        for k in range(24):
            a=k*2*pi/24
            sole.append(base+up*z+front*(.055+.122*cos(a)*w)+lateral*(.049*(1+.105*cos(a))*sin(a)*w))
    g.join(sole,24,4,'684429','wood')
    g.oval(base+up*.053+front*.05,.104,.045,.034,skin,'skin',front,lateral)
    g.oval(base+up*.078-front*.008,.046,.037,.055,skin,'skin',front,lateral)
    for j in range(5):
        g.oval(base+up*.042+front*(.15-.0025*j)+lateral*(.0168*(j-2)),.019,.008,.012,skin,'skin',front,lateral,8)
    for k in (-1,1):
        g.cord(base+front*.03+up*.02+lateral*(.043*k),base+front*.093+up*.083,.011,'493929','fabric',axis=front)
        g.cord(base+front*.093+up*.083,base+front*.134+up*.042,.01,'493929','fabric',axis=lateral)

def _body(i,sign,first,background=False):
    g=Geometry(first)
    F=sign*X; L=sign*Y
    towel=(sign==1)
    skin='b7774f' if towel else 'ba8359'
    coat='5b6870' if towel else 'd8cfb5'
    slacks='4f5042' if towel else '3a4142'
    cuff='5f5c4d' if towel else '4d5453'
    a=i+(0 if sign>0 else .65)
    p=phase(a)
    # Load path, crouch and grip hand-off have separate timing.
    rise=interval(i,22,39)-interval(i,109,127)
    weight=interval(a,2,19)-interval(a,129,143)
    squat=clamp(weight-rise)
    grip=interval(a,0,19)-interval(a,129,143)
    walking=interval(a,36,45)-interval(a,103,111)
    swing=sin(pi*p)
    cargoCentre=V(cargo(i))
    centres=[]
    for side in (-1,1):
        fx,fz,tilt=_ankle(p,side==(1 if towel else -1))
        splay=Quaternion(Z,side*.088)
        forward=Quaternion(L,sign*tilt)@(splay@F)
        lateral=splay@L;up=forward.cross(lateral).normalized()
        base=V((PX+fx-sign*OFFSET,LINE+side*sign*.119,GROUND+fz))
        centres.append((side,base+.083*up,base,forward,lateral,up))
    root=cargoCentre.copy();root.z=GROUND
    root-=F*(OFFSET+.158*squat)
    root+=Y*((-.034 if towel else .034)*sign*swing)
    extension=max(abs(ank.x-root.x) for side,ank,*_ in centres)
    hiph=.083+sqrt(max(0,.767**2-extension*extension))
    hip=root+Z*(hiph-.30*squat+.007*cos(a*.098+sign))
    bodyTilt=(.042+.080*weight+.58*squat+.014*sin(2*pi*p)*walking)
    U=F*sin(bodyTilt)+Z*cos(bodyTilt)
    f=F*cos(bodyTilt)-Z*sin(bodyTilt)
    # Each shin and thigh has a fixed IK length; asymmetry includes sideward knee clearance.
    for side,ankle,base,forward,lateral,up in centres:
        pelvis=hip+L*(side*.084)
        knee=_ik(pelvis,ankle,F+L*side*(.08+.38*squat),.401,.374)
        _foot(g,base,forward,lateral,up,skin)
        g.tube(ankle,knee,skin,[(-.082,.032),(.01,.033),(.09,.034),(.22,.036),(.47,.053),(.62,.061),(.81,.055),(1.08,.051)],'skin',18,L)
        n=.50+.051*side+.029*sign
        shin=knee-ankle; thigh=pelvis-knee
        path=[(ankle+t*shin,r) for t,r in [(n,.074),(n+.09,.082),(n+.125,.074),(.83,.075),(.9,.077)]]
        path.extend([(knee-.03*shin+.006*thigh,.079,.081),(knee-.006*shin+.03*thigh,.08,.082)])
        path.extend((knee+t*thigh,r) for t,r in [(.095,.079),(.155,.078),(.19,.083),(.233,.081),
                     (.36,.085),(.51,.091),(.72,.097),(.88,.093),(.98,.088),(1.08,.086),(1.18,.076)])
        g.sweep(path,L,slacks,'fabric',28,.024)
        g.tube(ankle,knee,cuff,[(n-.012,.078),(n,.082),(n+.072,.086),(n+.095,.079)],'fabric',22,L,.028)
    chin=hip+U*.567+f*(.059+.018*squat)
    _torso(g,hip,chin,L,f,U,coat,skin,sign,i,towel)
    # Head compensates for trunk pitch. The backward walker checks the landing.
    yaw=sign*pi/2 + (-.11 if towel else .19)
    yaw+=(.05*sin(i*.082)+.38*interval(i,50,66)-.38*interval(i,80,95))*(1 if towel else -1)
    tilt=.115+.39*squat+.15*(1-interval(i,28,42)+interval(i,104,114))+.014*sin(i*.108)
    head=Euler((tilt,sign*.024*sin(i*.072),yaw),'XYZ')
    for side in [-1,1]:
        sh=hip+U*(.437+.007*side*sin(i*.12))+L*(side*.169)+f*.017
        target=cargoCentre-F*.605+L*(side*.19)+Z*GRIP
        idle=sh+F*.112+L*(side*.083)-Z*.558
        hand=idle.lerp(target,grip)
        wrist=hand-F*(.021+.033*grip)+Z*(.059-.023*grip)
        # Preserve upper and lower arm lengths during the reach, before contact.
        if (wrist-sh).length>.532:
            limited=sh+(wrist-sh).normalized()*.532
            hand+=limited-wrist
            wrist=limited
        elbow=_ik(sh,wrist,-F+L*(side*.49)-Z*.43,.287,.249)
        g.oval(sh,.077,.072,.071,coat,'fabric',f,L)
        g.tube(sh,elbow,coat,[(-.16,.06),(-.04,.074),(.07,.08),(.31,.073),(.43,.071),(.473,.075),(.59,.067),
                              (.70,.068),(.78,.075),(.85,.068),(.92,.065),(1.02,.063),(1.06,.059)],'fabric',24,L,.034,side*.5)
        g.tube(sh,elbow,'777b76' if towel else 'c5baa2',[(.86,.066),(.88,.071),(.939,.069),(.978,.071),(.991,.064)],'fabric',20,L,.02)
        g.oval(elbow,.049,.048,.049,skin,'skin',F,L)
        fore=wrist-elbow
        path=[(elbow+fore*t,r) for t,r in [(-.074,.043),(.09,.048),(.209,.052),(.28,.051),
              (.42,.047),(.52,.046),(.75,.036),(.86,.032),(.94,.031)]]
        # Palm and wrist share their surface. The rounded palm turns over
        # the axle with a separate pad under the thumb bridging the web.
        path += [(wrist,.032,.028),(wrist.lerp(hand,.34)+Z*.009,.036,.026),
                 (hand-F*.018+Z*.026,.041,.022),(hand-F*.005+Z*.028,.042,.017),
                 (hand+F*.003+Z*.027,.039,.012),(hand+F*.008+Z*.027,.033,.005),
                 (hand+F*.01+Z*.026,.029,.0015)]
        g.sweep(path,L,skin,'skin',24)
        inner=-side*L
        g.oval(hand-F*.022+Z*.014+inner*.017,.021,.025,.023,skin,'skin',F,L,18)
        for j in range(4):
            # Curl the four fingers independently from knuckle to fingertip,
            # following the 17 mm radius of the hardwood grip.
            center=hand+inner*((1.5-j)*.020)
            scale=(1.,1.03,.96,.84)[j]
            reach=(1.,1.06,.95,.84)[j]
            curled=[(-.009,.028,.0105),(.001,.029,.011),(.010,.026,.0105),
                    (.019,.019,.0097),(.025,.010,.010),(.026,-.001,.0092),
                    (.024,-.011,.0092),(.018,-.019,.009),(.009,-.024,.0087),
                    (.001,-.025,.0076),(-.004,-.025,.004),(-.005,-.025,.0018)]
            path=[]
            for m,(x,z,r) in enumerate(curled):
                u=m/(len(curled)-1)
                q=clamp((u-.29)/.71)*(1-grip)
                far=x*(1-q)+(.019+.004*sin(pi*u))*q
                dep=z*(1-q)+(.022-.076*u)*q
                path.append((center+F*far+Z*(dep*reach),r*scale))
            g.sweep(path,L,skin,'skin',12)
        thumb=[(-.04,.022,.017,.013),(-.033,.021,.028,.016),(-.028,.009,.036,.014),
               (-.027,-.002,.038,.013),(-.024,-.012,.04,.012),(-.016,-.021,.042,.0115),
               (-.009,-.024,.042,.010),(-.004,-.024,.042,.007),(-.002,-.024,.042,.002)]
        g.sweep([(hand+F*x+Z*z+inner*w,r) for x,z,w,r in thumb],L,skin,'skin',14)
    return g,chin,head,skin,coat

def _keys(o,i,loc,rot=None):
    o.location=loc;o.keyframe_insert(data_path='location',frame=BEGIN+i)
    if rot is not None:
        o.rotation_euler=rot;o.keyframe_insert(data_path='rotation_euler',frame=BEGIN+i)

def _man(sign,coll):
    # Absolute keys use one active interpolation interval at a time.
    label='東向搬運工' if sign==1 else '西向搬運工'
    ts=sorted(set(range(0,144,2))|{19,22,37,39,109,111,127,129,143})
    for j,i in enumerate(ts):
        g,chin,att,skin,coat=_body(i,sign,j==0)
        pts=np.array(g.p,dtype='f')-np.array([PX,LINE,0],dtype='f')
        if not j:
            o=_make(label,pts.tolist(),g.f,g.c,coll)
            o.location=(PX,LINE,0)
            o['source_name']='碼頭・'+label
            def face():
                role='builder' if sign==1 else 'worker'
                porters._face(role,Random(223+sign),skin,'towel' if sign==1 else 'quay',coat)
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
    side=(y>.04)
    pole=np.clip((np.abs(x)-.45)/.19,0,1)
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
        q[:,2]+=(1-leg)*(-.008-.019*cos(2*pi*a))
        q[:,1]+=(1-leg)*.028*sin(pi*a)
        q[:,0]+=pole*np.clip(1.34-z,0,1)*.057*sin(pi*a-.69)
        d.data.foreach_set('co',q.ravel())
        times.append(d.frame)
    for j in (0,24):
        data.eval_time=times[j//2]
        data.keyframe_insert('eval_time',frame=960+j)
    fc=data.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0]
    for k in fc.keyframe_points:k.interpolation='LINEAR'
    repeat=fc.modifiers.new(type='CYCLES')
    repeat.mode_before='NONE';repeat.cycles_after=7
    for j in (0,192):
        _keys(o,960+j-BEGIN,(3.58-stride*j/12,-61.90,GROUND))
    for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'

def _secondary(s):
    # Small changes in balance and attention for distant people in contact with the ground.
    for o in list(s.objects):
        if o.type!='MESH':continue
        tag=o.get('source_name','')
        if not tag.startswith('人物・') or o.location.y>=-50:continue
        idx=o['group_index']
        # Keep the tracks open to the two portsmen and the existing barrow.
        if idx==234:o.location.x=-5.63

        if idx==233:o.location.x-=.44
        n=len(o.data.vertices);pts=np.empty(3*n,dtype='f')
        o.data.vertices.foreach_get('co',pts);pts=pts.reshape(-1,3)
        if o.data.shape_keys:continue
        if idx==235:
            _porter(o,pts)
            continue
        o.shape_key_add(name='Rest',from_mix=False)
        wt=np.clip((pts[:,2]-.55)/.91,0,1)
        for j in range(2):
            d=o.shape_key_add(name=('Shift','Attend')[j],from_mix=False)
            new=pts.copy()
            if j==0:
                new[:,0]+=wt*.038*sin(idx*4.9);new[:,1]+=wt*.031*cos(idx*4.9);new[:,2]-=wt*.012
            else:
                c=np.clip((pts[:,2]-1.18)/.26,0,1)*.24
                x,y=pts[:,0],pts[:,1]
                new[:,0]=x*np.cos(c)-y*np.sin(c)
                new[:,1]=x*np.sin(c)+y*np.cos(c)
            d.data.foreach_set('co',new.ravel())
            for frame in range(-25+idx%29,1472,17+j*8):
                d.value=.5+.48*sin(frame*.067+idx*5+j)
                d.keyframe_insert('value',frame=frame)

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
    for i in range(144):_keys(box,i,cargo(i))
    old=bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    try:
        pair=[_man(s,coll) for s in (1,-1)]
    finally:
        bpy.context.preferences.edit.keyframe_new_interpolation_type=old
    for obj in (box,timbers):
        mod=obj.modifiers.new('Edges worn smooth','BEVEL');mod.width=.0027;mod.segments=2
        mod.limit_method='ANGLE';mod.angle_limit=radians(36)
    scene.frame_set(scene.frame_current)
    print('Quay: two synchronised lifters, contact frames 1007–1112, six planted steps, %.2f m'%TRAVEL,flush=True)
