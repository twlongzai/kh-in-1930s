"""Swept cloth and skin surfaces for the quay shot. Coordinates in metres.

The indices, including the seam and toe edges, are invariant over the
entire take so that all corrections can be stored as absolute shape keys.
"""
from functools import lru_cache
from math import cos, exp, pi, sin, tau
from random import Random
import numpy as np
from mathutils import Vector

Z = Vector((0, 0, 1))


def bell(v):
    return exp(-v*v)


@lru_cache(maxsize=36)
def pattern(kind, sides, rows, phase):
    """Generate an asymmetric pattern in garment space, once per panel.

    Every crease has a narrow valley under an overhanging leading edge.
    Slant, length and taper change with the tension points of the garment.
    The two fields describe movement at rest and compression when flexed.
    """
    rng=Random(192907+round(phase*173)+sides*7)
    rand=rng.uniform
    a,t=np.meshgrid(np.arange(sides)*tau/sides,np.linspace(0.,1.,rows))
    shape=np.zeros_like(a)
    joint=np.zeros_like(a)
    sag=np.zeros_like(a)
    def pleat(x,y,height,width,slope,length,amount,cross=False,flex=False):
        u=(a-x+pi)%tau-pi
        v=t-y
        # Unwrap across a seam while varying the line of tension.
        distance,along=(u,v) if cross else (v,u)
        dist=distance-slope*along-(rand(-.29,.29)*width)*np.sin(3*along/length)
        d=dist/width
        taper=np.exp(-(along/length)**2)
        wave=(np.exp(-(d+.54)**2)-.84*np.exp(-((d-1.04)*1.21)**2))*taper
        (joint if flex else shape)[:]+=height*wave
        if not cross:
            sag[:]+=amount*np.exp(-(d*d))*taper
    if kind=='sleeve':
        # The elbow pull is short and oblique. Use a quieter shoulder cap.
        for i in range(13):
            pleat(rand(0,tau),rand(.26,.89),rand(.004,.011),rand(.021,.058),
                  rand(-.16,.16),rand(.44,1.55),.002)
        for i in range(7):
            pleat(rand(0,tau),rand(.39,.77),rand(.004,.009),rand(.15,.33),
                  rand(-.86,.86),rand(.16,.37),0.,True)
        for i in range(3):
            pleat(pi*.5+rand(-.9,.9),.57+i*.124,.0065,.034,rand(-.11,.1),1.67,.001,flex=True)
    elif kind=='trousers':
        # In a squat the outside of the knee is taut. Behind it, cloth
        # concertinas on the inside angle; no ring encircles the entire leg.
        for i in range(12):
            pleat(rand(0,tau),rand(.09,.70),rand(.005,.011),rand(.017,.033),
                  rand(-.092,.092),rand(.46,1.21),.002)
        for i in range(6):
            pleat(rand(.44,2.75),.22+.049*i,rand(.006,.013),.022,
                  rand(-.11,.095),rand(.52,1.07),.001,flex=(i%2==1))
        for i in range(8):
            pleat(rand(0,tau),rand(.48,.78),rand(.004,.009),rand(.13,.28),
                  rand(-2.6,2.6),rand(.08,.21),0.,True)
        # Stretched fabric crossing the patella.
        taut=np.exp(-((t-.34)/.13)**2)*np.maximum(0,-np.sin(a))**2
        joint-=shape*.74*taut
    else:
        # Loose, tucked-in work shirt. Pull lines run towards the waist
        # seam and out of the armholes, gathering excess above the sash.
        for i in range(16):
            pleat(rand(0,tau),rand(.13,.52),rand(.007,.016),rand(.014,.036),
                  rand(-.152,.154),rand(.33,.89),.003)
        for i in range(14):
            pleat(rand(0,tau),rand(.34,.67),rand(.004,.013),rand(.072,.14),
                  rand(-1.11,1.13),rand(.13,.42),0.,True)
        for x in (0,pi):
            for j in (-1,1):
                pleat(x+j*.52,.70,.012,.034,-j*.21,.53,.004)
        for i in range(4):
            pleat(1.5*pi+rand(-1.,1.),.25+.08*i,.014,.029,rand(-.064,.072),.81,.003,flex=True)
    if kind=='trousers':
        # Broad diagonal pulls originate near the hips and dissipate
        # above the knee as the forward foot takes the weight.
        for off in (0,pi):
            for i in range(4):
                pleat(off+rand(-.36,.36),.505+i*.081,
                      rand(.009,.015),rand(.018,.036),(-1)**i*rand(.08,.17),
                      rand(.59,1.15),.003)
    if kind=='shirt':
        for off in (0,pi):
            for i in range(5):
                pleat(off+rand(-.73,.73),.33+.066*i,rand(.006,.013),
                      .023,rand(-.17,.12),rand(.68,1.33),.0035)
        # When a man reaches for the load the shoulder blades draw the
        # cloth away from the spine. Let only the bottom folds bunch up.
        for hand in (-1.,1.):
            for row in range(3):
                pleat(pi*.5+hand*(.69-.113*row),.763-.087*row,
                      rand(.009,.014),rand(.022,.032),hand*rand(.116,.204),
                      rand(.42,.78),.002)
            pleat(pi*.5+hand*.38,.58,.011,.13,hand*1.55,.22,0,True)
            pleat(pi*.5+hand*.41,.68,.006,.038,-hand*.07,.69,.001,flex=True)
        pleat(1.83,.453,.010,.022,.101,.94,.002)
    if kind=='sleeve':
        # Compression gathers below the deltoid, with diagonal tension
        # over the visible outer arm. The central seam passes through it.
        for off in (0,pi):
            bias=(1 if off else -1)*(1 if phase>0 else -1)
            for i in range(3):
                pleat(off+rand(-.31,.24),.477+i*.113,rand(.006,.010),
                      rand(.024,.041),bias*rand(.086,.152),rand(.7,1.32),.001)
            pleat(off-.54*bias,.353,.007,.175,bias*2.09,.21,0.,True)
    if kind=='trousers':
        # Broken diagonal folds over each thigh. These move with the
        # flexion of the knee rather than boiling with the frame number.
        for line in (0,pi):
            hand=1 if (phase>0)==(line>0) else -1
            for row in range(3):
                pleat(line+.18*hand,.612+.059*row,rand(.012,.017),.025,
                       hand*(.095+.04*row),1.14,.002,flex=row==1)
            pleat(line+.31*hand,.14,.010,.026,-hand*.071,1.2,.002,flex=True)
    if kind=='sleeve':
        # Cotton stacks over the roll; a longer pull points to the seam.
        for off in (0,pi):
            hand=1 if (phase>0)==(off>0) else -1
            pleat(off+hand*.19,.439,.008,.039,hand*.168,.86,.001)
            pleat(off-hand*.16,.612,.014,.037,-hand*.12,.79,.002,flex=True)
            pleat(off+hand*.11,.679,.0072,.031,hand*.094,.71,.001)
            # Short crossing turns drain into the cuff on each side.
            for j in range(5):
                pleat(off+rand(-.37,.42),.394+j*.075,rand(.006,.011),
                      rand(.019,.026),hand*(-1)**j*rand(.038,.092),
                      rand(.41,.78),.00067,flex=j%2==0)
    # Secondary crumpling is deliberately smaller than the main creases.
    shape+=.0012*np.sin(10*a+phase+np.sin(7*t+2*a))+.0009*np.cos(4*a+17*t+phase)
    edge=np.clip(np.minimum(t,1-t)*7,0,1)
    return shape*edge,joint*edge,sag*edge


def _hip_load(up):
    t=np.clip((.978-up[2])/.206,0.,1.)
    return t*t*(3.-2.*t)


