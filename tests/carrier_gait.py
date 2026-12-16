"""Verify the actual animated sandal, ankle and hand geometry in shot seven.

Run with the packed file open in Blender. With --source, check the generated
keys in isolation before a build. No render or project file is written.
"""
from collections import Counter
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import freight as lift

lift._init()
SOURCE = '--source' in sys.argv
FRAMES = np.arange(lift.BEGIN, lift.END + 1)
SAMPLES = (FRAMES[:-1, None] + np.array([0., .10, .50, .90])).ravel()
SAMPLES = np.append(SAMPLES, lift.END)


def landmarks(sign):
    """Find the swept sections by construction instead of hardcoded offsets."""
    sole, belt, wrist = [], [], []
    join = lift.Geometry.join

    def trace(g, pts, n, rows, color, material):
        idx = np.arange(n*rows).reshape(rows, n) + len(g.p)
        if (n, rows, material) == (64, 6, 'straw'):
            sole.append(idx[0])
        elif (n, rows, material) == (64, 11, 'fabric'):
            belt.append(idx[5])
        elif n == 56 and material == 'skin':
            wrist.append(idx[-1])
        join(g, pts, n, rows, color, material)
    try:
        lift.Geometry.join = trace
        mesh = lift._body(0, sign, True)[0]
    finally:
        lift.Geometry.join = join
    ankle = mesh.feet
    assert tuple(map(len, (sole, ankle, belt, wrist, mesh.hands))) == (2, 2, 1, 2, 2)
    for ring,(start,base,end) in zip(wrist,mesh.hands):
        assert np.array_equal(ring,np.arange(start,base)) and end-base>1600
    return mesh, np.array(sole), ankle, belt[0], mesh.hands


def seam_test(polygons, hands):
    """Check the entire hand and both sides of all carpal and web seams."""
    polygons=list(polygons)
    for wrist,base,end in hands:
        edges=Counter()
        verts=set()
        for poly in polygons:
            if min(poly)<wrist or max(poly)>=end:
                continue
            verts.update(poly)
            edges.update(zip(poly,poly[1:]+poly[:1]))
        assert verts==set(range(wrist,end)), 'missing hand vertex'
        for (a,b),count in edges.items():
            assert count==1, ('duplicate directed edge',a,b)
            if a>=base or b>=base:
                assert edges[b,a]==1, ('open interdigit or wrist seam',a,b)
        boundary=[(a,b) for a,b in edges if not edges[b,a]]
        assert len(boundary)==base-wrist
        assert all(a<base and b<base for a,b in boundary)
        # An open disk extending from the last forearm loop to five tips.
        nfaces=sum(min(p)>=wrist and max(p)<end for p in polygons)
        assert len(verts)-(len(edges)+len(boundary))//2+nfaces==1


def poses(sign, name, mesh, seams):
    if SOURCE:
        seam_test(mesh.f, seams)
        last = np.array(mesh.p)
        yield last
        for i in range(1, len(FRAMES)):
            nxt = np.array(lift._body(i, sign, False)[0].p)
            for alpha in (.1, .5, .9, 1.):
                yield last + (nxt-last)*alpha
            last = nxt
        return
    assert Path(bpy.data.filepath).samefile(ROOT/'outputs/Takao-1930.blend')
    obj = bpy.context.scene.objects[name]
    assert len(obj.data.vertices) == len(mesh.p), 'source and packed mesh disagree'
    seam_test((tuple(p.vertices) for p in obj.data.polygons), seams)
    deps = bpy.context.evaluated_depsgraph_get()
    xyz = np.empty((len(mesh.p), 3), 'f')
    for t in SAMPLES:
        bpy.context.scene.frame_set(int(t), subframe=t-int(t))
        model = obj.evaluated_get(deps)
        model.data.vertices.foreach_get('co', xyz.ravel())
        mat = np.asarray(model.matrix_world)
        yield xyz@mat[:3, :3].T + mat[:3, 3]


def ankle_lines():
    """Trace the same material lines on the HM08 ankle throughout the shot."""
    import footmesh
    pts,tri,_,angle,_,_=footmesh.sole()
    slopes=np.stack((np.cos(angle),np.sin(angle)),axis=-1)
    sections=[]
    coeff=[]
    a,b,c=pts[tri].transpose(1,0,2)
    e1,e2=b-a,c-a
    for z in (.067,.076,.085,.094,.103,.112):
        offset=[.002,0.,z]-a
        cells=[]
        weights=[]
        for x,y in slopes:
            ray=np.array([x,y,0.])
            p=np.cross(ray,e2)
            q=np.cross(offset,e1)
            det=np.einsum('ij,ij->i',e1,p)
            det=np.where(abs(det)>1.e-14,det,1.e-14)
            u=np.einsum('ij,ij->i',offset,p)/det
            v=q@ray/det
            dist=np.einsum('ij,ij->i',e2,q)/det
            found=(u>=0.)&(v>=0.)&(u+v<=1.)&(dist>.012)
            assert found.any(),(z,x,y)
            hit=np.argmax(np.where(found,dist,0.))
            cells.append(tri[hit])
            weights.append([1.-u[hit]-v[hit],u[hit],v[hit]])
        sections.append(cells)
        coeff.append(weights)
    return np.array(sections),np.array(coeff)


