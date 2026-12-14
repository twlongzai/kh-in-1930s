"""Takao 1930 • baked, directly editable per-person performances.

Motion is generated relative to measured anatomical locations in the original
ported scene. Each person has one continuous mesh with disjoint garment shells.
Relative morph poses preserve the old mesh, UVs, accessories and face topology.
No runtime handlers, simulation caches or drivers are needed to play the result.
"""
import bpy, json, math
import numpy as np
from math import pi,sin,cos,sqrt,atan2
TAU=2*pi
# street shot. Paths above the harbour are in metres, frames in the original shot clock.
# (midpoint frame, x, y, heading around Z in degrees from -Y, m/s, gait cycle in frames, first, last)
routes={
66:(288,-31.0,2.30,89,1.01,27,152,384),
67:(288,-28.6,-2.40,89,1.24,24,145,384),
68:(288,-24.4,-3.47,-90,1.18,25,145,384),
69:(288,-24.1,3.30,-89,1.15,25,152,384),
71:(288,-16.3,-2.45,-90,.97,26,132,384),
72:(288,-12.5,2.12,-92,1.014,27,142,384),
75:(288,-6.2,-1.41,-88,1.3,23,150,384),
76:(288,-1.5,-3.46,91,1.11,23,148,384),
78:(288,-.3,.36,-9,.99,27,186,380),
80:(468,10.18,4.04,-87,.73,26,385,552),
81:(468,16.98,3.26,91.5,1.19,25,310,552),
82:(468,15.1,-3.04,88,1.26,24,292,552),
83:(468,24.7,-2.16,93,1.1,26,298,552),
84:(468,23.73,2.08,-89,1.075,26,310,552),
85:(468,31.1,3.18,90,.94,27,261,552),
86:(468,34.5,-3.34,-90,1.21,24,260,552),
87:(468,41.1,1.18,-89,1.03,27,256,552),
90:(468,77.43,2.66,-90,1.16,26,254,552),
136:(649,-60.8,-14,4,1.04,25,528,744),
137:(649,-68.27,-10.,180,1.08,27,551,744),
138:(649,-69.1,-2.,-1,1.11,25,528,744),
139:(649,-60.42,6.1,183,1.08,27,524,744),
140:(649,-67.97,5.9,179,.995,28,525,744),
141:(649,-67.56,15.32,-1,1.22,25,524,744),
143:(649,-68.56,24.1,181,1.05,24,540,744),
144:(649,-67.23,32.27,2,1.07,27,528,744),
145:(649,-60.75,49.5,179,.964,28,524,744),
146:(649,-69.4,49.5,2,1.03,27,523,744),
147:(804,-68.3,59.6,-1,1.12,26,718,864),
148:(804,-61.5,73.8,177,1.08,27,724,864),
170:(924,-134.1,-1.14,-90,1.03,25,842,984),
171:(924,-128.9,-2.13,89,1.15,25,843,984),
175:(804,-69.8,71.9,0,.716,26,732,864),
176:(804,-70.43,77.1,179,1.13,26,739,864),
}
def rz(a):
    return np.array(((cos(a),-sin(a),0),(sin(a),cos(a),0),(0,0,1.)),float)
def rx(a):
    return np.array(((1.,0,0),(0,cos(a),-sin(a)),(0,sin(a),cos(a))),float)
def ry(a):
    return np.array(((cos(a),0,sin(a)),(0,1,0),(-sin(a),0,cos(a))),float)
def unit(a):return a/(np.linalg.norm(a)+1e-13)
def ease(t):
    x=np.clip(t,0.,1.)
    return x*x*(3.-2.*x)
def move_segment(points,a,b,A,B):
    # Rotate transverse sections onto a new axis. Translate the endpoints exactly.
    v=b-a;w=B-A
    n=unit(v);m=unit(w)
    x,y,z=np.cross(n,m)
    K=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
    rot=np.eye(3)+K+K@K/(1+np.dot(n,m))
    along=((points-a)@n)[:,None]
    return A+(points-a)@rot.T+along*(np.linalg.norm(w)/np.linalg.norm(v)-1.)*m
def two_link(a,b,length1,length2,pole):
    w=b-a;d=max(1e-5,np.linalg.norm(w))
    t=unit(w)
    axis=unit(pole-t*np.dot(pole,t))
    c=(d*d+length1**2-length2**2)/(2*d)
    return a+t*c+axis*sqrt(max(1e-6,length1**2-c**2))
def footpose(phase,travel):
    # Fixed heel -> flat support -> pivots on a toe -> knee lifted -> new heel strike.
    # Foot roots in local -Y forward coordinates; support points cancel object travel.
    u=phase%1.
    d=travel
    if u<.59:
        y=(u-.296)*d
        angle=-.158*(1.-ease(u/.104))+.346*ease((u-.422)/.168)
        pivot=.044 if u<.24 else -.156
        v=np.array((0.,-pivot,.091))@rx(angle).T
        return y+v[1]+pivot,v[2],angle
    t=(u-.59)/.41
    y=(u-.296-ease(t))*d
    a=.346+.149*sin(pi*t)*max(0,1-1.9*t)-.504*ease((t-.15)/.78)
    pivot=-.156+.2*ease(t)
    v=np.array((0.,-pivot,.091))@rx(a).T
    return y+v[1]+pivot,v[2]+.093*sin(pi*t)**2+.021*sin(pi*t),a
def dress(p,parts,d):
    # A few millimetres of compression at the elbows, waist and trouser cuff.
    # Preserve original seam coordinates for footwear, head and hands.
    h=d['hip'];sh=d['sh'];q=p.copy()
    for key,v in parts.items():
        if key.startswith(('arm','fore','shin','thigh')) or key=='body':
            x,y,z=q[v].T
            freq=99 if key=='body' else 126
            if key=='body':
                top=sh;bottom=h if not d['skirt'] else .17
                s=np.exp(-((z-(h+.16))/.09)**2)+.34*np.exp(-((z-(sh-.135))/.09)**2)
                if d['skirt']:s+=.7*np.exp(-((z-.48)/.22)**2)
            elif key.startswith('fore') and (d['manual'] or d['role']=='lady'):continue
            else:
                top=z.max();bottom=z.min();s=.94*np.exp(-((z-bottom-.06)/.061)**2)+.65*np.exp(-((z-top+.04)/.05)**2)
            am=.0041*s*np.sin(z*freq+12*x+3.1*np.cos(21*y))
            q[v,1]+=am*np.tanh((y-y.mean())*12)
            q[v,0]+=am*np.tanh((x-x.mean())*14)
    return q
def perform(p,regions,d,phase,travel,chin):
    source=p;out=p.copy()
    seed=d['seed'];carrier=d['carrier'];skirt=d['skirt'];walking=travel>0
    hip=d['hip'];sh=d['sh'];lean=d['lean'];h0=np.array((d['shift'],0.,hip))
    theta=phase*TAU
    if walking:
        sway=.033*sin(theta-.32)
        rise=-.027-.018*cos(2*theta-.35)
        yaw=(.071 if not carrier else .034)*cos(theta)
        tilt=.033*sin(theta+.18)
        bounce=.0065*sin(2*theta)
        breath=.0035*sin(theta)
        turn=.028*sin(theta-.65)
        look=.013*cos(2*theta-.93)
    else:
        phaseShift=.4*(seed%11)
        sway=.011*sin(theta)
        rise=.0025*cos(theta-.35)
        yaw=.024*sin(theta+.12)
        tilt=.013*sin(theta-.75)
        bounce=.005*cos(theta)
        breath=.005*sin(2*theta+phaseShift)
        turn=.173*sin(theta+phaseShift)+.054*sin(3*theta-.4)
        look=.036*sin(2*theta-.41)+.019*cos(theta)
    tr=np.array((sway,bounce,rise));h1=h0+tr
    torso=rz(yaw)@ry(-tilt*.53)@rx(.021*sin(theta+.2) if walking else .011*cos(theta))
    def upright(q):return (q-h0)@torso.T+h1
    def setpart(key,v):out[regions[key]]=v
    def get(key):return source[regions[key]]
    body=get('body');z=body[:,2]
    b=upright(body)
    pelvis=(body-h0)@(rz(-yaw)@ry(tilt)).T+h1
    t=ease((z-hip-.03)/.28)[:,None]
    b=pelvis*(1-t)+b*t
    b[:,2]+=breath*ease((z-hip)/.4)
    b[:,1]-=.004*ease((z-hip)/.4)*sin(theta)
    if skirt and walking:
        fl=ease((hip-z)/.54)
        b[:,1]+=fl*(.080*np.tanh(body[:,0]*11)*(-cos(theta-.67))-.042-.048*cos(2*theta-.72))
        b[:,0]+=fl*.026*sin(theta-.42)
        b[:,2]+=fl*.016*np.sin(2*theta+body[:,0]*9)
        b[:,1]-=fl*.029*np.cos(36*body[:,0]-.39*sin(theta))
    setpart('body',b)
    head=upright(chin)+[0,0,breath]
    trot=rz(turn)@rx(look)@ry(tilt*.38)@torso
    setpart('head',(get('head')-chin)@trot.T+head)
    neck=get('neck');a=upright(neck)
    a[:,2]+=breath
    setpart('neck',a)
    if carrier:
        # The pole stays on the shoulder. Small delayed motion at the sling ends.
        q=get('cargo');A=np.array((.137,lean,sh+.046));B=upright(A)+[0,0,breath]
        c=(q-A)@(rz(yaw*.65)@rx(.019*sin(theta-.93))).T+B
        t=ease((A[2]-q[:,2]-.062)/.72)
        c[:,1]+=t*.047*sin(2*theta-.59)
        c[:,0]+=t*.028*sin(theta-1.18)
        c[:,2]+=.013*sin(2*theta-1.18)*ease(np.abs(q[:,1]-lean)/.86)
        setpart('cargo',c)
    for s in (-1,1):
        side=str(s);k='foot'+side
        ref=d[k];a=np.array(ref['ankle']);b=np.array(ref['knee']);c=np.array(ref['pelvis'])
        C=h1+(c-h0)@(rz(-yaw)@ry(tilt)).T
        if walking:
            y,z,angle=footpose(phase+(0 if s==1 else .5),travel)
            A=np.array((s*(.068 if skirt else .079)+.19*d['shift'],y,z))
            q=(get(k)-a)@rx(angle).T+A
            if q[:,2].min()<0:
                lift=-q[:,2].min()
                A[2]+=lift;q[:,2]+=lift
            if ((phase+(0 if s==1 else .5))%1)<.59:
                off=q[:,2].min()
                A[2]-=off;q[:,2]-=off
            setpart(k,q)
        else:A=a
        # Pole vector points towards the patella. Clamps avoid snapping into hyperextension.
        B=two_link(A,C,np.linalg.norm(b-a),np.linalg.norm(c-b),np.array((s*.042,-1.,0)))
        if not walking:B=b+(C-c)*.39
        # Share knee rotation across the two overlapping sections of cloth.
        # Reduce the fold on the inner side of the knee without opening a gap.
        for limb in (['shin'] if skirt else ['shin','thigh']):
            line=get(limb+side)
            w=ease(((line-b)@unit(c-a)+.103)/.206)[:,None]
            bend=(1.-w)*move_segment(line,a,b,A,B)+w*move_segment(line,b,c,B,C)
            setpart(limb+side,bend)
        arm=d['arm'+side];a=np.array(arm['shoulder']);b=np.array(arm['elbow']);c=np.array(arm['wrist'])
        A=upright(a)+[0,0,breath]
        hands='hand'+side
        bent=d['role']=='police' or d['role']=='kimono' or (s==-1 and (d['role']=='lady' or (seed%4==1 and not carrier) or d['role']=='merchant' and seed%2))
        bag=s==1 and d['bag']
        if arm['holding'] or bent or not walking:
            B=upright(b)+[0,0,breath]
            C=upright(c)+[0,0,breath]
            if not arm['holding']:
                C+=np.array((0,.010*sin(theta+.82),.009*cos(theta-.23)))
            else:
                C+=(rz(yaw*.65)@rx(.019*sin(theta-.93))-torso)@(c-np.array((.137,lean,sh+.046)))
        else:
            swing=s*cos(theta-.15)
            alpha=(.155 if bag else .365)*swing+.046
            beta=(.137 if bag else .306)*swing-(.142 if bag else .32)
            B=A+rx(alpha)@np.array((.061*s,.01,-.26))
            C=B+rx(beta)@np.array((s*(.033 if bag else .026),.004,-.236))
        for k in ['arm'+side,'cuff'+side]:
            if k in regions:setpart(k,move_segment(get(k),a,b,A,B))
        setpart('fore'+side,move_segment(get('fore'+side),b,c,B,C))
        if arm['holding']:
            q=get(hands);setpart(hands,(q-c)@torso.T+C)
        else:
            hand=get(hands)
            setpart(hands,move_segment(hand,b,c,B,C))
        if bag:
            hand=np.array(d[hands]);D=move_segment(hand[None,:],b,c,B,C)[0]
            setpart('bag',(get('bag')-hand)@rx(sin(theta-.7)*.069).T+D)
    return out

