"""Boards and fittings of the two unmarked wagons on the quay.

All dimensions are in metres. The postcard shows the broad construction,
not the condition of the timber or particular fittings. A separate random
stream for each piece leaves the existing consignment and cast unchanged.
"""
from math import cos, pi, sin, tau
from random import Random


SIDING=('514135','563f33','503e31','46372b')
LOW=('76533c','674e34','6a5141')
DOOR=('412f27','534131','45342b')
END='4a3a30'
STANCHIONS=(-3.486,-2.25,-1.08,1.08,2.25,3.486)
HINGES=(-2.98,-1.63,0.,1.63,2.98)
THICK=.081
LAND=3.4675       # inside face of the end boards
M='metal'

# Isolated knots, in the coordinates of a sawn piece (length, breadth).
# The outer and inner sides were cut from different stock. The same
# coordinates drive the mesh stations and the sweep of the fibre.
KNOTS={
    ('door',-1):((1.496,-.445,.116),(2.493,.084,.078),(2.799,.803,.092)),
    ('door',1):((1.664,.631,.094),(2.272,-.271,.113)),
    ('side',-1):((-2.721,1.665,.118),(-1.536,2.437,.087),(1.864,1.196,.11)),
    ('side',1):((2.571,2.124,.113),(-1.985,1.818,.071)),
    ('drop',-1):((1.892,1.514,.129),(-.451,1.206,.11),(-2.891,1.671,.106)),
    ('drop',1):((.764,1.354,.104),(-1.716,1.517,.122)),
}


def _sweep(g,sections,shades,material):
    """Closed section, from one end to the other; no overlay faces."""
    previous=None
    for (centre,ring),tone in zip(sections,shades):
        if previous is None:
            for j,p in enumerate(ring):
                g.tri(centre,ring[j-1],p,tone,material)
        else:
            for j,p in enumerate(ring):
                g.quad(previous[j-1],ring[j-1],p,previous[j],tone,material)
        previous=ring
    for j,p in enumerate(ring):
        g.tri(centre,p,ring[j-1],tone,material)


def _joinery(g,p,size,tone,run,out,kind):
    """Keep the stock sizes at the joints. Ease the two exposed arrises.

    Cut short shallow chips in the arris itself, mainly where the sliding
    door is pulled or cargo is lifted over the low side. The return face
    and flat at the back stay full thickness beneath the straps.
    """
    cross=3-run-out
    length,width,depth=(size[i]*.5 for i in (run,cross,out))
    sign=1 if p[out]>0 else -1
    flip=sign!=(1 if (run+1)%3==cross else -1)
    steel=kind=='steel'
    ident=round(1000*p[0])+round(1000*p[1])*401+round(1000*p[2])*1583
    rng=Random(ident+50731)
    slide=kind=='door'
    exposed=kind=='drop'
    radius=rng.uniform(.0017,.0028) if steel else rng.uniform(.0032,.0056)
    cuts=[]
    # The two jambs and the bottom of the door see the most use.
    if not steel and length>.23:
        if slide:
            rough=abs(p[0])>.741
            count=2 if rough else rng.choice((0,1,1))
        elif exposed:
            count=rng.randint(2,4) if length>2. else rng.randint(0,2)
        else:
            count=int(rng.random()<(.43 if p[2]<1.65 else .17))
        for j in range(count):
            if slide:
                a=rng.uniform(-.25,.47) if rough and j else rng.uniform(-.901,-.619)
            else:a=rng.uniform(-length+.105,length-.105)
            cuts.append((a,rng.choice((-1.,1.)),rng.uniform(.027,.086),rng.uniform(.002,.0078)))

    # Stations at the steel edges retain the direction of runoff, instead
    # of averaging a dark line across a long unsupported span.
    positions=[-length,length]
    if not steel:
        pitch=.199 if slide else .318
        count=max(2,round(2*length/pitch))
        positions.extend(length*(2*j/count-1) for j in range(1,count))
        if slide:
            anchors=(1.11,1.314,1.612,1.699,1.811,1.914,2.05,2.128,2.969)
        elif out==1:
            anchors=(*STANCHIONS,*(HINGES if exposed and p[2]<1.36 else ()))
        else:
            anchors=(-.74,.74) if exposed else ()
        margin=(.0,) if slide else (-.112,-.052,.052,.112)
        positions.extend(a+d-p[run] for a in anchors for d in margin)
        if out==1:
            for a,v,r in KNOTS.get((kind,sign),()):
                if abs(p[cross]-v)<width:
                    positions.extend(a-p[run]+r*t for t in (-1.38,-.71,-.23,.03,.39,.84,1.45))
        for a,edge,r,bite in cuts:
            positions.extend(a+r*d for d in (-1.,-.32,0.,.51,1.))
    # A narrow end bevel preserves the opening, including the vent cuts.
    nose=min(radius,.012*length)
    stations=[-length,-length+nose]
    for u in sorted(positions):
        if stations[-1]+.006<u<length-nose-.006:stations.append(u)
    stations.extend((length-nose,length))

    def sections():
        for i,u in enumerate(stations):
            cut_end=i==0 or i==len(stations)-1
            def xyz(v,h):
                q=list(p)
                q[run]+=u
                q[cross]+=v
                q[out]+=sign*h
                return tuple(q)
            ring=[xyz(-width,-depth)]
            for side in (-1.,1.):
                bite=0.
                for a,edge,r,w in cuts:
                    if edge==side:
                        t=(u-a)/r
                        bite+=w*max(0.,1.-abs(t))*(1.+.39*t)
                # Two flat support loops isolate the long face from
                # the changing profile around a chipped edge.
                radius_here=radius*(1.+.108*sin(16.47*u+ident*side))
                r=radius_here+.54*bite
                face=depth-(nose*.64 if cut_end else 0.)
                lip=width-.58*bite
                arc=[xyz(side*lip,face-r-.18*bite),
                     xyz(side*(lip-.147*r),face-.497*r-.16*bite),
                     xyz(side*(lip-.50*r),face-.135*r-.083*bite),
                     xyz(side*(lip-r),face),
                     xyz(side*(lip-1.62*r),face)]
                if not steel:arc.append(xyz(side*width*.51,face))
                if side<0:
                    ring.extend(arc)
                    # A slight cup between fixed edges. Never protrude into
                    # the door runners or move the inside face into cargo.
                    cup=0. if steel else .00053+.00037*sin(4.26*u+ident)
                    ring.append(xyz(0.,face-cup))
                else:ring.extend(reversed(arc))
            ring.append(xyz(width,-depth))
            if flip:ring.reverse()
            yield xyz(0.,0.),ring
    _sweep(g,sections(),[tone]*len(stations),M if steel else 'wood')


