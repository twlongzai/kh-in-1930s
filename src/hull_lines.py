"""Hull stations, plating and dimensional paint coordinates, in metres.

Shared by the triangle builder and Blender. The vessel dimensions, layout
and wear patterns describe the reconstruction, not a measured lines plan.
"""
from math import cos, sin
from typing import NamedTuple

import numpy as np


class Vessel(NamedTuple):
    length: float
    beam: float
    freeboard: float
    hull: str
    # Centre of the bridge, flue position, radius, height above datum, colour
    bridge: float
    funnel: float
    radius: float
    height: float
    colour: str
    # Cargo masts from aft to forward. Position, height above deck, boom reaches.
    masts: tuple
    # Holds from aft to forward. Position, length, height of the canvas crown.
    holds: tuple

    def point(self, xyz):
        x, y, z = xyz
        return x*self.length/75, y*self.beam/11, z*self.freeboard/3.65


# The first three lie along the quay. Dimensions are not surveys or ship identities.
VESSELS = (
    Vessel(57.8, 9.4, 2.93, '353639', -7.64, -14., .91, 12.55, '934432',
           ((-22.5, 9.8, ()), (6., 15.8, (-6.8, 9.7))),
           ((-19.48, 3.37, 0.), (.868, 5.976, .24), (15.1, 11.04, .63))),
    Vessel(75., 11., 3.65, '394146', 2.75, -4., 1.33, 14.05, '393938',
           ((-18., 17.5, (-7.8, 4.86)), (18., 17.5, (8.32, -7.25))),
           ((-23.917, 5.354, .296), (-13.98, 3.52, 0.), (11.36, 6.78, .167), (25.5, 6.45, .539))),
    Vessel(82.9, 11.6, 4.06, '4c443c', 7.43, 1.16, 1.18, 14.2, 'ba925c',
           ((-22.4, 11.8, (-5.1, 7.68)), (20., 16.2, (-4.36, 8.5))),
           ((-30.12, 8.63, .19), (-11.771, 14.307, .47), (15., 6.08, 0.), (28., 9.1, .35))),
    Vessel(50., 8.47, 2.74, '3f4440', -4.2, -10., .86, 10.23, '493e35',
           ((7.7, 14.5, (-5.18, 6.4)),), ((-17.17, 3.86, .28), (3.53, 5.98, 0.), (14.4, 8.92, .34))),
    Vessel(91., 13.7, 4.53, '3a3834', -2.3, -9.8, 1.37, 15.24, '34302c',
           ((-27.5, 15.54, (-6., 7.3)), (16., 19., (-7.26, 10.2))),
           ((-34., 7.64, .39), (-20., 9.11, .45), (8.19, 11.8, .37), (28.21, 14.8, 0.))),
    Vessel(64.7, 10.12, 3.24, '4e4843', 5.3, -.36, 1.1, 12.11, '8d442e',
           ((-16.26, 13.27, (-6.2, 5.6)), (14.81, 10.98, (8.84,))),
           ((-22.28, 7.8, 0.), (-9.897, 8.425, .33), (20.53, 8., .22))),
    Vessel(71.2, 10.7, 3.31, '343c40', -12.14, -17.81, 1.05, 13.7, '655241',
           ((-24.8, 12., ()), (8.5, 17.8, (-8.1, 9.47))),
           ((-1.2, 12.7, .52), (19.21, 14., .55))),
    Vessel(86.65, 12.22, 4.27, '463834', 4.31, -3.27, 1.38, 16.5, '262326',
           ((-21.37, 17.31, (-11., 6.2)), (21., 18.7, (-7., 9.6))),
           ((-30.5, 11., 0.), (-13.71, 8.8, .54), (13., 8.04, .39), (30., 11.1, .39))),
)


STATIONS=[(-37.5,.08,.75),(-37,1.08,.74),(-35.25,2.47,.56),(-32.25,3.92,.36),
              (-28.5,4.71,.20),(-23.25,5.28,.08),(-17.25,5.489,.02),(-10.125,5.5,0),
              (0,5.5,0),(10.5,5.5,.02),(18.75,5.44,.055),(24.75,5.02,.15),
              (29.25,4.05,.36),(32.625,2.88,.62),(35.06,1.56,.9),(36.75,.52,1.18),(37.5,.04,1.29)]

