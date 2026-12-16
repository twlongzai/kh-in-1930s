"""Local workwear, hair and weathered skin for the two quay actors and porter.

All dimensions in metres. Pigment coordinates travel with the rest mesh
so that leaning, stepping and grips do not slide through the textures.
"""
from math import sin, cos, pi
from random import Random

import bpy
import numpy as np

TAU=2*pi


def _brim(geo, rng):
    # The postcard supplies a broad brim, not the weave or crown profile.
    # Leave an actual hollow inside. The underside of the crown clears HM08.
    def point(theta,rx,ry,z):
        a=theta
        edge=max(0.,(rx-.096)/.104)
        runout=.0023*sin(3*a+.2)+.0016*sin(7*a-1.4)+.0006*sin(16*a)
        droop=edge*(.009*sin(2*a+.55)+.004*cos(3*a-.7)+.002*sin(6*a))
        return ((rx+runout)*cos(a),.002+(ry+runout)*sin(a),z+droop+.002*cos(a-.42))

    # From the inner roof out to the rounded rim, up over the crown.
    sections=[(.03,.04,.254),(.081,.095,.239),(.095,.112,.190),
              (.119,.132,.182),(.158,.168,.172),(.196,.202,.161),
              (.199,.205,.161),(.201,.207,.163),(.200,.206,.165),
              (.196,.202,.166),(.158,.168,.176),(.119,.132,.186),
              (.107,.123,.190),(.103,.120,.196),(.101,.118,.204),
              (.090,.105,.239),(.083,.095,.252),(.067,.080,.261),
              (.050,.059,.265),(.028,.032,.264),(.014,.017,.263)]
    n=112
    rings=[[point(TAU*j/n,*profile) for j in range(n)] for profile in sections]
    for i,(A,B) in enumerate(zip(rings,rings[1:])):
        for j in range(n):
            geo.quad(A[j-1],A[j],B[j],B[j-1],('9c733b' if i<7 else 'b58d4f'),'straw')
    geo.poly(rings[0][::-1],'906c3c','straw')
    geo.poly(rings[-1],'b58d4f','straw')
    # Bound edge and slightly different weights of warp; no floating parts.
    for j in range(n):
        geo.rod(rings[7][j-1],rings[7][j],.0032,'80542b','straw',7)
        if j%2:
            for k in (8,9,10,11,12,16,17,18):
                geo.rod(rings[k][j],rings[k+1][j],.0008,'bd9959','straw',5)
    # Follow the actual crown rather than passing a rigid hoop through
    # the changing radius. Alternate over and under individual warp strips.
    levels=[(k,(j+.5)/count) for k,count in ((13,4),(14,16),(15,7)) for j in range(count)]
    stakes=[rings[13][j] for j in range(0,n,2)]
    fibre=Random(1240)
    colours=[fibre.choice(('ac8243','b18a4e','c09958','b3904a')) for _ in stakes]
    def profile(k,u):
        return [a+(b-a)*u for a,b in zip(sections[k],sections[k+1])]
    for j,(lo,u) in enumerate(levels):
        picks=[]
        for i in range(n):
            a=TAU*i/n
            # Evaluate the radius at the displaced height. A wandering
            # strand must still sit on the crown when the slope changes.
            dz=.00141*sin(4*a+j*.17)+.00072*sin(11*a-j*.14)+.00033*sin(23*a)
            k=lo
            z=profile(lo,u)[2]+dz
            if k<15 and z>sections[k+1][2]:k+=1
            if k>13 and z<sections[k][2]:k-=1
            rx,ry,h=profile(k,(z-sections[k][2])/(sections[k+1][2]-sections[k][2]))
            over=cos(.5*pi*i+j*pi)
            displacement=.00122+.00020*sin(9*a+.09*j)
            lift=displacement+.00059*over
            picks.append(point(a,rx+lift,ry+lift,h))
            if i%2==0:
                lift=displacement-.00059*over
                stake=point(a,rx+lift,ry+lift,h)
                t=i//2
                geo.rod(stakes[t],stake,.00064,colours[t],'straw',5)
                stakes[t]=stake
        for i in range(n):
            geo.rod(picks[i-1],picks[i],.00087+.00013*cos(j+i*.49),
                    rng.choice(('ae864d','a77b41','b89152','997040')),'straw',5)
    for i,p in enumerate(stakes):
        geo.rod(p,rings[16][2*i],.00064,colours[i],'straw',5)
    # Packed circumferential strands over the radial strips, slightly
    # uneven where they turn up near the crown.
    for i in range(21):
        u=(i+.5)/21
        woven=[]
        for j in range(n):
            angle=TAU*j/n
            radius=.118+.080*u
            z=.186-.020*u+.0008*cos(39*angle+.9*i)
            woven.append(point(angle,radius,radius+.013-.007*u,z))
        color=rng.choice(('987346','805c30','a97d43','98743b'))
        for j in range(n):
            geo.rod(woven[j-1],woven[j],.00094,color,'straw',4)
    # Bring the warp and fill all the way into the turned-down root of
    # the brim. These rows follow the actual profile between sections 11
    # and 13. Continue the underside towards the shaded opening too.
    rim=Random(81241)
    for lo,hi,rows,top in ((11,12,5,True),(12,13,4,True),
                            (2,3,7,False),(3,4,10,False),(4,5,10,False)):
        for row in range(rows):
            u=(row+.5)/rows
            rx,ry,z=(a+(b-a)*u for a,b in zip(sections[lo],sections[hi]))
            strand=[]
            for j in range(n):
                t=TAU*j/n
                shift=.00085+.00029*sin(t*13+row*.68)+.00035*cos(t*19.5+row*pi)
                offset=.00042 if top else 0.
                strand.append(point(t,rx+offset,ry+offset,z+(1 if top else -1)*shift))
            for j in range(n):
                shade=rim.choice(('a3783a','ae8547','946733','b99156') if top else
                                 ('795327','9e763e','88652e','98723e'))
                geo.rod(strand[j-1],strand[j],.00079,shade,'straw',5)
    for j in range(96):
        t=TAU*j/96
        for lo in range(9,14):
            a=point(t,*sections[lo])
            b=point(t+.009*sin(j*.41),*sections[lo+1])
            geo.rod(a,b,.00068,('ae874b','c0955a','a0713b')[j%3],'straw',5)
    # Follow the top of the crown with diminishing concentric picks.
    # Slightly shift alternate crossings so that the centre catches light.
    straw=Random(4711)
    for row in range(22):
        t=16.+(row+.5)*4./22.
        lo=int(t)
        rx,ry,z=(a+(b-a)*(t-lo) for a,b in zip(sections[lo],sections[lo+1]))
        samples=[point(TAU*j/n,rx,ry,z+.00057+.00031*cos(pi*(row+j/2))) for j in range(n)]
        for j in range(n):
            geo.rod(samples[j-1],samples[j],.00068,straw.choice(('b69056','a87c46','bd9359')),'straw',4)
    # The crown is finished with a spiral over a dozen tucked spokes.
    # Approach the same offset centre as the smallest outer coils.
    def heart(a,u,lift):
        pin=point(a,.014,.017,.263)
        return (u*pin[0],.002+u*(pin[1]-.002),.2647+u*(pin[2]-.263)+lift-.00052*u)
    for spoke in range(12):
        t=spoke*TAU/12
        geo.rod(heart(t,.036,.00017),heart(t,1.04,.00039),.00078,
                straw.choice(('b98f52','a67741','b98e4b')),'straw',5)
    last=heart(0.,.023,.00059)
    for j in range(1,337):
        a=TAU*j/42
        u=.022+j*.00308
        q=heart(a,u,.00081+.00039*cos(6*a+pi*u*8))
        geo.rod(last,q,.00094,straw.choice(('bd9655','aa7e47','ae8045')),'straw',6)
        last=q
    for _ in range(45):
        a=rng.uniform(0,TAU)
        q=point(a,.201,.207,.163)
        length=rng.uniform(.0015,.008)
        direction=a+rng.uniform(-.62,.62)
        geo.rod(q,(q[0]+length*cos(direction),q[1]+length*sin(direction),
                   q[2]-rng.uniform(0,.004)),.00045,'9e783d','straw',4,.00009)


