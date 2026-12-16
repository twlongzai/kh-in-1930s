"""Low angular grit on the ground, in metres. No global random state."""
from math import pi,sin,cos


# Embedded base, broad shoulder, tilted broken face. For fine grit only
# the lower skirt and the fractured upper face are visible.
def faces(n):
    result=[]
    for k in range(0,n-5,5):
        for i in range(5):
            u=k+i
            w=k+(i+1)%5
            result.append((u,w,w+5,u+5))
    j=n-5
    result.extend(((j,j+1,j+2),(j,j+2,j+3),(j,j+3,j+4)))
    return tuple(result)


TINY=faces(10)
BROAD=faces(15)


def fragment(radius,width,phase,values):
    """Use an existing stream of ten values to make one stone."""
    c,s=cos(phase),sin(phase)
    big=radius>.0093
    rows=3 if big else 2
    points=[]
    x0=(values[3]-.5)*.24
    y0=(values[1]-.5)*.24
    height=.363+.328*values[8]
    tilt=.184*(values[0]-.5)
    turn=pi*values[6]
    for k in range(rows):
        for j in range(5):
            a,b=values[j*2:j*2+2]
            angle=2*pi*j/5.+(a-.5)*.324
            w=.745+.367*b
            dx,dy=cos(angle)*w,sin(angle)*w
            if not k:
                dz=-.00043-width*(.043+.055*a)
            elif k==rows-1:
                scale=.438+.248*values[(2*j+3)%10]
                dx=x0+dx*scale
                dy=y0+dy*scale
                # A broad chipped edge and an off-axis tilted face take
                # the light without a centred apex on every piece.
                dz=.00018+width*(height+tilt*sin(angle+turn)+.067*(b-.5))
            else:
                dx*=.903+.139*a
                dy*=.903+.139*a
                dz=width*(.134+.16*values[(2*j+1)%10])
            points.append((radius*c*dx-width*s*dy,radius*s*dx+width*c*dy,dz))
    return points,BROAD if big else TINY


def near_tie(x,y):
    # The half step and pitch match the 36 sleepers in a 25 m section.
    # Include their lateral wander, split ends and a full chip radius.
    if abs(y+60.)>.997:return False
    return abs((x*36/25)%1.-.5)<.221