def upper_deck(v,u):
    """A short poop to the west and a raised forecastle to the east."""
    if v is VESSELS[0] and u<=-28.5:return .557
    if v is VESSELS[2] and u>=30.09375:return .847
    return 0.


def _loft(v):
    """Four Hermite intervals per station. Sheer and breadth vary by hull."""
    def slope(i,j):
        def delta(k):
            a,b=STATIONS[k:k+2]
            return (b[j]-a[j])/(b[0]-a[0])
        if i==0:return delta(i)
        if i==len(STATIONS)-1:return delta(i-1)
        l,r=delta(i-1),delta(i)
        return 2*l*r/(l+r) if l*r>0 else 0
    result=[]
    for i,(a,b) in enumerate(zip(STATIONS,STATIONS[1:])):
        span=b[0]-a[0]
        for k in range(5 if i==len(STATIONS)-2 else 4):
            t=k/4
            u=a[0]+span*t
            width,rise=(a[j]+(b[j]-a[j])*t*t*(3-2*t)+span*t*(1-t)*
                        ((1-t)*slope(i,j)-t*slope(i+1,j)) for j in (1,2))
            bow=max(0.,(u-24.75)/12.75)
            stern=max(0.,(-u-23.25)/14.25)
            if v is VESSELS[0]:
                rise*=1.-.501*bow-.16*stern
                width*=1.+.081*bow-.087*stern
            elif v is VESSELS[2]:
                rise*=1.+.19*bow-.471*stern
                width*=1.-.061*bow+.074*stern
            elif v is not VESSELS[1]:
                rise*=1.+.126*bow*cos(v.length)+.28*stern*sin(v.height)
                width*=1.+.08*bow*sin(v.length)-.09*stern*cos(v.height)
            result.append((u,width,rise))
    return tuple(result)


LOFTS={v:_loft(v) for v in VESSELS}


RIVETS = ((5, 9, 12), (5, 7, 9, 12), (5, 7, 12))
DRAINS = ((11, 18, 44, 50), (10, 17, 42, 47, 51, 54), (10, 14, 21, 41, 46, 48, 51))
HAWSE = (53, None, 54)
CENTRES = (-137.5, 12.5, 162.5)
ATTRIBUTE = '舷板接縫與洩水位置'


def plating(seed, paint):
    vessel=VESSELS[seed]
    line=LOFTS[vessel]
    # Rolled strakes, with a shallow outward step at each horizontal lap.
    # Each course is individually shaded. Staggering the waterline edge
    # below the ripple zone keeps the wet plate distinct from the freeboard.
    levels=[(-2,.28,'633932'),(-.47,.88,'783e32'),(.083,.953,'794439'),(.26,.967,paint)]
    # Different rolling schedules and sheer stripes distinguish the
    # lapped plates on the three hulls without adding imaginary insignia.
    courses=((1.041,1.821,2.671),(1.215,2.01,2.805),(1.28,2.335,3.089))[seed%3]
    for z in courses:
        w=.967+.033*(z-.28)/3.16
        levels.extend([(z-.012,w,'393937'),(z,w+.0026,paint)])
    stripe=('393632','767668','8d8570')[seed%3]
    base,stop=((3.22,3.425),(3.44,3.51),(3.321,3.357))[seed%3]
    levels.extend([(base,1,stripe),(stop,1,paint),(3.65,1,'916746')])
    def pt(i,j,side):
        x,y,c=line[i]
        z,r,_=levels[j]
        rake=(1-r)*abs(x/37.5)**3*(.39 if x<0 else .085)
        # A raked forefoot leads into the upright upper stem.
        rake_factor=.257 if seed==0 else .714 if seed==2 else .49
        forefoot=max(0,(x-24)/13.5)**2 * max(0.,1-z/3.65)**2 * rake_factor
        return VESSELS[seed].point((x*(1-rake)-forefoot,side*y*r,z+c*(max(0,z)/3.65)**1.6))
    return levels, stripe, pt


