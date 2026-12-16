"""Shipboard detail for the quay view. Scene units are metres.

There is no claim to reproduce an individual liner. The passenger/cargo
ship in the 1926 sailing notice informs the silhouette in port.py; fittings,
weathering and the way the ship is secured are inferences for the model.
"""
from math import cos, sin, pi
from random import Random

import bpy
import bmesh
import numpy as np

import freight
import hawser
import hull_lines
import wheelhouse

IRON = '464741'
TAR = '2f302d'
HEMP = '806a4a'
AFT_PORTS = (-10, -9, -6, -5, -4, -1)


def remove_extra_scuttles(obj):
    # finish_quay's static hardware mesh includes eleven port assemblies
    # sharing an object with two ropes. Retain only
    # the six apertures present in the new near-side plating (port.py).
    mesh = obj.data
    colors = np.empty((len(mesh.loops), 4), 'f')
    mesh.color_attributes['Tint'].data.foreach_get('color_srgb', colors.ravel())
    rgb = np.rint(colors[::3, :3]*255).astype('i')
    mask = np.zeros(len(mesh.polygons), dtype=bool)
    for paint in ('776b58', '796b51', '2c3a39'):
        mask |= (rgb == list(bytes.fromhex(paint))).all(axis=1)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    remove = set()
    for i in np.flatnonzero(mask):
        face = bm.faces[int(i)]
        x = face.calc_center_median().x
        index = round((x-12.5)/1.5)
        if index not in AFT_PORTS:
            remove.update(face.verts)
    assert remove and all(mask[f.index] for v in remove for f in v.link_faces)
    bmesh.ops.delete(bm, geom=list(remove), context='VERTS')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()



FINISH = '貨輪・漆邊與錨孔距離'


def berth_coordinates(index, world):
    """Distances on the three berthed ships only. Zero is reserved for other ships."""
    v = hull_lines.VESSELS[index]
    _, _, shell = hull_lines.plating(index, v.hull)
    # The top of the antifouling paint follows the actual plate boundary,
    # including changes in sheer, freeboard and the rake of the stem.
    trace = np.array([shell(i, 3, -1) for i in range(len(hull_lines.LOFTS[v]))])
    x = world[:, 0]-hull_lines.CENTRES[index]
    height = world[:, 2]+1.65-np.interp(x, trace[:, 0], trace[:, 2])
    hawse = hull_lines.runoff_sources(index, -1)[-1][0]
    span = (.56, .82, .79)[index]
    return np.stack((height, (x-hawse)/span, np.full_like(x, .25*(index+1))), axis=1).astype('f')


