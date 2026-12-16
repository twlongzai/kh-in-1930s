"""Takao, architectural finishes and fittings. All PBR maps come from the packed project."""
import bpy
import numpy as np
from math import cos, sin, pi
from mathutils import Vector
from random import Random

LOTS=('堀江町・','山下町・商店')
SHEDS='岸壁上屋 '
CIVIC=('湊町・市役所','原打狗公館・高雄州廳')
TARGET=LOTS+CIVIC+(SHEDS,'榮町・肥料工場','市街・遠景')

# Prefix -> new packed maps if any, measured mean linear luma, contrast, normal, tile frequency.
RECIPES={
    1:(None,.1588,.32,.42, .91),
    2:(None,.0886,.51,.80,1.67),
    3:(None,.1788,.78,.70,1.43),
    4:(None,.1298,.58,.91,1.15),
    5:('grey_plaster_02',.2332,.76,.68,2.45),
    6:(None,.3039,.43,.39,1.36),
    16:('grey_plaster_02',.2332,.56,.49,1.65),
}
def finish(mat,k):
    mat=mat.copy()
    mat.name='港街・'+mat.name
    nt=mat.node_tree
    link=nt.links.new
    bs=nt.nodes.get('Principled BSDF')
    base=bs.inputs['Base Color'].links[0].from_socket
    def node(kind,x,y,label):
        n=nt.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        n.label=label
        return n
    if k in RECIPES:
        repl,mean,contrast,normal,_=RECIPES[k]
        for n in nt.nodes:
            if n.type=='TEX_IMAGE' and repl:
                mode=n.label.split(' / ')[-1]
                n.image=bpy.data.images[repl+'_'+mode+'.jpg']
                n.label=repl+' / '+mode
            if n.label=='Normalised fibre / grain':
                n.inputs[1].default_value=contrast/mean
                n.inputs[2].default_value=1-contrast
            if n.type=='NORMAL_MAP':n.inputs[0].default_value=normal
    co=node('TexCoord',-1140,1060,'Metres').outputs['Object']
    stretch=node('VectorMath',-940,1060,'Patina')
    stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(1.8,1.8,.42) if k!=19 else (8,8,6)
    link(co,stretch.inputs[0])
    noise=node('TexNoise',-725,1060,'Rain tracks')
    noise.inputs['Scale'].default_value=2.1 if k!=7 else 1.35
    noise.inputs['Detail'].default_value=3
    noise.inputs['Roughness'].default_value=.64
    link(stretch.outputs[0],noise.inputs[0])
    wear=node('Math',-493,1060,'Pigment retention')
    wear.operation='MULTIPLY_ADD'
    wear.inputs[1].default_value=1.22 if k!=7 else 1.85
    wear.inputs[2].default_value=.30 if k!=7 else .055
    link(noise.outputs[0],wear.inputs[0])
    factor=wear.outputs[0]
    if k in (1,2,3,5,16):
        z=node('SeparateXYZ',-715,690,'Height')
        link(co,z.inputs[0])
        foot=node('MapRange',-495,850,'Waterline')
        foot.clamp=True
        link(z.outputs['Z'],foot.inputs[0])
        for i,v in enumerate((.04,.89,.53,1.0)):foot.inputs[1+i].default_value=v
        damp=node('Math',-251,935,'Rising damp')
        damp.operation='MULTIPLY'
        link(factor,damp.inputs[0])
        link(foot.outputs[0],damp.inputs[1])
        factor=damp.outputs[0]
    if k==7:
        bs.inputs['Coat Weight'].default_value=.26
        bs.inputs['Transmission Weight'].default_value=.16
        bs.inputs['Roughness'].default_value=.095
        bump=node('Bump',-100,-160,'Drawn glass')
        bump.inputs['Distance'].default_value=.011
        bump.inputs['Strength'].default_value=.42
        link(noise.outputs[0],bump.inputs['Height'])
        link(bump.outputs[0],bs.inputs['Normal'])
    out=node('VectorMath',233,765,'Exposure')
    out.operation='SCALE'
    link(base,out.inputs[0])
    link(factor,out.inputs['Scale'])
    link(out.outputs[0],bs.inputs['Base Color'])
    return mat

