"""Project the HM08 face from its own UV atlas into each actor's head space."""
from pathlib import Path
import bpy, numpy as np
from math import sin,cos,pi
import groom,face_relief,clerk_expression,spectacles
from headmesh import model,D,delta
from functools import lru_cache

@lru_cache(None)
def material(tag):
    m=bpy.data.materials.new('Portrait • '+tag)
    m.use_nodes=True
    nt=m.node_tree
    shader=nt.nodes.get('Principled BSDF')
    def put(n,v):shader.inputs[n].default_value=v
    if tag=='tongue':
        put('Base Color',(.324,.059,.054,1.))
        put('Subsurface Weight',.25)
        put('Subsurface Scale',.0023)
        put('Roughness',.32)
        put('Coat Weight',.49)
        put('Coat Roughness',.11)
        return m
    if tag=='enamel':
        put('Base Color',(.578,.441,.302,1.))
        put('Subsurface Weight',.17)
        put('Subsurface Scale',.0014)
        put('Roughness',.28)
        put('Coat Weight',.65)
        put('Coat Roughness',.14)
        return m
    if tag=='facial down':
        # Fine cheek hair transmits raking light. Its taper and the
        # changing angle of the head determine the visible contour.
        tex=nt.nodes.new('ShaderNodeTexCoord')
        split=nt.nodes.new('ShaderNodeSeparateXYZ')
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        lo,hi=ramp.color_ramp.elements
        lo.color=(.106,.06,.034,1.)
        hi.color=(.454,.278,.157,1.)
        translucent=nt.nodes.new('ShaderNodeBsdfTranslucent')
        mix=nt.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value=.41
        put('Roughness',.54)
        put('Specular IOR Level',.287)
        put('Sheen Weight',.18)
        nt.links.new(tex.outputs['UV'],split.inputs[0])
        nt.links.new(split.outputs['X'],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],shader.inputs['Base Color'])
        nt.links.new(ramp.outputs[0],translucent.inputs['Color'])
        nt.links.new(shader.outputs[0],mix.inputs[1])
        nt.links.new(translucent.outputs[0],mix.inputs[2])
        nt.links.new(mix.outputs[0],nt.nodes.get('Material Output').inputs[0])
        return m
    if tag=='brow hair':
        tex=nt.nodes.new('ShaderNodeTexCoord')
        split=nt.nodes.new('ShaderNodeSeparateXYZ')
        colour=nt.nodes.new('ShaderNodeValToRGB')
        lo,hi=colour.color_ramp.elements
        lo.color=(.006,.004,.003,1.)
        hi.color=(.078,.052,.037,1.)
        colour.color_ramp.elements.new(.74).color=(.031,.018,.014,1.)
        nt.links.new(tex.outputs['UV'],split.inputs[0])
        nt.links.new(split.outputs['X'],colour.inputs[0])
        nt.links.new(colour.outputs[0],shader.inputs['Base Color'])
        put('Specular IOR Level',.177)
        put('IOR',1.335)
        put('Roughness',.63)
        return m
    if tag=='undercoat':
        put('Roughness',.62)
        put('Specular IOR Level',.21)
        col=nt.nodes.new('ShaderNodeValToRGB')
        col.color_ramp.elements[0].color=(.006,.004,.003,1.)
        col.color_ramp.elements[1].color=(.043,.030,.021,1.)
        tex=nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value=1.
        tex.inputs['Detail'].default_value=3.
        vec=nt.nodes.new('ShaderNodeVectorMath')
        vec.operation='MULTIPLY'
        vec.inputs[1].default_value=(150.,17.,1.)
        uv=nt.nodes.new('ShaderNodeTexCoord')
        for a,b in [(uv.outputs['UV'],vec.inputs[0]),(vec.outputs[0],tex.inputs['Vector']),
                    (tex.outputs[0],col.inputs[0]),(col.outputs[0],shader.inputs['Base Color'])]:
            nt.links.new(a,b)
        # Feather roots around a non-uniform hairline. UV height follows
        # the fitted head and stays attached when the actor turns.
        split=nt.nodes.new('ShaderNodeSeparateXYZ')
        edge=nt.nodes.new('ShaderNodeMapRange')
        edge.inputs['From Min'].default_value=.024
        edge.inputs['From Max'].default_value=.145
        edge.interpolation_type='SMOOTHERSTEP'
        nt.links.new(uv.outputs['UV'],split.inputs[0])
        nt.links.new(split.outputs['Y'],edge.inputs[0])
        nt.links.new(edge.outputs[0],shader.inputs['Alpha'])
        return m
    if tag in ('iris','pupil','sclera','brow'):
        put('Base Color',dict(iris=(.117,.067,.028,1),pupil=(.004,.002,.001,1),sclera=(.462,.412,.362,1),brow=(.024,.016,.011,1))[tag])
        put('Roughness',.61 if tag=='brow' else .175 if tag=='sclera' else .102)
        if tag!='brow':
            put('Coat Weight',.95)
            put('Coat IOR',1.382)
            put('Coat Roughness',.039)
        if tag in ('iris','pupil','sclera'):
            # Tiny diffuse interreflection from the moist palpebral rim.
            put('Emission Color',dict(pupil=(.001,.0009,.0008,1),iris=(.024,.015,.009,1),
                                      sclera=(.101,.081,.064,1))[tag])
            put('Emission Strength',.157)
        if tag=='iris':
            # Polar UVs rotate with the corneal cap. The limbal ring is a
            # gradual dark edge rather than the edge of a uniform black disk.
            uv=nt.nodes.new('ShaderNodeTexCoord')
            sep=nt.nodes.new('ShaderNodeSeparateXYZ')
            ramp=nt.nodes.new('ShaderNodeValToRGB')
            ramp.color_ramp.elements[0].color=(.039,.017,.007,1.)
            ramp.color_ramp.elements[1].color=(.014,.009,.006,1.)
            ramp.color_ramp.elements.new(.61).color=(.121,.056,.022,1.)
            ramp.color_ramp.elements.new(.85).color=(.064,.032,.017,1.)
            for a,b in [(uv.outputs['UV'],sep.inputs[0]),(sep.outputs['Y'],ramp.inputs['Fac']),
                        (ramp.outputs['Color'],shader.inputs['Base Color'])]:
                nt.links.new(a,b)
        return m
    tex=nt.nodes.new('ShaderNodeTexImage');tex.location=(-730,220)
    tex.image=bpy.data.images.load(str(D/(tag+'.png')),check_existing=True)
    if not tex.image.packed_file:tex.image.pack()
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.location=(-340,260)
    mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
    # HM08 atlases differ materially in hue. Match diffuse cheek values
    # before applying local sweat, beard and neck transitions.
    balance={'old_asian_male':(.818,1.09,1.205),
             'old_asian_female':(.860,.953,1.012),
             'middleage_asian_male':(.849,.883,.84)}
    mix.inputs[2].default_value=(*balance.get(tag,(.89,.91,.901)),1.)
    nt.links.new(tex.outputs[0],mix.inputs[1]);nt.links.new(mix.outputs[0],shader.inputs['Base Color'])
    put('Subsurface Weight',.095);put('Subsurface Scale',.0023);put('Roughness',.50)
    bump=nt.nodes.new('ShaderNodeBump');bump.location=(-350,-230)
    bump.inputs['Distance'].default_value=.00055;bump.inputs['Strength'].default_value=.36
    nt.links.new(tex.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],shader.inputs['Normal'])
    # Uneven specularity follows the atlas, not world space.
    noise=nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=714
    noise.inputs['Detail'].default_value=3
    rough=nt.nodes.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value=.32
    rough.inputs['To Max'].default_value=.64
    uv=nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(uv.outputs['UV'],noise.inputs['Vector'])
    nt.links.new(noise.outputs[0],rough.inputs[0])
    nt.links.new(rough.outputs[0],shader.inputs['Roughness'])
    skin=nt.nodes.new('ShaderNodeBump')
    skin.inputs['Strength'].default_value=.21
    skin.inputs['Distance'].default_value=.00015
    nt.links.new(bump.outputs[0],skin.inputs['Normal'])
    nt.links.new(noise.outputs[0],skin.inputs['Height'])
    nt.links.new(skin.outputs[0],shader.inputs['Normal'])
    return m

