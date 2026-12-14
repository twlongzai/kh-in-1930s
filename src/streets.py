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
    plug(shader.inputs['Roughness'],fn('MULTIPLY_ADD',wear,-.56,rough))

def scatter(scene):
    rnd=random.Random(9173);U=rnd.uniform
    pts=[];faces=[];mats=[]
    # Shattered shell, gravel and curled foliage, densest at kerbs and the quay.
    def fragment(x,y,z,k):
        a=U(0,2*pi);u,v=cos(a),sin(a)
        start=len(pts);p=pts.append
        if k==1:
            r=U(.027,.068);w=U(.26,.54)*r
            for i in range(5):
                q=(i-2)*.5;f=U(.51,1.15)*w*math.sqrt(1-q*q);h=(q*q)*U(.006,.022)+.002
                for j in [-1,0,1]:
                    p((x+u*q*r-v*f*j,y+v*q*r+u*f*j,z+h+abs(j)*w*U(.15,.5)))
                if i:
                    for j in [0,1]:
                        b=start+(i-1)*3+j
                        faces.append((b,b+3,b+4,b+1));mats.append(5+(start%3))
        else:
            r=U(.004,.026 if k==2 else .014);w=r*U(.43,.96)
            p((x,y,z+.64*w));mat=rnd.randrange(5)
            for i in range(5):
                t=2*pi*i/5;f=U(.69,1.2)
                p((x+f*(u*r*cos(t)-v*w*sin(t)),y+f*(v*r*cos(t)+u*w*sin(t)),z+U(-.003,.002)))
                faces.append((start,start+i+1,start+1+(i+1)%5));mats.append(mat)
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
    mesh=bpy.data.meshes.new('散石・風落葉')
    mesh.from_pydata(pts,[],faces);mesh.update()
    for h in ['827365','726352','5a5044','9f8e7a','baad93','826236','746134','9d6b2b']:
        m=bpy.data.materials.new('Street • '+h)
        m.diffuse_color=tuple((c/255)**2.2 for c in bytes.fromhex(h))+(1.,)
        m.roughness=.84;mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',mats)
    obj=bpy.data.objects.new(mesh.name,mesh);scene.collection.objects.link(obj)

def light(scene):
    sun=next(o.data for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.angle=math.radians(1.18);sun.energy=3.45
    scene.world.node_tree.nodes.get('Background').inputs[1].default_value=1.28
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.19
    for i in range(4):
        x=9.+5.72*i
        data=bpy.data.lights.new('騎樓散射光 '+str(i+1),'AREA')
        data.shape='RECTANGLE';data.size=5.6;data.size_y=1.8
        data.energy=64.;data.color=(1.,.895,.769)
        o=bpy.data.objects.new(data.name,data);scene.collection.objects.link(o)
        o.location=(x,6.47,2.84)
        o.rotation_euler=Vector((.12,1.,-.56)).to_track_quat('-Z','Y').to_euler()
        o.visible_glossy=False
def apply(scene):
    road();scatter(scene);light(scene)
    print('Cart ruts, gravel, leaf litter and soft shop light',flush=True)
