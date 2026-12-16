"""Portable cargo hatch covers for the steamers.

The 1930 Load Line Convention, Rules XIII–XVI, describes cleats, battens,
wedges, tarpaulins and securing eyes. It does not identify any of these
vessels. Hold sizes, weathering and working arrangements here are inferred.
"""
from functools import lru_cache
from math import cos,sin,pi,tau,ceil,exp,sqrt,atan2,acos
from random import Random

from bisect import bisect_right


WOOD,IRON,CLOTH,ROPE='wood','metal','fabric','straw'


BOARDS=('816649','856e52','725941','7b6249','7f6349','786147')
COVERS=('86785d','726444','63644e','907858','665d4f','81755b','716952','a59a7d','6d674e','817657','746154')
ROLL=('756349','695c49','766649')
PANEL_TONES=(-4,0,3,-1,0,-3,1)


def _canvas_colour(tone,offset):
    return bytes(i+offset for i in bytes.fromhex(tone)).hex()


def cloth_tones():
    colours={_canvas_colour(t,d) for t in COVERS for d in PANEL_TONES}
    return colours.union(ROLL,('736048','5a4c39','503f2f'))


def _cable(path,radius,shade,sides=8,closed=False):
    """Parallel transport of the section round a turn, with no exposed mitres."""
    u,_,_=g.axes(path[-1] if closed else path[0],path[1])
    rings=[]
    for j,p in enumerate(path):
        a=path[j-1] if j or closed else p
        b=path[(j+1)%len(path)] if j+1<len(path) or closed else p
        direction=g.norm(g.add(g.norm(g.sub(p,a)),g.norm(g.sub(b,p))))
        v=g.norm(g.cross(direction,u))
        u=g.cross(v,direction)
        rings.append([g.add(p,g.add(g.mul(u,c*radius),g.mul(v,t*radius))) for c,t in g.circle(sides)])
    if closed:
        # The lay can drift around a long closed loop. Preserve the
        # nearest vertices on the final join to avoid a pinched seam.
        k=min(range(sides),key=lambda i:sum((a-b)**2 for a,b in zip(rings[-1][0],rings[0][i])))
        rings.append(rings[0][k:]+rings[0][:k])
    else:
        g.poly(rings[0][::-1],shade,ROPE)
        g.poly(rings[-1],shade,ROPE)
    for a,b in zip(rings,rings[1:]):
        for i in range(sides):
            g.quad(a[i-1],a[i],b[i],b[i-1],shade,ROPE)