@lru_cache(None)
def clerk_eye(tag,lead=False,submerged=False):
    """The small limbus, radial iris fibres and slightly pink sclera are
    carried by the globe's own polar coordinates at all gaze angles."""
    m=material(tag).copy()
    m.name='山下町 • '+tag
    nt=m.node_tree
    p=nt.nodes.get('Principled BSDF')
    p.inputs['Emission Strength'].default_value=0.
    p.inputs['IOR'].default_value=1.365
    if lead:
        # The cornea and tear film share the same highlight across the
        # limbus. Vary the strength over the spherical surface in the eye
        # coordinates, allowing the moving lids and lashes to shade it.
        attr=nt.nodes.new('ShaderNodeAttribute')
        attr.attribute_name='HeadRest'
        xyz=nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(attr.outputs['Vector'],xyz.inputs[0])
        for key,lo,hi in (('Coat Roughness',.035,.115),('Coat Weight',.84,.58)):
            ramp=nt.nodes.new('ShaderNodeMapRange')
            ramp.inputs['From Min'].default_value=-.037
            ramp.inputs['From Max'].default_value=.037
            ramp.inputs['To Min'].default_value=lo
            ramp.inputs['To Max'].default_value=hi
            nt.links.new(xyz.outputs['X'],ramp.inputs[0])
            nt.links.new(ramp.outputs[0],p.inputs[key])
        p.inputs['Coat Tint'].default_value=(1.,.976,.935,1.)
        p.inputs['Roughness'].default_value=.164 if tag!='sclera' else .202
        # Very shallow ripples in the precorneal film. All three material
        # regions share the same coordinates and their reflections line up.
        stretch=nt.nodes.new('ShaderNodeVectorMath')
        stretch.operation='MULTIPLY'
        stretch.inputs[1].default_value=(185.,217.,627.)
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=1.
        noise.inputs['Detail'].default_value=1.8
        bump=nt.nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.00012
        bump.inputs['Strength'].default_value=.62
        nt.links.new(attr.outputs['Vector'],stretch.inputs[0])
        nt.links.new(stretch.outputs[0],noise.inputs['Vector'])
        nt.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        nt.links.new(bump.outputs[0],p.inputs['Coat Normal'])
    if submerged:
        # The wet reflection comes from the outer surface alone.
        p.inputs['Coat Weight'].default_value=0.
        p.inputs['Specular IOR Level'].default_value=.06
        p.inputs['Roughness'].default_value=.47
    if tag=='pupil':
        return m
    uv=next((n for n in nt.nodes if n.type=='TEX_COORD'),None) or nt.nodes.new('ShaderNodeTexCoord')
    q=nt.nodes.new('ShaderNodeVectorMath')
    q.operation='MULTIPLY'
    q.inputs[1].default_value=(96.,4.8,1.) if tag=='iris' else (37.,9.,1.)
    n=nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value=1.
    n.inputs['Detail'].default_value=3.
    c=nt.nodes.new('ShaderNodeValToRGB')
    low,high=c.color_ramp.elements
    if tag=='iris':
        low.color=(.43,.3,.22,1.)
        high.color=(1.19,1.12,1.,1.)
        colour=p.inputs['Base Color'].links[0].from_socket
        if submerged:
            # A broken radial weave behind the transparent cornea.
            # Leave the pupil untouched. The lighter portions of the
            # fibres are visible where sunlight clears the upper lid.
            q.inputs[1].default_value=(80.,4.1,1.)
            n.inputs['Distortion'].default_value=.13
            low.color=(.448,.33,.263,1.)
            high.color=(1.31,1.264,1.18,1.)
            # Rounded collarette, darker pupillary ruff and broken furrows.
            # Vary their radius on the eye's own surface so the two eyes
            # do not share an identical ring around the pupil.
            field=nt.nodes.new('ShaderNodeAttribute')
            field.attribute_name='HeadRest'
            cells=nt.nodes.new('ShaderNodeTexNoise')
            cells.inputs['Scale'].default_value=536.
            cells.inputs['Detail'].default_value=2.6
            cells.inputs['Roughness'].default_value=.57
            shift=nt.nodes.new('ShaderNodeMapRange')
            shift.inputs['From Min'].default_value=.24
            shift.inputs['From Max'].default_value=.76
            shift.inputs['To Min'].default_value=-.05
            shift.inputs['To Max'].default_value=.05
            radial=nt.nodes.new('ShaderNodeMath')
            radial.operation='ADD'
            line=colour.node.inputs[0]
            nt.links.new(field.outputs['Vector'],cells.inputs['Vector'])
            nt.links.new(cells.outputs[0],shift.inputs[0])
            nt.links.new(shift.outputs[0],radial.inputs[1])
            nt.links.new(line.links[0].from_socket,radial.inputs[0])
            nt.links.new(radial.outputs[0],line)
            ramp=colour.node.color_ramp
            ramp.interpolation='EASE'
            for stop,value in zip(ramp.elements,((.028,.014,.009),(.143,.080,.045),
                                                (.080,.052,.036),(.020,.014,.011))):
                stop.color=(*value,1.)
            for r,value in ((.344,(.031,.019,.011)),(.448,(.096,.047,.026)),
                            (.529,(.082,.039,.024)),(.766,(.091,.054,.033))):
                ramp.elements.new(r).color=(*value,1.)
    else:
        low.color=(.355,.252,.222,1.)
        high.color=(.422,.38,.354,1.)
        # The cornea meets the outer eye through a warm, shaded rim.
        sep=nt.nodes.new('ShaderNodeSeparateXYZ')
        rim=nt.nodes.new('ShaderNodeValToRGB')
        lo,hi=rim.color_ramp.elements
        lo.position=.28
        hi.position=.95
        lo.color=(1.,.99,.98,1.)
        hi.color=(.77,.674,.61,1.)
        nt.links.new(uv.outputs['UV'],sep.inputs[0])
        nt.links.new(sep.outputs['Y'],rim.inputs[0])
        colour=rim.outputs[0]
    low.position,high.position=.28,.7
    mod=nt.nodes.new('ShaderNodeMixRGB')
    mod.blend_type='MULTIPLY'
    mod.inputs[0].default_value=1.
    for a,b in [(uv.outputs['UV'],q.inputs[0]),(q.outputs[0],n.inputs['Vector']),
                (n.outputs[0],c.inputs[0]),(colour,mod.inputs[1]),(c.outputs[0],mod.inputs[2]),
                (mod.outputs[0],p.inputs['Base Color'])]:
        nt.links.new(a,b)
    return m


