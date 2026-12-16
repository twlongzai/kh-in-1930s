"""Fit strand hair to the actual surface of each moving HM08 skull in head space."""
import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from functools import lru_cache

TAU = np.pi * 2
HAIR = ('241f1d','201f1c','302720','2c2823')


def old_hair(m, vids):
    """Only remove the original four hair swatches, not similarly dark visors."""
    col = m.color_attributes.get('Tint')
    if not col or col.domain != 'CORNER':
        raise ValueError(f'{m.name} needs the original corner tints')
    rgb = np.empty((len(vids),4),'f')
    col.data.foreach_get('color_srgb',rgb.ravel())
    ids = np.rint(rgb[:,:3]*255).astype('i') @ np.array([65536,256,1])
    mask = np.zeros(len(m.vertices),bool)
    mask[vids[np.isin(ids,[int(c,16) for c in HAIR])]] = True
    return mask


@lru_cache(None)
def fibre_material(salt):
    mat = bpy.data.materials.new('髮絲・'+('鬢角' if salt else '烏髮'))
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    info = nt.nodes.new('ShaderNodeHairInfo')
    shader = nt.nodes.new('ShaderNodeBsdfHairPrincipled')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    info.location = (-620,0)
    ramp.location = (-410,0)
    out.location = (320,0)
    c = ramp.color_ramp
    c.elements[0].color = (.0042,.0039,.0041,1.)
    c.elements[1].color = (.063,.055,.047,1.) if salt else (.032,.021,.015,1.)
    c.elements.new(.94 if salt else .76).color = (.014,.011,.009,1.)
    shader.parametrization = 'COLOR'
    shader.inputs['Roughness'].default_value = .481
    if shader.inputs.get('Radial Roughness'):
        shader.inputs['Radial Roughness'].default_value = .575
    nt.links.new(info.outputs['Random'],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs[0],shader.inputs['Color'])
    nt.links.new(shader.outputs[0],out.inputs['Surface'])
    return mat


def trim_curls(strand,u,tree):
    """Relax the combed ends where the scalp grid runs over the ear."""
    delta=np.diff(strand,axis=1)
    delta/=np.maximum(np.linalg.norm(delta,axis=2,keepdims=True),1.e-8)
    turn=np.sum(delta[:,1:]*delta[:,:-1],axis=2)
    x,y,z=strand.transpose(2,0,1)
    rim=((np.abs(x)>.043)&(y>-.047)&(z<.148)).any(axis=1)
    flip=turn<-.035
    mask=rim|flip.any(axis=1)
    paths=strand[mask]
    # Stop at the first reversal and refit the shortened lock using a
    # Bezier curve. No root is displaced, even for the very shortest hair.
    stop=np.where(flip.any(axis=1),flip.argmax(axis=1)+1,7)[mask,None]
    t=stop*u
    j=np.minimum(t.astype(int),6)
    v=(t-j)[:,:,None]
    i=np.arange(len(paths))[:,None]
    control=(1.-v)*paths[i,j]+v*paths[i,j+1]
    coeff=np.array((1,7,21,35,35,21,7,1))
    powers=np.arange(8)
    basis=coeff*u.T**powers*(1.-u.T)**(7-powers)
    curves=basis@control
    # The isolated long ends at the back follow the nape above the
    # collar. Leave the shorter, individually modelled neck hairs alone.
    x,y,z=curves.transpose(2,0,1)
    low=.044+.016*np.minimum(1.,(x/.062)**2)
    weight=np.clip((y-.021)/.021,.0,1.)
    curves[:,:,2]+=.86*u*weight*np.maximum(.0,low-z)
    # The ends in front of and below the ear are short enough to stay
    # close to the skin. Limit their lift along the surface normal while
    # keeping the original lengthwise variation and every hair root.
    temple=np.clip((np.abs(x)-.058)/.014,.0,1.)*np.clip((.153-z)/.028,.0,1.)
    temple*=np.clip((y+.052)/.024,.0,1.)*np.clip((.018-y)/.030,.0,1.)
    nape=np.clip((.093-z)/.028,.0,1.)*np.clip((y-.019)/.017,.0,1.)
    pressure=np.maximum(temple,nape)*np.clip(u/.26,.0,1.)
    for i,j in zip(*np.nonzero(pressure)):
        tip=curves[i,j]
        hit,normal,_,h=tree.find_nearest(tip)
        if h>.0014 and np.dot(tip-hit,normal)>0.:
            stop=.0014+.00193*np.tanh((h-.0014)/.00193)
            curves[i,j]-=pressure[i,j]*(1.-stop/h)*(tip-hit)
    strand[mask]=basis@curves
    # At the lower edge a very short free end may turn back into the
    # smoothed shaft. Continue along its last tangent for at most 0.44 mm.
    for j in range(1,strand.shape[1]-1):
        before=strand[:,j]-strand[:,j-1]
        after=strand[:,j+1]-strand[:,j]
        reverse=np.sum(before*after,axis=1)<0.
        step=before[reverse]
        length=np.linalg.norm(step,axis=1,keepdims=True)
        strand[reverse,j+1]=strand[reverse,j]+step*np.minimum(.49,.00044/np.maximum(1.e-8,length))