def headwear(geo, people, role, skin, coat, sign):
    rng=Random(223+sign)
    # Unchanged skin remains the binding proxy, removed by portraits.adapt.
    people._face(role,rng,skin,'bare',coat)
    # The base mesh uses dark cloth for a solid cap and two temple ovals.
    # Discard those triangles only. Leave the facial proxy intact.
    raw=np.frombuffer(geo.raw,dtype=[('p','<f4',(3,3)),('t','<u1',(4,))])
    cap=(raw['t'][:,3]==geo.mats.index('fabric'))&(raw['t'][:,0]<72)
    geo.raw=bytearray(raw[~cap].tobytes())
    # Principal actors use individual, skull-bound Blender curves.
    if sign<0:
        _brim(geo,rng)
    else:
        # A single bias-folded strip. Follow the circumferential crease
        # with both edges of every pleat, including its return under the hem.
        # The former three separate rings floated clear of the forehead.
        n=116
        rings=[]
        for j in range(49):
            t=j/48.
            row=[]
            for i in range(n):
                a=TAU*i/n
                f=3.73*t+.184*sin(2*a+2*t)+.163*sin(5*a-3.1*t+.4)
                f+=.10*sin(7.3*t+3*a)+.074*cos(6*t+8*a)
                pleat=(.00093+.00047*cos(4*a+13*t))*sin(TAU*f)-.00028*cos(2*TAU*f+.21)
                rumple=.00098*sin(a*7+2.8*t)+.00062*sin(a*15-t)
                r=pleat+rumple-.0032*(abs(2*t-1)**8)
                z=.139+.037*t+.0021*cos(3*a+1.24*t)+.0036*sin(2*a-.1)
                z+=.0014*sin(a*6+t*1.56)-.0036*sin(a)
                row.append(((.089+r)*cos(a),.001+(.104+r)*sin(a),z))
            rings.append(row)
        for j,(A,B) in enumerate(zip(rings,rings[1:])):
            for i in range(n):
                geo.quad(A[i-1],A[i],B[i],B[i-1],'e2dac6','fabric')
        for j in (0,-1):
            A=rings[j]
            B=[(.91*x,.91*y,z+(.00189 if j==0 else -.0023)) for x,y,z in A]
            for i in range(n):
                if j:geo.quad(A[i-1],A[i],B[i],B[i-1],'d6cbb5','fabric')
                else:geo.quad(B[i-1],B[i],A[i],A[i-1],'d6cbb5','fabric')
        geo.ell((.043,.085,.146),(.020,.024,.025),'e3dccb','fabric',13)
        # Two rumpled tails share the knot. A lost thread catches light at
        # the end of each fold without the straight edge of a cardboard tab.
        for side in (-1,1):
            rings=[]
            for j in range(13):
                t=j/12
                p=[]
                for i in range(12):
                    a=TAU*i/12
                    x=.046+t*(.013+side*.014)+.007*sin(pi*1.3*t)
                    y=.092+t*.015+side*.006+.008*sin(t*5.3+side)
                    z=.145-t*(.112+side*.011)
                    p.append((x+(.011+.007*t)*cos(a),y+.0024*sin(a)+.0025*cos(3*a+t*3),
                              z+.002*sin(a*2+side*t)+.008*t*t*sin(a)+.002*t*sin(4*a)))
                rings.append(p)
            people._mesh(rings,'c9bda2','fabric')
            for _ in range(34):
                x,y,z=rng.choice(rings[-1])
                geo.rod((x,y,z),(x+rng.uniform(-.002,.002),y,z-rng.uniform(.001,.0065)),
                        .00042,'c4bba2','fabric',4,.00012)


