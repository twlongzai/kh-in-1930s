"""Continuous metric road wear through the two side streets and harbour apron."""
import bpy, math, random
from mathutils import Vector
from math import cos,sin,pi

def road():
    nt=bpy.data.materials['12  Dirt'].node_tree
    shader=nt.nodes.get('Principled BSDF')
    def node(kind,x,y):
        n=nt.nodes.new('ShaderNode'+kind);n.location=(x,y);return n
    def source(key):return shader.inputs[key].links[0].from_socket
    def plug(inp,a):
        if isinstance(a,bpy.types.NodeSocket):nt.links.new(a,inp)
        else:inp.default_value=a
    base=source('Base Color');normal=source('Normal');rough=source('Roughness')
    pos=node('NewGeometry',-3740,-840).outputs['Position']
    axis=node('SeparateXYZ',-3510,-840);plug(axis.inputs[0],pos)
    xx,yy=axis.outputs[:2]
    ix=0
    def fn(op,a,b=0,c=0):
        nonlocal ix
        n=node('Math',-3230+184*(ix%13),-840-270*(ix//13));ix+=1
        n.operation=op
        for i,k in enumerate((a,b,c)):plug(n.inputs[i],k)
        return n.outputs[0]
    def noise(scale,y,vec=pos,detail=4.7):
        n=node('TexNoise',-3670,y)
        plug(n.inputs[0],vec);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.63
        return n.outputs[0]
    def dist(a,b):return fn('ABSOLUTE',fn('SUBTRACT',a,b))
    def falloff(d,scale):
        v=fn('MULTIPLY_ADD',d,-1/scale,1)
        return fn('MAXIMUM',v,0)
    slow=noise(.178,-1220);med=noise(1.45,-1640);fine=noise(18.6,-2060,detail=2.5)
    drift=fn('MULTIPLY_ADD',slow,1.4,-.7)
    def tracks(lateral):
        d=dist(lateral,drift)
        r=dist(d,2.07)
        centre=falloff(r,1.76)
        wheel=falloff(dist(r,.685),.17)
        return fn('MULTIPLY_ADD',wheel,.27,fn('MULTIPLY',centre,.28))
    a=tracks(yy);b=tracks(fn('ADD',xx,65.))
    c=tracks(fn('ADD',yy,57.))
    wear=fn('MAXIMUM',a,fn('MAXIMUM',b,c))
    lane=falloff(dist(yy,-32.),22.)
    slip=tracks(fn('SUBTRACT',xx,2.))
    approach=tracks(fn('ADD',yy,32.))
    wear=fn('MAXIMUM',wear,fn('MULTIPLY',lane,fn('MAXIMUM',slip,approach)))
    shoulder=fn('MAXIMUM',falloff(dist(fn('ABSOLUTE',yy),6.69),1.22),falloff(dist(dist(xx,-65.),7.28),.97))
    field=fn('MULTIPLY_ADD',slow,.87,fn('MULTIPLY',med,.6))
    field=fn('MULTIPLY_ADD',fine,.36,field)
    level=fn('MULTIPLY_ADD',wear,-.51,fn('MULTIPLY_ADD',shoulder,-.274,field))
    tint=node('ValToRGB',-430,-949);tint.label='Hardened cart ruts • windblown sand'
    cr=tint.color_ramp;cr.elements[0].position=.21;cr.elements[0].color=(.33,.271,.207,1)
    cr.elements[1].position=1.;cr.elements[1].color=(1.088,1.069,.995,1)
    e=cr.elements.new(.68);e.color=(.736,.693,.627,1)
    plug(tint.inputs[0],level)
    mul=node('VectorMath',221,-860);mul.operation='MULTIPLY'
    plug(mul.inputs[0],base);plug(mul.inputs[1],tint.outputs[0]);plug(shader.inputs['Base Color'],mul.outputs[0])
    bump=node('Bump',236,-1230)
    plug(bump.inputs['Normal'],normal);plug(bump.inputs['Height'],level)
    bump.inputs['Distance'].default_value=.045;bump.inputs['Strength'].default_value=.51
    plug(shader.inputs['Normal'],bump.outputs[0])
    gloss=fn('MULTIPLY_ADD',wear,-.56,rough)
    plug(shader.inputs['Roughness'],gloss)
    # Blend across a worn shoulder in world metres, using the same
    # gravel maps and orientation on both sides of the street edge.
    gravel=bpy.data.materials['20  Soil']
    maps={x.label.split(' / ')[-1]:x.image for x in gravel.node_tree.nodes if x.type=='TEX_IMAGE'}
    norm=next(x for x in gravel.node_tree.nodes if x.label=='Normalised fibre / grain')
    uv=node('VectorMath',-3650,-2480)
    uv.operation='MULTIPLY'
    metres=gravel['tile_m']
    uv.inputs[1].default_value=(1./metres,-1./metres,0.)
    plug(uv.inputs[0],pos)
    def sample(label,idx):
        tex=node('TexImage',-3270,-2430-352*idx)
        tex.image=maps[label]
        plug(tex.inputs['Vector'],uv.outputs[0])
        return tex.outputs[0]
    variation=fn('MULTIPLY_ADD',med,.564,fn('MULTIPLY_ADD',fine,.47,-.52))
    ridge=fn('ADD',variation,fn('ADD',yy,6.778))
    weight=fn('MINIMUM',fn('MAXIMUM',fn('MULTIPLY_ADD',ridge,-1.29,.353),0.),1.)
    gate=fn('MINIMUM',1.,fn('MAXIMUM',0.,fn('MULTIPLY_ADD',xx,-.0625,-5.5)))
    extent=fn('MINIMUM',1.,fn('MAXIMUM',0.,fn('MULTIPLY_ADD',yy,3.,24.3)))
    edge=fn('MULTIPLY',weight,fn('MULTIPLY',gate,extent))
    mono=node('RGBToBW',-2850,-2650)
    plug(mono.inputs[0],sample('diff',0))
    level=fn('MULTIPLY_ADD',mono.outputs[0],norm.inputs[1].default_value,norm.inputs[2].default_value)
    soil=node('VectorMath',-2570,-2670)
    soil.operation='SCALE'
    soil.inputs[0].default_value=tuple(((v/255+.055)/1.055)**2.4 for v in bytes.fromhex('9c8d73'))
    plug(soil.inputs['Scale'],level)
    nm=node('NormalMap',-2420,-2970)
    plug(nm.inputs['Color'],sample('nor_gl',1))
    nm.inputs['Strength'].default_value=.86
    for j,(slot,a,b) in enumerate((('Base Color',mul.outputs[0],soil.outputs[0]),
             ('Normal',bump.outputs[0],nm.outputs[0]),
             ('Roughness',gloss,fn('MULTIPLY_ADD',sample('rough',2),.68,.22)))):
        mix=node('MixRGB',574,-1597-270*j)
        mix.label='Weathered road shoulder'
        plug(mix.inputs[0],edge);plug(mix.inputs[1],a);plug(mix.inputs[2],b)
        plug(shader.inputs[slot],mix.outputs[0])

def scatter(scene):
    import ballast
    rnd=random.Random(9173);U=rnd.uniform
    pts=[];faces=[];mats=[]
    # Use only static walking surfaces, never the cargo or passers-by.
    # Include the actual taper at the road shoulder and each buried tie.
    import numpy as np
    from mathutils.bvhtree import BVHTree
    surfaces=[]
    for obj in scene.objects:
        label=obj.get('source_name','')
        if not label.startswith(('岸線・地被','雨溝與石緣','碼頭・貨棧 ')):continue
        yard=label.startswith('碼頭・貨棧 ')
        if yard and abs(int(label.split()[-1]))>1:continue
        mesh=obj.data
        co=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',co.ravel())
        m=np.asarray(obj.matrix_world)
        points=co@m[:3,:3].T+m[:3,3]
        ids=np.empty((len(mesh.loop_triangles),3),'i')
        mesh.loop_triangles.foreach_get('vertices',ids.ravel())
        triangles=points[ids]
        h=triangles[:,:,2]
        take=(h.max(1)<(.025 if yard else .16))&(h.min(1)>-.14)
        if yard:take&=(np.abs(triangles[:,:,1]+60).max(1)<1.08)
        surfaces.append(triangles[take])
    vertices=np.concatenate(surfaces).reshape(-1,3)
    floor=BVHTree.FromPolygons(vertices.tolist(),np.arange(len(vertices)).reshape(-1,3).tolist(),
                               all_triangles=True)
    def settle(start,scatter_id,x,y,z,leaf):
        local=[(a-x,b-y,c-z) for a,b,c in pts[start:]]
        # Keep the railheads and the central load-bearing path clear.
        # Shift to the shoulder without consuming the shared random stream.
        track=y<-50
        if track:
            y=max(y,-64.391)
            d=abs(y+60.)
            if abs(d-.534)<.151 or (abs(x)<5.6 and d<.685):
                y=-60.+(-1 if y< -60. else 1)*(.984+.293*cos(.619*scatter_id))
        for j in range(18):
            r=.058*math.sqrt(j)
            a=j*2.4+scatter_id*.137
            u,v=x+r*cos(a),y+r*sin(a)
            if track and (v< -64.47 or abs(abs(v+60.)-.534)<.128 or
                          (abs(u)<5.6 and abs(v+60.)<.662)):continue
            if track and not leaf and ballast.near_tie(u,v):continue
            heights=[]
            for dx,dy,_ in local:
                hit=floor.ray_cast((u+dx,v+dy,.199),(0.,0.,-1.),.37)[0]
                if hit is None:break
                heights.append(hit.z)
            if len(heights)!=len(local) or max(heights)-min(heights)>.005:continue
            for i,((dx,dy,dz),h) in enumerate(zip(local,heights)):
                # Every foot penetrates the ground slightly. The raised
                # shoulders and top keep their individual height.
                lift=dz-.001974 if leaf else dz
                pts[start+i]=(u+dx,v+dy,h+lift)
            return
        raise ValueError(('no support for grit or leaf',round(x,3),round(y,3)))
    # Shattered shell, gravel and curled foliage, densest at kerbs and the quay.
    scatter_id=0
    def fragment(x,y,z,k):
        nonlocal scatter_id
        a=U(0,2*pi);u,v=cos(a),sin(a)
        start=len(pts);p=pts.append
        if k==1:
            r=U(.027,.068);w=U(.26,.54)*r
            # Use a fixed number of draws per blade. Changes to the mesh
            # should not reshuffle the grit or the next cluster of leaves.
            shape=[rnd.random() for _ in range(25)]
            base=5+int(shape[0]*3.)
            vein=8+int(shape[0]*3.)
            twist=shape[1]-.5
            down=-1 if shape[2]<.5 else 1
            hollow=.096+.144*shape[3]
            lift=.0014+.0057*shape[4]
            for i,q in enumerate((-.99,-.837,-.574,-.291,0.,.281,.544,.811,.993)):
                f=w*(1.-q*q)**(.64+.29*shape[5])*(1.-.211*q)
                stem=q*q*w*(shape[6]-.5)*.44
                # A rolled edge tapers towards the tip. The flatter side
                # settles into the soil beside the midrib at mid-length.
                for j,t in enumerate((-1.,-.574,-.024,.024,.574,1.)):
                    rough=shape[7+i+(9 if t>0 else 0)]
                    dx=q*r+(abs(t)**2)*(.0037*rough-.0021)*(1.-q*q)
                    dy=stem+t*f*(.843+.26*rough)
                    edge=abs(t)**1.4
                    cup=hollow*(.132 if down*t>0 else 1.+twist*q)
                    h=lift*q*q*(1.+twist*q)+edge*f*cup
                    if down*t>0:h+=edge*(.0026*q*q-f*cup*(1.-q*q))
                    p((x+u*dx-v*dy,y+v*dx+u*dy,z+.002+h))
                if i:
                    for j in range(5):
                        b=start+(i-1)*6+j
                        faces.append((b,b+6,b+7,b+1));mats.append(vein if j==2 else base)
            for side in (-1,1):
                dx=-r*1.134
                dy=w*(shape[6]-.5)*.545+side*.00042
                p((x+u*dx-v*dy,y+v*dx+u*dy,z+.002+lift*(1.-twist)*.83))
            faces.append((start+54,start+2,start+3,start+55));mats.append(vein)
        else:
            r=U(.004,.026 if k==2 else .014)*(.72 if y<-50 else 1.);w=r*U(.43,.96)
            mat=rnd.randrange(5)
            # The preceding fragments used two U draws for each of
            # five edges. Keep all following objects in the same slots.
            shape=[rnd.random() for _ in range(10)]
            stone,polys=ballast.fragment(r,w,a,shape)
            for dx,dy,dz in stone:p((x+dx,y+dy,z+dz))
            for poly in polys:
                faces.append(tuple(start+i for i in poly))
                mats.append(mat)
        settle(start,scatter_id,x,y,z,k==1)
        scatter_id+=15 if k==1 else 6
    for n in range(6700):
        if n<2500:x,y,z=U(-41,32),U(-6.5,6.5),0.
        elif n<4800:x,y,z=U(-72.2,-58),U(-20,28),-.001
        else:x,y,z=U(-14,13),U(-64,-52),-.006
        fragment(x,y,z,0)
    for j in range(540):
        side=rnd.choice([-1,1])
        if j<225:x,y,z=U(-45,34),side*U(5.57,6.47),0.
        elif j<430:x,y,z=-65+side*U(6.15,7.16),U(-22,39),-.001
        else:x,y,z=U(-11,12),U(-64.7,-56),-.006
        for n in range(rnd.randrange(8,39)):
            fragment(x+rnd.gauss(0,.38),y+rnd.gauss(0,.26),z,1 if rnd.random()<.079 else 2)
    for j in range(92):
        x=rnd.uniform(-157,-121)
        y=-6.694+.236*sin(x*.853)+rnd.gauss(0.,.613)
        for k in range(rnd.randrange(4,13)):
            u=x+rnd.gauss(0.,.373)
            v=y+rnd.gauss(0.,.177)
            z=.002-.014*min(1.,max(0.,(-6.85-v)/.812))
            fragment(u,v,z,1 if rnd.random()<.017 else 2)
    mesh=bpy.data.meshes.new('散石・風落葉')
    mesh.from_pydata(pts,[],faces);mesh.update()
    for h in ['827365','726352','5a5044','9f8e7a','baad93','6f593a','675a39','77573a','856d4e','796944','8c6e4b']:
        m=bpy.data.materials.new('Street • '+h)
        m.diffuse_color=tuple((c/255)**2.2 for c in bytes.fromhex(h))+(1.,)
        m.use_nodes=True
        shader=m.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=m.diffuse_color
        shader.inputs['Roughness'].default_value=.884
        shader.inputs['Specular IOR Level'].default_value=.181
        mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',mats)
    mesh.polygons.foreach_set('use_smooth',[m>=5 for m in mats])
    obj=bpy.data.objects.new(mesh.name,mesh);scene.collection.objects.link(obj)

def light(scene):
    sun=next(o.data for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.angle=math.radians(2.27)
    sun.energy=3.32
    scene.world.node_tree.nodes.get('Background').inputs[1].default_value=1.25
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.16
    for i in range(4):
        x=9.+5.72*i
        data=bpy.data.lights.new('騎樓散射光 '+str(i+1),'AREA')
        data.shape='RECTANGLE';data.size=5.6;data.size_y=1.8
        data.energy=64.;data.color=(1.,.895,.769)
        o=bpy.data.objects.new(data.name,data);scene.collection.objects.link(o)
        o.location=(x,6.47,2.84)
        o.rotation_euler=Vector((.12,1.,-.56)).to_track_quat('-Z','Y').to_euler()
        o.visible_glossy=False
    # The north-facing shops have deep arcades. Reflect a small amount
    # of street light from outside, allowing pillars to occlude the bounce.
    for i,y in enumerate((3.08,10.49)):
        data=bpy.data.lights.new('店面反光・'+str(i+1),'AREA')
        data.shape='RECTANGLE'
        data.size=5.1
        data.size_y=2.67
        data.energy=102.+9.*i
        data.color=(1.,.917,.801)
        o=bpy.data.objects.new(data.name,data)
        scene.collection.objects.link(o)
        o.location=(-72.21,y,2.72)
        o.rotation_euler=Vector((-1.,.09-.16*i,-.274)).to_track_quat('-Z','Y').to_euler()
        o.visible_glossy=False

def apply(scene):
    road();scatter(scene);light(scene)
    print('Cart ruts, gravel, leaf litter and soft shop light',flush=True)