def hull_material():
    """Spatially coherent drying, oxide and uneven gloss on painted steel."""
    mat = bpy.data.materials['06  Metal'].copy()
    mat.name = '貨輪・油漆鋼板與乾濕水線'
    nt = mat.node_tree
    link = nt.links.new
    shader = nt.nodes.get('Principled BSDF')
    under = shader.inputs['Base Color'].links[0].from_socket
    normal = shader.inputs['Normal'].links[0].from_socket
    rough = shader.inputs['Roughness'].links[0].from_socket
    shader.inputs['Metallic'].default_value = .132

    def node(kind, x, y, name):
        n = nt.nodes.new('ShaderNode' + kind)
        n.location = x, y
        n.label = name
        return n

    def math(op, a, b, x, y, name):
        n = node('Math', x, y, name)
        n.operation = op
        link(a, n.inputs[0])
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = b
        else:
            link(b, n.inputs[1])
        return n.outputs[0]

    def remap(v, lo, hi, a, b, x, y, name):
        n = node('MapRange', x, y, name)
        n.interpolation_type = 'SMOOTHSTEP'
        n.clamp = True
        link(v, n.inputs[0])
        for sock, value in zip(list(n.inputs)[1:5], (lo, hi, a, b)):
            sock.default_value = value
        return n.outputs[0]

    # A world-space datum lets the hull, drains and the independently built
    # rivet mesh share a single tide line across their different origins.
    world = node('NewGeometry', -2230, 1380, 'Metres').outputs['Position']

    def noise(scale, y, name):
        v = node('VectorMath', -2010, y, name)
        v.operation = 'MULTIPLY'
        v.inputs[1].default_value = scale
        link(world, v.inputs[0])
        n = node('TexNoise', -1780, y, name)
        n.inputs['Scale'].default_value = 1
        n.inputs['Detail'].default_value = 5
        n.inputs['Roughness'].default_value = .63
        link(v.outputs[0], n.inputs['Vector'])
        return n.outputs[0]

    runoff = noise((7.4, 7.4, .38), 1690, 'Narrow oxide streaks')
    wash = noise((1.42, 1.42, 1.22), 1260, 'Uneven paint renewal')
    chips = noise((34, 34, 35), 860, 'Salt at chipped paint')
    separate = node('SeparateXYZ', -1730, 540, 'Tide level')
    link(world, separate.inputs[0])
    # These coordinates exist only where the wharf-side hulls are fitted.
    # Distant ships and separate hardware retain their previous finish.
    plate = node('Attribute', -2290, -2100, 'Berth and painted edge')
    plate.attribute_name = FINISH
    sites = node('SeparateXYZ', -2070, -2100, 'Above coating, anchor span, berth')
    link(plate.outputs['Vector'], sites.inputs[0])
    height, offset, berth = sites.outputs[:]
    berthed = remap(berth, .01, .24, 0., 1., -1830, -2140, 'Berthed only')

    def palette(swatches, x, y, label):
        p = node('ValToRGB', x, y, label)
        elements = p.color_ramp.elements
        elements[0].position = .25
        elements[1].position = .75
        elements.new(.5)
        for elem, tone in zip(elements, swatches):
            elem.color = tuple(((k/255.+.055)/1.055)**2.4 for k in bytes.fromhex(tone)) + (1.,)
        link(berth, p.inputs[0])
        return p.outputs[0]

    def paint(fac, a, b, x, y, name):
        blend = node('MixRGB', x, y, name)
        link(fac, blend.inputs[0])
        link(a, blend.inputs[1])
        link(b, blend.inputs[2])
        return blend.outputs[0]

    def maintenance(index, wear, repairs):
        """Three channels along each ship, independent of viewing position.

        Red stores scouring of the boot top. Green and blue describe
        more recently coated and chalkier plates in the first two
        courses. The chosen lengths and wear are scene inferences.
        """
        v = hull_lines.VESSELS[index]
        _, _, plate_at = hull_lines.plating(index, v.hull)
        span = v.length
        along = math('MULTIPLY_ADD', separate.outputs['X'], 1./span,
                     -3960, -1780-510*index, 'Stern to stem')
        along.node.inputs[2].default_value = .5-hull_lines.CENTRES[index]/span
        stations = {-span*.5, span*.5, *(x for x, _ in wear)}
        patches = []
        for course, first, last, shift in repairs:
            # Butt endpoints are the actual station numbers on the shell.
            row = hull_lines.RIVETS[index][course]
            a, b = (plate_at(i, row, -1)[0] for i in (first, last))
            stations.update((a-.164, a+.164, b-.164, b+.164))
            patches.append((course, a, b, shift))
        assert len(stations) <= 32
        curve = node('ValToRGB', -3730, -1780-510*index, 'Plate maintenance %d' % index)
        link(along, curve.inputs[0])
        locations = sorted(stations)
        stops = curve.color_ramp.elements
        for x in locations[1:-1]:
            stops.new(x/span+.5)
        score = np.interp(locations, *zip(*wear))
        for stop, x, loss in zip(stops, locations, score):
            levels = [.5, .5]
            for row, a, b, shift in patches:
                if a < x < b:
                    levels[row] += shift
            stop.color = (float(loss), *levels, 1.)
        return curve.outputs[0]

    # The west hull has long intact runs. The nearer hull has several
    # isolated rubs, including a short worn length under the forefoot.
    # The eastern ship shows wider patches of unrenewed bottom paint.
    west = maintenance(0, ((-24., .08), (-19., .04), (-17., .74),
                           (-15., .23), (-12., .04), (.8, .08), (3.44, .47),
                           (5., .06), (15., .145), (19., .812), (21., .194),
                           (23., .07), (28., .32)),
                       ((0, 16, 22, -.17), (0, 28, 34, .229),
                        (1, 24, 30, -.218), (1, 42, 48, -.17)))
    middle = maintenance(1, ((-30., .107), (-22., .132), (-17., .893),
                             (-13., .127), (-5., .081), (1., .69),
                             (8., .104), (15., .716), (18., .39), (24., .135),
                             (27.3, .108), (29.1, .93), (30.6, .161), (32., .091),
                             (34.5, .117), (35.37, .987), (36.65, .221)),
                         ((0, 26, 31, .198), (0, 46, 51, -.158), (1, 34, 39, -.214)))
    east = maintenance(2, ((-40., .18), (-34., .675), (-27., .754), (-24., .17),
                           (-21., .098), (-17., .885), (-11., .51), (-5., .935),
                           (3., .28), (7., .838), (11., .78), (16., .281),
                           (23., .119), (26., .866), (33., .715), (36., .334),
                           (40., .877)),
                       ((0, 15, 22, .226), (0, 29, 36, -.176), (1, 41, 48, .208)))
    pair = paint(remap(berth, .31, .46, 0., 1., -3750, -3460, 'First two berths'),
                 west, middle, -3370, -1990, 'West and middle')
    choice = paint(remap(berth, .57, .69, 0., 1., -3490, -3360, 'Eastern berth'),
                   pair, east, -3130, -2350, 'Local paint history')
    grades = node('SeparateXYZ', -2900, -2270, 'Scouring, low plate, second plate')
    link(choice, grades.inputs[0])
    scoured, lower, upper = grades.outputs[:]

    # Keep the water datum fixed. On the exposed strake use a slower
    # horizontal wash under small islands of old coating. Replace both
    # sides of the mesh colour break so the straight line cannot show
    # through the irregular paint edge.
    lane = noise((.367, .198, 1.137), -2615, 'Runs of renewed bottom paint')
    flaked = remap(chips, .291, .719, -.019, .024, -1830, -2955, 'Flecks at the edge')
    loss = remap(wash, .307, .683, -.018, .022, -1820, -3250, 'Scuffed islands')
    crest = remap(lane, .312, .661, -.039, .031, -1540, -2605, 'Uneven scrub line')
    grain = math('ADD', flaked, loss, -1550, -3025, 'Lost edge')
    ragged = remap(scoured, .093, .873, .076, 1.18, -2940, -3130, 'Extent of abrasion')
    grain = math('MULTIPLY', grain, ragged, -2650, -3250, 'Concentrated chipping')
    firm = remap(scoured, .081, .891, .294, 1., -2930, -3490, 'Persistent paint')
    crest = math('MULTIPLY', crest, firm, -2630, -3530, 'Gentler intact edge')
    lift = remap(wash, .324, .662, .004, .049, -2910, -3860, 'Loss of topmost coat')
    broken = remap(scoured, .48, .951, 0., 1., -2920, -4180, 'Isolated rubbing')
    bite = math('MULTIPLY', lift, broken, -2660, -3910, 'Hollows at worn edge')
    fringe = math('ADD', crest, grain, -2380, -3240, 'Gradual wear')
    wear = math('ADD', fringe, bite, -1315, -2750, 'Feathered paint margin')
    edge = math('ADD', height, wear, -1090, -2735, 'Distance from surviving paint')
    red = remap(edge, -.011, .013, 1., 0., -865, -2810, 'Lower coat')
    primer = palette(('6e372e', '7e4537', '6b4034'), -921, -3240, 'Bottom paint by ship')
    freeboard = palette(tuple(v.hull for v in hull_lines.VESSELS[:3]), -1350, -3530, 'Matching topsides')
    # Worn and wet areas read darker, keeping the same oxide hue. Do
    # not recolour the steel above the intact edge or the old salt band.
    bottom = node('VectorMath', -660, -3490, 'Scrubbed bottom paint')
    bottom.operation = 'SCALE'
    link(primer, bottom.inputs[0])
    strength = remap(scoured, .142, .898, 1.036, .714, -1070, -3810, 'Abraded pigment')
    link(strength, bottom.inputs['Scale'])
    border = paint(red, freeboard, bottom.outputs[0], -535, -2850, 'Feather both colours')
    neck = math('ABSOLUTE', height, 0., -1560, -2115, 'Distance from original cut')
    cover = remap(neck, .024, .137, 1., 0., -1315, -2115, 'Hide original paint break')
    base = remap(height, -.104, -.026, .821, 0., -1290, -2395, 'Retain texture under water')
    extent = math('MAXIMUM', base, cover, -1042, -2100, 'Narrow transition')
    belt = math('MULTIPLY', extent, berthed, -832, -2160, 'Only the antifouling strip')
    under = paint(belt, under, border, -235, -2350, 'Renewed antifouling')

    # Wet to dry over ~30 cm. A secondary ragged edge above the water
    # separates recent splash from intermittent algae on the boot topping.
    level = math('ADD', separate.outputs['Z'],
                 math('MULTIPLY', wash, .64, -1490, 690, 'Ripple margin'),
                 -1280, 720, 'z plus ripples')
    drying = remap(lane, .32, .684, -.115, .127, -1540, -3870, 'Longitudinal drying')
    drying = math('MULTIPLY', drying, berthed, -1310, -3910, 'Along the apron')
    level = math('ADD', level, drying, -1109, -3850, 'Damp patches')
    wet = remap(level, -1.28, -.96, 1, 0, -1050, 724, 'Splash line')
    worn = math('ADD', runoff, math('MULTIPLY', wash, .64, -1520, 1260, 'Local stain'),
                -1290, 1560, 'Rust catchments')
    # The packed coordinates follow each sheer line, including the inner
    # and outer faces of the ship. Only the three berthed hulls have them.
    field = node('Attribute', -2290, 3080, 'Actual riveting, hawse and drains')
    field.attribute_name = hull_lines.ATTRIBUTE
    coords = node('SeparateXYZ', -2070, 3080, 'Course, offset and drop')
    link(field.outputs['Vector'], coords.inputs[0])
    course, cross, fall = coords.outputs[:]
    bleed = noise((24., 6., 1.27), 2190, 'Broken rivulets')
    jitter = remap(wash, .25, .74, -.245, .232, -1800, 2590, 'Drift across paint')
    path = math('ADD', cross, jitter, -1540, 2730, 'From each lip')
    distance = math('MULTIPLY', path, path, -1330, 2770, 'Cross section')
    tips = remap(bleed, .29, .72, -.115, .16, -1790, 2170, 'Broken tips')
    drop = math('ADD', fall, tips, -1540, 2250, 'Variable length')
    taper = remap(drop, -.03, 1., 1., 0., -1330, 2340, 'Narrower towards tail')
    n = node('MapRange', -1080, 2680, 'Trace below outlet')
    n.clamp = True
    n.interpolation_type = 'SMOOTHSTEP'
    link(distance, n.inputs[0])
    link(math('MAXIMUM', taper, .0001, -1300, 2040, 'End cap'), n.inputs[2])
    n.inputs[3].default_value = 1.
    n.inputs[4].default_value = 0.
    lip = remap(fall, .001, .052, 0., 1., -1050, 2190, 'Below the fittings only')
    drain = math('MULTIPLY', n.outputs[0], taper, -822, 2680, 'Fade with fall')
    drain = math('MULTIPLY', drain, lip, -590, 2680, 'Source edge')
    flow = remap(bleed, .28, .69, .17, .98, -785, 2320, 'Residual oxide')
    trail = math('MULTIPLY', drain, flow, -366, 2560, 'Water from outlet')
    # Abrasion at the stockless anchor follows its actual seats. A
    # short scuff at either palm is distinct from the finer drips below.
    # Offset the run slightly towards the shank and let it taper with fall.
    wind = remap(fall, .018, .823, -.112, .139, -2150, 4410, 'Beneath the shank')
    swing = math('ADD', offset, wind, -1920, 4380, 'Across the anchor')
    skew = remap(wash, .29, .678, -.166, .142, -2140, 3930, 'Interrupted sweep')
    track = math('ADD', swing, skew, -1690, 4320, 'Paint at palm contact')
    width = math('ABSOLUTE', track, 0., -1490, 4290, 'Forward and after palms')
    heel = remap(fall, .04, .401, .712, .339, -1730, 3980, 'Closing towards the heel')
    bight = math('SUBTRACT', width, heel, -1250, 4280, 'Bearing marks')
    radius = math('ABSOLUTE', bight, 0., -1035, 4250, 'To either side')
    arc = remap(radius, .024, .246, .521, 0., -830, 4240, 'Shallow arcs')
    # Allow one palm to rub harder than its mate. The west ship's
    # wear is aft of the shank, while the others bear more to the bow.
    set_over = remap(berth, .245, .562, -.957, .983, -1950, 5250, 'Bias at the palm')
    bearing = math('MULTIPLY', track, set_over, -1710, 5220, 'Prefer one flank')
    contact = remap(bearing, -.538, .521, .393, 1., -1500, 5050, 'Scuffed side')
    arc = math('MULTIPLY', arc, contact, -670, 4860, 'Unequal contact')
    ends = remap(fall, .21, .489, 1., 0., -1260, 3930, 'Palm reach')
    polish = math('MULTIPLY', arc, ends, -616, 4200, 'Wear at the iron')
    fleck = remap(chips, .352, .652, .036, .826, -810, 3880, 'Broken oxide')
    scratches = math('MULTIPLY', polish, fleck, -407, 4150, 'Scratches in the coating')
    bead = remap(width, .029, .231, .466, 0., -823, 4610, 'Narrow trace under chain')
    drip = math('MULTIPLY', bead, flow, -552, 4610, 'Uneven drainage')
    tail = remap(fall, .438, .963, .891, 0., -795, 4940, 'Vanishing deposit')
    drip = math('MULTIPLY', drip, tail, -317, 4610, 'Intermittent drips')
    start = remap(fall, -.034, .081, 0., 1., -361, 3860, 'Start at hawse rim')
    reach = math('MULTIPLY', berthed, start, -108, 3920, 'Berthed anchor only')
    deposit = math('MAXIMUM', scratches, drip, -80, 4330, 'Scuff and wash')
    deposit = math('MULTIPLY', deposit, reach, 154, 4220, 'Clear of unrelated ironwork')
    trail = math('MAXIMUM', trail, deposit, 388, 4080, 'Claw and outlet residue')
    # Blisters collect below each raised lap, with a clean break above.
    phase = math('SUBTRACT', course, .042, -1740, 3350, 'Seat over rivets')
    phase = math('FRACT', phase, 0., -1530, 3350, 'From one lap to the next')
    below = math('ADD', phase, tips, -1310, 3440, 'Interrupted seam bleed')
    rust = remap(below, .69, 1., 0., .98, -1090, 3440, 'Below the plate lip')
    cut = remap(phase, .962, .999, 1., 0., -1100, 3140, 'Clean upper lip')
    active = remap(course, .09, .56, 0., 1., -1530, 3000, 'On shell courses')
    seam = math('MULTIPLY', cut, rust, -828, 3360, 'Bolt head fall')
    seam = math('MULTIPLY', seam, active, -595, 3320, 'Along the sheer')
    lips = math('MAXIMUM', wet, seam, -367, 3250, 'Rivet rows and waterline')
    decay = remap(worn, .832, 1.103, 0., .605, -312, 2135, 'Pitting')
    seams = math('MULTIPLY', lips, decay, -81, 2940, 'Localized oxide')
    stain = math('MAXIMUM', trail, seams, 126, 2610, 'Iron exposed')
    # A chalked patch retains the same undertone as the surrounding
    # steel. Old passes of water interrupt it along the length of the hull.
    # Apply it below rust and salt, above the red and clear of the fittings.
    patchiness = noise((.215, .187, 3.78), -1608, 'Scraped flanks')
    rise = remap(course, .043, .217, 0., 1., -3890, 2460, 'Above the bottom paint')
    stop = remap(course, 1.758, 1.99, 1., 0., -3890, 2080, 'Below the second lap')
    skin = math('MULTIPLY', rise, stop, -3650, 2320, 'Two lowest strakes')
    skin = math('MULTIPLY', skin, berthed, -3400, 2270, 'Berthed plates')
    seamline = remap(course, .981, 1.031, 0., 1., -3870, 1770, 'First lap')
    delta = math('SUBTRACT', upper, lower, -3660, 1370, 'Paint either side of lap')
    value = math('MULTIPLY', delta, seamline, -3420, 1570, 'Cross the lap')
    value = math('ADD', value, lower, -3200, 1620, 'Apparent plate age')
    coat = math('SUBTRACT', value, .5, -2990, 1660, 'Aged or renewed')
    motion = remap(patchiness, .354, .653, -.108, .162, -3790, 880, 'Wash along the hull')
    streaks = math('MULTIPLY', scoured, motion, -3560, 990, 'Local streaking')
    rub = math('ADD', coat, streaks, -2730, 1220, 'Worn and refreshed patches')
    feather = remap(wash, .308, .682, .592, 1.14, -3360, 620, 'Interrupted fresh paint')
    rub = math('MULTIPLY', rub, feather, -2520, 1010, 'Dappled pigment')
    change = math('MULTIPLY', rub, skin, -2290, 1000, 'Coating wear')
    layer = node('VectorMath', -495, -1750, 'Paint by strake')
    layer.operation = 'SCALE'
    link(under, layer.inputs[0])
    link(math('ADD', change, 1., -620, -1970, 'Retain the hue'), layer.inputs['Scale'])
    under = layer.outputs[0]
    oxide = node('ValToRGB', -1020, 1160, 'Oxide and coal dust')
    ramp = oxide.color_ramp
    ramp.elements[0].position = .31
    ramp.elements[0].color = (.029, .020, .014, 1)
    ramp.elements[1].position = .69
    ramp.elements[1].color = (.203, .088, .036, 1)
    ramp.elements.new(.53).color = (.078, .036, .018, 1)
    link(chips, oxide.inputs[0])
    weather = node('MixRGB', -668, 1490, 'Paint worn through')
    link(stain, weather.inputs[0])
    link(under, weather.inputs[1])
    link(oxide.outputs[0], weather.inputs[2])
    shade = node('MixRGB', -430, 1320, 'Algae on damp steel')
    streaked = remap(runoff, .29, .74, .31, .83, -736, 501, 'Streaks at splash line')
    link(math('MULTIPLY', wet, streaked, -713, 788, 'Damp pigment'), shade.inputs[0])
    link(weather.outputs[0], shade.inputs[1])
    shade.inputs[2].default_value = (.018, .026, .018, 1)
    patch = node('VectorMath', 28, 1107, 'Weathered paint')
    patch.operation = 'SCALE'
    link(shade.outputs[0], patch.inputs[0])
    link(remap(wash, .24, .75, .75, 1.16, -255, 904, 'Paint variation'), patch.inputs['Scale'])
    # Chipped boot-topping, irregular on a centimetre scale. The faded
    # stripe survives in isolated patches above the wet antifouling layer.
    salt = math('ADD', separate.outputs['Z'],
                math('MULTIPLY', chips, .157, -1470, 100, 'Chipped border'),
                -1250, 92, 'Worn edge')
    drift = math('MULTIPLY', drying, -.61, -833, -3690, 'Remnants of an older stripe')
    salt = math('ADD', salt, drift, -541, -3690, 'Old watermark')
    fade = remap(salt, -.987, -.962, 0, 1, -1035, 76, 'Lower edge')
    fade2 = remap(salt, -.858, -.826, 1, 0, -1035, -194, 'Upper edge')
    stripe = math('MULTIPLY', fade, fade2, -786, 83, 'Boot topping')
    # Old paint survives in broken lengths. Vary this along the hull and
    # across berths without stamping a uniform bright stripe on every boat.
    retained = remap(patchiness, .426, .584, .001, .72, -1076, -1497, 'Scoured between fenders')
    scour = remap(lane, .349, .597, .906, .064, -1196, -4270, 'Erased stretches')
    scour = math('MULTIPLY', scour, berthed, -975, -4250, 'Wear at berth')
    missing = math('MULTIPLY', retained, scour, -746, -4230, 'Missing paint')
    retained = math('SUBTRACT', retained, missing, -545, -4200, 'Retained islands')
    stripe = math('MULTIPLY', stripe, retained, -649, -423, 'Faded paint')
    flake = remap(chips, .321, .629, .046, .64, -809, -219, 'Scoured paint')
    rubbed = node('MixRGB', 204, 1220, 'Worn off-white stripe')
    link(math('MULTIPLY', stripe, flake, -518, 14, 'Paint residue'), rubbed.inputs[0])
    link(patch.outputs[0], rubbed.inputs[1])
    rubbed.inputs[2].default_value = (.243, .211, .154, 1)
    link(rubbed.outputs[0], shader.inputs['Base Color'])
    gloss = remap(wet, .1, .88, 1, .41, -404, 690, 'Air-dried to wet')
    dry = remap(runoff, .31, .72, .882, 1.096, -391, 438, 'Worn enamel')
    varied = math('MULTIPLY', rough, dry, -154, 529, 'Chalky and polished paint')
    gloss = math('MULTIPLY', varied, gloss, 57, 650, 'Reflectance')
    dull = math('MULTIPLY', change, .56, 82, 185, 'Loss of gloss with chalking')
    factor = math('ADD', dull, 1., 279, 119, 'Retain the metal texture')
    link(math('MULTIPLY', gloss, factor, 311, 444, 'Surface of each strake'), shader.inputs['Roughness'])
    bump = node('Bump', 123, -660, 'Pitted steel')
    bump.inputs['Strength'].default_value = .47
    bump.inputs['Distance'].default_value = .0048
    link(chips, bump.inputs['Height'])
    link(normal, bump.inputs['Normal'])
    rolled = node('Bump', 322, -714, 'Uneven rolled plate')
    # Broad distortions along the plate, separate from pebbled paint.
    ripple = noise((3.7, 3.7, 6.4), -1100, 'Shallow dents')
    dents = math('MULTIPLY', ripple, .27, -1128, -1080, 'Small dents')
    bend = math('ADD', wash, dents, -819, -1100, 'Distortion along sheet')
    rolled.inputs['Strength'].default_value = .38
    rolled.inputs['Distance'].default_value = .054
    link(bend, rolled.inputs['Height'])
    link(bump.outputs[0], rolled.inputs['Normal'])
    link(rolled.outputs[0], shader.inputs['Normal'])
    return mat


