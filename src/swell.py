"""Bounded travelling swells for the berth. Metres and seconds.

The datum and displacement bound are also used by clearance.py, which
runs outside Blender. No handlers, Python drivers or external cache.
"""
from math import tau, sin, cos, sqrt
import numpy as np

DATUM=-1.65
# amplitude, wavelength, bearing in radians, phase offset
WAVES=((.018,7.82,1.16,2.13),(.014,5.72,1.82,.54),
       (.009,3.28,2.55,1.33),(.006,2.21,.75,5.11))
# Per-pair phase weights lie on the unit circle or a chord of it. Each
# envelope is in [0,1], so the sum bounds all frames and all subframes.
LIMIT=sum(w[0] for w in WAVES)
REFLECTION_RANGE=2.36


def grid():
    # Preserve the far horizon. Concentrate samples in the camera-facing
    # arm of the harbour. The final rows fade smoothly into the outer water.
    u=np.r_[-7600.,-520.,-300.,np.arange(-245.,246.,.4),300.,520.,7600.]
    v=np.r_[-7600.,-480.,-287.,np.arange(-219.,-164.,.66),
            np.arange(-164.,-56.,.244),-50.,0.,7600.]
    x,y=np.meshgrid(u,v)
    xyz=np.zeros((x.size,3),'f')
    xyz[:,:2]=np.column_stack((x.ravel(),y.ravel()))
    i=np.arange(x.size,dtype='i').reshape(x.shape)[:-1,:-1].ravel()
    quads=(i[:,None]+np.array([0,1,len(u)+1,len(u)],'i')).ravel()
    return xyz,quads


def shapes(vertices,index,signed=None):
    amplitude,length,angle,bias=WAVES[index]
    x,y=vertices[:,0],vertices[:,1]
    zone=(np.clip((245.-abs(x))*.03125,0.,1.)*np.clip((y+218.)*.02,0.,1.)
          *np.clip((-y-56.)*.16667,0.,1.))
    field=(.735+.146*np.cos(.096*x-.189*y+bias)+.119*np.sin(.178*x+.081*y-bias))
    k=tau/length
    phase=(k*(cos(angle)*x+sin(angle)*y)+bias+.71*np.sin(.121*x-.224*y+bias)
           +.39*np.cos(.072*x+.215*y-bias))
    scale=zone*field*amplitude
    rise,fall=scale*np.sin(phase),-scale*np.cos(phase)
    if signed is None:return rise,fall
    # The moorings return part of the long waves towards the basin.
    # Two shorter, oblique components disturb the otherwise straight
    # reflection of the paint. Blend phasors, never phase angles. Each
    # pair stays within its original amplitude at every vertex.
    use=abs(signed)<REFLECTION_RANGE
    d=abs(signed[use])
    u,v=x[use],y[use]
    contact=np.clip((REFLECTION_RANGE-d)/2.16,0.,1.)
    contact*=np.clip((-65.036-v)*1.3,0.,1.)
    contact=contact**2*(3.-2.*contact)
    source=phase[use]
    if index<2:
        back=source+2.*k*abs(sin(angle))*signed[use]
        back+=1.326*np.sin(2.68*u-.87*v+bias)+.705*np.cos(3.68*u+.621*v-bias)
        amount=.662*contact
    else:
        cross,wavelength=((-.344,2.193) if index==2 else (2.793,1.614))
        back=tau/wavelength*(cos(cross)*u+sin(cross)*v)+bias
        back+=.689*np.sin(.839*u-1.17*v+bias)+.492*np.cos(1.419*u+.411*v-bias)
        amount=.879*contact
    rise[use]=(1.-amount)*rise[use]+amplitude*amount*np.sin(back)
    fall[use]=(1.-amount)*fall[use]-amplitude*amount*np.cos(back)
    return rise,fall


def weights(index,frame,fps):
    omega=sqrt(9.81*tau/WAVES[index][1])
    t=frame*omega/fps
    return cos(t),sin(t)


def keyframes(scene,obj,vertices,signed):
    obj['wave_limit_m']=LIMIT
    obj['datum_m']=DATUM
    obj.shape_key_add(name='Basis',from_mix=False)
    keys=obj.data.shape_keys
    keys.name='泊地・風浪'
    keys.use_relative=True
    fps=scene.render.fps/scene.render.fps_base
    coordinates=vertices.copy()
    for i in range(len(WAVES)):
        for j,dz in enumerate(shapes(vertices,i,signed)):
            key=obj.shape_key_add(name=f'波列 {i+1}・{"正弦" if not j else "餘弦"}',from_mix=False)
            key.slider_min=-1.
            key.slider_max=1.
            coordinates[:,2]=dz
            key.data.foreach_set('co',coordinates.ravel())
            for frame in range(-3,scene.frame_end+6,3):
                key.value=weights(i,frame,fps)[j]
                key.keyframe_insert('value',frame=frame)
    data=keys.animation_data
    curves=data.action.layers[0].strips[0].channelbag(data.action_slot).fcurves
    assert len(curves)==2*len(WAVES)
    for curve in curves:
        for p in curve.keyframe_points:p.interpolation='LINEAR'
        curve.update()
