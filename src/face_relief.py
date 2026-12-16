"""Bind the portrait reference to the existing articulated HM08 facial mesh.

Positions in this module are measured from the chin in the head's rest frame.
Changing the camera, pose or skin shader does not recompute the correspondence.
"""
import numpy as np


def soft(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)


def bell(x,centre,width):
    return np.exp(-((x-centre)/width)**2)


# (half-face arc coordinate, height) in mm -> (column,row) on the 1122 x 1402
# portrait, top left origin. The unobstructed cheek is used on both sides.
# Apertures are feathered out separately, not stamped onto moving eyes.
LANDMARKS=np.array([
    [0,152,490,244],[22,152,529,242],[49,152,573,240],[75,152,620,235],
    [0,125,500,276],[10,123,514,280],[26,127,539,275],[43,126,562,273],
    [53,123,581,275],[72,124,614,272],[93,125,648,260],
    [0,104,508,299],[16,104,534,298],[30,104,550,299],[45,104,572,295],
    [58,103,593,296],[78,103,626,299],[96,103,659,284],
    [0,85,511,324],[13,85,528,322],[35,87,561,319],[52,88,587,317],
    [76,85,628,320],[98,86,665,306],
    [0,64,509,354],[8,63,523,354],[18,62,545,354],[26,63,556,351],
    [40,65,579,348],[68,66,623,343],[100,61,674,330],
    [0,52,518,369],[12,54,537,363],[20,54,548,361],[31,52,569,365],
    [0,43,524,382],[9,43,540,379],[19,42,555,380],[34,42,578,378],
    [55,44,610,373],[86,46,657,361],
    [0,33,536,390],[9,34,546,388],[19,32,561,391],[27,30,572,394],
    [0,27,540,396],[9,28,552,394],[17,28,562,393],[24,28,570,393],
    [35,28,589,395],[62,28,630,388],[83,29,655,377],
    [0,19,546,407],[13,19,562,404],[24,18,579,404],[42,18,609,404],
    [0,7,555,424],[20,7,582,421],[48,6,618,411],
    [0,-9,570,444],[25,-8,605,438],[64,-5,644,415],
],float)


def portrait_uv(points,east):
    """Smooth landmark registration in the half-face's unrolled surface.

    Blend a cylindrical unwrap with the frontal distance to avoid a fold
    under the nasal wing. Thin-plate spline constraints are solved once
    for both pixel coordinates, with a weak regularizer in normalized space.
    """
    x,y,z=points.T*1000.
    a=np.abs(x)
    arc=.55*a+.45*90.*np.arctan2(a,-y)
    source=LANDMARKS[:,:2]/100.
    grid=np.column_stack((np.minimum(arc,107.),np.clip(z,-11.,157.)))/100.

    def kernel(pts):
        r2=np.sum((pts[:,None,:]-source[None,:,:])**2,axis=2)
        return r2*np.log(np.maximum(1.e-13,r2))
    n=len(source)
    plane=np.column_stack((np.ones(n),source))
    lhs=np.block([[kernel(source)+np.eye(n)*.0005,plane],[plane.T,np.zeros((3,3))]])
    rhs=np.vstack((LANDMARKS[:,2:],np.zeros((3,2))))
    weights=np.linalg.solve(lhs,rhs)
    uv=kernel(grid)@weights[:n]+grid@weights[-2:]+weights[n]
    u,v=uv.T
    # The reverse cheek has a slightly different distribution of skin
    # features. Do not mirror the dark mole or lay it on the other actor.
    reverse=(x<0) | (not east)
    u+=reverse*3.9*bell(arc,59,20)*bell(z,64,27)
    mask=soft((z+.5)/15)*soft((91.-arc)/25)*soft((-y-25.)/33.)
    mask*=soft((v-248.)/13.)*soft((432.-v)/14.)*soft((632.-u)/24.)
    mask*=soft((u-496.)/13.)
    eyes=((u-551.)/22.)**2+((v-299.+.084*(u-551.))/7.6)**2
    mask*=soft((eyes-.77)/1.02)
    mask*=1.-.91*bell(u,535.,11.)*bell(v,362.,5.4)
    mask*=1.-.88*bell(u,524.,20.)*bell(v,351.,9.)
    # Recover the moving corners from the actor's atlas. Retain the
    # philtrum but suppress the photographic cast shadow in each smile line.
    mask*=1.-.83*bell(u,571.,17.)*bell(v,392.,12.)
    mask*=1.-.73*bell(u,608.,10.)*bell(v,288.,12.)
    mask*=1.-.56*bell(u,536.,14.)*bell(v,271.,12.)
    mask*=1.-.57*bell(u,549.,15.)*bell(v,393.8,2.5)
    mask*=1.-.96*reverse*bell(u,608.,7.)*bell(v,373.,7.)
    if not east:
        mask*=.81-.32*bell(z,30.,26.)-.16*bell(z,124.,13.)
    # The UVs of unused points stay inside the photograph too.
    uv[:,0]=np.clip(u,490.,670.)/1122.
    uv[:,1]=1.-np.clip(v,239.,444.)/1402.
    assert np.all(np.isfinite(uv)) and np.all((mask>=0.)&(mask<=1.))
    return uv,mask


def bind(mesh,local,skin_end,quay,east):
    field=mesh.attributes.new('HeadRest','FLOAT_VECTOR','POINT')
    field.data.foreach_set('vector',local.astype('f').ravel())
    if not quay:
        return
    uv,mask=portrait_uv(local[:skin_end],east)
    blend=mesh.attributes.new('PhotoMask','FLOAT','POINT')
    blend.data.foreach_set('value',np.pad(mask,(0,len(local)-skin_end)).astype('f'))
    vertices=np.empty(len(mesh.loops),dtype='i')
    mesh.loops.foreach_get('vertex_index',vertices)
    lookup=np.zeros((len(local),2),'f')
    lookup[:skin_end]=uv
    layer=mesh.uv_layers.new(name='PhotoFace',do_init=False)
    layer.data.foreach_set('uv',lookup[vertices].ravel())
    mesh.uv_layers.active_index=0
    mesh.uv_layers['Face atlas'].active_render=True
    assert mesh.uv_layers.active.name=='Face atlas'
    print('PhotoFace',mesh.name,'skin',skin_end,'weight > .25',int((mask>.25).sum()),flush=True)


def throat_fit(face,body,local,skin_end):
    """Round the moving junction behind the lower jaw.

    The shirt, clavicle and neck travel on the lifting action. The skull
    rotates independently. Compare the jaw with the posed neck in head
    space, easing the last few millimetres into its surface. Leave the
    chin, helix, scalp, lips and eyes entirely outside the modifier mask.
    """
    import bpy
    x,y,z=local.T
    radius=np.hypot(x,y-.019)
    influence=soft((z+.017)/.015)*soft((.061-z)/.020)*soft((y+.018)/.018)
    influence*=soft((.075-radius)/.018)*soft((radius-.014)/.011)
    influence*=soft((.060-y)/.009)
    # The eastern carrier turns away from his raised shoulder.  The
    # exposed mastoid keeps its own contour outside the throat.
    if face['actor']==201:
        influence*=1.-.86*soft((-x-.006)/.018)*soft((y+.007)/.016)
    influence[skin_end:]=0.
    field=face.data.attributes.new('Nape fit','FLOAT','POINT')
    field.data.foreach_set('value',influence.astype('f'))
    group=bpy.data.node_groups.new('承重時的頸部曲面','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    link=group.links.new
    def node(kind,label,x,y):
        n=group.nodes.new(kind)
        n.label=label
        n.location=x,y
        return n
    def math(op,a,b,x,y):
        n=node('ShaderNodeMath',op,x,y)
        n.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,float):
                n.inputs[i].default_value=v
            else:
                link(v,n.inputs[i])
        return n.outputs[0]
    def vec(op,a,b,x,y):
        n=node('ShaderNodeVectorMath',op,x,y)
        n.operation=op
        link(a,n.inputs[0])
        link(b,n.inputs['Scale' if op=='SCALE' else 1])
        return n.outputs['Value' if op=='DOT_PRODUCT' else 'Vector']
    start=node('NodeGroupInput','Head',-1460,700)
    target=node('GeometryNodeObjectInfo','Moving neck',-1440,240)
    target.inputs['Object'].default_value=body
    target.transform_space='RELATIVE'
    pos=node('GeometryNodeInputPosition','Head surface',-1410,470)
    normal=node('GeometryNodeInputNormal','Neck normal',-1430,-186)
    closest=node('GeometryNodeProximity','Contact point',-1130,364)
    ns=node('GeometryNodeSampleNearestSurface','Contact normal',-1120,-70)
    ns.data_type='FLOAT_VECTOR'
    link(target.outputs['Geometry'],closest.inputs['Geometry'])
    link(target.outputs['Geometry'],ns.inputs['Mesh'])
    link(normal.outputs['Normal'],ns.inputs['Value'])
    offset=vec('SUBTRACT',pos.outputs[0],closest.outputs['Position'],-840,449)
    signed=vec('DOT_PRODUCT',offset,ns.outputs['Value'],-635,271)
    # A quadratic fillet at contact. Taper away again deep inside the neck
    # while its surface remains slightly buried there.
    r=.0085
    a=math('SUBTRACT',r,signed,-425,307)
    a=math('MAXIMUM',a,0.,-218,307)
    a=math('MULTIPLY',a,a,-13,307)
    a=math('DIVIDE',a,4.*r,190,307)
    a=math('SUBTRACT',a,.00057,394,307)
    a=math('MAXIMUM',a,0.,597,307)
    mask=node('GeometryNodeInputNamedAttribute','Jaw boundary',180,-117)
    mask.data_type='FLOAT'
    mask.inputs['Name'].default_value=field.name
    taper=node('ShaderNodeMapRange','Limit inner displacement',-177,-116)
    taper.interpolation_type='SMOOTHSTEP'
    taper.inputs['From Min'].default_value=-1.63*r
    taper.inputs['From Max'].default_value=-.91*r
    link(signed,taper.inputs[0])
    weight=math('MULTIPLY',mask.outputs['Attribute'],taper.outputs[0],560,-89)
    depth=math('MULTIPLY',a,weight,805,220)
    delta=vec('SCALE',ns.outputs['Value'],depth,1011,120)
    setpos=node('GeometryNodeSetPosition','Follow the neck',1250,540)
    link(start.outputs['Geometry'],setpos.inputs['Geometry'])
    link(mask.outputs['Attribute'],setpos.inputs['Selection'])
    link(delta,setpos.inputs['Offset'])
    link(setpos.outputs['Geometry'],node('NodeGroupOutput','Head',1510,540).inputs['Geometry'])
    mod=face.modifiers.new('Follow the neck under load','NODES')
    mod.node_group=group