def cornea():
    """Single optical interface between air and the fluid ahead of the iris."""
    m=clerk_eye('sclera',True).copy()
    m.name='山下町 • corneal surface'
    nt=m.node_tree
    output=nt.nodes.get('Material Output')
    sclera=nt.nodes.get('Principled BSDF')
    lens=nt.nodes.new('ShaderNodeBsdfGlass')
    lens.inputs['IOR'].default_value=1.379
    # The clear and opaque portions share the same tear film, but a
    # thinner irregular layer crosses the transparent centre.
    coat=sclera.inputs['Coat Normal'].links[0].from_node
    film=nt.nodes.new('ShaderNodeBump')
    film.inputs['Strength'].default_value=.33
    film.inputs['Distance'].default_value=.000057
    nt.links.new(coat.inputs['Height'].links[0].from_socket,film.inputs['Height'])
    nt.links.new(film.outputs[0],lens.inputs['Normal'])
    lens.location=(-250,120)
    lens.label='Outer tear film'
    # The wet surface has a single reflection of the street and sky.
    # Use the glass interface's Fresnel response for both the glint and
    # the transmitted view of the iris, with local variation in the film.
    rough=nt.nodes.new('ShaderNodeMapRange')
    rough.label='Tear film thickness'
    rough.location=(-540,140)
    rough.inputs['From Min'].default_value=.24
    rough.inputs['From Max'].default_value=.76
    rough.inputs['To Min'].default_value=.018
    rough.inputs['To Max'].default_value=.045
    nt.links.new(film.inputs['Height'].links[0].from_socket,rough.inputs[0])
    nt.links.new(rough.outputs[0],lens.inputs['Roughness'])
    ray=nt.nodes.new('ShaderNodeLightPath')
    ray.location=(-520,400)
    thin=nt.nodes.new('ShaderNodeBsdfTransparent')
    thin.location=(-250,-110)
    blend=nt.nodes.new('ShaderNodeMixShader')
    # Use thin transmission on direct shadow rays for stable sampling
    # underneath the eyelashes. Camera rays cross the curved interface.
    nt.links.new(ray.outputs['Is Shadow Ray'],blend.inputs[0])
    nt.links.new(lens.outputs[0],blend.inputs[1])
    nt.links.new(thin.outputs[0],blend.inputs[2])
    # The clear cornea grows opaque over the last fraction of a
    # millimetre. The outer edge shares its colour with the sclera.
    uv=next(n for n in nt.nodes if n.type=='TEX_COORD')
    sep=nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uv.outputs['UV'],sep.inputs[0])
    scale=nt.nodes.new('ShaderNodeMapRange')
    scale.interpolation_type='SMOOTHSTEP'
    scale.inputs['From Min'].default_value=-.017
    scale.inputs['From Max'].default_value=.099
    nt.links.new(sep.outputs['Y'],scale.inputs[0])
    rim=nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(scale.outputs[0],rim.inputs[0])
    nt.links.new(blend.outputs[0],rim.inputs[1])
    nt.links.new(sclera.outputs[0],rim.inputs[2])
    nt.links.new(rim.outputs[0],output.inputs['Surface'])
    return m