def anchor_finish(cast):
    """Separate patina and polish on the three sets of castings."""
    nt=cast.node_tree
    link=nt.links.new
    shader=nt.nodes.get('Principled BSDF')
    fields={node.label:node for node in nt.nodes}
    # The material is a copy of the steel shader. Repainting plates does
    # not repaint the anchor, even where a palm rests against a lower lap.
    link(fields['Renewed antifouling'].outputs[0], fields['Paint worn through'].inputs[1])
    key=fields['Above coating, anchor span, berth'].outputs[2]
    tint=nt.nodes.new('ShaderNodeValToRGB')
    tint.label='Patina of iron castings'
    tint.location=(535,2300)
    stops=tint.color_ramp.elements
    stops[0].position=.25
    stops[1].position=.75
    stops.new(.5)
    for stop,colour in zip(stops,((.844,.906,.924),(.971,.968,.953),(1.,.898,.782))):
        stop.color=(*colour,1.)
    link(key,tint.inputs[0])
    gain=nt.nodes.new('ShaderNodeVectorMath')
    gain.location=(864,1870)
    gain.operation='MULTIPLY'
    link(shader.inputs['Base Color'].links[0].from_socket,gain.inputs[0])
    link(tint.outputs[0],gain.inputs[1])
    link(gain.outputs[0],shader.inputs['Base Color'])
    rubbed=nt.nodes.new('ShaderNodeMath')
    rubbed.location=(675,2630)
    rubbed.operation='MULTIPLY_ADD'
    link(fields['Wear at the iron'].outputs[0],rubbed.inputs[0])
    rubbed.inputs[1].default_value=-.281
    rubbed.inputs[2].default_value=.793
    link(rubbed.outputs[0],shader.inputs['Roughness'])