def scalp(vertices, faces, uv, slots, blink, seed, female, covered, close, quay=False,carrier=False):
    skin = [p for p,material in zip(faces,slots) if material == 0]
    clerk = seed in (69,141,146,173) and not quay
    market_clerk = seed==69 and not quay
    tree = BVHTree.FromPolygons(vertices,skin)
    rng = np.random.default_rng(4231+seed)
    # Longitudes about the crown, positive Y at the nape. Trace inwards to
    # avoid catching the inside of the mouth. The cut rises around the ears.
    n, k = (152,40) if close else (88,23)
    def edge(a):
        front = -np.sin(a)
        recession = .007*(seed%3) * np.maximum(0.,front)**2
        ear = .024*np.maximum(0.,np.cos(2*a-.13))**11
        temple = .012*np.maximum(0.,np.cos(2*a+np.sign(np.cos(a))*.77))**17
        # Recede in front of the ear, not over the concha. One side of the
        # clerk's part is combed back, the other falls loosely on the temple.
        if quay or clerk or carrier:
            # The back edge of the old radial patch grew on the helix.
            # Move the arc across the entire ear before descending at
            # the back, avoiding a dark straight line over the temple.
            ear *= .38
            temple *= .42
            if seed==173 and not quay:
                recession += (.005-.0058*np.cos(a)+.0036*np.sin(5.*a-.13))*np.maximum(front,0.)
                recession += .0053*np.maximum(0.,np.cos(2*a+.98))**8
            elif market_clerk:
                recession += (.004-.005*np.cos(a)+.0024*np.sin(4.*a-.2))*np.maximum(front,0.)
                recession += .0048*np.maximum(0.,np.cos(2*a-1.69))**8
            elif clerk:
                recession += (.0075*np.cos(a)+.005*np.sin(a*5.+.6))*np.maximum(front,0.)
                recession += .0072*np.maximum(0.,np.cos(2*a+1.72))**8
        edge=.097+.053*front+.013*np.maximum(0.,front)**4+ear-temple+recession
        if quay or clerk or carrier:
            y=.084*np.sin(a)-.005
            arc=.134-43.*(y-.001)**2
            edge=np.maximum(edge,arc)
        return edge+.0019*np.sin(a*11+seed)+.0016*np.cos(a*19)+.0011*np.sin(a*37+seed)
    a = np.arange(n)*TAU/n
    start = np.arcsin(np.clip((edge(a)-.125)/.092,-.99,.99))
    theta = np.linspace(0,1,k)[:,None]
    v = start+(1.565-start)*theta
    radial = np.stack((np.cos(a)*np.cos(v)*.079,np.sin(a)*np.cos(v)*.087,np.sin(v)*.087),axis=-1)
    origin = np.array((0.,-.005,.125))
    grid = np.empty_like(radial)
    for j in range(k):
        for i in range(n):
            d = radial[j,i]
            p = tree.ray_cast(origin+1.85*d,-d)[0]
            grid[j,i] = p[:] if p is not None else origin+d
    if carrier or clerk or quay:
        # Rays from the crown can follow the concavity beneath the occiput
        # all the way to the shirt, forming a long triangular lock. Walk
        # the nape with horizontal sections and fade into the crown rays.
        stop=k//3
        for i in np.flatnonzero(np.sin(a)>.46):
            u=a[i]
            mix=np.clip((np.sin(u)-.46)/.30,0.,1.)
            mix=mix*mix*(3.-2.*mix)
            baseline=(.044+.017*np.cos(u)**2+.0027*np.cos(8*u+seed)+
                      .002*np.sin(15*u-.37*seed)+.0013*np.cos(34*u+seed))
            if seed in (67,68,70,83):
                baseline+=.0026*np.cos(u*6.3+seed)-.0031
            if quay:
                baseline+=.0031
            d=np.array((.079*np.cos(u),.087*np.sin(u),0.))
            for j in range(stop):
                v=j/stop
                z=(1.-v)*baseline+v*grid[stop,i,2]
                centre=np.array((0.,-.005,z))
                hit=tree.ray_cast(centre+1.9*d,-d)[0]
                if hit is not None:
                    grid[j,i]+=mix*(np.array(hit)-grid[j,i])
    # Smooth the surface field, especially around the ears. Skin itself
    # retains its outline. Higher locks give a swept, asymmetric part.
    for _ in range(3):
        grid = (.5*grid+.25*(np.roll(grid,1,1)+np.roll(grid,-1,1)))
    norm = grid-origin
    norm /= np.linalg.norm(norm,axis=-1,keepdims=True)
    part = (1 if seed%2 else -1)*(.026+.006*(seed%3))
    if market_clerk:
        part=-.031
    elif seed==173 and not quay:
        part=.023
    dash = np.exp(-((grid[:,:,0]-part)/.007)**2)*np.maximum(-np.sin(a),0.)
    swept = np.maximum(-np.sin(a),0.) * np.sin(np.pi*theta)**1.2
    bulk = (.0034 + (.004 if covered else .010)*swept + (.002 if covered else .005)*theta
            + .0011*np.sin(17*a+6*theta+seed)*np.sin(np.pi*theta) - .0022*dash)
    # Swept ridges lift the silhouette off centre. A furrow follows the
    # chosen parting and grows shallower as it approaches the back.
    fall=np.exp(-((grid[:,:,0]+.019*np.sign(part))/.041)**2)
    bulk+=fall*swept*(.004 if covered else .011)
    bulk+=.0015*np.sin(a*9+theta*4)*swept-.0018*dash
    if market_clerk:
        bulk-=.0076*fall*swept+.0044*swept
        bulk+=.0014*np.sin(7*a+4*theta)*swept
        bulk-=.0018*np.maximum(0.,np.cos(2*a))**2
    elif seed in (67,83) and not quay:
        bulk-=.0106*fall*swept+.0074*swept+.0021*theta
    elif clerk:
        # A broken ridge, offset from the face centre. Keep the sides
        # close-cropped while lifting the longer hair over the part.
        bulk-=.0081*fall*swept+.0052*swept+.0004*dash
        bulk-=.0019*np.exp(-((grid[:,:,0]-.003)/.016)**2)*swept
        bulk+=.0013*np.cos(9*a+3*theta+.7)*swept
        bulk-=.00245*np.maximum(0.,np.cos(2*a))**2
    if female:
        bulk += np.maximum(np.sin(a),0.)*(.015 if covered else .027)*np.sin(np.pi*theta)
    if quay and not covered:
        bulk+=.0017*np.sin(a*11.+11.7*theta+2*np.cos(a*2))*swept
        bulk-=.0017*theta
    # Fade the backing just inside the skin. The edge comes from actual
    # short hairs, not the bottom polygon ring of a black cap.
    taper = np.minimum(1.,theta*6)
    base = grid+norm*(bulk*taper-.00055*(1-taper))[:,:,None]
    base[0] = grid[0]-.0013*norm[0]
    offset = len(vertices)
    for j in range(1,k):
        for i in range(n):
            h = offset+(j-1)*n
            r,q = h+i,h+(i+1)%n
            faces.append((r,q,q+n,r+n))
            slots.append(5)
            uv.extend(((i/n,(j-1)/k),((i+1)/n,(j-1)/k),((i+1)/n,j/k),(i/n,j/k)))
    faces.append(tuple(range(offset+n*(k-1),offset+n*k)))
    slots.append(5)
    uv.extend([(.5,1.)]*n)
    vertices = np.vstack((vertices,base.reshape(-1,3)))
    blink = np.vstack((blink,np.zeros((n*k,3))))
    # Distribute families of tapered fibres. Each family shares a direction
    # and arch, with separate lateral drift, curl, root and tip length.
    groups = 2760 if clerk else 2250 if close else (420 if covered else 700)
    per = 10 if close else 6
    count = groups*per
    def family(low,high):
        return np.repeat(rng.uniform(low,high,(groups,1)),per,0)
    def scatter(amount):
        return rng.normal(0,amount,(count,1))
    a0 = family(0,TAU) + scatter(.016)
    t0 = np.clip(family(.025,.99)+scatter(.025),.004,1.)
    down = rng.random((count,1)) < .23
    t0 = np.where(down,rng.uniform(.006,.155,(count,1)),t0)
    u = np.linspace(0.,1.,8)[None,:]
    front = np.maximum(-np.sin(a0),0.)
    short = .78 if covered else 1.
    length = (family(.125,.36)+scatter(.025))*short
    flow = np.tanh((part-.078*np.cos(a0))/.012)
    if seed==141 and not quay:
        # Most short hairs rise in the same sweep as the longer locks.
        # Leave a few fine irregular ends falling onto the forehead.
        low=(front>.68)&down
        split=np.exp(-((.078*np.cos(a0)-part)/.021)**2)
        combed=low&(np.random.default_rng(4103+seed).random(low.shape)<.545+.21*split)
        down&=~combed
        t0=np.where(combed,.005+.24*t0,t0)
    if clerk or seed in (67,83):
        # Eject the two banks of hair away from the parting. Gathering
        # their tips toward it would produce a bun in the silhouette.
        flow = -flow
    t = t0 - length*u
    # Flip the front section away from the forehead, across the part.
    comb = (front>.66) & (t0<.66)
    t = np.where(comb,t0+length*u,t)
    t = np.where(down,t0-(t0+family(.012,.116))*u,t)
    turn = family(-.27,.23) + front*flow*short*.42 + .17*family(-1.,1.)*t0
    if clerk:
        # Individual families follow similar sweeping paths, falling
        # away from the part. Keep the short front roots irregular.
        turn += np.where(comb,front*flow*.145,0.)
    turn = np.where(down,.35*turn,turn)
    a = (a0+turn*u+(family(-.08,.08)+scatter(.018))*np.sin(u*np.pi)+
         scatter(.012)*np.sin(u*5.8))*n/TAU
    def lookup(field):
        j = np.clip(t*(k-1),0.,k-1.001)
        i = np.floor(a).astype(int)
        x = (a-i)[:,:,None]
        y = (j-j.astype(int))[:,:,None]
        j = j.astype(int)
        return ((field[j,i%n]*(1-x)+field[j,(i+1)%n]*x)*(1-y)+
                (field[j+1,i%n]*(1-x)+field[j+1,(i+1)%n]*x)*y)
    # Follow rather than flatten the lower hairline. Free ends break the
    # silhouette under the towel, on the nape and in front of the ear.
    tip = np.minimum(0.,t)
    strand = lookup(base)
    lift = family(.001,.0047)+scatter(.00065)
    loose = rng.random((count,1))<(.093 if close else .046)
    if seed==141 and not quay:
        loose&=(front<.68)|(t0>.135)
    lift += loose*(.005+scatter(.0016))
    lift = np.where(down,.78*lift,lift)
    if clerk:
        lift*=1.-.28*front*t0
    h = -.0011*(1-u)**4 + lift*np.sin(u*np.pi) + (.00054+scatter(.0006))*u
    h += loose*.004*u**2
    strand += lookup(norm)*(h+np.where(down,.0013*u,0.))[:,:,None]
    strand[:,:,2] += (.049+scatter(.031))*tip
    # A few short, individually curling ends break the part and temple.
    strand[:,:,0] += loose*scatter(.002)*u
    strand[:,:,1] += loose*scatter(.002)*np.sin(4.8*u)
    if quay or clerk or carrier:
        # Direct stray fibres above the ear instead of allowing a line
        # of hair to run through the helix into the opening of the ear.
        dist=np.maximum(0.,1.-((strand[:,:,1]-.005)/.023)**2)
        strand[:,:,2]+=dist**2*np.maximum(.131-strand[:,:,2],0.)*.94
        if clerk:
            # Avoid a hard rectangular crop over the ear. A narrow band
            # of short fibres follows the helix without reaching its rim.
            rim=np.exp(-((strand[:,:,1]-.004)/.020)**2)
            strand[:,:,2]-=rim*np.exp(-((strand[:,:,2]-.136)/.020)**2)*u*(.004+scatter(.0035))
    if seed==141 and not quay:
        trim_curls(strand,u,tree)
    strands = strand.reshape(-1,3)
    r = rng.uniform(.000036,.000081,(count,1))*(.92 if close else 1.25)
    radius = (r*(1-.89*u**1.65)).ravel()
    if quay or clerk or carrier:
        # Bunch the short hair below the towel/hat into split tapered locks.
        # Each sideburn grows from the scalp, passes in front of the ear
        # and curves back towards the lobe. Reduce density at the edge.
        tips=[]
        widths=[]
        # Broken families of finer, short terminal hairs soften the
        # nape without changing the shadow or opacity of the neck.
        for _ in range(197):
            az=rng.uniform(.66,2.48)
            i=int(round(az*n/TAU))
            edge_z=grid[0,i,2]
            length=rng.uniform(.008,.022)
            drift=rng.uniform(-.052,.058)
            for _ in range(6):
                t=u.ravel()
                angle=az+rng.normal(0.,.013)+drift*t+rng.uniform(-.022,.026)*np.sin(t*np.pi)
                z=edge_z+rng.uniform(.004,.013)-(length+rng.uniform(-.003,.004))*t
                path=[]
                lift=rng.uniform(.00066,.0028)
                for j,phi in enumerate(angle):
                    normal=np.array((np.cos(phi),np.sin(phi),0.))
                    axis=np.array((0.,-.005,z[j]))
                    hit=tree.ray_cast(axis+.15*normal,-normal)[0]
                    if hit is None:
                        break
                    h=-.00044+.00128*t[j]+lift*np.sin(np.pi*t[j])
                    path.append(np.array(hit)+h*normal)
                if len(path)==len(t):
                    tips.append(np.array(path))
                    widths.append(rng.uniform(.000026,.000054)*(1.-.94*u**1.3))
        for side in (-1,1):
            for _ in range(39):
                y0=rng.triangular(-.056,-.039,-.029)
                z0=rng.uniform(.125,.142)
                z1=.093+.018*((y0+.037)/.021)**2+rng.uniform(-.004,.016)
                yy=min(-.025,y0+rng.uniform(-.003,.012))
                a=tree.ray_cast((side*.14,y0,z0),(-side,0,0))[0]
                b=tree.ray_cast((side*.14,yy,z1),(-side,0,0))[0]
                if not a or not b:
                    continue
                d=b-a
                for _ in range(8):
                    t=u.T*rng.uniform(.73,1.19)
                    p=np.array(a)[None,:]+t*np.array(d)[None,:]
                    p[:,0]+=side*(-.0009+.0027*t[:,0]+rng.uniform(.001,.0041)*np.sin(np.pi*t[:,0]))
                    p[:,1]+=rng.normal(0,.0016)+rng.uniform(-.003,.002)*t[:,0]
                    p[:,1]+=rng.uniform(-.003,.002)*np.sin(np.pi*t[:,0])
                    p[:,2]+=rng.normal(0,.0023)+rng.uniform(-.003,.004)*t[:,0]
                    tips.append(p)
                    widths.append(rng.uniform(.000031,.000057)*(1.-.939*u**1.28))
        if clerk:
            # Split, tapered forelocks descend from the swept hair and
            # arc over the irregular skin boundary. Avoid a uniform fringe.
            for _ in range(63 if market_clerk else 87):
                x0=rng.uniform(-.055,.048)
                z0=.179-.025*(x0/.061)**2+rng.uniform(-.003,.010)
                sign=1. if x0>part else -1.
                x1=x0+sign*rng.uniform(.006,.019)
                z1=z0-rng.uniform(.009,.032)
                if seed==141:
                    z1=z0-(z0-z1)*(.76+.12*np.cos(453.*x0))
                    x1+=.0017*sign
                a=tree.ray_cast((x0,-.17,z0),(0,1,0))[0]
                b=tree.ray_cast((x1,-.17,z1),(0,1,0))[0]
                if not a or not b or min(a.y,b.y)>-.03:
                    continue
                for _ in range(12):
                    t=u.T*rng.uniform(.91,1.12)
                    p=np.asarray(a)+t*np.asarray(b-a)
                    p[:,0]+=rng.normal(0.,.001)+rng.uniform(-.004,.004)*np.sin(t[:,0]*np.pi)
                    p[:,2]+=rng.normal(.0,.0015)+.004*np.sin(np.pi*t[:,0])
                    # Follow the convex forehead, including the receding
                    # temple, so each tip comes out of the hairline.
                    for j,(x,_,z) in enumerate(p):
                        hit=tree.ray_cast((x,-.17,z),(0,1,0))[0]
                        if hit is not None:
                            p[j,1]=hit.y
                    p[:,1]+=.0005-.0021*t[:,0]-rng.uniform(.002,.0062)*np.sin(np.pi*t[:,0])
                    if seed==141:
                        # Soften the bend in strands emerging from the
                        # temple. Preserve the attachment and free ends.
                        for j in range(2):
                            p[1:-1]=.25*(p[:-2]+2.*p[1:-1]+p[2:])
                    tips.append(p)
                    widths.append(rng.uniform(.000034,.000058)*(1.-.92*u**1.6))
        if quay and not covered:
            # A few flyaways on the upper edge of the headcloth. Start
            # behind the hairline and turn over the fabric in small groups.
            for _ in range(36):
                a=rng.uniform(-1.18,1.18)
                height=rng.uniform(.188,.199)
                d=rng.uniform(-.018,.011)
                length=rng.uniform(.016,.025)
                for _ in range(9):
                    t=u.ravel()
                    b=a+rng.normal(0,.017)+t*(d+rng.normal(0,.0034))/.088
                    r=.746+.26*t+.037*np.sin(np.pi*t)+rng.normal(0,.014)
                    z=height-(length+rng.uniform(-.003,.004))*t+.002*np.sin(np.pi*t)
                    tips.append(np.column_stack((r*.089*np.sin(b),-r*.105*np.cos(b),z)))
                    widths.append(rng.uniform(.000034,.000069)*(1.-.91*u**1.7))
        strands=np.vstack((strands,np.vstack(tips)))
        radius=np.r_[radius,np.vstack(widths).ravel()]
    # Three scalp vertices in a rigid area of the cranium. No reference
    # to eyelids, ears or jaw is needed to carry hair during a blink.
    anchors = [offset+n*(k//2)+i for i in (0,n//4,n//2)]
    return vertices,blink,strands,radius,anchors


def bind(face, strands, radius, anchors, grey):
    data = bpy.data.hair_curves.new('毛流・'+face.name)
    data.add_curves([8]*(len(strands)//8))
    data.attributes['position'].data.foreach_set('vector',strands.astype('f').ravel())
    data.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',radius.astype('f'))
    data.materials.append(fibre_material(grey))
    ob = bpy.data.objects.new('髮束・'+face.name,data)
    face.users_collection[0].objects.link(ob)
    ob.parent = face
    ob.parent_type = 'VERTEX_3'
    ob.parent_vertices = anchors
    ob['scalp_binding'] = True
    ob['root_count'] = len(strands)//8
    return ob


def triangle(pts):
    a,b,c = pts
    x = b-a
    z = x.cross(c-a)
    x.normalize()
    z.normalize()
    return Matrix((x,z.cross(x),z)).transposed().to_4x4()


def finish(scene):
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    pending = []
    for ob in scene.objects:
        if not ob.get('scalp_binding'):
            continue
        face = ob.parent
        posed = face.evaluated_get(graph)
        idx = ob.parent_vertices[:]
        base = [face.data.vertices[i].co.copy() for i in idx]
        now = [posed.data.vertices[i].co.copy() for i in idx]
        T = triangle(now) @ triangle(base).inverted()
        T.translation = now[0] - T @ base[0]
        pending.append((ob,ob.matrix_world.inverted() @ posed.matrix_world @ T))
    for ob,adjust in pending:
        ob.matrix_parent_inverse = adjust
    print('Grooms bound',len(pending),sum(o['root_count'] for o,_ in pending),flush=True)