def resurface(ob,mats,rng,near):
    if ob.data.users>1:ob.data=ob.data.copy()
    me=ob.data
    slots=[int(m.name[:2]) for m in me.materials]
    idx=np.empty(len(me.polygons),'i')
    me.polygons.foreach_get('material_index',idx)
    tag=np.repeat(np.asarray(slots)[idx],3)
    uv=me.uv_layers[0].uv
    coords=np.empty((len(uv),2),'f')
    uv.foreach_get('vector',coords.ravel())
    tint=me.color_attributes['Tint'].data
    rgba=np.empty((len(tint),4),'f')
    tint.foreach_get('color_srgb',rgba.ravel())
    for i,k in enumerate(slots):
        if k not in (*RECIPES,7,19):continue
        if k not in mats:mats[k]=finish(me.materials[i],k)
        # NCPI first city office: roughcast on the brick core alone.
        # Keep all other public and commercial plaster on the shared shader.
        if k==1 and ob.get('source_name')==CIVIC[0]:
            plaster=mats[k].copy()
            plaster.name='湊町市役所・粗面壁'
            nt=plaster.node_tree
            normal=nt.nodes.get('Principled BSDF').inputs['Normal']
            texture=nt.nodes.new('ShaderNodeTexNoise')
            texture.location=(-730,-800)
            texture.label='Roughcast aggregate'
            texture.inputs['Scale'].default_value=29.
            texture.inputs['Detail'].default_value=2.
            texture.inputs['Roughness'].default_value=.68
            metres=next(n for n in nt.nodes if n.label=='Metres')
            nt.links.new(metres.outputs['Object'],texture.inputs['Vector'])
            relief=nt.nodes.new('ShaderNodeBump')
            relief.location=(-390,-800)
            relief.inputs['Distance'].default_value=.018
            relief.inputs['Strength'].default_value=.78
            nt.links.new(texture.outputs['Fac'],relief.inputs['Height'])
            if normal.is_linked:
                nt.links.new(normal.links[0].from_socket,relief.inputs['Normal'])
            nt.links.new(relief.outputs['Normal'],normal)
            me.materials[i]=plaster
        else:
            me.materials[i]=mats[k]
        mask=tag==k
        if k in RECIPES:
            coords[mask]=coords[mask]*RECIPES[k][-1]+(rng.random(),rng.random())
        if k in (1,2,3,5,7,16):
            tone={2:(.89,.99,1.04),3:(1.06,1.11,1.15),7:(.77,.86,.91)}.get(k,(1.,1.,1.))
            rgba[mask,:3]*=np.array(tone)*rng.uniform(.91,1.06)
    uv.foreach_set('vector',coords.ravel())
    tint.foreach_set('color_srgb',np.minimum(1.,rgba).ravel())
    if near:
        # Only major masonry and joinery. Exclude details like grilles and shutters.
        points=np.empty((len(me.vertices),3),'f')
        me.vertices.foreach_get('co',points.ravel())
        e=np.empty((len(me.edges),2),'i')
        me.edges.foreach_get('vertices',e.ravel())
        corners=np.empty(len(me.loops),'i')
        me.loops.foreach_get('edge_index',corners)
        keep=np.zeros(len(e),bool)
        keep[corners[np.isin(tag,(1,2,3,5,16))]]=True
        dif=np.abs(points[e[:,1]]-points[e[:,0]])
        keep&=(dif.max(axis=1)>.36)&((dif>.00001).sum(axis=1)==1)
        name=ob.get('source_name','')
        if name.startswith(LOTS):
            # Restrict rounding to the street front. Skip the thin tile faces
            # and hidden rear partitions, which otherwise dominate the mesh.
            (x,y,a),_,_,_,_=profile(name)
            mid=(points[e[:,1]]+points[e[:,0]])*.5+ob.location[:]
            depth=-(mid[:,0]-x)*sin(a)+(mid[:,1]-y)*cos(a)
            keep&=(depth<2.75)&(mid[:,2]>.185)&(dif.max(axis=1)>.55)
        elif name.startswith(SHEDS):
            keep&=dif.max(axis=1)>1.2
        attr=me.attributes.new('bevel_weight_edge','FLOAT','EDGE')
        attr.data.foreach_set('value',keep.astype('f'))
        m=ob.modifiers.new('Trim roundover','BEVEL')
        m.limit_method='WEIGHT'
        m.width=.0038
        m.segments=1
        m.use_clamp_overlap=False
    me.update()

def apply(scene):
    mats={}
    rng=Random(8123)
    for ob in list(scene.objects):
        name=ob.get('source_name','')
        if not name.startswith(TARGET):continue
        near=name.startswith(CIVIC) or (name.startswith(SHEDS) and -51<ob.location.x<85)
        near|=name.startswith(LOTS) and ob.location.x<42
        resurface(ob,mats,rng,near)
    detail_collection=bpy.data.collections.new('街屋・窓と雨樋 / architectural fittings')
    scene.collection.children.link(detail_collection)
    gardens(scene,detail_collection)
    for ob in list(scene.objects):
        n=ob.get('source_name','')
        if not n.startswith(TARGET):continue
        d=Details(rng)
        if n.startswith(LOTS):
            place=shop(d,n)
        elif n.startswith(CIVIC):
            place=civic(d,n==CIVIC[1])
        elif n.startswith(SHEDS):
            place=shed(d,int(n.split()[-1]))
        elif n.startswith('市街・遠景'):
            place=town(d,ob)
        else:continue
        d.place(detail_collection,place,mats,n)