def _rise(xyz, seat, phase):
    """Drape one trouser leg into half of a common waist and inseam."""
    hip,L,F,U,side=seat
    hip,L,F,U=map(np.asarray,(hip,L,F,U))
    # Outer halves meet the hip band. Both inner halves end on the same
    # saddle curve from the fly to the back seam, in opposite order.
    a=np.arange(48)*tau/48
    c=np.cos(a)
    outer=side*c>0.
    x=-.106*np.sin(a)
    y=np.where(outer,.159*c,0.)
    z=.007-np.where(outer,.043,.101)*c*c
    top=hip+x[:,None]*F+y[:,None]*L+z[:,None]*U
    # Leave the knee untouched. Ease the last pattern stations towards
    # the waist, keeping the side seams aligned as the thigh swings.
    start=45
    base=xyz[start].copy()
    d=(base-xyz[start-4]).mean(axis=0)
    d/=max(.001,np.linalg.norm(d))
    length=np.linalg.norm(top-base,axis=1,keepdims=True)
    crouch=np.clip(.83-d@U,0.,1.)
    first=base+d*((.31-.18*crouch)*length)
    last=top-(.26-.138*crouch)*length*U+np.minimum(0.,side*c[:,None])**2*side*.013*L
    q=np.linspace(0.,1.,len(xyz)-start)[:,None,None]
    gather=np.sin(2.*pi*q+phase+np.sin(5*a[:,None])+2.9*a[:,None])
    diagonal=(.0046-.0044*crouch)*gather*np.sin(pi*q)**2
    norm=c[:,None]*L-np.sin(a[:,None])*F
    xyz[start:]=((1.-q)**3*base+3*q*(1.-q)**2*first+
                 3*q*q*(1.-q)*last+q**3*top+diagonal*norm)
    # Round the transition into the pattern and keep the two inner
    # surfaces on their respective sides until they are sewn together.
    for _ in range(9):
        strip=xyz[start-2:-1]
        along=.5*(xyz[start-3:-2]+xyz[start-1:])-strip
        cross=.5*(np.roll(strip,1,axis=1)+np.roll(strip,-1,axis=1))-strip
        strip+=.44*along+.15*cross
    # Under a deep crouch the outer leg has a much shorter route into
    # the seat. Ease its direction around the thigh before joining the belt.
    outer_side=np.maximum(0.,side*c[:,None])**4
    xyz[start:]+=crouch*outer_side*np.sin(pi*q)**2*(.008*side*L-.061*np.sin(a[:,None])*U)
    gap=side*((xyz[start:-1]-hip)@L)
    correction=.5*(np.sqrt(gap**2+(.007*(1.-q[:-1,:,0]))**2)-gap)
    xyz[start:-1]+=side*correction[:,:,None]*L
    # The back of each thigh carries the seat forward as the hips fold.
    # Take up slack below the hip instead of doubling back over the leg.
    under=9.48*q**3*(1.-q)*np.maximum(0.,np.sin(a[:,None]))**2.2
    draw=.025*F-.053*U+.041*side*(1.-.47*side*c[:,None])*L
    xyz[start:]+=_hip_load(U)*under*draw


_WELT=((-.0029,-.001),(-.0015,.00057),(.0008,.00082),(.0014,.0003),(.0028,-.001))


def side_seam(g,lower,upper,color):
    """Continue both rows of stitching from trouser hem to waist.

    The pressed allowance and each short thread use the tangent of the
    posed side seam. A projection from the thigh axis alone twists the
    thread into the hip during a squat.
    """
    strips=np.concatenate((lower,np.asarray(upper)),axis=0)
    path=strips[:,1]
    tangent=np.gradient(path,axis=0)
    def unit(v):
        return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-7)
    tangent=unit(tangent)
    normal=unit(np.cross(strips[:,2]-strips[:,0],tangent))
    across=np.cross(tangent,normal)
    offsets=((-6.2,-1.5),(-5.66,.57),(-4.86,1.01),(-3.63,1.16),
             (-2.06,1.04),(-1.1,.93),(-.45,.58),(.31,.49),(.95,1.06),
             (1.8,1.44),(3.45,1.32),(4.72,1.23),(5.6,.63),(6.4,-1.5))
    points=np.stack([path+.001*(w*across+h*normal) for w,h in offsets],axis=1)
    base=len(g.f)
    g.join([Vector(x) for x in points.reshape(-1,3)],len(offsets),len(path),color,'fabric')
    def shade(x):
        return bytes(min(255,round(v*x)) for v in bytes.fromhex(color)).hex()
    if g.first:
        dye=[('fabric',shade(x)) for x in (.83,1.031,1.107,.994,.956,.867,
                                          .764,.874,1.135,1.067,.964,1.046,.854,.7)]
        g.c[base:base+len(offsets)*(len(path)-1)]=dye*(len(path)-1)
    # Short raised stitches remain anchored in material coordinates.
    # Use more, shorter stitches along the widely spaced calf rings.
    lengths=np.linalg.norm(np.diff(path,axis=0),axis=1)
    # Fixed counts through motion. Sample a rest cutting pattern, with
    # a little ease at the knee and tightly spaced stitches above it.
    index=np.arange(len(lengths))
    spacing=np.interp(index,[0,8,21,33,43,52,len(index)-1],
                      [1.62,2.91,3.06,1.25,3.87,3.52,2.94])
    measure=np.r_[0.,np.cumsum(spacing)]
    locations=np.arange(.48,measure[-1]-.14,.96)
    dye=shade(1.34)
    for side in (-1,1):
        j=np.arange(len(locations))
        loc=locations+.044*np.sin(2.52*j+side)
        x=np.interp(loc,measure,np.arange(len(path)))
        row=np.floor(x).astype(int).clip(max=len(path)-2)
        u=(x-row)[:,None]
        def at(a):
            return a[row]+u*(a[row+1]-a[row])
        a=unit(at(across))
        b=unit(at(normal))
        h=unit(at(tangent))
        origin=at(path)+(.00369*side+.00018*np.sin(.94*j+side))[:,None]*a
        origin+=(.00113 if side<0 else .00133)*b
        r=.00049*a
        rings=[]
        half=np.clip(.376*lengths[row]/spacing[row],.00067,.0029)[:,None]
        for t,e,w in ((-1.,-.00034,.51),(-.69,.00019,.89),
                      (.06,.00024,1.),(.76,.00015,.9),(1.,-.00034,.51)):
            centre=origin+(t*half)*h+e*b
            rings.append(np.stack([centre+rho*w*r+elev*.00042*b
                                   for rho,elev in ((-1.,-.52),(-.85,.31),(0.,.88),
                                                    (.84,.32),(1.,-.52))],axis=1))
        stitches=np.stack(rings,axis=1)
        start=len(g.p)
        g.p.extend(Vector(v) for v in stitches.reshape(-1,3))
        if g.first:
            # The underside of each arched stitch is inside the folded
            # cloth. Turn both ends through the surface.
            for part in range(len(locations)):
                k=start+part*25
                for row in range(4):
                    for t in range(4):
                        i=k+row*5+t
                        g.f.append((i,i+1,i+6,i+5))
                        g.c.append(('fabric',dye))


def _hip_turn(g,edge,waist,side,L,U):
    """Ease the outside leg into the waist before pressing its seam."""
    centre=0 if side>0 else 24
    bend=_hip_load(U)
    row=np.arange(-26,7)[:,None]
    col=np.arange(-12,13)[None,:]
    ids=np.where(row<=0,edge+48*row,waist+48*(row-1))+(centre+col)%48
    cloth=np.array([g.p[j] for j in ids.flat]).reshape(*ids.shape,3)
    # The side turn travels up the body when the legs fold. Hold the
    # crotch, front and back seams fixed, along with the sash and knee.
    mask=(.16+.84*bend)*np.cos(pi*col/24.)**2
    for _ in range(48):
        mid=cloth[1:-1,1:-1]
        along=.5*(cloth[:-2,1:-1]+cloth[2:,1:-1])-mid
        across=.5*(cloth[1:-1,:-2]+cloth[1:-1,2:])-mid
        mid+=mask[:,1:-1,None]*(.64*along+.13*across)
    # Short bias folds fan from the hollow of the bent hip. Ease them
    # out over the taut seat and let them open as the load rises.
    u=side*col*pi/24.
    t=(row+26.)/32.
    ridge=(t-.57-.18*np.sin(1.64*u+.21*side)-.052*bend)/.078
    draw=(t-.38+.14*np.sin(2.3*u-.32*side)+.027*bend)/.067
    bias=.0036*(np.exp(-ridge**2)-.68*np.exp(-((ridge-1.22)/.84)**2))
    bias+=.0028*(np.exp(-draw**2)-.61*np.exp(-((draw+.98)/.82)**2))
    cloth+=(mask*bias*np.sin(pi*t)**2)[:,:,None]*(side*np.asarray(L))
    for j,p in zip(ids.flat,cloth.reshape(-1,3)):
        g.p[j]=Vector(p)
    g.welts[centre][-27:]=cloth[:27,11:14]
    if g.first:g.hip_seams.append(ids[:,12])


def waistband(g,rings,hip,L,F,U,color):
    """Sew two open legs together and take a single band into the sash."""
    neg,pos=rings
    indices=[(pos if j<12 or j>36 else neg)+j for j in range(48)]
    if g.first:
        g.hip_seams=[]
        # Use common vertices along the inseam. Their opposing face
        # winding leaves no duplicate surfaces or exposed joint.
        weld={pos+j:neg+(24-j)%48 for j in range(12,37)}
        for j in range(len(g.f)-1,-1,-1):
            face=g.f[j]
            if max(face)>=pos and min(face)<pos+48:
                g.f[j]=tuple(weld.get(k,k) for k in face)
    waist=len(g.p)
    for t,w,d in ((.13,.161,.107),(.27,.162,.109),(.43,.161,.107),
                  (.59,.157,.107),(.71,.153,.11),(.81,.15,.113),
                  (.9,.149,.113),(1.,.145,.107)):
        following=[]
        for j in range(48):
            a=j*tau/48
            z=.007+.133*t-.043*cos(a)**2*(1-t)**2
            gather=sin(pi*t)*(.0029*sin(8*a+1.6*t)+.0021*cos(4*a-3*t))
            following.append(len(g.p))
            g.p.append(hip+U*z+L*((w+gather)*cos(a))-F*((d+gather)*sin(a)))
        if g.first:
            for j in range(48):
                k=(j+1)%48
                g.f.append((indices[j],indices[k],following[k],following[j]))
                g.c.append(('fabric',color))
        indices=following
    if g.first:
        g.f.append(tuple(indices))
        g.c.append(('fabric',color))
    # The final loop is hidden by the lower turn of the sash.
    for j,start,side in ((0,pos,1),(24,neg,-1)):
        _hip_turn(g,start,waist,side,L,U)
        points=[[g.p[waist+48*r+(j+k)%48] for k in (-1,0,1)] for r in range(7)]
        side_seam(g,g.welts[j],points,color)


