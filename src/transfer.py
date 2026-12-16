"""Bind the four reference illustrations to deforming surfaces, in object rest space.

No camera projector or image plane. Facial landmarks use a masked second UV.
Other regions retain the original diffuse energy and receive fibre/skin detail
from the photographic swatches. All lookups and node graphs survive packing.
"""
from pathlib import Path
import bpy
import numpy as np
from functools import lru_cache
from common import ROOT

LIB=ROOT/'assets'/'transfer'
FILES=('portrait','grip','step','pair')

@lru_cache(None)
def bitmap(key):
    img=bpy.data.images.load(str(LIB/(key+'.png')),check_existing=True)
    img.colorspace_settings.name='sRGB'
    return img


def attribute(mesh, name, values, domain='CORNER'):
    values=np.asarray(values,dtype='f')
    assert np.isfinite(values).all()
    att=mesh.attributes.new(name,'FLOAT_VECTOR' if values.ndim==2 else 'FLOAT',domain)
    assert att.name==name
    att.data.foreach_set('vector' if values.ndim==2 else 'value',values.ravel())


def read(seq,field,n=1,dtype='i'):
    a=np.empty((len(seq),n),dtype)
    seq.foreach_get(field,a.ravel())
    return a if n>1 else a.ravel()


def material(source, key, lower=None, face=False):
    mat=source.copy()
    mat.name='寫實 • '+source.name+' '+key
    mat['paint_source']=key+(' + '+lower if lower else '')
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    link=nt.links.new
    base=bs.inputs['Base Color']
    normal=bs.inputs['Normal']
    assert base.is_linked,mat.name
    def node(kind,label,x,y):
        n=nt.nodes.new('ShaderNode'+kind)
        n.label=label
        n.location=(x,y-3250)
        return n
    def attr(name,x,y,output='Vector'):
        a=node('Attribute',name,x,y)
        a.attribute_name=name
        return a.outputs[output]
    def texture(name,uv,y):
        tex=node('TexImage','reference / '+name,-1400,y)
        tex.image=bitmap(name)
        tex.extension='EXTEND'
        tex.interpolation='Linear'
        link(uv,tex.inputs['Vector'])
        return tex.outputs[0]
    def combine(a,b,mode,weight,label,x,y):
        m=node('MixRGB',label,x,y)
        m.blend_type=mode
        for i,value in enumerate([weight,a,b]):
            if isinstance(value,(float,tuple)):m.inputs[i].default_value=value
            else:link(value,m.inputs[i])
        return m.outputs[0]
    if face:
        uv=node('UVMap','Portrait landmarks',-1650,0)
        uv.uv_map='PhotoFace'
        sample=texture(key,uv.outputs[0],0)
        factor=attr('PhotoMask',-1390,260,'Fac')
        strength=node('Math','Expose pores and stubble',-1110,245)
        strength.operation='MULTIPLY'
        strength.inputs[1].default_value=.63 if face=='east' else .38
        link(factor,strength.inputs[0])
        strength=strength.outputs[0]
        # The photographic midtones are already shaded. Fill the shadow
        # side and keep the original atlas at eyes, nostrils, lips and jaw.
        light=combine(sample,(1.29,1.34,1.32,1.),'MULTIPLY',1.,'Diffuse calibration',-1020,0)
        light=combine(light,(.091,.04,.021,1.),'ADD',.36,'Open shadows',-800,0)
        pigment=combine(base.links[0].from_socket,light,'MIX',strength,'Landmark transfer',-570,0)
        height=combine((.28,.28,.28,1.),sample,'MIX',strength,'Feather detail',-570,-285)
    else:
        uv=attr('PrintUV',-1630,0)
        sample=texture(key,uv,0)
        if lower:
            lower_uv=texture(lower,uv,-330)
            sample=combine(sample,lower_uv,'MIX',attr('LowerPrint',-1390,235,'Fac'),'Anatomical region',-1050,20)
        gain=attr('LocalWhite',-1030,-355)
        factor=attr('PrintAmount',-800,270,'Fac')
        light=combine(sample,gain,'MULTIPLY',1.,'Remove swatch cast',-792,0)
        # Limit the specular reflections already present in the swatch.
        bounded=node('VectorMath','Reject photographed glints',-630,-220)
        bounded.operation='MINIMUM'
        bounded.inputs[1].default_value=(1.47,1.47,1.47)
        link(light,bounded.inputs[0])
        pigment=combine(base.links[0].from_socket,bounded.outputs[0],'MULTIPLY',factor,'Fibre and pore contrast',-505,42)
        height=combine((.2,.2,.2,1.),sample,'MIX',factor,'Surface micro relief',-375,-415)
    # Sweat highlights are broken up by pores, cloth by short loose
    # fibres. Both derive from the rest coordinates, not a screen mask.
    if '碼頭' in source.name and ('skin' in source.name or 'hemp' in source.name or face):
        rest=attr('QuayRest',-1590,-745)
        cloth='hemp' in source.name
        coarse=node('TexNoise','Sun and salt',-1295,-793)
        coarse.inputs['Scale'].default_value=61. if cloth else 117.
        coarse.inputs['Detail'].default_value=4.6
        coarse.inputs['Roughness'].default_value=.63
        link(rest,coarse.inputs['Vector'])
        fine=node('TexNoise','Stray fibres' if cloth else 'Stubble and sweat',-1295,-1196)
        fine.inputs['Scale'].default_value=584. if cloth else 471.
        fine.inputs['Detail'].default_value=2.88
        fine.inputs['Roughness'].default_value=.56
        link(rest,fine.inputs['Vector'])
        grit=node('ValToRGB','Wear under raking light',-985,-814)
        ramp=grit.color_ramp
        ramp.elements[0].position=.31
        ramp.elements[0].color=(.45,.41,.36,1.) if cloth else (.61,.48,.43,1.)
        ramp.elements[1].position=.76
        ramp.elements[1].color=(1.52,1.42,1.24,1.) if cloth else (1.28,1.23,1.2,1.)
        ramp.elements.new(.5).color=(.975,.955,.943,1.)
        link(coarse.outputs['Fac'],grit.inputs[0])
        pigment=combine(pigment,grit.outputs[0],'MULTIPLY',.42 if cloth else (.34 if face else .227),'Friction and wear',-531,-781)
        if not cloth:
            glints=node('ValToRGB','Broken-up skin highlights',-965,-1179)
            r=glints.color_ramp
            r.elements[0].position=.34
            r.elements[0].color=(.61,.61,.61,1.)
            r.elements[1].position=.66
            r.elements[1].color=(.154,.154,.154,1.) if face else (.462,.462,.462,1.)
            link(fine.outputs['Fac'],glints.inputs[0])
            rough=bs.inputs['Roughness']
            mask=combine(rough.links[0].from_socket,glints.outputs[0],'MIX',.58,'Sweat roughness',-533,-1060)
            link(mask,rough)
            bs.inputs['Specular IOR Level'].default_value=.31 if face else .167
            bs.inputs['Coat Roughness'].default_value=.243 if face else .52
        else:
            bs.inputs['Sheen Weight'].default_value=.05
        height=combine(height,fine.outputs['Fac'],'ADD',.25 if cloth else .166,'Loose fibres and fine pores',-245,-838)
    fingers=None
    if source.name.startswith('10  '):
        from knuckles import detail
        pigment,height,fingers=detail(node,link,attr,combine,pigment,height)
    link(pigment,base)
    bump=node('Bump','Surface response',-175,-186)
    bump.inputs['Distance'].default_value=.00022 if face else (.00033 if 'skin' in source.name.lower() or 'hands' in source.name else .00079)
    bump.inputs['Strength'].default_value=.32 if face else .39
    link(height,bump.inputs['Height'])
    if normal.is_linked:link(normal.links[0].from_socket,bump.inputs['Normal'])
    link(bump.outputs[0],normal)
    if fingers is not None:
        from knuckles import weathering
        weathering(node,link,attr,combine,bs,fingers)
    return mat