class Details:
    def __init__(self,r):
        self.v,self.f,self.c,self.m=[],[],[],[]
        self.r=r
    def face(self,pts,clr,k=3):
        start=len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(start,len(self.v))))
        self.c.append((*bytes.fromhex(clr),255))
        self.m.append(k)

    def box(self,x,y,z,w,b,h,clr,k=3):
        for axis in range(3):
            p=(x,y,z)
            half=(w*.5,b*.5,h*.5)
            for s in (-1,1):
                def corner(i,j):
                    pt=list(p)
                    for jx,dirn in enumerate((s,i*s,j)):
                        a=(axis+jx)%3
                        pt[a]+=half[a]*dirn
                    return tuple(pt)
                self.face([corner(-1,-1),corner(1,-1),corner(1,1),corner(-1,1)],clr,k)

    def rod(self,a,b,rad,c,k=6,n=7,top=None):
        a,b=Vector(a),Vector(b)
        axis=(b-a).normalized()
        u=axis.orthogonal().normalized()
        v=axis.cross(u)
        ring=[u*cos(j*2*pi/n)+v*sin(j*2*pi/n) for j in range(n)]
        aa=[a+rad*p for p in ring]
        bb=[b+(top or rad)*p for p in ring]
        for j in range(n):self.face([aa[j-1],aa[j],bb[j],bb[j-1]],c,k)
        self.face(aa[::-1],c,k)
        self.face(bb,c,k)

    def place(self,collection,placement,mats,name):
        if not self.f:return
        me=bpy.data.meshes.new('附屬・'+name)
        me.from_pydata(self.v,[],self.f)
        me.update()
        keys,indices=np.unique(self.m,return_inverse=True)
        for k in keys:me.materials.append(mats[k])
        me.polygons.foreach_set('material_index',indices.astype('i').ravel())
        counts=np.fromiter(map(len,self.f),int)
        rgba=np.repeat(np.asarray(self.c,'f')/255,counts,axis=0)
        tint=me.color_attributes.new(name='Tint',type='BYTE_COLOR',domain='CORNER')
        tint.data.foreach_set('color_srgb',rgba.ravel())
        normals=np.empty((len(self.f),3),'f')
        me.polygons.foreach_get('normal',normals.ravel())
        axes=np.repeat(np.argmax(np.abs(normals),axis=1),counts)
        pts=np.asarray(self.v,'f')
        uv=np.column_stack((np.where(axes==0,pts[:,1],pts[:,0]),np.where(axes==2,pts[:,1],pts[:,2])))
        me.uv_layers.new(name='Joinery').uv.foreach_set('vector',(uv*.81).ravel())
        me.update()
        ob=bpy.data.objects.new(me.name,me)
        collection.objects.link(ob)
        x,y,angle=placement
        ob.location=(x,y,0)
        ob.rotation_euler.z=angle

def profile(n):
    # Repeat the lot parameters used in src/shops.py.
    yam=n.startswith(LOTS[1])
    i=int(n.split()[-1])
    if yam:
        seed=[6,11,5,8,0,1,15,24,9,13,28,29][i]
        place=(-72.5,-25.5+5.7*i,pi/2)
        w=5.7
    else:
        seed=i
        start=next(j for j in (83,70,49,34,18,5) if i>=j)
        w=5.5 if start in (5,49) else 6
        x={5:8,49:8,18:-52,34:-52,70:70,83:70}[start]+(i-start+.5)*w
        south=start in (34,49,83)
        place=(x,-6.9 if south else 6.9,pi if south else 0)
    r=Random(137*seed+1931 if yam else seed*421+151)
    kind=r.choice((0,0,1,1,1,2,3,4) if yam else (0,0,1,2,2,3,3,4))
    if yam and 2<=i<=7:kind=5
    r.choice(range(7))
    r.choice(range(7))
    exposed=kind in (0,1) or (kind==4 and r.random()<.55)
    r.choice(range(6 if exposed else 7))
    f=r.choice((3.57,3.65,3.75,3.81))
    z=f+r.choice((3.02,3.19,3.23,3.392))
    if kind==3:z-=.296
    if kind==5:f,z=3.739,7.217
    else:z+=Random(193100+seed).uniform(-.33,.41)
    return place,w,kind,f,z

