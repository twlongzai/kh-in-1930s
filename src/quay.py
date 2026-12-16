"""Close-range cargo, weathering and illumination for the Takao quay."""
import bpy
import freight
from math import tau
from random import Random

from bundles import cake
from loaded_freight import pile


def loose_cargo():
    g=freight.geo
    rng=Random(193007)
    pile(g)
    for x,y,count in ((-.67,-63.97,4),(.18,-64.,2),(-.87,-63.04,2)):
        for i in range(count):
            centre=(x+rng.uniform(-.023,.023),y+rng.uniform(-.022,.022),-.006+i*.145)
            cake(g,rng,centre,rng.uniform(0,tau),near=True,loaded=i<count-1)


def quay_courses():
    """Paired courses of split stone with occasional full-height headers."""
    from math import sin,cos
    g=freight.geo
    rng=Random(193008)
    # Carry each boundary across the next stones. Slight changes of level
    # are shared instead of opening cracks between two neighbouring blocks.
    def bed(x,j):
        if j==0:return -.152+.0015*sin(.86*x)
        return (-.157-.314*j+.022*sin(.86*x+1.74*j)+.012*cos(1.61*x-j))

    def block(x,end,upper,lower):
        length=end-x
        mid=.5*(x+end)
        tint=rng.choice(('716a60','756e63','837a6a','777165','70695e','80796c','6c685f'))
        depth=-65.038+rng.uniform(-.008,.007)
        l,r=x+.0045,end-.0045
        cx,cz=mid+rng.uniform(-.068,.068),(upper(mid)+lower(mid))*.5
        step=max(4,round(length/.168))
        border=[]
        for side in (-1,1):
            start,finish=(l,r) if side<0 else (r,l)
            edge=lower if side<0 else upper
            opposite=upper if side<0 else lower
            for j in range(step+1):
                u=(j+.12)/float(step+.24)
                a=start+(finish-start)*u
                border.append((a,edge(a)-side*.004,rng.uniform(.009,.024)))
            for j in range(4):
                v=(j+.193)/3.386
                z=(1-v)*edge(finish)+v*opposite(finish)
                border.append((finish,z,rng.uniform(.012,.031)))
        front,rim,back=[],[],[]
        # Pull every bevel in along the radius of its own corner.
        # Independent vertical and horizontal offsets invert adjacent
        # triangles at the narrow ends of large blocks.
        def split(u,w):
            return depth-.009+.0028*sin(5.92*u+w*.9)+.0017*cos(7.41*w+.67*mid)
        centre=(cx,split(cx,cz),cz)
        height=upper(mid)-lower(mid)
        for a,z,depth_in in border:
            dx,dz=cx-a,cz-z
            if rng.random()<.078:depth_in+=.028
            inset=min(.263,depth_in*(.694/(dx*dx+dz*dz)**.5+.612/height))
            u,w=a+dx*inset,z+dz*inset
            front.append((u,split(u,w)+rng.uniform(-.00165,.00159),w))
            rim.append((a,depth+.004+rng.uniform(.001,.009),z))
            back.append((a,-64.974,z))
        for i in range(len(front)):
            g.tri(centre,front[i-1],front[i],tint,'stone')
            g.quad(front[i-1],rim[i-1],rim[i],front[i],tint,'stone')
            g.quad(rim[i-1],back[i-1],back[i],rim[i],'5d5547','stone')
    joints=[]
    for band in range(3):
        top=lambda x:bed(x,2*band)
        bottom=lambda x:bed(x,2*band+2)
        phase=rng.uniform(0.,tau)
        cut=lambda x:bed(x,2*band+1)+.057*sin(.604*x+phase)+.012*cos(2.08*x+phase)
        x=-216.-rng.random()
        previous=joints
        joints=[]
        while x<216.:
            run=rng.uniform(4.39,8.631)
            # Avoid carrying a full-height joint into the course above.
            while min((abs(x+run-t) for t in previous),default=1.)<.161:
                run+=.219
            end=x+run
            breaks=[]
            for u,v in ((top,cut),(cut,bottom)):
                first=x
                while first<end-.02:
                    piece=rng.uniform(.622,1.511)
                    while min((abs(first+piece-t) for t in breaks),default=1.)<.114:
                        piece+=.126
                    last=first+piece if first+piece<end-.45 else end
                    block(first,last,u,v)
                    if last!=end:breaks.append(last)
                    first=last
            x=end
            joints.append(x)
            if rng.random()<.61:
                end=x+rng.uniform(.704,1.24)
                while min((abs(end-t) for t in previous),default=1.)<.161:end+=.219
                block(x,end,top,bottom)
                x=end
                joints.append(x)
    west_bank(g)


def west_bank(g):
    """Broken apron at the transition from masonry to the distant hillside."""
    from math import sin,cos
    rng=Random(193097)
    def profile(x):
        w=min(1.,max(0.,(-x-246.)/47.))
        depth=.061+.041*sin(.791*x)+w*(.487+.273*sin(x*.48)+.463*cos(x*.124))
        top=-.105+.023*sin(.453*x)+w*(.173+.084*cos(x*.32)+.113*sin(.79*x))
        return ((x,-64.637,top-.023),(x,-65.091-max(.026,depth),top),
                (x,-65.193-depth*.9,top-.491),(x,-65.209-depth*1.07,-1.019),
                (x,-65.456-depth*1.639,-1.541),(x,-65.927-depth*1.759,-2.316))
    x=-325.
    first=profile(x)
    while x< -215.95:
        q=min(-215.95,x+rng.uniform(.69,1.71))
        last=profile(q)
        for k in range(5):
            f=rng.randint(-13,9)
            if k<1:f+=11
            g.quad(first[k],first[k+1],last[k+1],last[k],
                   (101+f,98+f,86+f),'stone')
        x,first=q,last
    # Tide-worn fragments banked into the wall. Their lower rings lap
    # into the bank or run beneath the waterline.
    for _ in range(312):
        x=rng.uniform(-322.,-221.)
        k=rng.choice((3,4,4,4))
        _,y,z=profile(x)[k]
        size=rng.uniform(.16,.49)
        a=rng.uniform(.47,1.96)
        below=(x,y+.05,z-size*.67)
        colour=rng.choice(('504e44','6c695a','756b5a','655f4d','45473e','504f48'))
        phase=rng.uniform(0.,tau)
        prev=[]
        for i,(r,h) in enumerate(((.813,-1.36),(1.,.193),(.658,.624))):
            ring=[]
            for j in range(9):
                angle=phase+tau*j/9+.21*i
                m=size*r*rng.uniform(.76,1.23)
                ring.append((x+m*a*cos(angle),y+.12+m*sin(angle),
                             below[2]+size*(h+rng.uniform(-.13,.12))))
            if i:
                for j in range(9):
                    g.quad(prev[j-1],prev[j],ring[j],ring[j-1],colour,'stone')
            prev=ring
        for j in range(9):g.tri(prev[j-1],prev[j],(x+.07,y+.026,z+.373*size),colour,'stone')


def new_node(nt,kind,x,y):
    n=nt.nodes.new('ShaderNode'+kind)
    n.location=(x,y)
    return n