def fittings():
    """Near-side details referenced to the aft mast and existing scuttles."""
    g = freight.geo
    rng = Random(249)
    def tube(a, b, radius, color=IRON, material='metal'):
        g.rod(a, b, radius, color, material, 7)

    def line(points, radius, color=IRON, material='metal'):
        for a, b in zip(points, points[1:]):
            tube(a, b, radius, color, material)

    with g.at((12.5, -72, -1.65)):
        hawser.fender(g,-19.56, 5.701, 1.15, 1.46, .21)
        hawser.fender(g,-7.081, 5.706, 1.34, 1.19, .171)
        # The aft scuttles get shallow rain brows, hinges and compression dogs
        # instead of a second complete row of identical brass circles.
        for j in AFT_PORTS:
            x = j * 1.5
            y = 5.417 - max(0, abs(x)-10)*.002 + .126
            line([(x + .21*cos(i*pi/16), y, 2.445+.207*sin(i*pi/16))
                  for i in range(1, 16)], .021, TAR)
            g.box((x-.183, y, 2.445), (.05, .036, .124), IRON, 'metal')
            for dz in (-.08, .08):
                tube((x+.115, y-.02, 2.445+dz), (x+.187, y+.016, 2.445+dz), .017, '8a795d')
        for x, y in hull_lines.INBOARD:
            g.box((x,y,3.788),(.43,.036,.126),TAR,'metal')
            g.box((x,y+.022,3.781),(.37,.025,.087),'111415','metal')
            g.box((x,y+.047,3.733),(.425,.135,.028),'545049','metal')
            for dx in (-.211, .211):
                g.box((x+dx,y+.067,3.782),(.027,.097,.114),IRON,'metal')
        # The seaward scuppers sit on the bulwark. All the riveting
        # is already on the continuous hull plating in the source mesh.
        for x in hull_lines.OUTBOARD:
            y=-(5.50-max(0,abs(x)-10)*(.003 if x<0 else .006))*.99979-.014
            g.box((x,y,3.763),(.41,.064,.135),TAR,'metal')
            g.box((x,y-.051,3.757),(.349,.064,.093),'171c1a','metal')
            g.box((x,y-.043,3.697),(.449,.135,.035),'685849','metal')
        # The engaged drums and their falls are modelled together in port.py.
        # The pipe runs lead along the inboard face of the bulwark.
        for j in range(2):
            z = 3.79 + j * .113
            line([(-20.4,4.51,z),(-11.2,4.51,z),(-10.81,4.16,z),(-10.47,4.16,z)],
                 .042, '786c58')
            for k in range(6):
                x = -19.8 + k*1.64
                tube((x-.048,4.51,z),(x+.048,4.51,z),.056)
                g.box((x,4.51,3.746),(.086,.138,.185),TAR,'metal')
        # Independent backstays and turnbuckle seats on the near rail.
        for x, y, h in ((-20.36,5.01,16.24), (-19.67,5.08,16.21),
                        (-15.64,5.11,19.12),(-14.92,5.08,19.22)):
            g.box((x,y,3.82),(.19,.174,.40),TAR,'metal')
            a, b = (x,y,3.947), (-18,.043,h)
            def interpolate(t):
                return tuple(p+t*(q-p) for p,q in zip(a,b))
            tube(a,interpolate(.043),.021)
            tube(interpolate(.043),interpolate(.073),.046,'685b49')
            tube(interpolate(.073),b,.014, TAR)
        # A slack heaving line breaks up the rigid rail without altering its path.
        path=[]
        for x,y,z,drop in [(-22.1,5.402,4.765,.0),(-20.34,5.47,4.765,.36),
                           (-18.86,5.536,4.744,.64),(-17.25,5.534,4.752,.32),
                           (-15.47,5.547,4.735,.57),(-13.69,5.57,4.728,.375)]:
            if path:
                u,v,w = path[-1]
                for j in range(1,15):
                    t = j/14
                    path.append((u+(x-u)*t,v+(y-v)*t+.075*sin(t*pi),w+(z-w)*t-4*t*(1-t)*drop))
            else:
                path.append((x,y,z))
        line(path, .018, '998160', 'straw')