def curtain(d,x,y,z,w,h,cloth):
    # Two folded muslin leaves gathered below the sash. The folds are just
    # behind the wooden bars, making them visible through individual panes.
    spread=d.r.uniform(.21,.44)
    for side in (-1,1):
        last=None
        for j in range(11):
            t=j/10
            col=cloth if j%2 else '6b6252'
            pts=[]
            for u,v in ((0,spread*.66),(.27,.14),(.64,spread*.70),(1,spread)):
                pts.append((x+side*w*(.505-v*t),y-.0018*(j%2),z+h*(u-.5)))
            if last:
                for a in range(3):
                    f=[last[a],pts[a],pts[a+1],last[a+1]]
                    d.face(f if side<0 else f[::-1],col,5)
            last=pts

def planter(d,x,y,s,lot):
    """A turned rim, a recessed soil line and individual folded blades."""
    r=d.r
    z=.13
    # Give different shopkeepers a tall, a trailing or a broad-leaved
    # plant. Keep the same samples for later shutters and rain pipes.
    style=(lot*3+(1 if x<0 else 0))%7
    local=Random(5879*lot+round(100*s))
    if style==6:
        # Leave a few bays free. Consume the same botanical samples.
        for i in range(23):
            for _ in range(5):r.random()
            r.choice(range(6))
        return
    twirl=local.uniform(-pi,pi)
    count=(13,21,10,17,23,15)[style]
    width_scale=(1.17,.76,1.32,1.11,.89,1.08)[style]
    rise=(1.21,.71,.84,1.02,.93,1.14)[style]
    out_scale=(.62,1.14,.76,.9,.88,.72)[style]
    base=(.86,.98,1.08,.91,.95,.84)[style]
    s*=base
    x+=.044*sin(twirl)
    y+=.057*cos(twirl)
    def tint(c,amount):
        return bytes(min(255,round(v*amount)) for v in bytes.fromhex(c)).hex()
    profile=[(.000,.097,'764128'),(.009,.104,'86492f'),(.029,.108,'904f35'),
             (.219,.147,'945235'),(.246,.151,'81482c'),(.247,.158,'7d432c'),
             (.252,.164,'a05b3c'),(.267,.165,'a45e3d'),(.296,.165,'a96340'),
             (.304,.164,'a76241'),(.309,.159,'b26b49'),(.308,.153,'a96240'),
             (.303,.147,'8b462e'),(.291,.146,'6c3825'),(.271,.144,'613421')]
    def ring(h,rad):
        return [(x+s*(1.06-.026*style)*(rad+.00062*sin(7*t+y))*cos(t),
                 y+s*(1.06-.026*style)*(rad+.00062*sin(7*t+y))*sin(t),
                 z+s*(h*(1.19-.064*style)+min(1.,h*7)*.00091*sin(4*t+x))) for t in np.arange(52)*(2*pi/52)]
    prev=ring(*profile[0][:2])
    for h,rad,c in profile[1:]:
        cur=ring(h,rad)
        for j in range(len(cur)):
            age=.84+.056*(style%5)+.031*sin(j*.56+3*x)+.027*cos(j*1.92+4*h+y)
            d.face([prev[j-1],prev[j],cur[j],cur[j-1]],tint(c,age),5)
        prev=cur
    d.face(prev,'38291a',5)
    for i in range(23):
        th=r.uniform(-.25,.25)+i*2.4
        out=r.uniform(.11,.34)
        height=r.uniform(.26,.44)-out*.26
        slope=r.uniform(.18,.38)
        width=r.uniform(.022,.044)
        c=r.choice(('5b672a','45552c','4e622a','44502a','646b38','6b7428'))
        if i>=count:continue
        th+=twirl
        psi=th+x*1.833+y
        out*=out_scale*(.86+.22*cos(psi*.7))
        height*=rise
        width*=width_scale
        c=tint(c,.79+.05*style+.12*local.random())
        def pt(t,k):
            radius=.023+.012*sin(psi)+out*(t**1.44)+.007*t*t*sin(5.1*t+psi)
            a=th+.21*t*sin(psi*.65)
            spread=width*(.022+sin(t*pi)**.87)*(1.+.074*sin(15*t+psi)*k)
            u=spread*k
            ridge=spread*(.28*(1.-abs(k))+.47*k*sin(psi+2.78*t)+.047*cos(psi+23*t))
            band=(.267*(1.19-.064*style)+height*t+slope*t*(1.-t)
                  -radius*t**3*(.52+.17*cos(psi+.13*lot))+ridge)
            return (x+s*(radius*cos(a)-u*sin(a)),y+s*(radius*sin(a)+u*cos(a)),z+s*band)
        blade=(-1.,-.09,.09,1.)
        prev=[pt(0,k) for k in blade]
        for j in range(1,16):
            cur=[pt(j/15,k) for k in blade]
            for k in range(3):
                value=(1.21 if k==1 else (.945 if k==0 else 1.03))*(.77+.32*j/15+.056*sin(.67*j+psi))
                shade=tint('927846' if j==15 and i%4==2 else c,value)
                d.face([prev[k],cur[k],cur[k+1],prev[k+1]],shade,5)
            prev=cur

