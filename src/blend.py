"""Build mesh, camera rig, daylight and materials in memory for the animated scene."""
import ast
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

SRC=Path(__file__).resolve().parent
ROOT=SRC.parent
DATA=ROOT/'work'
ASSETS=ROOT/'assets'
sys.path.insert(0,str(SRC))
from assets import names, sky

def layout():
    # Read only these literals. Importing geo directly would require Pillow inside Blender.
    tree=ast.parse((SRC/'geo.py').read_text())
    fields={}
    for n in tree.body:
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name):
            key=n.targets[0].id
            if key=='mats':
                fields[key]=ast.literal_eval(n.value.func.value).split() if isinstance(n.value,ast.Call) else ast.literal_eval(n.value)
            elif key in ('maps','scales'):
                fields[key]=ast.literal_eval(n.value)
    return fields['mats'],fields['maps'],fields['scales']

MATS,MAPS,SCALES=layout()
# Scene UVs already include geo.scales. Linear luminance means measured from
# the project diffuse images. Re-centre detail around each face's authored tint.
LUMA=dict(zip(names,[.2332,.1588,.0886,.1788,.1298,.197,.3039,.1683,.1222,.1152,.1108,.1696,.3744,.0622,.1319]))
# Controls for the amplitude of greyscale albedo and OpenGL tangent normals.
DETAIL={'plain':(.13,.10),'plaster':(.49,.56),'brick':(.62,.85),'wood':(.68,.69),
        'roof':(.67,.92),'stone':(.71,.88),'metal':(.24,.26),'fabric':(.14,.24),
        'grass':(.78,.77),'leaf':(.32,.24),'dirt':(.90,.95),'asphalt':(.53,.91),
        'concrete':(.66,.68),'sand':(.85,.62),'straw':(.53,.53),'soil':(.76,.86)}

def image(path,raw=False):
    im=bpy.data.images.load(str(path),check_existing=True)
    if raw and im.colorspace_settings.name!='Non-Color':im.colorspace_settings.name='Non-Color'
    if im.packed_file is None:im.pack()
    return im

def node(tree,kind,x,y,label=''):
    n=tree.nodes.new('ShaderNode'+kind)
    n.location=x,y
    if label:n.label=label
    return n

def distance_veil():
    """Match the direct-camera extinction curve of the real-time harbour shader."""
    label='港灣水氣  •  Aerial perspective'
    if label in bpy.data.node_groups:return bpy.data.node_groups[label]
    nt=bpy.data.node_groups.new(label,'ShaderNodeTree')
    nt.interface.new_socket(name='Surface',in_out='INPUT',socket_type='NodeSocketShader')
    nt.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
    g_in=nt.nodes.new('NodeGroupInput')
    g_in.location=(280,250)
    g_out=nt.nodes.new('NodeGroupOutput')
    g_out.location=(785,106)
    link=nt.links.new
    depth=node(nt,'CameraData',-1070,0)
    d=depth.outputs['View Distance']
    # Treat near-field air as nearly clear, haze increasing beyond the street.
    density=node(nt,'MapRange',-862,0,'Extinction coefficient (1 / m)')
    density.interpolation_type='SMOOTHSTEP'
    density.clamp=True
    link(d,density.inputs[0])
    for i,f in enumerate((24,269,-.00048,-.00125),1):
        density.inputs[i].default_value=f
    power=node(nt,'Math',-648,0,'Optical depth')
    power.operation='MULTIPLY'
    link(d,power.inputs[0])
    link(density.outputs[0],power.inputs[1])
    transmission=node(nt,'Math',-457,0,'Direct transmission')
    transmission.operation='EXPONENT'
    link(power.outputs[0],transmission.inputs[0])
    amount=node(nt,'Math',-245,0,'Aerial veil')
    amount.operation='SUBTRACT'
    amount.inputs[0].default_value=1.
    link(transmission.outputs[0],amount.inputs[1])
    only=node(nt,'Math',15,0,'Camera only')
    only.operation='MULTIPLY'
    link(amount.outputs[0],only.inputs[0])
    path=node(nt,'LightPath',-240,-245)
    link(path.outputs['Is Camera Ray'],only.inputs[1])
    air=node(nt,'Emission',274,-178,'Marine haze')
    air.inputs[0].default_value=(.313,.367,.433,1.)
    air.inputs[1].default_value=1.
    mix=node(nt,'MixShader',550,88)
    link(only.outputs[0],mix.inputs[0])
    link(g_in.outputs[0],mix.inputs[1])
    link(air.outputs[0],mix.inputs[2])
    link(mix.outputs[0],g_out.inputs[0])
    return nt

