"""Shared geometry for close and distant cargo, independent of the host."""
from math import sin, cos, pi, tau, sqrt, exp, copysign


def bag(g,rng,p,yaw,load,near=False):
    """Unequal fill, flat compressed belly, gathered seam and folded ears.

    The upper side and end creases are attached to the cloth coordinates.
    The loaded sacks bulge under their neighbours. The remaining crown
    folds over the contact patch as the free end hangs out over the stack.
    """
    count,rings=(48,46) if near else (14,12)
    tint=rng.choice(('8d714f','867051','a28e6f','997d5b','806e50','9a825d','96805c'))
    phase=rng.uniform(-pi,pi)
    twist=rng.uniform(-.28,.29)
    slack=rng.uniform(-.032,.041)
    pressure=min(2,load)
    radius=rng.uniform(.212,.25)+.014*pressure
    height=(.166-load*.004 if load else rng.uniform(.194,.241)) if near else (.174 if load else rng.uniform(.193,.243))
    length=rng.uniform(.408,.477) if near else rng.uniform(.389,.42)
    pinch=rng.uniform(.19,.46)
    bend=rng.uniform(-.041,.072)
    profile=rng.uniform(.64,.87) if near else .81
    diagonal=rng.uniform(-.36,.47)
    def profile_point(u,a):
        r=abs(u)**4.2
        angle=a+twist*u+.135*sin(3*u+phase)
        tension=cos(angle)
        fold=.009*sin(17*u+4*a+phase)+.004*sin(31*u-7*a+phase)
        fold+=.011*r*sin(8*angle+6*u+phase)
        # Arcing folds grow out of the pinched end, at a different angle
        # on each side. Preserve a broad contact patch at both loaded faces.
        mouth=max(0.,u)**1.77
        gather=mouth*(.013*sin(16*angle+12*u+phase)+.007*sin(9*angle-18*u))
        crease=exp(-((u-.356-.29*cos(angle+phase))/.046)**2)
        side=radius*(1.-.128*u*u-pinch*max(u,0)**4+.051*pressure)*copysign(abs(tension)**profile,tension)
        side+=slack*u+.029*sin(3.61*u+phase)+fold*tension+gather
        side+=.016*sin(u*7+phase)*max(0,sin(angle))-.017*crease*tension
        crown=height*(1.05-.857*r-.084*u*u)
        sv=sin(angle)
        z=.49*height+copysign(abs(sv)**profile,sv)*crown*(.567+.04*pressure)
        z+=fold+gather+.021*r*sin(5*angle+phase)
        z+=max(0.,sv)*(.023*sin(6*u+phase)+.014*sin(2.6*angle-phase)-.024*crease)
        z+=r*(bend*tension-.057 if u<0 else .026*tension+.011)
        z+=.016*diagonal*cos(a+phase)*u
        # Free upper sack rolls against the next one. Compressed sacks
        # flatten into the support below the weight of the upper layers.
        if load:
            cap=height+.006*sin(7*u+phase)+.003*sin(3*a)
            z=min(cap,z)
        elif near:
            z-=.048*r*(.56+.39*sin(3*u+phase))
            z+=.017*tension*cos(u*3.51)
        z=max(.001,z)
        x=length*u+.022*r*sin(3*angle+phase)-.019*mouth*cos(angle)
        # The two sides converge continuously into a sewn selvedge.
        # A polygon fan across a gathered concave mouth folds back through
        # itself when viewed end-on. Share each seam point instead.
        seam=min(1.,max(0.,(abs(u)-.698)/.302))
        seam=seam*seam*(3.-2.*seam)
        d=cos(a)
        dx=length*u+.013*sin(4*d+phase)*r
        dy=radius*d*(.804 if u<0 else .596)+u*slack
        dz=.067+.025*d+.017*sin(4*d+phase)+.011*cos(9*d-phase)
        dz+=.013*pressure if u<0 else .018
        return (x+(dx-x)*seam,side+(dy-side)*seam,z+(dz-z)*seam)
    with g.at(p,yaw):
        for i in range(rings+1):
            u=i*2/rings-1
            ring=[profile_point(u,tau*j/count) for j in range(count)]
            if i in (0,rings):ring=ring[:count//2+1]+ring[count//2-1:0:-1]
            if i:
                for j in range(count):
                    g.quad(last[j-1],last[j],ring[j],ring[j-1],tint,'fabric')
                for j in (0,count//2):
                    g.rod(last[j],ring[j],.0044,'725e44','straw',5)
                    if near and i%2:
                        x,y,z=ring[j]
                        side=1 if j==0 else -1
                        g.rod((x-.009,y+.005*side,z-.004),(x+.004,y+.005*side,z+.005),
                              .0021,'bfa579','straw',5)
            if i in (0,rings):
                for j in range(count//2):
                    a,b=ring[j],ring[j+1]
                    g.rod(a,b,.0059,'725b3e','straw',5)
                    if near:
                        g.rod(a,(a[0]-.014*(1 if i else -1),a[1]+.006,a[2]+.005),.0026,'c2a478','straw',6)
            last=ring
        if near:
            # Tied thread ends stay on the gathered mouth. No added lettering.
            for j in (0,count//2):
                a=ring[j]
                b=(a[0]+.037,a[1]+.006,a[2]-.019)
                c=(a[0]+.051,a[1]+.021,max(.007,a[2]-.046))
                g.rod(a,b,.0042,'9f8054','straw',6)
                g.rod(b,c,.0033,'8d7552','straw',6)


def tie_band(g,path,radius,tone,closed=False,bounds=(None,None)):
    """Sweep a continuous round binding in a vertical plane.

    Keep opposite sides of a bend in the same plane. Short segments at
    a corner share the same mitre, so there is no end grain or dark cap.
    """
    n=7 if radius<.008 else 12
    last=len(path)-1
    for i,p in enumerate(path+path[:1] if closed else path):
        if i<len(path)-1 or closed:
            out=g.norm(g.sub(path[(i+1)%len(path)],p))
        if i or closed:
            back=g.norm(g.sub(p,path[(i-1)%len(path)]))
        if not closed and i==0:back=out
        if not closed and i==last:out=back
        tangent=g.norm(g.add(back,out))
        axis=g.norm(g.cross(tangent,(1.,0.,0.)))
        ring=[]
        for c,t in g.circle(n):
            x,y,z=g.add(p,g.add((radius*c,0,0),g.mul(axis,radius*t)))
            lower,upper=bounds(x,y) if callable(bounds) else bounds
            if lower is not None:
                z=max(lower+.0001,z)
            if upper is not None:
                z=min(upper-.0001,z)
            ring.append((x,y,z))
        if i:
            for j in range(n):
                g.quad(previous[j-1],previous[j],ring[j],ring[j-1],tone,'straw')
        if not closed and i in (0,last):
            g.poly(ring if i else ring[::-1],tone,'straw')
        previous=ring


def _tied_rim(g,x,rings,upright,height,loaded,tone,bearing=None):
    """Find both edges of a cord where it crosses the actual pressed rim."""
    sides=[[],[]]
    for k,outline in enumerate(rings):
        # The irregular edge changes shape at every height. A half-chord
        # computed from the nominal radius fails on both bruised shoulders.
        cut=[]
        for a,b in zip(outline[-1:]+outline[:-1],outline):
            if (a[0]<x)==(b[0]<x):continue
            u=(x-a[0])/(b[0]-a[0])
            cut.append(g.add(a,g.mul(g.sub(b,a),u)))
        cut.sort(key=lambda p:-p[2] if upright else p[1])
        for i,(a,b,c) in enumerate((cut[0],cut[-1])):
            # Tight contact at both corners, slight compression against
            # the supporting face. On edge, the chock bears on the toe.
            shift=(.0013,.0034,.004,.004,.0034,.0012)[k]*(2*i-1)
            rise=(-.0038,-.0021,0.,0.,.0021,.0038)[k]
            if upright:
                point=(x,b+rise,max(c-shift,.613*abs(x)-.055))
            else:
                point=(x,b+shift,c+rise if bearing else max(.0021,c+rise))
            sides[i].append(point)
    bounds=(None,None) if upright else (0.,height if loaded else None)
    radius=.0064 if bearing else .0047
    tie_band(g,sides[0]+sides[1][::-1],radius,tone,True,bearing or bounds)
    if bearing and sin(x*41.+height*59.)>.13:
        # A short turn of twine around the exposed side, kept off the
        # bearing faces. Loose cut ends hang below the knot.
        anchor=sides[0][2] if upright else sides[1][3]
        def point(u,v,w):
            return g.add(anchor,(u,w,v) if upright else (u,v,w))
        g.rod(point(-.009,.004,.001),point(.009,.004,-.001),.0067,tone,'straw',7)
        for sign in (-1.,1.):
            p=point(.005*sign,.006,0.)
            q=point(.016*sign,.011,-.008*sign)
            r=g.add(q,(.008*sign,.005,-.012-.005*sign))
            g.rod(p,q,.0037,tone,'straw',6,.0032)
            g.rod(q,r,.0032,'90744c','straw',5,.0021)


def cake(g,rng,centre,yaw,upright=False,near=False,loaded=False,press=None):
    """Uneven pressed edges, lighter vegetable fibres and occasional twine."""
    colour=rng.choice(('836945','947b58','75583b','806947','745940','856b4b'))
    n=48 if near else 19
    height=.146 if near else (.163 if upright else .172)
    radius=rng.uniform(.329,.355)
    phase=rng.random()*tau
    tilt=rng.uniform(-.016,.018) if upright else 0.
    bearing=None
    if press:
        # The two neighbouring cakes share a plane in stack coordinates.
        # Project its slopes into the axes of this independently turned disk.
        height,lower,upper=press
        n=56
        radius=rng.uniform(.314,.337)
        tilt=rng.uniform(-.016,.014) if upright else 0.
        def grade(pair):
            a,b=pair
            return a*cos(yaw)+b*sin(yaw),b*cos(yaw)-a*sin(yaw)
        ax,ay=grade(lower)
        bx,by=grade(upper)
        def planes(x,y):
            return x*ax+y*ay,height+x*bx+y*by
        def bearing(x,y):
            if upright:return max(0.,(.1/.163)*(abs(x)-.097)),None
            low,high=planes(x,y)
            return low,high if loaded else None
    def at(x,y,z):
        if press and not upright:
            low,high=planes(x,y)
            return (x,y,low+(high-low)*z/height)
        if upright:
            # The lower rim bears on the apron, held by paired wedges.
            if press:
                return (x,z+tilt*y,max(bearing(x,0.)[0],radius-y+tilt*z-.009))
            return (x,z+tilt*y,max(0.,radius-y+tilt*z,.613*abs(x)-.0595))
        return (x,y,z)
    with g.at(centre,yaw):
        edges=[]
        for j in range(n):
            a=tau*j/n+(pi*.5-tau*(n//4)/n if upright else 0.)
            r=radius+.007*sin(3*a+phase)+rng.uniform(-.006,.006)
            if press:
                # Patchy loss of the flaky outer edge and a flatter side
                # where each cake has been rolled towards the waiting van.
                r+=.0084*sin(2*a-phase)+.0041*cos(7*a+3*phase)
                r-=.023*max(0.,cos(a+phase))**29
            edges.append((r*cos(a),r*sin(a),a))
        # Each separate consignment has its own stream of random draws.
        taper=.014*sin(2*phase)
        profiles=[]
        layers=((.001,.909),(.014,.975),(.052,1.),
                (.739*height,.997+taper),(height-.016,.96),(height-.001,.912))
        if press:
            layers=((0.,.884),(.011,.973),(.031,1.),
                    (height-.034,.992+taper),(height-.011,.977),(height,.883))
        for k,(z,f) in enumerate(layers):
            ring=[]
            for j,(x,y,a) in enumerate(edges):
                q=f+rng.uniform(-.014,.014)
                # Compression bruises a short run of the rim and leaves a
                # ragged shoulder. Keep the loaded faces close to flat.
                bruise=.033*max(0.,cos(a-phase))**27
                fraction=.47 if k in (0,5) else 1.
                q-=bruise*fraction
                wave=.0061*sin(4*a+phase)+.0035*cos(7*a-2*phase)+rng.uniform(-.003,.003)
                level=z+wave*fraction
                if press:
                    # Opposite shoulders have independent chips and ochre
                    # bruises. Let the undamaged rim retain a square edge.
                    side=-1 if k<3 else 1
                    chip=max(0.,cos(a-.75*side-phase))**39
                    flake=max(0.,cos(2*a+side*phase))**24
                    q-=(.121*chip+.040*flake)*(.93,1.,.72,.72,1.,.93)[k]
                    if k in (0,5):
                        level=z-side*(.0016+.21*abs(wave))
                    else:
                        level=z+.42*wave-side*(.012*chip+.0024*flake)
                elif not near:
                    level=max(0.,min(height,level))
                    if k==0 and not j%3:level=0.
                    if k==5 and not j%3:level=height
                py=q*y
                if upright and k==2 and j==n//4:py=radius+tilt*level
                if press and upright and k in (2,3) and y>0.:
                    # The lower sector settles against both timber wedges.
                    if .127<abs(q*x)<.194 or j==n//4:
                        py=max(py,radius+tilt*level-.009-bearing(q*x,0.)[0])
                ring.append(at(q*x,py,level))
            profiles.append(ring)
            if k:
                for j in range(n):
                    panel=colour
                    if k in (1,2,4):
                        shift=rng.randint(-17,10)
                        panel=tuple(c+shift for c in bytes.fromhex(colour))
                    if press:
                        a=edges[j][2]
                        edge=(-1 if k<3 else 1)
                        chip=max(0.,cos(a-.75*edge-phase))**34
                        stain=7*sin(a*3-phase)+3*cos(5*a+phase)
                        change=stain+chip*19+(4,-10,-3,-8,4)[k-1]
                        panel=tuple(q+round(change) for q in g.rgb(panel))
                    g.quad(last[j-1],last[j],ring[j],ring[j-1],panel,'straw')
            if k in (0,5):
                # A shallow press mark, never a drilled hole. Sparse
                # strands of chaff break up the faces nearest the camera.
                sign=1 if k else -1
                face=ring
                # Model press rings on the close ends and bearing lands on
                # the inclined stacks. The other lots use a coarser profile.
                bands=((.547,.001),(.217,-.003),(.103,-.018)) if near or upright else ((.213,-.006),)
                if press:
                    # A wide annular land bears on its neighbour. The
                    # centre has a ragged press hollow, visible on edge.
                    bands=((.632,0.),(.308,0.),(.211,-.004),(.139,-.021),(.091,-.033))
                for radius_ratio,indent in bands:
                    inner=[]
                    for x,y,a in edges:
                        depth=indent+.0013*sin(phase+3*a)
                        if press:
                            depth=indent*(1.+.089*cos(5*a+phase))
                            ratio=radius_ratio*(1.+.047*sin(3*a+phase))
                            inner.append(at(x*ratio+.012,y*ratio-.007,z+sign*depth))
                        else:
                            inner.append(at(x*radius_ratio+.012,y*radius_ratio-.007,z+sign*depth))
                    for j in range(n):
                        a,b=face[j-1],face[j]
                        c,d=inner[j],inner[j-1]
                        shade=colour if radius_ratio>.2 else tuple(max(0,q-9) for q in bytes.fromhex(colour))
                        if press and radius_ratio<.18:
                            shade=tuple(q-(19 if radius_ratio>.1 else 31) for q in bytes.fromhex(colour))
                        if k:g.quad(a,b,c,d,shade,'straw')
                        else:g.quad(b,a,d,c,shade,'straw')
                    face=inner
                mid=at(.012,-.007,z-(.039 if press else .024)*sign)
                for j in range(n):
                    if k:g.tri(face[j-1],face[j],mid,shade if press else colour,'straw')
                    else:g.tri(face[j],face[j-1],mid,shade if press else colour,'straw')
                if not press and (near or upright):
                    for j in range(9 if near else 4):
                        a=j*2.417+phase
                        d=.134+.147*(.5+.5*cos(3.19*j+phase))
                        x,y=d*cos(a),d*sin(a)
                        h=z+.004*sign
                        g.tri(at(x-.021,y,h-.002*sign),at(x+.014,y+.006,h+.001*sign),
                              at(x+.008,y+.008,h),'a99067','straw')
            last=ring
        if near or rng.random()<.34:
            tone='a98a58' if sin(phase)<.24 else '95734b'
            for sign in (-1,1):
                x=.136*sign+.012*sin(phase+sign)
                _tied_rim(g,x,profiles,upright,height,loaded,tone,bearing)


def _bearing(sheet,underside):
    """Project the upper bag onto the actual triangles of the lower one."""
    import numpy as np
    corners=(sheet[:-1,:-1],sheet[1:,:-1],sheet[1:,1:],sheet[:-1,1:])
    a,b,c,d=[v.reshape(-1,3) for v in corners]
    root=np.concatenate((a,a))
    u=np.concatenate((b,c))-root
    v=np.concatenate((c,d))-root
    jac=u[:,0]*v[:,1]-v[:,0]*u[:,1]
    assert abs(jac).min()>1e-10
    points=underside.reshape(-1,3)
    heights=np.empty(len(points))
    for j in range(0,len(points),64):
        dx,dy=(points[j:j+64,None,:2]-root[None,:,:2]).transpose(2,0,1)
        s=(dx*v[:,1]-dy*v[:,0])/jac
        t=(dy*u[:,0]-dx*u[:,1])/jac
        hit=(s>=-.000001)&(t>=-.000001)&(s+t<=1.000001)
        z=root[:,2]+u[:,2]*s+v[:,2]*t
        heights[j:j+64]=np.where(hit,z,0.).max(axis=1)
    return heights.reshape(underside.shape[:2])


def basting(g,A,B,k):
    """A tucked selvedge carrying short, slightly uneven cross stitches."""
    from hawser import round_tube
    n,m=len(A)-1,len(A[0])-1
    seam=[(0,j,1,0) for j in range(m)]+[(i,m,0,-1) for i in range(n)]
    seam+=[(n,j,-1,0) for j in range(m,0,-1)]+[(i,0,0,1) for i in range(n,0,-1)]
    edge=[A[i][j] for i,j,*_ in seam]
    phases=1.33*k
    yarn=('ac9065','91714e','b19466','a38760','897357','c4a477')
    def radius(i):
        t=i%len(edge)
        return .00127+.00039*sin(t*.609+phases)+.00029*cos(t*1.713-phases)
    round_tube(g,edge+edge[:1],radius,'947e62' if k else '8b7658',8,'straw')
    # Place each stitch on the actual upper and lower cloth triangles.
    # The seam pinches where a loop returns over it, and opens at the ends.
    for count,(i,j,di,dj) in enumerate(seam):
        p=A[i][j]
        u,v=(i-dj,j+di)
        q=A[u][v]
        step=g.sub(q,p)
        length=sqrt(sum(x*x for x in step))
        if length<.007:continue
        tangent=g.norm(step)
        repeat=max(1,round(length/.018))
        for r in range(repeat):
            phase=count*2.173+r*1.513+k*.406
            f=(.51+r+.186*sin(phase))/repeat
            x=g.add(p,g.mul(step,f))
            def inset(field):
                a,b=field[i+di][j+dj],field[u+di][v+dj]
                y=g.add(a,g.mul(g.sub(b,a),f))
                return g.norm(g.sub(y,x))
            top,bottom=inset(A),inset(B)
            inside=g.norm((top[0]+bottom[0],top[1]+bottom[1],0.))
            lift=.00127+.00031*sin(phase*1.67)
            roll=(1.-f)*radius(count)+f*radius(count+1)
            spread=.00345+.00137*sin(phase*.787)
            displacement=.0075-.0026*cos(phase*.745)
            def shifted(vec,depth,shift,height):
                return g.add(x,g.add(g.mul(vec,depth),
                        g.add(g.mul(tangent,shift),(0.,0.,height))))
            path=[shifted(top,displacement,spread,-.0014),
                  shifted(top,.68*displacement,.82*spread,.00051),
                  shifted(inside,-roll-.00013,.41*spread,lift),
                  shifted(inside,-roll-.00048,0.,0.),
                  shifted(inside,-roll-.00013,-.44*spread,-lift),
                  shifted(bottom,.52*displacement,-.81*spread,-.00064),
                  shifted(bottom,displacement,-spread,.0015)]
            shade=yarn[(count*5+r+2*k)%len(yarn)]
            round_tube(g,path,.000712+.00014*cos(phase),shade,5,'straw')


def barrow_load(seed):
    """Three sacks on the slats and two settling into the spaces above.

    Check the supporting height against the preceding pair of bags in
    both directions so that shifted corners bear on the cloth below.
    """
    from random import Random
    import geo as g
    import numpy as np
    rng=Random(81033+seed)
    n,m=38,34
    u,v=np.mgrid[-1:1:(n+1)*1j,-1:1:(m+1)*1j]
    # More stations near the stitched ends allow the cloth to turn in
    # continuously. Keep the long axis at the original board position.
    u=np.sin(1.392*u)/sin(1.392)
    v=np.sin(1.371*v)/sin(1.371)
    u[[0,-1]]=np.array([[-1.],[1.]])
    v[:,[0,-1]]=np.array([[-1.,1.]])
    y=.349*u
    tones=('846749','907344','aa8862','907851','a88864','987847')
    previous=[]
    for layer in (0,1):
        rows=[]
        for j in range(3-layer):
            x0=(j-(1.-.5*layer))*.405-.013
            a,b,c=(rng.random()*tau for _ in range(3))
            h=rng.uniform(.205,.238) if layer else rng.uniform(.177,.192)
            w=.188 if layer else .193
            # Let one shoulder slump down while the other stays full.
            # The outer seams are cut to the same length on each side.
            x=x0+w*v*(1.-(.184+.051*cos(a))*u**4+.029*u**3)
            x+=.004*sin(c)*u+.0027*np.sin(5*u+4*v+a)
            x+=(.0037*np.sin(12*u+c)+.0021*np.cos(16*u+2*v+b))*v**6
            yy=y*(1.-.053*v**4)
            yy+=.008*np.sin(b+2*v)+.0026*u**6*np.sin(8*v+u+a)
            yy-=.0012*u**17*(.81+.24*np.sin(5*v+a))
            x-=.00073*v**15*(.77+.26*np.cos(6*u+b))
            # A folded seam rises into the gathered end on one side.
            minimum=np.full(u.shape,.5485)
            plane=.548
            if layer:
                x+=.006*sin(a)+.008*u*cos(b)
                yy+=.018*sin(b)+.008*v*sin(c)
                station=np.stack((x,yy,minimum),axis=-1)
                for support in previous[j:j+2]:
                    minimum=np.maximum(minimum,_bearing(support,station))
                plane=.713
            margin=(1.-abs(u)**2.654)*(1.-abs(v)**2.795)
            puff=np.minimum(1.,1.086*np.maximum(0.,margin)**.461)
            wrinkle=.008*np.sin(6*u+5*v+b)+.003*np.sin(9*v-8*u+c)
            wrinkle+=.006*u**4*np.sin(14*v-2*u+a)+.005*v**6*np.sin(15*u-5*v+c)
            for side in (-1,1):
                line=.69*u+.276*np.sin(3*v+b)-side*.472
                wrinkle-=.011*np.exp(-(line/.043)**2)*(.6+.4*np.cos(5*v+c))
            # Keep the turned-back edge close to the bulging sides.
            # The heavier wrinkles lift the free upper face only.
            lip=plane+h*(.434+.036*cos(a))+.011*u-.009*v**5
            lip+=.011*np.sin(3*u+v+a)+.21*wrinkle+.003*np.cos(7*v+3*u+b)
            lip-=layer*(.024*u**4*(1.-.58*v*cos(a))-.016*v*sin(b))
            lip=np.maximum(lip,minimum+.006)
            if layer:
                z=plane+.937*h+wrinkle-.012*np.cos(3*v+.32*u)+.012*np.sin(4*u+v+b)
                z+=.037*v*sin(a)+.018*u*cos(b)-.039*u**4*(1.+.53*v*cos(a))
                fold=u+.45*sin(a)+.224*v+.13*np.sin(5*v+c)
                z-=.019*np.exp(-(fold/.123)**2)*(.6+.4*np.cos(3*v+a))
                z-=.026*np.exp(-((v-.24*cos(c))/.389)**2-((u+.49*sin(a))/.593)**2)
            else:
                z=plane+h+wrinkle*.583+.006*np.sin(2*u+2*v+c)
                z-=.009*(1.-u**4)*np.exp(-(v/.63)**2)
            top=lip+np.maximum(.009,z-lip)*puff
            low=np.maximum(minimum,lip-puff*(lip-plane+.058+.012*layer))
            low[margin==0]=lip[margin==0]
            top[margin>0]=np.maximum(top[margin>0],low[margin>0]+.0012)
            upper=np.stack((x,yy,top),axis=-1)
            lower=np.stack((x,yy,low),axis=-1)
            rows.append(upper)
            tint=rng.choice(tones)
            for k in range(n):
                for i in range(m):
                    g.quad(upper[k,i],upper[k,i+1],upper[k+1,i+1],upper[k+1,i],tint,'fabric')
                    g.quad(lower[k,i],lower[k+1,i],lower[k+1,i+1],lower[k,i+1],tint,'fabric')
            basting(g,upper.tolist(),lower.tolist(),j+3*layer)
        previous=rows