def drain(d,x,y,z,height,offset):
    c=d.r.choice(('75695a','625b4e','60594b','6e655e'))
    d.rod((x,y,z),(x,y,height-.28),.052,c,6,22)
    d.rod((x,y,height-.3),(x,y-offset,height),.051,c,6,10)
    from outlet import elbow
    elbow(x,y,z+.02,-.16,-.14,.05,c,lambda face,shade:d.face(face,shade,6))
    for j in range(int((height-z)/1.5)+1):
        h=z+j*1.46+.08
        if h>=height-.3:continue
        d.rod((x,y,h),(x,y,h+.047),.061,'4e473c',6,10)
        d.box(x,y+.078,h+.024,.044,.138,.029,'423b33',6)

def shop(d,name):
    place,w,kind,f,z=profile(name)
    r=d.r
    # Sashes, silk shades and reed rolls above the shop signs.
    cloth=r.choice(('918776','988b71','a19376','837d70','7c725c'))
    n=4 if kind==3 else 2 if kind in (2,4) else 3
    bay=(w-.37)/n
    ww=bay*(.9 if kind==3 else .714)-.07
    wh=(z-f)*(.61 if kind in (3,4) else .533)-.095
    cz=f+(z-f)*(.485 if kind==1 else .52)
    y=.84 if kind==4 else .14
    if kind==5:
        bay=w*.244
        ww=bay*.827-.118
        wh=z-f-.927
        cz=(z+f-.165)/2
        y=-.244
    for i in range(n):
        x=(i-(n-1)/2)*bay
        if r.random()<(.77 if kind==5 else .52):
            curtain(d,x,y+.021,cz,ww,wh,cloth)
        if kind==5 and r.random()<.45:
            top=cz+wh/2+.045
            h=r.uniform(.39,1.32)
            d.box(x,-.296,top-h/2,ww+.05,.015,h,'a3885c')
            for j in range(int(h/.037)):
                d.box(x,-.308,top-.037*j,ww+.064,.009,.009,'735631')
            for a in (-1,1):
                d.box(x+ww*a*.336,-.316,top-h/2,.014,.014,h,'594632')
            d.rod((x-ww*.55,-.316,top-h),(x+ww*.55,-.316,top-h),.031,'865f3f',3)
    if kind==5:
        drain(d,-w/2+.128,-.38,.255,z+.095,.014)
    # Support the cornice with copper flashing and a timber drip board.
    if kind!=3:
        d.box(0,-.255 if kind!=5 else -.171,z+.064,w-.012,.153,.031,'6b6359',6)
    else:
        d.rod((-w/2,-.724,z-.07),(w/2,-.724,z-.07),.059,'5b5445')
    if r.random()<.58:
        # Pots rest against a pier inside the colonnade, clear of the walkway.
        planter(d,r.choice((-1,1))*(w*.5-.48),.223,r.uniform(.77,1.29),int(name.split()[-1]))
    # Service entrance facing the quays. Add paired planked shutters, a
    # projecting timber-supported canopied loading platform, and drain.
    wood=r.choice(('624637','755340','543b2f','654e38','453931'))
    roof=r.choice(('565b56','766c5b','524a42','5e605c'))
    door=r.choice((-1,1))*w*.193
    d.box(door,11.216,1.22,2.18,.132,2.44,'302822')
    for j in range(12):
        d.box(door+(j-5.5)*.166,11.295,1.209,.161,.043,2.351,wood)
    for j in (0,1,2):
        d.box(door+(j-1)*1.027,11.318,1.213,.075,.089,2.429,'472f1f')
    for j in (.34,1.03,2.14):
        d.box(door,11.326,j,1.98,.05,.082,'493625')
    d.box(-door,11.218,1.702,1.329,.15,1.404,wood)
    d.box(-door,11.304,1.698,1.232,.036,1.289,'33322c',7)
    for j in range(-2,3):
        d.box(-door+j*.229,11.343,1.698,.033,.056,1.314,wood)
    d.box(-door,11.32,.973,1.493,.336,.091,'896c55')
    length=r.uniform(.89,1.68)
    lot=int(name.split()[-1])
    if name.startswith('堀江町') and (34<=lot<=41 or 49<=lot<=57 or 83<=lot<=89):
        # Rear wings now begin behind the narrower awning.
        length=.68
    d.face([(-.478*w,11.12,3.105),(.478*w,11.12,3.105),(.478*w,11.12+length,2.756),(-.478*w,11.12+length,2.756)],roof,6)
    d.box(0,11.12+length,2.715,w*.959,.095,.105,wood)
    for x in (-.43*w,0,.43*w):
        d.rod((x,11.144,2.114),(x,11.12+length,2.696),.071,wood,3,4)
    if kind==5:
        for side in (-1,1):
            t=side*w*.242
            h=f+1.527
            d.box(t,11.268,h+.22,1.201,.062,.053,wood)
            for dz in (-.887,.887):
                d.box(t,11.212,h+dz,1.38,.218,.107,wood)
            for k in (-.561,.561):
                d.box(t+k,11.228,h,.072,.079,1.751,wood)
    if r.random()<.65:
        drain(d,-w*.472,11.302,.197,z-.034,-.078)
    # Bay ends facing an open cross street have shutters on the flank.
    if name.startswith(LOTS[1]):
        edge={0:-1,11:1}.get(lot)
    else:
        edge={18:-1,25:1,5:-1,13:1,34:1,41:-1,49:1,57:-1,70:-1,76:1,83:1,89:-1}.get(lot)
    if edge:
        x=(w*.5)*edge
        for a in (1.27,4.36,8.55):
            for h in ((f+1.54,) if a<2 else (f+1.54,1.682)):
                d.box(x,a,h,.14,1.274,1.605,wood)
                d.box(x+edge*.083,a,h,.06,1.183,1.489,'34403f',7)
                for j in (-1,0,1):
                    d.box(x+edge*.127,a+j*.374,h,.068,.047,1.524,wood)
                    d.box(x+edge*.121,a,h+j*.505,.055,1.211,.053,wood)
                d.box(x+edge*.177,a,h-.841,.424,1.537,.119,'af9d83',5)
                d.box(x+edge*.177,a,h+.889,.518,1.581,.113,roof,6)
    return place