def _elbow_pull(g,bend):
    # The eastbound worker's left sleeve has the extra turn of cotton.
    # The two men's lateral axes point in opposite directions.
    if g.across[1]>0. and g.sleeve_side>0:
        return bend*(.78+.22*_hip_load(g.up))
    return 0.


def _pull(g,xyz,kind,phase,bend):
    """Let the bias tighten and release across the back and outer arm."""
    rows,n,_=xyz.shape
    r=np.arange(rows)[:,None]
    a=np.arange(n)[None,:]*tau/n
    load=_hip_load(g.up)
    def ridge(q):
        return np.exp(-q*q)-.73*np.exp(-((q-1.34)/.83)**2)
    if kind=='shirt':
        # Two oblique pulls between the shoulder blades and the sash.
        # Leave the cut edges at the sleeve and collar untouched.
        back=np.clip((np.sin(a)-.46)/.38,0.,1.)
        patch=back**2*np.clip((r-21.)/9.,0.,1.)*np.clip((53.-r)/8.,0.,1.)
        bias=np.sin(2.*a+.43*phase)
        q=(r-38.+5.6*bias+2.33*load)/1.93
        lower=(r-31.+2.9*bias-1.72*np.sin(3*a+phase)-1.94*load)/1.69
        relief=patch*(.0022+.0025*load)*(ridge(q)+.74*ridge(lower))
        normal=np.cos(a)[:,:,None]*g.across-np.sin(a)[:,:,None]*g.forward
    else:
        # Compression travels from the elbow towards the shoulder
        # along the outside seam, away from the sewn armhole.
        outer=np.maximum(0.,g.sleeve_side*np.cos(a))**3
        patch=outer*np.clip((r-12.)/7.,0.,1.)*np.clip((46.-r)/7.,0.,1.)
        q=(r-26.6-7.6*np.sin(a+.23*phase)+2.24*bend-.97*load)/2.25
        lower=(r-36.8+10.3*np.sin(a-.31*phase)-1.94*bend+1.61*load)/2.11
        relief=patch*(.0014+.0022*bend)*(ridge(q)+.81*ridge(lower))
        press=_elbow_pull(g,bend)
        if press:
            # A long pull crosses the welt. A shorter fold gathers
            # below it as the elbow bends and releases on extension.
            wide=np.exp(-(2.*np.sin((a+.18)/2.)/.88)**2)
            short=np.exp(-(2.*np.sin((a+.15)/2.)/.63)**2)
            x=(r-22.8-8.3*np.sin(a-.06)-2.4*press+2.1*load)/2.18
            y=(r-31.4-5.2*np.sin(a-.08)+1.4*bend-1.06*load)/2.45
            fade=np.clip((r-13.)/7.,0.,1.)*np.clip((45.-r)/6.,0.,1.)
            relief+=press*fade*(.0074*wide*ridge(x)+.0058*short*ridge(y))
        normal=xyz-xyz.mean(axis=1,keepdims=True)
        normal/=np.linalg.norm(normal,axis=2,keepdims=True).clip(1.e-6)
    xyz+=relief[:,:,None]*normal