def sash_glass(mesh,world,glass):
    """Thin panes transmit light into the cabin and reflect at grazing angles."""
    original = mesh.materials.find('07  Glass')
    assert original >= 0
    slots = np.empty(len(mesh.polygons), 'i')
    mesh.polygons.foreach_get('material_index', slots)
    ids = np.flatnonzero(slots == original)
    loops = np.empty(len(mesh.loops), 'i')
    mesh.loops.foreach_get('vertex_index', loops)
    local = world[loops.reshape(-1,3)[ids]] - (hull_lines.CENTRES[1],-72.,-1.65)
    selected = ids[wheelhouse.panes(local)]
    assert len(selected) == 72, 'Expected two panes at each of eighteen windows'
    panes = glass.copy()
    panes.name = wheelhouse.GLAZING
    tree = panes.node_tree
    shader = tree.nodes.get('Principled BSDF')
    output = tree.nodes.get('Material Output')
    def make(kind,x,y):
        node = tree.nodes.new('ShaderNode' + kind)
        node.location = x,y
        return node
    link = tree.links.new
    fresnel = make('Fresnel', 495, -386)
    fresnel.inputs['IOR'].default_value = 1.52
    link(shader.inputs['Normal'].links[0].from_socket, fresnel.inputs['Normal'])
    angle = make('MapRange', 758, -362)
    angle.inputs['To Min'].default_value = .63
    angle.inputs['To Max'].default_value = .035
    link(fresnel.outputs[0], angle.inputs['Value'])
    thin = make('BsdfTransparent', 788, -603)
    thin.inputs[0].default_value = (.898, .954, .947, 1.)
    mask = make('MixShader', 1047, 32)
    link(angle.outputs[0], mask.inputs[0])
    link(shader.outputs[0], mask.inputs[1])
    link(thin.outputs[0], mask.inputs[2])
    output.location = (1300, 32)
    link(mask.outputs[0], output.inputs['Surface'])
    slots[selected] = len(mesh.materials)
    mesh.materials.append(panes)
    mesh.polygons.foreach_set('material_index', slots)


