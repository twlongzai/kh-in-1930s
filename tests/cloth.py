"""Test packed clothing, including three samples between each pair of poses."""
from pathlib import Path
import bpy,sys,numpy as np
root=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).samefile(root/'outputs/Takao-1930.blend')
sys.path.insert(0,str(root/'src'))
import performers as P
D=P.street_entries()
actors={int(o['actor_id']):o for o in bpy.context.scene.objects if 'actor_id' in o}
assert len(actors)==51
assert set(actors)==set(map(int,D))
from mathutils.bvhtree import BVHTree
samples=0
skirt_samples=0
def knee_pairs(fv,uv,masks):
    """Find both triangles across each edge of the clerk's continuous trouser legs."""
    pairs=[]
    for side,end in (('-1','foot1'),('1','body')):
        start=masks['shin'+side]
        split=masks['thigh'+side]
        ring=np.intersect1d(fv[start:split],fv[split:masks[end]])
        n=len(ring)
        assert n==30,(side,'disconnected trouser panels',n)
        lower=np.arange(split-2*n+1,split,2)
        upper=np.arange(split,split+2*n,2)
        assert np.array_equal(ring,np.unique(fv[upper,:2]))
        assert np.array_equal(fv[lower,2:0:-1],fv[upper,:2]),(side,'knee edges')
        assert np.array_equal(uv[lower,2:0:-1],uv[upper,:2]),(side,'knee grain')
        pairs.append(fv[np.stack((lower,upper))])
    return np.concatenate(pairs,axis=1)

def front_checks(panels,fv,uv,xyz):
    # The stand is tucked into the jacket and the knot seats against the shirt.
    # Both points and both pairs of lapels must clear these layers.
    lines=[('shirt','coat'),('shirt','stand')]
    layers=['coat','stand','shirt','tie']
    def lengths(a):return np.linalg.norm(a-np.roll(a,1,axis=1),axis=2)
    # The ten rows of the inner stand must meet above the knot.
    # Exclude the separate piping that follows the last row.
    start=panels['stand'].start
    width=fv[start,2]-fv[start,1]
    spans=9
    stand=slice(start,start+2*spans*width)
    edges=fv[stand][::2,:2].reshape(spans,width,2)
    assert np.array_equal(edges[:,:,1],np.roll(edges[:,:,0],-1,axis=1)),'open collar stand'
    thread=uv[stand][::2,:2].reshape(spans,width,2,2)
    assert np.array_equal(thread[:,-1,1],thread[:,0,0]),'cut weave above knot'
    scale=.59*lengths(uv[stand])/lengths(xyz[fv[stand]])
    assert scale.min()>.7 and scale.max()<1.4,('stand','weave stretch',scale.min(),scale.max())
    for side in ('-1','1'):
        for part in ('point','lapel','gorge'):
            name=part+side
            lines.extend((name,other) for other in layers)
            layers.append(name)
    for name in layers:
        if name in ('coat','stand','tie'):continue
        cut=panels[name]
        # A full cloth swatch spans 0.59 m. Allow for the small end caps.
        scale=.59*lengths(uv[cut])/lengths(xyz[fv[cut]])
        lo,hi=np.percentile(scale,[5,95])
        assert lo>.75 and hi<1.25,(name,'weave stretch',lo,hi)
    return lines

for i,o in actors.items():
    d=D[str(i)]
    pattern=P.street_cloth.Pattern(i,d,None)
    q=pattern.make()
    masks=dict(q['regions']);mesh=o.data
    fv=np.empty(len(mesh.loops),dtype='i')
    mesh.loops.foreach_get('vertex_index',fv)
    fv=fv.reshape(-1,3)
    if i==141:
        uv=np.empty((len(fv),3,2),'f')
        mesh.uv_layers.active.uv.foreach_get('vector',uv.ravel())
        knees=knee_pairs(fv,uv,masks)
    n=40 if i in P.street_cloth.NEAR else 26
    blocks=mesh.shape_keys.key_blocks[1:]
    if d['skirt']:
        m,width=q['skirt_grid']
        assert n==width
        count=2*n*(m-1)
        group='SKIRT'
        legs=np.vstack((fv[masks['shin-1']:masks['foot1']],fv[masks['shin1']:masks['body']]))
    else:
        count=q['side_faces']
        # A closed waist cap cuts the trouser panels by design. Check
        # the entire open jacket surface through to the shoulder edge.
        assert count>n*39 and count%2==0, (i,count)
        assert masks['body']+count<=masks['neck']
        group='WAIST'
        legs=np.vstack((fv[masks['thigh-1']:masks['foot1']],fv[masks['thigh1']:masks['body']]))
    torso=fv[masks['body']:masks['body']+count]
    def crop(faces):
        idx,idxmap=np.unique(faces,return_inverse=True)
        return lambda xyz: BVHTree.FromPolygons(xyz[idx,:].tolist(),idxmap.reshape(-1,3).tolist(),all_triangles=True)
    if d['skirt']:
        cuts=q['regions']+[['end',len(fv)]]
        pieces={name:crop(fv[lo:hi]) for (name,lo),(_,hi) in zip(cuts,cuts[1:])
                if name.startswith(('shin','foot','hand'))}
    torsoBV=crop(torso)
    legBV=crop(legs)
    if i==141:
        rest=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',rest.ravel())
        pairs=front_checks(pattern.front_panels,fv,uv,rest)
        panels={k:crop(fv[cut]) for k,cut in pattern.front_panels.items()}
        panels['coat']=torsoBV
    indices=[]
    keys=[]
    for key in blocks:
        xyz=np.empty((len(mesh.vertices),3),'f')
        key.data.foreach_get('co',xyz.ravel())
        keys.append(xyz)
    for j in range(len(blocks)):
        for alpha in [.0,.25,.5,.75]:
            xyz=keys[j]*(1-alpha)+keys[(j+1)%len(blocks)]*alpha
            samples+=1
            if i==141:
                a,b,c=xyz[knees].transpose(2,0,1,3)
                normals=np.cross(b-a,c-a)
                areas=np.linalg.norm(normals,axis=-1)
                assert areas.min()>1.e-6,(i,j+alpha,'collapsed knee')
                bottom,top=normals/areas[...,None]
                assert np.min((bottom*top).sum(axis=1))>np.cos(1.14),(i,j+alpha,'sharp knee')
                surfaces={name:build(xyz) for name,build in panels.items()}
                for a,b in pairs:
                    assert not surfaces[a].overlap(surfaces[b]),(i,j+alpha,a,b)
            if d['skirt']:
                for a,b in (('foot1','shin1'),('foot-1','shin-1'),('hand1','hand-1')):
                    overlap=pieces[a](xyz).overlap(pieces[b](xyz))
                    assert not overlap,(i,j+alpha,a,b,len(overlap))
                skirt_samples+=1
            hits=torsoBV(xyz).overlap(legBV(xyz))
            if hits:indices.append((j+alpha,len(hits),min(a//(2*n) for a,b in hits),max(a//(2*n) for a,b in hits)))
    print(group,i,d['role'],len(blocks),'intersections',len(indices),'examples',indices[:2],flush=True)
    assert not indices,(i,group,indices)
    if i==141:print('PASS clerk collar and lapels',len(pairs),'pairs',4*len(blocks),'poses')

assert skirt_samples==656,skirt_samples
print('PASS shoe openings and separated hands',skirt_samples,'skirt poses')
print('PASS outer cloth coverage',len(actors),'actors,',samples,'phase samples')