def relief(p,age,seed,quay,female,carrier=False):
    """Anatomical variation on the existing skin only. Preserve the scalp,
    orbital openings and throat join. Amounts below are in millimetres.
    """
    x,y,z=p.T*1000.
    a=np.abs(x)
    sign=np.tanh(x/9.)
    front=soft((-y-28.)/40.)*soft((z+5.)/23.)*soft((154.-z)/19.)
    clerk=not quay and seed==141
    width=1. if quay or clerk or carrier else (.32+.32*age)*(.71 if female else 1.)
    east=quay and age>.56
    w=front*width
    # Zygomatic arch, hollow of the cheek and lower edge of the masseter.
    cheek=bell(a,47.,19.)*bell(z,82.,13.)
    hollow=bell(a,49.,18.)*bell(z,55.,16.)
    masseter=bell(a,53.,19.)*bell(z,32.,16.)
    asym=1.+.12*np.sin(1.76*seed)*sign
    dx=sign*(1.06*cheek-1.4*hollow+1.95*masseter)*asym
    dy=-.71*cheek+1.88*hollow-.54*masseter
    # A restrained brow ridge and a pair of offset glabellar folds.
    dy-=(1.14 if east else .83)*bell(a,21.,17.)*bell(z,123.,8.5)
    dy+=.66*bell(a,4.8+(z-122.)*.09,2.3)*bell(z,124.,11.)
    dy+=.24*bell(z,94.-.22*(a-29.),2.8)*bell(a,32.,16.)
    # Nasolabial groove with a slightly fuller pad on its outer edge.
    crease=21.+.39*(54.-z)+1.4*np.sin((z-34.)*.13+seed)
    dy+=(1.05*bell(a,crease,4.1)-.58*bell(a,crease+5.1,7.2))*bell(z,43.,18.)
    # Lip margin and philtrum, nasal bridge, alar cartilage and tip.
    dy+=(.54 if clerk else .95)*bell(a,0.,2.9)*bell(z,44.,6.)+.34*bell(a,23.,5.8)*bell(z,29.,8.)
    dy-=1.64*bell(a,0.,9.)*bell(z,83.,17.)
    dy-=.92*bell(a,16.,5.)*bell(z,59.,5.4)
    dx+=sign*.92*bell(a,16.,7.)*bell(z,59.,7.)
    dy-=.84*bell(a,0.,10.)*bell(z,61.,8.)
    # Broaden the worker's chin without moving the jaw/neck cut edge.
    dx+=sign*(2.85 if east else 1.95)*bell(a,22.,13.)*bell(z,15.,14.)
    dy-=2.05*bell(a,0.,24.)*bell(z,9.,10.)
    dz=-1.42*bell(a,13.,13.)*bell(z,122.,10.)
    dz-=1.11*bell(a,21.,9.)*bell(z,33.,9.)*(1.+.22*sign)
    if not quay:
        # Distinguish the street actors in the same uniform. Preserve the
        # rigid headwear and eye apertures while varying the mandibular angle.
        lower=bell(z,47.,42.)*soft((z+10.)/24.)*soft((y+120.)/30.)*soft((30.-y)/70.)
        strength=(-3.45 if seed==141 else -1.8 if seed==69 else 2.6*np.sin(seed*.66))
        dx+=sign*strength*lower*bell(a,55.,23.)
        dy-=2.3*bell(z,76.,16.)*bell(a,0.,9.)*np.sin(seed)
        dz+=1.9*bell(z,33.,10.)*bell(a,19.,11.)*np.cos(seed*1.27)*asym
    if clerk:
        # A shallow infraorbital fold and a fuller, asymmetrical lip.
        dy+=.72*bell(z,94.-.19*(a-30.),2.)*bell(a,36.,15.)
        dy+=.68*bell(z,113.3-.14*(a-29.),1.38)*bell(a,32.,14.)
        dy-=.81*bell(a,13.,15.)*bell(z,27.,5.)
        dz+=1.88*(1.-.44*sign)*bell(a,20.,9.)*bell(z,29.,10.)
        dz-=.77*bell(a,18.,15.)*bell(z,120.,8.)
        dx-=2.7*sign*bell(a,53.,19.)*bell(z,41.,21.)
        # Across the cheek, the nose and the lower jaw, skin softens
        # toward a single unbroken throat instead of ending at a seam.
        dy-=1.74*bell(a,8.,19.)*bell(z,12.,11.)
        # Round the mental prominence instead of a horizontal chin shelf.
        chin=soft((-y-39.)/31.)*bell(z,-4.,15.)
        dz+=chin*(1.77*soft((a-7.)/24.)-1.48*bell(a,0.,14.))
        dx+=1.67*sign*chin*bell(a,22.,16.)
        # Slight curvature of the closed lip line, softer vermilion and
        # a small central tubercle. Lift the lower lip into the upper one.
        join=bell(z,27.6,8.7)*soft((-y-68.)/14.)*soft((27.-a)/8.)
        dz+=join*(.81*bell(a,9.,5.)-.36*bell(a,0.,4.)-.48*bell(a,17.,4.))
        dy+=1.35*bell(z,33.,5.)*bell(a,0.,18.)
        dy-=1.2*bell(z,24.,6.)*bell(a,0.,19.)
        dz-=1.45*join*np.tanh((z-27.4)/2.4)
    result=p+w[:,None]*np.stack((dx,dy,dz),axis=1)*.001
    if not quay:
        result[:,0]+=.001*sign*strength*lower*bell(a,58.,20.)
    if clerk:
        # Unlike the moving cheek, the underside of the chin must also
        # round off below the reference plane at z=0.
        chin=soft((-y-39.)/31.)*bell(z,-4.,14.)
        result[:,2]+=.001*chin*(1.-w)*(1.95*soft((a-8.)/23.)-1.54*bell(a,0.,13.))
        result[:,2]+=(.00115-.0028*bell(x,-1.,12.5))*soft((-y-33.)/25.)*bell(z,-10.,14.)
        # Carry the chin back into the ramus and the angle of the jaw.
        angle=bell(y,-32.,35.)*bell(a,38.,25.)*bell(z,14.,29.)
        result[:,0]+=.0039*sign*angle+.0023*sign*chin*bell(a,21.,19.)
        result[:,2]-=.0019*angle
        result[:,1]+=.0014*bell(z,14.,4.)*bell(a,6.,16.)*soft((-y-62.)/16.)
        # Support the corner of the mouth and soften the plane below the
        # cheekbone. A thin layer over the masseter rounds out the jaw.
        fat=bell(y,-51.,29.)*bell(a,46.,17.)*bell(z,48.,22.)
        result[:,0]+=.0019*sign*fat
        result[:,1]-=.0026*fat
        # Compress the turned-in vermilion at its measured contact line
        # on this face. Preserve the upper lip's central lobe and both
        # unequal corners. Do not fill the mouth with a dark polygon.
        u,v,h=result.T*1000.
        arc=np.interp(u,[-23,-20,-17,-13,-9,-5,-2,0,3,6,9,12,15,18,20,23],
              [28.3,27.84,27.52,27.81,28.03,27.53,27.12,27.,27.27,27.73,
               27.89,27.39,26.55,26.07,26.17,27.])
        seal=soft((-v-72.)/8.)*soft((24.5-np.abs(u))/3.)
        depth=h-arc
        result[:,2]-=.00058*seal*bell(depth,0.,3.6)*np.tanh(depth/.88)
        result[:,1]-=.00083*seal*bell(depth,0.,1.15)
        result[:,2]-=.00067*seal*bell(depth,-3.,2.)*bell(a,6.,11.)
        result[:,1]-=.00054*seal*bell(depth,-4.,2.8)*bell(a,8.,11.)
        # Relax the cupid's bow and round out the right commissure where
        # the upper and lower surfaces disappear into the cheek.
        line=soft((-v-73.)/8.)*bell(depth,.0,5.7)
        result[:,2]+=line*(.00015*bell(x,.0,4.3)-.00043*bell(a,8.,5.9)+
                           .00038*bell(x,16.8,4.6)-.00022*bell(x,22.7,2.4))
        result[:,1]+=.00038*line*bell(x,0.,13.)*bell(depth,3.9,2.8)
        # The generic nose ends on an almost flat grid. Roll its paired
        # alae around two slanting recesses, leaving a soft columella.
        u,v,h=result.T*1000.
        nostril=((np.abs(u)-10.1-(v+94.7)*.44)/4.2)**2+((v+94.7)/3.35)**2
        recess=soft((1.48-nostril)/1.4)*soft((60.25-h)/1.72)*soft((h-49.)/4.8)
        ala=bell(abs(u),14.,5.)*bell(v,-96.,6.6)*bell(h,61.,5.1)
        tip=bell(u,0.,8.)*bell(v,-103.,6.6)*bell(h,59.,8.)
        wing=bell(abs(u),13.2,4.5)*bell(v,-91.,3.9)*bell(h,57.1,2.6)
        result[:,2]+=.0063*recess-.00115*ala+.00295*tip-.0013*wing
        result[:,1]+=.0008*recess-.00147*ala+.00087*tip
        result[:,0]+=.0014*sign*ala
        # More volume on the lip below the philtrum, with two low ridges.
        ridge=bell(np.abs(u),3.7+.08*(51.-h),2.3)
        result[:,1]-=.00018*ridge*bell(h,43.,6.5)*soft((-v-80.)/8.)
        # At the upper lip, let the surface inclination change over the
        # height of the philtrum instead of catching a stripe of sunlight.
        result[:,1]+=(.00103*bell(h,35.7,4.85)-.00037*bell(h,44.,5.35))*(
                bell(x,1.,14.3)*soft((-v-77.)/10.))
    if quay or clerk or carrier:
        # A slightly flatter helix, set closer to the skull. Round the
        # lobe without moving landmarks for the sideburn or the jaw.
        ear=bell(y,3.,22.)*bell(z,97.,36.)*soft((a-69.)/17.)
        result[:,0]-=.0032*ear*sign
        result[:,1]+=.0019*ear
        result[:,2]+=.0014*ear*bell(z,78.,17.)
        lobe=bell(y,1.,16.)*bell(z,62.,9.)*soft((a-63.)/14.)
        result[:,0]-=.0027*lobe*sign
        result[:,1]-=.0018*lobe
        result[:,2]+=.0048*lobe*soft((a-70.)/10.)-.0019*lobe*bell(a,70.,6.)
        result[:,0]+=.0019*sign*bell(a,67.,9.)*bell(z,62.,17.)*bell(y,-8.,16.)
    return result


