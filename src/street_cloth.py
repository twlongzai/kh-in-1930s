"""Sewn street clothes, fingers and period shoes for the existing walk cycles.

All pieces are generated at rest in actor-local metres. They join the original
actor mesh before posing. The source head and its attachment remain unchanged.
Part boundaries are regenerated from the same patterns in the validation pass.
"""
from math import sin, cos, pi, tau
from functools import lru_cache
import numpy as np

# Silhouettes that exceed 400 pixels in the five street shots get denser
# cross sections. No runtime switching, even on a cut.
NEAR = {64, 79, 80, 136, 66, 67, 68, 69, 70, 71, 72, 75, 83, 84, 85, 138, 140, 141, 143, 145, 146, 147, 148, 167, 170, 171, 172, 173, 175, 176}
SUITS = {'clerk', 'doctor', 'teacher', 'gentry', 'lawyer', 'writer', 'official'}
INK = np.array([41, 34, 30])
LINEN = np.array([231, 222, 203])
BRASS = np.array([164, 126, 72])


def yoke_origin(d):
    # Match the flexed bamboo in basketry.load.
    t=-.35/.975
    return np.array([.137+.00082*sin(4*t),d['lean']-.35,d['sh']+.046-.082*t*t])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.e-12)


def bag_frame(d):
    """Anchor the handle between the fingertips and opposing thumb."""
    size=.857 if d['skirt'] else .935
    forward=unit(np.array([.229+.027*sin(2*d["seed"]),0.,-1.]))
    across=np.array([0.,1.,0.])
    dorsal=np.cross(forward,across)
    wrist=np.asarray(d["arm1"]["wrist"])
    return wrist+size*(.068*forward-.032*dorsal),forward,across,dorsal,size


def linen_wrist(points,arm):
    """Fit the proximal carpus inside a dress shirt when the hand bends."""
    from handmesh import palm
    from grasp import ease
    axis=unit(np.subtract(arm['wrist'],arm['elbow']))
    local=points-arm['wrist']
    reach=local@axis
    radial=local-reach[:,None]*axis
    r=np.linalg.norm(radial,axis=1).clip(1e-6)
    weight=ease((.067-palm()[0][:,1])/.017)*ease((.024-reach)/.017)
    # Preserve the natural flattened oval and ease off over the palm.
    # Leave the gripping fingers, the book and the handle stationary.
    tight=r-.0296
    shift=.0064*np.tanh(.5*(tight+np.hypot(tight,.004))/.0064)
    return points-radial*(weight*shift/r)[:,None]


def skin_basis(axis):
    """Basis for a sweep, avoiding unstable poles along the principal axis."""
    a = np.array([1., 0., 0.]) if abs(axis[0]) < .89 else np.array([0., 1., 0.])
    v = unit(np.cross(axis, a))
    return np.cross(v, axis), v


def profile_value(q,levels,widths):
    """Monotone Hermite profile with a shared tangent at every cloth ring."""
    slopes=np.diff(widths)/np.diff(levels)
    same=slopes[:-1]*slopes[1:]>0.
    tangent=np.divide(2.*slopes[:-1]*slopes[1:],slopes[:-1]+slopes[1:],
                      out=np.zeros(len(same)),where=same)
    m=np.r_[slopes[0],tangent,slopes[-1]]
    k=np.clip(np.searchsorted(levels,q)-1,0,len(slopes)-1)
    span=levels[k+1]-levels[k]
    t=np.clip((q-levels[k])/span,0.,1.)
    return (widths[k]+(widths[k+1]-widths[k])*t*t*(3.-2.*t)+
            span*(m[k]*t*(1.-t)**2-m[k+1]*t*t*(1.-t)))


def wave(x):
    """An asymmetric gathered fold with a narrower shadow under the ridge."""
    return np.exp(-x*x) - .78*np.exp(-((x+1.32)/.76)**2)


def turned_edges(face,depth):
    """Fold a collar or lapel back on itself around both long edges."""
    across=np.gradient(face,axis=1)
    along=unit(np.gradient(face,axis=0))
    normal=unit(np.cross(across,along))
    if normal[:,:,1].mean()<0.:normal=-normal
    radius=.5*depth*normal[:,:,1:2]
    back=face+2.*radius*normal
    angle=np.arange(1,5)[None,:,None]*pi/5.
    def lip(j,sign):
        up=along[:,j]
        out=across[:,j]*sign
        out=unit(out-up*(out*up).sum(axis=-1,keepdims=True))
        turn=np.sin(angle)*out[:,None]+(1.-np.cos(angle))*normal[:,j,None]
        return face[:,j,None]+radius[:,j,None]*turn
    left,right=lip(0,-1.),lip(-1,1.)
    return np.concatenate((left[:,1::-1],face,right,back[:,::-1],left[:,3:1:-1]),axis=1)


@lru_cache(None)
def topology(m, n, closed, cap):
    a = np.arange(m*n, dtype='i').reshape(m,n)[:-1]
    b = np.roll(a,-1,axis=1)
    if not closed:
        a, b = a[:,:-1], b[:,:-1]
    faces = np.stack((a,b,b+n,a,b+n,a+n),axis=-1).reshape(-1,3)
    if cap:
        c = np.arange(1,n-1,dtype='i')
        bottom = np.stack((0*c,c+1,c),axis=-1)
        faces = np.vstack((faces,bottom,bottom[:,::-1]+n*(m-1)))
    return faces


def sweep(line,radii,n=7):
    line = np.array(line,dtype=float)
    tangents = unit(np.gradient(line,axis=0))
    # Parallel-transport the first binormal around bent knuckles.
    normal, _ = skin_basis(tangents[0])
    u = np.empty_like(tangents)
    for j,t in enumerate(tangents):
        normal = unit(normal - normal.dot(t)*t)
        u[j] = normal
    v = np.cross(tangents,u)
    angles = np.arange(n)*tau/n
    return line[:,None,:] + np.asarray(radii).reshape(-1,1,1)*(
        u[:,None]*np.cos(angles)[:,None]+v[:,None]*np.sin(angles)[:,None])