def hip_turn(legs):
    """Measure consecutive stitches from each thigh through its hip turn."""
    delta=np.diff(legs,axis=1)
    spacing=np.linalg.norm(delta,axis=-1)
    assert spacing.min()>.003, ('collapsed side seam',spacing.min())
    direction=delta/spacing[:,:,None]
    cosine=(direction[:,1:]*direction[:,:-1]).sum(axis=-1)
    return np.degrees(np.arccos(np.clip(cosine.min(),-1.,1.)))


def check(sign, name):
    mesh, sole, ankle, belt, seams = landmarks(sign)
    soles, heights = [], []
    turn, join = 1., 1.
    vertices,weights=ankle_lines()
    refs=np.stack([start+vertices for start,_,_ in ankle])
    calf=np.stack([rings for _,_,rings in ankle])
    hips=np.stack(mesh.hip_seams)
    assert len(hips)==2
    corner=0.
    for points in poses(sign, name, mesh, seams):
        corner=max(corner,hip_turn(points[hips]))
        feet = points[sole]
        soles.append(feet)
        heights.append(points[belt, 2].mean())
        low=np.einsum('irjvc,rjv->irjc',points[refs],weights)
        rings=np.concatenate((low,points[calf]),axis=1)
        tangent = np.roll(rings, -1, axis=2)-rings
        delta = np.diff(rings, axis=1)
        normal = np.cross(tangent[:, :-1], delta)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True).clip(1e-10)
        turn = min(turn, np.sum(normal[:, :9]*normal[:, 1:10], axis=-1).min())
        # Use mid-shin rings to estimate the axis of the posed calf.
        axis = (rings[:, 15]-rings[:, 9]).mean(axis=1)
        axis /= np.linalg.norm(axis, axis=-1, keepdims=True)
        join = min(join, (delta[:, 2:6]*axis[:, None, None]).sum(axis=-1).min())
    turn = np.degrees(np.arccos(np.clip(turn, -1., 1.)))
    soles = np.array(soles)
    assert len(soles) == len(SAMPLES)
    foot_z = soles[..., 2]-lift.GROUND
    ground = foot_z.min(axis=-1)
    assert ground.min() > -.0003, ('below ground', ground.min())
    assert ground.min(axis=1).max() < .0005, 'both feet lost support'
    print(name, 'ankle peak turn (deg)', round(turn, 3),
          'joint minimum spacing along calf (mm)', round(join*1000, 4), flush=True)
    assert turn < 45. and join > 0., 'folded ankle'
    assert corner<25.,(name,'sharp trouser seam',corner)
    print(name,'hip peak turn (deg)',round(corner,3),flush=True)
    # Stance begins once a full frame has landed, and ends at departure.
    # Measure displacement of the contact patch shared by adjacent keys.
    slip = []
    for foot, side in enumerate((-1, 1)):
        shared = foot_z[::4, foot]
        for j in range(len(FRAMES)-1):
            if any(lift.footprint(k, side, sign)[2] > 1e-8 for k in (j, j+1)):
                continue
            contact = np.maximum(shared[j], shared[j+1]) < .00012
            assert contact.any(), ('missing planted sandal', j+lift.BEGIN, side)
            pts = soles[j*4:j*4+5, foot, contact, :2]
            slip.append(np.linalg.norm(pts-pts[:1], axis=-1).max())
    # The analytic hold is measured between touchdown and toe-off.
    # The sampled overlap includes near-ground approach and departure
    # at a generous 1.5 mm threshold, reported separately.
    holds = [lift.contacts(k+1, sign)[0] - lift.contacts(k, sign)[1]
             for k in range(lift.STEPS-1)]
    assert min(holds) > 2.
    swing = ground > .0015
    footfalls = []
    for foot in range(2):
        starts = np.flatnonzero(np.diff(swing[:, foot].astype(int)) == 1) + 1
        ends = np.flatnonzero(np.diff(swing[:, foot].astype(int)) == -1) + 1
        assert len(starts) == len(ends) == 3
        for start, end in zip(starts, ends):
            assert .010 < ground[start:end, foot].max() < .055
            footfalls.append((start, end, foot))
    footfalls.sort()
    overlap = []
    for (_, end, first), (start, _, second) in zip(footfalls, footfalls[1:]):
        assert first != second
        overlap.append(SAMPLES[start]-SAMPLES[end])
    speed = abs(np.diff(soles[::4, ..., 0].mean(axis=-1), axis=0)).max()*24
    # Compare belt motion during the uninterrupted carry (1033–1092),
    # omitting the deliberate squat and hoist at each end.
    carried = np.asarray(heights)[::4][48:108]
    acceleration = np.abs(np.diff(carried, n=2)).max()*24**2
    print(name, 'six alternating swings, planned overlap (frames)', round(min(holds), 3),
          'min sampled overlap at 1.5 mm (frames)', round(min(overlap), 3),
          'ground range (mm)', np.round([ground.min()*1000, ground.max()*1000], 4),
          'max shared contact drift (mm/frame)', round(max(slip)*1000, 4),
          'peak sole speed X (m/s)', round(speed, 4), 'belt rise (mm)', round(np.ptp(carried)*1000, 3),
          'peak belt acceleration Z (m/s²)', round(acceleration, 4), flush=True)
    assert min(overlap) > 1.5 and max(slip) < .00025
    assert speed < 3.5 and np.ptp(carried) < .052 and acceleration < 6.


for sign, name in ((1, '東向搬運工'), (-1, '西向搬運工')):
    check(sign, name)
print('PASS', 'source' if SOURCE else 'packed', len(SAMPLES),
      'time samples per actor, ankle continuity, sandal support, pacing and finger seams')