def globe(side,pts,faces,uv,slots):
    """One closed globe around a recessed, softly corrugated iris."""
    count=72
    iris=.377
    for inner in (True,False):
        angles=([0.,.032,.059,.09,.114,.128,.139,.154,.172,.192,.224,
                 .263,.298,.332,.358,iris,.396,.43,.478,.53,.56] if inner else
                [0.,.032,.059,.09,.114,.135,.16,.192,.225,.263,.298,.332,
                 .363,.396,.43,.478,.53,.673,.844,1.,1.32,1.65,2.1,2.66,pi])
        for j,t in enumerate(angles):
            begin=len(pts)
            pole=t==0. or t==pi
            for k in range(1 if pole else count):
                u=2.*pi*k/count
                r=t/.43
                if inner:
                    # The front of the iris folds into the pupil. Small
                    # crests run radially out to the darker limbal ring.
                    relief=.000068*sin(18.*u+side)*sin(11.*u+t*9.)*sin(pi*min(1.,t/iris))
                    y=-.08025+.00068*r*r+relief+.00021*np.exp(-((t-.128)/.023)**2)
                else:
                    slope=.17+.23*side+.12*cos(2.*u-.62*side)
                    profile=1.+slope*r*r+.103*r*cos(u+.79*side)-.715*r*sin(u)
                    y=-.066-.016*cos(t)-.00103*max(0.,1.-r*r)**2*profile
                angle=t
                if inner:
                    edge=.0024*sin(5.*u+side*1.3)+.0013*cos(9.*u-side*.84)
                    angle+=edge*np.exp(-((t-.128)/.047)**2)*min(1.,t/.108)
                pts.append([side*.0304+.01525*sin(angle)*cos(u),y,.1058+.01465*sin(angle)*sin(u)])
            if j:
                slot=(3 if t<=.128 else 2 if t<=.478 else 1) if inner else (8 if t<=.43 else 1)
                start,width=(0.,iris) if slot in (2,3) else (iris,.512)
                r0,r1=(angles[j-1]-start)/width,(t-start)/width
                for k in range(count):
                    m=(k+1)%count
                    a,b=k/count,(k+1)/count
                    if j==1:
                        face=(previous,begin+k,begin+m)
                        uv.extend([((a+b)*.5,r0),(a,r1),(b,r1)])
                    elif pole:
                        face=(previous+k,begin,previous+m)
                        uv.extend([(a,r0),((a+b)*.5,r1),(b,r0)])
                    else:
                        face=(previous+k,begin+k,begin+m,previous+m)
                        uv.extend([(a,r0),(a,r1),(b,r1),(b,r0)])
                    faces.append(face)
                    slots.append(slot)
            previous=begin


@lru_cache(None)
def street_material(tag,featured=False,lead=False,clerk=False):
    m=material(tag).copy()
    m.name='市街人物 • '+tag
    nt=m.node_tree
    attr=nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_name='StreetPigment'
    bias=nt.nodes.new('ShaderNodeMixRGB')
    bias.blend_type='MULTIPLY'
    bias.inputs[0].default_value=1.
    base=nt.nodes.get('Principled BSDF').inputs['Base Color']
    nt.links.new(base.links[0].from_socket,bias.inputs[1])
    nt.links.new(attr.outputs['Vector'],bias.inputs[2])
    nt.links.new(bias.outputs[0],base)
    if featured:
        clerk_expression.surfacing(m,lead,clerk)
    return m


def street_tone(mesh,source,codes,local,tag):
    # Mean cheek swatches on the six installed atlases in sRGB. Decode
    # before comparing with the linear skin attribute used on the neck.
    medians={'old_asian_male':(.800,.506,.365),'old_asian_female':(.867,.620,.486),
             'middleage_asian_male':(.867,.667,.549),'middleage_asian_female':(.898,.714,.604),
             'young_asian_male':(.835,.657,.553),'young_asian_female':(.910,.733,.616)}
    pigment=np.empty((len(codes),4),'f')
    source.color_attributes['Tint'].data.foreach_get('color',pigment.ravel())
    target=np.median(pigment[codes==10,:3],axis=0)
    gain=next(n for n in material(tag).node_tree.nodes if n.type=='MIX_RGB').inputs[2].default_value
    original=((np.asarray(medians[tag])+.055)/1.055)**2.4 * np.asarray(gain[:3])
    x,y,z=local.T
    join=face_relief.soft((.088-z)/.051)*face_relief.soft((.096+y)/.061)
    balance=np.clip(target/original,.45,1.18)
    factor=1.+(.61+.39*join[:,None])*(balance[None,:]-1.)
    # Light upper cheeks and warmer lower eyelids vary with the expression.
    warm=face_relief.bell(abs(x),.036,.018)*face_relief.bell(z,.091,.014)*face_relief.soft((-y-.05)/.025)
    factor*=1.+warm[:,None]*np.array([.034,-.018,-.02])
    field=mesh.attributes.new('StreetPigment','FLOAT_VECTOR','POINT')
    field.data.foreach_set('vector',factor.astype('f').ravel())