def facial_hair(bvh,points,faces,coords,slots,seed,age):
    """Tapered brow hairs and short bristles rooted on the posed HM08 skin."""
    from mathutils import Vector
    rng=Random(seed*1930)
    jaw=Random(seed*1930+365)
    def lock(x,z,dx,dz,w,depth,bend=.00044):
        root=bvh.ray_cast((x,-.15,z),(0.,1.,0.))[0]
        tip=bvh.ray_cast((x+dx,-.15,z+dz),(0.,1.,0.))[0]
        if root is None or tip is None or abs(root.y-tip.y)>.007:
            return
        axis=(tip-root).normalized()
        stubble=z<.065
        length=.00213 if seed==201 else .00132
        if stubble and (tip-root).length>length:
            # On the steep underside of the jaw a very short stroke
            # in projection can otherwise become a long sideways hair.
            tip=root+axis*length
        u=axis.cross(Vector((0,1,0))).normalized()
        v=axis.cross(u)
        samples=(0.,.24,.48,.73,1.) if stubble else (0.,.45,1.)
        for j,t in enumerate(samples):
            p=root.lerp(tip,t)
            p.y-=depth*t+bend*sin(pi*t)
            r=w*(1-.93*t)
            start=len(points)
            for k in range(3):
                a=k*TAU/3
                points.append(tuple(p+r*(u*cos(a)+v*sin(a))))
            if j:
                for k in range(3):
                    a=start+k
                    b=start+(k+1)%3
                    faces.append((a-3,b-3,b,a))
                    coords.extend([(0.,0.)]*4)
                    slots.append(4)
    for side in (-1,1):
        for _ in range(294 if age>.56 else 249):
            u=rng.triangular(.0,1.,.39)
            x=side*(.009+.043*u)
            z=.121+.0046*sin(pi*u)-.0011*u+.00064*sin(seed)+rng.gauss(0,.00136)*(.40+.70*sin(pi*u))
            dx=side*rng.uniform(.002,.005)
            dz=.0026-.0049*u+rng.gauss(0,.0011)
            lock(x,z,dx,dz,rng.uniform(.000055,.000132),.0009)
        # The man in the head towel wears a few days of growth. The
        # straw-hatted man is closely shaven, with a lighter shadow.
        count=198 if age>.56 else 86
        for j in range(count):
            if seed==202:
                # A single short bristle per narrow strip of upper lip.
                # Vary the root, length and lean while keeping the hairs
                # out of the nostrils, including when the jaw tenses.
                f=(j+rng.random())/count
                x=side*(.001+.0237*f)
                z=.0452+rng.gauss(0,.00195)-.0054*f**1.56
                dx=x*.012+.00016*cos(j*1.73+side)
                lock(x,z,dx,-rng.uniform(.00039,.00123),
                     rng.uniform(.000035,.000061),.00029,.00008)
            else:
                x=side*rng.triangular(.0004,.026,.013)
                z=.0452+rng.gauss(0,.00237)-.0054*(abs(x)/.024)**1.7
                reach=x*.019+.00031*cos(j*.83+side)
                lift=.000253+.000062*cos(435.*x+1023.*z)
                lock(x,z,reach,-rng.uniform(.00071,.00194),
                     rng.uniform(.000035,.000069),lift,.000074)
        for _ in range(561 if age>.56 else 254):
            x=side*rng.uniform(.001,.054)
            z=rng.uniform(.004,.023)+.012*(abs(x)/.045)**2+rng.gauss(0,.003)
            # Keep the vermilion and the projecting roll underneath
            # bare. Scatter displaced roots across the chin without
            # disturbing the two eyebrows or the upper lip.
            rim=.0153+.0061*(x/.018)**2
            if z>rim:
                z=jaw.uniform(.0039,.88*rim)
            if seed==202:
                dx=x*.008+.00018*sin(1280.*x+1750.*z)
                lock(x,z,dx,-rng.uniform(.00036,.00127),
                     rng.uniform(.000028,.000061),.00032,.000074)
            else:
                dx=x*.011+.00024*cos(900.*x+1530.*z)
                lock(x,z,dx,-rng.uniform(.00051,.00191),
                     rng.uniform(.000032,.000073),.00039,.000101)


def _attributes(obj, part):
    mesh=obj.data
    vertices=np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get('co',vertices.ravel())
    # Local metres at bind time. The 3D field avoids seams between UV islands.
    att=mesh.attributes.new('QuayRest','FLOAT_VECTOR','POINT')
    att.data.foreach_set('vector',vertices.ravel())
    x,y,z=vertices.T
    def band(value,center,width):
        return np.exp(-((value-center)/width)**2)
    if part=='body':
        # Darken the neckline, pits and waistband. Dust sits near ankle height.
        w=(.91*band(z,1.33,.085)*band(y,0,.14)
           +.99*band(z,1.195+.023*np.sin(22*x),.099)*band(abs(y),.17,.081)
           +.58*band(z,.99+.017*np.sin(35*y),.082)
           +.4*band(z,.475,.074)+.8*band(z,.079,.153))
    elif part=='face':
        # Stubble on temples, chin and lip. Keep vermilion and ears clean.
        jaw=band(z,.026,.026)*np.clip((-y-.012)/.045,0,1)
        lip=band(z,.052,.006)*band(x,0,.025)*np.clip((-y-.06)/.018,0,1)
        burns=band(abs(x),.064,.008)*band(y,-.03,.022)*band(z,.076,.039)
        shade=np.clip(jaw*.69+lip*.8+burns,0,1)
        att=mesh.attributes.new('Shave','FLOAT','POINT')
        att.data.foreach_set('value',shade.astype('f'))
        # Match the skin of the neck below the ear. Protect the lips,
        # nose and front of the chin from the colour transition.
        h=np.clip((.110-z)/.069,0,1)
        h=h*h*(3.-2.*h)*np.clip((y+.096)/.056,0,1)
        att=mesh.attributes.new('Jawline','FLOAT','POINT')
        att.data.foreach_set('value',h.astype('f'))
        w=(.62*band(z,.151,.024)+.56*band(z,.096,.025)*band(abs(x),.065,.02)
           +.47*band(z,.05,.036)*band(y,-.059,.034))
    elif part=='head':
        w=.62*band(z,.149,.018)
    else:
        w=.67*band(z,.24,.23)+.47*band(z,1.277,.13)
    wear=mesh.attributes.new('QuayWear','FLOAT','POINT')
    wear.data.foreach_set('value',np.clip(w,0,1).astype('f'))


