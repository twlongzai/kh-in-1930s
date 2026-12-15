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

def planter(d,x,y,s):
    r=d.r
    z=.13
    def pot(bottom,top,rb,rt,c):
        d.rod((x,y,z+s*bottom),(x,y,z+s*top),s*rb,c,5,14,s*rt)
    pot(0,.305,.104,.155,'904f35')
    pot(.245,.306,.165,.164,'a6603f')
    pot(.306,.308,.146,.146,'31271d')
    for i in range(23):
        th=r.uniform(-.25,.25)+i*2.4
        out=r.uniform(.11,.34)
        height=r.uniform(.26,.44)-out*.26
        slope=r.uniform(.18,.38)
        width=r.uniform(.022,.044)
        c=r.choice(('5b672a','45552c','4e622a','44502a','646b38','6b7428'))
        def pt(t,k):
            radius=out*(t**1.44)
            u=width*k*(.04+sin(t*pi))
            return (x+s*(radius*cos(th)-u*sin(th)),y+s*(radius*sin(th)+u*cos(th)),
                    z+s*(.3+height*t+slope*t*(1.-t)-radius*t**3*.49))
        prev=[pt(0,k) for k in (-1,1)]
        for j in range(1,6):
            cur=[pt(j/5,k) for k in (-1,1)]
            d.face([prev[0],cur[0],cur[1],prev[1]],c,5)
            prev=cur

def drain(d,x,y,z,height,offset):
    c=d.r.choice(('75695a','625b4e','60594b','6e655e'))
    d.rod((x,y,z),(x,y,height-.28),.052,c,6,10)
    d.rod((x,y,height-.3),(x,y-offset,height),.051,c,6,10)
    d.rod((x,y,z+.02),(x,y-.16,z-.12),.05,c)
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
        planter(d,r.choice((-1,1))*(w*.5-.48),.223,r.uniform(.77,1.29))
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
    d.face([(-.478*w,11.12,3.105),(.478*w,11.12,3.105),(.478*w,11.12+length,2.756),(-.478*w,11.12+length,2.756)],roof,6)
    d.box(0,11.12+length,2.715,w*.959,.095,.105,wood)
    for x in (-.43*w,0,.43*w):
        d.rod((x,11.144,2.114),(x,11.12+length,2.696),.071,wood,3,4)
    for j in (-1,1):
        t=j*w*.24
        h=f+(z-f)*.54
        d.box(t,11.268,h,1.27,.066,.056,wood)
        for dz in (-.749,.749):d.box(t,11.236,h+dz,1.55,.22,.088,wood)
    if r.random()<.65:
        drain(d,-w*.472,11.302,.197,z-.034,-.078)
    # Bay ends facing an open cross street have shutters on the flank.
    lot=int(name.split()[-1])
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
    for j in range(-18,19):
        x=j*.687
        d.box(x,7,8.183,.028,13.443,.051,tone,6)
        d.box(x,-1.046,4.255,.024,1.842,.036,tone,6)
    for j in range(-2,3):
        d.box(0,7+j*2.74,8.172,25.468,.031,.023,'5d594e',6)
    d.rod((-12.821,-2.118,4.12),(12.821,-2.118,4.12),.068,'615e54')
    for j in range(-8,9):
        x=j*1.544
        d.box(x,-2.011,4.05,.05,.329,.027,'494539',6)
        d.rod((x,-2.118,4.094),(x,-.084,4.721),.023,'4e5049')
    for s in (-1,1):
        for j in (-2,-1,0,1,2):
            d.box(j*6.425,7+s*7.115,4.51,.424,.254,.152,'a69a82',5)
    return ([-190,-158,-125,-93,-45,-15,18,49,80,173,204][i],-52.2,0)

def town(d,ob):
    # Existing unrotated houses each have a rectangle on the ground. Detect
    # the two front corners and keep the integral building dimensions.
    if ob.location.y>119 or abs(ob.location.x)>212:return (0,0,0)
    pts=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',pts.ravel())
    pts+=ob.location[:]
    base=pts[pts[:,2]<-.01]
    for x in sorted(set(base[:,0]))[::2]:
        xx=sorted(set(base[:,0]))
        w=xx[xx.index(x)+1]-x
        y=min(base[base[:,0]==x,1])
        h=pts[(pts[:,0]==x)&(pts[:,1]==y),2].max()
        mid=x+w*.5
        wood=d.r.choice(('644b3e','564534','504334','604c40'))
        d.box(mid,y-.395,h-.069,w+.52,.111,.146,wood)
        d.box(mid,y-.039,.31,w+.037,.107,.622,'796754',5)
        if h>4:d.box(mid,y-.072,3.043,w+.134,.186,.159,wood)
        for j in (-1,0,1):
            cx=mid+j*w*.29
            d.box(cx,y-.097,1.346 if j else 1.279,1.156,.12,1.592 if j else 2.493,'353532',7)
            d.box(cx,y-.143,2.493,1.523,.33,.102,wood)
            d.box(cx,y-.168,1.452,.073,.054,1.845,wood)
            if h>4:
                d.box(cx,y-.124,3.545,1.308,.296,.116,wood)
                d.box(cx,y-.102,4.24,.071,.103,1.41,wood)
        if -130<x<-95 or -65<x<-47:
            xp=x+w
            end=max(base[base[:,0]==x,1])
            for side in (.23,.5,.77):
                cy=y+(end-y)*side
                for level in ([1.53,4.25] if h>4 else [1.53]):
                    d.box(xp+.043,cy,level,.153,1.271,1.511,wood)
                    d.box(xp+.117,cy,level,.061,1.16,1.361,'333735',7)
                    d.box(xp+.151,cy,level,.048,1.212,.066,wood)
                    d.box(xp+.151,cy,level,.048,.064,1.349,wood)
                    d.box(xp+.091,cy,level-.773,.416,1.621,.121,wood)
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
        lower=pts[pts[:,2]<pts[:,2].min()+.31]
        root=lower.mean(axis=0)
        root[2]=pts[:,2].min()+.03
        models.append((src.data,Vector(root),float(np.ptp(pts[:,2]))))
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
        ob.location=Vector((x,y,-.04))-ob.rotation_euler.to_matrix()@origin*(h/height)