def _turned(g,p,normal,profile,count=16,phase=0.):
    """Turn a stepped head or barrel, leaving no caps at internal joints.

    A negative radius gives a true hexagonal flat on a 12-vertex ring.
    """
    a,b,n=g.axes((0.,0.,0.),normal)
    ring=[]
    for k in range(count):
        angle=phase+tau*k/count
        ring.append(g.add(g.mul(a,cos(angle)),g.mul(b,sin(angle))))
    def sections():
        for z,r,tone in profile:
            centre=g.add(p,g.mul(n,z))
            cross=[]
            for k,v in enumerate(ring):
                reach=abs(r)*(.86602540378 if r<0 and k%2 else 1.)
                cross.append(g.add(centre,g.mul(v,reach)))
            # _sweep walks clockwise as seen from outside the end.
            yield centre,cross[::-1]
    _sweep(g,sections(),[c for z,r,c in profile],M)


def _bolt(g,p,normal,radius,reach):
    """A seated washer and chamfered head, with dull oxide under the rim."""
    phase=round(p[0]*113.)+round(p[1]*491.)+round(p[2]*227.)
    head=('635447','655749','6e5e4e','74624d','584d43')[phase%5]
    wear=('786a57','897860','746451','928168')[phase%4]
    r=radius
    _turned(g,p,normal,((-.0016,1.18*r,'342e28'),(.0012,1.28*r,'392f27'),
                        (.0036,1.19*r,'5e4e3e'),(.0036,-r,'47382d'),
                        (reach-.002,-r,'55483d'),(reach,-.843*r,wear),
                        (reach+.00046,-.717*r,head)),12,.179*phase)