def relax_surface(p,faces,weight,passes=26):
    """Relax a weighted patch along existing loops without moving its boundary."""
    active=weight>1.e-5
    quads=np.asarray(faces)
    region=quads[active[quads].any(axis=1)]
    edges=np.column_stack((region.ravel(),np.roll(region,-1,axis=1).ravel()))
    edges=np.unique(np.vstack((edges,edges[:,::-1])),axis=0)
    local,idx=np.unique(edges,return_inverse=True)
    source,target=idx.reshape(-1,2).T
    strength=weight[local,None]
    count=np.maximum(np.bincount(source),1)[:,None]
    data=p[local]
    for _ in range(passes):
        total=np.zeros_like(data)
        np.add.at(total,source,data[target])
        data+=strength*(total/count-data)
    p[local]=data


def lift_mouth(points,faces,east):
    """Continue the rolled lip into a narrower corner on the dock workers."""
    p=np.asarray(points)
    x,y,z=p.T*1000.
    a=np.abs(x)
    side=np.sign(x)
    width,depth,corner=(22.76,-81.83,25.91-.46*side) if east else (21.92,-82.61,26.37-.59*side)
    contact=bell(a,width,2.37)*bell(y,depth,2.47)*bell(z,corner,2.35)
    relax_surface(p,faces,.63*contact,passes=16)
    x,y,z=p.T*1000.
    a=np.abs(x)
    height=corner+.565
    pad=soft((a-width+6.4)/4.)*soft((width+3.7-a)/3.8)*soft((-y-73.)/4.3)
    p[:,2]-=.00134*pad*bell(z,height,3.4)*np.tanh((z-height)/1.48)
    p[:,1]-=.00043*pad*bell(z,height,1.45)
    if not east:
        # In profile the western carrier's head inclines sharply towards
        # his load. Set the upper lip back beneath the nose and carry the
        # lower lip and chin forward, preserving the fold between them.
        chin=bell(x,-.7,22.6)*bell(z,2.26,13.9)*soft((-y-54.)/23.)
        taper=soft((33.6-a)/13.4)
        front=soft((-y-73.)/11.)*taper
        upper=bell(x,.5,15.2)*bell(z,34.6,5.49)
        lower=bell(x,-.36,14.6)*bell(z,20.35,5.02)
        hollow=bell(x,.62,15.8)*bell(z,15.3,2.6)
        p[:,1]+=.001*((2.71*upper-.26*lower-.43*hollow)*front-3.72*chin*taper)
        p[:,2]+=.00064*upper*front
    points[:]=p.tolist()