def civic(d,hall):
    x0,x1,y,z=(3.308,12.64,1.554,8.617) if hall else (2.686,15.226,.56,4.176)
    for s in (-1,1):
        d.rod((x0*s,y,z-.06),(x1*s,y,z-.06),.065,'625748',6,10)
        for j in range(1,round(x1-x0)):
            x=(x0+j)*s
            d.rod((x,y-.01,z-.093),(x,y+.689,z-.089),.021,'533c2f')
        for a in ((4.334,11.488) if hall else (3.53,14.33)):
            drain(d,s*a,y+.358,.364,z-.08,.352)
        # Block joints in the low plinth, with rubble-stone cap coping.
        a=3.86 if hall else 2.49
        yface=-4.35 if hall else -4.412
        h=.439 if hall else .353
        while a<19.91:
            b=min(19.94,a+d.r.uniform(.82,1.41))
            d.box((a+b)*s*.5,yface,h*.5,b-a-.012,.018,h-.014,
                  d.r.choice(('978c78','968a77','988b7b','998e7d','908570')),5)
            a=b
    return (-78,70,pi/2) if hall else (-139,8,0)

def shed(d,i):
    # Standing seams on zinc roofs and canopies, water gutters and metal straps.
    r=d.r
    tone=r.choice(('66635b','6a6256','585956','7a705d','5c5950'))
    from shed_sizes import OPEN_SIZE,SHED_SCALE
    place=([-190,-158,-125,-93,-45,-15,18,49,80,173,204][i],-52.2,0)
    if i in OPEN_SIZE:
        # Open shelters have a lower eave, exposed gutters and no loading canopy.
        width,depth,eave=OPEN_SIZE[i]
        for face in (-1,1):
            y=1.42+depth*.5+face*(depth*.5+.60)
            d.rod((-width*.5-.21,y,eave-.206),(width*.5+.21,y,eave-.206),.071,tone,6,12)
            for side in (-1,1):
                x=side*(width*.5-.087)
                d.rod((x,y,eave-.21),(x,y-.5*face,eave-.56),.056,tone,6,10)
                d.rod((x,y-.5*face,eave-.56),(x,y-.5*face,.18),.056,tone,6,10)
        return place
    for j in range(-18,19):
        x=j*.687
        d.box(x,-1.046,4.255,.024,1.842,.036,tone,6)
    d.rod((-12.853,-2.118,4.12),(12.853,-2.118,4.12),.068,'615e54',6,14)
    # Tie back to a pair of narrow piers flanking each upper hatch.
    # Each foot bears on a canopy beam, clear of the loading doors.
    for j in (-1.5,-.5,.5,1.5):
        for side in (-1,1):
            x=j*6.425+side*2.39
            d.box(x,-2.011,4.05,.074,.329,.027,'494539',6)
            d.box(x,-1.845,4.248,.154,.178,.041,tone,6)
            d.box(x,-.036,4.755,.147,.236,.22,tone,6)
            for y,z in ((-1.845,4.32),(-.171,4.755)):
                for sign in (-1,1):
                    d.box(x+sign*.037,y+.023,z-.021,.026,.104,.111,'625742',6)
                d.rod((x-.061,y,z),(x+.061,y,z),.022,'564c40',6,8)
            d.rod((x,-1.845,4.32),(x,-.171,4.755),.018,'4e5049',6,9)
    # The canopy gutter returns to the main downpipe. Form the bend as a
    # sweep with shared rings so the sockets bear on a continuous tube.
    def outlet(sign):
        def p(x,y,z):return Vector((sign*x,y,z))
        def elbow(a,b,c,e,n):
            for j in range(1,n+1):
                t=j/n
                u=1.-t
                path.append(a*u**3+3*b*(u*u*t)+3*c*(u*t*t)+e*t**3)
        a=p(12.746,-2.118,3.996)
        b=p(12.932,-1.844,3.809)
        path=[p(12.746,-2.118,4.118),a]
        elbow(a,p(12.746,-2.118,3.776),p(12.932,-2.036,3.822),b,14)
        c=p(12.932,-.504,3.72)
        e=p(12.932,-.249,3.613)
        path.append(c)
        elbow(c,p(12.932,-.369,3.711),p(12.932,-.313,3.653),e,7)
        u=Vector((1.,0.,0.))
        prior=None
        for j,centre in enumerate(path):
            back=centre-path[j-1] if j else path[1]-centre
            ahead=path[j+1]-centre if j+1<len(path) else back
            tangent=(back.normalized()+ahead.normalized()).normalized()
            v=tangent.cross(u).normalized()
            u=v.cross(tangent)
            ring=[centre+.05*(cos(k*pi/9)*u+sin(k*pi/9)*v) for k in range(18)]
            if j:
                for k in range(18):
                    d.face((prior[k-1],prior[k],ring[k],ring[k-1]),'615b50',6)
            else:d.face(ring[::-1],'554e43',6)
            prior=ring
        d.face(prior,'554e43',6)
        # Cast spigot at the gutter and two swaged sockets on the long run.
        d.rod(path[0],a,.077,tone,6,18,.056)
        d.rod(a+.014*Vector((0,0,1)),a,.063,'524c42',6,18)
        axis=(c-b).normalized()
        for base,way in ((b,axis),(c,-axis)):
            d.rod(base,base+.057*way,.052,tone,6,18,.063)
            d.rod(base+.055*way,base+.069*way,.066,'524e44',6,18)
        d.rod(p(12.932,-.249,3.531),p(12.932,-.249,3.724),.092,tone,6,18,.084)
    for sign in (-1,1):outlet(sign)
    for s in (-1,1):
        for j in (-2,-1,0,1,2):
            d.box(j*6.425,7+s*7.115,4.51,.424,.254,.152,'a69a82',5)
    d.v=(np.asarray(d.v)*SHED_SCALE[i]).tolist()
    return place