def match_neck(mat):
    """Use the same warm neck tone at the active junction of the two skins."""
    nt=mat.node_tree
    live=nt.nodes.new('ShaderNodeAttribute')
    live.attribute_name='Active neck contact'
    live.location=(-144.,-3820.)
    tint=nt.nodes.get('Principled BSDF').inputs['Base Color']
    mix=nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.location=(98.,-3640.)
    mix.inputs[2].default_value=(.935,.904,.923,1.)
    nt.links.new(live.outputs['Fac'],mix.inputs[0])
    nt.links.new(tint.links[0].from_socket,mix.inputs[1])
    nt.links.new(mix.outputs[0],tint)


def _weather(original, kind, east=False):
    mat=original.copy()
    mat.name=original.name+' • 碼頭 '+kind
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    link=nt.links.new
    def node(name,x,y):
        n=nt.nodes.new('ShaderNode'+name)
        n.location=(x,y)
        return n
    coord=node('Attribute',-1520,-1120)
    coord.attribute_name='QuayRest'
    wear=node('Attribute',-1520,-1410)
    wear.attribute_name='QuayWear'
    def noise(scale,detail,y):
        n=node('TexNoise',-1290,y)
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail
        link(coord.outputs['Vector'],n.inputs['Vector'])
        return n.outputs['Fac']
    cloth=kind=='hemp'
    straw=kind=='straw'
    hair=kind=='hair'
    if cloth:
        from weave import field
        field(nt)
    if straw:
        # Follow each individual fibre's own tint and the deformed rest
        # coordinates. A planar board map cuts straight through the weave.
        tint=next(n for n in nt.nodes if n.type=='VERTEX_COLOR' and n.layer_name=='Tint')
        link(tint.outputs['Color'],bs.inputs['Base Color'])
        for name in ('Roughness','Normal'):
            socket=bs.inputs[name]
            for wire in list(socket.links):
                nt.links.remove(wire)
        bs.inputs['Roughness'].default_value=.733
        bs.inputs['Specular IOR Level'].default_value=.275
    # Gentle spatially varying pigment. The same surface has damp and dry patches.
    mottling=noise(14. if cloth else 84.,4.1,-900)
    pores=noise(378. if cloth else 670.,2.2,-1470)
    mask=node('Math',-1040,-1140)
    mask.operation='MULTIPLY_ADD'
    link(wear.outputs['Fac'],mask.inputs[0])
    mask.inputs[1].default_value=-.253 if cloth else -.095
    link(mottling,mask.inputs[2])
    ramp=node('ValToRGB',-850,-1000)
    colors=ramp.color_ramp
    colors.elements[0].position=.115 if cloth else .22
    colors.elements[1].position=.633 if cloth else .71
    colors.elements[0].color=(.52,.49,.43,1) if cloth else (.89,.86,.85,1)
    colors.elements[1].color=(1.09,1.08,1.06,1) if cloth else (1.09,1.07,1.06,1)
    link(mask.outputs[0],ramp.inputs[0])
    mix=node('MixRGB',-485,-840)
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1.
    tint=bs.inputs['Base Color']
    link(tint.links[0].from_socket,mix.inputs[1])
    link(ramp.outputs['Color'],mix.inputs[2])
    link(mix.outputs[0],tint)
    if kind=='skin':
        # Uneven tanning and fine surface pigmentation travel with the hand.
        variation=noise(15.,3.,-1860)
        freckles=noise(207.,2.5,-2220)
        pigment=node('Math',-990,-1890)
        pigment.operation='MULTIPLY_ADD'
        link(variation,pigment.inputs[0])
        pigment.inputs[1].default_value=.51
        link(freckles,pigment.inputs[2])
        tone=node('ValToRGB',-790,-1910)
        tone.color_ramp.elements[0].position=.48
        tone.color_ramp.elements[0].color=(.66,.699,.761,1)
        tone.color_ramp.elements[1].position=1.
        tone.color_ramp.elements[1].color=(1.04,1.07,1.09,1)
        link(pigment.outputs[0],tone.inputs[0])
        blend=node('MixRGB',-330,-1880)
        blend.blend_type='MULTIPLY'
        blend.inputs[0].default_value=.63
        link(mix.outputs[0],blend.inputs[1])
        link(tone.outputs[0],blend.inputs[2])
        link(blend.outputs[0],tint)
    if kind=='face':
        correction=mix.inputs[1].links[0].from_node
        assert correction.type=='MIX_RGB' and correction.blend_type=='MULTIPLY'
        correction.inputs[2].default_value=(.531,.602,.565,1.) if east else (.505,.495,.441,1.)
        beard=node('Attribute',-1520,-1760)
        beard.attribute_name='Shave'
        fade=node('Math',-970,-1660)
        fade.operation='MULTIPLY'
        link(pores,fade.inputs[0])
        link(beard.outputs['Fac'],fade.inputs[1])
        shadow=node('MixRGB',-210,-1770)
        shadow.blend_type='MULTIPLY'
        shadow.inputs[2].default_value=(.21,.32,.37,1)
        link(fade.outputs[0],shadow.inputs[0])
        link(mix.outputs[0],shadow.inputs[1])
        boundary=node('Attribute',-1520,-2360)
        boundary.attribute_name='Jawline'
        jaw=node('MixRGB',30,-1800)
        pigment=node('MapRange',-515,-2460)
        link(boundary.outputs['Fac'],pigment.inputs[0])
        pigment.inputs['To Min'].default_value=.31
        link(pigment.outputs[0],jaw.inputs[0])
        link(shadow.outputs[0],jaw.inputs[1])
        # Same linear albedo as the sRGB Tint of the animated body.
        rgb=bytes.fromhex('895e46' if east else '996b52')
        fade_color=node('MixRGB',-271,-2740)
        fade_color.blend_type='MULTIPLY'
        fade_color.inputs[0].default_value=.68
        fade_color.inputs[1].default_value=tuple(((v/255+.055)/1.055)**2.4 for v in rgb)+(1.,)
        # Continue the neck's marbled pigment into the temple and under
        # the chin. Blend the specular response with the same field.
        freckle=noise(36.,3.,-3130)
        fine=noise(355.,2.3,-3530)
        pigment_noise=node('Math',-1040,-3030)
        pigment_noise.operation='MULTIPLY_ADD'
        link(freckle,pigment_noise.inputs[0])
        pigment_noise.inputs[1].default_value=.51
        link(fine,pigment_noise.inputs[2])
        tone=node('ValToRGB',-797,-3030)
        tone.color_ramp.elements[0].position=.405
        tone.color_ramp.elements[0].color=(.737,.746,.788,1.)
        tone.color_ramp.elements[1].position=.99
        tone.color_ramp.elements[1].color=(1.013,1.039,1.05,1.)
        link(pigment_noise.outputs[0],tone.inputs['Fac'])
        link(tone.outputs[0],fade_color.inputs[2])
        link(fade_color.outputs[0],jaw.inputs[2])
        link(jaw.outputs[0],tint)
    relief=node('Bump',-360,-1350)
    relief.inputs['Strength'].default_value=.36 if straw else .19
    relief.inputs['Distance'].default_value=.001 if straw else .0006 if kind=='skin' else .00025
    link(pores,relief.inputs['Height'])
    normal=bs.inputs['Normal']
    if normal.is_linked:
        link(normal.links[0].from_socket,relief.inputs['Normal'])
    link(relief.outputs['Normal'],normal)
    if cloth or straw or hair:
        # Sweat compresses nap around the collar and rolled cuffs. Keep the
        # broad shirt surfaces matte so directional folds read at 4K.
        bs.inputs['Sheen Weight'].default_value=.073 if cloth else .07
        if cloth:
            damp=node('Math',-190,-2460)
            damp.operation='MULTIPLY_ADD'
            link(wear.outputs['Fac'],damp.inputs[0])
            damp.inputs[1].default_value=-.225
            damp.inputs[2].default_value=.797
            link(damp.outputs[0],bs.inputs['Roughness'])
            for n in nt.nodes:
                if n.type=='NORMAL_MAP':
                    n.inputs['Strength'].default_value=.268
        if hair:
            bs.inputs['Roughness'].default_value=.57
            bs.inputs['Specular IOR Level'].default_value=.25
    else:
        rough=node('Math',-340,-1110)
        rough.operation='MULTIPLY_ADD'
        link(mask.outputs[0],rough.inputs[0])
        rough.inputs[1].default_value=.41
        rough.inputs[2].default_value=.225 if kind=='face' else .404
        link(rough.outputs[0],bs.inputs['Roughness'])
        bs.inputs['Subsurface Weight'].default_value=.145
        if kind=='skin':
            # The horn of a worn nail has a narrower reflection than skin.
            plate=node('Attribute',-653,-3090)
            plate.attribute_name='NailPlate'
            polish=node('Math',-94,-1200)
            polish.operation='MULTIPLY_ADD'
            polish.use_clamp=True
            link(plate.outputs['Fac'],polish.inputs[0])
            polish.inputs[1].default_value=-.082
            link(rough.outputs[0],polish.inputs[2])
            link(polish.outputs[0],bs.inputs['Roughness'])
            # Uneven sheen on the exposed forearms. Bound to the rest
            # coordinates, not the moving world-space position.
            sheen=node('MapRange',-355,-2310)
            link(variation,sheen.inputs['Value'])
            sheen.inputs['From Min'].default_value=.31
            sheen.inputs['From Max'].default_value=.7
            sheen.inputs['To Min'].default_value=.008
            sheen.inputs['To Max'].default_value=.017
            # The metatarsals are dusty, unlike the working forearms.
            xyz=node('SeparateXYZ',-674,-2780)
            link(coord.outputs['Vector'],xyz.inputs[0])
            damp=node('MapRange',-413,-2810)
            link(xyz.outputs['Z'],damp.inputs['Value'])
            damp.inputs['From Min'].default_value=.086
            damp.inputs['From Max'].default_value=.224
            damp.inputs['To Min'].default_value=.119
            damp.inputs['To Max'].default_value=1.
            weight=node('Math',-120,-2580)
            weight.operation='MULTIPLY'
            link(sheen.outputs[0],weight.inputs[0])
            link(damp.outputs[0],weight.inputs[1])
            link(weight.outputs[0],bs.inputs['Coat Weight'])
            bs.inputs['Coat Roughness'].default_value=.514
            bs.inputs['Specular IOR Level'].default_value=.308
        # Small skin highlights emphasise perspiration without a lacquer coat.
        if kind=='face':
            shine=node('Math',-210,-2070)
            shine.operation='MULTIPLY'
            link(wear.outputs['Fac'],shine.inputs[0])
            shine.inputs[1].default_value=.188
            link(shine.outputs[0],bs.inputs['Coat Weight'])
            bs.inputs['Coat Roughness'].default_value=.29
        bs.inputs['Subsurface Scale'].default_value=.002
        bs.inputs['Specular IOR Level'].default_value=.35 if kind=='face' else .167
        if kind=='face':
            transition=node('MapRange',65,-3050)
            transition.inputs['To Min'].default_value=.35
            transition.inputs['To Max'].default_value=.167
            link(boundary.outputs['Fac'],transition.inputs[0])
            link(transition.outputs[0],bs.inputs['Specular IOR Level'])
            jaw_rough=node('Math',71,-3200)
            jaw_rough.operation='MULTIPLY_ADD'
            link(boundary.outputs['Fac'],jaw_rough.inputs[0])
            jaw_rough.inputs[1].default_value=.139
            link(rough.outputs[0],jaw_rough.inputs[2])
            link(jaw_rough.outputs[0],bs.inputs['Roughness'])
            match_neck(mat)
    return mat