def refine_skin(points,faces,actor):
    """Shape the nearest walkers' ear cartilage and the mouth corners.

    Across each ear, u runs from the cheek towards the back of the helix.
    Keep the outer silhouette and lobe in place and work inside that rim.
    """
    p=np.asarray(points)
    x,y,z=p.T*1000.
    a,side=np.abs(x),np.sign(x)
    # Carry the jaw under the cheek and into the throat. The original
    # profile turns almost at a right angle where it joins the larynx.
    # Give the submental surface a gradual slope along the whole length.
    pad=bell(a,30.2,17.5)*bell(z,3.4,14.35)*bell(y,-54.,25.)
    masseter=bell(a,48.,14.)*bell(y,-40.,24.)*bell(z,20.,19.)
    under=bell(a,0.,24.)*bell(z,-14.7,11.5)
    floor=bell(a,19.,11.)*bell(y,-47.,17.)*bell(z,-8.9,11.6)
    p[:,0]+=.001*np.tanh(x/11.)*(1.8*pad+1.55*masseter)
    p[:,1]-=.001*(1.95*pad+.86*masseter)
    p[:,1]-=.0013*bell(y,-28.,8.)*bell(z,-23.6,12.1)*bell(x,.4,16.)
    p[:,2]-=.001*(2.52*pad+1.15*masseter)
    p[:,2]+=.001*under*(.86*bell(y,-68.,13.)-3.33*bell(y,-31.,15.5))
    p[:,2]-=.0017*floor
    u=.69*(a-76.)+.71*(y-7.)
    u+=.25*side*bell(z,90.,14.)
    mask=soft((a-71.6)/4.7)*soft((89.1-a)/4.3)*soft((y+3.8)/5.5)
    mask*=soft((z-69.)/8.)*soft((114.-z)/7.)*soft((25.-y)/6.)
    ridge=10.9-.024*(z-90.)**2
    antihelix=bell(u,ridge,1.84)*bell(z,91.,11.8)
    crus=bell(u,9.6-.64*(z-94.),1.45)*bell(z,98.8,4.9)
    concha=bell(u,5.6,3.8)*bell(z,87.6,5.5)
    base=bell(u,4.9,3.6)*bell(z,93.1-.43*(u-4.),1.74)
    tragus=bell(y,1.74,2.38)*bell(z,87.9,3.04)
    antitragus=bell(u,6.5,2.23)*bell(z,81.1,2.16)
    fold=bell(u,13.1-.014*(z-91.)**2,1.31)*bell(z,96.,11.)
    h=mask*(1.86*antihelix+1.21*crus-1.16*concha+.83*base+1.22*antitragus-.72*fold)
    p[:,0]+=.001*side*(.46*h+2.01*tragus*mask)
    p[:,1]-=.001*(.87*h-.73*tragus*mask)
    root=bell(u,3.6,3.42)*bell(z,93.1,4.16)*mask
    p[:,2]+=.001*(1.36*root+.61*tragus*mask)
    if actor==141:
        # Viewed almost edge on, the lobule hangs below the cartilage
        # before turning back into a shallow groove in front of the jaw.
        lobe=bell(a,80.2,4.25)*bell(y,5.32,6.95)*bell(z,65.8,5.31)
        join=bell(a,75.3,3.54)*bell(y,2.1,5.8)*bell(z,62.85,4.97)
        outer=bell(a,84.5,3.6)*bell(y,10.4,5.9)*bell(z,69.8,5.3)
        p[:,0]+=.001*side*(1.13*lobe-.59*join+.48*outer)
        p[:,2]+=.001*(1.22*join-(1.76+.34*side)*lobe-.87*outer)
        p[:,1]-=.00101*lobe
        # Bend the upper helix around the scapha. The rim is thicker
        # above the entry of the ear canal than along its posterior arc.
        crown=bell(a,85.1,4.76)*bell(y,11.9,7.3)*bell(z,112.4,6.38)
        back=bell(a,88.6,3.8)*bell(y,17.86,5.84)*bell(z,109.2,7.3)
        ridge=bell(a,85.9,4.1)*bell(y,12.8,6.4)*bell(z,106.8+.57*(y-12.),2.55)
        p[:,2]+=.001*(1.09*crown-.47*back)
        p[:,0]-=.001*side*(.34*back+.47*ridge)
        p[:,1]-=.001*(.96*crown+.72*ridge-.22*back)
        p[:,0]+=.001*side*mask*(.39*crus+.65*antihelix-.52*concha)
        # Fill the small notch in the tragus and divide the upper
        # antihelix around a shallow triangular fossa.
        shield=bell(a,78.9,3.9)*bell(y,1.43,3.41)*bell(z,92.64,3.25)
        ridge=bell(a,82.5+.16*(z-93.),1.6)*bell(z,91.4,5.62)
        inner=bell(a,82.2-.51*(z-95.),1.38)*bell(z,98.61,5.28)
        outer=bell(a,82.7+.27*(z-95.),1.19)*bell(z,99.54,5.97)
        fossa=bell(a,81.62,1.64)*bell(z,100.35,2.64)
        bowl=bell(y,13.28-.42*(z-91.),4.95)
        cartilage=(.86*ridge+.75*inner+.55*outer-.33*fossa)*bowl
        p[:,0]+=.001*side*(1.38*shield+.32*cartilage)
        p[:,1]-=.001*(.31*shield+cartilage)
    if actor in (138,140,172):
        # A shallow impression where the curved sleeve bears on the
        # upper helix. Fit the temple to this compressed surface.
        rest=bell(a,79.6,2.93)*bell(y,11.34,6.05)*bell(z,111.74,4.51)
        p[:,2]-=.00051*rest
        p[:,0]+=.00013*side*rest
    if actor in (67,68,70,73,83,140):
        # Let the rear of the helix curl away from the head. These men
        # are seen from behind and the base meshes have a flat ear back.
        back=soft((a-70.)/6.)*soft((y-7.)/6.)*bell(z,91.3,19.)
        lobule=soft((a-70.)/7.)*bell(y,7.6,10.)*bell(z,68.,8.1)
        channel=bell(a,75.,2.7)*bell(y,19.,6.)*bell(z,89.,14.)
        arch=bell(a,85.,8.4)*bell(y,16.,9.)*bell(z,97.,10.)
        tip=bell(a,85.,6.)*bell(y,16.,7.)*bell(z,109.,6.)
        p[:,0]+=side*(.00137*back+.0008*lobule+.0038*arch-.0031*tip)
        p[:,1]+=.00156*back+.0032*lobule-.0027*channel+.00136*arch
        p[:,2]-=.00347*lobule-.00182*tip
        if actor==83:
            # Viewed from the back, the canal ran too far under the
            # lobule. Raise the floor without losing the tragus shadow.
            floor=bell(a,70.1,5.7)*bell(y,11.25,5.17)*bell(z,80.5,8.62)
            p[:,0]+=.00374*side*floor
            p[:,2]+=.00104*floor
        if actor==70:
            edge=bell(a,80.,5.9)*bell(y,6.1,9.)*bell(z,63.,6.4)
            temple=bell(a,67.,7.5)*bell(y,11.,12.)*bell(z,52.,10.)
            p[:,0]+=side*(-.00232*edge+.00265*temple)
            p[:,1]+=.00136*edge
            p[:,2]+=.00192*edge
    bow=37.0+1.36*bell(a,5.9,4.3)
    philtrum=bell(x,-.83,11.9)*soft((-y-78.)/10.)
    p[:,1]+=philtrum*(.00030*bell(z,bow,2.78)-.00017*bell(z,bow+4.7,3.51))
    if actor==141:
        # A gentle hollow under the septum, rising into the cupid's bow.
        p[:,1]+=philtrum*(.00108*bell(z,45.,5.9)-.00043*bell(z,51.8,3.9))
        # Roll the cheekbone outward below the orbital rim. Between the
        # eye and the nasolabial fold the generic cheek varies by less
        # than a millimetre in depth over an almost 20 mm square patch.
        skin=soft((-y-33.)/31.)*soft((97.-z)/8.)
        arch=bell(a,39.8-.19*(z-77.),15.3)*bell(z,78.6-.15*(a-34.),12.9)
        pad=bell(a,30.2,10.7)*bell(z,66.5,15.9)
        tear=bell(a,24.5,13.5)*bell(z,88.5-.33*(a-22.),4.9)
        lateral=bell(a,49.,11.8)*bell(z,55.7,13.6)
        wing=bell(a,18.45+.30*(63.-z),4.3)*bell(z,58.,9.6)*soft((y+97.)/9.)
        nasal=bell(a,15.5,8.5)*bell(z,77.,11.4)
        support=bell(a,27.2+.4*(53.-z),5.9)*bell(z,51.8,11.5)
        relief=2.04*arch+1.19*pad-.49*tear-.61*lateral-.59*wing-.62*nasal+.64*support
        relief*=1.+.085*np.sin(.11*z+.042*x)*side
        p[:,1]-=.001*relief*skin
        p[:,0]+=.001*side*skin*(.82*arch+.38*pad-.55*lateral)
        # From the side, the malar pad rolls across the masseter well
        # below the arch. Keep some fullness here when the jaw relaxes.
        malar=bell(a,46.3+.105*(z-51.),13.7)*bell(z,53.4,18.2)
        buccal=bell(a,34.1-.21*(z-42.),8.4)*bell(z,40.3,16.1)
        furrow=bell(a,24.45+.36*(50.-z),5.86)*bell(z,46.,13.5)
        extent=soft((-y-25.)/24.)*soft((a-19.)/7.)
        rounding=(2.16*malar-.74*buccal+.49*furrow-.47*arch)*(1.-.16*side)
        p[:,1]-=.001*rounding*extent
        p[:,0]+=.001*side*extent*(.57*malar-.3*buccal)
        # Fill the transition from cheek to jaw a little more on his
        # left. The outer buccal pad continues behind the lower smile.
        lower=bell(a,44.3+.156*(z-54.),12.54)*bell(z,48.4,18.6)*extent
        p[:,1]-=.00116*lower*(.84+.26*side)
        p[:,0]+=.00044*lower*side
        # Seat the lower vermilion closer to the chin and keep the fold
        # below it. Leave the inner lip and the upper teeth in place.
        roll=bell(x,-.76,17.25)*bell(z,23.86,6.28)*soft((-y-81.)/8.)
        p[:,1]+=.00101*roll
        bridge=bell(x,-.47,8.3)*bell(z,86.,15.7)*soft((-y-77.)/9.)
        p[:,1]-=.00148*bridge
        p[:,0]-=.00042*bridge*np.tanh(x/6.)
        # Roll the free edge of each ala around the opening. The rim
        # rises into the vault and returns to the lateral cushion while
        # the columella continues slightly below its inner edge.
        rise=bell(a,10.4+.35*(y+98.)+.29*side,4.43)*bell(y,-98.5,3.28)*bell(z,58.9,5.5)
        foot=bell(a,16.15,3.52)*bell(y,-95.9,4.77)*bell(z,58.2,5.7)
        septum=bell(x,-.17,4.04)*bell(y,-96.6,5.43)*bell(z,55.5,4.86)
        p[:,2]+=.001*((1.34-.16*side)*rise-.78*foot-.49*septum)
        p[:,1]+=.001*(.57*rise-.59*foot-.32*septum)
        p[:,0]+=.00052*foot*side
        # The paired brow pads narrow unevenly above the nasal root.
        # A short fold on the left fades before reaching the forehead.
        root=soft((-y-65.)/17.)*bell(z,117.8,10.42)
        inner=bell(a,9.34+.084*(z-115.),5.19)
        furrow=bell(x,-5.34-.123*(z-119.),1.77)*bell(z,121.4,8.27)
        fold=bell(z,111.3-.14*(x+2.1),1.74)*bell(x,-2.78,6.74)
        p[:,1]+=.001*root*((-.62+.16*side)*inner+.37*furrow+.26*fold)
        # Interrupted, shallow creases beneath the lower eyelid follow
        # the cheek, ending before the outer corner on the shorter side.
        length=bell(a,31.9+side*1.66,10.5)
        eye=soft((-y-65.)/11.)*soft((a-17.4)/4.5)*soft((53.-a)/8.1)
        line=94.84+.021*(a-30.)**2-.76*side+.36*np.sin(.73*x-.6)
        roll=(.22*bell(z,line,.86)-.14*bell(z,line+1.24,1.32))*length
        fold=bell(z,line-2.3-.19*(a-27.),.71)*bell(a,26.9-.54*side,5.16)
        branch=bell(z,101.7-.39*(a-43.)+.27*side,1.04)*bell(a,47.9,4.8)
        eye*=soft((98.6-z)/2.1)+soft((a-43.)/5.6)*soft((z-96.5)/2.1)
        p[:,1]+=.001*eye*(roll+.119*fold+.185*branch)
    if actor in (146,173):
        # The bridge partly screens the nasal edge of each aperture.
        # Shift the inner folds without forcing the globes to diverge.
        orbit=soft((-y-67.)/10.)*bell(a,24.1,15.)*bell(z,104.4,8.7)
        p[:,0]-=.00131*side*orbit
        p[:,2]+=.00083*orbit*np.tanh((a-27.)/8.)
        p[:,1]-=.00051*orbit
    if actor==146:
        # More width at the mandibular angle and a pendant lower cheek.
        jaw=bell(a,36.,19.)*bell(z,18.,21.)*soft((-y-7.)/33.)
        p[:,0]+=.00364*side*jaw
        p[:,1]-=.00181*jaw
        p[:,2]-=.00126*jaw
    lip=bell(a,22.2,1.29)*bell(y,-83.3,1.29)*bell(z,27.1-.7*side,1.29)
    if actor in (67,70):
        corner=25.45+.39*side if actor==67 else 26.95-.5*side
        lip=bell(a,21.6,1.59)*bell(y,-83.41,1.68)*bell(z,corner,1.84)
    if actor==75:
        lip=bell(a,22.22,1.64)*bell(y,-81.72,1.58)*bell(z,26.41+.26*side,1.57)
    if actor==73:
        lip=bell(a,21.34,1.81)*bell(y,-83.63,1.86)*bell(z,27.59-.52*side,1.83)
    if actor==74:
        lip=bell(a,21.99,1.88)*bell(y,-82.21,1.96)*bell(z,28.54-.36*side,1.97)
    if actor==68:
        lip=bell(a,22.76,1.7)*bell(y,-82.12,1.65)*bell(z,26.65+.23*side,1.79)
    if actor==83:
        lip=bell(a,21.6,1.71)*bell(y,-83.31,1.68)*bell(z,27.17+.21*side,1.72)
    if actor==140:
        lip=bell(a,21.63,1.63)*bell(y,-82.96,1.71)*bell(z,26.3+.48*side,1.79)
    if actor==143:
        lip=bell(a,21.66,1.72)*bell(y,-83.61,1.77)*bell(z,28.34-.34*side,1.83)
    if actor==146:
        lip=bell(a,21.82,1.76)*bell(y,-83.21,1.86)*bell(z,25.23-.36*side,1.87)
    if actor==172:
        lip=bell(a,21.55,1.63)*bell(y,-83.79,1.71)*bell(z,27.36,1.79)
    if actor==173:
        lip=bell(a,22.13,1.7)*bell(y,-82.75,1.68)*bell(z,28.41+.58*side,1.81)
    if actor==177:
        lip=bell(a,21.69,1.70)*bell(y,-82.65,1.61)*bell(z,26.67-.58*side,1.73)
    if actor==69:
        # Broader nose, shallower upper lip and a narrower oral opening
        # than the bind pose. Preserve the asymmetry of his own atlas.
        nostril=((a-9.9-(y+94.7)*.39)/4.2)**2+((y+94.7)/3.35)**2
        # The outer lip reaches the same depth as the ala. Bound both
        # sides of the fold so the upper lip keeps its natural contour.
        recess=soft((1.48-nostril)/1.4)*soft((60.6-z)/2.1)*soft((z-49.)/4.8)
        ala=bell(a,14.,5.2)*bell(y,-96.,6.6)*bell(z,60.8,5.9)
        tip=bell(x,0.,8.4)*bell(y,-103.,6.9)*bell(z,59.,8.3)
        wing=bell(a,13.1,4.9)*bell(y,-91.,3.8)*bell(z,57.,3.1)
        p[:,2]+=.0042*recess-.00089*ala+.00187*tip-.00129*wing
        p[:,1]+=.00058*recess-.00115*ala+.00131*tip
        p[:,0]+=.00134*side*ala
        roll=soft((-y-78.)/8.)*bell(x,.7,17.)
        p[:,1]+=roll*(.00353*bell(z,34.4,6.91)+.00124*bell(z,41.7,8.1))
        line=27.41+.079*a
        p[:,2]-=.0013*roll*bell(z,line,6.33)*np.tanh((z-line)/2.15)
        sidefold=soft((a-12.)/6.)*soft((25.-a)/3.)*soft((-y-76.)/5.)
        p[:,2]-=.00051*sidefold*bell(z,29.42,2.74)*np.tanh((z-29.42)/.91)
        p[:,2]+=.00051*roll*bell(z,26.55,1.39)*bell(x,-3.1,6.3)
        p[:,1]-=.00067*roll*bell(z,26.42,1.8)*bell(x,1.,10.3)
        p[:,1]+=.00054*roll*bell(z,28.86,1.42)*bell(x,-3.,8.7)
        lip=bell(a,21.52,1.6)*bell(y,-83.51,1.6)*bell(z,28.+.18*side,1.6)
    hollow=bell(u,3.7,2.56)*bell(z,91.,3.34)*mask
    # At each corner of the mouth, the original inner fold doubles back
    # through the outer skin. Let the surface relax along its own loops.
    # A much gentler pass softens the rim where the helix ends inside the
    # concha. Keep the rear of the ear, its outline and the lips intact.
    weight=.61*lip+.19*hollow
    if actor==141:
        transition=bell(a,42.2+.17*(z-52.),17.)*bell(z,52.,26.)
        weight+=.224*transition*soft((a-23.)/9.)*soft((-y-21.)/26.)
    relax_surface(p,faces,weight)
    if actor==141:
        # Continue the upper lip under the vermilion. The source turns
        # back outwards at the inner roll, catching a second sliver of
        # sunlight between the lips. Keep the height of the gap intact.
        x,y,z=p.T*1000.
        seat=bell(x,5.4,7.6)*bell(z,27.68,1.63)*soft((-y-81.)/5.)
        p[:,1]-=.00029*seat*np.tanh((z-27.68)/.45)
    if actor==74:
        x,y,z=p.T*1000.
        a=np.abs(x)
        # Ease the short groove gradually into each cheek. The nearer
        # corner is a little higher and tucks more tightly under the pad.
        centre=29.12-.022*x+.22*bell(x,-11.2,4.6)
        rim=soft((a-12.)/7.)*soft((24.6-a)/3.1)*soft((-y-74.)/6.)
        rim*=1.+.11*np.sign(x)
        p[:,2]-=.00091*rim*bell(z,centre,3.)*np.tanh((z-centre)/1.19)
        p[:,1]-=.00053*rim*bell(z,centre,1.48)
    if actor==69:
        # Relaxation unrolls the two corners and can leave a noticeably
        # round aperture there. Roll each edge towards its own centre.
        x,y,z=p.T*1000.
        a=np.abs(x)
        seam=28.86+.105*np.sign(x)-.05*bell(a,17.,1.18)
        pad=soft((a-13.5)/4.9)*soft((24.1-a)/2.8)*soft((-y-76.)/4.7)
        p[:,2]-=.00075*pad*bell(z,seam,2.86)*np.tanh((z-seam)/1.01)
        p[:,1]-=.00056*pad*bell(z,seam,1.49)
    points[:]=p.tolist()


