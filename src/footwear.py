"""Fitted rush sandals and stitched low shoes, in the wearer's local coordinates."""
import numpy as np
from math import pi, tau
from footmesh import pose


def sandals(pattern, side, axes, place):
    """Anatomical toes, heel and lower leg within a single woven footbed."""
    foot=pattern.d['foot'+str(side)]
    a=np.array(foot['ankle'])
    p,tri,tones,rings=pose(a-[0,0,.091],-axes[1],axes[0],axes[2],side,a,foot['knee'])
    # The exposed tibia broadens under the rolled trouser hem. Keep
    # the ankle and the sandal fit unchanged and temper the calf swell.
    shin=np.array(foot['knee'])-a
    axis=shin/np.linalg.norm(shin)
    # The gastrocnemius reaches its widest point next to the hem.
    # Preserve the front edge of the tibia while easing the calf back
    # into the cloth. Each profile is shared by both phases of gait.
    for row in rings[1:]:
        length=(p[row]-a)@axis
        h=length/np.linalg.norm(shin)
        v=p[row]-a-length[:,None]*axis
        width=np.interp(h,[.125,.148,.177,.215,.272,.341,.40,.474,.528,.58,.62,.684,.73],
                           [.0286,.0296,.0303,.0309,.0324,.0347,.0371,.0407,.043,.0445,.0452,.0457,.042])
        stock=np.interp(h,[.125,.148,.177,.215,.272,.341,.40,.474,.528,.58,.62,.684,.73],
                           [.0285,.028,.027,.027,.032,.035,.039,.044,.047,.047,.043,.033,.024])
        lateral=axes[0]-axis*np.dot(axis,axes[0])
        lateral=lateral/np.linalg.norm(lateral)
        across=(v@lateral)[:,None]*lateral
        along=v-across
        p[row]+=(width/stock-1.)[:,None]*across
        scale=np.interp(h,[.125,.237,.4,.474,.528,.58,.62,.684,.73],
                          [1.,1.035,.977,.93,.925,.958,1.05,1.24,1.31])
        p[row]+=(scale-1.)[:,None]*along
    pattern.fcount+=len(tri)
    if pattern.src is not None:
        ab=np.stack((p[:,0]+.33*p[:,1],p[:,2]-.59*p[:,1]),axis=-1)/.44
        tint=np.ones((len(tri),3,4),'f')
        tint[:,:,:3]=np.clip(pattern.skin*tones[tri],0.,255.)
        slot=np.full(len(tri),pattern.src['skin'],dtype='i')
        pattern.sections.append((p,tri+pattern.vcount,slot,tint,ab[tri]))
        pattern.vcount+=len(p)
    n=48 if pattern.high else 32
    seed=pattern.seed+side
    angle=tau*np.arange(n)/n
    def edge(t,r,z):
        # Broaden both sides of the forefoot and tuck the waist under the arch.
        c,s=np.cos(t),np.sin(t)
        x=.055+.124*r*c+.00066*np.sin(15*t+seed)
        width=.046+.024*np.exp(-((x-.123)/.065)**2)+.007*np.exp(-((x+.035)/.034)**2)
        width-=.0045*np.exp(-((x-.031)/.031)**2)
        y=r*s*(width+.0011*np.cos(13*t+seed)+.00078*np.sin(19*t))
        y+=.0037*side*np.exp(-((x-.018)/.061)**2)-.004*side*np.maximum(c,0.)**4
        return np.stack((y,-x,z+.0021*np.maximum(c,0.)**8),axis=-1)
    rows=np.stack([edge(angle,r,h) for h,r in
                  ((0.,.93),(.002,.975),(.005,1.),(.011,1.),(.015,.98),(.017,.91))])
    straw=np.array([126.,94.,57.])
    pattern.sheet(place(rows),straw,'hide')
    # Two interlaced bindings share the edge over the instep.
    u=np.linspace(0.,tau,109 if pattern.high else 65)
    for j in range(2):
        twine=23*u+.47*np.cos(5*u+seed)+pi*j
        rim=edge(u,.987+.024*np.sin(twine),.0092+.0037*np.cos(twine))
        pattern.cord(place(rim),.00227,straw*(1.27 if j else .97),'hide',6)
    for k in (-1,1):
        outer=k==side
        band=[(.021,.045*k,.012),(.029,.046*k,.029),(.04,.0445*k,.046),
              (.048,.0415*k,.056 if outer else .061),
              (.056,.0365*k-.003*side,.0625 if outer else .067),
              (.065,.029*k-.005*side,.0695),(.077,.015*k-.011*side,.071 if outer else .0755),
              (.086,.011*k-.014*side,.068 if outer else .072),
              (.10,.008*k-.017*side,.062 if outer else .0645),
              (.114,.003*k-.020*side,.0565),(.124,-.020*side,.049),
              (.134,-.021*side,.042)]
        strap=np.array([(y,-x,z) for x,y,z in band])
        pattern.cord(place(strap),.0052+.0011*np.sin(np.linspace(0,pi,len(band))),straw*.64,'cloth',11)
        pattern.cord(place(strap+[.0001,0.,.005]),.00117,straw*.95,'cloth',6)
    pattern.cord(place([(-.021*side,-.134,.042),(-.021*side,-.139,.035),
                        (-.022*side,-.14,.015)]),.0042,straw*.79,'cloth',9)