def _expression(face, east):
    # Local squint under load, separate from the two existing blinks.
    keys=face.data.shape_keys.key_blocks
    rest=np.array([v.co[:] for v in keys['Rest'].data])
    blink=np.array([v.co[:] for v in keys['Blink'].data])
    x,y,z=rest.T
    # Direct the eyes at the box on pickup and set-down. The pupils move
    # with the whole eyeball while the independent lid animation is retained.
    eyes=np.zeros(len(rest),dtype=bool)
    for poly in face.data.polygons:
        if 1<=poly.material_index<=3:
            eyes[list(poly.vertices)]=True
    lowered=rest.copy()
    for side in (-1,1):
        ids=eyes&(x*side>0)
        centre=np.array((side*.0304,-.066,.1058))
        local=rest[ids]-centre
        a=.162 if east else .147
        b=-side*.036+(.031 if east else -.027)
        pitch=np.array([[1.,0.,0.],[0.,cos(a),-sin(a)],[0.,sin(a),cos(a)]])
        yaw=np.array([[cos(b),-sin(b),0.],[sin(b),cos(b),0.],[0.,0.,1.]])
        lowered[ids]=(local@pitch.T)@yaw.T+centre
    gaze=face.shape_key_add(name='Watch the grips',from_mix=False)
    gaze.data.foreach_set('co',lowered.astype('f').ravel())
    for frame,value in ((985,.52),(994,1.),(1017,.83),(1028,.39),(1036,.39),(1038,.69),(1046,.71),
                        (1053,.22),(1057,.18),(1066,.25),(1068,.63),(1087,.92),(1114,1.),(1128,.43)):
        gaze.value=value
        gaze.keyframe_insert('value',frame=frame+(0 if east else -2))
    grimace=rest+.111*(blink-rest)
    front=np.clip((-y-.025)/.044,0,1)
    brow=np.exp(-((z-.125)/.012)**2)*np.exp(-((abs(x)-.018)/.02)**2)
    mouth=np.exp(-((z-.047)/.014)**2)*np.exp(-((abs(x)-.019)/.014)**2)
    # Tension rises at the inner brow and mouth corner under load. The
    # cheek and the lower lip relax at a different moment on set-down.
    grimace[:,2]-=front*(.0023*brow+.00165*mouth)
    cheek=front*np.exp(-((z-.077)/.016)**2-((abs(x)-.035)/.018)**2)
    grimace[:,2]+=.0015*cheek
    grimace[:,1]-=.00072*cheek
    grimace[:,0]+=.0019*np.tanh(x*96)*mouth*front
    # The lip seam is below the nasolabial pad. One corner tightens
    # more than the other while the hands take the weight of the box.
    seam=(.0266-.022*x) if east else (.027-.027*x)
    side=np.tanh(x*117)
    corner=front*np.exp(-((z-seam)/.009)**2-((abs(x)-.021)/.0083)**2)
    corner*=1.+side*(.246 if east else -.287)
    grimace[:,2]-=.00127*corner
    grimace[:,0]+=.00104*side*corner
    breath=rest.copy()
    lips=front*np.exp(-((z-.040)/.014)**2-(x/.025)**2)
    lip_shift=.0021 if east else .0017
    breath[:,2]-=lip_shift*lips*np.clip((.049-z)/.008,0.,1.)
    breath[:,1]-=.0012*lips
    # Let the middle of the lower lip roll down as the chin releases.
    # The upper lip follows the philtrum while the two corners stay shut.
    centre=x+(.00145 if east else -.0018)
    pad=front*np.exp(-((z-.022)/.0118)**2-(centre/.014)**2)
    lower=.5+.5*np.tanh((seam-z)*1810.)
    breath[:,2]-=(.00128 if east else .00112)*lower*pad
    breath[:,1]+=.00036*lower*pad
    release=face.shape_key_add(name='Exhale on set-down',from_mix=False)
    release.data.foreach_set('co',breath.astype('f').ravel())
    for f,strength in [(985,.16),(1008,0.),(1025,.78),(1036,.13),(1053,.47),
                       (1070,.08),(1099,.19),(1111,.53),(1118,.96),(1128,.30)]:
        release.value=strength
        release.keyframe_insert('value',frame=f+(0 if east else -3))
    key=face.shape_key_add(name='Under load',from_mix=False)
    key.data.foreach_set('co',grimace.astype('f').ravel())
    for f,strength in [(985,0.),(1004,.37),(1018,.94),(1033,.58),(1071,.74),
                       (1099,.88),(1115,.24),(1128,.0)]:
        key.value=strength
        key.keyframe_insert('value',frame=f+(0 if east else -2))


