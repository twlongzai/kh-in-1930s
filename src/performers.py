"""Takao 1930 • baked, directly editable per-person performances.

Motion is generated relative to measured anatomical locations in the original
ported scene. Each person has one continuous mesh with disjoint garment shells.
Relative morph poses share the fitted garment mesh, accessories and face topology.
No runtime handlers, simulation caches or drivers are needed to play the result.
"""
import bpy, json, math
import numpy as np
import street_cloth
from math import pi,sin,cos,sqrt,atan2
TAU=2*pi
# street shot. Paths above the harbour are in metres, frames in the original shot clock.
# (midpoint frame, x, y, heading around Z in degrees from -Y, m/s, gait cycle in frames, first, last)
routes={
66:(288,-31.0,1.93,89,1.01,27,152,384),
67:(288,-28.6,-2.08,89,1.24,24,145,384),
68:(288,-24.4,-3.47,-90,1.18,25,145,384),
69:(288,-24.1,3.30,-89,1.15,25,152,384),
71:(288,-16.3,-2.45,-90,.97,26,132,384),
72:(288,-12.5,2.12,-92,1.014,27,142,384),
75:(288,-6.2,-1.41,-88,1.3,23,150,384),
76:(288,-1.5,-3.46,91,1.11,23,148,384),
78:(288,-.3,.36,-9,.99,27,186,380),
80:(468,10.18,4.04,-87,.73,26,385,552),
81:(468,16.98,2.99,91.5,1.19,25,310,552),
82:(468,15.1,-3.04,88,1.26,24,292,552),
83:(492,24.7,-2.16,93,1.1,26,298,552),
84:(468,23.73,1.73,-89,1.075,26,310,552),
85:(468,31.1,3.18,90,.94,27,261,552),
86:(468,34.5,-3.34,-90,1.21,24,260,552),
87:(468,41.1,1.18,-89,1.03,27,256,552),
90:(468,77.43,2.66,-90,1.16,26,254,552),
136:(649,-60.8,-14,4,1.04,25,528,744),
137:(649,-67.84,-10.,180,1.08,27,551,744),
138:(649,-69.1,-2.,-1,1.11,25,528,744),
139:(649,-60.42,6.1,183,1.08,27,524,744),
# Keep the northbound case on the shop side and let the clerk pass
# on the open road at f737. Their outward paths must both stay in view.
140:(649,-67.74,5.9,179,.995,28,525,744),
141:(649,-66.39,14.0,1.2,1.22,25,524,744),
143:(649,-68.56,24.1,181,1.05,24,540,744),
144:(649,-65.94,32.27,2,1.07,27,528,744),
145:(649,-60.75,49.5,179,.964,28,524,864),
146:(649,-69.4,49.5,2,1.03,27,523,864),
# Continue north of the avenue during both street shots. Preserve the
# stride phase at the cut by starting a whole number of cycles earlier.
147:(804,-68.3,59.6,-1,1.12,26,536,864),
148:(804,-61.5,73.8,177,1.08,27,535,864),
170:(924,-134.1,-.89,-90,1.03,25,842,984),
171:(924,-128.9,-2.38,89,1.15,25,843,984),
175:(804,-69.12,71.9,0,.716,26,524,864),
176:(804,-70.44,77.1,182.35,1.13,26,531,864),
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
def perform(p,regions,d,phase,travel,chin):
    source=p;out=p.copy()
    seed=d['seed'];carrier=d['carrier'];skirt=d['skirt'];walking=travel>0
    hip=d['hip'];sh=d['sh'];lean=d['lean'];h0=np.array((d['shift'],0.,hip))
    theta=phase*TAU
    if walking:
        sway=.033*sin(theta-.32)
        # Level the pelvis over the supporting leg. Remove the excess
        # flexion inherited from the originally staggered standing feet.
        relief=(.0065 if skirt else .0119)+.72*min(.011,d['stride']**2*.51)
        rise=-.027-.018*cos(2*theta-.35)+relief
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
    resting=d.get('resting_side',0)
    if resting:
        # Weight settles over one foot while the other knee relaxes.
        # The upper back turns a little later than the pelvis.
        sway+=resting*(.021+.009*sin(theta-.91))
        tilt+=resting*(.036+.014*cos(theta+.21))
        yaw+=resting*(.052+.034*sin(theta-.63))
        rise-=.0041+.0027*cos(theta+.29)
        breath+=.0031*sin(theta+.53)
        turn-=resting*.031
    tr=np.array((sway,bounce,rise));h1=h0+tr
    torso=rz(yaw)@ry(-tilt*.53)@rx(.021*sin(theta+.2) if walking else .011*cos(theta))
    strolling=walking and d['role']=='merchant' and seed%2==0
    if strolling:
        # Lean forward slightly over the supporting foot. The near
        # shoulder rises a fraction later as the opposite leg plants.
        incline=.052+.012*sin(theta-.45)+.009*cos(2.*theta+.69)
        torso=torso@rx(incline)@ry(.016*sin(theta+.47))
        turn+=.021*cos(theta-.37)
        look-=.015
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
    if skirt:
        drape=ease((hip-z)/.30)
        # Keep an open hem and track the fabric over the supporting knee.
        # The closing panel must follow the actual shin, not a phase estimate.
        b[:,2]+=drape*.013*np.sin(2*theta+body[:,0]*9)
        b[:,0]+=drape*.009*sin(theta-.42)
        b[:,1]-=drape*.009*np.cos(36*body[:,0]-.39*sin(theta))
    if walking and not skirt:
        # A jacket's free tails follow the hip turn one phase later.
        edge=ease((hip+.155-z)/.154)
        back=ease((body[:,1]+.032)/.116)
        flick=(.0061*sin(theta-.85)+.0023*cos(2*theta+.3))*edge*back
        b[:,1]+=flick*np.tanh(11.*body[:,0])
        b[:,2]+=edge*.0043*np.sin(12.*body[:,0]-theta-.51)
    setpart('body',b)
    head=upright(chin)+[0,0,breath]
    trot=rz(turn+d.get('head_yaw',0.))@rx(look)@ry(tilt*.38)@torso
    setpart('head',(get('head')-chin)@trot.T+head)
    neck=get('neck');a=upright(neck)
    a[:,2]+=breath
    setpart('neck',a)
    if carrier:
        # The pole stays on the shoulder. Small delayed motion at the sling ends.
        q=get('cargo');A=np.array((.137,lean,sh+.046));B=upright(A)+[0,0,breath]
        yoke_rotation=rz(yaw*.65)@rx(.019*sin(theta-.93))
        def yoke_pose(points):
            q=(points-A_pole)@yoke_rotation.T+B_pole
            q[...,2]+=.013*sin(2*theta-1.18)*ease(np.abs(points[...,1]-lean)/.86)
            return q
        A_pole,B_pole=A,B
        c=yoke_pose(q)
        t=ease((A[2]-q[:,2]-.062)/.72)
        c[:,1]+=t*.047*sin(2*theta-.59)
        c[:,0]+=t*.028*sin(theta-1.18)
        setpart('cargo',c)
    knees=[]
    for s in (-1,1):
        side=str(s);k='foot'+side
        ref=d[k];a=np.array(ref['ankle']);b=np.array(ref['knee']);c=np.array(ref['pelvis'])
        C=h1+(c-h0)@(rz(-yaw)@ry(tilt)).T
        if walking:
            y,z,angle=footpose(phase+(0 if s==1 else .5),travel)
            if not skirt:
                swing=(phase+(0 if s==1 else .5))%1.
                if swing>.59:
                    z-=.0165*sin(pi*(swing-.59)/.41)**2
            if skirt:
                u=(phase+(0 if s==1 else .5))%1.
                if u>.59:
                    z-=.022*sin(pi*(u-.59)/.41)**2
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
        if not walking:
            B=b+(C-c)*.39
            if resting:
                B[1]+=(.013 if s==resting else -.013-.006*sin(theta+.1))
                B[0]+=.006*resting
        knees.append(B)
        if skirt:
            rest=get(k)
            q=q if walking else rest
            weight=ease((rest[:,2]-.073)/.031)[:,None]
            upper=move_segment(rest,a,b,A,B)
            setpart(k,q+weight*(upper-q))
        if walking and d['manual']:
            rest=get(k)
            blend=ease((rest[:,2]-.073)/.033)[:,None]
            ankle=move_segment(rest,a,b,A,B)
            setpart(k,q+blend*(ankle-q))
        # Share knee rotation across the two overlapping sections of cloth.
        # Reduce the fold on the inner side of the knee without opening a gap.
        for limb in (['shin'] if skirt else ['shin','thigh']):
            line=get(limb+side)
            w=ease(((line-b)@unit(c-a)+.103)/.206)[:,None]
            bend=(1.-w)*move_segment(line,a,b,A,B)+w*move_segment(line,b,c,B,C)
            if not skirt:
                street_cloth.pressure(bend,A,B,C,s,"leg")
                if limb=='thigh':
                    # Blend leg swing into one folded waistband. Use the
                    # common rest height, including at the crotch seam.
                    # Distribute hip rotation across the whole seat. The
                    # pelvis still advects the waistband and inside seam.
                    tuck=ease((line[:,2]-hip+.292)/.239)[:,None]
                    waist=(line-h0)@(rz(-yaw)@ry(tilt)).T+h1
                    bend=bend*(1.-tuck)+waist*tuck
            setpart(limb+side,bend)
        arm=d['arm'+side];a=np.array(arm['shoulder']);b=np.array(arm['elbow']);c=np.array(arm['wrist'])
        A=upright(a)+[0,0,breath]
        hands='hand'+side
        bent=d['role']=='police' or d['role']=='kimono' or (s==-1 and ((seed%4==1 and not carrier and d['role']!='lady') or d['role']=='merchant' and seed%2))
        if d['manual']:bent=False
        bag=s==1 and d['bag']
        if arm['holding'] or bent or not walking:
            B=upright(b)+[0,0,breath]
            C=upright(c)+[0,0,breath]
            if not arm['holding']:
                C+=np.array((0,.010*sin(theta+.82),.009*cos(theta-.23)))
                if not walking and d.get('quay') and d['manual']:
                    # Let attention turn the torso. The hand lags behind
                    # the shoulder with an uneven response in each arm.
                    reach=.5+.5*sin(theta+seed*1.8+.74*s)
                    C[1]-=.054*reach
                    C[2]+=.023*reach
                    B[1]+=.015*reach
                if d['role']=='kimono':
                    C+=np.array((s*.015,-.011*s,.024*s))
            else:
                from grasp import pole_frame
                forward,_,dorsal=pole_frame((0.,-1.,0.))
                c=street_cloth.yoke_origin(d)-.068*forward+.032*dorsal
                C=yoke_pose(c)
        else:
            swing=s*cos(theta-.15)
            alpha=(.155 if bag else .365)*swing+.046
            beta=(.137 if bag else .306)*swing-(.142 if bag else .32)
            if d['role'] in street_cloth.SUITS and not bag:
                # Keep the inside elbow slightly flexed. The forearms
                # pass close to the hip, opening as the hand comes ahead.
                flex=.5-.5*swing
                alpha+=.032*sin(theta*2.+.2)+.042*s
                beta-=.062*flex+.036*s
                B=A+rx(alpha)@np.array((s*(.048-.004*flex),.011,-.26))
                C=B+rx(beta)@np.array((s*(.012-.018*flex),.007,-.236))
            else:
                B=A+rx(alpha)@np.array((.061*s,.01,-.26))
                C=B+rx(beta)@np.array((s*(.033 if bag else .026),.004,-.236))
        if not (arm['holding'] or bag):
            # The hand follows the outside of the hip during the middle
            # of the swing. Guide the elbow away from the ribcage too.
            if d['role']=='police':
                B+=np.array([s*.008,.011,.003*s])
                C+=np.array([s*.058,.071-.018*s,.034*s])
            elif d['role']=='merchant' and bent:
                B[1]+=.009
                C[1]+=.067
            elif d['role']=='kimono':
                C[1]-=.039
                B[1]-=.014
            elif not bent:
                width=.052 if skirt else .041 if not d['manual'] else .012
                sweep=(.68+.32*cos(theta*2-.41)) if walking else .96
                C[0]+=s*width*(.67+.33*sweep)
                B[0]+=s*width*.33
                if d['role'] in street_cloth.SUITS:
                    # As the hand passes the coat it follows the hip. On
                    # the forward arc the elbow falls back by the ribs
                    # and the forearm swings slightly across the body.
                    forward=.5-.5*s*cos(theta-.15) if walking else .46+.31*s
                    grace=sin(seed*.47+s*.88)
                    B[0]-=s*(.008+.007*forward+.0021*grace)
                    if walking and seed==3474:
                        # The elbow comes back towards the ribs. The
                        # wrist continues along the existing walking arc.
                        B[0]-=s*(.0146+.0047*forward)
                    C[0]-=s*(.009+.026*forward**3+.006*grace)
                    if s<0 and d['bag']:
                        # On the unloaded side the palm passes the thigh
                        # as the body counterbalances the carried bag.
                        C[0]-=.007
                    if s==1 and seed%4==1:
                        # The ledger weights the other hand and the pelvis
                        # rotates towards this trailing palm.
                        C[0]+=.022
                    C[1]-=.011*s+.027*forward**2
                    C[2]+=.013*forward*forward-.004*s
                if d['role']=='lady' and not walking and s<0:
                    C[1]-=.048
        if strolling and not bent and not bag:
            # Curl the elbow inward as the wrist passes the hip, then
            # turn the forearm a little across the line of travel.
            sweep=s*cos(theta-.15)
            reach=.5-.5*sweep
            elbow=rx(.294*sweep+.079+.021*s)
            wrist=rx(.252*sweep-.37-.036*s)
            B=A+torso@elbow@np.array((s*(.054-.008*reach),.009,-.256))
            C=B+torso@wrist@np.array((s*(.039-.039*reach**2+.015*(s>0)*(1.-.49*reach)),.004,-.234))
        if resting and not bag:
            # An idle reach and release, with a little lag at the wrist.
            # Rotate the upper and lower arm about their own pivots. The
            # elbow opens as the hand drops to the outside of the thigh.
            if s<0:
                phase=theta-.094 if resting>0 else theta+1.87
                lift=(.5+.5*cos(phase))**2
                lag=(.5+.5*cos(phase-.29))**2
                if resting<0:
                    lift*=.44
                    lag*=.44
                upper=rx(.094+.151*lift+.043*cos(phase+.64))
                lower=rx(-.245-.762*lag+.058*sin(phase+.38))
                B=A+torso@upper@np.array((-.053-.012*lift,.006,-.252))
                C=B+torso@lower@np.array((-.029+.052*lag,-.009,-.235))
            else:
                B[1]+=.019*cos(theta+.84)
                C[1]+=.028+.024*cos(theta-.17)
                C[2]-=.008
        if bag:
            # Abduct the upper arm enough to clear the skirt and pocket.
            flank=(.071 if skirt and walking else .046 if skirt else .023)
            B[0]+=.57*flank
            C[0]+=flank
        if d.get('quay') and seed==959 and s==1:
            # Carry the right forearm ahead of the body with the palm
            # tilted up. Let the bent arm follow the step, with a small lag.
            angle=-.196+.121*cos(theta-.64)
            lift=-1.036+.137*cos(theta-.96)+.067*sin(2.*theta+.341)
            B=A+torso@rx(angle)@np.array([.060,.009,-.256])
            C=B+torso@rx(lift)@np.array([-.013,.009,-.238])
        if d.get('quay') and seed==4242 and s<0:
            # The man waiting on the track side holds one hand at his belt.
            B=A+torso@rx(.064+.023*cos(theta))@np.array([-.053,.014,-.261])
            C=B+torso@rx(-.793-.077*sin(theta+.8))@np.array([.024,.001,-.235])
        for k in ['arm'+side,'cuff'+side,'fore'+side]:
            if k not in regions or not len(regions[k]):continue
            # Blend the sleeve across the elbow, compressing inside the bend.
            q=get(k)
            w=ease(((q-b)@unit(c-a)+.072)/.144)[:,None]
            if d['manual'] or d['role']=='lady':
                w=np.ones_like(w) if k.startswith('fore') else np.zeros_like(w)
            cloth=(1-w)*move_segment(q,a,b,A,B)+w*move_segment(q,b,c,B,C)
            if not arm['holding'] and not ((d['manual'] or d['role']=='lady') and k.startswith('fore')):
                street_cloth.pressure(cloth,A,B,C,s,'arm')
            if s in d.get('joints',{}) and k.startswith('arm'):
                # Leave space for the seam to turn around the armpit.
                h=A[2]-cloth[:,2]
                # Let the jacket hang close to the ribs below the seam.
                # Keep the same cap ease while the elbow moves away from
                # the torso, then use the width of the actual garment.
                wt=ease((.278-h)/.119)
                opening=(cloth-h1)@torso
                side_x=s*opening[:,0]
                outer=.181+.002*np.sin(31*h-3*opening[:,1])
                if d['role'] in street_cloth.SUITS:
                    outer-=.0017
                    if seed==3474:
                        # Keep the relaxed jacket close to the ribcage.
                        # A moving crease leaves room behind the arm.
                        outer-=.0088+.0019*s*np.sin(theta-.53)
                press=outer-side_x
                cap=wt*.5*(press+np.hypot(press,.018))
                side_z,radius=d['flanks'][s]
                x=side_x+s*h0[0]
                floor=np.interp(opening[:,2]+hip-breath,side_z,radius)
                reach=np.clip((q-a)@unit(b-a),0.,.4)
                relax=ease((reach-.145)/.073)*ease((.351-reach)/.11)
                inner=.009*(1.-ease((x-.153)/.084))
                press=floor+.0043+inner-x
                meet=.5*(press+np.hypot(press,.009))-inner
                ease_x=cap+relax*(meet-cap)
                if arm['holding']:
                    # The elbow points forward of the chest. Continuing
                    # the armpit ease here would pull the entire sleeve
                    # outwards, exposing the inside of the upper arm.
                    ease_x*=1.-ease((reach-.117)/.032)
                cloth+=s*ease_x[:,None]*torso[:,0]
            setpart(k,cloth)
        if s in d.get('joints',{}):
            from tailoring import shoulder
            joint=d['joints'][s]
            edge,bridge=shoulder(out[joint[0]],out[joint[-1]],dict(shoulder=A,elbow=B),
                                 s,seed*.61,out[d['yokes'][s]],
                                 tailored=d['role'] in street_cloth.SUITS)
            out[joint[0]]=edge
            out[joint[1:-1]]=bridge
            if walking and d['role']=='clerk' and seed==3474:
                from tailoring import settle_coat
                centre=upright(np.array([0.,lean,sh]))+[0.,0.,breath]
                settle_coat(out,regions['body'],joint,regions['arm'+side],
                            centre,torso,s,s*cos(theta-.27))
        if arm['holding']:
            # One continuous arm turns from inside the sleeve through
            # the elbow. The carpus and all five fingers follow the pole.
            q=get(hands)
            w=ease(((q-b)@unit(c-a)+.062)/.134)[:,None]
            limb=(1.-w)*move_segment(q,a,b,A,B)+w*move_segment(q,b,c,B,C)
            track=ease(((q-b)@unit(c-b)-.037)/.086)[:,None]
            setpart(hands,limb+track*(yoke_pose(q)-limb))
        else:
            hand=get(hands)
            if walking and not bag and not bent:
                # Extend the fingers a little at the trailing end of the
                # arm swing. The palm, cuff and wrist stay on the forearm.
                axis=unit(np.array(d[hands])-c)
                reach=(hand-c)@axis
                weight=ease((reach-.045)/.066)
                flex=(.0054*s*sin(theta-.89)+.0018*sin(theta*2+.69))
                if d['role']=='clerk' and seed==3474:
                    from handmesh import swing_fingers
                    arm_scale=np.linalg.norm(C-B)/np.linalg.norm(c-b)
                    hand=swing_fingers(hand,s,theta,c,c-b,arm_scale)
                    weight*=.246
                hand=hand+np.column_stack((s*weight*flex,.42*weight*flex,
                                            weight*.0026*cos(theta-.31)))
            setpart(hands,move_segment(hand,b,c,B,C))
        if bag:
            # The load stays under the wrist. Rotate fingers, leather
            # roll and bag together while the forearm follows the elbow.
            handle=rx(sin(theta-.7)*(.061 if walking else .024))
            setpart('bag',(get('bag')-c)@handle.T+C)
            palm=get(hands)
            q=(palm-c)@handle.T+C
            t=ease((.099-(palm-c)@unit(b-c))/.076)[:,None]
            setpart(hands,out[regions[hands]]*(1.-t)+q*t)
    if skirt:
        ids=regions['body']
        panel=out[ids].copy()
        depth=panel[:,2]
        X=panel[:,0]
        # Estimate both leg centrelines by horizontal cuts through the
        # actual posed calf, including the bent knee and ankle roll.
        knots=np.linspace(.10,.590,26)
        left,right=[],[]
        for s in (-1,1):
            calf=out[regions['shin'+str(s)]]
            near=np.abs(calf[:,2,None]-knots[None,:])
            ring=np.exp(-np.square(near/.100))
            cy=(calf[:,1]@ring)/np.maximum(ring.sum(axis=0),1e-14)
            (left if s<0 else right).extend(np.interp(depth,knots,cy))
        left,right=np.array(left),np.array(right)
        middle=.5*(right+left)
        reach=.5*np.abs(right-left)
        # Bias each side towards its underlying leg; stretch both panels
        # where legs are furthest apart and blend out towards the hip.
        sweep=.5*(right-left)*np.tanh(13*X)
        y=body[:,1]
        roll=np.tanh(y*16.)
        kim=d['role']=='kimono'
        # A swinging hem trails the leading shin. Remove the abrupt
        # V-shaped bend at the knee by taking tension over a longer bias.
        hem=ease((.714-depth)/(.526 if kim else .39))
        waist=ease((hip+.076-depth)/.489)
        taper=.79+.21*hem
        panel[:,1]+=waist*taper*(.788*middle+.437*sweep+.686*reach*roll)
        panel[:,1]+=waist*(.032 if kim else .016)*roll
        # The wrap pulls up in front of a raised knee. Transfer tension
        # over the width of the thigh, never by snapping to a joint.
        front=ease((-y-.012)/.073)
        for kx,ky,kz in knees:
            pull=np.exp(-((X-kx)/.116)**2-((depth-kz-.013)/.189)**2)
            strain=ease((-ky-.013)/.192)
            panel[:,1]-=(.059 if kim else .018)*front*pull*strain
            panel[:,2]+=.009*front*pull*strain
        diagonal=np.sin(24*X+7.1*depth+.8*sin(theta))
        panel[:,1]+=hem*(.012*diagonal+.0127*sin(theta-.93))
        panel[:,2]+=hem*.0074*np.cos(15*X+theta-.4)
        m,n=d['skirt_grid']
        outline=panel[:m*n].reshape(m,n,3)
        # Smooth only along the warp and retain the uneven bottom edge.
        for _ in range(9):
            mid=.5*(outline[:-2,:,:2]+outline[2:,:,:2])
            outline[1:-1,:,:2]+=.438*(mid-outline[1:-1,:,:2])
        if d['role']=='kimono':
            # Let cloth follow a delayed lateral pull. The front panel
            # gathers over the shin; the rear edge trails behind the heel.
            hem=ease((.59-depth)/.465)
            panel[:,2]+=hem*(.008*np.sin(25*X+theta-.71)-.008*roll)
            panel[:,0]+=hem*.010*sin(theta-.93)
            panel[:,1]+=hem*.007*np.sin(26*X-theta-.19*np.sin(theta))
        if d['bag']:
            # Under a swinging bag the side panel is pulled inward.
            # Let the displaced fabric gather on the two long bias folds.
            load=ease((body[:,0]-.077)/.116)*ease((.783-depth)/.227)
            edges=np.sin(body[:,1]*31.+.79*theta+depth*5)
            panel[:,0]-=load*(.0254+.0029*edges)
            panel[:,1]+=.0105*load*edges
        setpart('body',panel)
    return out

def waiting_pose(d):
    """Shorten the formal stance of the two men beside the public offices."""
    import copy
    d=copy.deepcopy(d)
    if d['y']>-50:
        d['resting_side']=-1 if d['bag'] else 1
    # Both feet bear on the ground. The free arm hangs beside the coat.
    d['stride']=-.039 if d['bag'] else .031
    if d['y'] < -50:
        d['stride']=.046*sin(d['seed']*.46)
    for sign in (-1,1):
        side=str(sign)
        foot=d['foot'+side]
        foot['ankle'][1]=sign*d['stride']
        foot['knee'][1]=sign*d['stride']*.49-.028
        if d.get('resting_side') and sign!=d['resting_side']:
            foot['ankle'][1]-=.086
            foot['knee'][1]-=.067
        if sign==1 and d['bag']:
            continue
        arm=d['arm'+side]
        sx,sy,sz=arm['shoulder']
        elbow=[sx+sign*.047,sy+.029+.008*sign,sz-.263]
        wrist=[sx+sign*.067,sy-.039+.016*sign,sz-.489]
        if sign<0 and d.get('resting_side'):
            elbow=[sx-.059,sy+.039,sz-.249]
            wrist=[sx-.033,sy-.123,sz-.414]
        elif d.get('resting_side'):
            elbow=[sx+.059,sy+.047,sz-.258]
            wrist=[sx+.054,sy+.012,sz-.497]
        arm.update(elbow=elbow,wrist=wrist)
        d['hand'+side]=(np.array(elbow)*(-.18)+np.array(wrist)*1.18).tolist()
    return d


def attach(o,i,d):
    if i in (172,173) or (d['y']<-50 and i not in quay_routes
                         and d['role'] not in ('clerk','merchant')):
        d=waiting_pose(d)
    if d['y'] < -50:
        d['quay']=True
    mesh=o.data;nm=len(mesh.vertices)
    assert d['tris']==len(mesh.polygons),(i,d['tris'],len(mesh.polygons))
    ctr=np.array(o.location,dtype=float);x0=np.array([d['x'],d['y'],d['z']],float)
    z0=d['rot'];p=np.empty(nm*3,dtype='f')
    mesh.vertices.foreach_get('co',p)
    faces=np.empty(3*len(mesh.polygons),dtype='i')
    mesh.loops.foreach_get('vertex_index',faces)
    pos=(p.reshape((-1,3))+ctr-x0)@rz(z0)
    d,pos,faces=street_cloth.stage(o,i,d,pos,faces,rz(z0).T,x0-ctr)
    if i==74:
        # The man with the case turns towards the merchant opposite.
        # The hat and skull share the rotation around the jaw pivot.
        d=dict(d,head_yaw=-.108)
    mesh=o.data
    regs=d['regions']+[['end',len(faces)//3]]
    parts={n:np.unique(faces[3*a:3*b]) for (n,a),(_,b) in zip(regs,regs[1:])}
    o['chin']=(np.array(d['chin'])-ctr).tolist()
    o['heading']=d['heading'];o['actor_id']=i
    o.vertex_groups.new(name='Head').add(parts['head'].tolist(),1.,'REPLACE')
    chin=(np.array(d['chin'])-x0)@rz(z0)
    schedule=quay_routes if d['y'] < -50 else routes
    if i in schedule:
        mid,x,y,angle,speed,duration,start,end=schedule[i]
        angle=math.radians(angle)
        off=rz(angle-z0)@(ctr-x0)
        o.rotation_euler.z=angle-z0
        if d['y'] < -50:off[2]-=.006
        elif x<-55 and x>-95:off[2]-=.002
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
        if i==70:o.location.x-=1.346;o.location.y+=.48
        # Stand beside, not on, the raised soil fragments along the
        # government buildings' gutter. The new shoes have flat soles.
        if i==172:o.location.x+=.04
        if i==173:o.location.y-=.04
        if i==174:o.location.y+=.06
        distance=0.;duration=109+i*53%46
        start,end=(184,555) if i<100 else (540,864) if i<150 else (861,991) if i<172 else (737-2*duration,868)
        if d['y'] < -50:
            start,end=-2,1443
        samples=12
        o['motion']='Breathe / look'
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
    from weave import field
    field(nt)
    bs.inputs['Sheen Weight'].default_value=.192
    for n in nt.nodes:
        if n.label=='Normalised fibre / grain':
            n.inputs[1].default_value*=1.62
            n.inputs[2].default_value=1.-(1.-n.inputs[2].default_value)*1.62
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

# Quay workers pass the loading bays on the two sides of the rails.
# Each take starts before its cut. All coordinates are metres.
quay_routes={
    227:(1328, -75.0, -61.53, -89.0, 0.894, 28, 1087, 1447),
    228:(1310, -44.8, -58.35, 90.5, 1.06, 27, 1111, 1447),
    229:(1330, -40.0, -61.65, -89.0, 0.939, 29, 1092, 1447),
    238:(1272, 22.0, -58.53, 89.5, 1.01, 26, 1050, 1447),
    241:(1300, 37.05, -61.61, -90.0, 0.965, 26, 1265, 1447),
    243:(1326, 51.0, -61.37, -89.7, 0.878, 29, 1123, 1447),
    244:(1352, 59.0, -58.44, 90.7, 1.034, 26, 1117, 1447),
    246:(1230, 86.0, -58.48, 89.4, 1.053, 26, 1115, 1447),
    248:(1217, 98.0, -58.57, 90.0, 0.952, 27, 1111, 1447),
    250:(1200, 112.0, -58.51, 89.3, 0.921, 27, 1104, 1447),
    251:(1197, 118.17, -61.41, -89.6, 0.56, 34, 1114, 1447),
    252:(1205, 131.0, -58.57, 90.6, 0.977, 28, 1107, 1447),
    253:(1210, 126.0, -61.26, -89.7, 1.082, 25, 1116, 1447),
}


def cast():
    """Read the cuts and anatomical anchors written by this run of takao.py."""
    from pathlib import Path
    path=Path(__file__).resolve().parents[1]/'work/cast.json'
    return json.loads(path.read_text())


def street_entries():
    return {i:waiting_pose(d) if int(i) in (172,173) else d
            for i,d in cast().items() if d['y']>-50}


def parts_data():
    return street_cloth.layout(street_entries())


def apply(scene):
    entries=cast()
    actors={int(o['group_index']):o for o in scene.objects
            if o.get('source_name','').startswith('人物') and o['group_index']!=235}
    assert len(actors)==79 and set(actors)==set(map(int,entries))-{235}
    textile(actors.values())
    old=bpy.context.preferences.edit.keyframe_new_interpolation_type
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
        for i,o in actors.items():
            d=entries[str(i)]
            attach(o,i,d)
            if d['y'] < -50:
                # Keep the original group indices. The two people in the
                # loading bay stand back from the path of the hand cart.
                o['dock_id']=i
                del o['actor_id']
                if i not in quay_routes:
                    o.location.z-=d['z']+.006
                if i==233:o.location.x-=.44
                if i==234:o.location.x=-5.63
    finally:
        bpy.context.preferences.edit.keyframe_new_interpolation_type=old
    scene.frame_set(scene.frame_current)
    print('Fitted street and quay actors',len(actors),flush=True)
    return actors
