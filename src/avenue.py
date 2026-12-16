"""Roadside vegetation and farm roofs, outside the documented town blocks."""
from math import cos,sin,pi
from random import Random
from geo import at,rod,box,quad,tri,group,beam
from trees import palm,shade,shift,blend


def orchard(x,y,h,width,rng):
    """Tiered tree masses for the far horizon. Vary every outer spray."""
    phase=rng.uniform(0,6.28)
    bark=rng.choice(('574537','64503e','615241'))
    top=shift((x,y,0),phase,h*.064,h*.653)
    rod((x,y,-.09),top,h*.036,bark,'wood',7,h*.015)
    back=rng.choice((('334225','404f32','414b2d'),('333d22','384128','415336')))
    front=rng.choice((('66783d','556637','4f6531','5a6f3b'),
                      ('56653c','455930','536234','64723f')))
    for j in range(rng.randint(7,10)):
        t=phase+2.39996*j
        f=(j+.4)/10
        joint=blend((x,y,0),top,.498+.47*f)
        tip=shift(joint,t,width*(.837-.641*f)*rng.uniform(.8,1.14),h*rng.uniform(.239,.393))
        rod(joint,tip,.076,bark,'wood',5,.026)
        for k in range(7):
            a=t+2.39996*k
            spray=shift(tip,a,width*rng.uniform(.09,.359),h*rng.uniform(-.092,.128))
            rod(tip,spray,.029,bark,'wood',4,.016)
            for n in range(13):
                angle=a+n*2.4+rng.uniform(-.39,.39)
                base=blend(tip,spray,rng.uniform(.18,1.22))
                offset=rng.uniform(.08,.324)*width
                dz=rng.uniform(-.186,.217)*width
                centre=shift(base,angle,offset*.56,.79*dz+.056*width)
                end=shift(base,angle,offset,dz)
                left=shift(centre,angle+1.57,offset*.397,-.043*width)
                right=shift(centre,angle-1.57,offset*.344,-.029*width)
                color=rng.choice(back if dz<0 else front)
                quad(base,right,end,left,color,'leaf')
                if n%4==0:
                    tri(left,shift(end,angle+.63,offset*.244,-.066),centre,color,'leaf')


def _house(x,y,yaw,gable,rng):
    with at((x,y,-.018),yaw):
        w=rng.uniform(2.66,4.019)
        length=rng.uniform(2.66,4.32)
        h=rng.uniform(2.531,3.947)
        ridge=h+rng.uniform(.97,1.826)
        wall=rng.choice(('98795b','ac987b','857563','aa9980','ac886c','a09572'))
        sill=rng.choice(('523f31','674935','574535'))
        tile=rng.choice(('795346','75503f','454749','604d47','6f5851'))
        box((0,0,h/2),(2*w,2*length,h),wall,'plaster')
        box((0,0,.311),(2*w+.034,2*length+.041,.627),'77604a','stone')
        for side in (-1,1):
            x1=w+.38
            ly=(length+.48)*side
            inset=.047 if gable else 1.26
            xt=x1-inset
            quad((-xt,0,ridge),(-x1,ly,h-.12),(x1,ly,h-.12),(xt,0,ridge),tile,'roof')
            if gable:
                tri((side*w,-length,h),(side*w,length,h),(side*w,0,ridge),'6b5241','wood')
            tri((side*x1,ly,h-.12),(side*xt,0,ridge),(side*x1,-ly,h-.12),tile,'roof')
            box((0,ly,h-.158),(x1*2+.127,.147,.172),sill,'wood')
            rod((side*x1,ly,h-.071),(side*xt,0,ridge+.061),.091,tile,'roof',8)
            for j in range(2):
                cx,cy=side*(w-.547),(-.5+j)*length
                box((side*(w+.052),cy,h*.549),(.119,1.22,1.251),'393326','dark')
                box((side*(w+.083),cy,h*.549),(.086,.06,1.25),sill,'wood')
            cx=w*.651*side
            box((cx,-length-.012,h*.48),(1.295,.093,1.303),'363228','dark')
            for z in (-.684,.667):
                box((cx,-length-.089,h*.48+z),(1.51,.114,.112),sill,'wood')
            for j in range(4):
                box((cx+(j-1.5)*.348,-length-.081,h*.48),(.051,.077,1.278),sill,'wood')
        rod((-xt-.213,0,ridge+.076),(xt+.211,0,ridge+.076),.119,tile,'roof',8)
        # Porch and apron put the doorway into real shadow under an eave.
        canopy=rng.uniform(.85,1.96)
        for k in range(4):
            box((w*(k/1.5-1),-length-canopy*.836,(h-.377)*.5),(.134,.142,h-.377),sill,'wood')
        for j in range(6):
            box(((j-2.5)*.224,-length-.067,1.027),(.217,.12,2.054),
                rng.choice((sill,'534332','4f412d','4c3c2f')),'wood')
        box((0,-length-.066,2.201),(1.571,.122,.217),'45382a','dark')
        quad((-x1,-length,h-.093),(-x1,-length-canopy,h-.476),
             (x1,-length-canopy,h-.476),(x1,-length,h-.093),tile,'roof')
        box((0,-length-canopy*.849,h-.53),(w*2+.67,.227,.144),sill,'wood')
        box((0,-length-.524,.104),(w*2+.203,1.267,.215),'9f947d','stone')


def beyond_town():
    rng=Random(65249)
    # The crossing streets lie at y=109,144,179,214,249 and 284.
    for side,places in ((-1,(121.,133.,164.,197.,231.,263.,276.)),
                        (1,(128.,137.,153.,169.,191.,205.,227.,269.))):
        for j,y in enumerate(places):
            x=-65.+side*rng.uniform(4.798,5.564)
            with group('近郊行道樹',(x,y,-.01),rng.uniform(-.31,.31)):
                if (j+side*2)%5==0:
                    palm(2133+j+side*37,rng.uniform(7.5,11.8))
                else:
                    shade(1983+j+side*219,rng.uniform(5.49,8.57))
    # Rural dwellings turn with the bend in the lane. Break its skyline
    # with the orchard edge, not a terminating wall across the city street.
    with group('郊外・低屋'):
        for j,(x,y,yaw) in enumerate(((-106,301,.17),(-94,307,.293),(-82,302,-.6),(-71,315,-1.333),
                                        (-58,299,.34),(-42,296,.987),(-35,310,.091),(-23,307,-.44),
                                        (-66,329,.26),(-53,322,-.43))):
            _house(x,y,yaw,j%3!=0,rng)
        for x,y,w,a in ((-76,294,8,.243),(-59,292,5,-.18),(-46,288,12,.27)):
            with at((x,y,0),a):
                box((0,0,.557),(w,.298,1.142),'a98765','plaster')
                box((0,0,1.141),(w+.12,.313,.13),'6b5342','roof')
                for side in (-1,1):
                    box((side*w/2,0,.667),(.389,.424,1.344),'9d8264','brick')
    with group('郊外・果林'):
        for x,y,h in ((-70,298,6.2),(-63.4,311,4.91),(-52,305,8.6),(-77,308,7.3),(-57,313,9.412)):
            orchard(x,y,h,rng.uniform(2.079,3.136),rng)
        for j in range(70):
            x,y=rng.uniform(-138.,11.),rng.uniform(338.,389.)
            orchard(x,y,rng.uniform(4.3,13.227),rng.uniform(2.32,4.012),rng)
        for j in range(7):
            x,y=rng.uniform(-91.,-42.),rng.uniform(340.,375.)
            with at((x,y,0)):
                palm(102612+j,rng.uniform(9.7,14.214))