def fibre(mat, name, scale, stops, strength, depth, frequency, vector='Object'):
    # Object coordinates lock the grain to the moving crate. For the quay use
    # the existing PBR detail plus multi-metre damp and dirt discolouration.
    m=mat.copy()
    m.name=name
    nt=m.node_tree
    link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    base=bs.inputs['Base Color'].links[0].from_socket
    tex=new_node(nt,'TexCoord',-1500,-1650)
    warp=new_node(nt,'VectorMath',-1280,-1650)
    warp.operation='MULTIPLY'
    warp.inputs[1].default_value=scale
    link(tex.outputs[vector],warp.inputs[0])
    noise=new_node(nt,'TexNoise',-1010,-1650)
    link(warp.outputs[0],noise.inputs[0])
    noise.inputs['Scale'].default_value=frequency
    noise.inputs['Roughness'].default_value=.62
    noise.inputs['Detail'].default_value=6.
    ramp=new_node(nt,'ValToRGB',-770,-1650)
    cr=ramp.color_ramp
    for idx,(p,c) in enumerate(stops):
        elem=cr.elements[idx] if idx<2 else cr.elements.new(p)
        elem.position=p
        elem.color=(*c,1)
    link(noise.outputs['Fac'],ramp.inputs[0])
    mul=new_node(nt,'VectorMath',-390,-1650)
    mul.operation='MULTIPLY'
    link(base,mul.inputs[0])
    link(ramp.outputs[0],mul.inputs[1])
    link(mul.outputs[0],bs.inputs['Base Color'])
    bump=new_node(nt,'Bump',-120,-1850)
    bump.inputs['Distance'].default_value=depth
    bump.inputs['Strength'].default_value=strength
    if bs.inputs['Normal'].is_linked:
        link(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    link(noise.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return m


def compressed_fibre():
    """A pressed cake carries the binding alone, with no plank joins.

    The coarse pith and lighter flecks follow the cargo in object space.
    Avoid seams across a stack where consecutive cakes lie at an angle.
    """
    mat=bpy.data.materials.new('豆餅・纖維')
    mat.use_nodes=True
    nt=mat.node_tree
    link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.235
    tint=new_node(nt,'VertexColor',-1390,672)
    tint.layer_name='Tint'
    xyz=new_node(nt,'TexCoord',-1910,124).outputs['Object']
    def pulp(scales,hz,y):
        scale=new_node(nt,'VectorMath',-1720,y)
        scale.operation='MULTIPLY'
        scale.inputs[1].default_value=scales
        link(xyz,scale.inputs[0])
        noise=new_node(nt,'TexNoise',-1490,y)
        link(scale.outputs[0],noise.inputs[0])
        noise.inputs['Scale'].default_value=hz
        noise.inputs['Detail'].default_value=4.9
        noise.inputs['Distortion'].default_value=.457
        noise.inputs['Roughness'].default_value=.637
        return noise.outputs[0]
    def pigment(rgb,signal,low,high,x,y):
        ramp=new_node(nt,'ValToRGB',x,y)
        cr=ramp.color_ramp
        for element,(point,colour) in zip(cr.elements,(low,high)):
            element.position=point
            element.color=(*colour,1.)
        link(signal,ramp.inputs[0])
        mul=new_node(nt,'VectorMath',x+246,y+178)
        mul.operation='MULTIPLY'
        link(rgb,mul.inputs[0])
        link(ramp.outputs[0],mul.inputs[1])
        return mul.outputs[0]
    body=pulp((1.,1.36,1.55),46.,197)
    chaff=pulp((.717,1.417,.91),251.,-351)
    clay=pigment(tint.outputs[0],body,(.296,(.308,.221,.181)),(.726,(1.214,1.155,1.051)),-1187,417)
    base=pigment(clay,chaff,(.356,(.612,.566,.523)),(.659,(1.319,1.385,1.442)),-778,316)
    link(base,bs.inputs['Base Color'])
    rough=new_node(nt,'MapRange',-646,-592)
    link(chaff,rough.inputs[0])
    for sock,v in zip(list(rough.inputs)[1:],(.247,.772,.563,.894)):sock.default_value=v
    link(rough.outputs[0],bs.inputs['Roughness'])
    for i,(signal,depth,strength) in enumerate(((body,.0042,.536),(chaff,.0013,.511))):
        bump=new_node(nt,'Bump',-907+i*466,-45)
        bump.inputs['Distance'].default_value=depth
        bump.inputs['Strength'].default_value=strength
        if i:link(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
        link(signal,bump.inputs['Height'])
        link(bump.outputs[0],bs.inputs['Normal'])
    return mat


def timber(name,grain_scale,swash=False,metric_uv=False,damp_range=(-1.62,-1.37,.42,1.)):
    """Wood grain follows the board. No photograph of a second board layout."""
    mat=bpy.data.materials['03  Wood'].copy()
    mat.name=name
    nt=mat.node_tree
    link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    tint=new_node(nt,'VertexColor',-2220,-1410)
    tint.layer_name='Tint'
    xyz=new_node(nt,'TexCoord',-2310,-2090).outputs['UV' if metric_uv else 'Object']
    def noise(scale,y,detail,distortion):
        n=new_node(nt,'VectorMath',-1970,y)
        n.operation='MULTIPLY'
        link(xyz,n.inputs[0])
        n.inputs[1].default_value=scale
        perlin=new_node(nt,'TexNoise',-1730,y)
        link(n.outputs[0],perlin.inputs[0])
        perlin.inputs['Scale'].default_value=1.
        perlin.inputs['Detail'].default_value=detail
        perlin.inputs['Distortion'].default_value=distortion
        perlin.inputs['Roughness'].default_value=.563
        return perlin.outputs[0]
    finish=noise(grain_scale,-1710,4.5,.97)
    wear=noise((.91,1.43,2.9),-2210,6.1,.34)
    def scale(rgb,signal,start,end,y):
        remap=new_node(nt,'MapRange',-1340,y)
        remap.interpolation_type='SMOOTHSTEP'
        remap.clamp=True
        link(signal,remap.inputs[0])
        for sock,v in zip(list(remap.inputs)[1:],(.266,.697,start,end)):
            sock.default_value=v
        shaded=new_node(nt,'VectorMath',-1000,y)
        shaded.operation='SCALE'
        link(rgb,shaded.inputs[0])
        link(remap.outputs[0],shaded.inputs['Scale'])
        return shaded.outputs[0]
    pigment=scale(tint.outputs[0],finish,.527,1.228,-1560)
    pigment=scale(pigment,wear,.487,1.178,-2160)
    if swash:
        sep=new_node(nt,'SeparateXYZ',-1190,-2819)
        link(new_node(nt,'NewGeometry',-1440,-2800).outputs['Position'],sep.inputs[0])
        dry=new_node(nt,'MapRange',-971,-2766)
        dry.interpolation_type='SMOOTHSTEP'
        dry.clamp=True
        link(sep.outputs['Z'],dry.inputs[0])
        for sock,v in zip(list(dry.inputs)[1:],damp_range):
            sock.default_value=v
        damp=new_node(nt,'VectorMath',-523,-2140)
        damp.operation='SCALE'
        link(pigment,damp.inputs[0])
        link(dry.outputs[0],damp.inputs['Scale'])
        pigment=damp.outputs[0]
    link(pigment,bs.inputs['Base Color'])
    bump=new_node(nt,'Bump',-330,-1775)
    link(finish,bump.inputs['Height'])
    bump.inputs['Strength'].default_value=.45
    bump.inputs['Distance'].default_value=.008
    link(bump.outputs[0],bs.inputs['Normal'])
    rough=new_node(nt,'MapRange',-274,-2520)
    for sock,v in zip(list(rough.inputs)[1:],(.231,.731,.495,.839)):
        sock.default_value=v
    link(wear,rough.inputs[0])
    roughness=rough.outputs[0]
    if swash:
        wet=new_node(nt,'Math',-39,-2238)
        wet.operation='MULTIPLY'
        link(roughness,wet.inputs[0])
        link(dry.outputs[0],wet.inputs[1])
        roughness=wet.outputs[0]
    link(roughness,bs.inputs['Roughness'])
    return mat


def post_timber():
    """Continue eccentric growth rings from the sawn face down each pile.

    The skin uses the grain of a whole log. No plank joins, and the UV
    at the centre of the crown is the same on all eleven triangles.
    """
    mat=timber('護舷・整根木材',(47.,51.,4.21),True)
    nt=mat.node_tree
    link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    coord=new_node(nt,'TexCoord',-2190,-3370)
    # A wandering core and uneven earlywood avoid ruler-straight stripes.
    warp=new_node(nt,'VectorMath',-1880,-3690)
    warp.operation='MULTIPLY'
    warp.inputs[1].default_value=(6.6,7.2,1.24)
    link(coord.outputs['Object'],warp.inputs[0])
    sweep=new_node(nt,'TexNoise',-1620,-3690)
    sweep.inputs['Scale'].default_value=1.
    sweep.inputs['Detail'].default_value=3.24
    sweep.inputs['Roughness'].default_value=.567
    link(warp.outputs[0],sweep.inputs[0])
    shift=new_node(nt,'VectorMath',-1410,-3690)
    shift.operation='MULTIPLY_ADD'
    shift.inputs[1].default_value=(.039,.033,0.)
    shift.inputs[2].default_value=(-.0195,-.0165,0.)
    link(sweep.outputs['Color'],shift.inputs[0])
    xy=new_node(nt,'VectorMath',-1180,-3320)
    xy.operation='ADD'
    link(coord.outputs['UV'],xy.inputs[0])
    link(shift.outputs[0],xy.inputs[1])
    ring=new_node(nt,'TexWave',-940,-3310)
    ring.wave_type='RINGS'
    ring.rings_direction='Z'
    ring.wave_profile='TRI'
    ring.inputs['Scale'].default_value=119.
    ring.inputs['Distortion'].default_value=1.75
    ring.inputs['Detail'].default_value=3.5
    ring.inputs['Detail Scale'].default_value=.141
    link(xy.outputs[0],ring.inputs[0])
    ramp=new_node(nt,'ValToRGB',-695,-3300)
    cr=ramp.color_ramp
    cr.interpolation='EASE'
    for i,(p,c) in enumerate(((.06,(.74,.67,.59)),(.59,(1.,1.,.985)),(.91,(1.087,1.103,1.117)))):
        elem=cr.elements[i] if i<2 else cr.elements.new(p)
        elem.position=p
        elem.color=(*c,1.)
    link(ring.outputs[0],ramp.inputs[0])
    shade=new_node(nt,'VectorMath',-334,-3300)
    shade.operation='MULTIPLY'
    link(bs.inputs['Base Color'].links[0].from_socket,shade.inputs[0])
    link(ramp.outputs[0],shade.inputs[1])
    link(shade.outputs[0],bs.inputs['Base Color'])
    bump=new_node(nt,'Bump',-364,-3640)
    bump.inputs['Distance'].default_value=.00121
    bump.inputs['Strength'].default_value=.31
    link(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    link(ring.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return mat


def post_coordinates(mesh,indices,tri,wood,finish):
    """Give each length of timber a single section through the log."""
    import numpy as np
    from random import Random
    x,y,z=tri.transpose(2,0,1)
    panel=(abs(x%5.-.83)<.415)&(y<-65.02)&(y>-65.237)&(z<.08)&(z>-1.96)
    mask=(indices==wood)&panel.all(1)
    p=tri[mask]
    # The five pilings sit between x + .50 and x + 1.2 in a 5 m bay.
    assert len(p)==550,('rubbing post coverage',len(p))
    bay=np.floor(p[:,0,0]/5.).astype(int)
    uv=np.empty((len(mesh.loops),2),'f')
    layer=mesh.uv_layers.active.uv
    layer.foreach_get('vector',uv.ravel())
    lift=p[:,:,:2].copy()
    for i in np.unique(bay):
        pick=bay==i
        rng=Random(int(1937*i+733))
        x=lift[pick,:,0]
        cx=(x.min()+x.max())*.5+rng.uniform(-.078,.078)
        cy=-65.139+rng.uniform(-.067,.056)
        # Cross-cut faces and vertical sides share one heart and growth rate.
        lift[pick]=(lift[pick]-(cx,cy))*(rng.uniform(.91,1.26),rng.uniform(.919,1.307))
    uv.reshape(-1,3,2)[mask]=lift
    layer.foreach_set('vector',uv.ravel())
    indices[mask]=len(mesh.materials)
    mesh.materials.append(finish)


def old_glass(mat):
    """Pane-by-pane reflection blur from the dust film, age and tilt."""
    nt=mat.node_tree
    link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Coat Weight'].default_value=.174
    bs.inputs['Transmission Weight'].default_value=.179
    tint=new_node(nt,'VertexColor',-1297,-2292)
    tint.layer_name='Tint'
    gray=new_node(nt,'RGBToBW',-1066,-2288)
    link(tint.outputs[0],gray.inputs[0])
    for name,lo,hi,y in (('Coat Roughness',.053,.221,-2159),
                         ('Roughness',.077,.319,-2517),
                         ('Specular IOR Level',.47,.226,-2861)):
        ramp=new_node(nt,'MapRange',-641,y)
        ramp.interpolation_type='SMOOTHSTEP'
        ramp.clamp=True
        link(gray.outputs[0],ramp.inputs[0])
        for socket,v in zip(list(ramp.inputs)[1:],(.029,.128,lo,hi)):
            socket.default_value=v
        link(ramp.outputs[0],bs.inputs[name])
    return mat


def break_tiles(mat,amount=.74):
    """Slow domain drift carries all three packed texture maps together."""
    nt=mat.node_tree
    maps=[n for n in nt.nodes if n.type=='TEX_IMAGE' and not n.inputs['Vector'].is_linked]
    if not maps:return
    tex=new_node(nt,'TexCoord',-2760,168)
    vector=tex.outputs['UV']
    for k,(freq,scale) in enumerate(((.191,amount),(.763,.131*amount))):
        y=153-k*419
        noise=new_node(nt,'TexNoise',-2540,y)
        nt.links.new(tex.outputs['Object'],noise.inputs[0])
        noise.inputs['Scale'].default_value=freq
        noise.inputs['Roughness'].default_value=.479
        noise.inputs['Detail'].default_value=2.1
        step=new_node(nt,'VectorMath',-2310,y)
        step.operation='SCALE'
        nt.links.new(noise.outputs['Color'],step.inputs[0])
        step.inputs['Scale'].default_value=scale
        add=new_node(nt,'VectorMath',-2011+k*201,y)
        add.operation='ADD'
        nt.links.new(vector,add.inputs[0])
        nt.links.new(step.outputs[0],add.inputs[1])
        vector=add.outputs[0]
    for image in maps:
        nt.links.new(vector,image.inputs['Vector'])


def compacted_soil():
    """Local ruts, windblown grit and dark ballast along the two rail feet.

    Wheel centres in the parked carts are 1.054 m apart. Each pair of
    tracks shares one drift curve so they cannot spread independently.
    Wear fades across the apron and breaks up at the entrances.
    """
    mat=fibre(bpy.data.materials['12  Dirt'],'岸壁・潮土',(.783,1.33,.926),
              ((.297,(.381,.375,.373)),(.718,(1.02,1.019,1.014)),
               (.488,(.723,.718,.717))),.168,.008,.614)
    break_tiles(mat,1.14)
    nt=mat.node_tree
    link=nt.links.new
    shader=nt.nodes.get('Principled BSDF')
    colour=shader.inputs['Base Color'].links[0].from_socket
    rough=shader.inputs['Roughness'].links[0].from_socket
    normal=shader.inputs['Normal'].links[0].from_socket
    pos=new_node(nt,'NewGeometry',-5320,-3030).outputs['Position']
    axes=new_node(nt,'SeparateXYZ',-5110,-3030)
    link(pos,axes.inputs[0])
    x,y=axes.outputs[:2]
    index=0
    def assign(socket,value):
        if isinstance(value,(int,float)):socket.default_value=value
        else:link(value,socket)
    def calc(op,a,b=0.,c=0.):
        nonlocal index
        n=new_node(nt,'Math',-4630+186*(index%19),-2970-231*(index//19))
        index+=1
        n.operation=op
        for socket,value in zip(list(n.inputs)[:3],(a,b,c)):
            assign(socket,value)
        return n.outputs[0]
    def width(a,b):
        return calc('ABSOLUTE',calc('SUBTRACT',a,b))
    def falloff(a,r):
        f=calc('MULTIPLY_ADD',a,-1./r,1.)
        f.node.use_clamp=True
        return f
    def noise(hz,detail,v,one=False):
        n=new_node(nt,'TexNoise',-4910,v)
        if one:
            n.noise_dimensions='1D'
            link(x,n.inputs['W'])
        else:
            link(pos,n.inputs['Vector'])
        n.inputs['Scale'].default_value=hz
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.499
        return n.outputs[0]
    drift=noise(.149,2.26,-2870,True)
    bend=noise(.668,2.021,-3240,True)
    wear=noise(.332,4.72,-3640)
    grit=noise(12.46,2.17,-4060)
    # Lighter and darker loads on two passageways beside the track.
    inland=calc('MULTIPLY_ADD',drift,.673,-58.434)
    inland=calc('MULTIPLY_ADD',bend,.124,inland)
    shore=calc('MULTIPLY_ADD',bend,-.079,-61.971)
    shore=calc('MULTIPLY_ADD',drift,.56,shore)
    near=calc('MINIMUM',width(y,inland),width(y,shore))
    error=calc('MULTIPLY_ADD',grit,.041,-.0205)
    channel=width(calc('ADD',near,error),.527)
    grooves=falloff(channel,.079)
    tracks=falloff(channel,.234)
    traces=calc('MULTIPLY_ADD',grooves,.327,calc('MULTIPLY',tracks,.183))
    loosen=calc('MULTIPLY_ADD',wear,2.722,-.86)
    loosen.node.use_clamp=True
    abrasion=calc('MULTIPLY',traces,loosen)
    # Fines collect under the flanges and wash out between sleepers.
    rim=width(width(y,-60.),.5335)
    ballast=falloff(rim,.429)
    bank=falloff(rim,.127)
    dirt=calc('MULTIPLY_ADD',ballast,.196,calc('MULTIPLY',bank,.278))
    settled=calc('MULTIPLY',dirt,calc('MULTIPLY_ADD',grit,.903,.327))
    mark=calc('ADD',settled,abrasion)
    mul=new_node(nt,'VectorMath',-721,-3183)
    mul.operation='SCALE'
    link(colour,mul.inputs[0])
    link(calc('SUBTRACT',1.,mark),mul.inputs['Scale'])
    link(mul.outputs[0],shader.inputs['Base Color'])
    link(calc('MULTIPLY_ADD',abrasion,-.33,rough),shader.inputs['Roughness'])
    rut=new_node(nt,'Bump',-369,-3255)
    rut.invert=True
    rut.inputs['Strength'].default_value=.392
    rut.inputs['Distance'].default_value=.021
    link(mark,rut.inputs['Height'])
    link(normal,rut.inputs['Normal'])
    link(rut.outputs[0],shader.inputs['Normal'])
    return mat


def facade_tag(mat):
    # Blender adds a numeric suffix to the material copied by facades.
    return mat.name.removeprefix('港街・').partition('.')[0]


def board_grain(o,finish):
    """Metric grain along the actual timber, including diagonal battens."""
    import numpy as np
    mesh=o.data
    idx=next((i for i,mat in enumerate(mesh.materials) if facade_tag(mat)=='03  Wood'),-1)
    if idx<0:return
    mats=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',mats)
    keep=mats==idx
    if not keep.any():return
    coords=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',coords.ravel())
    ids=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',ids)
    pts=coords[ids.reshape(-1,3)[keep]].astype('d')
    # Both triangles of an oblong have the same middle-length edge,
    # up to its sign. Their longest edge is the shared diagonal.
    sides=np.roll(pts,1,axis=1)-pts
    ranks=np.argsort(np.sum(sides*sides,axis=2),axis=1)
    along=sides[np.arange(len(pts)),ranks[:,1]]
    dominant=along[np.arange(len(pts)),np.argmax(abs(along),axis=1)]
    along[dominant<0]*=-1.
    normal=np.cross(sides[:,0],sides[:,1])
    # The stave segments on a barrel flare out and in again. Their
    # short horizontal arcs can exceed one vertical segment in length.
    # Continue the fibre across the hoops instead of making a chequer.
    heights=np.ptp(pts[:,:,2],axis=1)
    wall=np.abs(normal[:,2])<.341*np.linalg.norm(normal,axis=1)
    short=np.max(np.linalg.norm(sides,axis=2),axis=1)<.246
    staves=wall&short&(heights>.088)&(heights<.131)
    along[staves]=(0.,0.,1.)
    across=np.cross(normal,along)
    uv=np.empty((len(ids),2),'f')
    layer=mesh.uv_layers.active
    layer.uv.foreach_get('vector',uv.ravel())
    for k,unit in enumerate((along,across)):
        unit=unit/np.maximum(1e-15,np.linalg.norm(unit,axis=1))[:,None]
        mapped=np.einsum('ijk,ik->ij',pts,unit)
        if o.get('source_name','').startswith(('荷車','棧橋荷車')):
            # Independent cuts for the three planks on either side of
            # the cart, constant across each triangulation diagonal.
            high=pts[:,:,2].max(axis=1)
            low=pts[:,:,2].min(axis=1)
            row=np.rint((.5*(high+low)+o.location.z-.593)/.082)
            course=(heights>.065)&(heights<.084)&(abs(unit[:,2])<.07 if k==0 else True)
            phase=(.384 if k==0 else .057)*np.sin(3.722*row+o.location.x*.413)
            mapped+=np.where(course,phase,0.)[:,None]
        uv.reshape(-1,3,2)[keep,:,k]=mapped
    layer.uv.foreach_set('vector',uv.ravel())
    mesh.materials[idx]=finish


def coping_grain(apron,face):
    """Wrap each cap across one uninterrupted part of the concrete map.

    Baked mould lines would otherwise bend through several stones.
    The true joints are the 12 mm gaps between the 2 m slabs.
    """
    from math import sin,cos
    mesh=apron.data
    coords=mesh.uv_layers.active.uv
    for loop in face.loop_indices:
        vertex=mesh.vertices[mesh.loops[loop].vertex_index]
        x,y,z=apron.matrix_world@vertex.co
        u=.285+.201*(2.-abs(x%4.-2.))+.019*sin(.62*x)
        v=.458+.215*(y+65.075+z)+.013*cos(.79*x)
        coords[loop].vector=(u,v)


def granite(base):
    """Rough broken stone, mica and wet algae under the coping."""
    mat=base.copy()
    mat.name='岸壁・割石與潮線'
    nt=mat.node_tree
    link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    colour=new_node(nt,'VertexColor',-2820,-1694)
    colour.layer_name='Tint'
    xyz=new_node(nt,'NewGeometry',-2940,-2230).outputs['Position']
    def grain(scale,y):
        noise=new_node(nt,'TexNoise',-2663,y)
        link(xyz,noise.inputs[0])
        noise.inputs['Scale'].default_value=scale
        noise.inputs['Detail'].default_value=5.6
        noise.inputs['Roughness'].default_value=.643
        return noise.outputs[0]
    coarse=grain(1.839,-1838)
    mica=grain(20.75,-2340)
    tide=grain(1.472,-2814)
    separate=new_node(nt,'SeparateXYZ',-2663,-3222)
    link(xyz,separate.inputs[0])
    damp=new_node(nt,'Math',-2318,-2824)
    damp.operation='MULTIPLY_ADD'
    link(tide,damp.inputs[0])
    damp.inputs[1].default_value=.731
    link(separate.outputs['Z'],damp.inputs[2])
    def modulate(pigment,pattern,stops,y):
        tint=new_node(nt,'ValToRGB',-2075,y)
        tint.color_ramp.interpolation='EASE'
        for i,(p,c) in enumerate(stops):
            e=tint.color_ramp.elements[i] if i<2 else tint.color_ramp.elements.new(p)
            e.position=p
            e.color=(*c,1.)
        link(pattern,tint.inputs[0])
        mul=new_node(nt,'VectorMath',-1723,y)
        mul.operation='MULTIPLY'
        link(pigment,mul.inputs[0])
        link(tint.outputs[0],mul.inputs[1])
        return mul.outputs[0]
    paint=modulate(colour.outputs[0],coarse,((.274,(.432,.398,.368)),(.709,(1.31,1.22,1.145))),-1792)
    paint=modulate(paint,mica,((.29,(.692,.673,.627)),(.707,(1.276,1.25,1.208))),-2187)
    # Ramps are in [0,1]. Use world height shifted to put the
    # submerged band just below the lowest part of the animated swell.
    height=new_node(nt,'Math',-2293,-3121)
    height.operation='ADD'
    link(damp.outputs[0],height.inputs[0])
    height.inputs[1].default_value=1.342
    paint=modulate(paint,height.outputs[0],((0.,(.113,.158,.137)),(.446,(.923,.951,.946)),
                                        (.216,(.264,.324,.208)),(.318,(.484,.519,.397))),-2684)
    link(paint,bs.inputs['Base Color'])
    last=None
    for i,(pattern,distance) in enumerate(((coarse,.065),(mica,.012))):
        bump=new_node(nt,'Bump',-1421+272*i,-2068)
        bump.inputs['Distance'].default_value=distance
        bump.inputs['Strength'].default_value=.591
        link(pattern,bump.inputs['Height'])
        if last:link(last,bump.inputs['Normal'])
        last=bump.outputs[0]
    link(last,bs.inputs['Normal'])
    shine=new_node(nt,'MapRange',-1143,-2940)
    link(height.outputs[0],shine.inputs[0])
    for sock,value in zip(list(shine.inputs)[1:],(.061,.358,.241,.877)):
        sock.default_value=value
    link(shine.outputs[0],bs.inputs['Roughness'])
    return mat


def hemp_material():
    """Twisted coordinates on the rope, including the turns and splices."""
    mat=bpy.data.materials['18  Straw'].copy()
    mat.name='貨輪・繫船索'
    nt=mat.node_tree
    link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    tex=new_node(nt,'TexCoord',-2400,-1360)
    sep=new_node(nt,'SeparateXYZ',-2180,-1360)
    link(tex.outputs['UV'],sep.inputs[0])
    circ=new_node(nt,'CombineXYZ',-1750,-1330)
    link(sep.outputs[0],circ.inputs[0])
    for i,op in enumerate(('COSINE','SINE')):
        n=new_node(nt,'Math',-1960,-1420-220*i)
        n.operation=op
        link(sep.outputs[1],n.inputs[0])
        link(n.outputs[0],circ.inputs[i+1])
    def grain(scale,y):
        stretch=new_node(nt,'VectorMath',-1520,y)
        stretch.operation='MULTIPLY'
        stretch.inputs[1].default_value=scale
        link(circ.outputs[0],stretch.inputs[0])
        weave=new_node(nt,'TexNoise',-1300,y)
        weave.inputs['Scale'].default_value=1.
        weave.inputs['Roughness'].default_value=.557
        weave.inputs['Detail'].default_value=3.7
        weave.inputs['Distortion'].default_value=.23
        link(stretch.outputs[0],weave.inputs[0])
        return weave.outputs[0]
    along=grain((26.,29.,29.),-1250)
    weather=grain((2.4,1.19,1.19),-1970)
    tint=new_node(nt,'VertexColor',-914,-1000)
    tint.layer_name='Tint'
    rgb=tint.outputs[0]
    for i,(signal,lo,hi) in enumerate(((along,.473,1.278),(weather,.492,1.142))):
        m=new_node(nt,'MapRange',-958,-1250-i*444)
        m.interpolation_type='SMOOTHSTEP'
        for pin,value in zip(list(m.inputs)[1:],(.292,.701,lo,hi)):
            pin.default_value=value
        link(signal,m.inputs[0])
        scale=new_node(nt,'VectorMath',-713+238*i,-1250-i*334)
        scale.operation='SCALE'
        link(rgb,scale.inputs[0])
        link(m.outputs[0],scale.inputs['Scale'])
        rgb=scale.outputs[0]
    link(rgb,bs.inputs['Base Color'])
    bump=new_node(nt,'Bump',-604,-1880)
    link(along,bump.inputs['Height'])
    bump.inputs['Strength'].default_value=.429
    bump.inputs['Distance'].default_value=.0027
    link(bump.outputs[0],bs.inputs['Normal'])
    rough=new_node(nt,'MapRange',-190,-1960)
    link(weather,rough.inputs[0])
    for pin,value in zip(list(rough.inputs)[1:],(.251,.723,.477,.871)):
        pin.default_value=value
    link(rough.outputs[0],bs.inputs['Roughness'])
    bs.inputs['Sheen Weight'].default_value=.071
    return mat


def unwrap_hawsers(obj,hemp):
    """Unroll the ring sequence in metres along the rope and radians around it."""
    import numpy as np
    from hawser import FIBRES,FACETS
    mesh=obj.data
    idx=mesh.materials.find('18  Straw')
    assert idx>=0
    mat=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',mat)
    tint=np.empty((len(mesh.loops),4),'f')
    mesh.color_attributes['Tint'].data.foreach_get('color_srgb',tint.ravel())
    pigment=np.rint(255*tint[::3,:3]).astype('i')@np.array([65536,256,1])
    tags=[int(c,16) for dyes in FIBRES for c in dyes]
    rope=(mat==idx)&np.isin(pigment,tags)
    spans=np.flatnonzero(np.diff(np.r_[False,rope,False])).reshape(-1,2)
    vertices=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',vertices.ravel())
    loops=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',loops)
    layout=mesh.uv_layers.active.uv
    uv=np.empty((len(mesh.loops),2),'f')
    layout.foreach_get('vector',uv.ravel())
    done=0
    for a,b in spans:
        if b-a<4000:continue
        # A fan closes the shore splice. Springs have a second fan,
        # breast lines a separate fibrous section at their loose end.
        fans=(b-a)%(2*FACETS)
        assert fans in (FACETS-2,2*(FACETS-2)),(a,b)
        stop=b-fans
        ids=loops[3*a:3*stop].reshape(-1,FACETS,6)
        start=vertices[ids[:,:,1]].mean(axis=1)
        end=vertices[ids[:,:,2]].mean(axis=1)
        delta=np.linalg.norm(end-start,axis=1)
        station=np.r_[0.,np.cumsum(delta)]
        panel=uv[3*a:3*stop].reshape(-1,FACETS,6,2)
        panel[:,:,:,0]=station[np.arange(len(delta))[:,None,None]+np.array([0,0,1,0,1,1])]
        panel[:,:,:,1]=(np.arange(FACETS)[None,:,None]+np.array([0,1,1,0,1,0]))*(tau/FACETS)
        uv[3*stop:3*b]=0.
        mat[a:b]=len(mesh.materials)
        done+=1
    assert done==6,(obj.name,done)
    mesh.materials.append(hemp)
    mesh.polygons.foreach_set('material_index',mat)
    layout.foreach_set('vector',uv.ravel())
    mesh.update()


def sheets():
    """Wet lower timber, rain on sheet metal and dusty window glass.

    The town pass has already given the transit sheds and the factory
    their larger rain tracks. Keep those on the exposed roof and panes.
    """
    mats={facade_tag(m):m for m in bpy.data.materials if m.name.startswith('港街・')}
    doors=timber('港棧・門扇與屋架',(3.48,89.,1.),True,True,(.04,.89,.544,1.))
    zinc=fibre(mats['06  Metal'],'上屋・鋅板潮痕',(1.02,.499,.457),
               ((.287,(.579,.557,.502)),(.694,(1.092,1.067,1.015)),
                (.415,(.827,.783,.743))),.222,.009,1.37)
    break_tiles(zinc,.31)
    glass=fibre(mats['07  Glass'],'上屋・窗面煤塵',(.65,1.12,.586),
                ((.31,(.599,.625,.65)),(.69,(1.096,1.046,1.068))),.184,.008,4.71)
    old_glass(glass)
    return doors,zinc,glass


def portal_paint():
    """Keep old grease on moving parts and fasteners, not on the paint."""
    base=bpy.data.materials['06  Metal']
    truss=fibre(base,'岸吊・鐵架舊漆',(1.29,1.822,.671),
                ((.269,(.432,.359,.312)),(.697,(1.108,1.067,.99)),
                 (.423,(.826,.783,.74))),.193,.0031,3.86)
    paint=fibre(base,'岸吊・機房面漆',(1.997,1.883,.577),
                ((.291,(.689,.628,.537)),(.702,(1.145,1.126,1.076))),.16,.002,1.75)
    for mat,contrast,shiny,metal,patina in ((truss,.341,.308,.294,.164),(paint,.167,.153,.175,.13)):
        for node in mat.node_tree.nodes:
            if node.label=='Normalised fibre / grain':
                node.inputs[1].default_value=contrast/.3039
                node.inputs[2].default_value=1.-contrast
            if node.label=='Reflective range':
                node.inputs[1].default_value=.389
                node.inputs[2].default_value=.238
            if node.type=='NORMAL_MAP':node.inputs[0].default_value=shiny
            if node.type=='BSDF_PRINCIPLED':
                node.inputs['Metallic'].default_value=metal
                node.inputs['Specular IOR Level'].default_value=.342
        break_tiles(mat,patina)
    return truss,paint


def cabin_panes(monitor=False):
    """Old drawn glass on the crane cab and pitched shed monitors."""
    name='上屋・斜天窗' if monitor else '岸吊・駕駛窗'
    glass=fibre(bpy.data.materials['07  Glass'],name,(.923,1.002,.499),
                ((.26,(.713,.743,.759)),(.722,(1.046,1.067,1.116))),.263,.014,2.713)
    nt=glass.node_tree
    bs=nt.nodes.get('Principled BSDF')
    base=bs.inputs['Base Color'].links[0].from_socket
    # Do not tint a transmitted ray as heavily as opaque paint. It must
    # pass through a second window before it reaches open daylight.
    tint=new_node(nt,'VectorMath',-116,-1245)
    tint.operation='ADD'
    nt.links.new(base,tint.inputs[0])
    tint.inputs[1].default_value=(.129,.144,.153) if monitor else (.314,.353,.373)
    nt.links.new(tint.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Coat Weight'].default_value=.647
    bs.inputs['Transmission Weight'].default_value=.807 if monitor else .959
    bs.inputs['Roughness'].default_value=.072 if monitor else .043
    bs.inputs['Coat Roughness'].default_value=.094 if monitor else .053
    bs.inputs['Specular IOR Level'].default_value=.728
    nt.links.new(bs.inputs['Normal'].links[0].from_socket,bs.inputs['Coat Normal'])
    return glass


def portal_coatings(mesh,indices,tri,x,steel,zinc,glass,truss,paint):
    """Split the four portals from cargo, ballast and quay fittings."""
    import numpy as np
    metal=indices==mesh.materials.find('06  Metal')
    # Both triangles of any box face share the same bounding midpoint.
    # Classify them together to avoid a diagonal seam down broad plates.
    low,high=tri.min(axis=1),tri.max(axis=1)
    middle=(high+low)*.5
    dx=abs(middle[:,0]-x)
    z=middle[:,2]
    span=(high-low).max(axis=1)
    inside=metal&(dx<2.10)&(z>.419)
    housing=(dx<1.174)&(z>11.664)
    head=housing&(z>13.59)
    small=span<.099
    plate=(z>9.76)&(z<11.58)&(dx>1.29)&(dx<1.337)&(high[:,2]-low[:,2]>.158)
    greased=(dx<1.096)&(z<11.114)&(span<1.824)
    bolts=(small|plate)&~housing
    for where,mat in ((head,zinc),(housing&~head,paint),
                      ((greased|bolts|((z<.68)&~housing)),steel)):
        pick=inside&where
        assert pick.any(),(x,mat.name)
        indices[pick]=len(mesh.materials)
        mesh.materials.append(mat)
        inside&=~where
    indices[inside]=len(mesh.materials)
    mesh.materials.append(truss)
    idx=mesh.materials.find('07  Glass')
    assert idx>=0
    mesh.materials[idx]=glass


def van_grain(obj,indices,tri,wood):
    """Warp the vertical wood grain modestly without sharing the horizontal grain."""
    import numpy as np
    mesh=obj.data
    x,y,z=tri.mean(1).T
    panels=(indices==wood)&(abs(abs(y+60.)-1.232)<.027)&(abs(x+24.32)<2.388)&(z>.96)&(z<3.12)
    assert panels.sum()>=276,('door boards',panels.sum())
    # Use a distinct part of the pattern on each vertical plank.
    coords=np.empty((len(mesh.loops),2),'f')
    uv=mesh.uv_layers.active
    uv.uv.foreach_get('vector',coords.ravel())
    pos=coords.reshape(-1,3,2)
    left=np.where(y<-60.,-25.+1.974,-25.-.396)
    plank=np.floor((x-left)/.179+6.)
    pos[panels,:,0]=tri[panels,:,2]+plank[panels,None]*1.075
    pos[panels,:,1]=tri[panels,:,0]-.25*plank[panels,None]
    uv.uv.foreach_set('vector',coords.ravel())
    # Let the mapped knots turn the fibres. Long clear runs should
    # stay much straighter than the curls around those knots.
    wood=timber('鐵車・拉門直板',(3.91,82.4,1.),True,True,(1.071,1.736,.767,1.012))
    nt=wood.node_tree
    link=nt.links.new
    uv=next(n for n in nt.nodes if n.type=='TEX_COORD' and n.outputs['UV'].is_linked).outputs['UV']
    destinations=[q.to_socket for q in uv.links]
    scale=new_node(nt,'VectorMath',-2790,-2535)
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(1.97,6.1,1.)
    link(uv,scale.inputs[0])
    flow=new_node(nt,'TexNoise',-2510,-2452)
    flow.inputs['Scale'].default_value=1.
    flow.inputs['Detail'].default_value=3.61
    flow.inputs['Roughness'].default_value=.504
    link(scale.outputs[0],flow.inputs[0])
    warped=new_node(nt,'VectorMath',-2220,-2370)
    warped.operation='MULTIPLY_ADD'
    warped.inputs[1].default_value=(.061,.028,0.)
    link(flow.outputs['Color'],warped.inputs[0])
    link(uv,warped.inputs[2])
    for sock in destinations:link(warped.outputs[0],sock)
    for n in nt.nodes:
        if n.type=='BUMP':
            n.inputs['Strength'].default_value=.246
            n.inputs['Distance'].default_value=.0057
    indices[panels]=len(mesh.materials)
    mesh.materials.append(wood)


def wagon_wear(mesh,tri,slots):
    """Corner tints on the two waiting wagons, after the board grain pass."""
    import numpy as np
    from wagon_body import HINGES,LAND,STANCHIONS
    ink=np.empty((len(slots),3,4),'f')
    tint=mesh.color_attributes['Tint'].data
    tint.foreach_get('color_srgb',ink.ravel())
    def tone(rows,rub,runoff):
        # Grey exposed grain or burnished steel. Stain below the washers
        # darkens the wood and leaves a little more red than blue.
        change=rub[:,None]-runoff[:,None]*np.array((7.,13.,16.))
        ink[rows,:,:3]=np.clip(ink[rows,:,:3]+change.reshape(-1,3,3)/255.,0.,1.)

    def panel(x,y):
        return x+25.-np.where(y<-60.,1.974,-.396)

    door=np.flatnonzero(slots==mesh.materials.find('鐵車・拉門直板'))
    x,y,z=tri[door].reshape(-1,3).T
    v=panel(x,y)
    face=np.clip((abs(y+60.)-1.235)/.021,0.,1.)
    def trail(station,top,length,width):
        fall=top-z
        length=length*(1.+.21*np.sin(5.71*station+3.7*y))
        offset=v-station+.007*np.sin(14.*z+8.*station+2.17*y)
        return np.clip(fall/.026,0.,1.)*np.exp(-(fall/length)**2-(offset/width)**2)
    rain=trail(-.844,1.692,.386,.038)+.74*trail(.883,1.631,.233,.046)
    for k,(length,load) in enumerate(((.43,1.),(.27,.31),(.18,.55),(.52,.89),(.16,.27))):
        rain+=load*trail((k-2)*.382,3.025,length,.021+.015*load)
    # Different cuts of the same stock bleach at different rates.
    course=2.39*np.floor(v/.179+6.)+.827*y
    grey=3.7*np.cos(course)+2.2*np.sin(1.36*z+.51*course)
    palm=np.exp(-((v+.819+.016*np.sin(12.*z))/.085)**2-((z-1.87)/.141)**4)
    toe=11.*np.exp(-((v+.67)/.228)**2)+5.*np.exp(-((v-.768)/.16)**2)
    scuff=np.exp(-((z-1.132)/.089)**2)*(toe-2.4+2.3*np.sin(19.41*v))
    tone(door,face*(grey+13.*palm+scuff),face*rain)

    # Follow the exposed edges of each strap across the five separate
    # courses. The sheltered backs of the boards retain their old colour.
    cx,cy,cz=tri.mean(1).T
    dx,dy=abs(cx+17.109),abs(cy+60.)
    boards=(slots==mesh.materials.find('港棧・杉板與橫撐'))&(cz>.966)&(cz<1.745)
    for end in (False,True):
        where=(abs(dx-3.51)<.0426)&(dy<.966) if end else (abs(dy-.925)<.041)&(dx<LAND+.0001)
        rows=np.flatnonzero(boards&where)
        x,y,z=tri[rows].reshape(-1,3).T
        u=y+60. if end else x+17.109
        face=np.clip(((abs(x+17.109)-3.532) if end else (abs(y+60.)-.945))/.020,0.,1.)
        if not end:face*=np.clip((LAND-abs(u))/.014,0.,1.)
        centre=np.minimum.reduce([abs(u-a) for a in ((-.74,.74) if end else STANCHIONS)])
        phase=4.37*x+5.813*y
        distance=centre-.056+.007*np.sin(17.*z+phase)
        reach=.293+.145*np.sin(phase)
        rain=(.81+.24*np.cos(phase+6.1*z))*np.exp(-(distance/.033)**2-((z-1.692)/reach)**2)
        bare=np.clip((z-1.586)/.134,0.,1.)*np.clip((centre-.051)/.16,0.,1.)
        scuff=bare*(5.1+4.4*np.cos(phase)+3.9*np.sin(11.4*u))
        tone(rows,face*scuff,face*rain)

    # Dark returns on the pull, a bright working length and polished
    # shoulders on the exposed ends of the drop-side hinge barrels.
    iron=np.isin(slots,[mesh.materials.find(k) for k in ('鐵車・磨耗與舊油','06  Metal')])
    pull=iron&(abs(panel(cx,cy)+.844)<.042)&(dy>1.251)&(dy<1.355)&(cz>1.636)&(cz<2.102)
    x,y,z=tri[pull].reshape(-1,3).T
    high=np.clip((abs(y+60.)-1.307)/.041,0.,1.)
    tone(pull,high*np.exp(-((z-1.87)/.131)**2)*26.,.68*(1.-high))
    def pin(u):
        return np.minimum.reduce([abs(u-a) for a in HINGES])
    hinge=iron&(pin(cx+17.109)<.103)&(abs(dy-1.003)<.045)&(abs(cz-.978)<.045)
    x,y,z=tri[hinge].reshape(-1,3).T
    seam=pin(x+17.109)
    rub=np.clip((abs(y+60.)-1.003)/.041,0.,1.)*(13.+6.*np.sin(8.61*x+3.46*y))
    tone(hinge,rub,np.exp(-((seam-.042)/.007)**2))

    # Wear catches the top and the two proud edges of each end strap.
    # The darker ring is confined to the seat behind each bolt head.
    strap=iron&(abs(dx-3.56)<.071)&(abs(dy-.74)<.052)&(cz<1.813)&(tri[:,:,2].min(1)>.971)
    x,y,z=tri[strap].reshape(-1,3).T
    depth=abs(x+17.109)-3.6085
    edge=abs(abs(y+60.)-.74)
    lip=np.clip(np.maximum((edge-.046)/.004,(z-1.811)/.001),0.,1.)
    shine=np.clip(depth/.016,0.,1.)+lip*np.clip(1.+depth/.024,0.,1.)
    seat=np.exp(-((depth-.002)/.006)**2-(np.minimum(abs(z-1.053),abs(z-1.663))/.027)**2)
    tone(strap,shine*(14.+5.*np.sin(12.42*y+2.19*x)),seat)
    tint.foreach_set('color_srgb',ink.ravel())
    mesh.update()


CLOTH_WEAR='艙蓋・帆布折角與繫索磨耗'


def sheet_wear(index,points,pins):
    """Damp hems, scuffed folds and pressure marks under actual lashings.

    Positions are in ship coordinates. Use the opposite pins rather than
    assuming uniformly spaced lashings perpendicular to the hatch. Rolls
    stay untreated, as do the separate covers of the open freight cars.
    """
    import numpy as np
    from hull_lines import VESSELS
    vessel=VESSELS[index]
    # Small changes in the dye and the age of each sheet, from stern
    # to bow. The rolled-up one has its own folded layers and colour.
    dyes=((None,(.837,.972,.916),(1.106,1.027,.928)),
          ((.937,1.,1.037),None,(.944,.839,.758),(.815,.933,.933)),
          ((.836,.913,.981),(1.069,.97,.857),None,(.913,.788,.745)))[index]
    result=np.ones_like(points,dtype='f')
    half=2.725 if index==1 else vessel.beam*.235
    for (station,length,crown),dye in zip(vessel.holds,dyes):
        if not crown:continue
        here=abs(points[:,0]-station)<length*.5+.144
        x,y,z=points[here].T
        hardware=pins[abs(pins[:,0]-station)<length*.5]
        ends=[]
        for side in (-1,1):
            tips=np.unique(hardware[hardware[:,1]*side>0.,0]).reshape(-1,2)
            assert len(tips) and np.allclose(tips[:,1]-tips[:,0],.194,atol=.0001)
            ends.append(tips.mean(1))
        # The leads are straight across the upper surface, turning out
        # into the bights at either edge. Gather powder beside each rope.
        v=np.clip(y/(half+.011),-1.,1.)
        guides=ends[0][:,None]*(1.-v)*.5+ends[1][:,None]*(1.+v)*.5
        dist=np.min(abs(x-guides),axis=0)
        rubbed=np.exp(-(dist/.104)**2)
        heel=np.minimum(length*.5-abs(x-station),half-abs(y))
        turn=np.exp(-((heel-.061)/.124)**2)
        drying=np.clip((z-z.min()-.101)/.442,0.,1.)
        drying=drying*drying*(3.-2.*drying)
        uneven=np.sin(1.179*x+.827*y)+.53*np.cos(2.89*x-1.71*y+index)
        exposed=.053*uneven+.123*turn-.093*rubbed
        wet=(1.-drying)*(.181+.062*np.sin(2.65*x+.93*y+station))
        gain=1.+exposed*drying-wet
        result[here]=np.asarray(dye)*gain[:,None]
    return result


def hatch_coatings():
    """Weathering follows the seams in the sheets and the long grain of the boards."""
    cloth=[]
    for name,scale,contrast,light,sheen in (
        ('西船・棉帆布',(1.248,3.73,1.947),.652,1.181,.114),
        ('近船・防水帆布',(.823,2.319,2.817),.744,1.113,.052),
        ('東船・舊帆布',(.672,1.818,1.438),.706,1.086,.086)):
        material=fibre(bpy.data.materials['08  Fabric'],name,scale,
            ((.276,(contrast,contrast-.023,contrast-.039)),(.731,(light-.013,light,light+.009))),
            .263,.0057,1.74)
        nt=material.node_tree
        bs=nt.nodes.get('Principled BSDF')
        bs.inputs['Sheen Weight'].default_value=sheen
        for node in nt.nodes:
            if node.label=='Normalised fibre / grain':
                node.inputs[1].default_value*=.63
                node.inputs[2].default_value=1.-(1.-node.inputs[2].default_value)*.63
            if node.type=='NORMAL_MAP':node.inputs[0].default_value=.118
        # The tucked sides dry less evenly than the upper sheets.
        # Fold the surface-normal weight into the exposure without
        # distorting the colour on the dry horizontal crown.
        sep=new_node(nt,'SeparateXYZ',-1540,-2260)
        nt.links.new(new_node(nt,'NewGeometry',-1820,-2260).outputs['Normal'],sep.inputs[0])
        dry=new_node(nt,'MapRange',-1200,-2260)
        dry.interpolation_type='SMOOTHSTEP'
        dry.clamp=True
        nt.links.new(sep.outputs['Z'],dry.inputs[0])
        for pin,value in zip(list(dry.inputs)[1:],(.021,.926,.808,.994)):
            pin.default_value=value
        shaded=new_node(nt,'VectorMath',-861,-2270)
        shaded.operation='SCALE'
        nt.links.new(bs.inputs['Base Color'].links[0].from_socket,shaded.inputs[0])
        nt.links.new(dry.outputs[0],shaded.inputs['Scale'])
        wear=new_node(nt,'Attribute',-866,-2560)
        wear.attribute_name=CLOTH_WEAR
        fold=new_node(nt,'VectorMath',-572,-2230)
        fold.operation='MULTIPLY'
        nt.links.new(shaded.outputs[0],fold.inputs[0])
        nt.links.new(wear.outputs['Vector'],fold.inputs[1])
        nt.links.new(fold.outputs[0],bs.inputs['Base Color'])
        cloth.append(material)
    boards=timber('貨艙・橫向蓋板',(82.,4.72,32.))
    panels=timber('船橋・門板與框',(46.3,53.2,4.52))
    return boards,cloth,panels


def assign_hatches(o,index,coatings,launch):
    import numpy as np
    from hatchwork import BOARDS,cloth_tones
    boards,cloth,panels=coatings
    mesh=o.data
    pigment=np.empty((len(mesh.loops),4),'f')
    mesh.color_attributes['Tint'].data.foreach_get('color_srgb',pigment.ravel())
    colours=np.rint(255*pigment[::3,:3]).astype('i')@np.array([65536,256,1])
    slots=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',slots)
    for label,names,finish in (('08  Fabric',cloth_tones(),cloth[index]),('03  Wood',BOARDS,boards)):
        touched=(slots==mesh.materials.find(label))&np.isin(colours,[int(k,16) for k in names])
        assert touched.sum()>90,('missing hatch detail',index,label)
        slots[touched]=len(mesh.materials)
        mesh.materials.append(finish)
    if index in (0,2):
        # Let the grain follow the boat around both curved ends. The
        # high-frequency deck grain would cross these planks sideways.
        shell=(slots==mesh.materials.find('03  Wood'))&np.isin(colours,[0x7d5938,0xb7ac95,0x594832,0x554b3e])
        assert shell.sum()>2400,('tender hull',index,shell.sum())
        slots[shell]=len(mesh.materials)
        mesh.materials.append(launch)
    ids=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',ids)
    coords=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',coords.ravel())
    extent=np.ptp(coords[ids].reshape(-1,3,3),axis=1)
    doors=(slots==mesh.materials.find('03  Wood'))&(extent[:,2]>.705)
    doors&=extent[:,2]>extent[:,:2].max(1)*1.413
    assert np.any(doors)
    slots[doors]=len(mesh.materials)
    mesh.materials.append(panels)
    mesh.polygons.foreach_set('material_index',slots)
    # Label only the sheet vertices. All original tint codes and UVs
    # remain available to the packing checks and to shared materials.
    from hull_lines import CENTRES
    triangles=ids.reshape(-1,3)
    part=np.unique(triangles[slots==mesh.materials.find(cloth[index].name)])
    pins=np.unique(triangles[colours==0x75604c])
    m=np.asarray(o.matrix_world)
    origin=m[:3,3]-(CENTRES[index],-72.,-1.65)
    def local(mask):
        return coords[mask]@m[:3,:3].T+origin
    gain=np.ones_like(coords)
    gain[part]=sheet_wear(index,local(part),local(pins))
    attr=mesh.attributes.new(CLOTH_WEAR,'FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',gain.ravel())
    # Metal fittings keep their hard edges. The fabric bends at
    # the corners even when the two adjacent normals differ by 49°.
    sharp=mesh.attributes.get('sharp_edge')
    if sharp:
        selected=slots==mesh.materials.find(cloth[index].name)
        mesh.loops.foreach_get('edge_index',ids)
        flags=np.empty(len(mesh.edges),'?')
        sharp.data.foreach_get('value',flags)
        flags[ids.reshape(-1,3)[selected].ravel()]=False
        sharp.data.foreach_set('value',flags)
    mesh.update()


def harbour_finishes(scene):
    import numpy as np
    coatings=hatch_coatings()
    boards=timber('港棧・杉板與橫撐',(3.71,95.,1.),True,True)
    deck=timber('蒸船・錯縫甲板',(2.51,93.,42.))
    launch=timber('小船・重疊外板',(3.91,3.91,72.),True)
    hemp=hemp_material()
    piles=post_timber()
    cable=timber('岸纜・三股撚麻',(81.,83.,96.))
    for o in scene.objects:
        if o.name=='貨輪 • 鉚釘、舷窗與盤索' or o.get('vessel_detail'):
            for slot in o.material_slots:
                if slot.material.name=='18  Straw':slot.material=cable
    upright=timber('小船・直紋桅柱',(83.,86.,3.74),True)
    sleeper=fibre(timber('枕木底色',(103.,11.4,31.)),'鐵道・枕木端紋',(1.,1.34,.84),
                  ((.32,(.36,.336,.291)),(.57,(.918,.831,.756)),(.731,(1.14,1.06,.94))),
                  .263,.0037,18.)
    rail=fibre(bpy.data.materials['06  Metal'],'鐵道・油斑與鏽皮',(1.68,5.72,2.4),
               ((.31,(.23,.143,.102)),(.71,(1.18,1.11,1.04)),(.472,(.63,.478,.363))),.51,.005,14.)
    rail.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.427
    canvas=fibre(bpy.data.materials['08  Fabric'],'艙蓋與遮篷・風化帆布',(1.,1.1,2.16),
                 ((.303,(.387,.36,.319)),(.709,(1.21,1.18,1.146))),.32,.017,2.76)
    doors,zinc,glass=sheets()
    concrete=fibre(bpy.data.materials['16  Concrete'],'岸吊・基腳與流痕',(2.474,2.243,.683),
                   ((.273,(.322,.288,.251)),(.741,(1.072,1.042,1.022)),
                    (.424,(.63,.553,.477))),.466,.012,8.47)
    break_tiles(concrete,.106)
    truss,paint=portal_paint()
    panes=cabin_panes()
    monitor=cabin_panes(True)
    # Keep vessel glazing independent of the architecture pass.
    ship_glass=fibre(bpy.data.materials['07  Glass'],'船橋・窗面煤塵',(.65,1.12,.586),
                ((.31,(.599,.625,.65)),(.69,(1.096,1.046,1.068))),.244,.012,4.71)
    old_glass(ship_glass)
    ironwork=fibre(bpy.data.materials['06  Metal'],'鐵車・磨耗與舊油',(.931,1.15,1.377),
                   ((.251,(.19,.139,.091)),(.743,(1.372,1.238,1.051)),
                    (.513,(.919,.746,.617))),.432,.0059,16.)
    steel=ironwork.node_tree.nodes.get('Principled BSDF')
    steel.inputs['Metallic'].default_value=.37
    steel.inputs['Specular IOR Level'].default_value=.352
    break_tiles(ironwork,.196)
    break_tiles(rail,.42)
    for o in scene.objects:
        label=o.get('source_name','')
        if label.startswith(('繫泊貨輪 ','錨地','小船 ')):
            if label.startswith('繫泊貨輪 '):
                unwrap_hawsers(o,hemp)
                assign_hatches(o,int(label.split()[-1]),coatings,launch)
            if label.startswith('小船 '):
                # Keep long grain running up posts and masts. The sides
                # of the same boat retain their fore-and-aft strakes.
                mesh=o.data
                co=np.empty((len(mesh.vertices),3),'f')
                mesh.vertices.foreach_get('co',co.ravel())
                loops=np.empty(len(mesh.loops),'i')
                mesh.loops.foreach_get('vertex_index',loops)
                extents=np.ptp(co[loops.reshape(-1,3)],axis=1)
                tags=np.empty(len(mesh.polygons),'i')
                mesh.polygons.foreach_get('material_index',tags)
                wood=tags==mesh.materials.find('03  Wood')
                vertical=(extents[:,2]>.147)&(extents[:,2]>2.*extents[:,:2].max(1))
                if (wood&vertical).any():
                    tags[wood&vertical]=len(mesh.materials)
                    mesh.materials.append(upright)
                    mesh.polygons.foreach_set('material_index',tags)
                    mesh.update()
            for slot in o.material_slots:
                if slot.material.name=='18  Straw':slot.material=cable
                if slot.material.name=='03  Wood':
                    slot.material=launch if label.startswith('小船 ') else deck
                if slot.material.name=='00  Plain' and o.get('painter_eye') is not None:slot.material=cable
                if slot.material.name=='08  Fabric':slot.material=canvas
                if slot.material.name=='07  Glass':slot.material=ship_glass
        elif label.startswith(('岸壁上屋 ','榮町・肥料工場')):
            for slot in o.material_slots:
                name=facade_tag(slot.material)
                if name=='06  Metal':slot.material=zinc
                if name=='07  Glass':slot.material=glass
            board_grain(o,doors)
            mesh=o.data
            idx=mesh.materials.find(glass.name)
            if label.startswith('岸壁上屋 ') and idx>=0:
                # Only the sloping lights at the ridge, not the lamps,
                # upper cargo slots or windows at the two gable ends.
                high=max(v.co.z for v in mesh.vertices)-.83
                mesh.materials.append(monitor)
                for face in mesh.polygons:
                    if face.material_index==idx and face.center.z>high:
                        face.material_index=len(mesh.materials)-1
        elif label.startswith('碼頭・貨棧 '):
            # Split out only low rail and sleeper triangles. Handcarts,
            # other hardware and warehouse cargo retain their own finishes.
            mesh=o.data
            coords=np.empty((len(mesh.vertices),3),'f')
            mesh.vertices.foreach_get('co',coords.ravel())
            transform=np.asarray(o.matrix_world)
            coords=coords@transform[:3,:3].T+transform[:3,3]
            ids=np.empty(len(mesh.loops),'i')
            mesh.loops.foreach_get('vertex_index',ids)
            tri=coords[ids].reshape(-1,3,3)
            centres=tri.mean(axis=1)
            track=(abs(centres[:,1]+60)<1.08)&(centres[:,2]<.026)
            indices=np.empty(len(mesh.polygons),'i')
            mesh.polygons.foreach_get('material_index',indices)
            for source,target in (('03  Wood',sleeper),('06  Metal',rail)):
                idx=mesh.materials.find(source)
                assert idx>=0
                mask=track&(indices==idx)
                assert mask.any()
                indices[mask]=len(mesh.materials)
                mesh.materials.append(target)
            post_coordinates(mesh,indices,tri,mesh.materials.find('03  Wood'),piles)
            crane={-7:-175.,-2:-50.,1:37.5,6:150.}.get(int(label.split()[-1]))
            if crane is not None:
                concrete_slot=mesh.materials.find('16  Concrete')
                assert concrete_slot>=0
                mesh.materials[concrete_slot]=concrete
                portal_coatings(mesh,indices,tri,crane,ironwork,zinc,panes,truss,paint)
            metal=indices==mesh.materials.find('06  Metal')
            waiting=(abs(centres[:,1]+60)<1.331)&(centres[:,0]>-29.11)&(centres[:,0]<-12.971)
            neck=(abs(centres[:,1]+64.52)<.336)&(centres[:,2]<.552)
            if label=='碼頭・貨棧 -1':
                van_grain(o,indices,tri,mesh.materials.find('03  Wood'))
                # The tied sheet has a washed canvas finish independent
                # of the coarser jute in the adjoining covered wagon.
                tarp=waiting&(centres[:,0]>-20.62)&(centres[:,2]>1.43)
                tarp&=indices==mesh.materials.find('08  Fabric')
                assert tarp.sum()>10000
                indices[tarp]=len(mesh.materials)
                mesh.materials.append(canvas)
            mask=metal&(waiting|neck)
            if mask.any():
                indices[mask]=len(mesh.materials)
                mesh.materials.append(ironwork)
            mesh.polygons.foreach_set('material_index',indices)
            mesh.update()
        if label.startswith('棧橋荷車'):
            for slot in o.material_slots:
                if slot.material.name=='06  Metal':slot.material=ironwork
        if label.startswith(('碼頭・貨棧 ','棧橋荷車','荷車')):
            board_grain(o,boards)
            if label=='碼頭・貨棧 -1':
                from wagon_body import fit_boards
                fit_boards(o.data,tri)
                wagon_wear(o.data,tri,indices)


def apply(s):
    harbour_finishes(s)
    coll=bpy.data.collections['碼頭鐵道・抬運']
    goods=freight._legacy('米糖麻袋與豆餅・候運',loose_cargo,coll)
    wall=freight._legacy('岸壁・錯縫與潮痕',quay_courses,coll)
    del wall['freight']
    from math import radians
    wall.data.set_sharp_from_angle(angle=radians(32.))
    wall.data.update()
    wall.data.materials[0]=granite(wall.data.materials[0])
    goods['evidence']='lafayette_lw0149 / NMTH 2001.008.0632. Contents and arrangement inferred.'
    sack=fibre(bpy.data.materials['08  Fabric'],'粗麻・縫袋',(1,1,1),
               ((.26,(.44,.39,.34)),(.72,(1.16,1.12,1.08))),.58,.0027,148)
    # Use the same weathered fibres at other berths. The interiors of the
    # open doors and the industrial block share the cargo materials.
    coarse=compressed_fibre()
    for ob in s.objects:
        if ob!=goods and not ob.get('source_name','').startswith(('碼頭・貨棧 ','岸壁上屋 ','榮町・肥料工場','棧橋荷車','荷車')):
            continue
        for slot in ob.material_slots:
            if slot.material.name=='08  Fabric':slot.material=sack
            if slot.material.name=='18  Straw':slot.material=coarse
    wood=bpy.data.materials.new('抬箱・磨舊杉板')
    # Unlike the copied materials, these two start with a bare shader.
    # Carry the same camera-distance mist over near and distant lots.
    from blend import add_atmosphere
    for raw in (wood,coarse):add_atmosphere(raw)
    iron=fibre(bpy.data.materials['06  Metal'],'箍帶・氧化鐵',(.85,1,1),
               ((.31,(.22,.19,.15)),(.73,(1.7,1.15,.8))),.22,.0012,27.)
    for obj in (s.objects['榫板貨箱・雙耳鐵把'],s.objects['卸貨墊木'],goods):
        for slot in obj.material_slots:
            mat={'03':wood,'06':iron,'08':sack}.get(slot.material.name[:2])
            if mat:slot.material=mat
    dirt=compacted_soil()
    for ob in s.objects:
        if ob.get('source_name','').startswith('碼頭・貨棧 '):
            for slot in ob.material_slots:
                if slot.material.name=='12  Dirt':slot.material=dirt
    apron=next(o for o in s.objects if o.get('source_name')=='岸線・地被')
    # Apron and fines use the same projection. Object space would restart
    # at each 25 m panel and expose the outline of every pile of ballast.
    for node in dirt.node_tree.nodes:
        if node.type=='TEX_COORD' and node.outputs['Object'].is_linked:node.object=apron
    # Localize the material to the 15.6 m wide loading strip.
    idx=len(apron.data.materials)
    apron.data.materials.append(dirt)
    for face in apron.data.polygons:
        if apron.data.materials[face.material_index].name.startswith('12 ') and -65.1<(apron.matrix_world @ face.center).y<-49.3 and face.normal.z>.99:
            face.material_index=idx
    assert sum(p.material_index==idx for p in apron.data.polygons)==2
    cope=fibre(bpy.data.materials['16  Concrete'],'岸壁・笠石磨損',(1.04,1.71,1.91),
               ((.281,(.281,.276,.239)),(.689,(1.094,1.078,1.091))),.418,.021,3.145)
    cap=len(apron.data.materials)
    apron.data.materials.append(cope)
    for face in apron.data.polygons:
        if apron.data.materials[face.material_index].name.startswith('16 ') and -65.1 < (apron.matrix_world @ face.center).y < -64.4:
            face.material_index=cap
            coping_grain(apron,face)
    # Weathered board faces run with the long axis of each board.
    crate=s.objects['榫板貨箱・雙耳鐵把']
    mesh=crate.data
    uv=mesh.uv_layers.active.data
    for face in mesh.polygons:
        if mesh.materials[face.material_index]!=wood:continue
        points=[mesh.vertices[v].co for v in face.vertices]
        span=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
        axis=max(range(3),key=span.__getitem__)
        offset=(round(face.center.z/.092)*.143 if axis!=2 else .54)
        for li in face.loop_indices:
            co=mesh.vertices[mesh.loops[li].vertex_index].co
            # Project along the grain, offset each course instead of continuous cladding.
            other=2 if axis!=2 and abs(face.normal.z)<.7 else (1 if axis==0 else 0)
            uv[li].uv=(co[axis]*.44,co[other]*.73+offset)
    # Old end grain, greyed sapwood and scuffs. Remove the stock painted
    # plank image seams from the small crate; keep continuous longitudinal grain.
    nt=wood.node_tree
    bs=nt.nodes.get('Principled BSDF')
    tone=new_node(nt,'VertexColor',-1770,-2450)
    tone.layer_name='Tint'
    warp=new_node(nt,'VectorMath',-1530,-2350)
    warp.operation='MULTIPLY'
    warp.inputs[1].default_value=(2.,38.,1.)
    link=nt.links.new
    link(new_node(nt,'TexCoord',-1760,-2100).outputs['UV'],warp.inputs[0])
    grain=new_node(nt,'TexNoise',-1290,-2230)
    grain.inputs['Scale'].default_value=9.5
    grain.inputs['Distortion'].default_value=1.1
    grain.inputs['Detail'].default_value=5.8
    link(warp.outputs[0],grain.inputs[0])
    shade=new_node(nt,'ValToRGB',-1070,-2170)
    ramp=shade.color_ramp
    ramp.elements[0].position=.26
    ramp.elements[0].color=(.18,.20,.26,1.)
    ramp.elements[1].position=.73
    ramp.elements[1].color=(1.,1.21,1.44,1.)
    ramp.elements.new(.47).color=(.49,.64,.86,1)
    link(grain.outputs[0],shade.inputs[0])
    mul=new_node(nt,'VectorMath',-725,-2230)
    mul.operation='MULTIPLY'
    link(tone.outputs[0],mul.inputs[0])
    link(shade.outputs[0],mul.inputs[1])
    bump=new_node(nt,'Bump',-482,-2160)
    bump.inputs['Distance'].default_value=.0019
    bump.inputs['Strength'].default_value=.36
    link(grain.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    link(mul.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.74
    sack.node_tree.nodes.get("Principled BSDF").inputs["Sheen Weight"].default_value=.035
    water=bpy.data.materials['14  Water']
    sea=fibre(water,'泊地・潮流與風痕',(.74,.89,1.),
              ((.27,(.38,.40,.42)),(.66,(.88,.81,.72)),(.48,(.63,.62,.60))),.33,.22,.65)
    sea.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.066
    for n in sea.node_tree.nodes:
        if n.type=='TEX_NOISE' and n.noise_dimensions=='4D':
            n.inputs['Distortion'].default_value=.55
            n.inputs['Detail'].default_value=4.1
        if n.type=='BUMP' and abs(n.inputs['Distance'].default_value-.063)<.001:
            n.inputs['Distance'].default_value=.077
    # Variation in local capillary waves, animated by the existing two
    # 4D signals. Preserve the original, time-varying surface under the swell.
    assert sea.node_tree.animation_data and sea.node_tree.animation_data.action
    import wavelets
    wavelets.surface(s,sea)
    for obj in s.objects:
        if obj.type=='MESH':
            for slot in obj.material_slots:
                if slot.material==water:slot.material=sea
    # Smooth shading across terrain triangles, keep the distant man-made
    # structures sharp. Treed hills use shared world coordinates at the joins.
    hills=next(obj for obj in s.objects if obj.get('source_name')=='山海・遠景')
    mesh=hills.data
    for slot in hills.material_slots:
        if slot.material.name.startswith(('09 ', '11 ')):
            # Multi-metre mottling over the fine PBR leaf/soil normals.
            slot.material=fibre(slot.material,slot.material.name+'・山坡濃淡',(1.,1.,1.1),
                                ((.26,(.27,.29,.33)),(.67,(1.57,1.53,1.31))),.38,.69,.51)
    coords=mesh.color_attributes['Tint']
    import numpy as np
    colours=np.empty((len(mesh.loops),4),dtype='f')
    coords.data.foreach_get('color',colours.ravel())
    ids=np.empty(len(mesh.loops),dtype='i')
    mesh.loops.foreach_get('vertex_index',ids)
    group=np.empty(len(mesh.polygons),dtype='i')
    mesh.polygons.foreach_get('material_index',group)
    natural=[i for i,mat in enumerate(mesh.materials) if mat.name.startswith(('05 ', '09 ', '11 ', '17 '))]
    selected=np.isin(group,natural)
    loop_mask=np.repeat(selected,3)
    verts=ids[loop_mask]
    counts=np.bincount(verts,minlength=len(mesh.vertices))
    for i in range(3):
        sums=np.bincount(verts,weights=colours[loop_mask,i],minlength=len(counts))
        colours[loop_mask,i]=sums[verts]/counts[verts]
    coords.data.foreach_set('color',colours.ravel())
    indices=np.empty((len(mesh.edges),2),dtype='i')
    mesh.edges.foreach_get('vertices',indices.ravel())
    mask=(counts[indices]>0).all(axis=1)
    sharp=mesh.attributes.get('sharp_edge')
    if sharp:
        flags=np.empty(len(mesh.edges),dtype=bool)
        sharp.data.foreach_get('value',flags)
        flags[mask]=False
        sharp.data.foreach_set('value',flags)
    mesh.update()
    bounce=s.objects['岸邊反射・碼頭']
    bounce.data.energy=340.
    bounce.data.size=4.6
    bounce.location.x=-4.4
    from mathutils import Vector
    bounce.rotation_euler=(Vector((-2.,-60.,.97))-bounce.location).to_track_quat('-Z','Y').to_euler()
    s.objects['岸邊反射・碼頭'].visible_glossy=False
    print('cargo staged, ground faces',sum(p.material_index==idx for p in apron.data.polygons))