def soften(pts,faces,uv,blink):
    """One Catmull-Clark pass on the exposed skin. Keep the blink delta
    in the same stencil and interpolate UVs independently at atlas seams."""
    values=np.column_stack((pts,blink))
    centre=np.stack([values[face].mean(0) for face in faces])
    owners={}
    corners=[[] for _ in pts]
    for j,face in enumerate(faces):
        for a,b in zip(face,face[1:]+face[:1]):
            owners.setdefault(tuple(sorted((a,b))),[]).append(j)
            corners[a].append(j)
    edges={}
    neighbours=[[] for _ in pts]
    mid=[]
    for (a,b),ids in owners.items():
        neighbours[a].append(b)
        neighbours[b].append(a)
        edges[a,b]=edges[b,a]=len(pts)+len(faces)+len(mid)
        mid.append((values[a]+values[b]+centre[ids].sum(0))/(2+len(ids)))
    smooth=values.copy()
    for i,nb in enumerate(neighbours):
        n=len(nb)
        if n<3 or len(corners[i])!=n:
            continue
        smooth[i]=(centre[corners[i]].mean(0)+values[nb].mean(0)+(n-2)*values[i])/n
    result=np.vstack((smooth,centre,mid))
    quads=[]
    coords=[]
    cursor=0
    for j,face in enumerate(faces):
        n=len(face)
        texels=np.array(uv[cursor:cursor+n])
        cursor+=n
        halves=(texels+np.roll(texels,-1,axis=0))*.5
        avg=texels.mean(0)
        for i,a in enumerate(face):
            quads.append([a,edges[a,face[(i+1)%n]],len(pts)+j,edges[face[i-1],a]])
            coords.extend((texels[i],halves[i],avg,halves[i-1]))
    return result[:,:3].tolist(),quads,coords,result[:,3:]


def alar_margin(pts,faces,uv,blink):
    """An extra smooth ring around the free edge of each nostril.

    Only split the small high-curvature patch.  Connect each new rim
    vertex to both sides of its old edge, with separate atlas texels.
    """
    p=np.asarray(pts)
    x,y,z=p.T*1000.
    near=(np.abs(x)<21.)&(y<-91.)&(np.abs(z-58.6)<6.)
    mesh=np.asarray(faces)
    chosen=near[mesh].any(axis=1)
    ids,part=np.unique(mesh[chosen],return_inverse=True)
    part=part.reshape((-1,4))
    tex=np.asarray(uv).reshape((-1,4,2))
    v,quads,coords,delta=soften(p[ids],part.tolist(),tex[chosen].reshape(-1,2),blink[ids])
    lookup=np.r_[ids,np.arange(len(p),len(p)+len(v)-len(ids))]
    q=lookup[np.asarray(quads)]
    end=np.roll(mesh[chosen],-1,axis=1).ravel()
    mids={(a,b):m for (a,m,_,_),b in zip(q,end)}
    boundary={(b,a):m for (a,b),m in mids.items() if (b,a) not in mids}
    result=np.vstack((p,v[len(ids):]))
    result[ids]=v[:len(ids)]
    delta=np.vstack((blink,delta[len(ids):]))
    # A boundary midpoint has just one neighbour inside the patch.
    # Leave it on the undivided edge of the adjacent polygon.
    for (a,b),m in boundary.items():
        result[m]=(p[a]+p[b])*.5
        delta[m]=(blink[a]+blink[b])*.5
    out=q.tolist()
    for fi in np.flatnonzero(~chosen):
        row=faces[fi]
        if not any((a,b) in boundary for a,b in zip(row,row[1:]+row[:1])):
            out.append(row)
            coords.extend(uv[4*fi:4*fi+4])
            continue
        loop=[]
        for j,(a,b) in enumerate(zip(row,row[1:]+row[:1])):
            loop.append(a)
            coords.append(tex[fi,j])
            if (a,b) in boundary:
                loop.append(boundary[a,b])
                coords.append((tex[fi,j]+tex[fi,(j+1)%4])*.5)
        out.append(loop)
    return result.tolist(),out,coords,delta


