"""Salt, ropework, rivet rows, rolled plate and work clothes for the quay close shot."""
import freight, bpy, math, random
from math import pi,sin,cos
import numpy as np

def hardware():
    g=freight.geo
    rng=random.Random(7641)
    def hull(x,z):
        taper=1.-max(0,abs(x)-10.125)*(.002/7.125)
        if x< -17.25:taper=.998-(abs(x)-17.25)*.0065
        return 5.5*(.967+.033*(z-.28)/3.16)*taper+.019
    def pt(x,z,off=0):return (x+12.5,-72+hull(x,z)+off,z-1.65)
    def rivet(x,z):
        g.rod(pt(x,z,-.014),pt(x,z,.012),.019,rng.choice(['585349','595c56','403f3b','4d4943']),'metal',7,.011)
    for j in range(4):
        z=.42+.795*j
        for k in range(7):
            x=-18.7+3.05*k+(j%2)*.55
            g.rod(pt(x,z),pt(x,z+.795),.011,'4c4540','metal',6)
            for n in range(6):rivet(x+.04,z+.067+.13*n)
        for k in range(19):
            x=-19.+k
            g.rod(pt(x,z),pt(x+1,z),.009,'50493c','metal',6)
            for n in range(7):rivet(x+n/7,z+.042)
    for j in range(-11,0):
        x=j*1.5
        y=5.417-max(0,abs(x)-10)*.002
        def port(r,h):return (x+12.5+r*cos(t),-72+y+h,1.03+r*sin(t))
        for i in range(32):
            t=i*pi/16
            p=port(.153,.102)
            if i%4==0:g.rod(port(.153,.114),port(.153,.132),.011,'796b51','metal',8)
            t+=pi/16
            g.rod(p,port(.153,.102),.029,'776b58','metal',8)
        g.rod((x+12.5,-72+y+.105,1.03),(x+12.5,-72+y+.116,1.03),.128,'2c3a39','glass',28)
    for x,y in [(-5.02,-62.32),(1.11,-63.33)]:
        last=None
        for i in range(238):
            t=2*pi*i/36
            r=.236+.049*i/36+.007*sin(t*3.7)
            p=(x+1.17*r*cos(t),y+.84*r*sin(t),.022+.007*cos(t*3))
            if last:g.rod(last,p,.0235,'887046','straw',7)
            last=p
        for j in range(1,16):
            p=(last[0]+.077,last[1]+.072*sin(.47*j),.021)
            g.rod(last,p,.0235,'826343','straw',7)
            last=p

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
        z=o.location.z
        for frame in range(-6,1460,10):
            phase=frame/(14.+i%6)+i*1.302
            o.location.z=z+.032*sin(phase)
            o.rotation_euler.y=.007*cos(phase-.6)
            o.rotation_euler.x=.012*sin(phase*.76)
            o.keyframe_insert('location',index=2,frame=frame)
            o.keyframe_insert('rotation_euler',index=0,frame=frame)
            o.keyframe_insert('rotation_euler',index=1,frame=frame)
