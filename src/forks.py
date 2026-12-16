"""Fuse mature roots and primary forks to a continuous, bark-covered surface."""
import numpy as np
from geo import quad


def tree_fork(arcs,k,bark,seed):
    """Surface nets of tapered branches, in the tree's local rest frame."""
    # A small local volume keeps the sampling interval independent of the
    # height or placement of the tree. Positive distances are outside.
    step=.0267
    lo=np.floor(np.min([np.min(a,axis=0) for a,_ in arcs],axis=0)/(step*k)).astype(int)-16
    hi=np.ceil(np.max([np.max(a,axis=0) for a,_ in arcs],axis=0)/(step*k)).astype(int)+16
    field=np.full(tuple(hi-lo),2.,'f')
    for nodes,widths in arcs:
        line=np.asarray(nodes)/k
        thickness=np.asarray(widths)/k
        for j,(a,b) in enumerate(zip(line,line[1:])):
            u,v=thickness[j:j+2]
            d=b-a
            length=np.linalg.norm(d)
            if length<1.e-6:continue
            # Only visit the narrow strip of cells containing this segment.
            margin=max(u,v)+.108
            aa=(np.floor((np.minimum(a,b)-margin)/step).astype(int)-lo).clip(min=0)
            bb=np.ceil((np.maximum(a,b)+margin)/step).astype(int)-lo
            region=tuple(slice(int(l),int(h)) for l,h in zip(aa,bb))
            base=field[region]
            x,y,z=[(q+lo[axis])*np.float32(step)-np.float32(a[axis])
                   for axis,q in enumerate(np.ogrid[region])]
            t=((x*d[0]+y*d[1]+z*d[2])/length**2).clip(0,1)
            distance=np.sqrt((x-t*d[0])**2+(y-t*d[1])**2+(z-t*d[2])**2)
            shaped=distance-u-t*(v-u)
            radius=min(.074,.39*min(u,v))
            base[:]=np.minimum(base,shaped)-.25*radius*np.maximum(0.,1.-np.abs(base-shaped)/radius)**2
    # Low, irregular ridges around the bole. Distort the field before
    # meshing, so the branches remain joined even in deep crevices.
    x,y,z=[(q+lo[i])*np.float32(step) for i,q in enumerate(np.ogrid[tuple(slice(0,m) for m in field.shape)])]
    field+=.0034*np.sin(32.4*x+3.21*z+seed)+.0026*np.cos(43.6*y+3.92*z-seed)
    inside=field<0
    crossings=[]
    # At every cut grid edge there is one neighbouring cell in each
    # quadrant. One shared point per cell avoids internal end plates.
    for i in range(3):
        j,h=(i+1)%3,(i+2)%3
        start=np.argwhere(np.diff(inside,axis=i))
        p=np.eye(3,dtype='i')
        near=field[tuple(start.T)]
        far=field[tuple((start+p[i]).T)]
        fraction=near/(near-far)
        where=start+fraction[:,None]*p[i]
        slots=np.stack((start,start-p[j],start-p[j]-p[h],start-p[h]),axis=1)
        slots[near>0]=slots[near>0,::-1]
        crossings.append((np.ravel_multi_index(slots.transpose(2,0,1),field.shape),where))
    cells=np.vstack([x[0] for x in crossings])
    spots=np.vstack([x[1] for x in crossings])
    indices,corners=np.unique(cells,return_inverse=True)
    corners=corners.reshape(-1,4)
    vertices=np.zeros((len(indices),3))
    for j in range(4):
        np.add.at(vertices,corners[:,j],spots)
    vertices/=np.bincount(corners.ravel())[:,None]
    points=((vertices+lo)*(step*k)).tolist()
    for a,b,c,d in corners:
        quad(points[a],points[b],points[c],points[d],bark,'wood')