def lower_arc(points,close):
    """Round the lower rim over the globe and preserve the closed pose."""
    p=np.asarray(points)
    x,y,z=p.T*1000.
    a=np.abs(x)
    roll=soft((-y-69.)/9.)*bell(z,103.,6.1)
    lower=soft((close[:,2]+.0021)/.0016)*bell(z,101.05,3.)
    rim=bell(a,30.4,6.4)*lower
    corner=bell(a,20.3,5.2)
    shift=.001*roll[:,None]*np.stack((
        -.89*corner*np.sign(x),-.27*rim,.76*corner-.94*rim),axis=1)
    points[:]=(p+shift).tolist()
    close-=shift


def clerk_lids(points,close):
    """Let the highest part of each lid arch sit just medial to the iris."""
    p=np.asarray(points)
    x,y,z=p.T*1000.
    a,side=abs(x),np.sign(x)
    front=soft((-y-70.)/8.)*soft((a-19.)/5.)*soft((44.-a)/6.)
    upper=bell(a,29.6-.85*side,8.24)*bell(z,108.65,4.55)
    lower=bell(a,31.07+.43*side,7.2)*bell(z,100.81,3.28)
    lift=.001*front*((.79-.12*side)*upper-(.51+.08*side)*lower)
    p[:,2]+=lift
    close[:,2]-=lift
    points[:]=p.tolist()


