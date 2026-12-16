"""Skin, eyes and swept hair for the shoulder-pole carrier on the wharf."""
import numpy as np

from face_relief import bell, soft, eyes
import clerk_expression
import groom
import portraits


def porter_face(g,actor,chin,L,F,Z,skin):
    """Set a continuous HM08 throat into the angled, open stand collar."""
    pts,faces,uv,slots,blink=portraits.head(False,.40,177,loaded=True)
    end=max(max(row) for row,slot in zip(faces,slots) if slot==0)+1
    ids=np.unique([i for row,slot in zip(faces,slots) if 1<=slot<=3 for i in row])
    pts[ids]=eyes(pts,ids,.083,.012)
    x,y,z=pts.T.copy()
    # The yoke pushes one shoulder up. The collar lies behind the chin
    # and inclines towards the back of the neck. Sink the lower edge of
    # the same skin inside the turned band while keeping the chin clear.
    shoulder=soft((.02-z)/.056)*soft((y+.067)/.036)
    lean=.0159+.008*soft((-.033-z)/.035)
    taper=soft((.013-z)/.057)
    upper=bell(z,-.038,.024)
    pts[:,0]-=shoulder*(.0018+(.154+.095*upper)*x*taper)
    pts[:,1]+=shoulder*(lean-(.124+.087*upper)*(y-.022)*taper)
    pts[:,2]-=.018*soft((-.041-z)/.028)
    # Gentle asymmetric tension on the lip, tapering continuously back
    # towards the corners, with a smaller gap at the raised corner.
    side=np.tanh(x/.009)
    mouth=soft((-y-.069)/.011)*bell(z,.0267,.0095)
    middle=bell(x,.002,.0134)
    corners=bell(np.abs(x),.019,.008)
    pts[:,2]+=mouth*(.00104*corners*side-.00064*middle+.00041*bell(x,-.009,.005))
    pts[:,2]-=.00133*mouth*corners*np.tanh((z-.0267+.00051*side)/.0014)
    pts[:,1]-=.00054*mouth*middle*bell(z,.023,.004)
    pts,blink,fibres,widths,anchors=groom.scalp(pts,faces,uv,slots,blink,177,False,True,True,carrier=True)
    basis=np.array([L,-F,Z])
    start=len(g.p)
    g.p.extend((pts@basis+chin).tolist())
    colors=[('skin',skin),('skin','827065'),('skin','382416'),('skin','130d0b'),
            ('dark','31251e'),('dark','29211b')]
    for row,slot in zip(faces,slots):
        g.f.append(tuple(start+i for i in row))
        g.c.append(colors[slot])
    actor['porter_skin']=(start,start+end)
    actor['porter_chin']=tuple(chin)
    actor['porter_eyes']=(int(start+ids.min()),int(start+ids.max()+1))
    # Hue changes across the lips, cheek and helix follow the mesh. They
    # share the arm and neck material, including its bound photographic grain.
    x,y,z=pts[:end].T*1000.
    a=np.abs(x)
    front=soft((-y-58.)/24.)
    lip=bell(z,27.5+.0031*x*x,5.9)*bell(x,0.,18.1)*front
    ear=bell(a,80.,8.)*bell(y,11.,10.)*bell(z,91.,19.)
    flush=bell(a,37.,19.)*bell(z,74.,17.)*front+.54*ear
    jaw=bell(z,16.,17.)*soft((-y-35.)/26.)+.61*bell(z,43.,7.)*bell(x,0.,19.)*front
    socket=bell(a,30.,15.)*bell(z,101.,12.)*front
    tint=np.frombuffer(bytes.fromhex(skin),dtype='u1')
    gain=tint+np.column_stack((6.*flush+8.*lip,-12.*lip-3.*flush,-4.*lip-2.*flush))
    gain-=np.array((13.,8.,4.))*(.8*jaw+.68*socket)[:,None]
    for j,col in enumerate(np.clip(gain,0.,255.).astype('u1')):
        g.pigment[start+j]=tuple(col)
    _strands(g,fibres,widths,basis,chin)
    return pts,blink,start+ids,[start+a for a in anchors]