def town(d,ob):
    # Existing unrotated houses each have a rectangle on the ground. Detect
    # the two front corners and keep the integral building dimensions.
    if ob.location.y>119 or abs(ob.location.x)>212:return (0,0,0)
    pts=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',pts.ravel())
    pts+=ob.location[:]
    base=pts[pts[:,2]<-.01]
    xx=sorted(set(base[:,0]))
    assert len(xx)%2==0, 'Unpaired foundation limits'
    for x,right in zip(xx[::2],xx[1::2]):
        w=right-x
        y=min(base[base[:,0]==x,1])
        h=pts[(pts[:,0]==x)&(pts[:,1]==y),2].max()
        mid=x+w*.5
        wood=d.r.choice(('644b3e','564534','504334','604c40'))
        d.box(mid,y-.137,h-.069,w+.155,.086,.146,wood)
        d.box(mid,y-.039,.31,w+.037,.107,.622,'796754',5)
        if h>5:d.box(mid,y-.072,3.043,w+.134,.186,.159,wood)
        lot=Random(round(float(x)*413)+round(float(y)*106))
        count=max(2,min(6,round(w/lot.uniform(1.58,2.55))))
        shutter=lot.choice(('6c4d36','554536','53443c','715649','585346','635545'))
        sill=lot.uniform(4.29,min(4.95,float(h)-1.))
        upper=lot.uniform(1.23,1.74)
        if lot.random()<.51:
            drain(d,x+.1,y-.212,.31,h-.11,-.19)
        pitch=(w-.38)/count
        sash=min(pitch-.159,lot.uniform(1.14,1.69))
        door=d.r.randrange(count)
        for j in range(count):
            cx=mid+(j-(count-1)/2)*pitch
            ll=1.303 if j==door else 1.49
            glass=lot.choice(('353532','393632','333834','46493c','484944','282822'))
            d.box(cx,y-.082,ll,sash,.111,2.512 if j==door else 1.595,glass,7)
            d.box(cx,y-.155,2.577,sash+.115,.271,.098,wood)
            d.box(cx,y-.161,ll,.057,.056,2.40 if j==door else 1.618,wood)
            if j!=door:
                d.box(cx,y-.138,.683,sash+.078,.236,.094,wood)
            if h>5:
                d.box(cx,y-.083,sill,sash,.102,upper,glass,7)
                d.box(cx,y-.124,sill-upper*.5-.013,sash+.137,.273,.115,wood)
                d.box(cx,y-.152,sill,.057,.087,upper+.036,wood)
                d.box(cx,y-.139,sill+upper*.116,sash,.082,.054,wood)
                if lot.random()<.44:
                    drop=lot.uniform(.19,.96)*upper
                    for k in range(6):
                        d.box(cx,y-.22,sill+upper*.5-drop*(k+.5)/6,
                              sash+.014,.037,drop/6-.009,shutter)
                    d.box(cx,y-.24,sill+upper*.5-drop,sash+.08,.067,.043,wood)
        if -130<x<-95 or -65<x<-47:
            xp=x+w
            end=max(base[base[:,0]==x,1])
            for side in (.23,.5,.77):
                cy=y+(end-y)*side
                for level in ([1.53,4.25] if h>5 else [1.53]):
                    d.box(xp+.043,cy,level,.153,1.271,1.511,wood)
                    d.box(xp+.117,cy,level,.061,1.16,1.361,'333735',7)
                    d.box(xp+.151,cy,level,.048,1.212,.066,wood)
                    d.box(xp+.151,cy,level,.048,.064,1.349,wood)
                    d.box(xp+.084,cy,level-.773,.291,1.621,.121,wood)
            d.box(xp+.042,(y+end)*.5,.345,.13,end-y,.701,'746a5b',5)
    return (0,0,0)

