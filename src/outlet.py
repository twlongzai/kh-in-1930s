"""Open downspout with a return on the rim, in local building coordinates."""
from math import cos, sin, pi, hypot


def elbow(x,y,z,dy,dz,r,colour,emit):
    # The developing bend starts slightly inside the standing pipe. Carry
    # the inner bore through the bend, so it is dark at a grazing angle.
    length=hypot(dy,dz)
    ny,nz=dy/length,dz/length
    def ring(t,radius):
        return [(x+radius*cos(a),y+dy*t-nz*radius*sin(a),z+dz*t+ny*radius*sin(a))
                for a in (2*pi*k/22 for k in range(22))]
    profile=[(-.041,r*.981,colour),(.82,r,colour),(.835,r*1.061,colour),(.958,r*1.073,colour),
             (.994,r*1.031,'817768'),(1.,r*.892,'61594e'),(.971,r*.842,'443e36'),
             (.476,r*.835,'302a25'),(.017,r*.827,'231e1a')]
    rings=[ring(t,width) for t,width,_ in profile]
    for a,b,(_,_,c) in zip(rings,rings[1:],profile):
        for j in range(len(a)):
            emit((a[j-1],a[j],b[j],b[j-1]),c)