class Pattern:
    def __init__(self,i,d,source):
        self.d = d
        self.high = i in NEAR or 226 <= i <= 254
        self.src = source
        self.sections = []
        self.fcount = self.vcount = 0
        self.traces = []
        self.hand_fields=[]
        self.shirt_cuffs={}
        self.pole_shirt=i==72 and d['role']=='porter' and d['carrier'] and d['arm1']['holding']
        self.close_clerk=i==141
        self.trouser_panels={} if self.close_clerk else None
        self.armholes={}
        self.joints={}
        self.yokes={}
        self.flanks={}
        self.fitted=d['manual'] or d['role'] in SUITS or d['role'] in ('lady','merchant','student','police')
        self.parts = {k:(a,b) for (k,a),(_,b) in
                      zip(d['regions'],d['regions'][1:]+[['end',d['tris']]])}
        self.coat = self.colour('arm1')
        if d.get('quay'):
            # Break the run of pale shirts along the siding. Keep the porter
            # in light cotton, with a dark overshirt for the railwayman.
            dyes={226:(164,143,116),228:(70,89,101),229:(180,175,155),
                  230:(145,149,137),234:(113,120,128),237:(161,145,139),
                  242:(127,143,151),246:(170,154,130),250:(105,115,122)}
            if i in dyes and d['manual']:
                self.coat=np.array(dyes[i],dtype=float)
        self.skin = self.colour('neck')*np.array([.957,.901,.866])
        self.pants = self.colour('body')
        self.seed = d['seed']*.61
        self.suit = d['role'] in SUITS

    def colour(self,name):
        if self.src is None:
            return LINEN
        return self.src['tint'][self.parts[name][0],0,:3]

    def keep(self,key,skip=0,length=None):
        lo,hi = self.parts[key]
        lo += skip
        if length is not None:
            hi=lo+length
        if self.src is not None:
            s = self.src
            idx,remap = np.unique(s['faces'][lo:hi],return_inverse=True)
            self.sections.append((s['co'][idx],remap.reshape(-1,3).astype('i')+self.vcount,
                                  s['slot'][lo:hi],s['tint'][lo:hi],s['uv'][lo:hi]))
            self.vcount += len(idx)
        self.fcount += hi-lo

    def sheet(self,xyz,tone,kind='cloth',closed=True,cap=True,armholes=False,folded=False,knee=None):
        m,n,_ = xyz.shape
        faces = topology(m,n,closed,cap and not folded)
        if knee is not None:
            # Move the ankle cap before the tube so it follows the shin.
            # Both pose regions share the same ring of vertices at the knee.
            assert cap and closed and not (folded or armholes) and 0<knee<m-1
            end=2*n*(m-1)
            faces=np.vstack((faces[end:end+n-2],faces[:end],faces[end+n-2:]))
            self.traces[-1][1]=self.fcount+(n-2)+2*n*knee
        if folded:
            # Close a pleated hem across its own thickness, pairing
            # corresponding points on the front and back of the towel.
            assert n%2==0 and cap and closed
            j=np.arange(n//2-1,dtype='i')
            edge=np.stack((j,n-1-j,n-2-j,j,n-2-j,j+1),axis=-1).reshape(-1,3)
            faces=np.vstack((faces,edge,edge[:,::-1]+n*(m-1)))
        if armholes:
            from tailoring import openings
            keep,rims=openings(xyz,self.d['sh'])
            faces=faces[keep]
            used=np.unique(faces)
            for side,(ids,support) in rims.items():
                self.yokes[side]=np.searchsorted(used,support)+self.vcount
                self.armholes[side]=[np.searchsorted(used,ids)+self.vcount,None]
        self.fcount += len(faces)
        if self.src is None:
            return
        p = xyz.reshape(-1,3)
        slot = np.full(len(faces), self.src[kind], dtype='i')
        tint = np.ones((len(faces),3,4),dtype='f')
        tone = np.asarray(tone)
        tint[:,:,:3] = tone if tone.ndim==1 else tone.reshape(-1,3)[faces]
        # Coherent unwrapped grain. Unroll the seam of each cylinder only
        # on the face that crosses it, preserving shared shading normals.
        centres = xyz.mean(axis=1)
        v = np.r_[0.,np.linalg.norm(np.diff(centres,axis=0),axis=1).cumsum()]
        if np.ptp(v)<.00001:
            v = np.arange(m)*.009
        arc = np.linalg.norm(xyz-np.roll(xyz,1,axis=1),axis=2).sum(axis=1).mean()
        u = (faces%n).astype('f')/n
        if closed:
            u[(np.ptp(u,axis=1)>.75)[:,None] & (u<.5)] += 1.
        uv = np.stack((arc*u,v[faces//n]),axis=-1)/.59
        if kind=='bamboo':
            # Both sides of a split pole and each individual splint use
            # a continuous sliver of grain between two board joints.
            uv[:,:,0]=.298+min(.074,arc/.77)*u
            uv[:,:,1]=v[faces//n]/.924+.193*np.sin(self.seed*.92+arc*1.89)

        if armholes:
            # The last few rings turn sharply inward at the shoulder. A
            # vertical projection would stretch a thread across the whole
            # yoke. Measure the travel of each warp thread on the surface.
            heights=centres[:,2]
            blend=np.clip((heights-self.d['sh']+.115)/.086,0.,1.)
            blend=blend*blend*(3.-2.*blend)
            step=np.linalg.norm(np.diff(xyz,axis=0),axis=-1)
            rise=np.diff(v)[:,None]
            step=rise+blend[1:,None]*(step-rise)
            distance=np.vstack((np.zeros(n),step.cumsum(axis=0)))
            uv[:,:,1]=distance.ravel()[faces]/.59
            # Lay out front and back from their centre lines. Allow the
            # two cloth panels to take up slack separately at the armhole.
            lengths=np.linalg.norm(np.roll(xyz,-1,axis=1)-xyz,axis=2)
            run=np.column_stack((np.zeros(m),lengths.cumsum(axis=1)))
            col=np.rint(n*u).astype(int)
            row=faces//n
            middle=np.where(col.mean(axis=1)[:,None]<n/2,n//4,3*n//4)
            bias=run[row,col]-run[row,middle]-(col-middle)*arc/n
            uv[:,:,0]+=.41*blend[row]*bias/.59
            p=p[used]
            self.bodice=p
            self.bodice_start=self.vcount
            faces=np.searchsorted(used,faces)
        self.sections.append((p,faces+self.vcount,slot,tint,uv))
        self.vcount += len(p)

    def cord(self,line,r,tone,kind='cloth',n=6):
        if self.src is None:
            self.fcount += len(topology(len(line),n,True,True))
        else:
            self.sheet(sweep(line,r,n),tone,kind)

    def front_piece(self,name,xyz,tone,doubled=True,winding=1):
        start=self.fcount
        self.sheet(xyz[:,::winding],tone,closed=doubled,cap=doubled,folded=self.close_clerk and doubled)
        if not self.close_clerk:return
        self.front_panels[name]=slice(start,self.fcount)
        if self.src is None:return
        # Cut the grain on the plane of each pattern. Unrolling as a tube
        # would squeeze a full row of threads into the very tip of a collar.
        panel=xyz[:,:xyz.shape[1]//2] if doubled else xyz
        across=(panel[:,-1]-panel[:,0]).mean(axis=0)
        along=(panel[-1]-panel[0]).mean(axis=0)
        normal=unit(np.cross(across,along))
        if normal[1]>0.:normal=-normal
        weft=unit(np.cross([0.,0.,1.],normal))
        warp=np.cross(normal,weft)
        p,faces,_,_,uv=self.sections[-1]
        flat=(xyz-p.mean(axis=0))@np.stack((weft,warp)).T
        n=xyz.shape[1]
        ids=faces-(self.vcount-len(p))
        if winding<0:ids+=n-1-2*(ids%n)
        mapped=flat.reshape(-1,2)[ids]
        if doubled:
            # Roll the weave over the four lip columns to the reverse.
            # The UV seam belongs underneath the pressed edge.
            for edge,step in ((2,-1),(n//2-3,1)):
                cols=(edge+step*np.arange(6))%n
                tangent=unit(np.gradient(flat[:,edge],axis=0))
                out=tangent[:,::-1]*[1.,-1.]
                if np.sum(out*(flat[:,edge]-flat[:,edge-step]))<0.:out=-out
                span=np.linalg.norm(np.diff(xyz[:,cols],axis=1),axis=2)
                flat[:,cols[1:]]=flat[:,edge,None]+out[:,None]*span.cumsum(axis=1)[...,None]
                turn=np.isin(ids%n,cols[1:-1]).any(axis=1)
                mapped[turn]=flat.reshape(-1,2)[ids[turn]]
        uv[:]=(mapped+.112)/.59

    @staticmethod
    def follow_instep(control,upper):
        """Raise the centreline of each strap over the measured instep."""
        m,n,_=upper.shape
        tri=upper.reshape(-1,3)[topology(m,n,True,False)]
        a=tri[:,0]
        u,v=tri[:,1]-a,tri[:,2]-a
        det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        det=np.where(abs(det)>1.e-10,det,1.e-10)
        for j,p in enumerate(control):
            d=p-a
            t=(d[:,0]*v[:,1]-d[:,1]*v[:,0])/det
            r=(d[:,1]*u[:,0]-d[:,0]*u[:,1])/det
            hit=(t>=0.)&(r>=0.)&(r+t<=1.)
            if hit.any() and j>1:
                z=a[:,2]+t*u[:,2]+r*v[:,2]
                p[2]=max(p[2],z[hit].max()+.0046)
        for _ in range(4):
            avg=.5*(control[2:,2]+control[:-2,2])
            control[1:-1,2]=np.maximum(control[1:-1,2],avg)
        return control

    def foot(self,side):
        d = self.d
        s = int(side)
        x,y,_ = d['foot'+side]['ankle']
        a = s*(.101+.040*sin(self.seed+s))
        axes = np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])
        def place(p):
            return np.asarray(p)@axes+[x,y,0.]
        if d['manual']:
            from footwear import sandals
            return sandals(self,s,axes,place)
        straw = d['role']=='kimono'
        n = 32 if self.high else 18
        t = np.arange(n)*tau/n
        # Narrow waist, longer medial toe, visible heel and built-up welt.
        toe = (-np.sin(t)+1)/2
        w = .045+.012*toe-.010*np.exp(-((toe-.37)/.16)**2)
        xx = np.cos(t)*w - .006*s*toe**3
        yy = (.119 if straw else .129)*np.sin(t)-(.056 if straw else .059)
        def sole(layers,tone,heel=False):
            loops=[]
            for z,scale in layers:
                if heel:
                    X=.0408*np.sign(np.cos(t))*np.abs(np.cos(t))**.64
                    Y=.038*np.sign(np.sin(t))*np.abs(np.sin(t))**.64+.013
                    lift=0.
                else:
                    X,Y=xx,yy
                    lift=(.004 if straw else .014)*toe**11
                    if not straw:lift+=.017*np.clip((.48-toe)*5,0,1)
                loops.append(np.stack((X*scale,Y*scale,z+lift+np.zeros(n)),axis=1))
            self.sheet(place(np.array(loops)),tone,'hide')
        if not straw:
            sole([(0,.96),(.003,1.),(.023,1.)],INK*.63,True)
        sole([(0,.975),(.005,1.),(.014,1.),(.018,.98)],np.array([125,94,55]) if straw else INK*.77)
        sole([(.016,1.01),(.020,1.),(.022,.965)],np.array([148,110,72]) if straw else INK*1.35)
        # A shallow toe box rises towards the instep and falls behind the ankle.
        upper = []
        for z,w0,l,cy in ((.018,.98,1.,0),(.032,1.,1.,0),(.048,.972,.948,.003),
                          (.059,.917,.801,.011),(.071,.841,.606,.020),(.086,.796,.474,.029),
                          (.106,.824,.422,.040),(.135,.796,.396,.047)):
            if straw and z>.106:break
            Y=(yy+.059)*l-.059+cy
            if straw:Y=Y*.76+.013
            Z=z+.015*np.maximum(.0,.5-toe)*2+.010*toe**11
            upper.append(np.stack((xx*w0,Y,Z),axis=1))
        def throat(sections):
            # Cut the opening of the shoe across the actual tibia. Its
            # leather return follows the ankle on heel strike and toe off.
            foot=d['foot'+side]
            origin=np.array(foot['ankle'])
            axis=unit(np.array(foot['knee'])-origin)
            u,v=skin_basis(axis)
            ring=[]
            for dz,rx,ry in sections:
                c=origin+axis*dz
                ring.append(c+u*(rx*np.cos(t))[:,None]+v*(ry*np.sin(t))[:,None])
            return np.array(ring)
        if straw:
            # Split-toe socks continue up into the boot of the kimono.
            colour=LINEN
            instep=np.array(upper)
            sole_skin=place(instep)
            cuff=throat(((.003,.038,.041),(.025,.034,.038),(.047,.031,.036),
                         (.06,.032,.035),(.061,.03,.034),(.056,.029,.033)))
            sole_skin=np.concatenate((sole_skin[:-1],cuff))
            self.sheet(sole_skin,colour,'cloth',cap=False)
            material='cloth'
            a=np.arange(16 if self.high else 10)*tau/(16 if self.high else 10)
            toes=((- .032,-.161,.0139),(.009,-.155,.029))
            for j,(u,tip,r) in enumerate(toes):
                rows=[]
                tones=[]
                for t,w in ((0,.84),(.22,1.05),(.46,.992),(.58,.891),(.71,.937),
                            (.83,.908),(.91,.834),(.967,.627),(.991,.345),(.999,.089)):
                    shift=.0026*sin(j-.391)*t+.0015*sin(j+1)*sin(t*pi)
                    X=s*(u+shift)+r*w*np.cos(a)
                    Y=-.096+t*(tip+.096)+0*a
                    high=min(r,.0142)
                    Z=.023+high*(.961+.31*(1.-t)**2+.19*sin(2.1*pi*t)**2+.92*w*np.sin(a))
                    rows.append(np.stack((X,Y,Z),axis=-1))
                    nail=np.exp(-((t-.816)/.126)**4)*np.maximum(0.,np.sin(a))**4
                    tones.append(colour*(.957+.133*nail[:,None]+.024*t))
                self.sheet(place(np.array(rows)),np.stack(tones),material)
            # Thread an unequal pair of straps from the welt over the
            # instep. They share the short anchor between the first toes.
            for k in (-1,1):
                top=(-.020*s,-.123,.058)
                control=np.array([(k*.047,-.031,.018),(k*.048,-.039,.043),
                                  (k*.042,-.051,.063),(k*.028,-.071,.074),
                                  (k*.012-.007*s,-.094,.071),top])
                for _ in range(2):
                    cols=np.stack((.75*control[:-1]+.25*control[1:],.25*control[:-1]+.75*control[1:]),1)
                    control=np.vstack((control[:1],cols.reshape(-1,3),control[-1:]))
                control=self.follow_instep(control,instep)
                self.cord(place(control),.0062,INK*1.57,'cloth',11)
                self.cord(place(control+np.array([.0006,0,.00563])),.00082,INK*2.11,'cloth',5)
                top=control[-1]
            self.cord(place([top,(-.021*s,-.125,.048),(-.022*s,-.128,.021)]),
                      [.0062,.0051,.0038],INK*1.35,'hide',9)
        else:
            leather = INK*(1.054+.058*sin(self.seed) if self.suit or d['role']=='police' else 1.33)
            if d['skirt']:
                # A turned collar with an open centre, fitted over the sock.
                cuff=throat(((.014,.039,.047),(.023,.037,.042),(.034,.036,.04),
                             (.041,.035,.039),(.043,.034,.038),(.043,.032,.036),
                             (.038,.031,.035),(.031,.031,.035)))
                tongue=place(np.array(upper[:-2]))
                self.sheet(np.concatenate((tongue,cuff)),leather,'hide',cap=False)
                self.cord(np.vstack((cuff[3],cuff[3,0])),.0012,leather*1.32,'hide',7)
            else:
                self.sheet(place(np.array(upper)),leather,'hide')
            from footwear import uppers
            uppers(self,np.array(upper),place,leather,s)

    def pole_sleeve(self,arm,upper,shade):
        """Carry a single sheet of cotton from the sleeve head into the roll."""
        # Hold the shoulder seam fixed. At the crook, the forearm brings
        # the hem further up the sleeve and the turned cotton bunches up.
        a,b,c=(np.asarray(arm[k]) for k in ('shoulder','elbow','wrist'))
        axis=unit(b-a)
        u,v=skin_basis(axis)
        start=upper[1]-a
        z=start@axis
        warp=start-z[:,None]*axis
        radial=unit(warp)
        angle=np.arctan2(warp@v,warp@u)
        crook=angle-np.arctan2((c-b)@v,(c-b)@u)
        inner=np.maximum(0.,np.cos(crook))**4
        outside=angle-.54
        gather=np.exp(-(2*np.sin(.5*outside)/.92)**2)
        head=.1542+.0039*np.cos(angle+.37)-.0034*np.sin(2*angle+.99)
        head+=.00166*np.cos(4*angle+.1)-.0062*inner
        width=.0377+.0049*np.cos(3*angle-.95)+.0028*np.sin(2*angle-.39)
        width+=.00112*np.sin(6*angle-.81)-.0087*inner
        width+=.00285*np.sin(4*angle+.38)*gather+.00133*np.cos(7*angle+.49)
        radius=.0501+.00174*np.cos(2*angle-.94)+.00176*np.cos(3*angle+.79)
        radius+=.00092*np.sin(5*angle-.92)+.00073*np.cos(angle)
        flank=np.maximum(0.,np.cos(angle-.24))
        radius-=.00467*flank**6
        radius+=.00167*np.maximum(0.,np.cos(angle+1.3))**11
        # A section through the folded cloth, in fractions of the roll's
        # width and millimetres above the lining. Bury a small lap beneath
        # the upper edge, then round the lower lip and return up the inside.
        tuck=[(.16,5.1),(.20,4.78),(.24,4.65),(.267,4.74),(.287,5.09),
              (.294,5.67),(.283,6.26),(.256,6.65),(.22,6.88),(.171,7.14),
              (.112,7.39),(.065,7.63),(.025,8.11),(-.002,8.9),(-.014,9.88),
              (-.009,10.8),(.011,11.63),(.041,12.24),(.078,12.49),(.116,12.41)]
        face=[(t,12.4-5.7*(t-.116)) for t in np.linspace(.15,.87,29)]
        lip=[(.901,8.02),(.931,7.87),(.962,7.53),(.986,6.97),(1.002,6.19),
             (1.009,5.26),(1.006,4.26),(.996,3.33),(.975,2.52),(.943,1.86),
             (.902,1.36),(.857,.91),(.796,.49)]
        inside=[(t,.37-.76*(.74-t)) for t in np.linspace(.74,-.25,20)]
        turn=np.array(tuck+face+lip+inside)
        # Interpolate from the upper arm's two sewn courses. Shift each
        # warp separately so that the upper fold never cuts the sleeve.
        y=np.linspace(0.,1.,14)[1:,None]
        q0=(z-head)/width
        q=np.vstack((q0+y*(turn[0,0]-q0),turn[1:,:1]+np.zeros_like(z)))
        blend=y*y*(3.-2.*y)
        r=np.linalg.norm(warp,axis=1)
        rise=r+blend*(radius+.001*turn[0,1]-r)
        r=np.vstack((rise,radius+.001*turn[1:,1:]))
        # Press the two diagonal folds towards the seam. A deeper crease
        # gathers at the underside. Bend all layers together at a given q.
        skew=.53-.49*np.sin(outside)+.043*np.sin(4*angle+.28)
        ridge=.00364*gather*wave((q-skew)/.163)
        pinch=np.maximum(0.,np.cos(angle-.96))**11
        ridge+=.00221*pinch*wave((q-.59-.35*np.sin(angle-.96))/.145)
        ridge+=.00248*inner*wave((q-.26+.39*np.sin(crook))/.181)
        ridge+=.00275*np.cos(3*angle-.89+q)*np.exp(-((q-.34)/.59)**2)
        ridge+=.00122*np.sin(6*angle+.66-1.3*q)*np.exp(-((q-.76)/.43)**2)
        ridge+=.00238*wave((q+.23-.13*np.sin(3*angle-.57))/.167)*gather
        ridge+=.00264*wave((q+.059+.18*np.cos(3*angle+.93))/.136)*flank**6
        seam=np.sin(angle-.25-.169*q-.062*np.sin(4*q))
        welt=np.exp(-(seam/.107)**2)-.47*np.exp(-((np.abs(seam)-.134)/.064)**2)
        ridge+=.00148*welt
        crease=np.exp(-((q-.875+.018*np.cos(4*angle))/.038)**2)
        ridge-=.00039*crease
        ramp=np.ones((len(q),1))
        ramp[:len(y)]=blend
        r+=ramp*ridge
        # The underside rests against the narrowing upper arm. Taper
        # the buried edge inwards so light cannot leak past the return.
        along=head+q*width
        lining=-len(inside)-4
        reach=along[lining:]
        grip=np.interp(reach,[.143,.157,.170,.184,.197,.207],
                       [.030,.036,.040,.042,.044,.047])
        grip+=.00392+.00082*np.cos(2*angle+.83)+.00076*np.cos(4*angle-.17)
        excess=r[lining:]-grip
        contact=np.clip((.99-q[lining:])/.61,0.,1.)
        contact=contact*contact*(3.-2.*contact)
        r[lining:]-=.5*contact*(excess+np.hypot(excess,.00083))
        p=a+along[...,None]*axis+r[...,None]*radial
        for _ in range(3):
            span=np.linalg.norm(np.diff(p,axis=0),axis=-1,keepdims=True)
            mid=p[:-2]+(p[2:]-p[:-2])*span[:-1]/(span[1:]+span[:-1])
            circle=.5*(np.roll(p,1,axis=1)+np.roll(p,-1,axis=1))
            p[1:-1]+=.47*(mid-p[1:-1])+.122*(circle[1:-1]-p[1:-1])
        # The deeper fold sees little light. Keep its weave continuous
        # with the upper sleeve through both changes of direction.
        gain=1.+np.clip(15.*ridge,-.117,.069)-.048*welt-.061*crease
        gain[:len(y)]=shade[1]+blend*(gain[:len(y)]-shade[1])
        fold=len(y)-1
        gain[fold:fold+16]*=np.linspace(.939,1.01,16)[:,None]
        gain[fold+16:-len(inside)-5]*=1.016
        gain[-len(inside)-5:]*=np.linspace(.96,.79,len(inside)+5)[:,None]
        p=np.vstack((upper[:2],p))
        gain=np.vstack((shade[:2],gain))
        begin=self.fcount
        self.sheet(p,gain[...,None]*self.coat,'cloth',cap=False)
        self.pole_turn=begin+2*len(z)*(1+len(y))
        if self.src is not None:
            # Ring centres move very little when a lip turns radially.
            # Use physical distance along each warp for the texture there.
            length=np.linalg.norm(np.diff(p,axis=0),axis=-1)
            warp=np.vstack((np.zeros(len(z)),length.cumsum(axis=0)))
            _,faces,_,_,uv=self.sections[-1]
            uv[:,:,1]=warp.ravel()[faces-self.armholes[1][1]]/.59

    def limb(self,key):
        d = self.d
        side = key[key.index('-'):] if '-' in key else '1'
        s = int(side)
        foot,arm = d['foot'+side],d['arm'+side]
        seed = self.seed+.81*s
        n = 30 if self.high else 14
        rolled = d['manual'] or d['role']=='lady'
        if self.fitted and key.startswith('arm'):
            n=len(self.armholes[s][0])
        dark, light = self.coat*.91,self.coat*1.07
        def sleeve(a,b,knots,tone,stretch=1.,kind='cloth',style=''):
            # The same seed determines bias, seam, and wrinkles in every pose.
            a,b = np.asarray(a),np.asarray(b)
            u,v = skin_basis(unit(b-a))
            dist = np.linalg.norm(b-a)
            knots=np.array(knots)
            count=(47 if self.high else 23) if style else len(knots)
            if style=='leg' and self.high:
                count=71
            t = np.unique(np.r_[knots[:,0],np.linspace(knots[0,0],knots[-1,0],count)])[:,None]
            r = np.interp(t,knots[:,0],knots[:,1])
            angle = np.arange(n)[None,:]*tau/n
            X,Y = np.cos(angle),np.sin(angle)
            z = t*dist
            gain=np.ones((len(t),n))
            crease = np.zeros_like(gain)
            if style=='turn':
                # Keep the rolled edge soft and asymmetrical. The return
                # points into the sleeve instead of closing across the arm.
                k=(t-knots[0,0])/(knots[-1,0]-knots[0,0])
                drift=.031*np.sin(2*angle+.88*seed)+.019*np.cos(3*angle+seed+.31*k)
                drift+=.008*np.sin(5.*angle-1.1*seed+.11*k)-.012*s*X
                if arm['holding']:
                    # Pull up the inside edge on the flexed arm as it
                    # turns round the hand's support at the bamboo pole.
                    fore=unit(np.array(arm['wrist'])-b)
                    hooked=np.maximum(0.,np.dot(u,fore)*X+np.dot(v,fore)*Y)
                    drift=.68*drift-.082*hooked**2
                t=t+drift
                ripple=.0034*np.sin(angle*5.1+.6*seed-2.3*k)+.0027*np.cos(3*angle+seed+k)
                ridge=.0028*wave((k-.37+.08*np.sin(angle*3+seed))/.093)
                crease+=ripple+ridge+(.003 if arm["holding"] else 0.)
                gain+=ripple*11+ridge*15-.09*np.exp(-((k-.925)/.046)**2)
            elif style and style!="linen":
                amp = .0076 if style in ('calf','leg') else .0051
                crease += .0030*np.sin(4*angle+seed+2.2*t)+.0014*np.sin(7*angle-4*t)
                hanging=np.sin(3*angle+seed+.9*t)+.46*np.sin(5*angle+1.8*t-seed)
                crease += (.0029 if style=='leg' else .0019)*hanging
                gain += .042*hanging
                # Fine dart along the pressed front of a trouser leg.
                if style in ('calf','leg'):
                    crease += .005*np.exp(-((Y+1.)/.068)**2)
                    if style=='leg':
                        # Bias lines pulled from the crotch towards the inner knee.
                        crease+=.0056*wave((t-.678+.168*X*s+.07*Y)/.059)*np.clip(-Y*1.7,0.,1.)
                        crease+=.0047*wave((t-.548+.191*X*s-.068*Y)/.078)*np.clip(-X*s+.45,0.,1.)
                lower = style in ('calf','fore')
                # Two asymmetric fans of compression point back toward the
                # bent joint, leaving broad planes of cloth between them.
                for j in range(5):
                    low = (j<3) if lower else (j>=3)
                    if style=='arm' and low:continue
                    pivot = knots[0,0] if low else knots[-1,0]
                    x = (t-pivot)*dist*(1 if low else -1)
                    y = x-.021-.027*(j%3)-.005*sin(seed+j)
                    y = y + (.019+.008*sin(j+seed))*np.sin(angle+.61*seed+.84*j)
                    width=.012+.004*cos(j+seed)
                    crease += amp*(.57+.39*np.cos(angle-seed+j))*wave(y/width)
                if self.suit and style in ('calf','leg'):
                    # A trouser press creates an offset ridge on either
                    # side of the knee, interrupted where the fabric heaps.
                    f = .42 if style=='leg' else .77
                    line = X+.12*s*(t-f)+.060*np.sin(7*t+seed)
                    core = np.exp(-(line/.156)**2)
                    trough = np.exp(-((line+.196*s)/.135)**2)
                    crease += (.0049*core-.0028*trough)*np.abs(Y)
                    gain += (.048*core-.051*trough)*np.abs(Y)
                    if style=='calf':
                        slack = t-knots[0,0]
                        front = np.clip(-Y*1.24+.15,0,1)
                        skew = slack-.16+.102*s*X-.04*np.cos(angle+seed)
                        crease += .010*front*wave(skew/.049)
                        crease += .0061*wave((slack-.094-.051*X*s)/.030)
                        crease -= .0043*np.exp(-((slack-.37)/.31)**2)
                if style in ('arm','fore'):
                    # Tension on the bias runs from underarm and wrist seam.
                    arm_t = t if style=='arm' else 1.-t
                    outer = np.maximum(0.,.28+.72*X*s)
                    crease += .0046*wave((arm_t-.28+.182*Y+.071*s*X)/.069)*outer
                    crease += .0039*wave((arm_t-.49-.115*Y+.03*sin(seed))/.058)*(1.-outer)
                crease*=np.clip(np.minimum(t-knots[0,0],knots[-1,0]-t)*14,0.,1.)
                if style=='calf' and d['manual']:
                    crease*=.67
                gain+=np.clip(crease*12,-.105,.063)
                seam=np.exp(-((X-s)/.055)**2)
                crease += .0016*seam
                gain-=.044*seam
            if kind=='skin' and key.startswith('fore'):
                # Differentiate the extensor ridge, forearm belly and two
                # shallow bony prominences beside the wrist.
                ulna=np.exp(-((t-.881)/.060)**2)*np.maximum(s*X,0.)**5
                radial=np.exp(-((t-.928)/.054)**2)*np.maximum(-s*X,0.)**4
                extensor=np.exp(-((t-.46)/.322)**2)*np.cos(3*angle+s*t*1.9)
                crease+=.0028*ulna+.0024*radial+.0026*extensor
                gain+=.032*extensor+.031*np.sin(2*angle+t*.9)
                gain-=.043*np.exp(-((t-.967)/.012)**2)
            if kind=='skin' and key.startswith('shin'):
                crest=np.exp(-((t-.021-.016*X*s)/.052)**2)
                crease+=.0036*crest*np.abs(X)**9
                crease+=.0019*np.cos(3*angle+.63*t)*np.exp(-((t-.34)/.37)**2)
                gain+=.034*np.sin(2*angle+t*2.13)+.021*crest*X
            # Smoother section across the wrist, muscular oval at the calf.
            p=a+t[...,None]*(b-a)+(r+crease)[...,None]*(X[...,None]*u+stretch*Y[...,None]*v)
            if style in ('calf','leg'):
                # Both pieces of each trouser use the same grain and
                # section at the knee. Continue the crease over the patella.
                knee=np.array(foot['knee'])
                normal=unit(np.array(foot['pelvis'])-np.array(foot['ankle']))
                e,f=skin_basis(normal)
                h=(t-(1. if style=='calf' else 0.))*dist
                w=np.clip((.112-np.abs(h))/.095,0.,1.)
                w=w*w*(3.-2.*w)
                dart=np.exp(-((Y+1.)/.083)**2)
                gathers=.0029*np.sin(3*angle+seed+4*h)+.002*np.cos(5*angle-13*h)
                gathers+=.0041*wave((h+.043-.032*s*X)/.023)*np.maximum(0.,Y+.5)
                gathers+=.0031*dart
                gathers+=.0048*wave((h-.042+.037*X*s)/.021)*np.abs(X)**2
                gathers+=.0037*wave((h+.026-.038*Y)/.017)*np.abs(X)
                tube=knee+h[...,None]*normal+(.0705+gathers)[...,None]*(
                     X[...,None]*e+1.118*Y[...,None]*f)
                p=p*(1-w[...,None])+tube*w[...,None]
                gain=gain*(1-w)+w*(1.+11*gathers)
                if style=='calf' and not d['manual']:
                    # Slightly recessed cuff behind the break above the shoe.
                    slack=t-knots[0,0]
                    p[:,:,2]+=(.005*np.sin(angle+seed)+.007*np.cos(3*angle+.33*seed))*np.exp(-slack*15)
                    gain-=.10*np.exp(-((slack-.027)/.014)**2)
                    # A pressed crease breaks just over the shoe and
                    # drops towards the heel. Keep the vamp uncovered.
                    fall=np.clip((p[:,:,1]-a[1])/.067,-1.,1.)
                    p[:,:,2]-=.0101*fall*np.exp(-slack*10.)
            if style=='leg':
                # Each leg becomes a half-waist. Both upper edges and the
                # crotch share a common medial plane and move with the pelvis.
                mix=np.clip((t-.465+.043*np.sin(angle+seed*.338)*(1.-X**4))/.470,0.,1.)
                mix=mix*mix*(3.-2.*mix)
                z0=a[2]+t*(b[2]-a[2])
                over=z0-d['hip']
                hip_width=np.interp(over,[-.220,-.145,-.072,-.036,.046,.125,.185],
                                    [.148,.159,.157,.150,.144,.128,.107])
                hip_depth=np.interp(over,[-.220,-.145,-.072,-.036,.046,.125,.185],
                                    [.079,.092,.106,.104,.104,.093,.081])
                # The waistband follows the lean of each person's torso.
                slope=np.clip(over/(d['sh']-d['hip']),0.,1.)
                mid=.5*(X*s+np.sqrt(X*X+.054**2))
                px=d['shift']*(1.-slope)+s*hip_width*mid
                py=d['lean']*slope+hip_depth*Y
                back=np.maximum(Y,0.)
                seat=np.exp(-((over+.107)/.071)**2)
                py+=seat*(.016*back**1.48-.0038*np.cos(4*angle+over*21)*back)
                py-=.0075*back**9*seat
                gain+=.027*seat*np.sin(35*over+3*angle)*back
                flat=np.stack((px,py,z0+0*X),axis=-1)
                p=p*(1-mix[...,None])+flat*mix[...,None]
                # Keep the seat rounded where the leg swings beneath
                # the waistband. Press only across the existing stitches.
                band=np.exp(-((over+.131)/.090)**4)
                for _ in range(3):
                    around=.5*(np.roll(p,1,axis=1)+np.roll(p,-1,axis=1))
                    p+=(around-p)*(.30*band*np.maximum(Y,0.)**2)[:,:,None]
                folds=.00365*wave((over+.116+.071*s*X+.017*np.cos(angle*3+seed))/.031)
                p[:,:,1]+=folds*band*back**2
                gain+=np.clip(folds*10.,-.09,.036)*band*back
            if style=='arm':
                # Cut a rounded sleeve cap, pitched a little forward. The
                # shoulder panel and sleeve touch above the armpit.
                head=np.clip((.48-t)*1.61,0.,1.)
                p[:,:,2]-=.0137*head*(1.+s*X)
                if self.suit:
                    # Ease the jacket into the armpit. Narrow the sleeve
                    # along the biceps, leaving enough room to bend.
                    taper=.14*np.exp(-((t-.54)/.49)**2)
                    pair=a+t[...,None]*(b-a)
                    p+=taper[...,None]*(pair-p)
                    # Tailored shoulder slopes towards the sleeve seam.
                    edge=np.maximum(0.,s*X)
                    p[:,:,2]-=.007*head*edge**2
                    p[:,:,0]-=.004*s*head*edge
                    strain=wave((t-.224+.064*Y+.091*s*X)/.052)
                    p+=.0036*(strain*edge)[...,None]*(X[...,None]*u+Y[...,None]*v)
                p[:,:,0]-=(.007*head+.0094*head**2)*s
                p[:,:,1]-=.007*head
                gain-=.046*np.exp(-((t-.013+.022*Y)/.023)**2)
                p+=np.exp(-((t-.007+.022*Y)/.024)**2)[:,:,None]*.0017*(
                    X[...,None]*u+Y[...,None]*v)
            if style=='linen':
                # A shirt cuff falls slightly farther on the ulnar side.
                # Keep the curved edge under the coat except at the wrist.
                along=np.clip((t-.925)/.10,0,1)
                p+=along[...,None]*(.0041*s*X-.0024*Y+.0015*np.cos(3.*angle+seed))[...,None]*unit(b-a)
                p-=.0017*(Y**2)[...,None]*Y[...,None]*v
                gain-=.104*np.exp(-((t-1.021)/.004)**2)
                # Stitch a narrow return just inside the cuff. Leave both
                # ends open, so the wrist meets the dark inside of the
                # linen through a genuine annular opening.
                radial=(X[...,None]*u+stretch*Y[...,None]*v)[0]
                axis=unit(b-a)
                import ledger
                # Carrying a load draws up the sleeve on the flexed wrist.
                book=s<0 and ledger.held(d)
                case=s>0 and d['bag']
                if book or case:
                    shorten=.0158 if book else .0084
                    p-=shorten*axis
                    p+=.00122*radial[None]
                lip=p[-1]-.00071*radial+.00028*axis
                inside=p[-1]-.00159*radial-.00029*axis
                p=np.concatenate((p,lip[None],inside[None],
                                  (inside-.0032*axis)[None],(inside-.0111*axis)[None]))
                gain=np.vstack((gain,gain[-1]*.985,gain[-1]*.877,
                                gain[-1]*.768,gain[-1]*.663))
                p=np.ascontiguousarray(p)
                self.shirt_cuffs[s]=p
            if style=='turn':
                layer=p-.0052*(X[...,None]*u+stretch*Y[...,None]*v)
                seam=np.vstack((p[-3],p[-3,0]))
                self.cord(seam,.00079,tone*.927)
                p=np.concatenate((p,layer[::-1],p[:1]))
                gain=np.concatenate((gain,.919*gain[::-1],gain[:1]))
            if self.trouser_panels is not None and style in ('calf','leg'):
                # The foreground clerk's overlapping knee caps showed through
                # as a line on each stride. Cut the two patterns at the knee
                # and unwrap a single continuous piece from ankle to waist.
                if style=='calf':
                    self.trouser_panels[s]=p[h[:,0]<0],gain[h[:,0]<0]
                    return
                assert self.traces[-2][0]=='shin'+side
                lower,shade=self.trouser_panels.pop(s)
                p=np.vstack((lower,p[h[:,0]>=0]))
                gain=np.vstack((shade,gain[h[:,0]>=0]))
                self.sheet(p,gain[...,None]*tone,kind,knee=len(lower))
            elif style=='arm' and self.fitted:
                self.armholes[s][1]=self.vcount
                offset=np.searchsorted(t[:,0],.123/dist)
                if self.pole_shirt and s==1:
                    return self.pole_sleeve(arm,p[offset:],gain[offset:])
                self.sheet(p[offset:],gain[offset:,...,None]*tone,kind,cap=False)
            else:
                self.sheet(p,gain[...,None]*tone,kind,cap=style not in ('turn','linen'))
        if key.startswith('shin'):
            a,b=foot['ankle'],foot['knee']
            if d['skirt']:
                # The bottom edge is narrower than the inside of the boot.
                cloth=d['role']=='kimono'
                shade=LINEN*.971 if cloth else self.skin
                sleeve(a,b,[(.056,.017),(.084,.023),(.121,.025),(.164,.026),
                       (.208,.027),(.235,.028),(.291,.031),(.352,.034),
                       (.444,.04),(.524,.045),(.619,.048),(.718,.049),
                       (.795,.048),(.923,.043),(1.045,.043),(1.126,.042)],
                       shade,1.127,'cloth' if cloth else 'skin')
                return
            start=.58+.115*sin(seed) if d['manual'] else .047+.009*sin(seed)
            sleeve(a,b,[(start,.068),(start+.026,.072),(start+.059,.067),
                        (start+.12,.074),(.908,.066),(1.035,.072),(1.095,.064)],
                   self.pants,1.095,style='calf')
            if d['manual']:
                sleeve(a,b,[(start-.004,.074),(start+.012,.078),(start+.052,.078),
                            (start+.064,.075)],self.pants*1.09,1.10)
        elif key.startswith('thigh'):
            sleeve(foot['knee'],foot['pelvis'],[(-.035,.068),(.037,.075),(.12,.071),
                   (.195,.075),(.55,.084),(.79,.087),(.887,.083),(.968,.084),
                   (1.02,.082),(1.115,.071),(1.23,.062),(1.352,.061),(1.407,.057)],
                   self.pants,1.16,style='leg')
        elif key.startswith('arm'):
            if self.suit:
                from tailoring import coat_sleeve
                return coat_sleeve(self,arm['shoulder'],arm['elbow'],arm['wrist'],s)
            hem=.716 if arm['holding'] else .925 if rolled else 1.121
            sections=[(-.201,.013),(-.173,.031),(-.148,.047),(-.111,.059),
                      (-.058,.067),(.031,.068),(.14,.066),(.31,.066),(.44,.063)]
            sections+=([(hem-.172,.060),(hem-.12,.058),(hem-.059,.056),
                        (hem-.019,.053),(hem,.052)] if rolled else
                       [(.73,.054),(.89,.058),(1.044,.057),(1.121,.048)])
            sleeve(arm['shoulder'],arm['elbow'],sections,self.coat,1.145,style='arm')
        elif key.startswith('cuff'):
            if self.pole_shirt and s==1:
                # Split the two pose regions at their common ring, keeping
                # fore1 empty. The continuous elbow belongs to hand1.
                assert self.traces[-2][0]=='fore1'
                self.traces[-2][1]=self.traces[-1][1]=self.pole_turn
                return
            hem=.716 if arm['holding'] else .925
            sleeve(arm['shoulder'],arm['elbow'],
                   [(hem+t,r) for t,r in ((-.133,.057),(-.119,.061),(-.105,.063),
                    (-.073,.061),(-.051,.064),(-.007,.061),(.014,.058),(.023,.052))],
                   light,1.088,style='turn')
        elif rolled:
            # The bare forearm and palm now share a continuous boundary.
            return
        else:
            if not self.suit:
                sleeve(arm['elbow'],arm['wrist'],[(-.15,.04),(-.035,.057),(.09,.056),(.21,.053),
                       (.36,.050),(.69,.045),(.89,.044),(.946,.043),(.976,.044)],
                       self.coat,1.056,style='fore')
            sleeve(arm['elbow'],arm['wrist'],[(.919,.037),(.98,.038),
                   (1.018,.0375),(1.028,.037),(1.032,.0364 if self.suit else .032)],LINEN if self.suit else dark,1.01,
                   style='linen' if self.suit else '')

            if d['role']=='kimono':
                # Rounded hanging edge of the sleeve. Keep the upper seam
                # inside the forearm and carry it with the same elbow pose.
                elbow=np.array(arm['elbow'])
                wrist=np.array(arm['wrist'])
                a=np.arange(22)[None,:]*tau/22
                along=(wrist-elbow)[:2]
                across=np.array([-along[1],along[0]])
                across=unit(across)
                v=np.linspace(0.,1.,14)[:,None]
                length=.47+.11*v
                f=.398+length*np.sin(a)
                seam=elbow+f[...,None]*(wrist-elbow)
                width=.045+.017*(1.-v)+.004*np.sin(6*a+v*3.1)
                width*=1.-.22*(1-v)**7
                xy=seam[:,:,:2]+(np.cos(a)*width)[...,None]*across
                xy[:,:,0]+=s*(.022+.031*(1.-v)+.009*np.cos(4*a+.44))
                xy[:,:,1]+=.023*(1.-v)
                Z=seam[:,:,2]+.006-(.191+.072*(.44-f))*(1.-v)
                Z+=.013*np.cos(3*a+v*1.4)
                light=1.+.06*np.cos(4*a+v)-.084*(1-v)**3
                self.sheet(np.dstack((xy,Z)),light[...,None]*self.coat)

    def body(self):
        d=self.d
        skirt,role=d['skirt'],d['role']
        hip,waist,sh=d['hip'],d['waist'],d['sh']
        coat,shift,lean,span=self.coat,d['shift'],d['lean'],d['span']
        uniform=role in ('police','student')
        low=hip-.051 if role=='doctor' else hip-.046 if self.suit or uniform or role=='merchant' else waist-.055
        chest=sh-.105
        n=40 if self.high else 26
        a=np.arange(n)[None,:]*tau/n
        x,y=np.cos(a),np.sin(a)
        seed=self.seed
        if skirt:
            kim=role=='kimono'
            r=.186 if kim else .227
            edge=.122 if kim else .341+(sh-1.333)*.25
            z=np.linspace(edge,waist+.03,28 if self.high else 19)[:,None]
            u=(z-edge)/(waist+.03-edge)
            W=np.interp(z,[edge,.58+sh-1.333,hip,waist+.03],[r,r*.957,.161,.128])
            D=np.interp(z,[edge,.58+sh-1.333,hip,waist+.03],[r*.81,r*.76,.135,.095])
            # Unequal flutes taper into the waistband, pulled forward by the shin.
            gathers=(.009*np.sin(9*a+seed+u)+.005*np.sin(15*a-u)+.004*np.sin(4*a+u*4))*(
                1.04-u)**.7
            # Fine bias creases pull away from the anchored waist and bend
            # across the shin. Scatter the flutes away from parallel lanes.
            gathers+=.0048*np.sin(6*a+seed+3.37*u+.7*np.cos(11*a+u))*(1.-u)
            gathers+=.0037*wave((u-.237+.073*x-.046*y)/.044)
            gathers+=.0026*wave((u-.53+.103*y+.064*x)/.061)
            if kim:
                # Overlap one edge of the wrap, narrow the lower panel
                # towards the ankle, and carry a soft, curved fold behind it.
                fold=np.exp(-((x+.39+.15*u)/.156)**2)*np.clip(-1.5*y,0,1)
                W=W-.014*(1.-u)**1.7
                gathers+=.0091*fold+.0068*wave((u-.31+.29*x-.113*y)/.076)
                gathers+=.0047*wave((u-.73-.139*x+.055*y)/.061)
            X=(W+gathers)*x+shift*u**2
            Y=(D+gathers)*y-.018*(1-u)
            Z=z+.006*(1.-u)**3*np.sin(4*a+seed)
            gain=1.+gathers*9.
            if kim:
                Z+=.008*np.cos(3*a+1.09*u)*(1.-u)**2
                gain-=.119*np.exp(-((x+.29+.15*u)/.097)**2)*np.clip(-1.5*y,0,1)
                gain-=.106*np.exp(-u/.027)
            hem=np.stack((X,Y,Z),axis=-1)
            self.sheet(hem,gain[...,None]*coat,cap=False)
            # Narrow double-fold hem inside the visible lower edge.
            rim=np.array([hem[0],hem[0]*[.985,.985,1.]+[0.,0.,-.00041],
                         hem[0]*[.979,.979,1.]+[0.,0.,.0037],
                         hem[0]*[.981,.981,1.]+[0.,0.,.0141]])
            self.sheet(rim,coat*.941,cap=False)
        knobs=[(low,.185 if low<hip else .15,.147 if low<hip else .117),
               (low+.021,.182 if low<hip else .151,.144 if low<hip else .119),
               (waist+.012,.133 if skirt else .148,.113),(waist+.048,.133 if skirt else .146,.113),
               (waist+.081,.145,.117),(chest,.168 if skirt else .18,.129),
               (sh-.05,span+.035,.114),(sh-.002,span+.017,.101),
               (sh+.03,.135,.084),(sh+.06,.073,.069)]
        if self.suit:
            # The cloth ends below the shirt stand instead of closing
            # across the throat with a flat disk at shoulder height.
            knobs[-1:]=[(sh+.038,.098,.073),(sh+.043,.071,.065),(sh+.044,.052,.055)]
        if d['manual'] or role in ('lady','merchant','student','police'):
            # Finish the shoulder below a separate turned neckband.
            knobs[-1:]=[(sh+.039,.096,.078),(sh+.048,.073,.069),
                        (sh+.053,.064,.061),(sh+.060,.056,.051)]
        profile=np.array(knobs)
        def dims(z):
            g=(z-hip)/(sh-hip)
            w,h=[np.interp(z,profile[:,0],v) for v in profile.T[1:]]
            if self.fitted:
                fade=np.clip((z-sh+.122)/.068,0.,1.)
                w+=fade*(profile_value(z,profile[:,0],profile[:,1])-w)
                h+=fade*(profile_value(z,profile[:,0],profile[:,2])-h)
            return w,h,shift*(1-g),lean*g
        def relief(a,z):
            v=z-waist
            side=np.cos(a)
            # Loose cloth gathers in the hollows either side of a closed
            # placket. Sweeping tension lines terminate under each armpit.
            r=.0041*np.sin(6*a+seed+v*3.4)+.0021*np.sin(13*a+v*11.-seed)
            r+=.0022*np.sin(10*a+2.9*v+.62*seed)*np.clip((sh-z)*4.,0.,1.)
            for j in range(4):
                centre=.021+j*.028+.041*np.sin(a+.27*j+seed)+.036*side**2
                r+=.009*wave((v-centre)/(.014+.002*j))*(.35+.62*np.abs(side))
            for s in (-1,1):
                dart=side-.58*s-(z-chest)*1.64*s
                r+=.0082*wave(dart/.118)*np.exp(-((z-chest)/.137)**2)
            r+=.004*np.sin(11*a+seed+v)*np.clip((waist-z)*7.,0,1)
            # Asymmetric diagonal drag under the shoulder blades and
            # the free panel above the hip. Keep the front closure smooth.
            if self.suit:
                back=np.clip(np.sin(a)*1.27,0.,1.)
                r+=.0071*back*wave((v-.116-.106*side-.021*sin(seed))/.025)
                r+=.0059*back*wave((v-.202+.054*side+.037*side**2)/.031)
                r+=.0045*wave((v-.019+.088*side+.054*np.sin(a))/.019)
                r+=.0048*back*wave((side+.091+.35*v)/.12)
            lock=np.clip((z-low)*45,0,1)*np.clip((sh+.06-z)*23,0,1)
            return r*lock*(.27+.73*np.clip(np.abs(side)*4.,0,1))
        samples=np.linspace(low,profile[-1,0],51 if self.high else 22)
        if self.fitted and self.high:
            samples=np.r_[samples,np.linspace(sh-.083,sh+.026,16)]
        z=np.unique(np.r_[profile[:,0],samples])[:,None]
        w,h,cx,cy=dims(z)
        crease=relief(a,z)
        X,Y=cx+(w+crease)*x,cy+(h+crease)*y
        Z=z+.008*np.sin(4*a+seed)*np.clip((low+.067-z)*16.,0.,1.)
        Z-=.009*x*x*np.clip((z-sh+.08)*12,0.,1.)
        if d['manual'] or role in ('lady','merchant','student','police'):
            # Sew the standing edge from the same ring used by the coat.
            sel=np.argmin(np.abs(z.ravel()-sh-.048))
            self.neckline=np.stack((X[sel],Y[sel],Z[sel]),axis=-1)
        fold_light=1+np.clip(crease*18.,-.192,.097)
        if self.suit:
            # Raised back seam and undercollar, with a shadow at the join.
            back=np.clip(y*1.3,0.,1.)
            seam=np.exp(-(x/.091)**2)*back
            Y+=.0018*seam
            fold_light-=.063*seam+.098*back*np.exp(-((sh+.015-z)/.027)**2)
        fold_light-=.09*np.exp(-((y+.028)/.090)**2)*np.clip((z-sh+.18)*11,0.,1.)
        if self.fitted:
            armpit=np.exp(-((Z-sh+.143)/.104)**4)*np.abs(x)**4
            recess=.019 if self.suit else .023
            if d['seed']==3474:
                # Cut the side panel fuller below the armhole so the
                # dark jacket hangs straight past the lower ribs.
                recess-=.0061*np.exp(-((Z-sh+.173)/.104)**2)
            X-=recess*x*armpit
            # Posed caps use this actor's measured side seams. Include
            # the small darts and wrinkles on both sides of the closure.
            for side in (-1,1):
                self.flanks[side]=(z.ravel(),(side*X).max(axis=1))
        first=self.fcount
        self.sheet(np.stack((X,Y,Z),axis=-1),fold_light[...,None]*coat,armholes=self.fitted)
        # The number of visible side triangles changes with the armholes.
        # Omit the hidden planes closing the neck and trouser opening.
        self.side_faces=self.fcount-first-2*(n-2)
        if role=='kimono':
            # The obi follows this actor's actual ribcage. Raise the folded
            # edges and place the knot on the back, clear of the sleeves.
            sash=np.array([168.,119.,60.])
            t=np.array([.000,.007,.012,.026,.050,.058,.062,.067,.081,.105,.112,.116])[:,None]
            w,h,cx,cy=dims(waist+t)
            ridges=.002*np.cos(3*a+t*5)+.001*np.sin(8*a+self.seed)
            band=np.exp(-((t-.062)/.004)**2)
            guard=.020+ridges+.003*band
            px=cx+(w+guard)*x
            py=cy+(h+guard)*y
            pz=waist+t+.002*np.sin(a*4)
            gain=1.+.18*band+.044*np.sin(6*a+t*11)-.115*np.cos(2*pi*t/.116)
            self.sheet(np.stack((px,py,pz),axis=-1),sash*gain[...,None])
            knot=np.array([[.002,.084,.026],[.018,.114,.040],[.084,.118,.047],
                           [.105,.123,.052],[.118,.105,.040]])
            zz,ww,hh=(c[:,None] for c in knot.T)
            p=np.stack((shift+ww*x,.141+hh*y,waist+zz+.004*np.sin(3*a)),axis=-1)
            self.sheet(p,sash*.937)
            for sign in (-1,1):
                t=np.linspace(0.,1.,16)[:,None]
                z=sh+.053-(sh+.053-waist-.108)*t
                xx=sign*(.063-.114*t)+np.linspace(-.016,.016,4)[None,:]
                w,h,cx,cy=dims(z)
                yy=cy-(h+.012+.002*sign)*np.sqrt(1.-(xx/w)**2)
                self.sheet(np.stack((cx+xx,yy,z+0*xx),axis=-1),LINEN*.93,closed=False,cap=False)
            return
        # Fit trimmings to the sampled shoulder and its slope. Projecting
        # from the nominal ellipse left triangular slivers under the collar.
        stations=z.ravel().copy()
        shell=np.stack((X,Y,Z),axis=-1)
        def front(xx,zz,stand):
            xx,zz=np.broadcast_arrays(xx,zz)
            w,h,ox,oy=dims(zz)
            t=-np.arccos(np.clip(xx/w,-1.,1.))
            if self.suit:
                return np.stack((xx+ox,oy-(h+relief(t,zz))*np.sin(-t)-stand,zz),axis=-1)
            row=np.interp(zz,stations,np.arange(len(stations)))
            i=np.minimum(row.astype(int),len(stations)-2)
            col=n*(1.+t/tau)
            j=np.floor(col).astype(int)%n
            q=(j+1)%n
            u=(col-np.floor(col))[...,None]
            v=(row-i)[...,None]
            bottom=shell[i,j]*(1.-u)+shell[i,q]*u
            top=shell[i+1,j]*(1.-u)+shell[i+1,q]*u
            points=bottom*(1.-v)+top*v
            points[...,1]-=stand
            return points
        if d['manual']:
            from tailoring import workshirt
            return workshirt(self,front,dims,relief,waist,shell)
        if role=='lady':
            from tailoring import blouse
            return blouse(self,front,dims,relief,waist)
        if uniform or role=='merchant':
            from tailoring import fasteners
            return fasteners(self,front,low,waist)
        if not self.suit:
            offset=(236 if skirt else 92)+396
            self.keep('body',offset)
            return
        def lapel(rows,c,depth):
            # Rows are measurements on the front (z, inside edge, outside edge).
            nodes=np.array(rows)
            u=np.linspace(0,1,11 if self.high else 7)[None,:]
            s=np.linspace(0,len(rows)-1,len(rows)*3)
            z,a,b=[np.interp(s,np.arange(len(rows)),v)[:,None] for v in nodes.T]
            xx=(a+(b-a)*u)
            base=front(xx,z,depth+.0021*np.sin(u*pi)+.00046*np.sin(5.3*u+z*42+seed))
            if a.mean()>b.mean():base=base[:,::-1,:]
            self.sheet(base,c,closed=False,cap=False)
            return base
        def seam(x,z,tone,r=.0025,off=.006):
            self.cord(front(x,z,off),r,tone)
        if self.close_clerk:
            self.front_panels={}
            # At the shoulder, even a few millimetres of slope affect how a
            # facing sits. Fit to the actual front triangles, including darts.
            triangles=shell.reshape(-1,3)[topology(len(shell),n,True,False)]
            triangles=triangles[(triangles[:,:,1].max(axis=1)<lean-.012)&
                                (triangles[:,:,2].max(axis=1)>sh-.23)]
            origin,b,c=triangles.transpose(1,0,2)
            e,f=b-origin,c-origin
            det=e[:,0]*f[:,2]-e[:,2]*f[:,0]
            good=np.abs(det)>1.e-12
            origin,e,f,det=origin[good],e[good],f[good],det[good]
            def drape(xx,zz,lift):
                xyz=front(xx,zz,lift)
                if self.src is None:return xyz
                points=xyz.reshape(-1,3)
                dx=points[:,0,None]-origin[:,0]
                dz=points[:,2,None]-origin[:,2]
                u=(dx*f[:,2]-dz*f[:,0])/det
                v=(dz*e[:,0]-dx*e[:,2])/det
                a,b=np.where((u>=0.)&(v>=0.)&(u+v<=1.))
                y=np.full(len(points),np.inf)
                np.minimum.at(y,a,origin[b,1]+u[a,b]*e[b,1]+v[a,b]*f[b,1])
                assert np.isfinite(y).all(),'front pattern outside coat'
                points[:,1]=y-np.broadcast_to(lift,xyz.shape[:2]).ravel()
                return xyz
        # Fold a stand from its outer edge back towards the nape.
        # Both ends drop forward towards the knot.
        levels=[]
        k=np.linspace(-1.,1.,51 if self.high else 25)
        theta=pi/2+k*(pi-.012 if self.close_clerk else pi+.017)
        neckx,necky=np.cos(theta),np.sin(theta)
        for rise,rad,deep in ((.015,.072,.076),(.032,.067,.071),
                        (.054,.063,.066),(.064,.061,.061),(.066,.060,.060),
                        (.0675,.059,.059),(.067,.057,.057),(.062,.056,.056),
                        (.035,.060,.063),(.017,.066,.071)):
            bow=.0021*np.sin(2*theta+seed)+.0011*np.cos(5*theta+1.7*seed)
            levels.append(np.column_stack(((rad+bow)*neckx,lean-.013+(deep+bow)*necky,
                sh+rise+.0046*necky+.0013*neckx-.0067*k**12)))
        if self.close_clerk:
            # Leave breathing room on the near side of the turning neck.
            # Draw in the loose left quarter and settle the back under the coat.
            for level in levels:
                level[:,0]+=.0044*np.maximum(-neckx,0.)**2
                level[:,2]+=.0011*np.sin(3.*theta+.85)*neckx**2
            levels[0][:,0]-=.0034*neckx**3
            levels[1][:,0]-=.0021*neckx**3
        stand=self.fcount
        band=np.array(levels)
        if self.close_clerk:
            # Continue the inner band behind the two free points and bring
            # the cloth forward just above the knot. Keep the roll line fixed.
            lift=np.array([0.,.0002,.0019,.00128,.00043,0.,.0002,0.,0.,0.])
            band[:,:,1]-=lift[:,None]*np.exp(-((1.-np.abs(k))/.035)**2)
            q=np.array([.25,.50,.75])
            fold=band[:,0,None]*q[None,:,None]+band[:,-1,None]*(1.-q[None,:,None])
            ridge=np.array([0.,0.,.00068,.00064,.00036,.00011,0.,0.,0.,0.])
            fold[:,:,1]-=ridge[:,None]*(4.*q*(1.-q))
            band=np.concatenate((band,fold),axis=1)
        self.sheet(band,LINEN*.966,closed=self.close_clerk,cap=False)
        if self.close_clerk and self.src is not None:
            # Measure around the stand instead of assigning a full thread
            # interval to each tiny fold. Hide the UV seam at the nape.
            points,faces,_,_,uv=self.sections[-1]
            nape=len(k)//2
            width=band.shape[1]
            step=np.linalg.norm(np.roll(band,-1,axis=1)-band,axis=2)
            step[:,:len(k)-1]=step[:,:len(k)-1].mean(axis=0)
            run=np.column_stack((np.zeros(len(band)),np.roll(step,-nape,axis=1).cumsum(axis=1)))
            run-=run[:,[width//2]]
            rise=np.linalg.norm(np.diff(band,axis=0),axis=2).mean(axis=1)
            row,col=np.divmod(faces-(self.vcount-len(points)),width)
            col=(col-nape)%width
            col[(np.ptp(col,axis=1)>1)[:,None]&(col==0)]=width
            uv[:,:,0]=(run[row,col]+.2)/.59
            uv[:,:,1]=np.r_[0.,rise.cumsum()][row]/.59
        self.cord(levels[3],.00056 if self.close_clerk else .0009,LINEN*.926)
        if self.close_clerk:self.front_panels['stand']=slice(stand,self.fcount)
        # Tuck the very top of the placket under the collar stand.
        # Its sides are covered by both the points and the facings.
        row=np.linspace(0.,1.,39)[:,None]
        pos=np.linspace(-1.,1.,19)[None,:]
        if self.close_clerk:
            # Let the white inset finish under the lapels all the way to
            # the top button. Return the shoulders beneath the collar points.
            row=row+.72*row**8*(1.-row)
            iz=sh-.216+.250*row
            up=np.maximum(0.,(iz-sh)/.034)
            ix=.0046+.0566*np.minimum((iz-sh+.225)/.225,1.)**.79
            ix-=.006*up**1.3+.00205*up**8
            iz=iz-.0031*row**9*(1.-pos**4)
            lift=.00255+.00053*np.cos(2.4*pos+5*row)
            lift+=.00089*wave((np.abs(pos)-.54-.19*np.sin(row*8+pos))/.193)*np.sin(row*pi)
            lift-=.00112*row**12*np.exp(-(pos/.45)**4)
            placket=drape(ix*pos,iz,lift)
        else:
            ix=np.interp(row,[0.,.415,.724,.86,.954,1.],[.0028,.044,.061,.062,.055,.026])
            iz=chest-.111+row*.270+.0053*row**16
            placket=front(ix*pos,iz,.0031+.0008*np.cos(2.4*pos+5*row))
            top=lean-.012-.060*np.sqrt(1.-np.clip((ix*pos/.067)**2,0.,1.))
            placket[:,:,1]+=np.clip((row-.94)/.06,0.,1.)**2*(top-placket[:,:,1])
        self.front_piece('shirt',placket,LINEN*.94,doubled=False)
        blade=self.fcount
        tie=np.array([[92,47,41],[54,62,76],[104,77,50]])[d['seed']%3]
        lapel([(chest-.116,-.001,.003),(chest-.086,-.010,.012),(chest-.038,-.018,.018),
               (sh-.016,-.0145,.015),(sh+.001,-.009,.012),(sh+.015,-.008,.009),(sh+.033,-.011,.011)],tie,.00621)
        # Vary the knot with the tie, easing from the blade through a
        # narrow four-in-hand dimple and over the return below the collar.
        from tailoring import tie_knot
        tie_knot(self,lean,sh,tie)
        if self.close_clerk:self.front_panels['tie']=slice(blade,self.fcount)
        for s in (-1,1):
            # The points of the collar turn over the stand and rest on
            # the chest, beginning at the back of the knot. Form the
            # curved return as a second layer with a narrow rolled hem.
            v=np.linspace(0.,1.,21)[:,None]
            u=np.linspace(0.,1.,12)[None,:]
            if self.close_clerk:
                # Take the roll line from the rounded stand. Let the long
                # points curl gently onto the shirt instead of standing out.
                rim=levels[4][::s]
                edge=np.stack([np.interp(u*(8.675-.425*s),np.arange(len(rim)),col) for col in rim.T],axis=-1)
                xx=edge[:,:,0]*(1.-v**1.72)+s*(.0306+.00067*s+.0022*u)*v**1.72
                zz=edge[:,:,2]*(1.-v)+(sh-.014+.00115*s+.0018*u)*v
                zz+=.0019*np.sin(pi*u)*np.sin(pi*v)
                lift=.00553+.0027*np.sin(pi*u)*np.sin(pi*v)
                lift+=.0008*np.sin(4.1*u+3.5*v+s)*np.sin(pi*v)
                cut=np.minimum(zz,sh+.0325)
                xyz=drape(xx-shift*(sh-cut)/(sh-hip),cut,lift)
                xyz[:,:,2]=zz
                roll=np.clip((edge[:,:,2]-zz)/(edge[:,:,2]-sh-.0325),0.,1.)
                root=edge[:,:,1]-.00208-.00145*u*u
                xyz[:,:,1]=root+(xyz[:,:,1]-root)*roll-.0011*np.sin(pi*roll)
                xyz[:,:,1]+=.0016*np.exp(-((v-.327)/.19)**4-((u-.10)/.189)**4)
                # Roll the bias gently away from the knot, tapering back to
                # the seated tips and the neck seam at opposite ends.
                ease=np.sin(pi*v)*np.exp(-((v-.32)/.35)**2)
                ridge=wave((u-.41-.21*v-.055*s)/.195)
                xyz[:,:,1]-=ease*(np.sin(pi*u)*(.00058+.00155*ridge)+.00084*u**6)
                for _ in range(2):
                    xyz[1:-1,:,1]=.5*xyz[1:-1,:,1]+.25*(xyz[2:,:,1]+xyz[:-2,:,1])
                collar=turned_edges(xyz,.00111+.00031*np.sin(pi*v)[:,:,None])
                self.front_piece('point'+str(s),collar,LINEN*1.014,winding=-s)
                self.cord(xyz[:,0],.00046,LINEN*.966)
                self.cord(xyz[:,1],.00019,LINEN*.983)
            else:
                x0=s*(.00052+.03064*v**1.61)
                x1=s*(.0528+.0005*s-.02047*v**1.91)
                xx=x0+(x1-x0)*u
                zz=sh+.057+.004*u-.071*v+.001*s+.0034*np.sin(u*pi)*(1.-v)
                xyz=front(xx,zz,.013+.0037*np.sin(u*pi)+.0016*s*np.sin(v*5.2))
                # The upper edge wraps over the neck ring, leaving the
                # collar ends free of the coat as the actor turns.
                cy=lean-.0138-.0631*np.sqrt(1.-np.clip((xx/.065)**2,0.,1.))
                h=(1.-v)**3
                xyz[:,:,1]+=(cy-xyz[:,:,1])*h+.0041*h*u**3
                xyz[:,:,1]-=.0019*np.sin(pi*v)**2+.0042*np.exp(-((v-.073)/.14)**2)
                xyz[:,:,2]+=.0036*np.sin(3.6*u+3.1*v)*v*(1-v)
                hem=xyz.copy()
                hem[:,:,1]+=.0014
                hem[:,:,2]-=.00059
                collar=np.concatenate((xyz,hem[:,::-1,:]),axis=1)
                self.sheet(collar[:,::s,:],LINEN*1.014,cap=True)
                self.cord(xyz[:,0],.00061,LINEN*.926)
                self.cord(xyz[:,1],.00023,LINEN*.965)
            # The gorge and the top of the folded lapel meet on a bias.
            # A short, tapered notch catches light above the folded edge.
            for facing in (False,True):
                u=np.linspace(0,1,15)[None,:]
                v=np.linspace(0,1,12 if facing else 35)[:,None]
                if self.close_clerk:
                    # Fold the outside edge close to the chest. The collar
                    # follows the gorge seam, opening only at the notch.
                    u=u-.61*np.sin(tau*u)/tau
                    if facing:
                        ex=.0576-.0062*v**1.32
                        wid=.0452*(1.-v)**.86+.0144*v
                        t=.0452*u/.057
                        notch=np.maximum(0.,(u-.61)/.39)
                        rise=-.014*t-.007*t*t+.00041+.00825*notch**1.14
                        zz=sh+rise*(1.-v)+(.0346-.0056*u+.00077*np.sin(pi*u))*v
                    else:
                        ex=.001+.0566*v**.79+.00158*np.exp(-(v/.039)**2)
                        wid=.005+.052*v+.015*np.sin(v*pi)
                        t=u
                        zz=chest-.120+.225*v-.014*u*v**3-.007*u**2*v**6
                    xx=s*(ex+u*wid)
                    h=.00405+.00317*(1.-t)**2+.00375*np.sin(pi*t)
                    if facing:
                        h=h*(1.-v)+(.0038+.0026*(1.-u)+.0017*np.sin(pi*u))*v
                    else:
                        h=h+np.sin(pi*v)*(.00073+.0013*np.sin(pi*u)+.00051*np.sin(8*u+6*v+s))
                        h+=.00185*np.exp(-((u-.28-.037*s)/.19)**2)*np.sin(pi*v)
                        # Press the narrow end flat under the top button.
                        pressed=.0064+.0007*(1.-u)-.0009*np.exp(-(v/.063)**2)
                        h=pressed+(h-pressed)*np.minimum(1.,(wid/.030)**2)
                elif facing:
                    # Upper collar, slightly curved where it rolls under.
                    ex=.0576+.0017*v-.0015*v*v
                    wid=.043*(1.-v)**.77+.0022+.0053*v*v
                    xx=s*(ex+u*wid)
                    zz=sh+.002+.025*v-.012*u*(1.-v)+.007*u*v
                    h=.0032+.0017*np.sin(u*pi)+.0024*(1.-u)
                    # Keep the point above the edge of the white placket,
                    # allowing for a doubled layer underneath the facing.
                    h=h+.00194*(1.-u)**2-.00044*v**2
                else:
                    ex=.001+.0566*v**.79
                    wid=.005+.052*v+.015*np.sin(v*pi)
                    xx=s*(ex+u*wid)
                    zz=chest-.120+.225*v-.014*u*v**3-.007*u**2*v**6
                    roll=.5+.5*np.cos(pi*v)
                    h=.0055+.0024*np.sin(u*pi)+.0011*np.sin(v*pi)
                    h+=.00218*roll*np.sin(.69*pi*u)+.00147*np.exp(-((u-.914)/.114)**2)
                if self.close_clerk:
                    face=drape(xx,zz,h)
                    points=turned_edges(face,.00213)
                else:
                    face=front(xx,zz,h)
                    lining=face[:,::-1,:]+[0.,.0025,-.00066]
                    points=np.concatenate((face,lining),axis=1)
                part=('gorge' if facing else 'lapel')+str(s)
                self.front_piece(part,points,coat*(1.056 if facing else 1.09),winding=s)
                self.cord(face[:,0],.00062 if self.close_clerk else .00086,coat*.902)
                self.cord(face[:,1],.00034 if self.close_clerk else .00041,coat*1.15)
                if not facing:
                    self.cord(face[:,-1],.00089,coat*.922)
                    self.cord(face[:,-2],.00035,coat*1.086)
                self.cord(face[0 if facing else -1],.00043 if self.close_clerk else .00074,coat*.953)
            # Welt pockets, attached flap and subtle thread trim.
            xs=s*np.linspace(.067,.134,7)
            zs=waist-.042-.012*np.linspace(0,1,7)
            self.sheet(np.stack([front(xs,zs-.020,.009),front(xs,zs,.008)])[:,::s,:],
                       coat*1.065,closed=False,cap=False)
            seam(xs,zs,coat*.72,.002,.009)
        # The welt of the breast pocket meets the jacket beside the lapel.
        # Anchor both ends on the chest, then taper the small return lip.
        t=np.linspace(0.,1.,21)
        welt=np.linspace(.085,.135,21)
        edge=chest-.017+.010*t-.0015*np.sin(t*pi)
        welt_depth=.00516+.00105*np.sin(pi*t)
        top=front(welt,edge,welt_depth)
        lower=front(welt,edge-.0077,.00457)
        # A narrow folded edge sits proud of the pocket. Turn the
        # corners back onto the actual chest so light cannot cut through.
        back=front(welt,edge+.00094,-.00069)
        bottom=front(welt,edge-.0082,-.00114)
        rim=front(welt,edge+.00056,welt_depth-.00068)
        self.sheet(np.stack([bottom,lower,top,rim,back],axis=1),coat*.978,cap=True)
        self.cord(rim,.00078,coat*.791)
        self.cord(lower,.00039,coat*1.066)
        # End the closure below the clerk's V. A narrow shank seats the
        # upper button on the lapels without exposing the seam above it.
        ramp=np.linspace(low+.008,chest-(.122 if self.close_clerk else .094),13)
        seam(np.full(13,.009),ramp,coat*.78,.0019,.004)
        for j,zz in enumerate(np.linspace(chest-.111,low+.083,3)):
            pt=front(.002,zz,.006)
            stem=.0021 if self.close_clerk and j==0 else .008
            self.cord([pt,pt+[0,-.004,0],pt+[0,-.006,0]],[stem,.008,.006],INK,'hide',10)

    def yoke_hand(self):
        from grasp import yoke_skin
        arm=self.d['arm1']
        folds=[] if self.src is not None else None
        points,tri,gain,uv,_=yoke_skin(arm['shoulder'],arm['elbow'],yoke_origin(self.d),
                                       (0.,-1.,0.),self.seed,rolled=True,folds=folds,
                                       elbow_detail=self.pole_shirt)
        if folds:self.hand_fields.append((self.vcount,folds[0]))
        self.fcount+=len(tri)
        if self.src is not None:
            tint=np.ones((len(tri),3,4),'f')
            tint[:,:,:3]=np.clip(self.skin*gain[tri]*np.array([.969,.936,.925]),0.,255.)
            slot=np.full(len(tri),self.src['skin'],dtype='i')
            self.sections.append((points,tri+self.vcount,slot,tint,uv))
            self.vcount+=len(points)

    def bag_hand(self):
        from grasp import articulate,bind,fit_wrist
        from handmesh import palm,forearm
        origin,forward,across,dorsal,size=bag_frame(self.d)
        arm=self.d['arm1']
        elbow,wrist=map(np.asarray,(arm['elbow'],arm['wrist']))
        _,tri,uv,_,rim=palm()
        hand=articulate(1.,0.,0.,.43,self.seed,1,-1)
        centre=wrist+(origin-wrist)/size
        pts,_,edge,_=fit_wrist(hand,centre,forward,across,dorsal,elbow,1)
        pts=wrist+(pts-wrist)*size
        gain=(1.+bind()[3])*np.array([.942,.905,.892])
        if self.suit:
            pts=linen_wrist(pts,arm)
        if self.d['role']=='lady':
            pts,tri,gain,uv,_=forearm(pts,tri,gain,uv,rim,elbow,wrist,edge,self.seed,size)
        self.fcount+=len(tri)
        if self.src is not None:
            tint=np.ones((len(tri),3,4),'f')
            tint[:,:,:3]=np.clip(self.skin*gain[tri],0.,255.)
            slot=np.full(len(tri),self.src['skin'],dtype='i')
            self.sections.append((pts,tri+self.vcount,slot,tint,uv))
            self.vcount+=len(pts)

    def hand(self,side):
        d=self.d
        s=int(side)
        arm=d['arm'+side]
        wr=np.array(arm['wrist'])
        hand=np.array(d['hand'+side])
        bag=d['bag'] and s==1
        pole=arm['holding']
        if pole:return self.yoke_hand()
        if self.src is not None:
            from knuckles import creases
            values=creases()
            if d['role']=='clerk' and d['seed']==3474:
                from grasp import lift_field
                values=lift_field(values)
            self.hand_fields.append((self.vcount,values))
        if bag:return self.bag_hand()
        import ledger
        if s==-1 and ledger.held(d):return ledger.append(self)
        # Transverse direction on a relaxed left or right hand. Carrying
        # hands have a fixed grip axis along the handle or shoulder yoke.
        axis=unit(hand-wr)
        across=np.array([0.,1.,0.])
        if abs(axis[1])>.82:
            across=np.array([1.,0.,0.])
        across=unit(across-axis*axis.dot(across))
        outward=np.cross(axis,across)
        if outward[0]<0:outward*=-1
        outward*=s
        # In the swing phase the palm faces the leg and the thumb
        # points slightly forward. The creases at the wrist follow it.
        phi=.519+.174*sin(self.seed*1.62+s*1.12)+.137*s
        if self.suit:
            phi+=.29 if s<0 else .118*cos(self.seed+.41)
            if d['role']=='clerk' and d['seed']==3474:
                phi+=.310 if s>0 else (.25)
        elif d['manual']:
            phi+=.211+.072*sin(1.31*self.seed+s)
            if d['carrier']:
                # A palm on the free side turns clear of the thigh to
                # counterbalance the load. Leave the gripping wrist fixed.
                phi+=0.693+.056*cos(.95*self.seed) if d['role']=='farmer' else .52-.047*sin(.71*self.seed)
        # Let the returning hand trail with a slight inward curl. The
        # forearm, palm and the distal phalanges share the same axis.
        curl=0.
        if d.get('resting_side'):
            phi+=.17*s
            curl=.191 if s==1 else .344
        elif d['role']=='lady' and d['bag']:
            phi+=.304
            curl=.215
        elif d['role']=='gentry' and d['bag']:
            phi+=0.696
            curl=0.069
        across,outward=(cos(phi)*across+sin(phi)*outward,
                        cos(phi)*outward-sin(phi)*across)
        axis=unit(axis-outward*(.067+.047*cos(self.seed+s)))
        outward=unit(outward-axis*axis.dot(outward))
        if d['role']=='police':
            axis=unit(np.array([-.53*s,.068,-.89]))
            outward=np.array([0.,1.,.068])
            across=unit(np.cross(axis,outward))*s
            outward=unit(outward-axis*np.dot(axis,outward))
        if d['role']=='kimono':
            # Turn both palms towards the body. The upper hand rests across
            # the lower fingers with the thumbs on the upper edge.
            axis=unit(.56*unit(wr-arm['elbow'])+.44*unit(np.array([-.772*s,-.213,-.504 if s<0 else -.327])))
            outward=unit(np.array([s*.173,-1.,.318]))
            across=unit(np.cross(axis,outward))
            if across[2]>.0:across*=-1
            outward=unit(outward-axis*axis.dot(outward))
        # Include the webs, nail folds and thenar eminence from the
        # same HM08 base used for the head. A closed wrist would show
        # below a shirt cuff, so the boundary lies inside the sleeve.
        from handmesh import hand as free_hand
        size=.872 if d['skirt'] else .936 if self.suit else .947+.031*cos(self.seed)
        exposed=d['manual'] or d['role']=='lady'
        elbow=arm['elbow'] if exposed else None
        clerk=d['role']=='clerk' and d['seed']==3474
        spread=1. if d['carrier'] or d['role']=='gentry' else .570 if clerk else 0.
        points,tri,gain,uv,_=free_hand(wr,across,axis,outward,self.seed+s,size,elbow,curl,
                                       loose=spread,broad_pads=clerk)
        if self.suit and self.src is not None:
            # Fit the open cuff to the actual free wrist. Measure the
            # oval below its edge, retaining ease for the hand to turn.
            cuff=self.shirt_cuffs[s]
            fore=unit(wr-arm['elbow'])
            q=points-wr
            span=q[(q@fore)<.0145]
            edge=cuff[-5]-wr
            radial=unit(edge-(edge@fore)[:,None]*fore)
            reach=(span@radial.T).max(axis=0)
            for _ in range(2):
                reach=.56*reach+.22*(np.roll(reach,1)+np.roll(reach,-1))
            gap=np.maximum(.0282,reach+.0049)
            dr=np.maximum(0.,np.sum(edge*radial,axis=1)-gap)
            weight=np.clip(((cuff-wr)@fore+.022)/.022,0.,1.)
            weight=weight*weight*(3.-2.*weight)
            weight[-5:]=1.
            cuff-=(weight*dr)[...,None]*radial
        if self.suit:
            gain*=np.array([.879,.839,.815])
        elif exposed:
            gain*=np.array([.958,.914,.912])
        self.fcount+=len(tri)
        if self.src is not None:
            tint=np.ones((len(tri),3,4),'f')
            tint[:,:,:3]=np.clip(self.skin*gain[tri],0.,255.)
            slot=np.full(len(tri),self.src['skin'],dtype='i')
            self.sections.append((points,tri+self.vcount,slot,tint,uv))
            self.vcount+=len(points)

    def cargo(self):
        from basketry import load
        load(self)

    def satchel(self):
        # Same hand clearance, different gussets, lid depths and locks.
        # A single-lock document case is narrower than the paired straps.
        d=self.d
        case=self.suit or d['role']=='student'
        cut=d['seed']%5
        single=case and cut in (0,3)
        if case:
            w,l,h=((.041,.153,.202),(.051,.172,.235),(.049,.178,.231),
                   (.044,.158,.216),(.0535,.184,.241))[cut]
        else:w,l,h=(.0475,.113,.159)
        flap_drop=.023 if single else .006 if cut==1 else 0.
        grip,_,_,_,size=bag_frame(d)
        top=grip-[0.,0.,.075]
        base=self.colour('bag')
        if case:
            base=.31*base+.69*np.array(((84,47,27),(83,49,37),(60,40,28),
                                        (26,28,27),(96,56,29))[cut])
        brass=BRASS*np.array((.74,.79,.91)) if single else BRASS
        n=28 if self.high else 20
        t=np.arange(n)*tau/n
        def box_loop(width,depth,z):
            curve=lambda q:np.sign(q)*np.abs(q)**(.163 if single else .245)
            return top+np.stack((curve(np.cos(t))*width,curve(np.sin(t))*depth,
                                 z+np.zeros(n)),axis=1)
        shell=np.array([box_loop(w*mult,l*(.92+.08*mult),z)
                        for z,mult in ((-h,.89),(-h+.006,.987),(-h+.017,1.),
                                       (-.087,.958),(-.042,1.),(-.012,.97),(-.005,.89))])
        # Burnishing and handling wear concentrate along the curves.
        scuff=np.abs(np.sin(2*t))[None,:]**3
        shade=1.+.111*scuff+.029*np.sin(4*t[None,:]+self.seed+shell[:,:,2]*18.)
        self.sheet(shell,shade[...,None]*base,'hide')
        flap=np.array([box_loop((w+.0045)*mult,l+.001,z)
                       for z,mult in ((-.072-flap_drop,.967),(-.068-flap_drop,1.),(-.015,1.01),
                                      (-.004,.97),(.001,.878))])
        self.sheet(flap,(1.096+.091*scuff+0*flap[:,:,2])[...,None]*base,'hide')
        if self.high:
            inset=box_loop(w*1.09,l+.001,-.059-flap_drop)
            self.cord(np.vstack((inset,inset[:1])),.00155,base*1.49,'hide')
        for z,k in ((-.067-flap_drop,1.07),(-h+.009,.981)):
            pts=box_loop(w*k,l,z)
            self.cord(np.vstack((pts,pts[:1])),.0026,base*.76,'hide')
        for side in (-1,1):
            # Raised piped sides, bent leather handle and riveted brackets.
            x=w+.005
            self.cord(top+np.array([(.84*w,side*l*.922,-h+.005),(.91*w,side*l*.924,-.102),
                                    (.92*w,side*l*.933,-.065)]),.00285,base*1.255,'hide')
            if not single or side==1:
                y=0. if single else (.49+.014*cut)*l*side
                centre=top+[0.,y,-flap_drop]
                if self.high or single:
                    # Folded hide extends below the brass buckle.
                    self.cord(centre+np.array([(x-.003,0,-.046),(x-.002,0,-.078),
                                (x-.003,0,-.102),(x-.008,0,-.112)]),
                              [.014,.015,.013,.005],base*.75,'hide',10)
                if single:
                    ring=np.arange(20)*tau/20
                    plate=np.stack([np.stack((np.full_like(ring,x+r),
                        .020*scale*np.sign(np.cos(ring))*np.abs(np.cos(ring))**.36,
                        .014*scale*np.sign(np.sin(ring))*np.abs(np.sin(ring))**.44-.068),axis=-1)
                        for r,scale in ((.002,.89),(.007,1.),(.011,.965),(.012,.80))])
                    self.sheet(centre+plate,brass,'metal')
                    self.cord(centre+np.array([(x+.012,0,-.066),(x+.0139,0,-.066)]),.0028,INK,'metal',10)
                    self.cord(centre+np.array([(x+.0124,0,-.067),(x+.0125,0,-.073)]),.00146,INK,'metal',8)
                else:
                    self.cord(centre+np.array([(x,0,-.052),(x+.002,0,-.056),(x+.002,0,-.077),
                                    (x-.002,0,-.081)]),[.011,.012,.012,.009],brass,'metal',8)
                    self.cord(centre+np.array([(x+.012,0,-.069),(x+.015,0,-.069)]),.004,INK,'metal',8)
            edge=.082*side*size
            self.cord(top+np.array([(0,edge,-.001),(0,edge,.012),(0,edge,.045),
                                    (0,edge*.988,.058),(0,edge*.928,.067),
                                    (0,edge*.86,.072),(0,edge*.807,.075)]),
                      [.009,.0095,.008,.0082,.008,.009,.010],base,'hide',12)
            self.cord(top+np.array([(0,edge,.0),(0,edge,.012)]),.012,BRASS,'metal',14)
        # A cylindrical leather core with a rolled end at the two returns.
        path=np.array([-.069,-.066,-.063,-.060,-.058,.058,.060,.063,.066,.069])
        radii=np.array([.008,.011,.016,.01712,.01712,.01712,.01712,.016,.011,.008])
        self.cord(grip+size*path[:,None]*[0.,1.,0.],size*radii,base*.89,'hide',32)

    def make(self):
        for key,_ in self.d['regions']:
            self.traces.append([key,self.fcount])
            if key=='body':self.body()
            elif key=='bag':self.satchel()
            elif key=='cargo':self.cargo()
            elif key=='head' and self.d['role'] in ('farmer','porter'):
                from basketry import hat
                hat(self)
            elif key.startswith('foot'):self.foot(key[4:])
            elif key.startswith('hand'):self.hand(key[4:])
            elif key.startswith(('arm','fore','cuff','shin','thigh')):self.limb(key)
            else:self.keep(key)
        if self.fitted:
            from tailoring import sew
            sew(self)
        return dict(self.d,regions=self.traces,tris=self.fcount,joints=self.joints,yokes=self.yokes,side_faces=self.side_faces,flanks=self.flanks,
                    skirt_grid=(28,40) if self.high else (19,26))


def material(name,skin=False):
    import bpy
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    link=m.node_tree.links.new
    shader=nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=.57 if skin else .632
    shader.inputs['Specular IOR Level'].default_value=.38 if skin else .31
    if skin:
        shader.inputs['Subsurface Weight'].default_value=.085
        shader.inputs['Subsurface Scale'].default_value=.0029
    else:
        shader.inputs['Coat Weight'].default_value=.037
    vc=nodes.new('ShaderNodeVertexColor')
    vc.layer_name='Tint'
    vc.location=(-300,330)
    link(vc.outputs['Color'],shader.inputs['Base Color'])
    tex=nodes.new('ShaderNodeTexCoord')
    tex.location=(-685,-188)
    noise=nodes.new('ShaderNodeTexNoise')
    noise.location=(-463,-188)
    noise.inputs['Scale'].default_value=342. if skin else 261.
    noise.inputs['Detail'].default_value=2.5
    bump=nodes.new('ShaderNodeBump')
    bump.location=(-200,-188)
    bump.inputs['Strength'].default_value=.180 if skin else .26
    bump.inputs['Distance'].default_value=.00074
    link(tex.outputs['UV'],noise.inputs['Vector'])
    link(noise.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs['Normal'],shader.inputs['Normal'])
    if name=='Street • ledger cloth':
        # Porous bookcloth with a pressed grain. Keep the fingers and
        # upper corners free of the glossy coating used on shoes.
        shader.inputs['Coat Weight'].default_value=0.
        shader.inputs['Roughness'].default_value=.746
        shader.inputs['Specular IOR Level'].default_value=.208
        noise.inputs['Scale'].default_value=189.
        bump.inputs['Strength'].default_value=.119
        bump.inputs['Distance'].default_value=.00021
    if name=='Street • citrus':
        # Each fruit has its own unwrapped surface. Highlight the pores
        # and freckles of a rind without sliding across the moving load.
        noise.inputs['Scale'].default_value=356.
        bump.inputs['Distance'].default_value=.00031
        bump.inputs['Strength'].default_value=.49
        shader.inputs['Roughness'].default_value=.436
        shader.inputs['Specular IOR Level'].default_value=.256
        shader.inputs['Subsurface Weight'].default_value=.076
        shader.inputs['Subsurface Scale'].default_value=.00185
        shader.inputs['Coat Weight'].default_value=.052
        shader.inputs['Coat Roughness'].default_value=.28
        freckle=nodes.new('ShaderNodeTexNoise')
        freckle.location=(-787,648)
        freckle.inputs['Scale'].default_value=81.4
        freckle.inputs['Detail'].default_value=2.1
        link(tex.outputs['UV'],freckle.inputs['Vector'])
        ramp=nodes.new('ShaderNodeValToRGB')
        ramp.location=(-508,629)
        r=ramp.color_ramp
        r.elements[0].position=.229
        r.elements[0].color=(.24,.103,.087,1.)
        r.elements[1].position=.731
        r.elements[1].color=(1.32,1.09,.85,1.)
        r.elements.new(.283).color=(.55,.411,.205,1.)
        r.elements.new(.341).color=(.86,.997,.943,1.)
        tint=nodes.new('ShaderNodeMixRGB')
        tint.location=(-179,482)
        tint.blend_type='MULTIPLY'
        tint.inputs[0].default_value=.878
        link(freckle.outputs['Fac'],ramp.inputs[0])
        link(vc.outputs['Color'],tint.inputs[1])
        link(ramp.outputs[0],tint.inputs[2])
        link(tint.outputs[0],shader.inputs['Base Color'])
    return m


def stage(o,i,d,points,faces,restore,translation):
    """Re-cut on each existing torso and joint set, before creating shape keys."""
    import bpy
    old=o.data
    mats=list(old.materials)
    slot=np.empty(len(old.polygons),dtype='i')
    old.polygons.foreach_get('material_index',slot)
    tint=np.empty((len(faces),4),dtype='f')
    old.color_attributes['Tint'].data.foreach_get('color_srgb',tint.ravel())
    tint[:,:3]*=255.
    uv=np.empty((len(faces),2),dtype='f')
    old.uv_layers.active.uv.foreach_get('vector',uv.ravel())
    cloth=next(j for j,m in enumerate(mats) if m.name.startswith(('Clothing','08 ')))
    metal=next((j for j,m in enumerate(mats) if m.name.startswith('06 ')),None)
    if d['bag']:assert metal is not None
    src=dict(co=points,faces=faces.reshape(-1,3),slot=slot,metal=metal,
             tint=tint.reshape(-1,3,4),uv=uv.reshape(-1,3,2),
             cloth=cloth,skin=len(mats),hide=len(mats)+1)
    mats += [material('10  Street • hands and legs',True),material('08  Street • soles and hide')]
    if d['role'] in ('farmer','porter'):
        src['fruit']=len(mats)
        mats.append(material('Street • citrus'))
        src['bamboo']=next(j for j,m in enumerate(mats) if m.name.startswith('18 '))
    import ledger
    if ledger.held(d):
        src['binding']=len(mats)
        mats.append(material('Street • ledger cloth'))
    cut=Pattern(i,d,src)
    remap=cut.make()
    xyz,tri,slots,tints,uvs=[np.concatenate(chunk) for chunk in zip(*cut.sections)]
    assert len(tri)==remap['tris'] and len(xyz)==cut.vcount
    assert np.isfinite(xyz).all() and np.isfinite(uvs).all()
    tints[:,:,:3]=np.clip(tints[:,:,:3]/255.,0.,1.)
    mesh=bpy.data.meshes.new(old.name+' • fitted')
    for m in mats:mesh.materials.append(m)
    mesh.vertices.add(len(xyz))
    mesh.vertices.foreach_set('co',(xyz@restore+translation).astype('f').ravel())
    mesh.loops.add(tri.size)
    mesh.loops.foreach_set('vertex_index',tri.astype('i').ravel())
    mesh.polygons.add(len(tri))
    mesh.polygons.foreach_set('loop_start',np.arange(0,tri.size,3,dtype='i'))
    mesh.update(calc_edges=True)
    mesh.polygons.foreach_set('material_index',slots.astype('i').ravel())
    mesh.uv_layers.new(name='Takao UV',do_init=False).uv.foreach_set('vector',uvs.astype('f').ravel())
    mesh.color_attributes.new(name='Tint',type='BYTE_COLOR',domain='CORNER').data.foreach_set(
        'color_srgb',tints.astype('f').ravel())
    from knuckles import mark
    mark(mesh,cut.hand_fields)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=1.14)
    mesh.update()
    o.data=mesh
    if old.users==0:bpy.data.meshes.remove(old)
    return remap,xyz,tri.ravel()


def layout(raw):
    # A second, material-independent evaluation of every garment pattern
    # derives the expected face count and part ranges from the original actors.
    return {k:Pattern(int(k),d,None).make() for k,d in raw.items()}


def pressure(points,a,b,c,side,kind):
    """Buckle cloth on the closing side of a moving elbow or knee."""
    v=unit(b-a)
    w=unit(c-b)
    opening=np.linalg.norm(v-w)
    if opening < .018:return
    axis=unit(v+w)
    inside=unit(w-v)
    q=points-b
    height=q@axis
    mask=(np.abs(height)<.13)
    if not mask.any():return
    q=q[mask]
    h=height[mask]
    radial=q-h[:,None]*axis
    field=np.clip(unit(radial)@inside,0.,1.)
    lateral=unit(np.cross(axis,inside))
    fan=q@lateral
    amp=.011 if kind=='leg' else .008
    radius=amp*np.minimum(opening,.96)*field*(
        wave((h+.045+.31*side*fan)/.014)+wave((h-.009-.28*side*fan)/.012)
        +.65*wave((h-.048-.092*side*fan)/.013))
    points[mask]+=unit(radial)*radius[:,None]