def head(female,age,seed,quay=False,loaded=False):
    clerk=seed==clerk_expression.ACTOR and not quay
    carrier=(loaded or seed in clerk_expression.CARRIERS) and not quay
    market=seed in clerk_expression.MARKET and not quay
    featured=clerk or carrier or market
    v,uv,f,g=model(female,age,seed)
    eye=v[g['joint-l-eye']].mean(0)
    chin=v[g['joint-jaw']].mean(0)
    xyz=np.column_stack((v[:,0]*(.0304/eye[0]),-(v[:,2]-eye[2])*.105-.066,(v[:,1]-eye[1])*.106/(eye[1]-chin[1])+.106))
    xyz[:,1]-=.30*np.maximum(0.,xyz[:,1])
    xyz[:,2]-=.16*np.maximum(0.,xyz[:,2]-.151)
    taper=np.clip((.035-xyz[:,2])/.075,0,1)
    xyz[:,0]*=1-.24*taper
    xyz[:,1]*=1-.47*taper*np.clip((xyz[:,1]+.07)/.06,0,1)
    # Slight changes of lip height and nasolabial tension break left-right
    # symmetry without changing the eye and blink landmarks.
    x0,y0,z0=xyz.T.copy()
    mouth=np.exp(-((z0-.044)/.017)**2)*np.clip((-y0-.029)/.05,0,1)
    xyz[:,2]+=mouth*(.00145*np.sin(seed*.77)*np.tanh(65*x0)-.0011*np.cos(seed))
    cheek=np.exp(-((z0-.072)/.025)**2)*np.exp(-((abs(x0)-.033)/.021)**2)
    xyz[:,1]-=.0029*cheek*np.clip((-y0-.019)/.03,0,1)*np.sin(seed*.42)
    if quay:
        # Feather the cut at the base of the head into the animated neck.
        nape=np.clip((.032-xyz[:,2])/.059,0,1)*np.clip((xyz[:,1]+.081)/.06,0,1)
        xyz[:,0]*=1-.18*nape
        xyz[:,1]*=1-.20*nape
        # Bury every low cut edge inside the moving throat even when the
        # head pitches forward. Keep the front of the chin unchanged.
        jaw=np.clip((.020-xyz[:,2])/.038,0,1)*np.clip((xyz[:,1]+.063)/.036,0,1)
        jaw=jaw*jaw*(3-2*jaw)
        xyz[:,0]*=1-.57*jaw
        xyz[:,1]+=(.021-xyz[:,1])*.66*jaw
    if featured:
        clerk_expression.throat(xyz,carrier,seed)
    valid=xyz[:,2]>(-.122 if seed in (67,68,70,71,83) else -.087 if featured else -.028)
    faces=[];pts=[];coords=[];remap={}
    for row in f:
        if not valid[row[0][0]] or any(not valid[a] for a,b in row):continue
        ids=[]
        for a,b in row:
            if a not in remap:
                remap[a]=len(pts);pts.append(xyz[a])
            ids.append(remap[a]);coords.append(uv[b])
        faces.append(ids)
    close=(delta('eye-left-closure')+delta('eye-right-closure'))[list(remap)]
    close=close[:,[0,2,1]]*np.array([.0304/eye[0],-.105,.106/(eye[1]-chin[1])])
    if quay or featured:
        pts,faces,coords,close=soften(pts,faces,coords,close)
    pts=face_relief.relief(np.array(pts),age,seed,quay,female,carrier or market).tolist()
    if clerk or market or loaded:
        # Retain the shaped nose and jaw even on a tight portrait.
        pts,faces,coords,close=soften(pts,faces,coords,close)
        face_relief.refine_skin(pts,faces,seed)
        if clerk:
            pts,faces,coords,close=alar_margin(pts,faces,coords,close)
    if quay:
        face_relief.lift_mouth(pts,faces,age>.56)
    if featured or quay:
        face_relief.fit_lids(pts,close,clerk or market or loaded)
        if clerk:
            face_relief.clerk_lids(pts,close)
        if market and seed in (74,146):
            face_relief.lower_arc(pts,close)
        if market and seed==74:
            # The man with the case lifts his eyes towards his partner.
            # Follow with the lids, retaining their exact closed pose.
            p=np.asarray(pts)
            x,y,z=p.T*1000.
            weight=face_relief.soft((-y-69.)/10.)*face_relief.bell(abs(x),30.,9.8)
            lift=.00175*weight*face_relief.bell(z,104.1,8.6)
            p[:,2]+=lift
            close[:,2]-=lift
            pts=p.tolist()
    slots=[0]*len(faces)
    from mathutils.bvhtree import BVHTree
    bvh=BVHTree.FromPolygons(pts,faces)
    if quay or featured:
        close=face_relief.lashes(pts,faces,coords,slots,close,seed)
        # An upper lid follows the gaze downwards even outside of a blink.
        # The remaining excursion retains a fully closed pose.
        s=np.asarray(pts)
        relaxed=face_relief.relaxed_lids(s[:len(close),0],age,clerk or market or loaded)
        if market and seed==71:
            # Her upper lids cover the top arc of the iris, one a little
            # more than the other. Keep the same end point at closure.
            relaxed+=.118+.012*np.tanh(s[:len(close),0]*74.)
        if market and seed==146:
            relaxed+=.091+.013*np.tanh(s[:len(close),0]*74.)
        pts[:len(close)]=(s[:len(close)]+relaxed[:,None]*close).tolist()
        close*=(1.-relaxed[:,None])
    if quay:
        from lifters import facial_hair
        facial_hair(bvh,pts,faces,coords,slots,seed,age)
    else:
        face_relief.brows(bvh,pts,faces,coords,slots,female,seed)
    # The polar axis of each eyeball looks along local -Y.
    for side in [-1,1]:
        if clerk:
            globe(side,pts,faces,coords,slots)
            continue
        start=len(pts);cnt=36 if quay or featured else 20
        angles=[.0001,.068,.125,.216,.303,.352,.423,.522,.673,.844,1.,1.32,1.65,2.1,2.66,pi-.0001]
        if featured or quay:
            angles=[.0001,.032,.059,.09,.114,.135,.16,.192,.225,.263,.298,.332,.363,.396,.43,.478,.53]+angles[8:]
        for j,t in enumerate(angles):
            if featured or quay:
                # The tear film follows a steeper cornea than the sclera.
                # Its small, bright reflections come from the actual sky.
                cornea=.00103*max(0.,1.-(t/.43)**2)**2
            else:
                cornea=.00041*max(0.,1.-(t/.424)**2)**2
            for k in range(cnt):
                x=2*pi*k/cnt
                surface=cornea
                pts.append([side*.0304+.01525*sin(t)*cos(x),-.066-.016*cos(t)-surface,.1058+.01465*sin(t)*sin(x)])
                if not j:continue
                a=start+(j-1)*cnt+k;b=start+(j-1)*cnt+(k+1)%cnt
                pupil,iris=(.135,.396) if featured or quay else (.125,.352)
                faces.append((a,a+cnt,b+cnt,b));slots.append(3 if t<=pupil else 2 if t<=iris else 1)
                r0,r1=angles[j-1]/iris,t/iris
                if (featured or quay) and t>iris:
                    r0,r1=(angles[j-1]-iris)/.512,(t-iris)/.512
                coords.extend([(k/cnt,r0),(k/cnt,r1),((k+1)/cnt,r1),((k+1)/cnt,r0)])
    if clerk or seed==69:
        clerk_expression.mouth(pts,faces,coords,slots)
    blink=np.zeros_like(pts)
    blink[:len(close)]=close
    return np.array(pts),faces,coords,slots,blink