def add_atmosphere(m):
    nt=m.node_tree
    out=nt.nodes.get('Material Output')
    surface=out.inputs['Surface']
    source=surface.links[0].from_socket
    group=node(nt,'Group',out.location.x,out.location.y)
    group.node_tree=distance_veil()
    group.width=220
    out.location.x+=320
    nt.links.new(source,group.inputs[0])
    nt.links.new(group.outputs[0],surface)
    # No energy enters the scene from this view-dependent colour correction.
    m.cycles.emission_sampling='NONE'

def setup_material(i):
    kind=MATS[i]
    m=bpy.data.materials.new(f'{i:02}  {kind.title()}')
    nt=m.node_tree
    link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    bs.location=(520,160)
    nt.nodes.get('Material Output').location=(920,160)
    def value(key,v):bs.inputs[key].default_value=v
    def plug(key,out):link(out,bs.inputs[key])
    value('Roughness',.68)
    value('Specular IOR Level',.31)
    tint=node(nt,'VertexColor',-390,480,'Face tint • sRGB')
    tint.layer_name='Tint'
    base=tint.outputs['Color']
    if kind=='sign':
        nt.nodes.remove(tint)
        img=node(nt,'TexImage',-150,360,'Hand-set atlas')
        img.image=image(DATA/'letters.png')
        img.extension='EXTEND'
        base=img.outputs[0]
        value('Roughness',.62)
    if kind in DETAIL:
        fac,strength=DETAIL[kind]
        name=names[MAPS[i]]
        m['tile_m']=SCALES[i]
        def source(mode,y,raw=True):
            tex=node(nt,'TexImage',-1180,y,name+' / '+mode)
            tex.image=image(ASSETS/f'{name}_{mode}.jpg',raw)
            return tex.outputs[0]
        mono=node(nt,'RGBToBW',-830,200)
        link(source('diff',250,False),mono.inputs[0])
        balance=node(nt,'Math',-590,220,'Normalised fibre / grain')
        balance.operation='MULTIPLY_ADD'
        balance.inputs[1].default_value=fac/LUMA[name]
        balance.inputs[2].default_value=1-fac
        link(mono.outputs[0],balance.inputs[0])
        product=node(nt,'VectorMath',-69,310,'Pigment × detail')
        product.operation='SCALE'
        link(base,product.inputs[0])
        link(balance.outputs[0],product.inputs['Scale'])
        cap=node(nt,'VectorMath',193,317,'Diffuse ceiling')
        cap.operation='MINIMUM'
        cap.inputs[1].default_value=(.9,.9,.9)
        link(product.outputs[0],cap.inputs[0])
        base=cap.outputs[0]
        rough=node(nt,'Math',-210,-80,'Reflective range')
        rough.operation='MULTIPLY_ADD'
        rough.inputs[1].default_value=.51 if kind=='metal' else .68
        rough.inputs[2].default_value=.13 if kind=='metal' else .22
        link(source('rough',-85),rough.inputs[0])
        plug('Roughness',rough.outputs[0])
        nm=node(nt,'NormalMap',-200,-368,'Tangent • OpenGL')
        nm.inputs['Strength'].default_value=strength
        link(source('nor_gl',-420),nm.inputs['Color'])
        plug('Normal',nm.outputs[0])
    if kind=='metal':
        value('Metallic',.62)
        value('Specular IOR Level',.52)
    elif kind=='fabric':
        value('Sheen Weight',.17)
    elif kind=='leaf':
        value('Sheen Weight',.08)
        # Reverse illumination on the thin edges of individual leaves.
        trans=node(nt,'BsdfTranslucent',600,446)
        link(base,trans.inputs[0])
        mix=node(nt,'MixShader',924,320)
        mix.inputs[0].default_value=.20
        link(bs.outputs[0],mix.inputs[1])
        link(trans.outputs[0],mix.inputs[2])
        out=nt.nodes.get('Material Output')
        out.location=(1160,280)
        link(mix.outputs[0],out.inputs[0])
    elif kind=='glass':
        value('Coat Weight',.6)
        value('Coat Roughness',.067)
        value('Roughness',.121)
        value('Transmission Weight',.36)
        value('Thin Wall',True)
        value('Specular IOR Level',.57)
    elif kind=='skin':
        value('Roughness',.57)
        value('Subsurface Weight',.06)
        value('Subsurface Scale',.004)
    elif kind=='water':
        value('Roughness',.136)
        value('IOR',1.333)
        value('Specular IOR Level',.85)
        value('Coat Weight',.16)
        value('Coat Roughness',.17)
        coord=node(nt,'TexCoord',-1240,-180)
        stretch=node(nt,'VectorMath',-1030,-175,'Ripples • metres')
        stretch.operation='MULTIPLY'
        stretch.inputs[1].default_value=(.57,1.76,.8)
        link(coord.outputs['Object'],stretch.inputs[0])
        prev=None
        for j,(size,dist,strength) in enumerate(((1.23,.063,.59),(7.2,.009,.37))):
            noise=node(nt,'TexNoise',-801,-37-400*j)
            link(stretch.outputs[0],noise.inputs['Vector'])
            noise.noise_dimensions='4D'
            drift=noise.inputs['W']
            drift.default_value=0
            drift.keyframe_insert('default_value',frame=1)
            drift.default_value=5.7 if j==0 else 15.8
            drift.keyframe_insert('default_value',frame=bpy.context.scene.frame_end)
            noise.inputs['Scale'].default_value=size
            noise.inputs['Detail'].default_value=3.1
            bump=node(nt,'Bump',-351+306*j,-57-300*j)
            link(noise.outputs[0],bump.inputs['Height'])
            bump.inputs['Distance'].default_value=dist
            bump.inputs['Strength'].default_value=strength
            if prev:link(prev,bump.inputs['Normal'])
            prev=bump.outputs[0]
        plug('Normal',prev)
    plug('Base Color',base)
    add_atmosphere(m)
    return m