class Body:
    """Keep the two widths, wheelbase and existing cargo datum unchanged."""

    def __init__(self,covered,half):
        import geo
        self.g=geo
        self.van=covered
        self.half=half
        self.iron='494441'
        self.soot='282927'

    def siding(self,s,row,rng):
        z=1.045+.155*row
        if self.van:
            # Butt the boards into the end panel. The short courses
            # leave space on both sides of each louvred aperture.
            spans=((1.058,2.636),(3.314,LAND)) if row in (10,11,12) else ((1.058,LAND),)
            for t in (-1,1):
                tone=rng.choice(SIDING)
                for a,b in spans:
                    _joinery(self.g,(t*(a+b)*.5,s*self.half,z),(b-a,THICK,.151),tone,0,1,'side')
        else:
            _joinery(self.g,(0,s*self.half,z),(2*LAND,THICK,.151),rng.choice(LOW),0,1,'drop')
        _joinery(self.g,(3.51*s,0,z),(.085,2*self.half+THICK,.151),END,
                 1,0,'side' if self.van else 'drop')

    def fixed_irons(self,s,height):
        g=self.g
        half=self.half
        n=(0,s,0)
        for k in range(-7,8):
            # Keep the bolted line clear of the castings at both steps.
            _bolt(g,(k*.466,s*(half+.004),.776),n,.0175,.012)
        for x in STANCHIONS:
            _joinery(g,(x,s*(half+.049),.97+height/2),(.098,.056,height),self.soot,2,1,'steel')
            for z in (1.05,.89+height):
                _bolt(g,(x,s*(half+.077),z),n,.022,.021)
        if self.van:
            self.threshold(s)
            return
        _joinery(g,(0,s*(half+.013),1.76),(7.043,.107,.069),self.iron,0,1,'steel')
        # The worn knuckles are on the same axis as the old hinge pins.
        for u in HINGES:
            _joinery(g,(u,s*(half+.048),1.078),(.107,.091,.301),self.iron,2,1,'steel')
            for z in (1.067,1.19):
                _bolt(g,(u,s*(half+.0935),z),n,.015,.012)
            _turned(g,(u,s*(half+.078),.978),(1.,0.,0.),
                    ((-.102,.018,'514338'),(-.099,.023,'705f4c'),(-.09,.023,'52443b'),
                     (-.088,.037,'493c30'),(-.084,.041,'5c4e42'),(-.047,.041,'4d4036'),
                     (-.044,.035,'695647'),(-.044,.029,'362d28'),(-.041,.029,'332d26'),
                     (-.041,.04,'453931'),(-.037,.044,'625549'),(.037,.044,'594c3f'),
                     (.041,.04,'6e5d49'),(.041,.029,'3b312a'),(.044,.029,'362f28'),
                     (.044,.035,'483a31'),(.047,.041,'655748'),(.084,.041,'51453d'),
                     (.088,.037,'6b5946'),(.09,.023,'4f3d30'),(.099,.023,'685545'),
                     (.102,.018,'74624e')),14)
        for y in (-.74,.74):
            _joinery(g,(3.56*s,y,1.393),(.097,.102,.838),self.iron,2,0,'steel')
            for z in (1.053,1.663):
                _bolt(g,(3.6085*s,y,z),(s,0,0),.02,.017)

    def threshold(self,s):
        """Fill the reveal between the floorboards and the outer sill.

        A flush iron wearing strip bears directly on the existing beam.
        Its rolled lip is worn down a few millimetres at the loading edge.
        """
        edge=self.half-.0315
        rows=[]
        shades=[]
        for j in range(35):
            x=(j-17)*.0604
            loss=(.00076+.00059*sin(14.2*x+s)+.00044*cos(21.2*x+3*s))
            loss+=.00225*max(0.,1.-abs(x+.229*s)/.316)
            def p(z,d):
                return (x,s*(edge+d),z)
            ring=[p(.966,0.),p(.966,.0355),p(.991-loss,.0355),
                  p(.995-loss,.034),p(.998-loss,.031),p(.999-loss,.026),
                  p(.9994-.41*loss,.013),p(.9994,0.)]
            rows.append((p(.981,.018),ring if s<0 else ring[::-1]))
            shades.append('776952' if loss>.0022 else '655a49' if loss>.0011 else '51493f')
        _sweep(self.g,rows,shades,M)

    def sliding_door(self,s,rng):
        g=self.g
        n=(0,s,0)
        for j in range(12):
            _joinery(g,((j-5.5)*.179,1.193*s,2.043),(.176,.049,2.129),
                     rng.choice(DOOR),2,1,'door')
        for j in (-1,1):
            xx=j*1.023
            _joinery(g,(xx,s*1.227,2.043),(.081,.041,2.149),self.iron,2,1,'steel')
            _joinery(g,(0,s*1.231,2.043+j*.982),(2.177,.058,.091),self.iron,0,1,'steel')
            _joinery(g,(j*.82,s*1.235,3.093),(.13,.09,.186),self.soot,2,1,'steel')
            for height in (1.146,1.736,2.375,2.937):
                _bolt(g,(xx,s*1.2475,height),n,.0175,.013)
            for k in range(-2,3):
                _bolt(g,(k*.382,s*1.26,2.043+j*.982),n,.016,.012)
            # The roller cheek surrounds an oily bearing and the head
            # bears on the raised centre, clear of the running surface.
            x=j*.821
            _turned(g,(x,s*1.277,3.129),n,
                    ((0.,.068,'35302b'),(.003,.072,'625343'),(.018,.072,'615344'),
                     (.022,.069,'716452'),(.024,.061,'6a5a4b'),(.022,.057,'42372e'),
                     (.021,.042,'382f29'),(.024,.037,'39322b'),(.026,.035,'504439')),24)
            _bolt(g,(x,s*1.303,3.129),n,.026,.017)
        # Dirt remains under the feet. Oxide on the working length has
        # been rubbed off at hand height, leaving the returns darker.
        for z in (1.692,2.047):
            _joinery(g,(-.844,s*1.227,z),(.082,.024,.098),'59483a',2,1,'steel')
            _turned(g,(-.844,s*1.237,z),n,
                    ((0.,.025,'44372b'),(.008,.025,'796554'),(.013,.018,'604e3c'),
                     (.058,.017,'635343')),14)
            for sign in (-1,1):
                _bolt(g,(-.844,s*1.239,z+.036*sign),n,.0077,.0081)
        _turned(g,(-.844,s*1.293,1.692),(0.,0.,1.),
                ((-.013,.012,'665643'),(-.01,.017,'796654'),(.027,.018,'6b5847'),
                 (.064,.0178,'796953'),(.116,.0174,'8a7b63'),(.224,.0172,'93856e'),
                 (.282,.0176,'897963'),(.334,.018,'71614f'),(.364,.017,'665644'),
                 (.368,.012,'816e58')),18)