def gardens(scene,coll):
    # Shade trees, planted clear of house shells, culverts and street centres.
    # Establish local root centres as the imported pivot is the crown centroid.
    r=Random(422)
    sources=[o for o in scene.objects if o.get('source_name')=='行道樹']
    if not sources:return
    r.shuffle(sources)
    models=[]
    for src in sources[:6]:
        pts=np.empty((len(src.data.vertices),3),'f')
        src.data.vertices.foreach_get('co',pts.ravel())
        # The planting plane of every donor is world z=0. A continuous
        # bole extends below it, so its lowest vertex no longer represents
        # the plane where tapering lateral roots meet the ground.
        ground=-src.location.z
        lower=pts[(pts[:,2]>ground)&(pts[:,2]<ground+.19)]
        assert len(lower)>3,src.name
        root=lower.mean(axis=0)
        root[2]=ground
        models.append((src.data,Vector(root),float(pts[:,2].max()-ground)))
    points=[(-87,52,8),(-83,55,5.6),(-95,51,9),(-91,54,6.1),
            # The state hall plate shows broadleaf crowns between the palms.
            # Reuse two rear trees in the forecourt, clear of the arch and gate.
            (-97,67,10),(-75.39,60.79,7.7),(-98,80,9),(-75.22,74.95,6.8),(-88,89,8.8),
            (-80,87,7),(-83,84.8,4.7),(-86,94,7.4),(-77,95,5.6),(-80,102,8),
            # A taller crown at left and one behind the right wall.
            (-158,16,9),(-143.5,5.39,8.2),(-134.33,5.37,5.8),(-121,9,7.4),
            (-96,90,4.2),(-51,73,5),(-49,88,5),(-56,104,8),
            (-38,19.8,3.1),(-31,19.8,2.9),(-19,19.7,3.1),(22,19.6,2.9),
            (42,19.6,2.9),(76,25,6),(83,24,7),(96,22,7),
            (-86,-18,6),(-89,-9,7.4),(-86,6,8.3),(-88,17,6.2)]
    for x,y,h in points:
        me,origin,height=r.choice(models)
        ob=bpy.data.objects.new('後院・榕樹',me)
        coll.objects.link(ob)
        ob.rotation_euler.z=r.random()*2*pi
        ob.scale=(h/height,)*3
        ob.location=Vector((x,y,-.025))-ob.rotation_euler.to_matrix()@origin*(h/height)
        ob['planting_plane']=float(origin.z)