def _rolled(length,width,seed,phase):
    """Rolled sheet at the edge of an exposed timber cover."""
    rng=Random(round(length*773+seed*997.))
    n=round(length/.309)
    for i in range(n):
        u=length*((i+.5)/n-.5)
        tone=rng.choice(BOARDS)
        g.box((u,0,.588),(length/n-.009,width+.069,.093),tone,WOOD)
    if seed>2:
        g.rod((-.49*length,.407*width,.803),(.49*length,.407*width,.803),.174,'736345',CLOTH,12)
        return
    y0=width*.5-.323
    if seed==0:y0=-y0
    count={0:2,1:3,2:4}[seed]
    sections=40
    ties=[(j+.37+rng.uniform(-.13,.25))/count for j in range(count)]
    radius=(.176,.204,.167)[seed]
    def section(t,angle,extra=0.):
        bend=.011*sin(11*t+phase)
        twist=.019*sin(4.8*t-1.)
        pinch=sum(.057*exp(-((t-u)*length/.104)**2) for u in ties)
        base=radius*(1.+.059*cos(16.*t)+.032*sin(39.*t+phase)-pinch)
        size=base*(1.+.041*cos(3*angle+.71*t)+.028*sin(5*angle+12*t+phase))
        end=.004*sin(3*angle+phase)*abs(2*t-1.)**7
        x=(t-.5)*(length-.112)+end
        y=y0+bend+twist+(size+extra)*cos(angle)
        z=max(.63451+min(0.,.0003-extra),.625+base+(size+extra)*sin(angle))
        return x,y,z
    # A flattened underside settles on the boards. The roll necks under
    # a varying number of thin retaining bands.
    row=sorted(set([j/31 for j in range(32)]+[u+t/length for u in ties for t in (-.053,0,.053)]))
    for j,t in enumerate(row):
        ring=[section(t,k*tau/sections) for k in range(sections)]
        if j:
            for k in range(sections):
                g.quad(last[k-1],last[k],ring[k],ring[k-1],
                       ROLL[seed],CLOTH)
        if not j or j==len(row)-1:
            side=1. if j else -1.
            cy=sum(p[1] for p in ring)/len(ring)
            cz=sum(p[2] for p in ring)/len(ring)
            # The end of a winding shows the continuous spiral
            # of cloth. Form shallow recesses between the outer turns
            # while keeping the perimeter welded to the actual roll.
            prior=ring
            for level in range(1,31):
                fraction=1.-level/31.
                band=[]
                for k,(x,y,z) in enumerate(ring):
                    turn=(6.1*fraction+k/sections+.217*sin(5.*fraction+phase))%1.
                    depth=.008*exp(-((turn-.5)/.162)**2)
                    band.append(((t-.5)*(length-.112)+side*(.004-depth+.006*sin(4.*fraction+phase)),
                                 cy+(y-cy)*fraction,cz+(z-cz)*fraction))
                for k in range(sections):
                    shade='5a4c39' if .405<((6.1*fraction+k/sections+.217*sin(5.*fraction+phase))%1.)<.622 else '736048'
                    a,b=prior[k-1],prior[k]
                    c,d=band[k],band[k-1]
                    if side<0:b,d=d,b
                    g.quad(a,b,c,d,shade,CLOTH)
                prior=band
            g.poly(band if side>0 else band[::-1],'503f2f',CLOTH)
        last=ring
    for t in ties:
        for dx in (-.009,.009):
            _cable([section(t+dx/length,k*tau/sections,.006) for k in range(sections)],.009,'493b30',7,True)
        knots=[section(t+dx/length,angle,lift) for dx,angle,lift in (
            (-.009,1.35,.01),(-.014,1.416,.019),(.012,1.56,.029),(.029,1.723,.017),
            (.035,1.859,.009),(.061,2.057,.009),(.074,2.219,.009))]
        _cable(knots,.011,'705938')


def _edge_strip(half,side,across,length,seed,quality):
    """Retaining strip with steel lugs and opposing hardwood wedges."""
    offset=half+.054
    def p(x,y,z):return (side*(offset+y),x,z) if across else (x,side*(offset+y),z)
    def block(centre,size,shade,mat):
        g.box(p(*centre),(size[1],size[0],size[2]) if across else size,shade,mat)
    block((0,.027,.381),(length-.094,.052,.078),
          ('6b5039','654e36','50473d')[seed%3],WOOD if seed%3!=2 else IRON)
    if not quality:return
    n=max(1,ceil((length-.246)/(.572 if seed==2 else .604)))
    for i in range(n+1):
        x=(length-.246)*(i/n-.5)
        block((x,.029,.129),(.081,.216,.039),'58473b',IRON)
        block((x,.121,.285),(.074,.027,.331),'4c4037',IRON)
        # The thin leading edge enters the slot along the coaming.
        a=x-.113
        b=x+.097
        for j,(u,r) in enumerate(((a,.024),(b,.054))):
            ring=[p(u,.053,.337),p(u,.053+r,.337),p(u,.053+r,.411),p(u,.053,.411)]
            if (side<0)!=across:ring.reverse()
            if j:
                for m in range(4):g.quad(prev[m-1],prev[m],ring[m],ring[m-1],'75593e',WOOD)
                g.poly(ring,'71563a',WOOD)
            else:g.poly(ring[::-1],'866d4c',WOOD)
            prev=ring


def _tie_end(x,side,y0,p0,rad):
    """An open cheek plate, transverse pin, bight and whipping."""
    ypin=y0+.276
    zpin=.202
    offset=rad+.001
    for k in (-1.,1.):
        u=x+.071*k
        g.box((u,side*(y0+.138),.124),(.031,.319,.044),'4f443a',IRON)
        g.box((u,side*ypin,.164),(.031,.079,.084),'4f443a',IRON)
        g.rod((u-.016,side*ypin,zpin),(u+.016,side*ypin,zpin),.047,'584b3b',IRON,12)
    g.rod((x-.097,side*ypin,zpin),(x+.097,side*ypin,zpin),.023,'75604c',IRON,14)
    # The return lines up beside the standing part, clear of the
    # cleats and the back of the eye. Seize the two parts together.
    py,pz=y0+.267,.457
    path=[p0,(x-offset*.47,side*(y0+.211),.534),(x-offset,side*py,pz)]
    radius=.023+rad-.0004
    dy,dz=py-ypin,pz-zpin
    arc=acos(radius/sqrt(dy*dy+dz*dz))
    start=atan2(dz,dy)-arc
    for j in range(13):
        t=j/12
        a=start-2.*(pi-arc)*t
        path.append((x+offset*(2*t-1.),side*(ypin+radius*cos(a)),zpin+radius*sin(a)))
    path.append((x+offset,side*py,pz+.004))
    turns=[]
    for i in range(49):
        a=tau*i/15.
        turns.append((x+(2.*rad+.002)*cos(a),side*(py+(rad+.005)*sin(a)),pz-.029+.00056*i))
    _cable(turns,.004,'705e44',6)
    return path