def relaxed_lids(horizontal,age,clerk):
    """Baseline closure in head space, with a slight lateral difference."""
    effort=.075 if clerk else .139 if age>.56 else .126
    return effort+.024*np.tanh(85.*horizontal)


def fit_lids(points,close,clerk=False):
    """Keep the mobile eyelid thin and fitted over the bulging cornea.

    Generic closure morphs extend 2–3 mm below this mesh's lower eyelid
    and away from the globe. Roll them back against its surface and attach
    the lashes after fitting both open and closed positions.
    """
    p=np.asarray(points)
    x,y,z=p.T*1000.
    a=np.abs(x)
    front=soft((-y-77.)/5.)*bell(a,30.,15.)
    rim=soft((-close[:,2]-.0001)/.0022)
    skin=front*bell(z,109.,5.)
    # Push the thick upper roll back and lift its outer surface a little.
    p[:,1]+=.00208*skin*soft((-y-80.)/6.)
    p[:,2]+=.00048*skin*rim
    # At closure, flatten excess projection. Lower the upper attached edge
    # just to the rounded lower margin, retaining a modest overlap.
    cap=soft((-close[:,2]-.0004)/.0018)
    Y=(p[:,1]+close[:,1])*1000.
    Z=(p[:,2]+close[:,2])*1000.
    limit=84.45+.8*bell(Z,106.,3.8)-.015*(a-31.)**2
    # Round off the onset of compression, avoiding a pair of vertical
    # crease lines where the closing lid first touches the corneal dome.
    close[:,1]+=.00082*cap*np.logaddexp(0.,1.64*(-Y-limit))/1.64
    floor=99.45+.10*(a-30.)+.007*(a-30.)**2
    close[:,2]+=.00087*cap*np.logaddexp(0.,4.1*(floor-Z))/4.1
    if clerk:
        # Round the small fleshy fold between the nose and the inner
        # canthus. The upper lid glides over the fold as the lids meet.
        fold=bell(a,20.13,.92)*bell(z,101.84,.92)*soft((-y-77.)/2.5)
        p[:,1]-=.00037*fold
        Y=(p[:,1]+close[:,1])*1000.
        Z=(p[:,2]+close[:,2])*1000.
        inner=bell(a,18.64,1.51)*bell(Z,100.56,1.16)*soft((-Y-79.)/1.7)
        close[:,1]+=.00084*inner*(-81.88-.215*(Z-100.54)-Y)
        # Let the lower lid follow the sphere while the eye is open.
        opening=bell(z,lower_lid(a),2.9)*soft((-y-75.)/4.)
        opening*=soft((close[:,2]+.0014)/.0012)*soft((a-20.)/4.)*soft((41.-a)/4.)
        curve=.001*opening*rim_curve(a,np.sign(x))
        p[:,2]+=curve
        close[:,2]-=.87*curve
        # On the last part of a blink, glide over the stationary lower
        # roll and unload the two corners. Keep the open pose untouched.
        relaxed=relaxed_lids(p[:,0],0.,True)
        mobile=soft((-(1.-relaxed)*close[:,2]-.00043)/.002)
        corner=1.-soft((a-18.)/6.4)*soft((42.5-a)/4.8)
        reach=np.interp(a,[16.,18.,20.,22.,24.,28.,32.,36.,39.,41.,43.],
                          [0.,.42,1.,1.,.9,.71,.11,.05,.06,.29,0.])
        change=-.608*corner[:,None]*close
        change[:,1]-=.00143*reach*mobile/(1.-relaxed)
        change[:,2]+=.00009*reach*mobile/(1.-relaxed)
        _,Y,Z=(p+close+(1.-relaxed[:,None])*change).T*1000.
        roll=soft((a-14.)/6.)*soft((47.-a)/7.)*soft((-Y-73.)/10.)
        change[:,1]+=.00167*roll*bell(Z,105.8,6.53)/(1.-relaxed)
        change[:,2]+=.00033*roll*bell(Z,99.9,3.62)/(1.-relaxed)
        inner=bell(a,21.51,1.25)*bell(Z,101.46,2.13)
        change[:,2]-=.00035*inner*mobile/(1.-relaxed)
        crest=110.24-.035*(a-30.)**2
        fold=bell(a,31.5,8.4)*bell(Z,crest,1.47)
        arc=bell(a,30.,9.7)*(.27*bell(Z,101.46,1.72)-.23*bell(Z,104.7,2.35))
        change[:,1]+=.001*roll*(.44*fold+arc)/(1.-relaxed)
        close+=change
        p-=relaxed[:,None]*change
        # Ease the fleshy inner corner a little over the sclera. Let the
        # caruncle tuck back under the closing lid along with the tear line.
        x,y,z=p.T*1000.
        pad=bell(abs(x),20.63,1.66)*bell(z,101.92,1.59)*bell(y,-79.54,1.96)
        pad*=1.-.084*np.sign(x)
        flesh=.001*pad[:,None]*np.column_stack((1.13*np.sign(x),
                                 -.96*np.ones_like(x),.18*np.ones_like(x)))
        p+=flesh
        close-=1.04*flesh
    points[:]=p.tolist()