def bind_porter(obj,points,blink,eyes,anchors):
    """Use the carried head's own moving basis, leaving the gait intact."""
    start,end=obj['porter_skin']
    local=np.zeros((len(obj.data.vertices),3))
    offset=np.zeros_like(local)
    local[start:start+len(points)]=points
    offset[start:start+len(points)]=blink
    clerk_expression.bind(obj,local,offset,eyes,end,anchors)
    z=local[start:end,2]
    skin=np.zeros(len(local),'f')
    skin[start:end]=.54*soft((z+.068)/.098)
    skin[eyes]=.92
    obj.data.attributes.new('Face pigment','FLOAT','POINT').data.foreach_set('value',skin)
    wet=np.zeros(len(local),'f')
    wet[eyes]=1.
    x,y,z=local[start:end].T
    wet[start:end]=.32*bell(x,0.,.013)*bell(z,.023,.0027)*soft((-y-.077)/.008)
    obj.data.attributes.new('Eye moisture','FLOAT','POINT').data.foreach_set('value',wet)


def surface(source):
    """Preserve the same skin shader on the porter's arms and hands."""
    mat=source.copy()
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    link=nt.links.new

    def node(kind,label,x,y):
        n=nt.nodes.new('ShaderNode'+kind)
        n.location=x,y
        n.label=label
        return n

    signal=node('Attribute','Face pigment',-710,1550)
    signal.attribute_name='Face pigment'
    tint=node('VertexColor','Skin and iris',-710,1280)
    tint.layer_name='Tint'
    soft_tone=node('MixRGB','Face in shade',-430,1450)
    soft_tone.blend_type='MULTIPLY'
    soft_tone.inputs[0].default_value=1.
    soft_tone.inputs[2].default_value=(.901,.925,.934,1.)
    link(tint.outputs[0],soft_tone.inputs[1])
    colour=bs.inputs['Base Color']
    finish=node('MixRGB','Local skin variation',-183,1270)
    link(signal.outputs['Fac'],finish.inputs[0])
    link(colour.links[0].from_socket,finish.inputs[1])
    link(soft_tone.outputs[0],finish.inputs[2])
    link(finish.outputs[0],colour)
    wet=node('Attribute','Eye moisture',-434,1030)
    wet.attribute_name='Eye moisture'
    for i,(label,minimum) in enumerate((('Roughness',.113),('Subsurface Weight',.022))):
        socket=bs.inputs[label]
        mix=node('MixRGB',label,-130,994-209*i)
        link(wet.outputs['Fac'],mix.inputs[0])
        if socket.is_linked:
            link(socket.links[0].from_socket,mix.inputs[1])
        else:
            mix.inputs[1].default_value=(socket.default_value,)*3+(1.,)
        mix.inputs[2].default_value=(minimum,)*3+(1.,)
        link(mix.outputs[0],socket)
    return mat


def _strands(g,fibres,widths,basis,chin):
    """Swept, tapered strands share the same absolute gait keys as the scalp."""
    p=fibres.reshape(-1,8,3)
    radius=widths.reshape(-1,8)
    # Use the short sideburns and nape, thinning only the strands inside
    # the straw hat. The top of the cap remains continuous beneath it.
    low=p[:,:,2].min(1)
    sample=(np.arange(len(p))%6==0)&(low<.171)
    fringe=(low<.069)|((low<.131)&(p[:,0,1]<-.018)&(np.abs(p[:,0,0])>.052))
    sample|=fringe&(np.arange(len(p))%3==1)
    sample|=(low<.049)|((low<.108)&(p[:,0,1]<-.018))
    p=p[sample][:,[0,2,4,6,7]]
    radius=radius[sample][:,[0,2,4,6,7]]*1.37
    tangent=np.gradient(p,axis=1)
    tangent/=np.maximum(1.e-10,np.linalg.norm(tangent,axis=2,keepdims=True))
    normal=np.cross(tangent,p-np.array((0.,-.005,.123)))
    normal/=np.maximum(1.e-10,np.linalg.norm(normal,axis=2,keepdims=True))
    lateral=np.cross(tangent,normal)
    angles=np.arange(3)*2.*np.pi/3.
    direction=normal[:,:,None,:]*np.cos(angles)[:,None]+lateral[:,:,None,:]*np.sin(angles)[:,None]
    shell=p[:,:,None,:]+radius[:,:,None,None]*direction
    start=len(g.p)
    g.p.extend((shell.reshape(-1,3)@basis+chin).tolist())
    indices=np.arange(len(p)*15).reshape(-1,5,3)+start
    a=indices[:,:-1]
    b=indices[:,1:]
    rows=np.stack((a,np.roll(a,-1,2),np.roll(b,-1,2),b),axis=-1)
    g.f.extend(rows.reshape(-1,4).tolist())
    shades=('221b16','302620','181512','3d2c21','29221c')
    for j in range(len(p)):
        g.c.extend([('dark',shades[(j*37)%len(shades)])]*12)