def blend_jaw(face,body):
    # Keep the visible lower cut of the head on the interpolated neck
    # normal. Restrict both the distance and the region to the jawline.
    group=face.vertex_groups.new(name='Under jaw')
    overlap=face.vertex_groups.new(name='Active neck contact')
    east=face['actor']==201
    def cubic(t):
        x=min(1.,max(t,0.))
        return x*x*(3-2*x)
    for vertex in face.data.vertices:
        x,y,z=vertex.co
        if z<.067:
            # Soften the normal weight at both limits. A strict distance
            # cutoff flickers at the chin when the performer stands up.
            lateral=cubic((.065-z)/.037)*cubic((y+.056)/.036)
            radius=(x*x+(y-.019)**2)**.5
            w=lateral*cubic((.070-radius)/.022)
            if east:
                w*=1.-.91*cubic((-x-.006)/.018)*cubic((y+.007)/.016)
            group.add([vertex.index],w,'REPLACE')
            if w>0:
                overlap.add([vertex.index],0.,'REPLACE')
    # The contact patch moves across the jaw while the body bends.
    # Remove transferred shading once the surfaces have separated.
    field=face.modifiers.new('Follow the moving throat','VERTEX_WEIGHT_PROXIMITY')
    field.vertex_group=overlap.name
    field.mask_vertex_group=group.name
    field.proximity_mode='GEOMETRY'
    field.proximity_geometry={'FACE'}
    field.target=body
    field.min_dist=.0064
    field.max_dist=.00065
    field.falloff_type='SMOOTH'
    normal=face.modifiers.new('Blend neck at the jawline','DATA_TRANSFER')
    normal.object=body
    normal.use_loop_data=True
    normal.data_types_loops={'CUSTOM_NORMAL'}
    # Interpolate the body corner normals at the actual contact point.
    # Choosing one loop per vertex prints a small staircase above the throat.
    normal.loop_mapping='POLYINTERP_NEAREST'
    normal.use_max_distance=True
    normal.max_distance=.060
    normal.vertex_group=overlap.name
    normal.mix_factor=.965