def _grain(points,kind,side,van):
    """Return metric UV and an sRGB offset for the existing timber shader.

    Do not choose an axis from a triangle's length. At a split, a chipped
    board has short triangles whose longest side crosses the grain.
    """
    import numpy as np
    x,y,z=points.T
    x=x+(25. if van else 17.109)
    y=y+60.
    half=1.091 if van else .925
    door=kind=='door'
    end=kind=='end'
    if door:
        # Coordinates move with each sliding panel. Keep the continuous
        # weathering of the two pull feet independent of any single cut.
        u=z
        v=x-(1.974 if side<0 else -.396)
        course=np.floor(v/.179+6.)
        h=v-(course-5.5)*.179
        width=.088
        depth=1.2565-side*y
        phase=.713
    else:
        u=y if end else x
        v=z
        course=np.rint((z-1.045)/.155)
        h=z-(1.045+.155*course)
        width=.0755
        depth=(3.5525-side*x) if end else (half+.0405-side*y)
        phase=1.318 if end else .412
        if van:
            # The vent divides the upper three courses into shorter cuts.
            phase+=.93*(x>0)+1.183*((course>=10)&(course<=12)&(abs(x)>3.31))
    phase=phase+side*1.053+course*4.172+(0. if van else .453)
    fade=np.sin(phase+u*3.611)
    # A broad, non-uniform band of greyed fibre. Include a small curl
    # of grain at the rounded lip rather than ending with a sharp decal.
    dist=width-np.abs(h)
    outer=np.clip(1.-depth/.022,0.,1.)
    uv_u=u+np.sin(.83*phase)*3.614
    uv_v=h+np.cos(phase)*1.713+.0028*fade+.0017*np.cos(8.73*u-2.718*phase)
    uv_v+=np.sign(h)*np.clip(depth,0.,.017)*np.clip(1.-dist/.012,0.,1.)
    grey=2.1*fade+1.54*np.cos(phase+2.18*u+13.72*v)
    for a,b,r in KNOTS.get((kind,side),()):
        along=(u-a)/r
        across=(v-b)/(.317*r)
        ellipse=along*along+across*across
        curl=np.exp(-.737*ellipse)
        uv_v+=.039*across*curl
        uv_u-=.022*along*curl
        grey+=4.4*curl-22.*np.exp(-4.27*ellipse)
    # Worn corners reveal a little undarkened wood. Low on the frame,
    # splash and recessed joints stay darker than the protected middle.
    edge=np.clip(1.-np.abs(dist-.004)/.008,0.,1.)
    bruised=np.clip(depth/.0033,0.,1.)*edge*outer
    grey+=edge*(2.9+fade*2.4)+bruised*(10.+2.9*np.cos(42.*u+phase))
    dirt=np.clip((1.317-z)*3.086,0.,1.)*(6.3+1.7*fade)
    oxide=np.zeros_like(u)
    if door:
        palm=np.exp(-((v+.844)/.122)**2-((z-1.879)/.206)**2)
        palm+=.45*np.exp(-((v-.883)/.114)**2-((z-1.697)/.136)**2)
        joint=np.exp(-((v+.844)/.044)**2)
        feet=sum(np.exp(-((z-a)/.059)**2) for a in (1.692,2.047))
        grey+=palm*(18.+2.8*fade)
        dirt+=joint*feet*16.
        oxide+=joint*np.exp(-((z-1.638)/.109)**2)*.95
        sill=np.exp(-((z-1.128)/.089)**2)
        grey+=sill*(5.+5.*np.sin(22.*v+.74*phase))
        band=np.exp(-((abs(v)-.982)/.043)**2)
        dirt+=band*(8.9+3.16*fade)
        oxide+=band*np.exp(-((z-1.152)/.233)**2)
    elif not end or not van:
        straps=STANCHIONS if not end else (-.74,.74)
        nearest=np.minimum.reduce([abs(u-a) for a in straps])
        shoulder=np.exp(-((nearest-.048)/.041)**2)
        dirt+=shoulder*(7.1+3.2*np.sin(5.24*z+3.41*u))
        upper=3.013 if van else 1.677
        oxide+=shoulder*(.86+.24*fade)*np.exp(-((z-upper)/.177)**2)
        if not van and not end:
            # The upper plank is rubbed in loading. Short iron straps
            # protect the lower board and leave runoff below the pins.
            hinge=np.minimum.reduce([abs(x-a) for a in HINGES])
            lower=np.exp(-((z-1.082)/.142)**2)
            oxide+=np.exp(-((hinge-.069)/.048)**2)*lower
            dirt+=5.67*lower*np.exp(-(hinge/.114)**2)
            grey+=np.clip((z-1.55)/.187,0.,1.)*(4.83+2.8*fade)
    weather=(grey-dirt)[:,None]+oxide[:,None]*np.array((2.,-4.,-6.))
    return np.column_stack((uv_u,uv_v)),weather*outer[:,None]