# Heights and widths specify *wear*, not the sizes of the fittings.
# Fore and aft drains differ on a given ship and across the quay.
TRAILS = (
    ((11, 1.25, .19), (18, 2.82, .24), (44, .96, .12), (50, 1.71, .20)),
    ((10, 1.52, .11), (17, .82, .19), (42, 1.18, .14), (47, 2.32, .18)),
    ((10, 2.23, .21), (14, 1.56, .27), (21, .97, .18), (41, 2.51, .26),
     (46, 1.12, .16), (51, 1.56, .21)),
)
INBOARD = ((-21.26, 5.39), (-17.65, 5.5), (-13.18, 5.51), (-7.56, 5.51))
OUTBOARD = (-15.82, -6.25, 3.4, 11.85, 16.4)


def runoff_sources(seed, side):
    """Boat-space X, lower lip, streak length and half-width, ordered aft to fore."""
    v = VESSELS[seed]
    _, _, pt = plating(seed, v.hull)
    sources = []
    for i, length, width in TRAILS[seed]:
        assert i in DRAINS[seed]
        a, b = pt(i, 12, side), pt(i+1, 12, side)
        x = (a[0]+b[0])*.5
        z = (a[2]+b[2])*.5
        if seed == 2:
            # The mouths on this hull occur in pairs. Their runs merge.
            z += upper_deck(v, LOFTS[v][i][0]) + (.021 if 20 <= i < 44 else .047)
        else:
            x += -.54*.031 if LOFTS[v][i][0] < -32 else 0.
            z += .093
        drift = 1 + side*.22*sin(.491*i+seed)
        sources.append((x, z, length*drift, width))
    if seed == 1:
        if side > 0:
            sources.extend((x, 3.733, length, width) for (x, _), length, width in
                           zip(INBOARD, (1.36, .95, 1.89, 1.13), (.158, .12, .21, .13)))
        else:
            sources.extend((x, 3.697, length, width) for x, length, width in
                           zip(OUTBOARD, (.94, .63, 2.16, 1.38, 1.73), (.17, .09, .21, .13, .15)))
        x, z, width = 33.23, 3.32-.314, .417
    else:
        i = HAWSE[seed]
        a, b = pt(i, 12, side), pt(i+1, 12, side)
        x = (a[0]+b[0])*.5
        z = (a[2]+b[2])*.5 + (-.454-.235 if seed == 0 else .172-.31)
        width = .299 if seed == 0 else .464
    sources.append((x, z, z-.049 if side < 0 else .71*z, width))
    return sorted(sources)


def surface_coordinates(seed, world):
    """The three packed channels follow actual laps and outlet positions.

    The first crosses one integer at each horizontal row of rivets. The
    remaining two store width across and fall below the nearest outlet.
    Alternating signs keep the interpolation *between* successive drains
    away from zero, preventing extra streaks midway between fittings.
    """
    vessel=VESSELS[seed]
    _, _, point=plating(seed, vessel.hull)
    x, y, z = (world - (CENTRES[seed], -72., -1.65)).T
    course = np.zeros_like(x)
    previous = None
    for row in (3, *RIVETS[seed]):
        trace=np.array([point(i, row, 1) for i in range(len(LOFTS[vessel]))])
        current=np.interp(x, trace[:,0], trace[:,2])
        if previous is not None:
            course += np.clip((z-previous)/(current-previous), 0., 1.)
        previous=current
    course += np.clip(z-current, 0., .28)
    across=np.empty_like(x)
    fall=np.empty_like(x)
    for side in (-1, 1):
        sel=(y<0) if side<0 else (y>=0)
        cx, head, length, width = np.asarray(runoff_sources(seed, side)).T
        k=np.searchsorted((cx[1:]+cx[:-1])*.5, x[sel])
        across[sel]=(x[sel]-cx[k]) * (1-2*(k%2))/width[k]
        fall[sel]=(head[k]-z[sel])/length[k]
    return np.stack((course, across, fall), axis=1).astype('f')
