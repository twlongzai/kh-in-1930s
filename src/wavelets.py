"""Sheltered ripples at the waterline of the quay and moored ships.

Measure the hull sections before the small craft pitch and roll. Use
their signed distances for the shape keys and moving surface. Displacement
and its analytic bound remain in swell.py. Distances are in metres.
"""
from math import cos,sin
import numpy as np


def _waterline(obj,z):
    """Intersect the shell plates at the actual datum in world coordinates."""
    mesh=obj.data
    coords=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',coords.ravel())
    # import_geometry has already applied the yaw and set the pivot.
    # These are the untouched calm-water coordinates, before animation.
    coords=coords.astype('d')+np.asarray(obj.location)
    ids=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',ids)
    triangles=coords[ids].reshape(-1,3,3)
    h=triangles[:,:,2]
    slices=triangles[(h.min(1)<z)&(h.max(1)>=z)&(np.ptp(h,axis=1)>.141)]
    ends=np.roll(slices,-1,axis=1)
    crosses=(slices[:,:,2]<z)!=(ends[:,:,2]<z)
    a,b=slices[crosses],ends[crosses]
    t=(z-a[:,2])/(b[:,2]-a[:,2])
    return (a[:,:2]+t[:,None]*(b-a)[:,:2]).reshape(-1,2,2)


def field(scene,water,xyz):
    """Compute distances at rest, before baking either waves or boat motion.

    The unsigned field includes the quay and three steamers. At a steel
    side its bilinear interpolation never reaches zero, even if the water
    touches the plate. Store a second field, signed across each hull, for
    the fine waterline. Include launches tied to the same quay.
    """
    from hawser import INSHORE
    xy=xyz[:,:2].astype('d')
    distance=np.clip(np.abs(xy[:,1]+65.036),0.,5.)
    signed=np.full(len(xy),5.,'d')
    names=['繫泊貨輪 '+str(i) for i in range(3)]+['小船 '+str(i) for i in INSHORE]
    ships={obj.get('source_name'):obj for obj in scene.objects if obj.get('source_name') in names}
    assert len(ships)==len(names)
    for name in names:
        edges=_waterline(ships[name],water.location.z)
        assert len(edges)>128,(name,len(edges))
        lo,hi=edges.min((0,1)),edges.max((0,1))
        middle=(lo+hi)*.5
        take=((xy>=lo-5.)&(xy<=hi+5.)).all(1)
        p=xy[take]
        score=np.full(len(p),np.inf)
        outside=np.ones(len(p),bool)
        for a,b in edges:
            d=b-a
            denom=np.dot(d,d)
            if denom<1.e-10:continue
            x,y=p[:,0]-a[0],p[:,1]-a[1]
            t=np.clip((x*d[0]+y*d[1])/denom,0.,1.)
            ds=(x-t*d[0])**2+(y-t*d[1])**2
            update=ds<score
            # The contour surrounds its midpoint. Select the outward
            # side of the nearest segment regardless of triangle order.
            v=a-middle
            facing=v[0]*d[1]-v[1]*d[0]
            outside[update]=(x[update]*d[1]-y[update]*d[0])*facing>=0
            np.minimum(score,ds,out=score)
        r=np.minimum(5.,np.sqrt(score))
        if name.startswith('繫泊貨輪 '):distance[take]=np.minimum(distance[take],r)
        signed[take]=np.minimum(signed[take],np.where(outside,r,-r))
    for attr,values in (('泊地距離',distance),('泊船舷距',signed)):
        column=water.data.attributes.new(attr,'FLOAT','POINT')
        column.data.foreach_set('value',values.astype('f'))
    print('Waterline samples',int(np.sum(distance<.49)),'wall or steamer,',
          int(np.sum(abs(signed)<.49)),'six tied hulls')
    return signed.astype('f')