def apply(scene):
    cache={}
    people=[]
    for name in ('東向搬運工','西向搬運工'):
        body=scene.objects[name]
        head=scene.objects[name+'・頭']
        face,=head.children
        _expression(face,name.startswith('東'))
        blend_jaw(face,body)
        people.extend(((body,'body'),(head,'head'),(face,'face')))
    porter=next(o for o in scene.objects if o.get('group_index')==235)
    people.append((porter,'porter'))
    for obj,part in people:
        _attributes(obj,part)
        for index,slot in enumerate(obj.material_slots):
            mat=slot.material
            kind={'10  Skin':'skin','18  Straw':'straw','15  Dark':'hair',
                  '08  Fabric':'hemp','Clothing • cotton and linen':'hemp'}.get(mat.name)
            if part=='face' and index==0:
                kind='face'
            if not kind:
                continue
            if mat not in cache:
                cache[mat]=_weather(mat,kind,part=='face' and obj.parent.name.startswith('東向'))
            if part=='porter' and kind=='skin':
                from porter_profile import surface
                slot.material=surface(cache[mat])
            else:
                slot.material=cache[mat]
    print('Quay: 2 lifters with individual faces, hat and towel, 1 porter',flush=True)


def porter_mesh(o):
    """Rebuild the distant carrier in the existing group 235.

    Match the working coordinate frame of freight._porter. The pole bears
    on the right shoulder, with a lateral offset from the neck. Keep its
    sling pivots at ±0.876 m so the baked basket rotation stays attached.
    """
    import freight as f
    from dock_human import lower_leg, panel, rolled, upper_sleeve
    from porter_profile import porter_face, bind_porter
    geo=f.geo
    rng=Random(6726)
    g=f.Geometry(True)
    X,Y,Z,V=f.X,f.Y,f.Z,f.V
    F,L=-X,-Y
    U=(Z-.128*X).normalized()
    front=L.cross(U)
    skin='916048'
    coat='61695e'
    pants='393e3e'
    hip=V((.004,.04,.847))
    chin=hip+U*.568+front*.057
    f._torso(g,hip,chin,L,front,U,coat,skin,-1,0,True,pants)
    for side in (-1,1):
        base=V((.067-.041*side,.04-.111*side,0.))
        ankle=base+.083*Z
        knee=V((-.046,.04-.102*side,.45))
        shin=knee-ankle
        thigh=hip+.084*side*L-knee
        lower_leg(g,base,F,L,Z,skin,side,ankle,knee)
        path=[(ankle+t*shin,r) for t,r in [(.52,.067),(.62,.071),(.715,.065),(.83,.071),(.96,.073)]]
        path.extend((knee+t*thigh,r) for t,r in [(.06,.069),(.14,.074),(.21,.077),(.27,.073),
                    (.38,.081),(.53,.086),(.74,.095),(.87,.09),(.98,.083),(1.08,.062),(1.16,.028)])
        panel(g,path,L,pants,32,'trousers',side*.76,.38)
        rolled(g,ankle,knee,L,'505250',.507,.612,.073,.81*side,0.)
        holding=side==1
        sh=hip+U*(.454 if holding else .432)+L*.157*side
        elbow=V((-.241,-.192,1.096)) if holding else V((.104,.249,1.089))
        wrist=V((-.345,-.122,1.342)) if holding else V((-.016,.264,.889))
        upper_sleeve(g,sh,elbow,wrist,L,coat,'737666',.64*side,.71*side,
                     roll_up=.181 if holding else 0.)
        if holding:
            o['pole_cuff']=(g.panels[-1][1],len(g.p))
        fore=wrist-elbow
        if not holding:
            o['free_arm']=(len(g.p),0)
        if holding:
            from grasp import yoke_skin
            pos=(-.35,-.10618,1.369-.082*(.35/.975)**2)
            folds=[]
            pts,tris,gain,_,_=yoke_skin(sh,elbow,pos,(-1.,0.,0.),6726,folds=folds)
            grip_start=len(g.p)
            offset=len(g.p)
            g.p.extend(pts.tolist())
            g.f.extend((tris+offset).tolist())
            g.c.extend([('skin',skin)]*len(tris))
            hue=np.frombuffer(bytes.fromhex(skin),dtype='u1')
            for j,col in enumerate(np.minimum(255,gain*hue).astype('u1')):
                g.pigment[offset+j]=tuple(col)
            o['pole_arm']=(offset,len(g.p))
        else:
            # Match the open HM08 carpal ring to the twenty forearm
            # vertices. Weld the boundary rather than hiding a capped
            # hand inside a second tube, where a crease would be visible.
            from handmesh import hand as free_hand
            direction=(wrist-elbow).normalized()
            points,tri,gain,_,border=free_hand(wrist,-F,direction,-L,.73,1.035)
            # Follow an arc from the upper arm under the turned sleeve
            # into the wrist. A sharp centreline folds the inside of the
            # elbow and pinches the olecranon to a visible corner.
            arm=[(elbow+.387*(sh-elbow),.039,.041)]
            for j in range(17):
                t=j/16
                pos=elbow+.334*(1.-t)**2*(sh-elbow)+.372*t*t*fore
                radius=.041+.0043*sin(pi*t)+.003*t
                arm.append((pos,radius,radius+.0017*sin(pi*t)))
            arm.extend([(elbow+.447*fore,.044,.044),
                        (elbow+.561*fore,.041,.039),
                        (elbow+.635*fore,.038,.035),
                        (wrist-.071*direction,.035,.032),
                        (wrist-.051*direction,.032,.028),
                        (wrist-.039*direction,.030,.026)])
            g.sweep(arm,F,skin,'skin',20)
            g.f.pop()
            g.c.pop()
            offset=len(g.p)
            swing_start=len(g.p)
            g.p.extend(V(q) for q in points)
            g.f.extend(map(tuple,(tri+offset).tolist()))
            tone=gain[tri].mean(axis=1)*np.array(list(bytes.fromhex(skin)))
            g.c.extend(('skin',row.tobytes().hex()) for row in np.clip(tone,0,255).astype('uint8'))
            entry=points[border]-np.asarray(wrist)
            lead=np.asarray(g.p[offset-20])-np.asarray(arm[-1][0])
            angle=np.arctan2(entry@np.cross(direction,lead),entry@lead)
            ring=border[np.argsort(np.mod(angle+pi/20,2*pi))]
            ring=np.roll(ring,-np.argmin(np.linalg.norm(points[ring]-np.asarray(g.p[offset-20]),axis=1)))
            for k in range(20):
                j=(k+1)%20
                g.f.append((offset-20+k,offset-20+j,int(offset+ring[j]),int(offset+ring[k])))
                g.c.append(('skin',skin))
            o['free_arm']=(int(o['free_arm'][0]),len(g.p))
    head=porter_face(g,o,chin,L,F,Z,skin)
    geo.raw=bytearray()
    with geo.at(tuple(chin),-pi/2):
        # A flexible field hat, with a narrow dark binding at the
        # slightly tilted seat and a worn edge. Its brim is hollow.
        profile=((.081,.097,.179),(.124,.141,.171),(.167,.186,.16),
                 (.173,.189,.159),(.174,.190,.163),(.17,.187,.166),
                 (.13,.144,.173),(.094,.11,.184),(.091,.105,.196),
                 (.088,.101,.226),(.079,.094,.241),(.058,.072,.248),
                 (.021,.026,.247))
        def ring(r,s,h,j,dz=0.):
            a=TAU*j/64.
            f=max(0.,(r-.087)/.088)
            edge=f*(.0027*sin(4*a)+.0017*sin(7*a-.67))
            drop=f*(.008*cos(2*a+.42)+.0035*cos(5*a))
            return ((r+edge)*cos(a),.004+(s+edge)*sin(a),h+dz+drop+.0029*sin(a-.56))
        rows=[[ring(*q,j) for j in range(64)] for q in profile]
        for i,(u,v) in enumerate(zip(rows,rows[1:])):
            for j in range(64):
                geo.quad(u[j-1],u[j],v[j],v[j-1],'b2925f' if i>=4 else '866634','straw')
        geo.poly(rows[-1],'b09150','straw')
        for idx,lo,hi,n in ((0,1,3,8),(1,5,7,19),(2,8,10,13),(3,10,12,15)):
            for k in range(n):
                level=lo+(hi-lo)*(k+.5)/n
                first=int(level)
                r,s,h=(a+(b-a)*(level-first) for a,b in zip(profile[first],profile[first+1]))
                band=[ring(r,s,h,j,(1 if idx>0 else -1)*(.00065+.00034*cos(j*pi/2+k*.85))) for j in range(64)]
                c=rng.choice(('96703d','947347','a17c49','b89358'))
                for j in range(64):
                    geo.rod(band[j-1],band[j],.00074,c,'straw',4)
        for j in range(64):
            geo.rod(rows[4][j-1],rows[4][j],.00219,'7a582f','straw',6)
        f.porters.loft([(.181,.096,.114,0,.004),(.184,.098,.114,0,.004),
                        (.199,.094,.109,0,.004)],'5c4733','fabric',48,.008)
    triangles=np.frombuffer(geo.raw,dtype=[('p','<f4',(3,3)),('t','<u1',(4,))])
    raw=triangles['p']
    valid=np.linalg.norm(np.cross(raw[:,1]-raw[:,0],raw[:,2]-raw[:,0]),axis=1)>1e-10
    verts,ids=np.unique(raw[valid].reshape(-1,3),axis=0,return_inverse=True)
    g.f.extend((ids.reshape(-1,3)+len(g.p)).tolist())
    g.p.extend(verts.tolist())
    g.c.extend((geo.mats[k],bytes((r,g,b)).hex()) for r,g,b,k in triangles['t'][valid])
    from basketry import dock_load
    start=len(g.p)
    dock_load(g)
    o['pole_vertices']=(start,start+16*35)
    temporary=f._make('扁擔・肩位與草履',g.p,g.f,g.c,o.users_collection[0],pigment=g.pigment)
    prev=o.data
    o.data=temporary.data
    from knuckles import mark,creases
    mark(o.data,[(grip_start,folds[0]),(swing_start,creases())])
    bind_porter(o,*head)
    o['freight']=True
    bpy.data.objects.remove(temporary,do_unlink=True)
    if not prev.users:
        bpy.data.meshes.remove(prev)
    return np.asarray(g.p,dtype='f')
