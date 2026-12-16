"""Fit a round metal frame and two solid lenses to the posed HM08 head.

All dimensions here are millimetres in the skull frame. The pad beds and
ear rests are fitted to the actual skin of each actor. The resulting solids
join the same animated mesh as the skull, outside the expression masks.
"""
from functools import lru_cache

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


WEARERS=(138,140,172)
RIM,GLASS,PAD,TIP=6,7,8,9


@lru_cache(None)
def materials():
    def surface(label,colour,metal,rough):
        m=bpy.data.materials.new('眼鏡・'+label)
        m.use_nodes=True
        shader=m.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=(*colour,1.)
        shader.inputs['Metallic'].default_value=metal
        shader.inputs['Roughness'].default_value=rough
        return m

    metal=surface('鏡圈與鉸鏈',(.087,.063,.042),.84,.275)
    tip=surface('鏡腳護套',(.041,.022,.009),.04,.318)
    pad=surface('鼻墊',(.312,.185,.087),.07,.367)
    glass=surface('磨邊玻璃',(.985,.994,.988),0.,.019)
    nt=glass.node_tree
    shader=nt.nodes.get('Principled BSDF')
    shader.inputs['IOR'].default_value=1.514
    shader.inputs['Transmission Weight'].default_value=1.
    # Approximate the transmitted shadow of the clear lens without a
    # caustics pass. Camera rays traverse both polished optical surfaces.
    rays=nt.nodes.new('ShaderNodeLightPath')
    clear=nt.nodes.new('ShaderNodeBsdfTransparent')
    clear.inputs['Color'].default_value=(.953,.958,.955,1.)
    mix=nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(rays.outputs['Is Shadow Ray'],mix.inputs[0])
    nt.links.new(shader.outputs[0],mix.inputs[1])
    nt.links.new(clear.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],nt.nodes.get('Material Output').inputs['Surface'])
    return metal,glass,pad,tip


def curve(points):
    """Round a sequence of centre-line positions and wire radii."""
    v=np.asarray(points)
    p=np.vstack((v[0],v,v[-1]))
    t=np.arange(7)[:,None,None]/7.
    a,b,c,d=p[:-3],p[1:-2],p[2:-1],p[3:]
    pos=.5*(2.*b+(c-a)*t+(2.*a-5.*b+4.*c-d)*t*t+(-a+3.*b-3.*c+d)*t**3)
    return np.vstack((pos.transpose(1,0,2).reshape(-1,4),v[-1]))