def mirror(t):
    return 1.-abs((t%2.)-1.)


def apply(scene):
    cache={}
    def assign(slot,*args):
        k=(slot.material,*args)
        if k not in cache:cache[k]=material(*k)
        slot.material=cache[k]

    def reed(slot):
        # Split bamboo has thicker warp ribs over short transverse courses.
        # Keep those courses attached to the crown, even during a head turn.
        source=slot.material
        if source in basket:
            slot.material=basket[source]
            return
        mat=source.copy()
        mat.name='Town • plaited reed'
        basket[source]=mat
        slot.material=mat
        nt=mat.node_tree
        bs=nt.nodes.get('Principled BSDF')
        bs.inputs['Roughness'].default_value=.697
        bs.inputs['Specular IOR Level'].default_value=.215
        nc=nt.nodes.new
        link=nt.links.new
        uv=nc('ShaderNodeAttribute')
        uv.attribute_name='FibreRest'
        uv.location=(-1140,-1500)
        weave=nc('ShaderNodeTexWave')
        weave.location=(-914,-1500)
        weave.bands_direction='Z'
        weave.inputs['Scale'].default_value=68.
        weave.inputs['Distortion'].default_value=1.61
        weave.inputs['Detail Scale'].default_value=2.65
        link(uv.outputs['Vector'],weave.inputs['Vector'])
        grain=nc('ShaderNodeTexNoise')
        grain.location=(-914,-1870)
        grain.inputs['Scale'].default_value=156.
        grain.inputs['Detail'].default_value=3.4
        link(uv.outputs['Vector'],grain.inputs['Vector'])
        mix=nc('ShaderNodeMixRGB')
        mix.location=(-660,-1510)
        mix.inputs[0].default_value=.54
        link(weave.outputs['Fac'],mix.inputs[1])
        link(grain.outputs['Fac'],mix.inputs[2])
        colour=nc('ShaderNodeMixRGB')
        colour.blend_type='MULTIPLY'
        colour.inputs[0].default_value=.39
        colour.location=(-451,-1510)
        light=bs.inputs['Base Color']
        link(light.links[0].from_socket,colour.inputs[1])
        link(mix.outputs[0],colour.inputs[2])
        link(colour.outputs[0],light)
        normal=bs.inputs['Normal']
        emboss=nc('ShaderNodeBump')
        emboss.location=(-448,-1800)
        emboss.inputs['Strength'].default_value=.39
        emboss.inputs['Distance'].default_value=.00082
        link(mix.outputs[0],emboss.inputs['Height'])
        if normal.is_linked:link(normal.links[0].from_socket,emboss.inputs['Normal'])
        link(emboss.outputs[0],normal)

    basket={}
    def bind(obj,mode,seed):
        m=obj.data
        face=mode=='face'
        main=mode in ('east','west')
        west=mode=='west'
        quay=main or mode=='porter'
        slots={}
        for i,slot in enumerate(obj.material_slots):
            name=slot.material.name
            if face:
                if i==0:slots[i]='cheek'
            elif name.startswith('10  '):slots[i]='skin'
            elif name.startswith('Clothing') or name.startswith('08  Fabric'):slots[i]='cloth'
        if not slots:return
        if main or mode=='porter':
            obj.cycles.shadow_terminator_geometry_offset=.67
            obj.cycles.shadow_terminator_offset=.093
        pts=read(m.vertices,'co',3,'f')
        # Use fixed three-dimensional coordinates for the skin grain. The
        # creases remain attached to the hand as it bends round a handle.
        if m.attributes.get('FingerFold'):
            attribute(m,'FingerRest',pts,'POINT')
        if mode=='town':
            straw=[s for s in obj.material_slots if s.material.name.startswith('18  Straw')]
            if straw:
                attribute(m,'FibreRest',pts,'POINT')
                for s in straw:reed(s)
        if face:
            pts=read(m.attributes['HeadRest'].data,'vector',3,'f')
        ids=read(m.loops,'vertex_index')
        poly=read(m.polygons,'material_index')
        n=read(m.polygons,'loop_total')
        code=np.repeat(poly,n)
        zmid=np.repeat(np.add.reduceat(pts[ids,2],read(m.polygons,'loop_start'))/n,n)
        x,y,z=pts[ids].T
        # u varies continuously across the rounded part of a joint. The
        # coordinate is established once, before any of the animated poses.
        xy=.733*x+.66*y+.0018*np.sin(63*z+14*y)
        if main:
            x=(1 if west else -1)*x-.952
            xy=x+.39*y+.006*np.sin(31*z+24*y)
        start=(seed*.381966)%1.
        coords=np.zeros((len(ids),3),'f')
        gain=np.ones_like(coords)
        amt=np.zeros(len(ids),'f')
        lower=np.zeros_like(amt)
        def put(which,u,v,avg,weight,lo=False,w=756,h=567):
            if not which.any():return
            coords[which,0]=u[which]/w
            coords[which,1]=1.-v[which]/h
            gain[which]=1./np.array(avg)
            amt[which]=weight
            lower[which]=float(lo)
        # Pixel windows are in the uncropped 756-wide layout. Sample the
        # slanted forearm along its actual axis, not a rectangular cutout.
        for j,kind in slots.items():
            mask=code==j
            if kind=='cheek':
                u=mirror(start+(x+.41*y)/.040)
                v=mirror(.73*start+z/.036)
                put(mask,305+33*u,171+22*v,(.197,.078,.043),.135,w=605,h=756)
                assign(obj.material_slots[j],'portrait')
                continue
            if kind=='skin':
                if main:
                    arm=mask&(zmid>.816)&(zmid<1.104)&(abs(y)>.115)
                    t=np.clip((z-.816)/.247,0,1)
                    offset=mirror((xy+.012)/.088+start)-.5
                    put(arm,432+t*138+offset*19,429-t*112+offset*31,(.446,.218,.141),.234)
                    tip=mask&(zmid>.5)&(zmid<=.816)
                else:
                    arm=tip=np.zeros_like(mask)
                u,v=mirror(xy/.066+start),mirror(z/.057-start)
                put(mask&~(tip|arm),516+31*u,325+23*v,(.465,.224,.148),.12)
                put(tip,356+57*mirror((x-.045+.54*y)/.082),440+40*mirror((.81-z)/.093),(.417,.201,.131),.296)
                if quay:
                    calf=mask&(zmid<.43)
                    # No polygon boundary on the instep. Continuously bend the
                    # calf projection onto the foot along the metatarsals.
                    t=np.clip((z-.047)/.277,0,1)
                    shoe=np.clip((.128-z)/.078,0,1)
                    shoe=shoe*shoe*(3.-2.*shoe)
                    u=mirror((.063+xy-.26*y)/.103)
                    column=240.+33.*u+shoe*np.clip((x+.035)*228,-33,3.)
                    put(calf,column,359.-146.*t+shoe*12.,(.261,.112,.054),.285,True)
                    gain[calf]=1./(np.array([.238,.101,.05])+shoe[calf,None]*np.array([.1,.061,.042]))
                    amt[calf]=.31-.117*shoe[calf]
                assign(obj.material_slots[j],'grip','step' if quay else None)
            else:
                if mode=='band':
                    put(mask,265+83*mirror((xy+.09)/.113),104+15*mirror((z+y*.066)/.04),
                        (.553,.507,.483),.34,w=605,h=756)
                    assign(obj.material_slots[j],'portrait')
                    continue
                u=mirror(start+(xy+.014*np.sin(8*y+4*z))/.129)
                v=mirror(.49*start+z/.185+.125*np.sin(22*x-6*z))
                if west:
                    put(mask,227+16*u,172+16*v,(.48,.405,.35),.19)
                else:
                    put(mask,536+41*u,89+56*v,(.153,.154,.154),.247 if quay else .068)
                if quay:
                    trouser=mask&(zmid<.907)
                    put(trouser,226+45*mirror(start+xy/.105),
                        55+53*mirror((z+.037*np.sin(11*y))/.131),(.137,.096,.066),.235,True)
                assign(obj.material_slots[j],'pair' if west else 'grip','step' if quay else None)
        assert np.all((coords>=0)&(coords<=1))
        attribute(m,'PrintUV',coords)
        attribute(m,'LocalWhite',gain)
        attribute(m,'PrintAmount',amt)
        if quay:attribute(m,'LowerPrint',lower)
        obj['print_binding']=mode
        obj['bound_corners']=int(np.count_nonzero(amt))
        assert obj['bound_corners']>0,obj.name

    for obj in scene.objects:
        if obj.type!='MESH':continue
        if obj.get('base','').startswith('MakeHuman'):
            if obj.parent.get('freight_head'):
                mode='east' if obj.parent.name.startswith('東向') else 'west'
                assert obj.data.uv_layers.get('PhotoFace') and obj.data.attributes.get('PhotoMask')
                assign(obj.material_slots[0],'portrait',None,mode)
                obj['print_binding']='landmarks'
            else:
                bind(obj,'face',obj['actor'])
        elif obj.name in ('東向搬運工','西向搬運工'):
            east=obj.name.startswith('東向')
            bind(obj,'east' if east else 'west',1 if east else 2)
        elif obj.name=='東向搬運工・頭':
            bind(obj,'band',3)
        elif obj.get('source_name','').startswith('人物・'):
            bind(obj,'porter' if obj['group_index']==235 else 'town',obj['group_index'])
    wood_surface(scene)
    from collections import Counter
    counts=Counter(o['print_binding'] for o in scene.objects if o.get('print_binding'))
    assert counts['landmarks']==2 and counts['face']==79
    scene['transfer']='reference portrait, grip, step and pair / animated rest UV + facial landmarks'
    print('bound photo materials',dict(counts),len(cache),'node trees',flush=True)