def fibre(points,faces,uv,slots,path,radius,tone,slot=4):
    """A curved, tapering hair that can follow the skin's morph keys."""
    n=3
    length=len(path)
    t=np.linspace(0.,1.,length)
    tangent=np.gradient(path,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    ref=np.zeros(3)
    ref[np.argmin(np.abs(tangent[0]))]=1.
    u=np.cross(tangent,ref)
    u/=np.linalg.norm(u,axis=1)[:,None]
    v=np.cross(tangent,u)
    a=np.arange(n)*2.*np.pi/n+tone
    contour=u[:,None,:]*np.cos(a)[:,None]+v[:,None,:]*np.sin(a)[:,None]
    ring=path[:,None,:]+(radius*(1.-t**1.52))[:,None,None]*contour
    root=len(points)
    points.extend(ring[:-1].reshape(-1,3))
    end=len(points)
    points.append(path[-1])
    for j in range(length-1):
        for k in range(n):
            i=root+j*n+k
            b=root+j*n+(k+1)%n
            if j==length-2:
                faces.append((i,b,end))
                uv.extend(((tone,t[j]),(tone,t[j]),(tone,1.)))
            else:
                faces.append((i,b,b+n,i+n))
                uv.extend(((tone,t[j]),(tone,t[j]),(tone,t[j+1]),(tone,t[j+1])))
            slots.append(slot)
    return np.asarray(points[root:])


def lower_lid(a):
    """Lower lid margin on the clerk's fitted skin, in millimetres."""
    return np.interp(a,[20.,22.,24.,27.,31.,34.,36.,37.8,39.,41.],
                       [101.7,101.,100.74,100.59,100.59,100.89,101.48,102.55,103.6,105.])


def rim_curve(a,side):
    return (1.+.23*side)*(.51*bell(a,24.,3.)-.32*bell(a,30.,4.5)+.31*bell(a,36.3,3.8))


def lashes(points,faces,uv,slots,close,seed):
    """Sample the actual upper lid for each root and its closure offset.
    A lash folds with the lid. It must not float at full closure.
    """
    rng=np.random.default_rng(seed+721)
    original=np.asarray(points)
    x,y,z=original.T
    if seed in (69,74,138,141,146,172,173):
        from mathutils.bvhtree import BVHTree
        opening=BVHTree.FromPolygons(original,faces)
        closure=BVHTree.FromPolygons(original+close,faces)
        if seed==141:
            # Locate each lower lash in its own patch, before the upper
            # lid can occlude the root. The same barycentric coordinates
            # apply to both ends of the closure morph.
            region=(np.abs(x)<.047)&(y<-.062)&(z>.089)&(z<.109)
            triangles=[(f[0],f[k],f[k+1]) for f in faces if region[f[0]]
                       for k in range(1,len(f)-1)]
            margin=BVHTree.FromPolygons(original,triangles,all_triangles=True)
    offsets=[]
    for side in (-1,1):
        roots=[]
        for at in np.arange(.019,.0435,.00175):
            near=(np.abs(x*side-at)<.0012)&(y<-.076)&(z>.098)&(z<.110)&(close[:,2]<-.0026)
            idx=np.flatnonzero(near)
            if not len(idx):
                continue
            # The most mobile points lie along the lash line. Sampling
            # the broad roll above it would plant hairs mid-lid on closure.
            j=idx[(z[idx]+.27*y[idx]+.46*close[idx,2]).argmin()]
            roots.append(j)
        roots=sorted(set(roots),key=lambda i:side*x[i])
        for left,right in zip(roots,roots[1:]):
            for t in rng.uniform(.0,1.,rng.integers(4,8) if seed in (69,74,138,141,146,172,173) else 4):
                root=(1.-t)*original[left]+t*original[right]
                d=(1.-t)*close[left]+t*close[right]
                if seed in (69,74,138,141,146,172,173):
                    # Neighbouring lashes share a slight outward sweep.
                    # Their tips curl back above the aperture, then roll
                    # downward with the rim when the eye closes.
                    end=root+d
                    end[2]+=.00062*soft((.032-abs(root[0]))/.0071)
                    # The sampled roots can lie just behind the eyelid
                    # roll. Follow both rolls to retain attachment near the
                    # inner corner throughout the blink.
                    for position,tree in ((root,opening),(end,closure)):
                        hit=tree.ray_cast((position[0],-.131,position[2]+.00009),(0,1,0))[0]
                        if hit:
                            position[1]=min(position[1],hit.y)
                    d=end-root
                    u=np.linspace(0.,1.,6)
                    r=(abs(root[0])-.019)/.024
                    sweep=side*(rng.uniform(-.00034,.00101)+.00152*r)
                    reach=(.69+.29*np.sin(np.pi*r))*rng.uniform(.00248,.00457)
                    reach*=.62+.38*soft((r-.12)/.28)
                    sag=rng.uniform(.00088,.00197)
                    curl=rng.uniform(.0011,.0031)
                    path=root+np.stack((sweep*u**1.37,
                            .00018-reach*u*(1.34-.34*u),-sag*u+curl*u*u),axis=1)
                    if seed==141:
                        # The upper edge rolls toward the eye during a
                        # blink. Bury the follicle, preserving tip curl.
                        path[:,1]+=.000067*(1.-u)**2
                    hairs=fibre(points,faces,uv,slots,path,rng.uniform(.000027,.000049),
                                rng.uniform(.03,.57))
                    a=rng.uniform(.28,.67)
                    co,si=np.cos(a),np.sin(a)
                    curve=np.array(((1.,0.,0.),(0.,co,-si),(0.,si,co)))
                    offsets.extend((hairs-root)@curve.T+root+d-hairs)
                    continue
                delta=np.array([side*rng.uniform(.0004,.0022),-rng.uniform(.0013,.0026),
                                rng.normal(-.00055,.00041)])
                width=rng.uniform(.000034,.000072)
                i=len(points)
                points.extend((root+[-width,.00016,0.],root+[width,.00016,0.],root+delta))
                offsets.extend((d,d,d+[0.,.0003,-.0009]))
                faces.append((i,i+1,i+2))
                uv.extend([(0.,0.)]*3)
                slots.append(4)
        if seed in (69,74,138,141,146,172,173):
            # Fewer, finer hairs below the tear line. Keep clear of the
            # inner corner and follow the changing slope towards the ear.
            for a in rng.uniform(23.8,39.6,24):
                z0=.001*(lower_lid(a)+rim_curve(a,side)-rng.uniform(.78,1.34))
                origin=(.001*a*side,-.131,z0)
                hit=opening.ray_cast(origin,(0.,1.,0.))[0]
                if not hit or hit.y>-.077:
                    continue
                if seed==141:
                    hit,_,index,_=margin.ray_cast(origin,(0.,1.,0.))
                    i,j,k=triangles[index]
                    face=original[[j,k]]-original[i]
                    s,t=np.linalg.lstsq(face.T,np.asarray(hit)-original[i],rcond=None)[0]
                    d=(1.-s-t)*close[i]+s*close[j]+t*close[k]
                else:
                    marker=closure.ray_cast(origin,(0.,1.,0.))[0]
                    d=np.zeros(3)
                    if marker:
                        d[1]=min(0.,marker.y-hit.y)
                u=np.linspace(0.,1.,5)
                sweep=side*rng.uniform(.0001,.00113)
                reach=rng.uniform(.00085,.00186)
                droop=rng.uniform(.00049,.0013)
                corner=bell(a,23.8,2.6) if seed==141 else 0.
                reach*=1.-.39*corner
                droop+=.00036*corner
                path=np.array(hit)+np.stack((sweep*u**1.32,
                        .00012-reach*(1.6-.6*u)*u,-droop*u**1.47),axis=1)
                hairs=fibre(points,faces,uv,slots,path,rng.uniform(.000017,.000031)*(1.-.34*corner),
                           rng.uniform(.31,.96))
                offsets.extend([d]*len(hairs))
    return np.vstack((close,np.asarray(offsets).reshape(-1,3)))


def eyes(pts,ids,pitch,yaw,vergence=0.):
    """Rotate each corneal cap about the centre of its own globe."""
    v=pts[ids]
    centre=np.tile([0.,-.066,.1058],(len(v),1))
    centre[:,0]=np.sign(v[:,0])*.0304
    x,y,z=(v-centre).T
    c,s=np.cos(pitch),np.sin(pitch)
    y,z=c*y-s*z,s*y+c*z
    if vergence:
        yaw-=vergence*np.sign(centre[:,0])
    c,s=np.cos(yaw),np.sin(yaw)
    return np.column_stack((c*x-s*y,s*x+c*y,z))+centre


def fixate(points,eye_ids,target):
    """Turn each eye towards a nearby face with its own convergence."""
    out=points[eye_ids].copy()
    for side in (-1.,1.):
        select=out[:,0]*side>0.
        x,y,z=target-[side*.0304,-.066,.1058]
        out[select]=eyes(points,eye_ids[select],-np.arctan2(z,np.hypot(x,y)),np.arctan2(x,-y))
    return out


def street_pose(points,eye_ids,rot,head_mat,seed):
    """Partially stabilize the gaze as the head turns during each stride."""
    turn=rot.T@head_mat[:3,:3]@rot
    yaw=np.arctan2(turn[0,1],turn[0,0])
    pitch=np.arctan2(turn[1,2],turn[1,1])
    down=.172 if seed in (69,140,141) else .142+.035*np.cos(seed)
    glance=-.092 if seed in (140,141) else .104*np.sin(seed*1.56)
    if seed==141:
        down,glance=.135,.022
    elif seed==69:
        down,glance=.114,.048
    elif seed==146:
        down,glance=.166,.052
    return eyes(points,eye_ids,down-.65*pitch,glance-.63*yaw,.0043 if seed==141 else 0.)


def animate(obj,points,eye_ids,east):
    """Articulate the face during lift, travel and release, plus the existing
    grip tracking, blink and exhale keys. Different timings on either end.
    """
    def key(name,offset,curve):
        shape=obj.shape_key_add(name=name,from_mix=False)
        shape.data.foreach_set('co',(points+offset).astype('f').ravel())
        for frame,amount in curve:
            shape.value=amount
            shape.keyframe_insert('value',frame=frame)
    # Saccades precede the head turn. Blend small rotations only. The
    # existing Watch the grips key still controls vertical box tracking.
    shift=np.zeros_like(points)
    shift[eye_ids]=eyes(points,eye_ids,.017,.084 if east else -.069)-points[eye_ids]
    key('Check the landing',shift,
        ([(985,.15),(998,.04),(1017,.1),(1021,.53),(1031,.48),(1033,.04),
          (1043,.02),(1046,1.),(1058,.95),(1061,.67),(1065,.62),(1068,.1),
          (1088,.04),(1091,.54),(1105,.39),(1107,.0),(1128,.12)]
         if east else
         [(985,.52),(992,.36),(995,.04),(1013,.05),(1016,.6),(1025,.45),
          (1028,.07),(1038,.07),(1040,.82),(1056,.91),(1059,.52),(1073,.5),
          (1076,.11),(1093,.12),(1096,.39),(1107,.1),(1114,.15),(1117,.55),(1128,.36)]))
    # Affect only the soft tissue and its hairs, not the spherical eyes.
    n=eye_ids[0]
    x,y,z=points[:n].T*1000.
    a=np.abs(x)
    side=np.tanh(x/10.)
    front=soft((-y-42.)/34.)
    def pose(name,dx,dy,dz,curve):
        d=np.zeros_like(points)
        d[:n,:]=front[:,None]*np.column_stack((dx,dy,dz))*.001
        key(name,d,curve)
    # Effort draws the brows together, flares the nostrils, gathers the
    # upper lip and tightens the cheek on the load-bearing side.
    brow=bell(a,17.,14.)*bell(z,124.,9.3)
    nose=bell(a,16.,5.)*bell(z,58.,6.)
    cheek=bell(a,42.,14.)*bell(z,78.,13.)
    ridge=bell(a,28.,7.)*bell(z,46.,12.)
    phase=1.+side*(.21 if east else -.23)
    strain=[(985,.04),(1005,.3),(1014,.68),(1022,.92),(1029,.54),(1039,.7),
            (1048,.31),(1056,.61),(1066,.45),(1078,.81),(1086,.61),(1096,.87),
            (1105,.51),(1113,.17),(1119,.11),(1128,.05)]
    pose('Gather the brow and cheek',side*(-1.85*brow+1.34*nose),
         (-.6*brow-.68*cheek+.24*ridge)*phase,(.81*cheek+.74*ridge-.69*brow)*phase,
         [(f+(0 if east else 2),v) for f,v in strain])
    # The corners draw in as the lips press together. No mouth cavity or
    # externally driven lip sync is required for the silent performance.
    lips=bell(a,0.,23.)*bell(z,31.,11.)
    chin=bell(a,0.,24.)*bell(z,15.,11.)
    pose('Press lips',-side*lips*1.29,-lips*1.34-.9*chin,
         -1.43*lips*np.tanh((z-28.)/5.)+1.16*chin,
         [(f-(0 if east else 4),v) for f,v in
          [(985,.16),(1002,.42),(1012,.9),(1024,.08),(1036,.63),(1053,.15),
           (1061,.48),(1070,.66),(1095,.71),(1109,.26),(1117,.01),(1128,.21)]])


def brow_arch(tree,pts,faces,uv,slots,rng,seed):
    """Short inner bristles turn outwards and meet at the thinner tail."""
    t=np.linspace(0.,1.,10 if seed==141 else 7)
    for side in (-1.,1.):
        for _ in range(512):
            u=rng.beta(1.86,2.27)
            x=side*(.009+.042*u)
            z=.1206+.0041*np.sin(np.pi*u)-.0029*u
            z+=.00083*side*np.sin(seed*2.5)+.0016*np.cos(.46*seed)
            row=rng.normal(0.,.00175)*(.76+.36*np.sin(np.pi*u))
            if seed==141:
                row=.00431*np.tanh(row/.00412)
            z+=row
            dx=side*rng.uniform(.00255,.0056)*(.36+.64*soft((u+.025)/.30))
            dz=.00261-.00412*u-.51*row+rng.normal(.0,.00071)
            arc=rng.uniform(-.00011,.00047)
            if seed==141:
                # The short inner bristles rise first. Long hairs from
                # the upper row comb down over the body of the brow.
                dz-=.00038*soft((u-.33)/.23)+.065*row
                arc+=.00043*soft((.45-u)/.29)-.00025*soft((row+.0012)/.0028)
                inner=soft((.24-u)/.2)
                dx*=1.14-(.48+.13*np.sin(4790.*row+u*107.))*inner
                dz*=1.-.14*inner*(1.+np.cos(4296.*row-.81*side))
            x=x+dx*t**(1.+.24*soft((.48-u)/.40))
            z=z+dz*t+arc*np.sin(np.pi*t)
            contacts=[tree.ray_cast((a,-.154,h),(0.,1.,0.))[0] for a,h in zip(x,z)]
            if any(p is None for p in contacts):
                continue
            path=np.asarray(contacts,float)
            lift=rng.uniform(.00023,.00062)*np.sin(t*np.pi)
            tip=rng.uniform(.00023,.00063)*t
            if seed==141:
                # Short inner hairs lie close to the skin. A steep rise
                # would cast a long diagonal shadow from every root.
                slope=.29+.39*soft((u-.12)/.54)
                path[:,1]+=.000073-tip*(slope+.14)-slope*lift
            else:
                path[:,1]+=.00011-tip-lift
            diameter=rng.uniform(.000054,.000109)
            if seed==141:
                diameter*=.88-.18*soft((abs(row)-.0016)/.0023)
            fibre(pts,faces,uv,slots,path,diameter*.5,rng.uniform(.0,.99))


def shaved_hair(tree,pts,faces,uv,slots,rng):
    """Short individual roots above the lip, on the chin and the jaw."""
    for location,count in enumerate((562,378,407,421)):
        for _ in range(count):
            side=rng.choice((-1.,1.))
            if location==0:
                a=20.5*rng.beta(1.29,1.68)
                z=35.6-.35*max(0.,a-7.)+11.9*rng.beta(1.66,1.49)
            elif location==1:
                a=rng.uniform(.0,25.)
                z=rng.uniform(-4.,16.5)-.13*a
            elif location==2:
                a=rng.uniform(24.,53.)
                z=rng.uniform(3.5,35.)+.61*(a-24.)
            else:
                a=rng.uniform(.0,34.)
                y=-rng.uniform(49.,78.)+.24*a
            if location==3:
                hit=tree.ray_cast((.001*a*side,.001*y,-.094),(0.,0.,1.))
                if not hit[0] or hit[0].z>.002:
                    continue
            else:
                hit=tree.ray_cast((.001*a*side,-.144,.001*z),(0.,1.,0.))
            if not hit[0] or hit[0].y>-.042:
                continue
            normal=np.array(hit[1])
            if normal[2 if location==3 else 1]>0.:
                normal=-normal
            # Across the turn of the jaw the skin quads are less
            # planar. Seat the short bristles below either diagonal.
            depth=.000047
            if location==2:
                depth+=.000054*soft((a-40.)/6.)*bell(z,18.,8.)
            root=np.array(hit[0])-depth*normal
            lean=np.array([side*rng.uniform(-.18,.62),.0,-rng.uniform(.46,1.)])
            if location==3:
                lean[1:]=rng.uniform(.39,.82),-.31
            h=rng.uniform(.00019,.00049)
            mid=root+h*(.42*normal+.3*lean)
            tip=root+h*(.68*normal+.79*lean)
            fibre(pts,faces,uv,slots,np.stack((root,mid,tip)),
                  rng.uniform(.000018,.000041 if location==0 else .000036),rng.uniform(.24,.98))


def cheek_down(tree,pts,faces,uv,slots,rng):
    """Fine tapered hairs on the temples, beside each ear and on the jaw."""
    for side in (-1.,1.):
        for _ in range(1172):
            z=rng.uniform(.019,.131)
            turn=rng.uniform(.582,1.49)
            probe=np.array((side*np.sin(turn),-np.cos(turn),0.))
            origin=.148*probe+np.array((0.,-.011,z))
            point,normal,_,_=tree.ray_cast(origin,-probe)
            if not point or point.y>-.021 or abs(point.x)<.036:
                continue
            if z>.083 and abs(point.x)<.049:
                continue
            n=np.asarray(normal)
            if n@probe<0.:
                n=-n
            root=np.asarray(point)-.000025*n
            lean=np.array((side*rng.uniform(-.16,.58),rng.uniform(-.39,.44),-1.))
            lean-=n*(n@lean)
            lean/=max(.1,np.linalg.norm(lean))
            length=rng.uniform(.00037,.00155)*(.9+.19*np.sin(94.*z+turn))
            lift=rng.uniform(.22,.61)
            middle=root+length*(.58*lift*n+.37*lean)
            end=root+length*(.74*lift*n+.93*lean)
            fibre(pts,faces,uv,slots,np.stack((root,middle,end)),
                  rng.uniform(.000008,.000019),rng.random(),slot=9)


def brows(tree,pts,faces,uv,slots,female,seed):
    """Tapered strands painted along the actual supraorbital ridge.
    The roots stand below the surface, following the head's step keys.
    """
    rng=np.random.default_rng(seed+2421)
    if seed in (69,74,138,141,146,172,173):
        brow_arch(tree,pts,faces,uv,slots,rng,seed)
        if seed==141:
            shaved_hair(tree,pts,faces,uv,slots,rng)
            cheek_down(tree,pts,faces,uv,slots,rng)
        return
    sign=np.sin(seed*2.5)
    for side in (-1,1):
        for _ in range(145 if female else 194):
            u=rng.triangular(0.,.32,1.)
            x=side*(.009+.042*u)
            z=.119+(.0055 if female else .0041)*np.sin(np.pi*u)
            z+=.00083*side*sign-.0014*u+.0016*np.cos(.46*seed)
            z+=rng.normal(0.,(.00126 if female else .00173)*(.49+.64*np.sin(np.pi*u)))
            dx=side*rng.uniform(.0021,.0053)
            dz=rng.normal(.00235-.0043*u,.00096)
            a=tree.ray_cast((x,-.154,z),(0,1,0))[0]
            b=tree.ray_cast((x+dx,-.154,z+dz),(0,1,0))[0]
            if a is None or b is None or abs(a.y-b.y)>.008:
                continue
            w=rng.uniform(.000071,.000148)
            i=len(pts)
            pts.extend([(x,a.y+.000083,z-w),(x,a.y+.000083,z+w),
                        (x+.42*dx,(a.y+b.y)/2-.00091,z+.6*dz-.76*w),
                        (x+.42*dx,(a.y+b.y)/2-.00091,z+.6*dz+.76*w),
                        (x+dx,b.y-.00061,z+dz)])
            faces.extend([(i,i+2,i+3,i+1)[::side],(i+2,i+4,i+3)[::side]])
            slots.extend([4,4])
            uv.extend([(0.,0.)]*7)
