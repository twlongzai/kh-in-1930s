"""Salt, ropework, rivet rows, rolled plate and work clothes for the quay close shot."""
import freight, bpy, math
from hawser import INSHORE, painter_bake
from math import pi,sin,cos
import numpy as np

def hardware():
    g=freight.geo
    # Scuttle rings and their dogs share the cable assembly. The plate
    # fasteners are integrated into each strake in the parent hull.
    for j in range(-11,0):
        x=j*1.5
        y=5.417-max(0,abs(x)-10)*.002
        def port(r,h):return (x+12.5+r*cos(t),-72+y+h,.795+r*sin(t))
        for i in range(32):
            t=i*pi/16
            p=port(.153,.102)
            if i%4==0:g.rod(port(.153,.114),port(.153,.132),.011,'796b51','metal',8)
            t+=pi/16
            g.rod(p,port(.153,.102),.029,'776b58','metal',8)
        g.rod((x+12.5,-72+y+.105,.795),(x+12.5,-72+y+.116,.795),.128,'2c3a39','glass',28)
    for x,y in [(-5.02,-62.87),(1.46,-63.33)]:
        laid_cable(g,x,y)


def laid_cable(g,x,y):
    """Continuous three-strand manila cable. The pitch runs through bends.

    Sweep a single twisted cross-section along the rope rather than using
    capped straight pieces. Keep the two free tails out of the load path.
    """
    left=x<0
    steps=154 if left else 188
    turns=4.56 if left else 5.69
    count=round(steps*turns)
    # Each turn settles into a slightly wider ellipse. A small transverse
    # drift and lifted end separate the wrap from the outer turns.
    points=[]
    for i in range(count+1):
        q=i/steps
        t=2*pi*(q-.32 if left else q+.10)
        r=.137+q*.066+.022*sin(3*t+x)+.014*cos(2*t+y)
        u=(1.26 if left else .934)*r*cos(t)+.025*sin(1.1*q)
        v=.914*r*sin(t)+.023*cos(1.79*q)+.097*u
        z=.0169+.011*max(0,cos(2*t+x))**5+.035*max(0.,1.-q*.74)
        points.append((x+u,y+v,z))
    cx,cy,cz=points[-1]
    sign=-1 if left else 1
    for j in range(1,95):
        t=j/94
        points.append((cx+t*sign*1.257,cy+sign*(.061*sin(7.1*t)+.061*t),
                       .0169+max(0,cz-.0169)*(1-t)+.0057*sin(t*11)**2))
    length=0.
    previous=None
    colours=('836240','886942','7d5d3d')
    for k,p in enumerate(points):
        if k:length+=math.dist(p,points[k-1])
        axis,up,_=g.axes(points[max(0,k-1)],points[min(len(points)-1,k+1)])
        phase=length*2*pi/.183
        ring=[]
        for i in range(18):
            angle=i*2*pi/18
            twist=3*(angle-phase)
            r=.0223+.00354*cos(twist)-.00114*cos(2*twist)
            r*=1+.028*sin(24*length+angle)
            q=g.add(g.mul(axis,cos(angle)*r),g.mul(up,sin(angle)*r))
            ring.append(g.add(p,q))
        if previous:
            for j in range(len(ring)):
                strand=(j/18-(length-.004)/.183)%1.
                tone=colours[int(strand*3)]
                g.quad(previous[j-1],previous[j],ring[j],ring[j-1],tone,'straw')
        if k==0 or k==len(points)-1:
            g.poly(ring if k else ring[::-1],'604932','straw')
        previous=ring
    # Whip the end to keep the lay from opening. A few fibres run past it.
    for idx,step in ((0,1),(-1,-1)):
        start=points[idx]
        a,b,c=g.axes(start,points[idx+step])
        for j in range(9):
            t=.0068*j+.007
            q=g.add(start,g.mul(c,t))
            g.rod(q,g.add(q,g.mul(c,.0068)),.0262,'695236','straw',15,.0253)
        for j in range(10):
            theta=2*pi*j/10
            d=g.add(g.mul(a,.013*cos(theta)),g.mul(b,.013*sin(theta)))
            q=g.add(start,d)
            end=g.add(g.add(start,g.mul(d,1.28)),g.mul(c,-.016-.009*cos(theta*3.63)))
            g.rod(q,end,.0039,'876c45','straw',6,.0014)

def age(ocean):
    m=ocean.copy()
    m.name='船體 • 風化鐵板'
    nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Metallic'].default_value=.32
    base=bs.inputs['Base Color'].links[0].from_socket
    def node(k,x,y):
        n=nt.nodes.new('ShaderNode'+k);n.location=(x,y);return n
    src=node('TexCoord',-1560,-870)
    warp=node('VectorMath',-1340,-870);warp.operation='MULTIPLY';warp.inputs[1].default_value=(4.,1.,.58)
    nt.links.new(src.outputs['Object'],warp.inputs[0])
    grain=node('TexNoise',-1110,-870);grain.inputs['Scale'].default_value=2.1;grain.inputs['Detail'].default_value=6.3
    nt.links.new(warp.outputs[0],grain.inputs[0])
    tint=node('ValToRGB',-830,-790)
    cr=tint.color_ramp
    cr.elements[0].position=.30;cr.elements[0].color=(.002,.003,.003,1)
    cr.elements[1].position=.68;cr.elements[1].color=(.126,.060,.029,1)
    cr.elements.new(.575).color=(.024,.025,.023,1)
    nt.links.new(grain.outputs[0],tint.inputs[0])
    blend=node('MixRGB',20,-820);blend.blend_type='ADD'
    blend.inputs[0].default_value=.65
    nt.links.new(base,blend.inputs[1]);nt.links.new(tint.outputs[0],blend.inputs[2]);nt.links.new(blend.outputs[0],bs.inputs['Base Color'])
    return m

def apply(s):
    freight._legacy('貨輪 • 鉚釘、舷窗與盤索',hardware,bpy.data.collections['碼頭鐵道・抬運'])
    old=bpy.data.materials['06  Metal'];m=age(old)
    for o in list(s.objects):
        if o.get('source_name','').startswith('繫泊貨輪'):
            for slot in o.material_slots:
                if slot.material==old:slot.material=m
        if o.get('freight',False):
            for slot in o.material_slots:
                if slot.material.name=='08  Fabric':slot.material=bpy.data.materials['Clothing • cotton and linen']
        if o.parent and o.parent.get('freight_head'):
            mat=o.material_slots[0].material.copy()
            mix=next(n for n in mat.node_tree.nodes if n.type=='MIX_RGB')
            mix.inputs[2].default_value=(.62,.44,.338,1.)
            o.material_slots[0].material=mat
    # A tiny wave-driven pitch about each fishing boat's long axis.
    for o in s.objects:
        if not o.get('source_name','').startswith('小船 '):continue
        i=int(o['group_index'])
        seed=int(o['source_name'].split()[-1])
        update=painter_bake(o) if seed in INSHORE else None
        z=o.location.z
        for frame in range(-6,1460,2 if update else 10):
            phase=frame/(14.+i%6)+i*1.302
            o.location.z=z+.032*sin(phase)
            o.rotation_euler.y=.007*cos(phase-.6)
            o.rotation_euler.x=.012*sin(phase*.76)
            o.keyframe_insert('location',index=2,frame=frame)
            o.keyframe_insert('rotation_euler',index=0,frame=frame)
            o.keyframe_insert('rotation_euler',index=1,frame=frame)
            if update:update(frame)