def surface(scene,mat):
    """Coherent local advection and broken flecks of air at the steel edge."""
    nt=mat.node_tree
    link=nt.links.new
    def node(kind,x,y,label):
        ob=nt.nodes.new('ShaderNode'+kind)
        ob.location=(x,y)
        ob.label=label
        return ob
    def scale(inp,lo,hi,x,y,label,output=(0.,1.)):
        q=node('MapRange',x,y,label)
        q.interpolation_type='SMOOTHSTEP'
        link(inp,q.inputs[0])
        for pin,v in zip(list(q.inputs)[1:],(lo,hi,*output)):
            pin.default_value=v
        return q.outputs[0]
    def multiply(a,b,x,y,label):
        q=node('Math',x,y,label)
        q.operation='MULTIPLY'
        link(a,q.inputs[0])
        if isinstance(b,float):q.inputs[1].default_value=b
        else:link(b,q.inputs[1])
        return q.outputs[0]
    bs=nt.nodes.get('Principled BSDF')
    base=bs.inputs['Base Color'].links[0].from_socket
    source=node('Attribute',-2713,-2391,'距岸壁及繫泊船')
    source.attribute_name='泊地距離'
    strip=scale(source.outputs['Fac'],.138,.735,-2451,-2429,'近岸',(1.,0.))
    shelter=scale(source.outputs['Fac'],.187,3.867,-2451,-2791,'背風面',(.721,1.))
    pos=node('TexCoord',-2991,-3087,'泊地座標').outputs['Object']
    fps=scene.render.fps/scene.render.fps_base
    def drift(rate,heading,y):
        q=node('VectorMath',-2709,y,'風浪平移')
        q.operation='ADD'
        link(pos,q.inputs[0])
        for f in (1,scene.frame_end):
            v=-rate*(f-1)/fps
            q.inputs[1].default_value=(v*cos(heading),v*sin(heading),0.)
            q.inputs[1].keyframe_insert('default_value',frame=f)
        return q.outputs[0]
    def noise(vector,hz,x,y,name):
        w=node('TexNoise',x,y,name)
        link(vector,w.inputs[0])
        w.inputs['Scale'].default_value=hz
        w.inputs['Detail'].default_value=3.4
        w.inputs['Roughness'].default_value=.607
        return w.outputs['Fac']
    small=drift(.134,1.078,-3340)
    broad=drift(.318,1.591,-3042)
    gust=scale(noise(broad,.147,-2252,-3233,'風紋疏密'),.29,.728,-1993,-3213,'風力',(.683,1.279))
    influence=multiply(gust,shelter,-1662,-3084,'有效波幅')
    for i,bump in enumerate([q for q in nt.nodes if q.type=='BUMP']):
        old=bump.inputs['Strength'].default_value
        amount=multiply(influence,old,-1410,-2972-i*205,'漣漪強弱')
        link(amount,bump.inputs['Strength'])
    for i,w in enumerate([q for q in nt.nodes if q.type=='TEX_NOISE' and q.noise_dimensions=='4D']):
        shift=node('VectorMath',-1621,-3702-i*279,'風向')
        shift.operation='MULTIPLY'
        shift.inputs[1].default_value=(.63,1.73,1.) if i else (.71,1.427,1.)
        link(small if i else broad,shift.inputs[0])
        link(shift.outputs[0],w.inputs[0])
    current=noise(small,3.071,-2007,-3674,'沖刷')
    froth=noise(small,39.49,-2007,-4091,'氣泡')
    wet=scale(current,.447,.732,-1755,-3742,'碎浪')
    pearls=scale(froth,.481,.701,-1755,-4230,'泡沫',(.036,.437))
    breaking=multiply(strip,wet,-1214,-3937,'濺水帶')
    tips=multiply(breaking,pearls,-1019,-3963,'亮邊')
    mix=node('MixRGB',-817,-3981,'風痕與回流')
    link(tips,mix.inputs[0])
    link(base,mix.inputs[1])
    mix.inputs[2].default_value=(.327,.364,.312,1.)
    link(mix.outputs[0],bs.inputs['Base Color'])
    rough=scale(gust,.678,1.278,-692,-3011,'水面光澤',(.043,.081))
    link(rough,bs.inputs['Roughness'])
    action=nt.animation_data
    assert action and not action.drivers
    curves=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    for curve in curves:
        if '.inputs[1].default_value' in curve.data_path:
            for key in curve.keyframe_points:key.interpolation='LINEAR'
            curve.update()
    _contact(bs,link,node,scale,pos,current,froth)
    print('Waterline band',len(curves),'animated signals')


def _contact(bs,link,node,scale,pos,current,air):
    """Soften the reflected paint only where crestlets meet a moored hull."""
    def old(name):
        return bs.inputs[name].links[0].from_socket
    def calc(op,a,b,x,y,label):
        q=node('Math',x,y,label)
        q.operation=op
        link(a,q.inputs[0])
        if isinstance(b,float):q.inputs[1].default_value=b
        elif b is not None:link(b,q.inputs[1])
        return q.outputs[0]
    attr=node('Attribute',-2789,-4791,'繫泊六船水線')
    attr.attribute_name='泊船舷距'
    width=calc('ABSOLUTE',attr.outputs['Fac'],None,-2572,-4791,'兩側取距')
    band=scale(width,.023,.316,-2323,-4671,'觸水線',(1.,0.))
    strip=scale(width,.058,1.217,-2323,-5138,'反射帶',(.763,0.))
    # The air pinched at a crest breaks into small irregular patches.
    # Read the actual animated height and the existing advected texture.
    sep=node('SeparateXYZ',-2468,-5534,'局部波高')
    link(pos,sep.inputs[0])
    swell=scale(sep.outputs[2],-.023,.019,-2227,-5485,'波冠',(.152,1.))
    phase=calc('MULTIPLY',current,8.254,-1947,-4843,'短波相差')
    flank=calc('MULTIPLY',attr.outputs['Fac'],27.149,-1950,-5108,'近舷起伏')
    phase=calc('ADD',phase,flank,-1694,-4939,'波差')
    echo=calc('SINE',phase,None,-1420,-4949,'回波')
    normals=node('Bump',-919,-5048,'局部反射轉折')
    link(strip,normals.inputs['Strength'])
    normals.inputs['Distance'].default_value=.0085
    link(echo,normals.inputs['Height'])
    link(old('Normal'),normals.inputs['Normal'])
    link(normals.outputs['Normal'],bs.inputs['Normal'])
    wet=scale(current,.428,.647,-1863,-5442,'沿舷碎波',(0.,1.))
    mist=scale(air,.352,.672,-1861,-5845,'消散',(.079,.934))
    crest=calc('MULTIPLY',swell,wet,-1461,-5428,'局部水沫')
    edge=calc('MULTIPLY',crest,band,-1128,-5518,'船旁水沫')
    froth=calc('MULTIPLY',edge,mist,-882,-5571,'薄亮邊')
    rough=calc('MULTIPLY',edge,.315,-691,-5286,'碎波糙度')
    rough=calc('ADD',rough,old('Roughness'),-479,-5261,'混合糙度')
    link(rough,bs.inputs['Roughness'])
    mix=node('MixRGB',-428,-5678,'沿舷碎沫')
    link(froth,mix.inputs[0])
    link(old('Base Color'),mix.inputs[1])
    mix.inputs[2].default_value=(.448,.462,.423,1.)
    link(mix.outputs[0],bs.inputs['Base Color'])