def grip_coordinates(points):
    """Keep the longitudinal wood sample continuous around the round grip."""
    from math import atan2, copysign, pi
    from freight import GRIP
    s=copysign(1.,points[0][0])
    u=copysign(1.,points[0][1])
    offset=.16*s+.074*u
    ends=[abs(y) for x,y,z in points]
    if min(ends)>.2819 or max(ends)<.0931:
        # Carry a cross-grain cut over the rounded end. A cylindrical
        # projection here would fan the long fibres out into spokes.
        return [(.94+offset+.81*(x-s*.605)+.27*(z-GRIP),
                 .51+.041*u+.42*(z-GRIP)-.25*(x-s*.605)) for x,y,z in points]
    angle=[atan2(x-s*.605,z-GRIP) for x,y,z in points]
    # Unwrap only the triangle that straddles the seam under the shaft.
    if max(angle)-min(angle)>pi:
        angle=[a+2*pi if a<0 else a for a in angle]
        if sum(angle)>len(angle)*pi:
            angle=[a-2*pi for a in angle]
    return [(1.17*p[1]+.19+.145*s,.45+offset+.017*a) for p,a in zip(points,angle)]


def wood_surface(scene):
    """Short checks, weathering and a less even reflection from the plank faces."""
    mat=bpy.data.materials['抬箱・磨舊杉板']
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    nodes=nt.nodes
    link=nt.links.new
    # Keep the stock longitudinal grain as the low contrast base, with
    # end cuts projected across the length of the board.
    warp=next(n for n in nodes if n.type=='VECT_MATH' and n.inputs[1].default_value[1]==38.)
    warp.inputs[1].default_value=(7.5,30.,1.)
    grain=next(n for n in nodes if n.type=='TEX_NOISE')
    grain.inputs['Distortion'].default_value=.82
    ramp=next(n.color_ramp for n in nodes if n.type=='VALTORGB')
    for el,c in zip(ramp.elements,[(.45,.46,.48,1.),(.64,.73,.81,1.),(.91,1.,1.08,1.)]):
        el.color=c
    def node(key,x,y):
        n=nodes.new('ShaderNode'+key)
        n.location=x,y
        return n
    uv=node('TexCoord',-1800,-2910)
    split=node('SeparateXYZ',-1630,-2910)
    link(uv.outputs['UV'],split.inputs[0])
    c=node('CombineXYZ',-960,-2930)
    # Mirror the wood sample *per shading point*, not per triangle corner.
    for i,(freq,scale,offset) in enumerate(((5.35,119/756,9/756),(15.,32/567,1.-428/567))):
        y=-2920-i*246
        mul=node('Math',-1460,y)
        mul.operation='MULTIPLY'
        mul.inputs[1].default_value=freq
        link(split.outputs[i],mul.inputs[0])
        wrap=node('Math',-1300,y)
        wrap.operation='PINGPONG'
        wrap.inputs[1].default_value=1.
        link(mul.outputs[0],wrap.inputs[0])
        shift=node('Math',-1130,y)
        shift.operation='MULTIPLY_ADD'
        shift.inputs[1].default_value=scale
        shift.inputs[2].default_value=offset
        link(wrap.outputs[0],shift.inputs[0])
        link(shift.outputs[0],c.inputs[i])
    tex=node('TexImage',-764,-3030)
    tex.image=bitmap('grip')
    link(c.outputs[0],tex.inputs[0])
    diffuse=node('MixRGB',-422,-2900)
    diffuse.inputs[0].default_value=.275
    link(bs.inputs['Base Color'].links[0].from_socket,diffuse.inputs[1])
    link(tex.outputs[0],diffuse.inputs[2])
    link(diffuse.outputs[0],bs.inputs['Base Color'])
    dent=node('Bump',-378,-3190)
    dent.inputs['Distance'].default_value=.0032
    dent.inputs['Strength'].default_value=.61
    link(tex.outputs[0],dent.inputs['Height'])
    link(bs.inputs['Normal'].links[0].from_socket,dent.inputs['Normal'])
    link(dent.outputs[0],bs.inputs['Normal'])
    for label in ('榫板貨箱・雙耳鐵把','卸貨墊木'):
        obj=scene.objects[label]
        mesh=obj.data
        uv=mesh.uv_layers.active.data
        for face in mesh.polygons:
            if mesh.materials[face.material_index]!=mat:continue
            cx,cy,cz=face.center
            if label=='卸貨墊木':
                # Shift each beam along the grain. Keep the top and side
                # coordinates continuous across the triangulation diagonal.
                offset=(.36 if cx>1.2 else .25)+(.096 if cy>0 else -.063)
                for i in face.loop_indices:
                    x,y,z=mesh.vertices[mesh.loops[i].vertex_index].co
                    uv[i].uv=(x*.73+offset, (.89*z if abs(face.normal.z)<.55 else .98*y)+offset*1.37)
            elif abs(cx)>.57:
                # The sawn ends and the shaft have different grain directions.
                strip=grip_coordinates([mesh.vertices[v].co for v in face.vertices])
                for i,point in zip(face.loop_indices,strip):
                    uv[i].uv=point
        bevel=obj.modifiers.new('磨耗的板緣','BEVEL')
        bevel.width=.0026
        bevel.segments=3
        bevel.limit_method='ANGLE'
        bevel.angle_limit=.835
        bevel.use_clamp_overlap=True
        bevel.harden_normals=True
