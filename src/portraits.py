"""Project the HM08 face from its own UV atlas into each actor's head space."""
from pathlib import Path
import bpy, numpy as np
from math import sin,cos,pi
from headmesh import model,D,delta
from functools import lru_cache

@lru_cache(None)
def material(tag):
    m=bpy.data.materials.new('Portrait • '+tag)
    m.use_nodes=True
    nt=m.node_tree
    shader=nt.nodes.get('Principled BSDF')
    def put(n,v):shader.inputs[n].default_value=v
    if tag in ('iris','pupil','sclera','brow'):
        put('Base Color',dict(iris=(.045,.017,.006,1),pupil=(.002,.001,.0008,1),sclera=(.52,.405,.318,1),brow=(.032,.015,.009,1))[tag])
        put('Roughness',.48 if tag=='brow' else .23)
        if tag!='brow':put('Coat Weight',.22)
        return m
    tex=nt.nodes.new('ShaderNodeTexImage');tex.location=(-730,220)
    tex.image=bpy.data.images.load(str(D/(tag+'.png')),check_existing=True)
    if not tex.image.packed_file:tex.image.pack()
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.location=(-340,260)
    mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
    mix.inputs[2].default_value=(.95,.794,.65,1.)
    nt.links.new(tex.outputs[0],mix.inputs[1]);nt.links.new(mix.outputs[0],shader.inputs['Base Color'])
    put('Subsurface Weight',.095);put('Subsurface Scale',.0023);put('Roughness',.50)
    bump=nt.nodes.new('ShaderNodeBump');bump.location=(-350,-230)
    bump.inputs['Distance'].default_value=.00055;bump.inputs['Strength'].default_value=.36
    nt.links.new(tex.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],shader.inputs['Normal'])
    return m

def head(female,age,seed):
    v,uv,f,g=model(female,age,seed)
    eye=v[g['joint-l-eye']].mean(0)
    chin=v[g['joint-jaw']].mean(0)
    xyz=np.column_stack((v[:,0]*(.0304/eye[0]),-(v[:,2]-eye[2])*.105-.066,(v[:,1]-eye[1])*.106/(eye[1]-chin[1])+.106))
    xyz[:,1]-=.30*np.maximum(0.,xyz[:,1])
    xyz[:,2]-=.16*np.maximum(0.,xyz[:,2]-.151)
    taper=np.clip((.035-xyz[:,2])/.075,0,1)
    xyz[:,0]*=1-.24*taper
    xyz[:,1]*=1-.47*taper*np.clip((xyz[:,1]+.07)/.06,0,1)
    valid=xyz[:,2]>-.028
    faces=[];pts=[];coords=[];remap={}
    for row in f:
        if not valid[row[0][0]] or any(not valid[a] for a,b in row):continue
        ids=[]
        for a,b in row:
            if a not in remap:
                remap[a]=len(pts);pts.append(xyz[a])
            ids.append(remap[a]);coords.append(uv[b])
        faces.append(ids)
    slots=[0]*len(faces)
    from mathutils.bvhtree import BVHTree
    bvh=BVHTree.FromPolygons(pts,faces)
    for side in [-1,1]:
        prev=None
        for j in range(24):
            u=j/23
            x=side*(.011+.042*u)
            middle=.124+(.0058 if female else .0039)*sin(pi*u)-.002*u+.0005*sin(seed)
            r=(.0023 if female else .0033)*(.10+.90*sin(pi*u**.69)**.48)*(1.0-.22*u)
            for h in [-1,0,1]:
                z=middle+h*r
                hit=bvh.ray_cast((x,-.15,z),(0.,1.,0.))[0]
                pts.append((x,hit[1]-.00044-.00079*(1-abs(h)),z))
            idx=len(pts)-3
            if prev is not None:
                for k in range(2):
                    row=[prev+k,idx+k,idx+k+1,prev+k+1]
                    faces.append(row[::side]);slots.append(4);coords.extend([(0.,0.)]*4)
            prev=idx
    # The polar axis of each eyeball looks along local -Y.
    for side in [-1,1]:
        start=len(pts);cnt=20
        for j,t in enumerate([.0001,.087,.166,.25,.355,.405,.48,.61,.77,1.,1.32,1.65,2.1,2.66,pi-.0001]):
            for k in range(cnt):
                x=2*pi*k/cnt
                pts.append([side*.0304+.01525*sin(t)*cos(x),-.066-.016*cos(t),.1058+.01465*sin(t)*sin(x)])
                if not j:continue
                a=start+(j-1)*cnt+k;b=start+(j-1)*cnt+(k+1)%cnt
                faces.append((a,a+cnt,b+cnt,b));slots.append(3 if j<=2 else 2 if j<=5 else 1)
                coords.extend([(0.,0.)]*4)
    blink=np.zeros_like(pts)
    close=(delta('eye-left-closure')+delta('eye-right-closure'))[list(remap)]
    blink[:len(close)]=close[:,[0,2,1]]*np.array([.0304/eye[0],-.105,.106/(eye[1]-chin[1])])
    return np.array(pts),faces,coords,slots,blink