def attach(o,i,d):
    mesh=o.data;nm=len(mesh.vertices)
    assert d['tris']==len(mesh.polygons),(i,d['tris'],len(mesh.polygons))
    ctr=np.array(o.location,dtype=float);x0=np.array([d['x'],d['y'],d['z']],float)
    z0=d['rot'];p=np.empty(nm*3,dtype='f')
    mesh.vertices.foreach_get('co',p)
    faces=np.empty(3*len(mesh.polygons),dtype='i')
    mesh.loops.foreach_get('vertex_index',faces)
    pos=(p.reshape((-1,3))+ctr-x0)@rz(z0)
    regs=d['regions']+[['end',len(faces)//3]]
    parts={n:np.unique(faces[3*a:3*b]) for (n,a),(_,b) in zip(regs,regs[1:])}
    o['chin']=(np.array(d['chin'])-ctr).tolist()
    o['heading']=d['heading'];o['actor_id']=i
    o.vertex_groups.new(name='Head').add(parts['head'].tolist(),1.,'REPLACE')
    chin=(np.array(d['chin'])-x0)@rz(z0)
    if i in routes:
        mid,x,y,angle,speed,duration,start,end=routes[i]
        angle=math.radians(angle)
        off=rz(angle-z0)@(ctr-x0)
        o.rotation_euler.z=angle-z0
        if x<-55 and x>-95:off[2]-=.002
        for f in [start,end]:
            dist=(f-mid)*speed/24.
            o.location=(off+np.array([x+sin(angle)*dist,y-cos(angle)*dist,0])).tolist()
            o.keyframe_insert(data_path='location',frame=f)
        distance=speed*duration/24.
        samples=28
        o['motion']='Walk';o['stride_metres']=distance
        o['first_frame']=start;o['last_frame']=end
    else:
        # Aperiodic offsets avoid marching in unison in the same group.
        if i==88:o.location.y-=.57
        distance=0.;duration=109+i*53%46
        start,end=(184,555) if i<100 else (540,864) if i<150 else (861,991) if i<172 else (737,868)
        samples=12
        o['motion']='Breathe / look'
    pos=dress(pos,parts,d)
    basis=o.shape_key_add(name='Basis',from_mix=False)
    keys=mesh.shape_keys
    keys.use_relative=True
    frac=d['seed']*.637%1.
    first=start-duration*frac
    blocks=[]
    for j in range(samples):
        q=perform(pos,parts,d,j/samples,distance,chin)
        assert np.isfinite(q).all()
        q=q@rz(z0).T+(x0-ctr)
        key=o.shape_key_add(name=('Step' if distance else 'Breathe')+f' {j+1:02d}',from_mix=False)
        key.data.foreach_set('co',q.astype('f',copy=False).ravel())
        blocks.append(key)
    # Sampled phase basis with linear weights, exact frame times retained even
    # when a delivery frame falls between a stance and a swing knot.
    step=duration/samples
    for j,key in enumerate(blocks):
        peak=first+j*step
        for cycle in range(-1,int(math.ceil((end-first)/duration))+1):
            t=peak+cycle*duration
            if t+step<start or t-step>end:continue
            for f,v in [(t-step,0.),(t,1.),(t+step,0.)]:
                if f<start-.0001 or f>end+.0001:continue
                key.value=v
                key.keyframe_insert(data_path='value',frame=float(f))
        for f in (start,end):
            u=(f-first)%duration/step
            delta=abs(u-j)
            key.value=max(0.,1.-min(delta,samples-delta))
            key.keyframe_insert(data_path='value',frame=float(f))
        key.value=0.
    # Background RNA keyframe insertion may ignore the editor preference.
    # Force exact interpolation on each newly created channel, including the
    # translation. Otherwise a Bezier ease would slide the planted foot.
    for target in ([keys,o] if distance else [keys]):
        ad=target.animation_data
        curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
        for fc in curves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.update()
    keys.name=f'Actor {i} • {d["role"]}'
    return o
def textile(actors):
    # Duplicate the original material on these actors only. Keep the measured
    # denim normals, UVs, and tint. The rougher fibres stay glued to each fold.
    cloth=bpy.data.materials.get('08  Fabric')
    if cloth is None:return
    m=cloth.copy();m.name='Clothing • cotton and linen'
    nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Sheen Weight'].default_value=.235
    for n in nt.nodes:
        if n.label=='Normalised fibre / grain':
            n.inputs[1].default_value*=1.93
            n.inputs[2].default_value=1.-(1.-n.inputs[2].default_value)*1.93
        if n.type=='NORMAL_MAP':n.inputs['Strength'].default_value=.39
    def node(kind,x,y):
        n=nt.nodes.new('ShaderNode'+kind);n.location=(x,y)
        return n
    coords=node('TexCoord',-810,-840)
    texture=node('TexNoise',-540,-790)
    texture.inputs['Scale'].default_value=87.
    texture.inputs['Detail'].default_value=1.5
    nt.links.new(coords.outputs['UV'],texture.inputs['Vector'])
    bump=node('Bump',178,-380)
    bump.inputs['Distance'].default_value=.0015
    bump.inputs['Strength'].default_value=.29
    nt.links.new(texture.outputs['Fac'],bump.inputs['Height'])
    normal=bs.inputs['Normal']
    if normal.is_linked:nt.links.new(normal.links[0].from_socket,bump.inputs['Normal'])
    nt.links.new(bump.outputs['Normal'],normal)
    for o in actors:
        for slot in o.material_slots:
            if slot.material==cloth:slot.material=m

def apply(scene):
    entries=parts_data()
    actors={int(o['group_index']):o for o in scene.objects if o.get('source_name','').startswith('人物') and o.location.y>-50}
    textile(actors.values())
    old=bpy.context.preferences.edit.keyframe_new_interpolation_type
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
        for i,o in actors.items():attach(o,i,entries[str(i)])
    finally:
        bpy.context.preferences.edit.keyframe_new_interpolation_type=old
    scene.frame_set(scene.frame_current)
    print(f'Actors on land: {len(actors)} | walking: {len(routes)} | gestures: {len(actors)-len(routes)}',flush=True)
    return actors
def parts_data():
    # Capture of the original seed, body segment boundaries and attachment
    # points in the generated actor meshes. No file dependencies at playback.
    return json.loads(_SEGMENTS)

_SEGMENTS=r'''{
"64":{"x":-44,"y":4.1,"z":0,"rot":1.36,"role":"lady","seed":5259,"regions":[["foot-1",0],["shin-1",356],["foot1",472],["shin1",828],["body",944],["neck",1676],["head",1720],["arm-1",4256],["fore-1",4540],["cuff-1",4636],["hand-1",4728],["arm1",4944],["fore1",5228],["cuff1",5324],["hand1",5416]],"foot-1":{"ankle":[-0.0765072,0.0222,0.091],"knee":[-0.086286,-0.023456,0.4236866],"pelvis":[-0.0681433,0,0.7959779]},"stride":-0.0222,"lean":-0.0102058,"hip":0.7959779,"sh":1.2597462,"waist":0.9389779,"span":0.1589222,"shift":0.0078567,"manual":false,"carrier":false,"skirt":true,"foot1":{"ankle":[0.0794928,-0.0222,0.091],"knee":[0.095714,-0.046544,0.4236866],"pelvis":[0.0838567,0,0.7959779]},"chin":[-43.9567727,4.0907504,1.3617462],"heading":1.31728,"arm-1":{"shoulder":[-0.1469222,-0.0102058,1.2087486],"elbow":[-0.1979222,-0.0232058,0.9577462],"wrist":[-0.062,-0.1952058,0.8607462],"holding":false},"bag":false,"hand-1":[-0.037534,-0.2261658,0.8432862],"arm1":{"shoulder":[0.1469222,-0.0102058,1.2227438],"elbow":[0.2049222,0.0590022,0.9567462],"wrist":[0.2159222,-0.0271218,0.7320722],"holding":false},"hand1":[0.2179022,-0.0426241,0.6916309],"tris":5632},
"65":{"x":-43,"y":4.5,"z":0,"rot":-1.42,"role":"student","seed":3693,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2276],["head",2320],["arm-1",4750],["fore-1",5034],["hand-1",5234],["arm1",5450],["fore1",5734],["hand1",5934]],"foot-1":{"ankle":[-0.1053363,0.037,0.091],"knee":[-0.0825884,-0.01576,0.4204096],"pelvis":[-0.0619807,0,0.7886375]},"stride":-0.037,"lean":-0.0128635,"hip":0.7886375,"sh":1.2466384,"waist":0.9316375,"span":0.1648815,"shift":0.0140193,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1106637,-0.037,0.091],"knee":[0.0994116,-0.05424,0.4204096],"pelvis":[0.0900193,0,0.7886375]},"chin":[-43.0463317,4.4929599,1.3486384],"heading":-1.2923606,"arm-1":{"shoulder":[-0.1528815,-0.0128635,1.2022337],"elbow":[-0.2038815,-0.0258635,0.9446384],"wrist":[-0.062,-0.1978635,0.8476384],"holding":false},"bag":false,"hand-1":[-0.0364613,-0.2288235,0.8301784],"arm1":{"shoulder":[0.1528815,-0.0128635,1.203043],"elbow":[0.2108815,0.0658165,0.9436384],"wrist":[0.2218815,-0.0117235,0.7238484],"holding":false},"hand1":[0.2238615,-0.0256807,0.6842862],"tris":6150},
"66":{"x":-38.6,"y":3.4,"z":0,"rot":1.54,"role":"farmer","seed":5719,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1952],["head",1996],["cargo",4494],["arm-1",6802],["fore-1",7086],["cuff-1",7182],["hand-1",7274],["arm1",7490],["fore1",7774],["cuff1",7870],["hand1",7962]],"foot-1":{"ankle":[-0.1068123,0.037,0.091],"knee":[-0.0872495,-0.01576,0.4436995],"pelvis":[-0.0697492,0,0.8408068]},"stride":-0.037,"lean":-0.0756485,"hip":0.8408068,"sh":1.3397979,"waist":0.9838068,"span":0.1798491,"shift":0.0062508,"manual":true,"carrier":true,"skirt":false,"foot1":{"ankle":[0.1091877,-0.037,0.091],"knee":[0.0947505,-0.05424,0.4436995],"pelvis":[0.0822508,0,0.8408068]},"chin":[-38.4904034,3.3966238,1.4417979],"heading":1.6853075,"arm-1":{"shoulder":[-0.1678491,-0.0756485,1.2939346],"elbow":[-0.2258491,-0.0443285,1.0367979],"wrist":[-0.2368491,-0.1647885,0.8170079],"holding":false},"bag":false,"hand-1":[-0.2388291,-0.1864713,0.7774457],"arm1":{"shoulder":[0.1678491,-0.0756485,1.2976611],"elbow":[0.238,-0.2516485,1.1207979],"wrist":[0.159,-0.3806485,1.3547979],"holding":true},"hand1":[0.137,-0.4126485,1.3807979],"tris":8178},
"67":{"x":-32,"y":-2.7,"z":0,"rot":1.7,"role":"worker","seed":9006,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1976],["head",2020],["arm-1",4396],["fore-1",4680],["cuff-1",4776],["hand-1",4868],["arm1",5084],["fore1",5368],["cuff1",5464],["hand1",5556]],"foot-1":{"ankle":[-0.1096433,0.037,0.091],"knee":[-0.0961894,-0.01576,0.4328424],"pelvis":[-0.084649,0,0.8164869]},"stride":-0.037,"lean":-0.0333415,"hip":0.8164869,"sh":1.2963694,"waist":0.9594869,"span":0.1727952,"shift":-0.008649,"manual":true,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1063567,-0.037,0.091],"knee":[0.0858106,-0.05424,0.4328424],"pelvis":[0.067351,0,0.8164869]},"chin":[-31.9332198,-2.6913234,1.3983694],"heading":2.0163673,"arm-1":{"shoulder":[-0.1607952,-0.0333415,1.2564631],"elbow":[-0.2187952,-0.0020215,0.9933694],"wrist":[-0.2297952,-0.1224815,0.7735794],"holding":false},"bag":false,"hand-1":[-0.2317752,-0.1441643,0.7340172],"arm1":{"shoulder":[0.1607952,-0.0333415,1.2482757],"elbow":[0.2187952,0.0453385,0.9933694],"wrist":[0.2297952,-0.0322015,0.7735794],"holding":false},"hand1":[0.2317752,-0.0461587,0.7340172],"tris":5772},
"68":{"x":-27,"y":-4.1,"z":0,"rot":-1.7,"role":"sugar","seed":7874,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1976],["head",2020],["arm-1",4466],["fore-1",4750],["cuff-1",4846],["hand-1",4938],["arm1",5154],["fore1",5438],["cuff1",5534],["hand1",5626]],"foot-1":{"ankle":[-0.1108245,-0.142,0.091],"knee":[-0.0999194,-0.10884,0.4470223],"pelvis":[-0.0908657,0,0.84825]},"stride":0.142,"lean":-0.0466562,"hip":0.84825,"sh":1.3530892,"waist":0.99125,"span":0.1729441,"shift":-0.0148657,"manual":true,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1051755,0.142,0.091],"knee":[0.0820806,0.03884,0.4470223],"pelvis":[0.0611343,0,0.84825]},"chin":[-27.0799839,-4.0896079,1.4550892],"heading":-1.7675194,"arm-1":{"shoulder":[-0.1609441,-0.0466562,1.3063505],"elbow":[-0.2189441,0.0992238,1.0500892],"wrist":[-0.2299441,0.0825838,0.8649492],"holding":false},"bag":false,"hand-1":[-0.2319241,0.0795886,0.831624],"arm1":{"shoulder":[0.1609441,-0.0466562,1.3118279],"elbow":[0.2189441,-0.0825362,1.0500892],"wrist":[0.2299441,-0.2638962,0.8649492],"holding":false},"hand1":[0.2319241,-0.296541,0.831624],"tris":5842},
"69":{"x":-23,"y":3.8,"z":0,"rot":-1.22,"role":"clerk","seed":9458,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",4652],["fore-1",4936],["hand-1",5136],["arm1",5352],["fore1",5636],["hand1",5836],["bag",6052]],"foot-1":{"ankle":[-0.1034889,0.103,0.091],"knee":[-0.0767544,0.01856,0.4308682],"pelvis":[-0.0522574,0,0.8120647]},"stride":-0.103,"lean":-0.0161313,"hip":0.8120647,"sh":1.2884727,"waist":0.9550647,"span":0.1702062,"shift":0.0237426,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1125111,-0.103,0.091],"knee":[0.1052456,-0.08856,0.4308682],"pelvis":[0.0997426,0,0.8120647]},"chin":[-23.0470782,3.7827726,1.3904727],"heading":-1.1122467,"arm-1":{"shoulder":[-0.1582062,-0.0161313,1.2461048],"elbow":[-0.2162062,-0.0270513,0.9854727],"wrist":[-0.2272062,-0.1857913,0.7874627],"holding":false},"bag":true,"hand-1":[-0.2291862,-0.2143645,0.7518209],"arm1":{"shoulder":[0.1582062,-0.0161313,1.2428407],"elbow":[0.234,0.0298687,0.9774727],"wrist":[0.268,-0.0371313,0.7454727],"holding":false},"hand1":[0.27412,-0.0491913,0.7037127],"tris":6184},
"70":{"x":-21,"y":4.22,"z":0,"rot":1.85,"role":"merchant","seed":3914,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2072],["head",2116],["arm-1",4562],["fore-1",4846],["hand-1",5046],["arm1",5262],["fore1",5546],["hand1",5746]],"foot-1":{"ankle":[-0.1097416,0.0555,0.091],"knee":[-0.0964999,-0.00614,0.4573384],"pelvis":[-0.0851665,0,0.8713581]},"stride":-0.0555,"lean":-0.0218254,"hip":0.8713581,"sh":1.3943537,"waist":1.0143581,"span":0.1801,"shift":-0.0091665,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1062584,-0.0555,0.091],"knee":[0.0855001,-0.06386,0.4573384],"pelvis":[0.0668335,0,0.8713581]},"chin":[-20.9463365,4.2353849,1.4963537],"heading":1.9123331,"arm-1":{"shoulder":[-0.1681,-0.0218254,1.3439748],"elbow":[-0.2261,-0.0023454,1.0913537],"wrist":[-0.2371,-0.1335354,0.8776687],"holding":false},"bag":false,"hand-1":[-0.23908,-0.1571496,0.8392054],"arm1":{"shoulder":[0.1681,-0.0218254,1.3567326],"elbow":[0.2261,0.0686946,1.0913537],"wrist":[0.2371,0.0018846,0.8776687],"holding":false},"hand1":[0.23908,-0.0101412,0.8392054],"tris":5962},
"71":{"x":-18,"y":-4.56,"z":0,"rot":-1.35,"role":"lady","seed":3124,"regions":[["foot-1",0],["shin-1",356],["foot1",472],["shin1",828],["body",944],["neck",1676],["head",1720],["arm-1",4326],["fore-1",4610],["cuff-1",4706],["hand-1",4798],["arm1",5014],["fore1",5298],["cuff1",5394],["hand1",5486],["bag",5702]],"foot-1":{"ankle":[-0.0742288,-0.0852,0.091],"knee":[-0.0790909,-0.079304,0.4129055],"pelvis":[-0.0561514,0,0.7718283]},"stride":0.0852,"lean":-0.0126768,"hip":0.7718283,"sh":1.216622,"waist":0.9148283,"span":0.1456026,"shift":0.0198486,"manual":false,"carrier":false,"skirt":true,"foot1":{"ankle":[0.0817712,0.0852,0.091],"knee":[0.1029091,0.009304,0.4129055],"pelvis":[0.0958486,0,0.7718283]},"chin":[-18.0455437,-4.5702225,1.318622],"heading":-1.3646383,"arm-1":{"shoulder":[-0.1336026,-0.0126768,1.1704606],"elbow":[-0.1846026,-0.0256768,0.914622],"wrist":[-0.062,-0.1976768,0.817622],"holding":false},"bag":true,"hand-1":[-0.0399315,-0.2286368,0.800162],"arm1":{"shoulder":[0.1336026,-0.0126768,1.1747833],"elbow":[0.234,0.0333232,0.905622],"wrist":[0.268,-0.0336768,0.673622],"holding":false},"hand1":[0.27412,-0.0457368,0.631862],"tris":5834},
"72":{"x":-14.6,"y":2.35,"z":0,"rot":-1.55,"role":"porter","seed":9192,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1952],["head",1996],["cargo",4442],["arm-1",5714],["fore-1",5998],["cuff-1",6094],["hand-1",6186],["arm1",6402],["fore1",6686],["cuff1",6782],["hand1",6874]],"foot-1":{"ankle":[-0.1099753,-0.142,0.091],"knee":[-0.0972379,-0.10884,0.4287546],"pelvis":[-0.0863966,0,0.8073304]},"stride":0.142,"lean":-0.0830778,"hip":0.8073304,"sh":1.2800185,"waist":0.9503304,"span":0.1779636,"shift":-0.0103966,"manual":true,"carrier":true,"skirt":false,"foot1":{"ankle":[0.1060247,0.142,0.091],"knee":[0.0847621,0.03884,0.4287546],"pelvis":[0.0656034,0,0.8073304]},"chin":[-14.7170525,2.3475654,1.3820185],"heading":-1.9064437,"arm-1":{"shoulder":[-0.1659636,-0.0830778,1.2293314],"elbow":[-0.2239636,0.0628022,0.9770185],"wrist":[-0.2349636,0.0461622,0.7918785],"holding":false},"bag":false,"hand-1":[-0.2369436,0.043167,0.7585533],"arm1":{"shoulder":[0.1659636,-0.0830778,1.2427057],"elbow":[0.238,-0.2590778,1.0610185],"wrist":[0.159,-0.3880778,1.2950185],"holding":true},"hand1":[0.137,-0.4200778,1.3210185],"tris":7090},
"73":{"x":-10,"y":5,"z":0,"rot":0.85,"role":"merchant","seed":2640,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2072],["head",2116],["arm-1",4562],["fore-1",4846],["hand-1",5046],["arm1",5262],["fore1",5546],["hand1",5746]],"foot-1":{"ankle":[-0.110846,-0.05254,0.091],"knee":[-0.0999873,-0.0623208,0.4382243],"pelvis":[-0.0909788,0,0.8285425]},"stride":0.05254,"lean":-0.0034409,"hip":0.8285425,"sh":1.3178973,"waist":0.9715425,"span":0.1807332,"shift":-0.0149788,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.105154,0.05254,0.091],"knee":[0.0820127,-0.0076792,0.4382243],"pelvis":[0.0610212,0,0.8285425]},"chin":[-9.9718714,4.9752896,1.4198973],"heading":1.1164093,"arm-1":{"shoulder":[-0.1687332,-0.0034409,1.2704884],"elbow":[-0.2267332,0.0851847,1.0148973],"wrist":[-0.2377332,0.0166579,0.8002355],"holding":false},"bag":false,"hand-1":[-0.2397132,0.0043231,0.7615964],"arm1":{"shoulder":[0.1687332,-0.0034409,1.2773061],"elbow":[0.2267332,0.0179335,1.0148973],"wrist":[0.2377332,-0.1115397,0.8002355],"holding":false},"hand1":[0.2397132,-0.1348449,0.7615964],"tris":5962},
"74":{"x":-9.3,"y":4.6,"z":0,"rot":-1.75,"role":"clerk","seed":8485,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",4722],["fore-1",5006],["hand-1",5206],["arm1",5518],["fore1",5802],["hand1",6002],["bag",6218]],"foot-1":{"ankle":[-0.1033841,-0.073,0.091],"knee":[-0.0764234,-0.07296,0.4284584],"pelvis":[-0.0517057,0,0.8066668]},"stride":0.073,"lean":-0.0087648,"hip":0.8066668,"sh":1.2788335,"waist":0.9496668,"span":0.168258,"shift":0.0242943,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1126159,0.073,0.091],"knee":[0.1055766,0.00296,0.4284584],"pelvis":[0.1002943,0,0.8066668]},"chin":[-9.3420799,4.6076226,1.3808335],"heading":-1.8208177,"arm-1":{"shoulder":[-0.156258,-0.0087648,1.2411615],"elbow":[-0.207258,-0.0217648,0.9768335],"wrist":[-0.062,-0.1937648,0.8798335],"holding":false},"bag":true,"hand-1":[-0.0358536,-0.2247248,0.8623735],"arm1":{"shoulder":[0.156258,-0.0087648,1.2285055],"elbow":[0.234,0.0372352,0.9678335],"wrist":[0.268,-0.0297648,0.7358335],"holding":false},"hand1":[0.27412,-0.0418248,0.6940735],"tris":6350},
"75":{"x":-7.3,"y":-2.4,"z":0,"rot":-1.3,"role":"rail","seed":5481,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1952],["head",1996],["arm-1",4426],["fore-1",4710],["cuff-1",4806],["hand-1",4898],["arm1",5114],["fore1",5398],["cuff1",5494],["hand1",5586]],"foot-1":{"ankle":[-0.1085021,0.15,0.091],"knee":[-0.0925855,0.043,0.4498806],"pelvis":[-0.0786425,0,0.8546525]},"stride":-0.15,"lean":-0.0364993,"hip":0.8546525,"sh":1.3645224,"waist":0.9976525,"span":0.170134,"shift":-0.0026425,"manual":true,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1074979,-0.15,0.091],"knee":[0.0894145,-0.113,0.4498806],"pelvis":[0.0733575,0,0.8546525]},"chin":[-7.3679302,-2.4188585,1.4665224],"heading":-1.3802882,"arm-1":{"shoulder":[-0.158134,-0.0364993,1.3238267],"elbow":[-0.209134,-0.0494993,1.0625224],"wrist":[-0.062,-0.2214993,0.9655224],"holding":false},"bag":false,"hand-1":[-0.0355159,-0.2524593,0.9480624],"arm1":{"shoulder":[0.158134,-0.0364993,1.317218],"elbow":[0.216134,0.1145007,1.0615224],"wrist":[0.227134,0.1025007,0.8790224],"holding":false},"hand1":[0.229114,0.1003407,0.8461724],"tris":5802},
"76":{"x":-3.6,"y":-4.2,"z":0,"rot":0.5,"role":"student","seed":1510,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2276],["head",2320],["arm-1",4696],["fore-1",4980],["hand-1",5180],["arm1",5396],["fore1",5680],["hand1",5880],["bag",6096]],"foot-1":{"ankle":[-0.1065119,-0.142,0.091],"knee":[-0.0863008,-0.10884,0.4173264],"pelvis":[-0.068168,0,0.7817312]},"stride":0.142,"lean":-0.0030305,"hip":0.7817312,"sh":1.2343057,"waist":0.9247312,"span":0.1713193,"shift":0.007832,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1094881,0.142,0.091],"knee":[0.0956992,0.03884,0.4173264],"pelvis":[0.083832,0,0.7817312]},"chin":[-3.5822466,-4.2324973,1.3363057],"heading":0.0443725,"arm-1":{"shoulder":[-0.1593193,-0.0030305,1.193443],"elbow":[-0.2173193,0.1428495,0.9313057],"wrist":[-0.2283193,0.1262095,0.7461657],"holding":false},"bag":true,"hand-1":[-0.2302993,0.1232143,0.7128405],"arm1":{"shoulder":[0.1593193,-0.0030305,1.1871685],"elbow":[0.234,0.0429695,0.9233057],"wrist":[0.268,-0.0240305,0.6913057],"holding":false},"hand1":[0.27412,-0.0360905,0.6495457],"tris":6228},
"77":{"x":2.1,"y":2.4,"z":0,"rot":-1.1,"role":"police","seed":5783,"regions":[["foot-1",0],["shin-1",356],["thigh-1",644],["foot1",832],["shin1",1188],["thigh1",1476],["body",1664],["neck",2476],["head",2520],["arm-1",5410],["fore-1",5694],["hand-1",5894],["arm1",6110],["fore1",6394],["hand1",6594]],"foot-1":{"ankle":[-0.1064578,0.0555,0.091],"knee":[-0.0861299,-0.00614,0.4462624],"pelvis":[-0.0678832,0,0.8465478]},"stride":-0.0555,"lean":-0.0112724,"hip":0.8465478,"sh":1.3500496,"waist":0.9895478,"span":0.1800857,"shift":0.0081168,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1095422,-0.0555,0.091],"knee":[0.0958701,-0.06386,0.4462624],"pelvis":[0.0841168,0,0.8465478]},"chin":[2.0596529,2.3794646,1.4520496],"heading":-1.5348027,"arm-1":{"shoulder":[-0.1680857,-0.0112724,1.3115273],"elbow":[-0.235,0.1197276,1.0680496],"wrist":[-0.04,0.1657276,0.8990496],"holding":false},"bag":false,"hand-1":[-0.0049,0.1740076,0.8686296],"arm1":{"shoulder":[0.1680857,-0.0112724,1.3005719],"elbow":[0.235,0.1197276,1.0680496],"wrist":[0.04,0.1657276,0.8990496],"holding":false},"hand1":[0.0049,0.1740076,0.8686296],"tris":6810},
"78":{"x":4,"y":-1.9,"z":0,"rot":-2.4,"role":"teacher","seed":1201,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5036],["fore-1",5320],["hand-1",5520],["arm1",5832],["fore1",6116],["hand1",6316],["bag",6532]],"foot-1":{"ankle":[-0.1073066,-0.055,0.091],"knee":[-0.0888104,-0.0636,0.4428088],"pelvis":[-0.0723507,0,0.8388118]},"stride":0.055,"lean":-0.0046198,"hip":0.8388118,"sh":1.3362354,"waist":0.9818118,"span":0.1762667,"shift":0.0036493,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1086934,0.055,0.091],"knee":[0.0931896,-0.0064,0.4428088],"pelvis":[0.0796493,0,0.8388118]},"chin":[3.9739138,-1.871522,1.4382354],"heading":-2.3212559,"arm-1":{"shoulder":[-0.1642667,-0.0046198,1.287948],"elbow":[-0.2152667,-0.0176198,1.0342354],"wrist":[-0.062,-0.1896198,0.9372354],"holding":false},"bag":true,"hand-1":[-0.034412,-0.2205798,0.9197754],"arm1":{"shoulder":[0.1642667,-0.0046198,1.2965227],"elbow":[0.234,0.0413802,1.0252354],"wrist":[0.268,-0.0256198,0.7932354],"holding":false},"hand1":[0.27412,-0.0376798,0.7514754],"tris":6664},
"79":{"x":8.5,"y":5.1,"z":0,"rot":-0.3,"role":"lady","seed":3076,"regions":[["foot-1",0],["shin-1",356],["foot1",472],["shin1",828],["body",944],["neck",1676],["head",1720],["arm-1",4326],["fore-1",4610],["cuff-1",4706],["hand-1",4798],["arm1",5014],["fore1",5298],["cuff1",5394],["hand1",5486],["bag",5702]],"foot-1":{"ankle":[-0.0826938,0.0618,0.091],"knee":[-0.1058225,-0.002864,0.4147622],"pelvis":[-0.1007042,0,0.7759873]},"stride":-0.0618,"lean":-0.0202938,"hip":0.7759873,"sh":1.2240487,"waist":0.9189873,"span":0.1452821,"shift":-0.0247042,"manual":false,"carrier":false,"skirt":true,"foot1":{"ankle":[0.0733062,-0.0618,0.091],"knee":[0.0761775,-0.067136,0.4147622],"pelvis":[0.0512958,0,0.7759873]},"chin":[8.4839551,5.0481311,1.3260487],"heading":-0.4729894,"arm-1":{"shoulder":[-0.1332821,-0.0202938,1.1865473],"elbow":[-0.1842821,-0.0332938,0.9220487],"wrist":[-0.062,-0.2052938,0.8250487],"holding":false},"bag":true,"hand-1":[-0.0399892,-0.2362538,0.8075887],"arm1":{"shoulder":[0.1332821,-0.0202938,1.1735501],"elbow":[0.234,0.0257062,0.9130487],"wrist":[0.268,-0.0412938,0.6810487],"holding":false},"hand1":[0.27412,-0.0533538,0.6392887],"tris":5834},
"80":{"x":11,"y":4.36,"z":0,"rot":-1.6,"role":"kimono","seed":2968,"regions":[["foot-1",0],["shin-1",180],["foot1",296],["shin1",476],["body",592],["neck",1452],["head",1496],["arm-1",4140],["fore-1",4424],["hand-1",4692],["arm1",4908],["fore1",5192],["hand1",5460]],"foot-1":{"ankle":[-0.0740466,-0.02701,0.091],"knee":[-0.0785156,-0.0490452,0.4087003],"pelvis":[-0.0551927,0,0.7624086]},"stride":0.02701,"lean":-0.0123502,"hip":0.7624086,"sh":1.199801,"waist":0.9054086,"span":0.144901,"shift":0.0208073,"manual":false,"carrier":false,"skirt":true,"foot1":{"ankle":[0.0819534,0.02701,0.091],"knee":[0.1034844,-0.0209548,0.4087003],"pelvis":[0.0968073,0,0.7624086]},"chin":[10.9536696,4.3613534,1.301801],"heading":-1.1915411,"arm-1":{"shoulder":[-0.132901,-0.0123502,1.1606525],"elbow":[-0.183901,-0.0253502,0.897801],"wrist":[-0.062,-0.1973502,0.800801],"holding":false},"bag":false,"hand-1":[-0.0400578,-0.2283102,0.783341],"arm1":{"shoulder":[0.132901,-0.0123502,1.1509495],"elbow":[0.183901,-0.0253502,0.897801],"wrist":[0.062,-0.1973502,0.826801],"holding":false},"hand1":[0.0400578,-0.2283102,0.814021],"tris":5676},
"81":{"x":14.55,"y":4.93,"z":0,"rot":1.2,"role":"doctor","seed":8264,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5036],["fore-1",5320],["hand-1",5520],["arm1",5736],["fore1",6020],["hand1",6220],["bag",6436]],"foot-1":{"ankle":[-0.1081608,-0.142,0.091],"knee":[-0.0915077,-0.10884,0.4483732],"pelvis":[-0.0768462,0,0.8512759]},"stride":0.142,"lean":-0.0174361,"hip":0.8512759,"sh":1.3584926,"waist":0.9942759,"span":0.1729741,"shift":-0.0008462,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1078392,0.142,0.091],"knee":[0.0904923,0.03884,0.4483732],"pelvis":[0.0751538,0,0.8512759]},"chin":[14.5979405,4.9113617,1.4604926],"heading":1.6156158,"arm-1":{"shoulder":[-0.1609741,-0.0174361,1.3147762],"elbow":[-0.2189741,0.1284439,1.0554926],"wrist":[-0.2299741,0.1118039,0.8703526],"holding":false},"bag":true,"hand-1":[-0.2319541,0.1088087,0.8370274],"arm1":{"shoulder":[0.1609741,-0.0174361,1.3142091],"elbow":[0.234,0.0285639,1.0474926],"wrist":[0.268,-0.0384361,0.8154926],"holding":false},"hand1":[0.27412,-0.0504961,0.7737326],"tris":6568},
"82":{"x":17,"y":-3.3,"z":0,"rot":-1.1,"role":"builder","seed":4318,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1976],["head",2020],["arm-1",4346],["fore-1",4630],["cuff-1",4726],["hand-1",4818],["arm1",5034],["fore1",5318],["cuff1",5414],["hand1",5506]],"foot-1":{"ankle":[-0.1067635,-0.142,0.091],"knee":[-0.0870953,-0.10884,0.4357307],"pelvis":[-0.0694922,0,0.8229567]},"stride":0.142,"lean":-0.0426407,"hip":0.8229567,"sh":1.3079228,"waist":0.9659567,"span":0.1644436,"shift":0.0065078,"manual":true,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1092365,0.142,0.091],"knee":[0.0949047,0.03884,0.4357307],"pelvis":[0.0825078,0,0.8229567]},"chin":[16.9316972,-3.3347639,1.4099228],"heading":-0.6929748,"arm-1":{"shoulder":[-0.1524436,-0.0426407,1.263091],"elbow":[-0.2104436,0.1032393,1.0049228],"wrist":[-0.2214436,0.0865993,0.8197828],"holding":false},"bag":false,"hand-1":[-0.2234236,0.0836041,0.7864576],"arm1":{"shoulder":[0.1524436,-0.0426407,1.2647545],"elbow":[0.2104436,-0.0785207,1.0049228],"wrist":[0.2214436,-0.2598807,0.8197828],"holding":false},"hand1":[0.2234236,-0.2925255,0.7864576],"tris":5722},
"83":{"x":19.4,"y":-4.6,"z":0,"rot":1.6,"role":"worker","seed":4833,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1976],["head",2020],["arm-1",4396],["fore-1",4680],["cuff-1",4776],["hand-1",4868],["arm1",5084],["fore1",5368],["cuff1",5464],["hand1",5556]],"foot-1":{"ankle":[-0.108225,0.15,0.091],"knee":[-0.0917105,0.043,0.4553],"pelvis":[-0.0771841,0,0.866792]},"stride":-0.15,"lean":-0.0375901,"hip":0.866792,"sh":1.3862001,"waist":1.009792,"span":0.1688047,"shift":-0.0011841,"manual":true,"carrier":false,"skirt":false,"foot1":{"ankle":[0.107775,-0.15,0.091],"knee":[0.0902895,-0.113,0.4553],"pelvis":[0.0748159,0,0.866792]},"chin":[19.4715596,-4.5979096,1.4882001],"heading":1.8781352,"arm-1":{"shoulder":[-0.1568047,-0.0375901,1.3398637],"elbow":[-0.2078047,-0.0505901,1.0842001],"wrist":[-0.062,-0.2225901,0.9872001],"holding":false},"bag":false,"hand-1":[-0.0357552,-0.2535501,0.9697401],"arm1":{"shoulder":[0.1568047,-0.0375901,1.3445365],"elbow":[0.2148047,0.1134099,1.0832001],"wrist":[0.2258047,0.1014099,0.9007001],"holding":false},"hand1":[0.2277847,0.0992499,0.8678501],"tris":5772},
"84":{"x":23,"y":3.56,"z":0,"rot":-1.52,"role":"porter","seed":3142,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1952],["head",1996],["cargo",4442],["arm-1",5714],["fore-1",5998],["cuff-1",6094],["hand-1",6186],["arm1",6402],["fore1",6686],["cuff1",6782],["hand1",6874]],"foot-1":{"ankle":[-0.1044123,0.103,0.091],"knee":[-0.0796703,0.01856,0.4303629],"pelvis":[-0.0571171,0,0.8109329]},"stride":-0.103,"lean":-0.0791395,"hip":0.8109329,"sh":1.2864516,"waist":0.9539329,"span":0.1738267,"shift":0.0188829,"manual":true,"carrier":true,"skirt":false,"foot1":{"ankle":[0.1115877,-0.103,0.091],"knee":[0.1023297,-0.08856,0.4303629],"pelvis":[0.0948829,0,0.8109329]},"chin":[22.8870064,3.5542554,1.3884516],"heading":-1.5679007,"arm-1":{"shoulder":[-0.1618267,-0.0791395,1.2360244],"elbow":[-0.2198267,-0.0900595,0.9834516],"wrist":[-0.2308267,-0.2487995,0.7854416],"holding":false},"bag":false,"hand-1":[-0.2328067,-0.2773727,0.7497998],"arm1":{"shoulder":[0.1618267,-0.0791395,1.2488788],"elbow":[0.238,-0.2551395,1.0674516],"wrist":[0.159,-0.3841395,1.3014516],"holding":true},"hand1":[0.137,-0.4161395,1.3274516],"tris":7090},
"85":{"x":29,"y":4.32,"z":0,"rot":1.57,"role":"farmer","seed":2796,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1952],["head",1996],["cargo",4494],["arm-1",6802],["fore-1",7086],["cuff-1",7182],["hand-1",7274],["arm1",7490],["fore1",7774],["cuff1",7870],["hand1",7962]],"foot-1":{"ankle":[-0.1061804,-0.055,0.091],"knee":[-0.0852538,-0.0636,0.4304444],"pelvis":[-0.0664231,0,0.8111155]},"stride":0.055,"lean":-0.0866889,"hip":0.8111155,"sh":1.2867777,"waist":0.9541155,"span":0.1644559,"shift":0.0095769,"manual":true,"carrier":true,"skirt":false,"foot1":{"ankle":[0.1098196,0.055,0.091],"knee":[0.0967462,-0.0064,0.4304444],"pelvis":[0.0855769,0,0.8111155]},"chin":[29.1206888,4.3199039,1.3887777],"heading":1.9828012,"arm-1":{"shoulder":[-0.1524559,-0.0866889,1.2357788],"elbow":[-0.2104559,0.0035111,0.9837777],"wrist":[-0.2214559,-0.0635889,0.7699277],"holding":false},"bag":false,"hand-1":[-0.2234359,-0.0756669,0.7314347],"arm1":{"shoulder":[0.1524559,-0.0866889,1.2497766],"elbow":[0.238,-0.2626889,1.0677777],"wrist":[0.159,-0.3916889,1.3017777],"holding":true},"hand1":[0.137,-0.4236889,1.3277777],"tris":8178},
"86":{"x":34,"y":-4,"z":0,"rot":-1.5,"role":"miner","seed":7093,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1952],["head",1996],["arm-1",4426],["fore-1",4710],["cuff-1",4806],["hand-1",4898],["arm1",5114],["fore1",5398],["cuff1",5494],["hand1",5586]],"foot-1":{"ankle":[-0.1072067,-0.055,0.091],"knee":[-0.0884947,-0.0636,0.455282],"pelvis":[-0.0718245,0,0.8667517]},"stride":0.055,"lean":-0.0472832,"hip":0.8667517,"sh":1.386128,"waist":1.0097517,"span":0.1796465,"shift":0.0041755,"manual":true,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1087933,0.055,0.091],"knee":[0.0935053,-0.0064,0.455282],"pelvis":[0.0801755,0,0.8667517]},"chin":[33.9189204,-4.0057497,1.488128],"heading":-1.7422555,"arm-1":{"shoulder":[-0.1676465,-0.0472832,1.3368479],"elbow":[-0.2186465,-0.0602832,1.084128],"wrist":[-0.062,-0.2322832,0.987128],"holding":false},"bag":false,"hand-1":[-0.0338036,-0.2632432,0.969668],"arm1":{"shoulder":[0.1676465,-0.0472832,1.3474081],"elbow":[0.2256465,-0.0274832,1.083128],"wrist":[0.2366465,-0.1583832,0.869278],"holding":false},"hand1":[0.2386265,-0.1819452,0.830785],"tris":5802},
"87":{"x":40,"y":2,"z":0,"rot":-1.6,"role":"merchant","seed":3037,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2074],["head",2118],["arm-1",4494],["fore-1",4778],["hand-1",4978],["arm1",5194],["fore1",5478],["hand1",5678]],"foot-1":{"ankle":[-0.1099321,-0.02701,0.091],"knee":[-0.0971013,-0.0490452,0.448498],"pelvis":[-0.0861689,0,0.8515555]},"stride":0.02701,"lean":-0.0223117,"hip":0.8515555,"sh":1.3589919,"waist":0.9945555,"span":0.1705924,"shift":-0.0101689,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1060679,0.02701,0.091],"knee":[0.0848987,-0.0209548,0.448498],"pelvis":[0.0658311,0,0.8515555]},"chin":[39.9437123,2.0016443,1.4609919],"heading":-1.2871567,"arm-1":{"shoulder":[-0.1585924,-0.0223117,1.3192321],"elbow":[-0.235,0.1086883,1.0769919],"wrist":[-0.04,0.1546883,0.9079919],"holding":false},"bag":false,"hand-1":[-0.0049,0.1629683,0.8775719],"arm1":{"shoulder":[0.1585924,-0.0223117,1.3107517],"elbow":[0.2165924,0.0154019,1.0559919],"wrist":[0.2275924,-0.0992639,0.8329052],"holding":false},"hand1":[0.2295724,-0.1199038,0.7927496],"tris":5894},
"88":{"x":51,"y":4.21,"z":0,"rot":1.5,"role":"gentry","seed":2279,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5154],["fore-1",5438],["hand-1",5638],["arm1",5854],["fore1",6138],["hand1",6338],["bag",6554]],"foot-1":{"ankle":[-0.106306,-0.142,0.091],"knee":[-0.0856504,-0.10884,0.4415221],"pelvis":[-0.067084,0,0.8359294]},"stride":0.142,"lean":-0.0082821,"hip":0.8359294,"sh":1.3310883,"waist":0.9789294,"span":0.1757176,"shift":0.008916,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.109694,0.142,0.091],"knee":[0.0963496,0.03884,0.4415221],"pelvis":[0.084916,0,0.8359294]},"chin":[51.0421762,4.2070091,1.4330883],"heading":1.7790783,"arm-1":{"shoulder":[-0.1637176,-0.0082821,1.2886532],"elbow":[-0.2217176,0.1375979,1.0280883],"wrist":[-0.2327176,0.1209579,0.8429483],"holding":false},"bag":true,"hand-1":[-0.2346976,0.1179627,0.8096231],"arm1":{"shoulder":[0.1637176,-0.0082821,1.2855233],"elbow":[0.234,0.0377179,1.0200883],"wrist":[0.268,-0.0292821,0.7880883],"holding":false},"hand1":[0.27412,-0.0413421,0.7463283],"tris":6686},
"89":{"x":52,"y":4,"z":0,"rot":-1.8,"role":"lawyer","seed":2086,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5036],["fore-1",5320],["hand-1",5520],["arm1",5736],["fore1",6020],["hand1",6220],["bag",6436]],"foot-1":{"ankle":[-0.1116661,0.037,0.091],"knee":[-0.102577,-0.01576,0.4506562],"pelvis":[-0.095295,0,0.8563898]},"stride":-0.037,"lean":-0.0210214,"hip":0.8563898,"sh":1.3676246,"waist":0.9993898,"span":0.1704988,"shift":-0.019295,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1043339,-0.037,0.091],"knee":[0.079423,-0.05424,0.4506562],"pelvis":[0.056705,0,0.8563898]},"chin":[51.9464175,4.012501,1.4696246],"heading":-1.6121757,"arm-1":{"shoulder":[-0.1584988,-0.0210214,1.3166257],"elbow":[-0.2164988,0.0102986,1.0646246],"wrist":[-0.2274988,-0.1101614,0.8448346],"holding":false},"bag":true,"hand-1":[-0.2294788,-0.1318442,0.8052724],"arm1":{"shoulder":[0.1584988,-0.0210214,1.3306236],"elbow":[0.234,0.0249786,1.0566246],"wrist":[0.268,-0.0420214,0.8246246],"holding":false},"hand1":[0.27412,-0.0540814,0.7828646],"tris":6568},
"90":{"x":78,"y":3,"z":0,"rot":-1.3,"role":"rail","seed":7690,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1952],["head",1996],["arm-1",4426],["fore-1",4710],["cuff-1",4806],["hand-1",4898],["arm1",5114],["fore1",5398],["cuff1",5494],["hand1",5586]],"foot-1":{"ankle":[-0.1109964,-0.055,0.091],"knee":[-0.1004622,-0.0636,0.4350417],"pelvis":[-0.0917703,0,0.8214134]},"stride":0.055,"lean":-0.0326342,"hip":0.8214134,"sh":1.3051669,"waist":0.9644134,"span":0.1771589,"shift":-0.0157703,"manual":true,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1050036,0.055,0.091],"knee":[0.0815378,-0.0064,0.4350417],"pelvis":[0.0602297,0,0.8214134]},"chin":[77.9357941,2.9821754,1.4071669],"heading":-1.3598733,"arm-1":{"shoulder":[-0.1651589,-0.0326342,1.2554649],"elbow":[-0.2231589,0.0575658,1.0021669],"wrist":[-0.2341589,-0.0095342,0.7883169],"holding":false},"bag":false,"hand-1":[-0.2361389,-0.0216122,0.7498239],"arm1":{"shoulder":[0.1651589,-0.0326342,1.2668688],"elbow":[0.2231589,-0.0128342,1.0021669],"wrist":[0.2341589,-0.1437342,0.7883169],"holding":false},"hand1":[0.2361389,-0.1672962,0.7498239],"tris":5802},
"136":{"x":-60.1,"y":-20,"z":0,"rot":0.28,"role":"lady","seed":9929,"regions":[["foot-1",0],["shin-1",356],["foot1",472],["shin1",828],["body",944],["neck",1676],["head",1720],["arm-1",4326],["fore-1",4610],["cuff-1",4706],["hand-1",4798],["arm1",5014],["fore1",5298],["cuff1",5394],["hand1",5486],["bag",5702]],"foot-1":{"ankle":[-0.0745205,0.09,0.091],"knee":[-0.080012,0.0118,0.4254426],"pelvis":[-0.0576867,0,0.7999114]},"stride":-0.09,"lean":-0.0153682,"hip":0.7999114,"sh":1.2667703,"waist":0.9429114,"span":0.1524681,"shift":0.0183133,"manual":false,"carrier":false,"skirt":true,"foot1":{"ankle":[0.0814795,-0.09,0.091],"knee":[0.101988,-0.0818,0.4254426],"pelvis":[0.0943133,0,0.7999114]},"chin":[-60.0863568,-20.0474456,1.3687703],"heading":0.308786,"arm-1":{"shoulder":[-0.1404681,-0.0153682,1.2227452],"elbow":[-0.1914681,-0.0283682,0.9647703],"wrist":[-0.062,-0.2003682,0.8677703],"holding":false},"bag":true,"hand-1":[-0.0386957,-0.2313282,0.8503103],"arm1":{"shoulder":[0.1404681,-0.0153682,1.2227954],"elbow":[0.234,0.0306318,0.9557703],"wrist":[0.268,-0.0363682,0.7237703],"holding":false},"hand1":[0.27412,-0.0484282,0.6820103],"tris":5834},
"137":{"x":-69.45,"y":-13,"z":0,"rot":3.4215927,"role":"worker","seed":3982,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1976],["head",2020],["arm-1",4346],["fore-1",4630],["cuff-1",4726],["hand-1",4818],["arm1",5034],["fore1",5318],["cuff1",5414],["hand1",5506]],"foot-1":{"ankle":[-0.1047011,0.15,0.091],"knee":[-0.0805824,0.043,0.4443098],"pelvis":[-0.0586373,0,0.842174]},"stride":-0.15,"lean":-0.0484701,"hip":0.842174,"sh":1.3422393,"waist":0.985174,"span":0.1658376,"shift":0.0173627,"manual":true,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1112989,-0.15,0.091],"knee":[0.1014176,-0.113,0.4443098],"pelvis":[0.0933627,0,0.842174]},"chin":[-69.4727911,-12.9207416,1.4442393],"heading":-2.9085647,"arm-1":{"shoulder":[-0.1538376,-0.0484701,1.2980202],"elbow":[-0.2118376,-0.0894701,1.0392393],"wrist":[-0.2228376,-0.2754701,0.8567393],"holding":false},"bag":false,"hand-1":[-0.2248176,-0.3089501,0.8238893],"arm1":{"shoulder":[0.1538376,-0.0484701,1.2984585],"elbow":[0.2118376,0.1025299,1.0392393],"wrist":[0.2228376,0.0905299,0.8567393],"holding":false},"hand1":[0.2248176,0.0883699,0.8238893],"tris":5722},
"138":{"x":-69.45,"y":-7,"z":0,"rot":0.28,"role":"teacher","seed":1105,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5106],["fore-1",5390],["hand-1",5590],["arm1",5902],["fore1",6186],["hand1",6386],["bag",6602]],"foot-1":{"ankle":[-0.1112289,0.103,0.091],"knee":[-0.1011967,0.01856,0.4371344],"pelvis":[-0.0929945,0,0.826101]},"stride":-0.103,"lean":-0.0224623,"hip":0.826101,"sh":1.3135374,"waist":0.969101,"span":0.1754431,"shift":-0.0169945,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1047711,-0.103,0.091],"knee":[0.0808033,-0.08856,0.4371344],"pelvis":[0.0590055,0,0.826101]},"chin":[-69.4343963,-7.0542634,1.4155374],"heading":0.2194582,"arm-1":{"shoulder":[-0.1634431,-0.0224623,1.2648684],"elbow":[-0.2144431,-0.0354623,1.0115374],"wrist":[-0.062,-0.2074623,0.9145374],"holding":false},"bag":true,"hand-1":[-0.0345602,-0.2384223,0.8970774],"arm1":{"shoulder":[0.1634431,-0.0224623,1.2742065],"elbow":[0.234,0.0235377,1.0025374],"wrist":[0.268,-0.0434623,0.7705374],"holding":false},"hand1":[0.27412,-0.0555223,0.7287774],"tris":6734},
"139":{"x":-60.1,"y":3,"z":0,"rot":3.4215927,"role":"merchant","seed":2139,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2074],["head",2118],["arm-1",4564],["fore-1",4848],["hand-1",5048],["arm1",5264],["fore1",5548],["hand1",5748]],"foot-1":{"ankle":[-0.1075517,0.0555,0.091],"knee":[-0.0895842,-0.00614,0.4304473],"pelvis":[-0.0736404,0,0.811122]},"stride":-0.0555,"lean":-0.0073596,"hip":0.811122,"sh":1.2867893,"waist":0.954122,"span":0.1726621,"shift":0.0023596,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1084483,-0.0555,0.091],"knee":[0.0924158,-0.06386,0.4304473],"pelvis":[0.0783596,0,0.811122]},"chin":[-60.11143,3.0397488,1.3887893],"heading":-2.8388392,"arm-1":{"shoulder":[-0.1606621,-0.0073596,1.2491677],"elbow":[-0.235,0.1236404,1.0047893],"wrist":[-0.04,0.1696404,0.8357893],"holding":false},"bag":false,"hand-1":[-0.0049,0.1779204,0.8053693],"arm1":{"shoulder":[0.1606621,-0.0073596,1.2364109],"elbow":[0.2186621,0.0831604,0.9837893],"wrist":[0.2296621,0.0163504,0.7701043],"holding":false},"hand1":[0.2316421,0.0043246,0.731641],"tris":5964},
"140":{"x":-69.45,"y":7,"z":0,"rot":0.28,"role":"gentry","seed":8986,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5154],["fore-1",5438],["hand-1",5638],["arm1",5854],["fore1",6138],["hand1",6338],["bag",6554]],"foot-1":{"ankle":[-0.1083472,-0.142,0.091],"knee":[-0.0920964,-0.10884,0.441589],"pelvis":[-0.0778274,0,0.8360794]},"stride":0.142,"lean":-0.0194481,"hip":0.8360794,"sh":1.331356,"waist":0.9790794,"span":0.171897,"shift":-0.0018274,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1076528,0.142,0.091],"knee":[0.0899036,0.03884,0.441589],"pelvis":[0.0741726,0,0.8360794]},"chin":[-69.4352293,6.9486334,1.433356],"heading":0.6208831,"arm-1":{"shoulder":[-0.159897,-0.0194481,1.2838427],"elbow":[-0.217897,0.1264319,1.028356],"wrist":[-0.228897,0.1097919,0.843216],"holding":false},"bag":true,"hand-1":[-0.230877,0.1067967,0.8098908],"arm1":{"shoulder":[0.159897,-0.0194481,1.2908692],"elbow":[0.234,0.0265519,1.020356],"wrist":[0.268,-0.0404481,0.788356],"holding":false},"hand1":[0.27412,-0.0525081,0.746596],"tris":6686},
"141":{"x":-69.45,"y":12,"z":0,"rot":3.4215927,"role":"clerk","seed":3474,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",4652],["fore-1",4936],["hand-1",5136],["arm1",5352],["fore1",5636],["hand1",5836]],"foot-1":{"ankle":[-0.1060512,-0.142,0.091],"knee":[-0.0848459,-0.10884,0.443944],"pelvis":[-0.0657432,0,0.8413545]},"stride":0.142,"lean":-0.0150829,"hip":0.8413545,"sh":1.3407759,"waist":0.9843545,"span":0.1754207,"shift":0.0102568,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1099488,0.142,0.091],"knee":[0.0971541,0.03884,0.443944],"pelvis":[0.0862568,0,0.8413545]},"chin":[-69.4635643,12.0471714,1.4427759],"heading":-2.522673,"arm-1":{"shoulder":[-0.1634207,-0.0150829,1.2910044],"elbow":[-0.2214207,0.1307971,1.0377759],"wrist":[-0.2324207,0.1141571,0.8526359],"holding":false},"bag":false,"hand-1":[-0.2344007,0.1111619,0.8193107],"arm1":{"shoulder":[0.1634207,-0.0150829,1.3025474],"elbow":[0.2214207,-0.0509629,1.0377759],"wrist":[0.2324207,-0.2323229,0.8526359],"holding":false},"hand1":[0.2344007,-0.2649677,0.8193107],"tris":6052},
"142":{"x":-60.1,"y":20,"z":0,"rot":0.28,"role":"police","seed":5365,"regions":[["foot-1",0],["shin-1",356],["thigh-1",644],["foot1",832],["shin1",1188],["thigh1",1476],["body",1664],["neck",2476],["head",2520],["arm-1",5410],["fore-1",5694],["hand-1",5894],["arm1",6110],["fore1",6394],["hand1",6594]],"foot-1":{"ankle":[-0.1039564,-0.05254,0.091],"knee":[-0.0782307,-0.0623208,0.4436487],"pelvis":[-0.0547178,0,0.840693]},"stride":0.05254,"lean":-0.022916,"hip":0.840693,"sh":1.3395947,"waist":0.983693,"span":0.1698901,"shift":0.0212822,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1120436,0.05254,0.091],"knee":[0.1037693,-0.0076792,0.4436487],"pelvis":[0.0972822,0,0.840693]},"chin":[-60.0842709,19.9453006,1.4415947],"heading":0.6146557,"arm-1":{"shoulder":[-0.1578901,-0.022916,1.2909237],"elbow":[-0.235,0.108084,1.0575947],"wrist":[-0.04,0.154084,0.8885947],"holding":false},"bag":false,"hand-1":[-0.0049,0.162364,0.8581747],"arm1":{"shoulder":[0.1578901,-0.022916,1.3002656],"elbow":[0.235,0.108084,1.0575947],"wrist":[0.04,0.154084,0.8885947],"holding":false},"hand1":[0.0049,0.162364,0.8581747],"tris":6810},
"143":{"x":-69.45,"y":24,"z":0,"rot":3.4215927,"role":"student","seed":2963,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2276],["head",2320],["arm-1",4750],["fore-1",5034],["hand-1",5234],["arm1",5450],["fore1",5734],["hand1",5934],["bag",6150]],"foot-1":{"ankle":[-0.1039367,-0.055,0.091],"knee":[-0.0781685,-0.0636,0.4208499],"pelvis":[-0.0546142,0,0.7896237]},"stride":0.055,"lean":-0.0147418,"hip":0.7896237,"sh":1.2483994,"waist":0.9326237,"span":0.1669016,"shift":0.0213858,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1120633,0.055,0.091],"knee":[0.1038315,-0.0064,0.4208499],"pelvis":[0.0973858,0,0.7896237]},"chin":[-69.4634701,24.0468435,1.3503994],"heading":3.0728279,"arm-1":{"shoulder":[-0.1549016,-0.0147418,1.2106144],"elbow":[-0.2129016,0.0754582,0.9453994],"wrist":[-0.2239016,0.0083582,0.7315494],"holding":false},"bag":true,"hand-1":[-0.2258816,-0.0037198,0.6930564],"arm1":{"shoulder":[0.1549016,-0.0147418,1.1981844],"elbow":[0.234,0.0312582,0.9373994],"wrist":[0.268,-0.0357418,0.7053994],"holding":false},"hand1":[0.27412,-0.0478018,0.6636394],"tris":6282},
"144":{"x":-69.45,"y":36,"z":0,"rot":0.28,"role":"doctor","seed":9910,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5106],["fore-1",5390],["hand-1",5590],["arm1",5806],["fore1",6090],["hand1",6290],["bag",6506]],"foot-1":{"ankle":[-0.1067159,-0.142,0.091],"knee":[-0.0869449,-0.10884,0.4350816],"pelvis":[-0.0692416,0,0.8215027]},"stride":0.142,"lean":-0.0156804,"hip":0.8215027,"sh":1.3053262,"waist":0.9645027,"span":0.1744727,"shift":0.0067584,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1092841,0.142,0.091],"knee":[0.0950551,0.03884,0.4350816],"pelvis":[0.0827584,0,0.8215027]},"chin":[-69.4362706,35.9522544,1.4073262],"heading":0.2511663,"arm-1":{"shoulder":[-0.1624727,-0.0156804,1.2602523],"elbow":[-0.2204727,0.1301996,1.0023262],"wrist":[-0.2314727,0.1135596,0.8171862],"holding":false},"bag":true,"hand-1":[-0.2334527,0.1105644,0.783861],"arm1":{"shoulder":[0.1624727,-0.0156804,1.2624001],"elbow":[0.234,0.0303196,0.9943262],"wrist":[0.268,-0.0366804,0.7623262],"holding":false},"hand1":[0.27412,-0.0487404,0.7205662],"tris":6638},
"145":{"x":-60.1,"y":45,"z":0,"rot":3.4215927,"role":"farmer","seed":4225,"regions":[["foot-1",0],["shin-1",180],["thigh-1",412],["foot1",600],["shin1",780],["thigh1",1012],["body",1200],["neck",1952],["head",1996],["cargo",4494],["arm-1",6802],["fore-1",7086],["cuff-1",7182],["hand-1",7274],["arm1",7490],["fore1",7774],["cuff1",7870],["hand1",7962]],"foot-1":{"ankle":[-0.1117502,-0.055,0.091],"knee":[-0.1028426,-0.0636,0.4414227],"pelvis":[-0.0957377,0,0.8357069]},"stride":0.055,"lean":-0.0872291,"hip":0.8357069,"sh":1.3306909,"waist":0.9787069,"span":0.1706999,"shift":-0.0197377,"manual":true,"carrier":true,"skirt":false,"foot1":{"ankle":[0.1042498,0.055,0.091],"knee":[0.0791574,-0.0064,0.4414227],"pelvis":[0.0562623,0,0.8357069]},"chin":[-60.1335023,45.1165079,1.4326909],"heading":-2.7444825,"arm-1":{"shoulder":[-0.1586999,-0.0872291,1.2930179],"elbow":[-0.2166999,0.0029709,1.0276909],"wrist":[-0.2276999,-0.0641291,0.8138409],"holding":false},"bag":false,"hand-1":[-0.2296799,-0.0762071,0.7753479],"arm1":{"shoulder":[0.1586999,-0.0872291,1.280364],"elbow":[0.238,-0.2632291,1.1116909],"wrist":[0.159,-0.3922291,1.3456909],"holding":true},"hand1":[0.137,-0.4242291,1.3716909],"tris":8178},
"146":{"x":-69.45,"y":53,"z":0,"rot":0.28,"role":"merchant","seed":8580,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2072],["head",2116],["arm-1",4492],["fore-1",4776],["hand-1",4976],["arm1",5192],["fore1",5476],["hand1",5676]],"foot-1":{"ankle":[-0.1063983,0.0555,0.091],"knee":[-0.0859419,-0.00614,0.4316493],"pelvis":[-0.0675698,0,0.8138143]},"stride":-0.0555,"lean":-0.01733,"hip":0.8138143,"sh":1.291597,"waist":0.9568143,"span":0.1640124,"shift":0.0084302,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1096017,-0.0555,0.091],"knee":[0.0960581,-0.06386,0.4316493],"pelvis":[0.0844302,0,0.8138143]},"chin":[-69.4358147,52.950669,1.393597],"heading":0.3201475,"arm-1":{"shoulder":[-0.1520124,-0.01733,1.2542624],"elbow":[-0.2100124,0.00215,0.988597],"wrist":[-0.2210124,-0.12904,0.774912],"holding":false},"bag":false,"hand-1":[-0.2229924,-0.1526542,0.7364487],"arm1":{"shoulder":[0.1520124,-0.01733,1.2409317],"elbow":[0.2100124,0.07319,0.988597],"wrist":[0.2210124,0.00638,0.774912],"holding":false},"hand1":[0.2229924,-0.0056458,0.7364487],"tris":5892},
"147":{"x":-69.45,"y":62,"z":0,"rot":3.4215927,"role":"lawyer","seed":5998,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5106],["fore-1",5390],["hand-1",5590],["arm1",5806],["fore1",6090],["hand1",6290],["bag",6506]],"foot-1":{"ankle":[-0.1094116,0.037,0.091],"knee":[-0.0954575,-0.01576,0.430987],"pelvis":[-0.0834292,0,0.8123309]},"stride":-0.037,"lean":-0.0215752,"hip":0.8123309,"sh":1.2889481,"waist":0.9553309,"span":0.1763793,"shift":-0.0074292,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1065884,-0.037,0.091],"knee":[0.0865425,-0.05424,0.430987],"pelvis":[0.0685708,0,0.8123309]},"chin":[-69.4653585,62.0534108,1.3909481],"heading":-3.037421,"arm-1":{"shoulder":[-0.1643793,-0.0215752,1.2503037],"elbow":[-0.2223793,0.0097448,0.9859481],"wrist":[-0.2333793,-0.1107152,0.7661581],"holding":false},"bag":true,"hand-1":[-0.2353593,-0.132398,0.7265959],"arm1":{"shoulder":[0.1643793,-0.0215752,1.2395925],"elbow":[0.234,0.0244248,0.9779481],"wrist":[0.268,-0.0425752,0.7459481],"holding":false},"hand1":[0.27412,-0.0546352,0.7041881],"tris":6638},
"148":{"x":-60.1,"y":74,"z":0,"rot":0.28,"role":"clerk","seed":7785,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",4722],["fore-1",5006],["hand-1",5206],["arm1",5518],["fore1",5802],["hand1",6002]],"foot-1":{"ankle":[-0.1072231,0.15,0.091],"knee":[-0.0885465,0.043,0.4294976],"pelvis":[-0.0719109,0,0.8089947]},"stride":-0.15,"lean":-0.0116054,"hip":0.8089947,"sh":1.2829905,"waist":0.9519947,"span":0.1677649,"shift":0.0040891,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1087769,-0.15,0.091],"knee":[0.0934535,-0.113,0.4294976],"pelvis":[0.0800891,0,0.8089947]},"chin":[-60.0873967,73.9561707,1.3849905],"heading":0.2515695,"arm-1":{"shoulder":[-0.1557649,-0.0116054,1.2320527],"elbow":[-0.2067649,-0.0246054,0.9809905],"wrist":[-0.062,-0.1966054,0.8839905],"holding":false},"bag":false,"hand-1":[-0.0359423,-0.2275654,0.8665305],"arm1":{"shoulder":[0.1557649,-0.0116054,1.2459283],"elbow":[0.2137649,0.1393946,0.9799905],"wrist":[0.2247649,0.1273946,0.7974905],"holding":false},"hand1":[0.2267449,0.1252346,0.7646405],"tris":6218},
"149":{"x":-69.45,"y":85,"z":0,"rot":3.4215927,"role":"police","seed":8311,"regions":[["foot-1",0],["shin-1",356],["thigh-1",644],["foot1",832],["shin1",1188],["thigh1",1476],["body",1664],["neck",2476],["head",2520],["arm-1",5410],["fore-1",5694],["hand-1",5894],["arm1",6110],["fore1",6394],["hand1",6594]],"foot-1":{"ankle":[-0.1105914,0.0555,0.091],"knee":[-0.0991834,-0.00614,0.4386718],"pelvis":[-0.0896391,0,0.8295448]},"stride":-0.0555,"lean":-0.0155221,"hip":0.8295448,"sh":1.3196871,"waist":0.9725448,"span":0.1745083,"shift":-0.0136391,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1054086,-0.0555,0.091],"knee":[0.0828166,-0.06386,0.4386718],"pelvis":[0.0623609,0,0.8295448]},"chin":[-69.4636857,85.0475935,1.4216871],"heading":-2.7843383,"arm-1":{"shoulder":[-0.1625083,-0.0155221,1.27627],"elbow":[-0.235,0.1154779,1.0376871],"wrist":[-0.04,0.1614779,0.8686871],"holding":false},"bag":false,"hand-1":[-0.0049,0.1697579,0.8382671],"arm1":{"shoulder":[0.1625083,-0.0155221,1.2751042],"elbow":[0.235,0.1154779,1.0376871],"wrist":[0.04,0.1614779,0.8686871],"holding":false},"hand1":[0.0049,0.1697579,0.8382671],"tris":6810},
"167":{"x":-148,"y":2,"z":0,"rot":1.42,"role":"teacher","seed":1241,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5036],["fore-1",5320],["hand-1",5520],["arm1",5832],["fore1",6116],["hand1",6316],["bag",6532]],"foot-1":{"ankle":[-0.1067286,-0.055,0.091],"knee":[-0.0869851,-0.0636,0.4573056],"pelvis":[-0.0693084,0,0.8712845]},"stride":0.055,"lean":-0.0168223,"hip":0.8712845,"sh":1.3942224,"waist":1.0142845,"span":0.1807319,"shift":0.0066916,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1092714,0.055,0.091],"knee":[0.0950149,-0.0064,0.4573056],"pelvis":[0.0826916,0,0.8712845]},"chin":[-147.9497544,1.9923652,1.4962224],"heading":1.0611315,"arm-1":{"shoulder":[-0.1687319,-0.0168223,1.3572048],"elbow":[-0.2197319,-0.0298223,1.0922224],"wrist":[-0.062,-0.2018223,0.9952224],"holding":false},"bag":true,"hand-1":[-0.0336083,-0.2327823,0.9777624],"arm1":{"shoulder":[0.1687319,-0.0168223,1.34324],"elbow":[0.234,0.0291777,1.0832224],"wrist":[0.268,-0.0378223,0.8512224],"holding":false},"hand1":[0.27412,-0.0498823,0.8094624],"tris":6664},
"168":{"x":-146.75,"y":1.94,"z":0,"rot":-1.24,"role":"lawyer","seed":4698,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5106],["fore-1",5390],["hand-1",5590],["arm1",5806],["fore1",6090],["hand1",6290],["bag",6506]],"foot-1":{"ankle":[-0.1090391,-0.073,0.091],"knee":[-0.0942815,-0.07296,0.4311321],"pelvis":[-0.0814691,0,0.8126559]},"stride":0.073,"lean":-0.0156512,"hip":0.8126559,"sh":1.2895284,"waist":0.9556559,"span":0.1777725,"shift":-0.0054691,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1069609,0.073,0.091],"knee":[0.0877185,0.00296,0.4311321],"pelvis":[0.0705309,0,0.8126559]},"chin":[-146.7969593,1.9238735,1.3915284],"heading":-1.2971438,"arm-1":{"shoulder":[-0.1657725,-0.0156512,1.2472725],"elbow":[-0.2237725,0.0860688,0.9865284],"wrist":[-0.2347725,0.0294088,0.7786184],"holding":false},"bag":true,"hand-1":[-0.2367525,0.01921,0.7411946],"arm1":{"shoulder":[0.1657725,-0.0156512,1.2437843],"elbow":[0.234,0.0303488,0.9785284],"wrist":[0.268,-0.0366512,0.7465284],"holding":false},"hand1":[0.27412,-0.0487112,0.7047684],"tris":6638},
"169":{"x":-136.4,"y":2.8,"z":0,"rot":-0.65,"role":"police","seed":4632,"regions":[["foot-1",0],["shin-1",356],["thigh-1",644],["foot1",832],["shin1",1188],["thigh1",1476],["body",1664],["neck",2476],["head",2520],["arm-1",5410],["fore-1",5694],["hand-1",5894],["arm1",6110],["fore1",6394],["hand1",6594]],"foot-1":{"ankle":[-0.1123356,-0.02701,0.091],"knee":[-0.1046912,-0.0490452,0.4379562],"pelvis":[-0.0988187,0,0.8279419]},"stride":0.02701,"lean":-0.019341,"hip":0.8279419,"sh":1.3168247,"waist":0.9709419,"span":0.1717881,"shift":-0.0228187,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1036644,0.02701,0.091],"knee":[0.0773088,-0.0209548,0.4379562],"pelvis":[0.0531813,0,0.8279419]},"chin":[-136.4322812,2.7575361,1.4188247],"heading":-1.0561891,"arm-1":{"shoulder":[-0.1597881,-0.019341,1.2709012],"elbow":[-0.235,0.111659,1.0348247],"wrist":[-0.04,0.157659,0.8658247],"holding":false},"bag":false,"hand-1":[-0.0049,0.165939,0.8354047],"arm1":{"shoulder":[0.1597881,-0.019341,1.2747482],"elbow":[0.235,0.111659,1.0348247],"wrist":[0.04,0.157659,0.8658247],"holding":false},"hand1":[0.0049,0.165939,0.8354047],"tris":6810},
"170":{"x":-132.1,"y":0.4,"z":0,"rot":-1.04,"role":"lady","seed":5035,"regions":[["foot-1",0],["shin-1",356],["foot1",472],["shin1",828],["body",944],["neck",1676],["head",1720],["arm-1",4326],["fore-1",4610],["cuff-1",4706],["hand-1",4798],["arm1",5014],["fore1",5298],["cuff1",5394],["hand1",5486],["bag",5702]],"foot-1":{"ankle":[-0.0757565,-0.0852,0.091],"knee":[-0.0839153,-0.079304,0.4116175],"pelvis":[-0.0641921,0,0.7689433]},"stride":0.0852,"lean":-0.0071764,"hip":0.7689433,"sh":1.2114701,"waist":0.9119433,"span":0.1470063,"shift":0.0118079,"manual":false,"carrier":false,"skirt":true,"foot1":{"ankle":[0.0802435,0.0852,0.091],"knee":[0.0980847,0.009304,0.4116175],"pelvis":[0.0878079,0,0.7689433]},"chin":[-132.1355107,0.3791557,1.3134701],"heading":-1.0006138,"arm-1":{"shoulder":[-0.1350063,-0.0071764,1.1714097],"elbow":[-0.1860063,-0.0201764,0.9094701],"wrist":[-0.062,-0.1921764,0.8124701],"holding":false},"bag":true,"hand-1":[-0.0396789,-0.2231364,0.7950101],"arm1":{"shoulder":[0.1350063,-0.0071764,1.1635305],"elbow":[0.234,0.0388236,0.9004701],"wrist":[0.268,-0.0281764,0.6684701],"holding":false},"hand1":[0.27412,-0.0402364,0.6267101],"tris":5834},
"171":{"x":-130,"y":2.4,"z":0,"rot":0.9,"role":"clerk","seed":4829,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",4652],["fore-1",4936],["hand-1",5136],["arm1",5448],["fore1",5732],["hand1",5932],["bag",6148]],"foot-1":{"ankle":[-0.1092487,-0.142,0.091],"knee":[-0.0949433,-0.10884,0.4371194],"pelvis":[-0.0825721,0,0.8260675]},"stride":0.142,"lean":-0.0103118,"hip":0.8260675,"sh":1.3134776,"waist":0.9690675,"span":0.1647756,"shift":-0.0065721,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1067513,0.142,0.091],"knee":[0.0870567,0.03884,0.4371194],"pelvis":[0.0694279,0,0.8260675]},"chin":[-129.9652894,2.3724553,1.4154776],"heading":1.2856893,"arm-1":{"shoulder":[-0.1527756,-0.0103118,1.2759986],"elbow":[-0.2037756,-0.0233118,1.0114776],"wrist":[-0.062,-0.1953118,0.9144776],"holding":false},"bag":true,"hand-1":[-0.0364804,-0.2262718,0.8970176],"arm1":{"shoulder":[0.1527756,-0.0103118,1.2629566],"elbow":[0.234,0.0356882,1.0024776],"wrist":[0.268,-0.0313118,0.7704776],"holding":false},"hand1":[0.27412,-0.0433718,0.7287176],"tris":6280},
"172":{"x":-72.05,"y":64,"z":0,"rot":0.0,"role":"gentry","seed":9394,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",5106],["fore-1",5390],["hand-1",5590],["arm1",5806],["fore1",6090],["hand1",6290],["bag",6506]],"foot-1":{"ankle":[-0.1091878,0.15,0.091],"knee":[-0.0947508,0.043,0.4425196],"pelvis":[-0.0822514,0,0.8381638]},"stride":-0.15,"lean":-0.013537,"hip":0.8381638,"sh":1.3350782,"waist":0.9811638,"span":0.1775951,"shift":-0.0062514,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1068122,-0.15,0.091],"knee":[0.0872492,-0.113,0.4425196],"pelvis":[0.0697486,0,0.8381638]},"chin":[-72.05,63.952463,1.4370782],"heading":0.331063,"arm-1":{"shoulder":[-0.1655951,-0.013537,1.2854551],"elbow":[-0.2235951,-0.054537,1.0320782],"wrist":[-0.2345951,-0.240537,0.8495782],"holding":false},"bag":true,"hand-1":[-0.2365751,-0.274017,0.8167282],"arm1":{"shoulder":[0.1655951,-0.013537,1.2967014],"elbow":[0.234,0.032463,1.0240782],"wrist":[0.268,-0.034537,0.7920782],"holding":false},"hand1":[0.27412,-0.046597,0.7503182],"tris":6638},
"173":{"x":-71.05,"y":65,"z":0,"rot":1.65,"role":"clerk","seed":5772,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2232],["head",2276],["arm-1",4652],["fore-1",4936],["hand-1",5136],["arm1",5352],["fore1",5636],["hand1",5836]],"foot-1":{"ankle":[-0.1086498,-0.055,0.091],"knee":[-0.0930519,-0.0636,0.4522774],"pelvis":[-0.0794198,0,0.8600214]},"stride":0.055,"lean":-0.0093827,"hip":0.8600214,"sh":1.3741096,"waist":1.0030214,"span":0.164351,"shift":-0.0034198,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1073502,0.055,0.091],"knee":[0.0889481,-0.0064,0.4522774],"pelvis":[0.0725802,0,0.8600214]},"chin":[-71.0067533,65.0034325,1.4761096],"heading":1.9671715,"arm-1":{"shoulder":[-0.152351,-0.0093827,1.334492],"elbow":[-0.210351,0.0808173,1.0711096],"wrist":[-0.221351,0.0137173,0.8572596],"holding":false},"bag":false,"hand-1":[-0.223331,0.0016393,0.8187666],"arm1":{"shoulder":[0.152351,-0.0093827,1.3257271],"elbow":[0.210351,0.0104173,1.0711096],"wrist":[0.221351,-0.1204827,0.8572596],"holding":false},"hand1":[0.223331,-0.1440447,0.8187666],"tris":6052},
"174":{"x":-72.085,"y":69,"z":0,"rot":3.3,"role":"police","seed":868,"regions":[["foot-1",0],["shin-1",356],["thigh-1",644],["foot1",832],["shin1",1188],["thigh1",1476],["body",1664],["neck",2476],["head",2520],["arm-1",5410],["fore-1",5694],["hand-1",5894],["arm1",6110],["fore1",6394],["hand1",6594]],"foot-1":{"ankle":[-0.1045907,0.03811,0.091],"knee":[-0.0802338,-0.0151828,0.4533581],"pelvis":[-0.0580564,0,0.8624421]},"stride":-0.03811,"lean":-0.0129962,"hip":0.8624421,"sh":1.3784324,"waist":1.0054421,"span":0.1773007,"shift":0.0179436,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1114093,-0.03811,0.091],"knee":[0.1017662,-0.0548172,0.4533581],"pelvis":[0.0939436,0,0.8624421]},"chin":[-72.0924134,69.0464078,1.4804324],"heading":-2.7880991,"arm-1":{"shoulder":[-0.1653007,-0.0129962,1.330194],"elbow":[-0.235,0.1180038,1.0964324],"wrist":[-0.04,0.1640038,0.9274324],"holding":false},"bag":false,"hand-1":[-0.0049,0.1722838,0.8970124],"arm1":{"shoulder":[0.1653007,-0.0129962,1.3386707],"elbow":[0.235,0.1180038,1.0964324],"wrist":[0.04,0.1640038,0.9274324],"holding":false},"hand1":[0.0049,0.1722838,0.8970124],"tris":6810},
"175":{"x":-69.8,"y":72,"z":0,"rot":4.95,"role":"kimono","seed":7819,"regions":[["foot-1",0],["shin-1",180],["foot1",296],["shin1",476],["body",592],["neck",1452],["head",1496],["arm-1",4140],["fore-1",4424],["hand-1",4692],["arm1",4908],["fore1",5192],["hand1",5460]],"foot-1":{"ankle":[-0.0796581,-0.02035,0.091],"knee":[-0.0962361,-0.045582,0.420863],"pelvis":[-0.0847268,0,0.7896532]},"stride":0.02035,"lean":-0.0206939,"hip":0.7896532,"sh":1.2484521,"waist":0.9326532,"span":0.1566955,"shift":-0.0087268,"manual":false,"carrier":false,"skirt":true,"foot1":{"ankle":[0.0763419,0.02035,0.091],"knee":[0.0857639,-0.024418,0.420863],"pelvis":[0.0672732,0,0.7896532]},"chin":[-69.8531572,71.9871261,1.3504521],"heading":-1.7741511,"arm-1":{"shoulder":[-0.1446955,-0.0206939,1.2108319],"elbow":[-0.1956955,-0.0336939,0.9464521],"wrist":[-0.062,-0.2056939,0.8494521],"holding":false},"bag":false,"hand-1":[-0.0379348,-0.2366539,0.8319921],"arm1":{"shoulder":[0.1446955,-0.0206939,1.1980723],"elbow":[0.1956955,-0.0336939,0.9464521],"wrist":[0.062,-0.2056939,0.8754521],"holding":false},"hand1":[0.0379348,-0.2366539,0.8626721],"tris":5676},
"176":{"x":-72.29,"y":77,"z":0,"rot":6.6,"role":"merchant","seed":8746,"regions":[["foot-1",0],["shin-1",356],["thigh-1",544],["foot1",732],["shin1",1088],["thigh1",1276],["body",1464],["neck",2072],["head",2116],["arm-1",4562],["fore-1",4846],["hand-1",5046],["arm1",5262],["fore1",5546],["hand1",5746]],"foot-1":{"ankle":[-0.1038354,0.0555,0.091],"knee":[-0.0778486,-0.00614,0.4464314],"pelvis":[-0.0540809,0,0.8469264]},"stride":-0.0555,"lean":-0.0144325,"hip":0.8469264,"sh":1.3507257,"waist":0.9899264,"span":0.1769964,"shift":0.0219191,"manual":false,"carrier":false,"skirt":false,"foot1":{"ankle":[0.1121646,-0.0555,0.091],"knee":[0.1041514,-0.06386,0.4464314],"pelvis":[0.0979191,0,0.8469264]},"chin":[-72.2749113,76.9539779,1.4527257],"heading":-0.1069983,"arm-1":{"shoulder":[-0.1649964,-0.0144325,1.2998569],"elbow":[-0.2229964,0.0050475,1.0477257],"wrist":[-0.2339964,-0.1261425,0.8340407],"holding":false},"bag":false,"hand-1":[-0.2359764,-0.1497567,0.7955774],"arm1":{"shoulder":[0.1649964,-0.0144325,1.3135944],"elbow":[0.2229964,0.0760875,1.0477257],"wrist":[0.2339964,0.0092775,0.8340407],"holding":false},"hand1":[0.2359764,-0.0027483,0.7955774],"tris":5962}
}'''