def dress(triangles,wood,tints,uv):
    """Orient and colour only the wagon planks, never the lading or apron."""
    import numpy as np
    cx,cy,cz=triangles.mean(1).T
    # Membership requires both the original timber pigment and the
    # correct plank envelope. No hard-coded triangle ranges or loop IDs.
    codes=np.rint(tints[:,0,:3]*255.).astype('i')@np.array((65536,256,1))
    count=0
    for van,c,half in ((True,-25.,1.091),(False,-17.109,.925)):
        dx=cx-c
        dy=cy+60.
        body=wood&(abs(dx)<3.554)&(abs(dy)<1.258)&(cz>.966)&(cz<3.14 if van else cz<1.745)
        walls=body&(abs(abs(dy)-half)<.041)&(abs(dx)<LAND+.0001)
        if van:walls&=abs(dx)>1.057
        domains=[('side' if van else 'drop',walls,SIDING if van else LOW,dy),
                 ('end',body&(abs(abs(dx)-3.51)<.0426)&(abs(dy)<half+.041),(END,),dx)]
        if van:
            midway=np.where(dy<0,1.974,-.396)
            domains.append(('door',body&(abs(abs(dy)-1.232)<.025)&(abs(dx-midway)<1.073),DOOR,dy))
        for kind,where,colours,axis in domains:
            where=where&np.isin(codes,[int(key,16) for key in colours])
            for side in (-1,1):
                rows=np.flatnonzero(where&(side*axis>0))
                assert len(rows)>0,(kind,side,van)
                q=triangles[rows].reshape(-1,3).astype('d')
                mapping,shade=_grain(q,kind,side,van)
                uv[rows]=mapping.reshape(-1,3,2)
                ink=tints[rows,:,:3]+shade.reshape(-1,3,3)/255.
                tints[rows,:,:3]=np.clip(ink,0.,1.)
                count+=len(rows)
    return count


def fit_boards(mesh,triangles):
    """After the shared wood pass, consume the existing Tint and UV layers."""
    import numpy as np
    slots=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',slots)
    panel=[mesh.materials.find(k) for k in ('港棧・杉板與橫撐','鐵車・拉門直板')]
    assert min(panel)>=0,panel
    uv=mesh.uv_layers.active.uv
    attr=mesh.color_attributes['Tint'].data
    coords=np.empty((len(slots),3,2),'f')
    ink=np.empty((len(slots),3,4),'f')
    uv.foreach_get('vector',coords.ravel())
    attr.foreach_get('color_srgb',ink.ravel())
    dress(triangles,np.isin(slots,panel),ink,coords)
    uv.foreach_set('vector',coords.ravel())
    attr.foreach_set('color_srgb',ink.ravel())
    mesh.update()