def fit(local,faces,uv,slots,blink,actor):
    skin=[f for f,slot in zip(faces,slots) if slot==0]
    tree=BVHTree.FromPolygons(local*1000.,skin)
    vertices=[]

    def put(points):
        start=len(local)+len(vertices)
        vertices.extend(points)
        return list(range(start,start+len(points)))

    def face(indices,slot):
        faces.append(indices)
        uv.extend([(0.,0.)]*len(indices))
        slots.append(slot)

    def join(a,b,slot):
        for i in range(len(a)):
            face((a[i-1],a[i],b[i],b[i-1]),slot)

    def wire(path,axis,slot=RIM,closed=False):
        # Sweep a smooth tube. Caps on the short screws and the bent
        # ends of the ear pieces are real faces even in a rear view.
        xyz=path[:,:3]
        tangent=np.roll(xyz,-1,0)-np.roll(xyz,1,0) if closed else np.gradient(xyz,axis=0)
        tangent/=np.linalg.norm(tangent,axis=1)[:,None]
        v=np.cross(tangent,axis)
        v/=np.linalg.norm(v,axis=1)[:,None]
        u=np.cross(v,tangent)
        angle=2.*np.pi*np.arange(12)/12.
        circles=xyz[:,None,:]+path[:,3,None,None]*(u[:,None,:]*np.cos(angle)[:,None]
                                                   +v[:,None,:]*np.sin(angle)[:,None])
        rings=[put(circle) for circle in circles]
        for a,b in zip(rings,rings[1:]):
            join(a,b,slot)
        if closed:
            join(rings[-1],rings[0],slot)
        else:
            face(tuple(reversed(rings[0])),slot)
            face(tuple(rings[-1]),slot)

    def disk(pos,profile,count,slot):
        # Starting at the front pole, sweep outwards, over the bevel
        # and inwards to the rear pole. Opposed faces enclose the lens.
        angle=2.*np.pi*np.arange(count)/count
        u,v=np.cos(angle),np.sin(angle)
        a=put([pos(0.,0.,profile[0][1])])
        for r,h in profile[1:-1]:
            b=put([pos(x,y,h) for x,y in zip(r*u,r*v)])
            if len(a)==1:
                for i in range(count):
                    face((a[0],b[i-1],b[i]),slot)
            else:
                join(b,a,slot)
            a=b
        end=put([pos(0.,0.,profile[-1][1])])[0]
        for i in range(count):
            face((a[i-1],end,a[i]),slot)

    # Slightly different sizes and rake on the three men. The lens
    # centre sits below the eye, and the end pieces wrap around the face.
    width,height,rake={138:(22.8,21.1,.078),140:(23.3,21.9,.109),
                       172:(22.45,20.9,.092)}[actor]
    centre=31.9
    angle=np.arange(104)*2.*np.pi/104.
    r=np.linspace(0.,.941,14)
    lens=[(t,-.83-2.26*(1.-t*t)) for t in r]
    lens.extend([(.963,-.82),(.971,-.64),(.971,.58),(.963,.72)])
    lens.extend((t,.76-2.06*(1.-t*t)) for t in reversed(r))
    for side in (-1.,1.):
        def front(u,v,h):
            x=width*u
            z=height*v
            return (centre*side+x,-100.24+.115*x*side-rake*z+h,105.3+.15*side+z)

        ring=np.array([(*front(x,y,0.),.948+.046*y)
                       for x,y in zip(np.cos(angle),np.sin(angle))])
        wire(ring,(0.,1.,0.),closed=True)
        disk(front,lens,104,GLASS)

        def bed(u,v,h):
            x=side*(8.84-.87*v)+2.16*u
            z=96.7+4.72*v
            pt=tree.ray_cast((x,-164.,z),(0.,1.,0.))[0]
            return x,pt.y+h,z

        disk(bed,[(0.,-1.92),(.49,-1.79),(.82,-1.44),(.968,-1.05),(1.,-.69),
                  (.953,-.36),(.69,-.13),(.34,-.065),(0.,-.047)],32,PAD)
        x,y,z=bed(0.,0.,-1.64)
        wire(curve([(side*9.76,-102.35,100.87,.71),
                    (side*8.2,-100.5,98.25,.56),
                    (side*8.6,-96.04,98.32,.52),
                    (side*10.,y-1.67,97.79,.57),(x,y,z,.86)]),(1.,0.,0.))

        # The end piece turns into a narrow hinge and a domed hinge pin.
        end=centre+width
        wire(curve([(side*(end-.63),-98.12,109.25,1.08),
                    (side*(end+2.14),-97.78,109.83,1.26),
                    (side*60.87,-96.92,110.26,1.34),
                    (side*62.7,-95.36,110.32,1.12)]),(0.,0.,1.))
        wire(curve([(side*62.42,-95.69,108.25,.47),
                    (side*62.42,-95.69,108.42,.91),
                    (side*62.42,-95.69,112.15,.91),
                    (side*62.42,-95.69,112.37,.54)]),(1.,0.,0.))

        # The temple follows the skull then rests on the upper helix.
        # The bend drops behind it and returns towards the mastoid.
        def temple(y,z):
            h=tree.ray_cast((side*122.,y,z),(-side,0.,0.))[0]
            return abs(h.x)
        ear=temple(7.,124.)+3.78
        height_at_ear=max(h.z+np.sqrt(1.19**2-dx*dx)
                          for y in np.linspace(5.,17.,49)
                          for dx in np.linspace(-1.18,1.18,13)
                          if (h:=tree.ray_cast((side*(ear+dx),y,136.),(0.,0.,-1.))[0]) is not None)
        root=temple(-22.,114.)+2.74
        wire(curve([(62.32*side,-95.65,110.32,.83),
                    (64.74*side,-88.3,110.64,.945),
                    (69.24*side,-66.,111.4,.891),
                    (72.46*side,-46.,112.16,.842),
                    (root*side,-22.,113.18,.82)]),(1.,0.,0.))
        wire(curve([(root*side,-22.,113.18,.85),
                    ((root+.34)*side,-19.,113.27,1.19),
                    ((ear-.92)*side,-5.,height_at_ear+.4,1.22),
                    (ear*side,7.,height_at_ear+.005,1.16),
                    (ear*side,15.,height_at_ear+.065,1.2),
                    (ear*side,21.,height_at_ear-1.16,1.27),
                    ((ear-.69)*side,24.6,101.86,1.56),
                    ((temple(26.,93.)+2.11)*side,26.,93.,1.57),
                    ((temple(26.,90.)+2.32)*side,26.,90.,.89)]),(1.,0.,0.),TIP)
    gap=centre-width+.8
    wire(curve([(-gap,-103.1,110.1,1.06),(-6.83,-104.3,112.07,.92),
                (-3.7,-105.5,113.66,.88),(.18,-105.94,114.22,.87),
                (4.13,-105.41,113.71,.87),(7.1,-104.15,112.11,.92),
                (gap,-103.15,110.4,1.06)]),(0.,1.,0.))
    return np.vstack((local,np.asarray(vertices)*.001)),np.vstack((blink,np.zeros((len(vertices),3))))