def uppers(pattern, upper, place, leather, side):
    """Cut the tongue, quarters and vamp from the same curved last."""
    n=upper.shape[1]
    def surface(theta,row):
        theta,row=np.broadcast_arrays(theta,row)
        sample=n*(theta/tau%1.)
        j=np.floor(sample).astype(int)
        s=sample-j
        j=j%n
        i=np.floor(row).astype(int).clip(0,len(upper)-2)
        t=row-i
        def band(at):
            return (1.-s[...,None])*upper[at,j]+s[...,None]*upper[at,(j+1)%n]
        return (1.-t[...,None])*band(i)+t[...,None]*band(i+1)
    centre=1.5*pi
    # The facing edges curve in over a slightly recessed tongue.
    u=np.linspace(-1.,1.,15)[None,:]
    v=np.linspace(0.,1.,18)[:,None]
    rise=3.03+2.71*v+.173*u*u
    r=centre+u*(.466-.123*v)
    tongue=surface(r,rise)
    normal=np.stack((np.cos(r),np.sin(r),np.ones_like(r)*1.34),axis=2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    tongue+=normal*(.00071+.00147*(1.-u**2))[...,None]
    pattern.sheet(place(tongue),leather*1.11,'hide',closed=False,cap=False)
    for sign in (-1,1):
        width=.32-.064*v
        angles=centre+sign*(width+.208*(u+1.))
        quarter=surface(angles,rise)
        direction=np.stack((np.cos(angles),np.sin(angles),.96+0.*angles),axis=-1)
        quarter+=direction*(.00131+.00055*(1.-u**2))[...,None]
        pattern.sheet(place(quarter[:,::sign]),leather*1.18,'hide',closed=False,cap=False)
        pattern.cord(place(quarter[:,0]),.00091,leather*1.48,'hide',6)
        pattern.cord(place(quarter[:,2]),.00051,leather*.66,'hide',5)
    # Curved toe-cap seam and the double row of stitches just under it.
    theta=np.linspace(-1.29,1.29,41)
    for delta,radius,gain in ((0.,.00126,.56),(.075,.00067,1.79)):
        line=surface(centre+theta,2.816-1.28*(theta/1.29)**2+delta)
        line+=np.column_stack((np.sin(theta)*.0004,-.00064*np.cos(theta),.00051+theta*0.))
        pattern.cord(place(line),radius,leather*gain,'hide',6)
    # Crossing laces lie on the actual rising tongue. Staggered ends sit
    # in opposing eyelets with the upper lace crossing above the lower.
    for step in range(4):
        y=3.22+.493*step
        for sign in (-1,1):
            along=np.linspace(0.,1.,15)
            row=y+along*.493
            a=centre+sign*(.434-.025*step)*(1-2*along)
            height=np.sin(pi*along)
            p=surface(a,row+.118*(1.-height))
            lift=.00246+(.00255 if sign==side else .00614)*height
            p+=lift[:,None]*np.array([0.,-.62,.783])
            pattern.cord(place(p),.00147,leather*(2.09 if step%2 else 1.89),'cloth',7)
            if pattern.high:
                tilt=np.linspace(0.,tau,13)
                binding=p[0]+np.column_stack((.00264*np.cos(tilt),.00203*np.sin(tilt),
                                               .00193*np.sin(tilt)))
                pattern.cord(place(binding),.00056,leather*2.26,'hide',5)