def coords(block):
    a=np.empty(3*len(block),dtype='f');block.foreach_get('co',a);return a.reshape((-1,3))


def listener(o,seed):
    """Bridge of the other man's nose, in this speaker's bind frame."""
    partner=74 if seed==73 else 73
    other,=(obj for obj in bpy.context.scene.objects if obj.get('actor_id')==partner)
    bpy.context.view_layer.update()
    theta=other['heading']
    height=.0829 if seed==74 else .096
    bridge=np.array(other['chin'])+np.array([.066*sin(theta),-.066*cos(theta),height])
    target=np.asarray(o.matrix_world.inverted()@other.matrix_world)@np.r_[bridge,1.]
    return target[:3]


def adapt(o,seed,female):
    original=o.data
    clerk=seed==clerk_expression.ACTOR and not o.get("freight_head")
    carrier=seed in clerk_expression.CARRIERS and not o.get("freight_head")
    market=seed in clerk_expression.MARKET and not o.get("freight_head")
    featured=clerk or carrier or market
    theta=o['heading']-(.129 if clerk else 0.)
    rot=np.array([[cos(theta),-sin(theta),0],[sin(theta),cos(theta),0],[0,0,1.]])
    chin=np.array(o['chin'])
    orig=coords(original.vertices)
    ids=np.arange(len(orig))
    if 'Head' in o.vertex_groups:
        group=o.vertex_groups['Head']
        ids=np.array([v.index for v in original.vertices if any(g.group==group.index for g in v.groups)])
    skin=np.zeros(len(orig),bool);fabric=np.zeros(len(orig),bool)
    poly=np.empty(len(original.polygons),dtype='i');original.polygons.foreach_get('material_index',poly)
    vids=np.empty(len(original.loops),dtype='i');original.loops.foreach_get('vertex_index',vids)
    counts=np.empty(len(poly),dtype='i');original.polygons.foreach_get('loop_total',counts)
    codes=np.repeat(np.array([int(m.name[:2]) if m.name[:2].isdigit() else 8 for m in original.materials])[poly],counts)
    skin[vids[codes==10]]=True;fabric[vids[codes==8]]=True
    x,y,z=((orig-chin)@rot).T
    brow=fabric&(y<-.059)&(z<.134)&(z>.115)&(abs(x)<.059)
    replace=skin|brow
    if not o.get('freight_head'):
        replace |= groom.old_hair(original,vids)
    # The 1941 portrait records one individual's spectacles, not an issue
    # accessory. Hide the old metal rims with the source face; the visor's
    # hardware is above 0.15 m. Keep the bound head mesh intact.
    framed=seed in spectacles.WEARERS and not o.get('freight_head')
    if framed or (original.shape_keys and original.shape_keys.name.split()[-1]=='police'):
        metal=np.zeros(len(orig),bool)
        metal[vids[codes==6]]=True
        rims=metal&(z>.075)&(z<.14)
        assert rims[ids].any(), o.name
        replace |= rims
    hide=ids[replace[ids]]
    if featured:
        # The extended head now includes a neck. Suppress the old rod
        # without disturbing either the retained suit or hand vertices.
        neck=skin&(z>-.122)&(z<.068)&(np.hypot(x,y)<.114)
        hide=np.union1d(hide,np.flatnonzero(neck))
    assert len(hide)>80, (o.name,len(hide))
    vg=o.vertex_groups.new(name='Replaced skin');vg.add(hide.tolist(),1.,'REPLACE')
    mask=o.modifiers.new('Keep headwear and spectacles','MASK');mask.vertex_group=vg.name;mask.invert_vertex_group=True
    age=[.09,.19,.26,.07,.48,.34,.17,.61,.11,.33,.21][(seed*13)%11]
    quay=bool(o.get('freight_head'))
    if quay:
        # Keep the two principal performers distinct, independent of
        # object ordering. Reuse the installed HM08 age atlases.
        age=.625 if o.name.startswith('東向') else .423
    tag=('young' if age<.24 else 'middleage' if age<.56 else 'old')+'_asian_'+('female' if female else 'male')
    pts,faces,uv,slots,blink=head(female,age,seed,quay=quay)
    covered=bool((z[ids]>.221).any()) if not quay else not o.name.startswith('東向')
    if clerk or seed in (67,69,83,146,173):
        covered=False
    pts,blink,hair,widths,anchors=groom.scalp(pts,faces,uv,slots,blink,seed,female,covered,
          quay or featured or seed in (71,138,140),quay=quay,carrier=carrier or market)
    if framed:
        pts,blink=spectacles.fit(pts,faces,uv,slots,blink,seed)
    local=pts
    # Keep the head-space pigment field fixed when the actor turns.
    verts=np.array([v for face in faces for v in face],dtype='i')
    marker=np.repeat(slots,[len(face) for face in faces])
    eye_ids=np.unique(verts[((marker>=1)&(marker<=3))|((marker==8)&clerk)])
    skin_end=int(verts[marker==0].max())+1
    collar=None
    if seed in (138,140,172,173) and featured:
        # The stand moves with the shoulders. At every keyed pose
        # follow its rim and leave the upper neck free to turn.
        collar=np.flatnonzero(fabric&(z>-.042)&(z<-.021)&(abs(x)<.09)&(abs(y-.014)<.088))
        centre=clerk_expression.collar_centre((orig[collar]-chin)@rot)
        weight=clerk_expression.seat_neck(local,centre)
        lower=np.flatnonzero(weight>0.)
    if quay:
        local[eye_ids]=face_relief.eyes(local,eye_ids,.115,.027 if age>.56 else -.016)
    pts=local@rot.T+chin
    m=bpy.data.meshes.new('HM08 • '+o.name)
    m.from_pydata(pts.tolist(),[],faces)
    m.update();m.shade_smooth()
    for k in (tag,'sclera','iris','pupil','brow','undercoat'):
        if clerk and k in ('iris','pupil'):
            m.materials.append(clerk_eye(k,submerged=True))
        elif (featured or quay) and k in ('sclera','iris','pupil'):
            m.materials.append(clerk_eye(k,clerk or seed in (69,74,138,146,172,173)))
        else:
            m.materials.append(material(k))
    if clerk or seed in (69,74,138,146,172,173):
        m.materials[4]=material('brow hair')
    if clerk or seed==69:
        m.materials.append(material('enamel'))
        m.materials.append(material('tongue'))
    if clerk:
        m.materials.append(cornea())
        m.materials.append(material('facial down'))
    if framed:
        for layer in spectacles.materials():
            m.materials.append(layer)
    m.polygons.foreach_set('material_index',np.asarray(slots,dtype='i'))
    m.uv_layers.new(name='Face atlas').data.foreach_set('uv',np.asarray(uv,dtype='f').ravel())
    face_relief.bind(m,local,skin_end,quay,age>.56)
    if not quay:
        street_tone(m,original,codes,local,tag)
        if featured:
            carrying=carrier or seed in (67,68,70,71,83)
            clerk_expression.complexion(m,local,blink,skin_end,carrying,clerk)
        if clerk or seed in (74,146,172,173):
            clerk_expression.regions(m,local,skin_end,clerk)
        m.materials[0]=street_material(tag,featured,clerk or seed in (74,146,172,173),clerk)
    obj=bpy.data.objects.new('面容 • '+o.name,m)
    o.users_collection[0].objects.link(obj)
    obj.parent=o
    obj['base']='MakeHuman HM08, CC0';obj['actor']=seed
    keys=original.shape_keys
    if keys:
        focus=listener(o,seed) if seed in (73,74) else None
        base=np.c_[orig[ids],np.ones(len(ids))]
        inverse=np.linalg.pinv(base);p=np.c_[pts,np.ones(len(pts))]
        for j,k in enumerate(keys.key_blocks):
            dest=obj.shape_key_add(name=k.name,from_mix=False)
            if j:
                pose=coords(k.data)
                now=pose[ids]
                mat=inverse@now
                assert abs(base@mat-now).max()<.0003
                if focus is None:
                    look=face_relief.street_pose(local,eye_ids,rot,mat,seed)
                else:
                    target=((focus-mat[3])@np.linalg.inv(mat[:3,:3])-chin)@rot
                    look=face_relief.fixate(local,eye_ids,target)
                result=p@mat
                result[eye_ids]+=(look-local[eye_ids])@rot.T@mat[:3,:3]
                if collar is not None:
                    ring=((pose[collar]-mat[3])@np.linalg.inv(mat[:3])-chin)@rot
                    delta=clerk_expression.collar_centre(ring)-centre
                    result[lower]+=weight[lower,None]*(delta@rot.T@mat[:3])
                dest.data.foreach_set('co',result.astype('f').ravel())
        anim=m.shape_keys.animation_data_create();anim.action=keys.animation_data.action
        anim.action_slot=keys.animation_data.action_slot
    elif o.get("freight_head"):
        obj.shape_key_add(name="Rest",from_mix=False)
        k=obj.shape_key_add(name="Blink",from_mix=False)
        k.data.foreach_set('co',(pts+.92*blink@rot.T).astype('f').ravel())
        for t in ([1000,1076] if seed%2 else [1033,1105]):
            for frame,val in [(t-2,0.),(t,1.),(t+1,.77),(t+3,0.)]:
                k.value=val;k.keyframe_insert('value',frame=frame)
        face_relief.animate(obj,pts,eye_ids,age>.56)
        body=bpy.data.objects[o.name.split('・')[0]]
        face_relief.throat_fit(obj,body,local,skin_end)
    if featured:
        clerk_expression.bind(obj,local,blink,eye_ids,skin_end,anchors)
    groom.bind(obj,hair@rot.T+chin,widths,anchors,age>.47)
    return obj

def apply(s):
    people=[o for o in s.objects if 'chin' in o and 'dock_id' not in o]
    people.extend(o for o in s.objects if 'dock_id' in o)
    for i,o in enumerate(people):
        female=bool(o.data.shape_keys and o.data.shape_keys.name.split()[-1] in ('lady','kimono'))
        adapt(o,o.get('actor_id',o.get('dock_id',i+150)),female)
    s.frame_set(s.frame_current)
    groom.finish(s)
    print('Recast portraits:',len(people),flush=True)