def apply(scene):
    ships = [o for o in scene.objects if o.get('source_name', '').startswith(('繫泊貨輪 ', '錨地'))]
    assert len(ships) == 8
    coll = bpy.data.collections.new('貨輪・甲板與繫泊')
    scene.collection.children.link(coll)
    detail = freight._legacy('貨輪・繫泊舷側', fittings, coll)
    del detail['freight']
    detail['vessel_detail'] = True
    remove_extra_scuttles(bpy.data.objects['貨輪 • 鉚釘、舷窗與盤索'])
    coat = hull_material()
    cast=coat.copy()
    cast.name='錨與錨鏈孔・鑄鐵'
    cs=cast.node_tree.nodes.get('Principled BSDF')
    anchor_finish(cast)
    cs.inputs['Metallic'].default_value=.27
    cs.inputs['Specular IOR Level'].default_value=.24
    glass = bpy.data.materials['07  Glass'].copy()
    glass.name = '貨輪・舷窗與艙室窗玻璃'
    bs = glass.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Transmission Weight'].default_value = .219
    bs.inputs['Roughness'].default_value = .151
    bs.inputs['Coat Weight'].default_value = .782
    bs.inputs['Coat Roughness'].default_value = .069
    # Irregular reflections off small panes. Anchor the noise to the glass.
    nt = glass.node_tree
    grain = nt.nodes.new('ShaderNodeTexNoise')
    grain.location = (-975,-640)
    grain.inputs['Scale'].default_value = 2.9
    grain.inputs['Detail'].default_value = 2.1
    tex = nt.nodes.new('ShaderNodeTexCoord')
    tex.location = (-1184,-641)
    nt.links.new(tex.outputs['Object'], grain.inputs['Vector'])
    uneven = nt.nodes.new('ShaderNodeBump')
    uneven.location = (96,-681)
    uneven.inputs['Distance'].default_value = .029
    uneven.inputs['Strength'].default_value = .56
    nt.links.new(grain.outputs[0], uneven.inputs['Height'])
    nt.links.new(uneven.outputs[0], bs.inputs['Normal'])
    nt.links.new(uneven.outputs[0], bs.inputs['Coat Normal'])
    # Soft dust deposits catch light differently from the wiped parts
    # of a pane. Tint is still the actual pigment of each pane underneath.
    tint = bs.inputs['Base Color'].links[0].from_socket
    haze = nt.nodes.new('ShaderNodeTexNoise')
    haze.location = (-990, -1064)
    haze.inputs['Scale'].default_value = 4.7
    haze.inputs['Detail'].default_value = 4.1
    nt.links.new(tex.outputs['Object'], haze.inputs['Vector'])
    uneven.inputs['Distance'].default_value = .017
    for i,(socket,lo,hi) in enumerate((('Roughness',.054,.287),('Specular IOR Level',.801,.419))):
        node = nt.nodes.new('ShaderNodeMapRange')
        node.location = (-283, -948-317*i)
        node.interpolation_type = 'SMOOTHSTEP'
        nt.links.new(haze.outputs[0], node.inputs[0])
        for pin,val in zip(list(node.inputs)[1:5],(.342,.618,lo,hi)):
            pin.default_value=val
        nt.links.new(node.outputs[0], bs.inputs[socket])
    wash = nt.nodes.new('ShaderNodeVectorMath')
    wash.location = (49, 390)
    wash.operation = 'SCALE'
    nt.links.new(tint, wash.inputs[0])
    nt.links.new(haze.outputs[0], wash.inputs['Scale'])
    nt.links.new(wash.outputs[0], bs.inputs['Base Color'])
    bpy.context.view_layer.update()
    for obj in ships + [detail, bpy.data.objects['貨輪 • 鉚釘、舷窗與盤索']]:
        label = obj.get('source_name', '')
        if label.startswith('繫泊貨輪 ') or obj not in ships:
            index = int(label.split()[-1]) if label.startswith('繫泊貨輪 ') else 1
            mesh = obj.data
            pos = np.empty((len(mesh.vertices), 3), 'f')
            mesh.vertices.foreach_get('co', pos.ravel())
            matrix = np.asarray(obj.matrix_world)
            world = pos @ matrix[:3, :3].T + matrix[:3, 3]
            attr = mesh.attributes.new(hull_lines.ATTRIBUTE, 'FLOAT_VECTOR', 'POINT')
            coords = hull_lines.surface_coordinates(index, world)
            assert np.isfinite(coords).all()
            attr.data.foreach_set('vector', coords.ravel())
            if label.startswith('繫泊貨輪 '):
                paint = mesh.attributes.new(FINISH, 'FLOAT_VECTOR', 'POINT')
                paint.data.foreach_set('vector', berth_coordinates(index, world).ravel())
            if label == '繫泊貨輪 1':
                sash_glass(mesh,world,glass)
            mesh.update()
        for slot in obj.material_slots:
            if slot.material.name in ('06  Metal', '船體 • 風化鐵板'):
                slot.material = coat
            elif slot.material.name == '15  Dark' and obj.get('source_name','').startswith('繫泊貨輪 '):
                slot.material = cast
            elif slot.material.name == '07  Glass':
                slot.material = glass
    print('Vessel', len(ships), 'ships,', len(detail.data.polygons), 'additional near-side triangles')