def coords(block):
    a=np.empty(3*len(block),dtype='f');block.foreach_get('co',a);return a.reshape((-1,3))

def adapt(o,seed,female):
    original=o.data
    theta=o['heading'];rot=np.array([[cos(theta),-sin(theta),0],[sin(theta),cos(theta),0],[0,0,1.]])
    chin=np.array(o['chin'])
    orig=coords(original.vertices)
    ids=np.arange(len(orig))
    if 'Head' in o.vertex_groups:
        group=o.vertex_groups['Head']
        ids=np.array([v.index for v in original.vertices if any(g.group==group.index for g in v.groups)])
    skin=np.zeros(len(orig),bool);fabric=np.zeros(len(orig),bool)
    poly=np.empty(len(original.polygons),dtype='i');original.polygons.foreach_get('material_index',poly)
    vids=np.empty(len(original.loops),dtype='i');original.loops.foreach_get('vertex_index',vids)
    counts=np.empty(len(poly),dtype='i');original.polygons.foreach_get('loop_total',counts)
    codes=np.repeat(np.array([int(m.name[:2]) if m.name[:2].isdigit() else 8 for m in original.materials])[poly],counts)
    skin[vids[codes==10]]=True;fabric[vids[codes==8]]=True
    x,y,z=((orig-chin)@rot).T
    brow=fabric&(y<-.059)&(z<.134)&(z>.115)&(abs(x)<.059)
    replace=skin|brow
    # The 1941 portrait records one individual's spectacles, not an issue
    # accessory. Hide the old metal rims with the source face; the visor's
    # hardware is above 0.15 m. Keep the bound head mesh intact.
    if original.shape_keys and original.shape_keys.name.split()[-1]=='police':
        metal=np.zeros(len(orig),bool)
        metal[vids[codes==6]]=True
        rims=metal&(z>.075)&(z<.14)
        assert rims[ids].any(), o.name
        replace |= rims
    hide=ids[replace[ids]]
    assert len(hide)>80, (o.name,len(hide))
    vg=o.vertex_groups.new(name='Replaced skin');vg.add(hide.tolist(),1.,'REPLACE')
    mask=o.modifiers.new('Keep headwear and spectacles','MASK');mask.vertex_group=vg.name;mask.invert_vertex_group=True
    age=[.09,.19,.26,.07,.48,.34,.17,.61,.11,.33,.21][(seed*13)%11]
    tag=('young' if age<.24 else 'middleage' if age<.56 else 'old')+'_asian_'+('female' if female else 'male')
    pts,faces,uv,slots,blink=head(female,age,seed)
    pts=pts@rot.T+chin
    m=bpy.data.meshes.new('HM08 • '+o.name)
    m.from_pydata(pts.tolist(),[],faces)
    m.update();m.shade_smooth()
    for k in (tag,'sclera','iris','pupil','brow'):m.materials.append(material(k))
    m.polygons.foreach_set('material_index',np.asarray(slots,dtype='i'))
    m.uv_layers.new(name='Face atlas').data.foreach_set('uv',np.asarray(uv,dtype='f').ravel())
    obj=bpy.data.objects.new('面容 • '+o.name,m)
    o.users_collection[0].objects.link(obj)
    obj.parent=o
    obj['base']='MakeHuman HM08, CC0';obj['actor']=seed
    keys=original.shape_keys
    if keys:
        base=np.c_[orig[ids],np.ones(len(ids))]
        inverse=np.linalg.pinv(base);p=np.c_[pts,np.ones(len(pts))]
        for j,k in enumerate(keys.key_blocks):
            dest=obj.shape_key_add(name=k.name,from_mix=False)
            if j:
                now=coords(k.data)[ids]
                mat=inverse@now
                assert abs(base@mat-now).max()<.0003
                dest.data.foreach_set('co',(p@mat).astype('f').ravel())
        anim=m.shape_keys.animation_data_create();anim.action=keys.animation_data.action
        anim.action_slot=keys.animation_data.action_slot
    elif o.get("freight_head"):
        obj.shape_key_add(name="Rest",from_mix=False)
        k=obj.shape_key_add(name="Blink",from_mix=False)
        k.data.foreach_set('co',(pts+.92*blink@rot.T).astype('f').ravel())
        for t in ([1000,1076] if seed%2 else [1033,1105]):
            for frame,val in [(t-2,0.),(t,1.),(t+1,.77),(t+3,0.)]:
                k.value=val;k.keyframe_insert('value',frame=frame)
    return obj

def apply(s):
    people=[o for o in s.objects if 'chin' in o]
    for i,o in enumerate(people):
        female=bool(o.data.shape_keys and o.data.shape_keys.name.split()[-1] in ('lady','kimono'))
        adapt(o,o.get('actor_id',i+150),female)
    s.frame_set(s.frame_current)
    print('Recast portraits:',len(people),flush=True)