def link_object(data,name,coll):
    obj=bpy.data.objects.new(name,data)
    coll.objects.link(obj)
    return obj

def collection(parent,name):
    coll=bpy.data.collections.new(name)
    parent.children.link(coll)
    return coll

def import_geometry(s):
    groups=json.loads((DATA/'groups.json').read_text())
    vertex=np.memmap(DATA/'scene.bin',dtype='<f4',mode='r').reshape(-1,9)
    assert len(vertex)==sum(q[2] for q in groups)
    geometry=collection(s.collection,'街區與港灣  •  Takao')
    matlib={}
    for index,(name,start,count,*bbox) in enumerate(groups):
        assert count%3==0 and count and start+count<=len(vertex)
        v=vertex[start:start+count]
        # Merge exact shared positions within each object, retaining corner UVs
        # and face colour at seams. Pivot at the ground of each object's bounds.
        pos=np.ascontiguousarray(v[:,:3])
        _,first,indices=np.unique(pos.view('V12').ravel(),return_index=True,return_inverse=True)
        origin=np.array([.5*(bbox[0]+bbox[3]),.5*(bbox[1]+bbox[4]),bbox[2]],'f')
        pos=pos[first]-origin
        mesh=bpy.data.meshes.new(name)
        mesh.vertices.add(len(pos))
        mesh.vertices.foreach_set('co',pos.ravel())
        mesh.loops.add(count)
        mesh.loops.foreach_set('vertex_index',indices.astype('i').ravel())
        mesh.polygons.add(count//3)
        mesh.polygons.foreach_set('loop_start',np.arange(0,count,3,dtype='i'))
        mesh.update(calc_edges=True)
        uv=mesh.uv_layers.new(name='Takao UV',do_init=False)
        coords=v[:,6:8].copy()
        coords[:,1]=1-coords[:,1]
        uv.uv.foreach_set('vector',coords.ravel())
        packed=v[:,8].copy().view('u1').reshape(-1,4)
        tags=packed[::3,3]
        distinct,slot=np.unique(tags,return_inverse=True)
        rgba=packed.astype('f')/255
        rgba[:,3]=1
        attr=mesh.color_attributes.new(name='Tint',type='BYTE_COLOR',domain='CORNER')
        attr.data.foreach_set('color_srgb',rgba.ravel())
        for k in distinct:
            if k not in matlib:
                matlib[k]=setup_material(int(k))
            mesh.materials.append(matlib[k])
        mesh.polygons.foreach_set('material_index',slot.astype('i').ravel())
        # Keep hard architectural edges square, smooth round and curved pieces.
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(49))
        mesh.update()
        obj=link_object(mesh,name,geometry)
        obj.location=origin
        obj['group_index']=index
        obj['source_name']=name
        if index%80==0: print('Mesh',index+1,'/',len(groups),name,flush=True)
    water_id=MATS.index('water')
    if water_id not in matlib:
        # The fast Metal sketch uses the datum. Cycles adds bounded moving
        # waves under the animated capillary normals and reflected light.
        import swell,wavelets
        pos,quads=swell.grid()
        mesh=bpy.data.meshes.new('高雄港水面')
        mesh.vertices.add(len(pos))
        mesh.vertices.foreach_set('co',pos.ravel())
        mesh.loops.add(len(quads))
        mesh.loops.foreach_set('vertex_index',quads)
        mesh.polygons.add(len(quads)//4)
        mesh.polygons.foreach_set('loop_start',np.arange(0,len(quads),4,dtype='i'))
        mesh.update(calc_edges=True)
        mesh.shade_smooth()
        attr=mesh.color_attributes.new(name='Tint',type='BYTE_COLOR',domain='CORNER')
        rgba=np.empty((len(quads),4),'f')
        rgba[:]=(.147,.268,.251,1.)
        attr.data.foreach_set('color_srgb',rgba.ravel())
        matlib[water_id]=setup_material(water_id)
        mesh.materials.append(matlib[water_id])
        water=link_object(mesh,'高雄港  •  Sea level',geometry)
        water.location.z=swell.DATUM
        sides=wavelets.field(s,water,pos)
        swell.keyframes(s,water,pos,sides)
    print('Imported',len(groups),'objects,',len(vertex)//3,'triangles,',len(matlib),'materials.',flush=True)

def lighting(s,coll):
    sun_direction=Vector((.48,-.63,.61)).normalized()
    world=bpy.data.worlds.new('晴空  •  Kloofendal')
    s.world=world
    nt=world.node_tree
    bg=nt.nodes.get('Background')
    env=node(nt,'TexEnvironment',-850,300,'Poly Haven • Kloofendal 4K')
    env.image=image(ASSETS/(sky+'.hdr'))
    def wire(a,b):nt.links.new(a,b)
    coord=node(nt,'TexCoord',-1430,275)
    spin=node(nt,'Mapping',-1190,290,'Sun azimuth')
    # The brightest HDRI point is at (2456,593) in a 4096 x 2048 equirectangle.
    spin.inputs['Rotation'].default_value[2]=(0.5-2456/4096)*2*math.pi-math.atan2(sun_direction.y,sun_direction.x)
    wire(coord.outputs['Generated'],spin.inputs['Vector'])
    wire(spin.outputs[0],env.inputs[0])
    # Replace the tiny solar disc with a matched directional light, for stable
    # sampling at sunset-facing specular angles and a single shadow direction.
    cap=node(nt,'VectorMath',-509,280,'Sky without solar disc')
    cap.operation='MINIMUM'
    cap.inputs[1].default_value=(6.5,6.5,6.5)
    wire(env.outputs[0],cap.inputs[0])
    wire(cap.outputs[0],bg.inputs[0])
    bg.inputs[1].default_value=.97
    light=bpy.data.lights.new('日光  •  South-east',type='SUN')
    light.energy=3.85
    light.angle=math.radians(.79)
    light.color=(1,.942,.836)
    obj=link_object(light,light.name,coll)
    obj.location=sun_direction*72
    obj.rotation_euler=(-sun_direction).to_track_quat('-Z','Y').to_euler()

def camera(s,coll):
    samples=np.loadtxt(DATA/'camera.txt',ndmin=2)
    assert samples.shape[1]==7 and np.isfinite(samples).all()
    assert np.all((samples[:,6]>1)&(samples[:,6]<179))
    data=bpy.data.cameras.new('35 mm  •  Takao')
    data.sensor_fit='HORIZONTAL'
    data.sensor_width=36
    data.clip_start=.042
    data.clip_end=6500
    cam=link_object(data,'高雄  •  24 fps',coll)
    s.camera=cam
    cam.rotation_mode='QUATERNION'
    s.frame_start=1
    s.frame_end=len(samples)
    s.frame_set(1)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.region_3d.view_perspective='CAMERA'
                view.clip_start=.035
                view.clip_end=6500
                view.shading.color_type='VERTEX'
                view.overlay.show_overlays=False
    print('Camera frames',len(samples),'horizontal FOV',samples[:,6].min(),samples[:,6].max(),flush=True)

def configure(s):
    s.cycles.preview_samples=16
    s.render.resolution_x=3840
    s.render.resolution_y=2160
    s.render.resolution_percentage=100
    s.render.fps=24
    s.render.fps_base=1
    s.render.use_file_extension=True
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='8'
    s.render.filepath='//../frames/####'
    s.unit_settings.system='METRIC'
    s.unit_settings.scale_length=1
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=.12

def base_scene():
    from common import gpu
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='高雄 • 1930'
    configure(s)
    rig=collection(s.collection,'攝影與日光  •  Camera and sun')
    lighting(s,rig)
    camera(s,rig)
    import_geometry(s)
    bpy.context.view_layer.update()
    gpu(s)
    return s