def _canvas(length,width,eave,crown,x,seed,tone):
    quality=seed<3
    a=length*.5+.011
    b=width*.5+.011
    phase=x+length*.303
    rng=Random(round(1151*x+924*length))
    pitch=(1.853,1.503,1.319)[seed%3]
    if seed==0 and x<6.:pitch=1.587
    count=max(2,round(length/pitch))
    if seed>2:count=max(2,round(length/2.09))
    # Stagger the leads. Shoulder folds radiate from the eye at each end.
    courses=[]
    for i in range(count):
        u=(i+.49+rng.uniform(-.164,.145))/count
        skew=rng.uniform(-.16,.17)/count
        if seed==1:skew=(.36 if i%2 else -.292)/count
        if seed==2:
            skew*=.81 if x>18. else 1.36 if x>-20. else .914
        # Leave room for the wedge on either end of the run.
        allowance=max(.029,min(u,1.-u)-.386/length)
        courses.append((u,min(allowance,max(-allowance,skew))))
    n=max(32,round(length/.145)) if quality else max(14,count*4)
    m=24 if quality else 12
    if seed==2:n=round(length/.094)
    layers=(0.,.023,.054,.092,.151,.312,.497,.692,.753,.821,.876,.913,1.) if quality else (0.,.075,.39,.821,1.)
    panel=(5,4,6)[seed%3]
    ugrid=[i/n for i in range(n+1)]
    vgrid=[2.*j/m-1. for j in range(m+1)]
    stitches=[]
    if quality:
        # The sheet turns two ways at each corner. Resolve a short
        # rounded fold in plan, and a lapped seam between panels.
        ugrid.extend(u for d in (.018,.046,.082) for u in (d/(2.*a),1.-d/(2.*a)))
        vgrid.extend(v for d in (.018,.046,.082,.122) for v in (d/b-1.,1.-d/b))
        stitches=[vgrid[i] for i in range(panel,m-1,panel)]
        vgrid.extend(v0+delta/b for v0 in stitches for delta in (-.033,.028))
        ugrid.sort()
        vgrid.sort()
    n,m=len(ugrid)-1,len(vgrid)-1
    @lru_cache(maxsize=None)
    def point(u,v,t=0.):
        s=2.*u-1.
        dx,dy=a*s,b*v
        free=1.
        pull=0.
        tension=0.
        gather=0.
        for middle,bias in courses:
            dist=2*a*(u-middle-bias*v)
            if quality and abs(dist)<.753:
                radial=(1.-abs(v))*b
                shoulder=abs(dist)-.17-.29*radial-.07*t
                pull+=exp(-(radial/.752)**2)*exp(-(shoulder/.259)**2)*sin(22.4*shoulder+.52*cos(11.*dist+phase))
                tension+=exp(-(dist/(.151 if seed==2 else .122))**2)
                if seed==2:
                    # Thicker ropes bite deeper on the long pair of covers.
                    # A little loose cloth bunches either side of the lead.
                    fold=abs(dist)-.192-.067*sin(6.*dy+phase)
                    gather+=exp(-(fold/.106)**2)*(.019+.012*sin(5.76*dy+9.11*dist))
            if abs(dist)<.441:
                free*=1.-exp(-(dist/.136)**2)
        top=eave+crown*(1.-abs(v)**1.51)*(1.-.049*s*s)
        ridge=.014*sin(6.03*dy+1.13*dx+phase)+.009*sin(4.86*dx+3.32*dy)
        crease=.017*sin(11.1*dx+4.11*dy+.69*cos(5.721*dx))*v*v
        top+=(.029+ridge+crease+.011*cos(.71*dx-2.67*dy))*free+.006*sin(7.19*dx+dy)
        seam=.0
        for q in stitches:
            if abs(v-q)<.011/b:
                seam=.0061+.0018*cos(6.74*dx+3.13*dy+phase)
        if seed==2:
            top+=.031*pull-.031*tension+seam+gather
            top+=free*(.021*sin(3.21*dx-3.69*dy+phase)+.017*cos(4.42*dy+2.1*dx))
        else:
            top+=.021*pull-.011*tension+seam
        if seed==2:
            # The canvas is stretched around a firm perimeter. Preserve
            # the larger wrinkles inboard and flatten only the turn itself.
            fade=min(1.,(1.-abs(v))*b/.297)
            smooth=eave+.012+.011*sin(5.114*dx+phase)-.031*tension
            smooth+=crown*(1.-abs(v)**1.51)*(1.-.049*s*s)
            top+=(smooth-top)*.808*(1.-fade)**2
        foot=.239+.033*sin(4.41*dx+3.24*dy+phase)+.021*sin(10.84*dx-7.31*dy)+.009*cos(9.02*dy-3.13*dx)
        if t<.151:
            roll=t/.151
            out=.046*sin(.5*pi*roll)
            h=top-.059*(1.-cos(.5*pi*roll))
        elif t<.753:
            drop=(t-.151)/.602
            h=(top-.059)*(1.-drop)+.444*drop
            wrinkle=sin(6.72*dx+4.27*dy+phase+2.56*t)+.609*cos(14.37*dx-7.8*dy+1.43*t)
            out=.046-.002*drop+(.031+.019*wrinkle)*sin(pi*drop)*(.51+.49*free)
        elif t<.913:
            h=.444-.146*(t-.753)/.16
            out=.044
        else:
            t0=(t-.913)/.087
            h=.298+(foot-.298)*t0
            out=.045+.015*t0*(.73+sin(8.76*dx+11.35*dy+phase))
        # The corner turn is pinched diagonally between the battens.
        du,dv=a*(1.-abs(s)),b*(1.-abs(v))
        if quality:
            outer=min(1.,t/.151)*max(0.,1.-max(0.,t-.5)/.23)
            pleat=exp(-(max(du,dv)/.351)**2)
            gather=sin(30.*(du-dv)+6.831*t+phase+.43*sin(34.*t))
            peak=pleat*(1.-.5*tension)*(.022*gather+.010*sin(8.14*t+phase))
            out+=outer*max(-.017,.016*pull-.016*tension+seam+peak)
            h+=peak*.9*(1.-t)**1.7
        # Round the same corner on both faces, including the turned hem.
        dx+=s*abs(s)**5*out
        dy+=v*abs(v)**5*out
        r=.078+.024*t-1.071*min(du,dv)
        if r>abs(du-dv):
            q=(du-dv)/r
            theta=.25*pi*(1.+q)
            dx-=s*r*(1.-cos(theta)-max(q,0.))
            dy-=v*r*(1.-sin(theta)-max(-q,0.))
        return dx,dy,h
    panels=[_canvas_colour(tone,PANEL_TONES[(bisect_right(stitches,v)+round(x))%len(PANEL_TONES)])
            for v in vgrid[:-1]]
    for i in range(n):
        u,uu=ugrid[i:i+2]
        for j in range(m):
            v,vv=vgrid[j:j+2]
            g.quad(point(u,v),point(uu,v),point(uu,vv),point(u,vv),panels[j],CLOTH)
    lip=[]
    for side,end in ((-1.,False),(1.,True),(1.,False),(-1.,True)):
        steps=m if end else n
        def ribbon(j,t):
            if end:return point(.5+.5*side,vgrid[j if side>0 else m-j],t)
            return point(ugrid[j if side<0 else n-j],side,t)
        for j in range(steps):
            lip.append(ribbon(j,1.))
            for t,t1 in zip(layers,layers[1:]):
                g.quad(ribbon(j,t),ribbon(j,t1),ribbon(j+1,t1),ribbon(j+1,t),tone,CLOTH)
        _edge_strip((length if end else width)*.5,side,end,width if end else length,seed,quality)
    if quality:_cable(lip,.007,'594931',6,True)
    # At each row interpolate the same triangle edges the renderer sees.
    # Keep each return outside the rolled edge while holding the plate.
    def sample(u,v,t):
        i=min(n-1,max(0,bisect_right(ugrid,u)-1))
        r=(u-ugrid[i])/(ugrid[i+1]-ugrid[i])
        return g.add(g.mul(point(ugrid[i],v,t),1.-r),g.mul(point(ugrid[i+1],v,t),r))
    for i,(middle,drift) in enumerate(courses):
        rad=rng.uniform(.016,.021) if quality else .025
        path=[]
        # Trace every ring and the diagonal shared by each pair of
        # triangles along the lead. Sampling only the crosswise rows
        # lets the inclined track jump through ridges in between.
        for j in range(m):
            v0,v1=vgrid[j:j+2]
            u0=middle+drift*v0
            du=drift*(v1-v0)
            cuts=[0.]
            lo=bisect_right(ugrid,min(u0,u0+du))-1
            hi=bisect_right(ugrid,max(u0,u0+du))
            for k in range(lo,hi):
                p,q=ugrid[k:k+2]
                for delta,step in ((p-u0,du),(q-u0,du),(p-u0,du-(q-p))):
                    if abs(step)<1.e-8:continue
                    t=delta/step
                    switch=.016/((v1-v0)*b)
                    if min(abs(s-t) for s in cuts)>switch and switch<t<1.-switch:cuts.append(t)
            for t in sorted(cuts):
                u=u0+t*du
                i=min(n-1,max(0,bisect_right(ugrid,u)-1))
                p,q=ugrid[i:i+2]
                weight=(u-p)/(q-p)
                p0=point(p,v0)
                p1=point(q,v1)
                p2=point(q,v0) if weight>t else point(p,v1)
                a1,b1,h=g.add(g.add(g.mul(p0,1.-max(weight,t)),g.mul(p1,min(weight,t))),
                              g.mul(p2,abs(weight-t)))
                # A plump crease beside the line can be higher than
                # the centreline. Lift the circular section only where
                # its underside would otherwise bite through the fold.
                height=rad+.00372
                if seed==2:
                    def slope2(p):
                        return (p[2]-p2[2])**2/((p[0]-p2[0])**2+(p[1]-p2[1])**2)
                    height=max(height,rad*sqrt(1.+slope2(p0)+slope2(p1))+.0024)
                path.append((a1,b1,h+height))
        a1,b1,h=sample(middle+drift,1.,0.)
        path.append((a1,b1,h+rad+.00372))
        tails=[]
        for side in (-1.,1.):
            u=middle+drift*side
            wrap=[]
            for t in layers[1:]:
                if t>.151:break
                px,py,pz=sample(u,side,t)
                angle=pi*.5*t/.151
                wrap.append((px,py+side*(rad+.004)*sin(angle),pz+(rad+.004)*cos(angle)))
            tip=wrap[-1]
            if quality:
                wrap=wrap[:-1]+_tie_end(tip[0],side,width*.5,tip,rad)
            else:wrap.append((tip[0],side*(b+.118),.261))
            tails.append(wrap)
        _cable(tails[0][::-1]+path+tails[1],rad,'816b4c' if i%3 else '675337',8 if quality else 5)
    point.cache_clear()


def hatch(x,h,length,beam,crown,seed):
    # The material palette is also read inside Blender, without Pillow.
    global g
    import geo as g
    # Leave the western companionway and the near aft awning posts clear.
    width=beam*.47
    offset=0.
    if seed==0 and not crown:width,offset=3.21,-.24
    if seed==1:
        width=5.45
        if not crown:width=4.964
    if seed==2 and x>20.:h+=.197
    if seed==1 and x>20.:h+=.088
    if seed==0 and x>12.:h+=.078
    if seed==2 and x<-28.:h+=.039
    with g.at((x,offset,h)):
        # The bottom of the steel coaming is let into the cambered deck.
        g.box((0,0,.067),(length,width,.974),'54483d' if seed!=1 else '423934',IRON)
        if not crown:
            _rolled(length,width,seed,x)
            return
        tone=('86785d','726444','63644e','907858','665d4f')[(seed+round(length))%5]
        if seed==0 and x<6.:tone='63644e'
        if seed==2:tone='6d674e' if x<-20. else '817657' if x<0 else '746154'
        if seed==1:tone='81755b' if 0.<x<15. else '716952' if x>0 else 'a59a7d'
        _canvas(length,width,.719,crown*(.68 if seed==2 else .885),x,seed,tone)
