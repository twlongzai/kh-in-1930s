"""Creases travel with the donor hand, even at intermediate finger poses."""
from functools import lru_cache
import numpy as np


@lru_cache(maxsize=4)
def creases():
    from grasp import bind,nail_plates,ease
    from handmesh import palm
    values=np.zeros((len(palm()[0]),3),'f')
    owner=np.zeros(len(values))
    for j,(ids,w,s,lat,deep,st) in enumerate(bind()[1]):
        # Local warp between the two interphalangeal joints. The crease
        # is wider at the base and stops before the lateral nail fold.
        bend=.00112*np.sin(238*lat+.97*j)+.00044*np.sin(317*lat-1.13*j)
        width=st[2]-st[1]
        folded=(s-st[1]+bend)/width+.50
        below=s<st[1]-.009
        folded[below]=.5+(s[below]-st[1]+bend[below]+.009)/st[1]-.009/width
        back=ease((.00095-deep)/.006)
        gate=w*back*ease((st[2]+.0057-s)/.0035)*ease((s-.002)/.009)
        gate*=.72+.245*np.sin(311*lat+.74*j)+.033*np.cos(570*lat+.63*j)
        gate*=1.-.32*ease((s-st[1]-.004)/.012)
        use=w>owner[ids]
        tid=ids[use]
        values[tid,0]=folded[use]
        values[tid,1]=gate[use]
        owner[tid]=w[use]
    values[:,2]=nail_plates()
    assert np.isfinite(values).all() and values[:,1].max()>.67
    return values


def mark(mesh,fields):
    layer=np.zeros((len(mesh.vertices),3),'f')
    assert len(fields)==2
    for start,values in fields:
        layer[start:start+len(values)]=values
    joint=mesh.attributes.new('FingerFold','FLOAT_VECTOR','POINT')
    joint.data.foreach_set('vector',layer.ravel())


def detail(node,link,attr,combine,pigment,height):
    """Break up the narrow light and shadow at each dorsal skin fold."""
    xyz=attr('FingerFold',-1660,-1550)
    channels=node('SeparateXYZ','Along finger / knuckle / nail',-1430,-1550)
    link(xyz,channels.inputs[0])
    phase=node('Math','Between joints',-1220,-1550)
    phase.operation='FRACT'
    link(channels.outputs[0],phase.inputs[0])
    folds=node('ValToRGB','Interrupted extensor folds',-1010,-1550)
    link(phase.outputs[0],folds.inputs[0])
    shape=folds.color_ramp
    shape.interpolation='EASE'
    shape.elements[0].color=shape.elements[1].color=(1.,1.,1.,1.)
    for u,v in ((.295,1.),(.356,.814),(.389,1.034),(.454,1.026),
                (.487,.628),(.522,1.096),(.578,1.),(.621,.862),(.657,1.)):
        shape.elements.new(u).color=(v,v*.984+.016,v*1.036-.036,1.)
    groove=combine((1.,1.,1.,1.),folds.outputs[0],'MIX',channels.outputs[1],
                   'Folds fade into the side of each finger',-712,-1550)
    pigment=combine(pigment,groove,'MULTIPLY',.89,'Crease shadows',-506,-1632)
    pigment=combine(pigment,(1.114,1.195,1.238,1.),'MULTIPLY',channels.outputs[2],
                    'Cool diffuse nail bed',-287,-1632)
    height=combine(height,groove,'ADD',.69,'Knuckle relief',-495,-1887)
    return pigment,height,channels


def weathering(make,link,attr,combine,bs,field):
    """Break up highlights on the back of a finger and keep a clear nail rim."""
    def node(kind,label,x,y):
        return make(kind,label,x,y-2550)
    def mix(a,b,mode,weight,label,x,y):
        return combine(a,b,mode,weight,label,x,y-2550)
    def ramp(pin,stops,label,x,y):
        n=node('ValToRGB',label,x,y)
        colors=n.color_ramp
        colors.interpolation='EASE'
        colors.elements[0].position=stops[0][0]
        colors.elements[-1].position=stops[-1][0]
        for pos,_ in stops[1:-1]:
            colors.elements.new(pos)
        for el,(_,value) in zip(colors.elements,stops):el.color=(*value,1.)
        link(pin,n.inputs[0])
        return n.outputs['Color']
    rest=attr('FingerRest',-1880,-2370)
    scale=node('MapRange','Fade out at the edges',-1430,432)
    scale.inputs[1].default_value=.024
    scale.inputs[2].default_value=.478
    scale.clamp=True
    link(field.outputs[1],scale.inputs[0])
    back=scale.outputs[0]
    fine=node('TexNoise','Fine skin grain',-1610,-263)
    fine.inputs['Scale'].default_value=559.
    fine.inputs['Detail'].default_value=2.3
    fine.inputs['Roughness'].default_value=.54
    link(rest,fine.inputs['Vector'])
    large=node('TexNoise','Broken highlights',-1620,46)
    large.inputs['Scale'].default_value=123.
    large.inputs['Detail'].default_value=3.8
    large.inputs['Roughness'].default_value=.57
    link(rest,large.inputs['Vector'])
    tint=ramp(large.outputs['Fac'],[(.266,(.715,.664,.633)),(.514,(.99,.965,.954)),(.749,(1.252,1.319,1.332))],
              'Dry joint pigment',-1320,25)
    wax=ramp(fine.outputs['Fac'],[(.32,(.742,.742,.742)),(.66,(.461,.461,.461))],
             'Irregular reflection',-1312,-269)
    pigment=bs.inputs['Base Color']
    diffuse=mix(pigment.links[0].from_socket,tint,'MULTIPLY',back,'Dorsal skin tone',-972,141)
    link(diffuse,pigment)
    rough=bs.inputs['Roughness']
    original=rough.links[0].from_socket if rough.is_linked else (rough.default_value,)*3+(1.,)
    blend=mix(original,wax,'MIX',back,'Dry finger ridges',-1002,-178)
    link(mix(blend,(.373,.373,.373,1.),'MIX',field.outputs[2],'Nail lustre',-762,-191),rough)
    height=mix((.51,.51,.51,1.),fine.outputs['Fac'],'MIX',back,'Shallow folds',-992,-443)
    bump=node('Bump','Finger surface relief',-738,-456)
    bump.inputs['Distance'].default_value=.000241
    bump.inputs['Strength'].default_value=.343
    link(height,bump.inputs['Height'])
    normal=bs.inputs['Normal']
    link(normal.links[0].from_socket,bump.inputs['Normal'])
    link(bump.outputs[0],normal)