def panel(g, path, axis, color, n, kind, phase, bend=0., seat=None, flex=None):
    """Loft an elliptic garment and edge-stitch the two side seams."""
    rings=[]
    for r,s in zip(path,path[1:]):
        p,w=r[:2]
        q,v=s[:2]
        h=r[-1]
        l=s[-1]
        for t in (0.,1/3,2/3):
            rings.append((p.lerp(q,t),w+(v-w)*t,h+(l-h)*t))
    rings.append((path[-1][0],path[-1][1],path[-1][-1]))
    pos=np.array([r[0] for r in rings])
    d=np.diff(pos,axis=0)
    d/=np.linalg.norm(d,axis=1,keepdims=True).clip(1e-6)
    tangent=np.vstack((d[0],d[:-1]+d[1:],d[-1]))
    tangent/=np.linalg.norm(tangent,axis=1,keepdims=True).clip(1e-6)
    if kind=='trousers':
        # A sharp squat turns the centre line faster than a cloth cylinder
        # can follow. Spread the bend over a physical length, using a
        # constant-angle sweep to avoid turning the inner knee inside out.
        s=np.r_[0., np.cumsum(np.linalg.norm(np.diff(pos,axis=0),axis=1))]
        center=(s[12]+s[33])*.5
        u=np.clip(.5+(s-center)/.252,0.,1.)[:,None]
        theta=np.arccos(np.clip(tangent[0]@tangent[-1],-1.,1.))
        if theta>.001:
            tangent=(np.sin((1.-u)*theta)*tangent[0]+np.sin(u*theta)*tangent[-1])/sin(theta)
    e=np.asarray(axis)
    u=e-(tangent@e)[:,None]*tangent
    u/=np.linalg.norm(u,axis=1,keepdims=True).clip(1e-6)
    v=np.cross(tangent,u)
    r,h=np.asarray([p[1:] for p in rings]).T
    a=np.arange(n)[None,:]*tau/n
    t=np.linspace(0,1,len(pos))[:,None]
    shape,joint,droop=pattern(kind,n,len(rings),phase)
    raised=shape+joint*bend
    if kind=='shirt':
        # A flatter front placket and a relaxed back.
        raised=raised*(1-.89*np.maximum(0,-np.sin(a))**28)
        # The waist is already gathered in _torso. Keep the hem bands
        # in order where their spacing is narrower than a relaxed fold.
        droop=droop*(.24+.76*np.clip((t-.27)*7,0.,1.))
        raised=raised*(.56+.44*np.clip((t-.27)*7,0.,1.))
    if kind=='trousers':
        raised=raised*(1-.7*np.clip((t-.73)*6,0,1))
    # Press the lower leg into the roll and keep upper-arm fabric from
    # emerging through its cuff. Leave enough slack above both edges.
    if kind=='sleeve':
        # Oblique compression lines pile above the inner seam and die
        # out on the stretched outer cap. Their apex shifts with elbow flexion.
        for off,slant in ((0.,.122),(pi,-.106)):
            local=np.sin(a-off+phase*.42)
            taper=np.maximum(0.,np.cos(a-off))**3
            for row,centre in enumerate((.513,.632,.697)):
                offset=.022*np.cos(a*3.+phase+row)+.017*np.sin(phase+1.72*row)
                bias=slant*(1.25-.24*row+.24*sin(phase+off))*local+offset
                z=(t-centre-bias-.021*bend*(row-1))/.023
                raised+=taper*(.0024+.0052*bend)*(np.exp(-z*z)-.72*np.exp(-(z-1.31)**2))
        # Diagonal tension starts at the inside of the cuff. A broad,
        # low ridge gives way to a thinner crease underneath.
        wave=np.sin(a-.29*phase)
        shadow=np.maximum(0.,np.cos(a-.29*phase-.2))**4
        pinch=(t-.569-.149*wave-.043*sin(phase)-.048*bend)/.036
        raised+=shadow*(.0037+.0032*bend)*(np.exp(-pinch**2)-.66*np.exp(-((pinch-.98)*1.35)**2))
        # Pull out the stacked folds as the worker lowers his arm.
        raised*=np.clip((.724-t)*17.,0.,1.)*(.72+.26*bend)
        raised+=.0026*(1.-bend)*np.sin(3*a+7*t+phase)*np.exp(-((t-.512)/.153)**2)
        droop=droop*np.clip((.76-t)*15.,0.,1.)
        if flex is not None:
            # Use the actual bend plane. The two elbow creases follow the
            # inside of the lifted arm, and unfold as the case settles.
            compression=np.arctan2(np.asarray(flex)@v[-1],np.asarray(flex)@u[-1])
            da=a-compression
            falloff=np.clip((.805-t)*17.,0.,1.)
            for at,slant,run,depth in ((.689,.057,.91,.0058),(.744,-.038,.73,.0034)):
                z=(t-at-slant*np.sin(da+.32*phase)-.018*np.sin(2*da-.5*phase))/.022
                width=np.exp(-(2.*np.sin((da-.29*phase)/2.)/run)**2)
                raised+=width*falloff*bend*depth*(np.exp(-z*z)-.77*np.exp(-((z-1.45)/.87)**2))
    if kind=='trousers':
        raised*=np.clip((t-.08)*14.,0.,1.)
    raised=.023*np.tanh(raised/.023)
    # Build a welt, narrow pucker and seam shadow into the surface.
    raised+=.0017*np.maximum(0,np.cos(2*a))**52
    xyz=pos[:,None,:]+u[:,None,:]*((r[:,None]+raised)*np.cos(a))[:,:,None]
    xyz+=v[:,None,:]*((h[:,None]+raised)*np.sin(a))[:,:,None]
    xyz+=tangent[:,None,:]*droop[:,:,None]
    if kind=='trousers':
        # At the knee the bent surface and the shorter spacing of the
        # thigh rings can twist a single cloth quad across its diagonal.
        # Relax both directions of the weave before placing the seams.
        weight=np.exp(-((t-.415)/.116)**4)[:,:,None]
        for _ in range(6):
            along=.5*(xyz[:-2]+xyz[2:])
            around=.5*(np.roll(xyz,1,axis=1)+np.roll(xyz,-1,axis=1))
            xyz[1:-1]+=weight[1:-1]*(.46*along+.26*around[1:-1]-.72*xyz[1:-1])
    # Press jagged diagonals out of the closely spaced loops, retaining
    # more detail where the pattern stations are farther apart.
    distance=.5*np.linalg.norm(pos[2:]-pos[:-2],axis=1)
    dense=np.clip((.012-distance)/.010,0,1)[:,None,None]
    for _ in range(5):
        along=.5*(xyz[:-2]+xyz[2:])-xyz[1:-1]
        across=.5*(np.roll(xyz,1,axis=1)+np.roll(xyz,-1,axis=1))-xyz
        xyz[1:-1]+=(.16+.29*dense)*along+.086*across[1:-1]
    if seat is not None:
        _rise(xyz,seat,phase)
    fitted=hasattr(g,'cuts') and kind in ('shirt','sleeve')
    if fitted:
        import armscye
        first,start=len(g.f),len(g.p)
        if kind=='shirt':keep=armscye.cut(g,xyz)
        else:rim=armscye.arm(g,xyz,phase,bend)
        _pull(g,xyz,kind,phase,bend)
    g.join([Vector(p) for p in xyz.reshape(-1,3)],n,len(rings),color,'fabric')
    if fitted:
        if kind=='shirt':armscye.trim(g,first,keep)
        else:armscye.weld(g,first,start,rim,len(rings))
    if kind=='sleeve':
        g.inner_sleeve=xyz[-20:].copy()
    edge_start=len(g.p)-n
    if seat is not None and g.first:
        g.f.pop()
        g.c.pop()
    if seat is not None:
        if not hasattr(g,'welts'):
            g.welts={}
        j=0 if seat[-1]>0 else n//2
        g.welts[j]=xyz[:,[(j-1)%n,j,(j+1)%n],:].copy()
        return edge_start
    light=bytes([min(255,round(c*1.045)) for c in bytes.fromhex(color)]).hex()
    shade=bytes([round(c*.915) for c in bytes.fromhex(color)]).hex()
    # Turned seams follow the deformed panel, including the outer leg.
    edges=(0,n//2)
    for j in edges:
        row=xyz[:,j,:]
        normal=u if j==0 else -u
        across=np.cross(tangent,normal)
        if fitted:
            tangent_here=np.gradient(row,axis=0)
            normal=np.cross(xyz[:,(j+1)%n]-xyz[:,(j-1)%n],tangent_here)
            normal/=np.linalg.norm(normal,axis=1,keepdims=True).clip(1.e-8)
            across=np.cross(tangent_here,normal)
            across/=np.linalg.norm(across,axis=1,keepdims=True).clip(1.e-8)
        edge=row+normal*.00016
        welt=[edge+off*across+out*normal for off,out in _WELT]
        first=len(g.f)
        trail=np.stack(welt,axis=1)
        if fitted and kind=='shirt':
            if not hasattr(g,'welt_ends'):
                g.welt_ends={}
            side=1 if j==0 else -1
            # Both pieces meet at a shared shoulder ring. Keep the
            # upper return off the hidden strip inside the armhole.
            g.welt_ends[side]=trail[54].copy()
            # The flat return of the last shirt ring is visible between
            # the shoulder and the folded collar. Follow it to the neck,
            # then sink the seam allowance under the stand.
            u0=xyz[-1].mean(0)
            d=u0-row[-1]
            t=np.linspace(0.,1.,13)[1:,None,None]
            # Press the last stitch tangentially, easing both the width
            # and the relief to zero where they pass under the collar.
            last=row[-1]-row[-2]
            last/=max(np.linalg.norm(last),1.e-8)
            reach=.46*d
            handle=last*np.linalg.norm(reach)
            path=t*reach+(handle-reach)*t*(1.-t)**3
            path-=tangent[-1]*(.0025*t**3+.0034*t*t*(1.-t))
            wt=1.-.71*t**1.25
            outer=row[-1]+path+(trail[-1]-row[-1])*wt
            shoulder=np.concatenate([trail[54:],outer])
            for end in (trail[:43],shoulder):
                g.join([Vector(v) for v in end.reshape(-1,3)],5,len(end),color,'fabric')
            continue
        if fitted and kind=='sleeve' and (j==0)==(g.sleeve_side==1):
            # Carry the same thread over the shared join. The two
            # grain directions run in opposite senses at this edge.
            end=g.welt_ends[g.sleeve_side]
            if np.linalg.norm(trail[0]-end[::-1])<np.linalg.norm(trail[0]-end):
                end=end[::-1]
            trail[0]=end
            trail[1]=.31*end+.46*trail[1]+.23*trail[2]
        g.join([Vector(p) for p in trail.reshape(-1,3)],5,len(rings),color,'fabric')
        if g.first:
            for k in range(len(rings)-1):
                g.c[first+5*k+1]=('fabric',light)
                g.c[first+5*k+3]=('fabric',shade)
    return edge_start


def upper_sleeve(g,sh,elbow,wrist,L,coat,binding,phase,seed,*,roll_up=0.):
    """Fit the underfold to its own sleeve at the current elbow angle."""
    def ease(t):
        t=min(1.,max(0.,t))
        return t*t*(3.-2.*t)
    sleeve=[(-.205,.042),(-.148,.06),(-.089,.068),(-.012,.072),(.083,.076),
            (.165,.073),(.235,.073),(.312,.071),(.39,.068),(.46,.07),
            (.50,.066),(.548,.064),(.603,.062),(.629,.060),(.658,.057),
            (.679,.0558),(.704,.0544),(.738,.0525),(.764,.0505),(.788,.0483)]
    bend=min(1.,max(0.,(1.-(elbow-sh).normalized().dot((wrist-elbow).normalized()))*1.27))
    # The cut end turns inside the roll on both the straight and bent
    # arms. Pull the last few stations up with the fitted cuff.
    if roll_up:
        # A loaded shoulder pole brings the hand back towards the collar.
        # Roll up the working sleeve above the bent forearm, distributing
        # the extra cloth over the full upper arm instead of the last fold.
        sleeve=[(t-(.021+roll_up)*bend*ease((t-.16)/.51),r) for t,r in sleeve]
    else:
        sleeve=[(t-.021*bend*ease((t-.508)/.163),r) for t,r in sleeve]
    panel(g,[(sh.lerp(elbow,t),r) for t,r in sleeve],L,coat,44,
          'sleeve',phase,bend,flex=wrist-elbow)
    tug=(.021+roll_up)*bend
    if hasattr(g,'cuts'):
        # Show some of the shirt's original dye through the turned cloth.
        dye=bytes.fromhex(coat)
        binding=bytes(round(.43*x+.57*y) for x,y in zip(dye,bytes.fromhex(binding))).hex()
    turned_sleeve(g,sh,elbow,L,binding,
           .732-tug,.904-tug,.0703,seed,bend,wrist-elbow)


def turned_sleeve(g,start,end,axis,color,lower,upper,rad,seed,bend,flex):
    """A bias-cut sleeve with a thin double return and a gathered elbow."""
    n=80
    tangent=(end-start).normalized()
    u=(axis-tangent*axis.dot(tangent)).normalized()
    v=tangent.cross(u)
    a=np.arange(n)*tau/n
    phase=1.381*seed
    width=(end-start).length*(upper-lower)*(.774+.047*sin(phase))
    # The roll is drawn up at the inside of the elbow. Its two folds
    # have different widths, as when a sleeve is pushed up with one hand.
    da0=a-np.arctan2(flex.dot(v),flex.dot(u))
    inner=.85*np.clip(np.sin(a),0.,1.)**3+.15*np.clip(np.cos(da0),0.,1.)**3
    start_edge=.0048*np.sin(a+phase)+.0028*np.cos(2*a-1.4*seed)+.00128*np.sin(4*a+.85)
    start_edge+=.0041-.0034*bend*inner+.0029*np.cos(a-1.148*seed)
    tuck=.5+.5*cos(phase+1.27)
    width=width*(1.-.098*np.cos(2*a+.22*seed)-.095*bend*inner+.082*np.sin(a+phase))
    radial=np.cos(a)[:,None]*np.asarray(u)+np.sin(a)[:,None]*np.asarray(v)
    # Bound every ring by physical thickness above the same soft surface.
    # Return along the underside with a continuous seam, never a filled cap.
    top=[(.016,-3.24,.923),(-.010,-1.89,.93),(-.030,-.72,.947),
         (-.034,.16,.975),(-.019,.92,1.01),(.009,1.17,1.018),
         (.041,.99,1.018),(.076,.30,.981),(.112,-.11,.969),(.151,.05,.982)]
    middle=[(f, .25+.23*sin(5.7*f),1.) for f in np.linspace(.19,.865,18)]
    bottom=[(.898,.21,.992),(.925,.43,1.006),(.958,.62,1.01),
            (.985,.48,1.012),(1.,-.18,1.),(.996,-1.12,.94),
            (.975,-1.89,.919),(.943,-2.53,.924)]
    back=[(f,-2.43-.74*f-2.45*(1.-f)**3,.909) for f in np.linspace(.905,.059,16)]
    profile=top+middle+bottom+back
    # The near edge of a hand-turned cuff is rarely parallel to the
    # seam. Material bunches on one side, leaving an oblique lap that
    # narrows and disappears before it reaches the back of the arm.
    fitted=hasattr(g,'cuts')
    side=g.sleeve_side if fitted else 1
    edge=a-(0. if side>0 else pi)
    lap_angle=side*edge-.65-.14*sin(2*seed)
    gather=np.exp(-(2*np.sin(lap_angle*.5)/.68)**2)
    slack=.00232*np.sin(3*edge+.73*seed)+.00102*np.sin(7*edge+1.9*seed)
    if fitted:
        # A raised elbow twists the free lip while the stitched return
        # stays seated on the same inner sleeve.
        spread=np.clip((side*(np.asarray(tangent)@g.across)-.19)/.34,0.,1.)
        outer=(.5+.5*np.cos(edge))**3
        drag=.0036*bend+.0013*spread
        slack+=outer*drag*np.sin(3*edge+.56*seed+1.33*spread)
        press=_elbow_pull(g,bend)
        if press:
            # The front of the cuff takes up cloth as the opposite
            # edge falls away. Keep the hidden line of stitching.
            release=np.exp(-(2.*np.sin((edge+.45)/2.)/.43)**2)
            take=np.exp(-(2.*np.sin((edge-.35)/2.)/.39)**2)
            slack+=.0066*press*(release-.93*take)
            hem=press*np.exp(-(2.*np.sin((edge+.09)/2.)/.71)**2)
    points=[]
    pigments=[]
    for row_index,(t,r,gain) in enumerate(profile):
        arc=a+1.9*seed
        broad=.00357*np.sin(2*a+.34*seed)+.00181*np.cos(5*arc+.67*t)
        broad+=.00123*np.sin(7*a+seed-.742*t)
        ridge=.248+.139*np.sin(2*a+phase)+.115*np.cos(3*a+1.7*seed)+.18*tuck
        pleat=np.exp(-((t-ridge)/.19)**2)-.63*np.exp(-((t-ridge-.212)/.137)**2)
        bias=.50+.46*np.cos(2*a+seed-.82)
        fabric=.00235*pleat*(.24+.91*bias)
        for off,span,level,slope,depth in ((.58,.52,.58,.41,.0021),(3.14,.78,.35,-.73,.0018),
                                         (5.26,.65,.67,.52,.0017)):
            da=a-off-.44*seed
            weight=np.exp(-(2*np.sin(da/2)/span)**2)
            skew=(t-level-slope*np.sin(da))/.177
            fabric+=depth*weight*(np.exp(-skew**2)-.48*np.exp(-(skew-1.33)**2))
        # On the bias, the two short diagonal folds are drawn into
        # the crook of the arm. Their ends taper out before the outer seam.
        pinch=0.
        for off,span,z,slope,depth in ((.18,.76,.337,.32,.0035),(-.26,.58,.719,-.25,.00255)):
            da=da0-off-.168*sin(phase)
            w=np.exp(-(2*np.sin(da/2)/span)**2)
            q=(t-z-slope*np.sin(da)+.058*np.cos(3*da+phase))/.115
            pinch+=depth*w*(np.exp(-q*q)-.69*np.exp(-((q-1.22)/.88)**2))
        fabric+=pinch*bend*(1. if r>-2.4 else .26)
        # Press a faint continuation of the long seam into the reverse
        # of the cloth. Let the return wander as the cotton is turned.
        turn=np.sin(a-.031*t-.053*t*t*sin(phase))
        allowance=np.exp(-(turn/.071)**2)-.47*np.exp(-((np.abs(turn)-.097)/.052)**2)
        flat=.15+.85*np.clip((.78-t)*2.,0.,1.)
        fabric+=.00087*flat*allowance
        stitch=np.exp(-((t-.825)/.035)**2)
        h=start_edge+width*t+.00119*t*np.sin(5*a+phase)+.00156*bias*pleat
        h+=t*(.00117*np.sin(3*a+phase+.42)+.00082*np.cos(7*a+seed))-.00135*bend*inner*t
        radius=rad-.0055-.0085*t+.001*r+broad+fabric
        # Draw the shoulder-side return against the pressed sleeve.
        # Two soft, irregular openings remain at the folded bias.
        vent=np.clip(.5+.5*np.cos(2*a+phase+.37*np.sin(a)),0.,1.)**5
        radius-=(.0058-.0025*vent)*(1.-np.clip(t,0.,1.))**1.68
        radius-=.0026*inner*bend+.00031*stitch
        radius+=.00108*np.sin(3*a+1.1*phase+.61*t)*t**2
        pigment=gain*(1.+np.clip(fabric*14.,-.047,.061)-.058*stitch-.066*flat*allowance)
        if fitted:
            h+=slack*t**3
            if press:
                crease=(t-.50+.36*np.sin(edge+.27)-.063*spread)/.185
                rise=np.exp(-crease**2)-.66*np.exp(-((crease-1.16)/.91)**2)
                radius+=.00212*hem*rise*(4*t*(1.-t))**2
            if row_index<32:
                line=.494-.57*np.sin(lap_angle)+.027*np.sin(3*lap_angle+.67*seed)+.043*bend
                d=(t-line)/(.129+.015*np.cos(lap_angle+phase))
                apron=np.clip((t-.04)*7.,0.,1.)*np.clip((.981-t)*7.,0.,1.)
                lap=gather*apron*(.66+.34*bend)
                lip=lap*np.exp(-((d+.41)/1.09)**2)
                shadow=lap*np.exp(-((d-.88)/.77)**2)
                radius+=.00326*lip-.00042*shadow
                pigment*=1.+.041*lip-.092*shadow
        row=np.asarray(start.lerp(end,lower))+h[:,None]*np.asarray(tangent)+radius[:,None]*radial
        points.append(row)
        pigments.append(pigment)
    xyz=np.asarray(points)
    # The return is tacked to the end of the upper sleeve. Stitching into
    # the hidden face keeps the two outer rolls clear when the elbow bends.
    shirt=g.inner_sleeve[-3]
    t=np.arange(n)*len(shirt)/n
    left=t.astype(int)
    anchors=shirt[left]+(t-left)[:,None]*(shirt[(left+1)%len(shirt)]-shirt[left])
    # Account for the uneven radius of the folded cloth and the slant of
    # the opening. Fit the two returns together before joining the seam.
    origin=np.asarray(start.lerp(end,lower))
    lap=g.inner_sleeve
    field=lap[:,left]+(t-left)[None,:,None]*(lap[:,(left+1)%len(shirt)]-lap[:,left])
    stations=(field-origin)@np.asarray(tangent)
    distance=np.sum((field-origin)*radial,axis=2)
    # The inner surface and the lip move together. Give the two raised
    # lengthwise seams another millimetre to pass under the folded lip.
    ridges=.0014*np.maximum(0.,np.cos(2*a))**39
    clearance=np.zeros(n)
    for i in (0,1,2,3,50,51):
        h=(xyz[i]-origin)@np.asarray(tangent)
        r=np.sum((xyz[i]-origin)*radial,axis=1)
        at=np.sum(stations<h,axis=0).clip(1,len(stations)-1)
        rows=np.arange(n)
        t0=stations[at-1,rows]
        u=(h-t0)/(stations[at,rows]-t0).clip(1.e-6)
        near=distance[at-1,rows]*(1.-u)+distance[at,rows]*u
        clearance=np.maximum(clearance,near+.00135+ridges-r)
    through=np.clip(np.array([v[0] for v in profile]),0.,1.)
    xyz+=radial*clearance[:,None]*(1.-through[:,None,None])**2
    for k,weight in enumerate((.09,.37,.71,1.,.70,.35,.13)):
        target=anchors+radial*((.00012*(k-3)**2)-.00017)
        target-=(k-3)*.00165*np.asarray(tangent)
        xyz[k+43]+=(target-xyz[k+43])*weight
    base=len(g.p)
    g.join([Vector(p) for p in xyz.reshape(-1,3)],n,len(profile),color,'fabric')
    if g.first:
        g.f.pop();g.f.pop()
        g.c.pop();g.c.pop()
        for k in range(n):
            j=base+n*(len(profile)-1)
            g.f.append((j+k,j+(k+1)%n,base+(k+1)%n,base+k))
            g.c.append(('fabric',color))
        # Interpolate the colour across both the elbow and the crease.
        rgb=np.frombuffer(bytes.fromhex(color),dtype='u1')
        dye=np.clip(np.array(pigments).reshape(-1,1)*rgb,0,255).astype('u1')
        g.pigment.update((base+i,tuple(c)) for i,c in enumerate(dye))
    # The long seam folds back with the cuff. Walk the actual deformed
    # surface and return the ends under the cloth so the seam follows
    # the angled roll instead of terminating at the top edge.
    for side in (-1,1):
        stitch_return(g,xyz,base,radial,side,seed,bend,color)
    return base,n,len(profile)


def stitch_return(g,xyz,base,radial,side,seed,bend,color):
    """Flat-felled allowance visible on the reverse of the cotton."""
    rows=np.arange(4,32)
    u=(rows-rows[0])/(rows[-1]-rows[0])
    n=xyz.shape[1]
    drift=(.82+.78*bend)*np.sin(.84*seed+.47*side)+.71*side
    arc=side*.117+drift*(.92*u+.23*u*u)+.147*np.sin(4.92*u+.94*seed)
    arc+=(0 if side==1 else n//2)
    left=np.floor(arc).astype(int)%n
    right=(left+1)%n
    frac=(arc-np.floor(arc))[:,None]
    first=xyz[rows,left]
    across=xyz[rows,right]-first
    seam=first+frac*across
    guide=np.gradient(seam,axis=0)
    normal=np.cross(across,guide)
    normal/=np.linalg.norm(normal,axis=1,keepdims=True).clip(1.e-7)
    normal*=np.sign((normal*radial[left]).sum(axis=1))[:,None]
    along=np.cross(guide,normal)
    along/=np.linalg.norm(along,axis=1,keepdims=True).clip(1.e-7)
    tuck=np.clip(7.2*np.minimum(u,1.-u),0.,1.)[:,None]
    height=.00047*tuck-.00031
    centre=seam+height*normal
    # One pressed, asymmetric fold with a shaded selvage. The ridge is
    # less than a millimetre proud, while the lower edge is sewn down.
    profile=np.array([[-1.49,-.10],[-1.09,.41],[-.39,.63],[.47,.49],
                      [1.12,.14],[1.49,-.16],[1.21,-.61],[-1.15,-.59]])*.001
    spread=(.77+.23*tuck)*(.97+.082*np.sin(4.1*u[:,None]+seed))
    strip=centre[:,None,:]+along[:,None,:]*(spread*profile[:,0])[:,:,None]
    strip+=normal[:,None,:]*((.29+.71*tuck)*profile[:,1])[:,:,None]
    start=len(g.p)
    g.join([Vector(p) for p in strip.reshape(-1,3)],8,len(rows),color,'fabric')
    if g.first:
        rgb=np.frombuffer(bytes.fromhex(color),dtype='u1')
        band=np.array([.83,.91,1.024,1.,.922,.803,.89,.88])
        dye=band[None,:]*(.984+.025*np.cos(5.1*u[:,None]+seed))
        tint=np.clip(dye.reshape(-1,1)*rgb,0,255).astype('u1')
        g.pigment.update((start+i,tuple(c)) for i,c in enumerate(tint))
        if not hasattr(g,'reverse_seams'):
            g.reverse_seams={}
        g.reverse_seams.setdefault(base,[]).append((start,len(rows),8))



def rolled(g,start,end,axis,color,lower,upper,rad,seed,bend):
    """A turned cotton edge with a real underside, compressed at the inner elbow."""
    sleeve=False
    tangent=(end-start).normalized()
    u=(axis-tangent*axis.dot(tangent)).normalized()
    v=tangent.cross(u)
    # The exposed strip is narrower on the upper arm. The two returns
    # run back under the fabric instead of sealing the opening with a disk.
    n=64
    a=np.arange(n)*tau/n
    arm=float(sleeve)
    phase=(1.38 if sleeve else -1.91)*seed
    side=np.sin(a+phase)
    pinch=np.exp(-((np.sin(a-.53*phase)/.27)**2))
    inner=np.clip(np.sin(a),0.,1.)**4
    width=(end-start).length*(upper-lower)
    width*=.878 if sleeve else 1.
    drift=.006*side+.0021*np.cos(3*a+seed)-.0038*bend*arm*inner
    # A diagonal return on the upper arm, near-level trouser hem below.
    drift+=.0041*arm*np.cos(a-1.32*seed)-.0033*(1-arm)*np.sin(2*a+.73*phase)
    slack=.54+.46*np.cos(a+seed+.67)
    band=width*(1.-.17*pinch-.13*arm*inner*bend+.081*side)
    # Station, depth of fold, pigment change. A hem thickness of 1–2 mm
    # is visible at the fold. The deepest station follows the enclosed limb.
    profile=[(.04,-.006,1.),(.012,-.002,1.),(0.,.0003,1.015),(.035,.001,1.02),
             (.084,.0006,1.),(.145,.0001,.975),(.215,0.,1.),(.36,.0003,1.),
             (.55,.0005,1.),(.67,.0007,1.),(.76,.001,1.),(.823,.0004,1.),
             (.891,-.0002,.98),(.938,.0001,1.),(.979,.0003,1.016),
             (1.,-.0004,1.),(1.,-.0022,.95),(.978,-.004,.91),(.934,-.005,.88),
             (.91,-.009,.86),(.902,-.013,.84),(.875,-.015,.86),(.73,-.015,.91),
             (.48,-.012,.94),(.25,-.009,.97)]
    # True returned lips enclosing the double layer. The bias of the
    # inner crease travels around the elbow and breaks at the tuck.
    profile[1:7]=[(.008,-.003,.96),(-.023,-.001,1.),(-.034,.0013,1.04),
                  (-.018,.0032,1.04),(.026,.00377,1.016),(.069,.0029,1.),
                  (.099,.0013,.938),(.125,.0001,.926),(.176,.00086,.978),
                  (.225,.001,1.),(.271,.0012,1.)]
    profile[12:17]=[(t,.00135+.0009*np.sin(6*t),1.) for t in np.linspace(.305,.824,13)]
    profile[27:31]=[(.963,.0019,1.026),(.992,.0016,1.032),(1.014,.00016,.996),
                    (1.016,-.00196,.96),(.999,-.0036,.92),(.958,-.00557,.9)]
    radial=np.cos(a)[:,None]*np.asarray(u)+np.sin(a)[:,None]*np.asarray(v)
    envelope=rad-.00192
    points=[]
    for t,r,_ in profile:
        local=a+phase+.43*t
        val=.0019*np.sin(4*local)+.0011*np.sin(8*a-1.91*t+seed)
        val+=.0013*np.cos(11*a+.68*t+phase)+.0015*np.cos(2*a+seed)
        fold=.37+.21*np.sin(a+.47*seed)+.14*np.sin(2*a+.3)
        tuck=np.exp(-((t-fold)/.118)**2)
        hollow=np.exp(-((t-fold-.142)/.091)**2)
        excess=.0012+.0035*slack+.0018*arm*bend
        val+=excess*(tuck-.55*hollow)*(.32+.68*slack)
        val-=.0032*pinch*np.exp(-((t-.47)/.36)**2)
        val-=.0024*inner*arm*bend
        for shift,slope,bias,weight in ((.41,.82,.29,.0048),
                                        (2.95,-.78,.65,.0041),
                                        (4.88,.53,.53,.0034)):
            arc=a-shift-.26*seed
            z=(t-bias-slope*np.sin(arc))/.095
            pull=np.maximum(0.,np.cos(arc))**6
            val+=pull*(np.exp(-z*z)-.65*np.exp(-(z-1.37)**2))*weight*(.72+.52*arm)
        stitch=np.exp(-((t-.839)/.031)**2)
        val-=.00087*stitch*(1.+.31*np.sin(58*a))
        val+=.00074*np.sin(8*a+seed+t*2.43)*np.exp(-((t-.27)/.28)**2)
        val+=.0007*np.sin(15*a-seed+t*3.1)
        # A cut piece tapers towards the joint. Pull the underside back
        # to the skin so the upturned sleeve never ends in an empty pipe.
        radius=envelope+r+val-(.0035+.0054*arm)*t
        if r<-.009:
            radius=np.maximum(radius,.0465 if sleeve else .048)
        h=band*t+drift+.0027*pinch*(1.-t)+.0014*t*np.sin(5*a+phase)
        h+=.0025*arm*slack*tuck-.0026*arm*inner*bend*t
        row=np.asarray(start.lerp(end,lower))+h[:,None]*np.asarray(tangent)+radius[:,None]*radial
        points.extend(Vector(x) for x in row)
    base=len(g.p)
    face=len(g.f)
    g.join(points,n,len(profile),color,'fabric')
    if g.first:
        del g.f[-2:]
        del g.c[-2:]
        # Close only the thickness of the turn, leaving the opening free.
        for j,(t,_,gain) in enumerate(profile):
            for k in range(n):
                if j==len(profile)-1:
                    i=base+j*n
                    g.f.append((i+k,i+(k+1)%n,base+(k+1)%n,base+k))
                    g.c.append(('fabric',color))
                value=gain*(1.-.034*pinch[k]+.018*sin(a[k]*3+seed+t))
                tone=bytes(min(255,round(c*value)) for c in bytes.fromhex(color)).hex()
                g.c[face+j*n+k]=('fabric',tone)


def lower_leg(g,base,F,L,U,skin,side,ankle,knee):
    """Continuous ankle, foot and calf with a planted sandal."""
    def pt(x,y,z):
        return base+F*x+L*y+U*z
    # A narrow waist, slightly scooped heel and broad forefoot. No
    # perfectly elliptical plastic sole: two bands of interlaced rushes.
    def rim(a,scale,depth):
        c,s=cos(a),sin(a)
        x=.055+.122*scale*c+.00084*sin(19*a+side)+.0017*sin(5*a)*s*s
        width=.046+.021*bell((x-.123)/.055)+.007*bell((x+.035)/.028)-.005*bell((x-.031)/.034)
        y=(width+.0011*cos(27*a+side)+.0017*sin(9*a)+.0019*cos(6*a+side))*s*scale+.0038*side*bell((x-.018)/.059)
        return pt(x,y,depth+.0022*max(0.,c)**8)
    sole=[]
    for depth,w in ((0.,.91),(.003,.985),(.009,1),(.014,1),(.016,.96),(.017,.89)):
        for j in range(64):
            sole.append(rim(j*tau/64,w,depth))
    g.join(sole,64,6,'604a31','straw')
    for i in range(2):
        path=[]
        for k in range(121):
            a=k*tau/120
            # Opposing spirals, with differences in the bind over the heel.
            twist=31*a+i*pi+.62*sin(7*a+side)+.32*cos(11*a-1.3*side)
            w=.991+.024*sin(twist)
            q=.009+.0039*cos(twist)+.00067*sin(13*a)
            pinch=1.-.152*max(0.,cos(5*a+.37*side))**2+.059*sin(9*a+side)
            path.append((rim(a,w,q),.0028*pinch,.00367*pinch))
        g.sweep(path,U,'795d3c' if i else '99774e','straw',6)
    # Compressed ends of the cross-woven bundles break up the edge. A
    # few short filaments fly free, always above the contact plane.
    rng=Random(619+side)
    for k in range(49):
        a=(k+rng.uniform(-.31,.31))*tau/49
        shift=.018+.007*sin(3*a)+.0061*sin(11*a+side)
        col=rng.choice(('ac8852','8c693f','a8804e','b2935d','82603d'))
        grime=.88-.17*max(0.,sin(4*a+.7*side))**3+.071*cos(17*a)
        col=bytes(round(v*grime) for v in bytes.fromhex(col)).hex()
        r=rng.uniform(.0012,.0022)
        g.sweep([(rim(a-shift,.979,.0034),r*.7),(rim(a,1.018,.009),r),
                 (rim(a+shift,.995,.0145),r),(rim(a+shift*1.6,.87,.016),r*.74)],
                L*cos(a)-F*sin(a),col,'straw',5)
        if k%3==0:
            g.cord(rim(a,1.,.009),rim(a+.071,1.021,rng.uniform(.005,.017)),
                   .00044,'9f8056','straw',axis=U,n=4)
    # The hallux, webbing, instep, Achilles and calf share a surface.
    from footmesh import pose
    skin_start=len(g.p)
    body,faces,albedo,rings=pose(base,F,L,U,side,ankle,knee)
    g.p.extend(Vector(p) for p in body)
    g.feet.append((skin_start,len(g.p),skin_start+rings))
    if g.first:
        g.f.extend((faces+skin_start).tolist())
        g.c.extend([('skin',skin)]*len(faces))
        tone=np.frombuffer(bytes.fromhex(skin),dtype='u1')
        for j,rgb in enumerate(np.clip(albedo*tone,0.,255.).astype('u1')):
            g.pigment[skin_start+j]=tuple(rgb)
    for k in (-1,1):
        # Compression at the tied ends and over the arch is visible from
        # the low side view. A narrow lighter ridge tracks the cord wrapping.
        outer=k==side
        # The outside cord crosses a lower part of the metatarsals.
        # Separate heights keep both strands pressed lightly into the foot.
        band=[(.021,.045*k,.011),(.029,.046*k,.029),(.04,.0445*k,.046),
              (.048,.0415*k,.056 if outer else .061),
              (.056,.0365*k-.003*side,.0625 if outer else .067),
              (.065,.029*k-.005*side,.0695),(.077,.015*k-.011*side,.071 if outer else .0755),
              (.086,.011*k-.014*side,.068 if outer else .072),
              (.10,.008*k-.017*side,.062 if outer else .0645),
              (.114,.003*k-.020*side,.0565),(.124,-.020*side,.049),
              (.134,-.021*side,.042)]
        path=[(pt(*p),.005+.0024*sin(pi*i/11),.0052) for i,p in enumerate(band)]
        g.sweep(path,F,'695239','fabric',14)
        # Wind the two strands around a cloth core with slightly
        # irregular pitch. The wrap follows the same moving path.
        for j in range(2):
            braid=[]
            for idx,(a,b) in enumerate(zip(path,path[1:])):
                tangent=(b[0]-a[0]).normalized()
                right=tangent.cross(F).normalized()
                up=right.cross(tangent)
                for step in range(6):
                    t=step/6
                    roll=3.75*(idx+t)+j*pi+.34*sin(idx+t)
                    width=.00435+.0013*sin(pi*(idx+t)/11)
                    loc=a[0].lerp(b[0],t)
                    braid.append((loc+up*(width*cos(roll))+right*(.0042*sin(roll)),.00132))
            g.sweep(braid,U,'927246' if j else 'ab885b','straw',6)
    g.cord(pt(.134,-.021*side,.042),pt(.148,-.021*side,.014),.0047,'735938','straw',axis=L)
    g.oval(pt(.13,-.021*side,.044),.01,.007,.007,'967346','straw',F,L,12)


def bend_toes(g,start,base,forward,up,ball,angle):
    """Roll the lower foot around a metatarsal hinge in the sole plane."""
    xyz=np.array(g.p[start:])
    pivot=np.asarray(base+ball*forward)
    x=(xyz-pivot)@forward
    z=(xyz-pivot)@up
    # The sole turns at the support point. At the height of the toe
    # joints a sharp rotation would fold one face across the next. Spread
    # the bend over the metatarsals in proportion to distance from the sole.
    half=np.clip(z*.735,.00001,.041)
    indices=np.flatnonzero((x>-half)&(z<.078))
    phase=np.clip(.5+.5*x[indices]/half[indices],0.,1.)
    a=angle*(phase*phase*(3.-2.*phase))*np.clip((.078-z[indices])/.028,0.,1.)
    c=np.cos(a)-1.
    s=np.sin(a)
    dx=c*x[indices]-s*z[indices]
    dz=s*x[indices]+c*z[indices]
    bent=xyz[indices]+np.outer(dx,forward)+np.outer(dz,up)
    for i,v in zip(indices,bent):
        g.p[start+i]=Vector(v)


def elbow_surface(points):
    """Sample the bent elbow on one cubic surface, preserving both end rings.

    The exposed side of a loaded elbow spans a far longer arc than the
    crook. Four samples per interval keep its outline smooth close up.
    The last nine intervals, including the carpal tangent, stay untouched.
    """
    # A uniform cubic B-spline is a convex blend, also where the crease
    # compresses to a few millimetres. Extrapolate each end once to hit
    # the two unrefined rings exactly without projecting past the chord.
    h=points[:14].copy()
    h[0]=2*h[1]-h[2]
    h[-1]=2*h[-2]-h[-3]
    t=np.arange(4)[:,None,None]*.25
    basis=np.stack(((1-t)**3,4-6*t*t+3*t**3,1+3*t+3*t*t-3*t**3,t**3))/6.
    strip=sum(w*p[:,None] for w,p in zip(basis,(h[k:k+11] for k in range(4))))
    return np.concatenate((points[:1],strip.reshape(-1,56,3),points[12:]))


def forearm(g,path,L,skin,side,sign,palm_axis,dorsal,grip):
    """Forearm musculature tapers into tendons running to the knuckles.
    The wrist bone, tendons and raised veins displace one surface.
    """
    dense=[]
    for j,((p,r,h),(q,w,v)) in enumerate(zip(path,path[1:])):
        for t in (0.,.5):
            dense.append((p.lerp(q,t),r+(w-r)*t,h+(v-h)*t,j+t))
    dense.append((*path[-1],len(path)-1))
    line=np.asarray([row[0] for row in dense])
    # Turn through the wrist over an anatomical radius. Instant changes
    # of tangent between adjacent sections fold the mesh back on itself.
    for _ in range(3):
        line[1:-1]=.25*line[:-2]+.50*line[1:-1]+.25*line[2:]
    tangents=np.diff(line,axis=0)
    tangents/=np.linalg.norm(tangents,axis=1,keepdims=True).clip(1e-6)
    axis=np.vstack((tangents[0],tangents[:-1]+tangents[1:],tangents[-1]))
    for _ in range(6):
        axis[1:-1]=.25*axis[:-2]+.50*axis[1:-1]+.25*axis[2:]
    axis/=np.linalg.norm(axis,axis=1,keepdims=True).clip(1e-6)
    r,h,j=np.array([p[1:] for p in dense]).T
    def smooth(x):
        x=np.clip(x,0.,1.)
        return x*x*(3.-2.*x)
    twist=smooth((j-6)/10)[:,None]
    u=np.array(L)+twist*(np.array(palm_axis)-np.array(L))
    u-=axis*np.sum(u*axis,axis=1,keepdims=True)
    u/=np.linalg.norm(u,axis=1,keepdims=True).clip(1e-6)
    v=np.cross(axis,u)
    blend=smooth((j-14)/4.6)[:,None]
    v+=blend*(np.array(dorsal)-v)
    u+=blend*(np.array(palm_axis)-u)
    j=j[:,None]
    a=np.arange(56)[None,:]*tau/56
    sine=np.sin(a)
    cosine=np.cos(a)
    # The four sockets have the same winding as the finger rings.
    k=np.arange(56)[None,:]
    across=1-4*np.minimum(k,56-k)/56
    thick=np.sqrt(1-abs(across)**4)*np.where(k<28,1,-1)
    width=cosine+blend*(across-cosine)
    height=sine+blend*(thick-sine)
    def G(v):return np.exp(-v*v)
    outer=cosine*side
    bulge=.0048*G((j-5.6)/2.45)*np.maximum(0,outer)**2
    bulge+=.0051*G((j-7.)/2.54)*np.maximum(0,-np.cos(a+.54*side))**5
    bulge-=.0028*G((j-7.)/2.7)*np.maximum(0,np.sin(a-.33*side))**12
    # Avoid a cylindrical forearm and wrist. Leave a palpable bony ridge
    # above the little finger and a thinner groove around the tendon.
    bulge-=.0024*G((j-11.7)/1.64)*np.maximum(0,outer)**2
    bulge+=.0042*G((j-13.6)/.87)*np.maximum(0,outer)**6
    bulge+=.002*G((j-14.5)/.81)*np.maximum(0,-outer)**4
    # The brachioradialis rolls over the radius when the grip tightens.
    # Project the extensor carpi and its groove towards the ulnar head.
    turn=a+side*(.29+.152*(j-7.))
    ridge=np.maximum(0,np.cos(turn)*side)**10
    groove=np.maximum(0,np.cos(turn-.55*side)*side)**18
    bulge+=grip*(.0057*ridge-.0028*groove)*G((j-7.5)/3.05)
    bulge+=grip*.0036*G((j-8.2)/2.18)*np.maximum(0,-sine)**5
    # An oblique vein branches towards the inner elbow; at the wrist
    # the extensor tendons subdivide into four metacarpal ridges.
    vein=.00214*G((outer+.29+.14*np.sin(j*.78+sign))/.12)*G((j-9.)/4.2)
    vein+=.00085*G((outer-.16+.13*(j-11.))/.106)*G((j-10.9)/3.)
    relief=vein+.00035*np.cos(7*a+j*.56)*G((j-9.)/4.)
    for digit in (-1.5,-.5,.5,1.5):
        along=(width*side-digit*(.292+.183*smooth((j-13)/6)))
        tendon=.0031*G(along/.136)*G((j-16.5)/2.6)
        # The knuckles trace an oblique arc, with the pinky set back.
        bump=.00536-.00163*G((digit-1.5)/.71)
        knuckle_row=18.31-.56*digit-.35*digit**2
        knuckle=bump*G(along/.215)*G((j-knuckle_row)/1.02)
        relief+=(tendon+knuckle)*(.53+.54*grip)
    relief*=np.maximum(0,height)**2
    taper=.0039*G((j-18.6)/.88)*np.maximum(0,width*side)**4
    p=line[:,None,:]+u[:,None,:]*((r[:,None]+bulge-taper)*width)[:,:,None]
    p+=v[:,None,:]*((h[:,None]+bulge)*height+relief)[:,:,None]
    # The inside elbow has almost no arc length at full flexion while
    # the outside spans a wide curve. Redistribute the intervening rings
    # along the surface to remove pinched wedges at the joint. Keep the
    # finger sockets untouched and retain a shallow wrist crease.
    w=.26*G((j-6.45)/3.75)+.168*G((j-14.02)/1.33)
    for _ in range(12):
        p[1:-1]+=w[1:-1,:,None]*(p[:-2]+p[2:]-2*p[1:-1])
    # Redistribute flesh around the projecting elbow. The axis of
    # flexion comes from the pose, so the fold recedes when the fingers
    # open and the arm straightens. Keep both end courses unchanged.
    turn=axis[0]-axis[19]
    leverage=np.linalg.norm(turn)
    turn/=max(.2,leverage)
    extension=np.clip(leverage/1.1,.0,1.)
    radial=u[:,None,:]*cosine[:,:,None]+v[:,None,:]*sine[:,:,None]
    back=np.sum(radial*turn[None,None,:],axis=2)
    cap=np.maximum(back,0.)
    inner=np.maximum(-back,0.)
    tip=G((j-3.35-.35*outer)/1.24)
    joint=(.0032+.0033*extension)*tip*cap**5
    joint-=.00265*G((j-4.93+.19*outer)/1.01)*cap**3
    joint+=.00227*G((j-3.71+.28*back)/.93)*outer**8
    joint-=.00202*G((j-4.62+.53*outer)/.68)*inner**6*extension
    # The extensor mass passes obliquely from the lateral epicondyle
    # into the forearm. The deep break beside it widens under load.
    direction=a+side*(.24-.19*(j-6.4))+.14*sign
    roll=np.maximum(0.,np.cos(direction)*side)
    hollow=np.maximum(0.,np.cos(direction+.49*side)*side)
    slope=G((j-7.45)/2.53)
    joint+=slope*(.71+.29*grip)*(.00368*roll**8-.00331*hollow**13)
    joint-=.0026*G((j-6.6)/2.3)*np.maximum(back,0.)**3
    joint+=.00095*G((j-8.67)/2.31)*np.maximum(0.,outer)**2*G((sine+.041*(j-9)+.37)/.121)
    # The outside head of the elbow sits beside a small hollow. Keep
    # the valley off the bony tip and let the extensor flatten on release.
    azimuth=side*(a+.5*pi)
    epicondyle=G((j-3.42+.12*sign)/1.09)*np.maximum(0.,np.cos(azimuth-1.34))**18
    dimple=G((j-4.42+.24*outer)/.91)*np.maximum(0.,np.cos(azimuth-1.20))**39
    tendon=G((j-6.5)/2.55)*np.maximum(0.,np.cos(azimuth-1.71+.119*(j-6.5)))**28
    joint+=.00216*epicondyle-.00238*dimple+(.00068+.00145*grip)*tendon
    weight=smooth((j-1.29)/1.49)*smooth((10.49-j)/1.74)
    p+=radial*(weight*joint)[:,:,None]
    # In deep flexion the inner arc compresses more than the ring
    # spacing. Slide the skin along the chord of the bent arm instead
    # of letting successive courses cross inside the elbow crease.
    near=p[:16]
    chord=np.mean(near[-1]-near[0],axis=0)
    chord/=max(.001,np.linalg.norm(chord))
    gaps=np.diff(near@chord,axis=0)
    step=.0031+.00077*np.logaddexp(0.,(gaps-.0031)/.00077)
    step*=np.sum(gaps,axis=0)/np.sum(step,axis=0)
    slip=np.cumsum(step-gaps,axis=0)[:-1]
    near[1:-1]+=slip[:,:,None]*chord
    # The wrist is completed after the HM08 rim is posed.
    g.carpus=elbow_surface(p[:22])
    if g.first:
        # Warm worn skin around the olecranon, with a cooler narrow vein
        # where the extensor runs towards the wrist. Fixed to the first
        # pose so that the shading follows every shape key on the arm.
        tone=np.array(tuple(bytes.fromhex(skin)),float)
        worn=G((j-3.61)/1.69)*np.maximum(0.,np.cos(azimuth-.83))**3
        fade=smooth((j-1.32)/1.44)*smooth((10.35-j)/1.73)
        tint=worn[:,:,None]*np.array((-.021,-.092,-.11))
        tint+=epicondyle[:,:,None]*np.array((.073,.028,.009))
        tint-=dimple[:,:,None]*np.array((.062,.065,.039))
        tint+=tendon[:,:,None]*np.array((.023,.048,.048))
        tint+=vein[:,:,None]*np.maximum(0,height)[:,:,None]*np.array((-42.,-14.,-7.))
        dye=tone*(1.+elbow_surface((fade[:,:,None]*tint)[:22]))
        dye=np.rint(dye.reshape(-1,3)).clip(0,255).astype('u1')
        g.pigment.update((len(g.p)+i,tuple(c)) for i,c in enumerate(dye))
