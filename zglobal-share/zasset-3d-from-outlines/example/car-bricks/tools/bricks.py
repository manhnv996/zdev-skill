"""Hatchback in bricks: every brick is a solid with chamfered edges (../../kit/solids.py), placed on the joints traced from the
normalised views.

  python bricks.py        (writes ../model/hatch-bricks.glb and ../model/hatch-bricks.json)

Metres: f forward from the rear axle, x to the car's left, h up. Outlines are drawn on (f, h) for the sides and on (x, h) for the
ends. The flanks are big plates with clear borders, as the owner asked for Mint: do not cut them into small bricks.
"""
import json
import sys

import numpy as np

from normalize_views import HERE, SPEC

sys.path.insert(0, str(HERE.parent))
from rig_glb import export  # noqa: E402
from solids import BODY, GAP, arch_piece, bar, box, end, loft, put, rail, shrink, side, stud, sweep, tone, turned  # noqa: E402

WHEELS = HERE / 'wheels.glb'                             # a GLB with Steer_FL.. and Wheel_FL.. nodes, tyre material named 'rubber'
COLOUR = dict(paint='F7C22E', paintLight='FFCB3C', paintDeep='EFB824', roof='3A3E41', roofTop='34383B', rubber='2B2E30', gap='17191A', deep='101213',
              glass='284A62', stud='24282B', inside='4C7597', cream='F6EBDD', lens='8E9498', lensDark='6E7478', red='C4161C', redLight='DE2A2C', mirror='8FA3AE')
ROUGH = dict(paint=.32, paintLight=.32, paintDeep=.32, roof=.36, roofTop=.36, rubber=.45, gap=.9, deep=.9, glass=.12, stud=.3, inside=.8, cream=.35, lens=.2, lensDark=.25, red=.22, redLight=.22, mirror=.15)
ALPHA = dict(glass=.50)                                  # glass and the block behind it have Mint's colours

HUB, BASE = SPEC['tyre_radius'], SPEC['wheelbase']
DOOR, LOW, STRIP, SILL, ROOT, ARCH_X, FRONT, REAR = .786, .796, .804, .806, .800, .840, .752, .758
ROWS = (.285, .360, .520, .690, .845, .945)               # courses of the flank, the same in all three pictures
B, FD, RD = .955, 2.055, .073                             # joints: between the doors, front door / wing, rear door / quarter
OUT, MID, IN = .440, .402, .345                           # wheel arch: outer edge, foot of the slope, opening
WALL = dict(edge=.011, gap=.012)


def cabin(f, h):
    """Half width of the cabin: narrower towards the windscreen and the roof."""
    low, high = np.interp(f, [-.35, 2.25], [.715, .678]), np.interp(f, [0, 1.85], [.566, .545])
    return low - (h - .945) / .43 * (low - high)


ring = lambda f0, r, a0, a1, n: [(f0 + r * np.cos(t), HUB + r * np.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]
on_arch = lambda h, r=OUT: float(np.sqrt(r * r - (h - HUB) ** 2))     # how far from the axle the arch's edge is at height h
angle = lambda h: float(np.degrees(np.arcsin((h - HUB) / OUT)))


def cores():
    well = lambda f0: ring(f0, .415, 0, 180, 13)
    low = [(-.50, .165)] + [(f, max(h, .165)) for f, h in [(-.415, .165)] + well(0)[::-1] + [(.415, .165), (BASE - .415, .165)] + well(BASE)[::-1] + [(BASE + .415, .165)]]
    outline = low + [(2.98, .165), (2.98, .56), (2.72, .80), (2.40, .86), (-.30, .86), (-.30, .66), (-.50, .60)]
    put(loft([(-.725, h, f) for f, h in outline], [(.725, h, f) for f, h in outline], 'gap', .001, hidden=False), False)
    box(-.455, .455, .165, .70, -.50, 2.95, 'gap', .001, False)              # clear of the inside front tyre at full lock
    box(-.52, .52, .66, .915, -.46, 2.40, 'gap', .001, False)
    box(-.34, .34, .60, .84, 2.35, 2.78, 'gap', .001, False)
    box(-.55, .55, .62, .915, -.42, -.05, 'gap', .001, False)


def interior():
    """Dark block behind the glass, as in Mint: the windows look tinted and nobody sees through the car (the concept draws seats).
    It reaches the pillars: a narrower one lets a strip of light through beside them."""
    low, high = [(.61, .935, 2.13), (-.61, .935, 2.13), (-.61, .935, -.36), (.61, .935, -.36)], [(.487, 1.40, 1.79), (-.487, 1.40, 1.79), (-.487, 1.40, .07), (.487, 1.40, .07)]
    put(loft(low, high, 'inside', .001, hidden=False), False)


def flanks():
    h = ROWS
    # front door, rear door: courses of big plates, joints as drawn
    front_edge = lambda q: BASE - on_arch(q)
    side([(front_edge(h[1]), h[1]), (front_edge(h[0]), h[0]), (B, h[0]), (B, h[1])], 'paint', LOW, **WALL)
    edge = [(front_edge(q), q) for q in np.linspace(h[2], h[1], 5)]
    side(edge + [(1.320, h[1]), (1.320, h[2])], 'paint', LOW, **WALL)
    side([(1.320, h[2]), (1.320, h[1]), (B, h[1]), (B, h[2])], 'paint', LOW, **WALL)
    side([(FD, h[3])] + [(front_edge(q), q) for q in np.linspace(BASE and .5 * (h[2] + h[2]) + .045, h[2], 3)] + [(1.700, h[2]), (1.700, h[3])], 'paint', DOOR, **WALL)
    side([(1.700, h[3]), (1.700, h[2]), (B, h[2]), (B, h[3])], 'paint', DOOR, **WALL)
    side([(FD, h[4]), (FD, h[3]), (1.560, h[3]), (1.560, h[4])], 'paint', DOOR, **WALL)
    side([(1.560, h[4]), (1.560, h[3]), (B, h[3]), (B, h[4])], 'paint', DOOR, **WALL)
    for lo, hi, x in ((0, 1, LOW), (1, 2, LOW), (2, 3, DOOR)):
        side([(B, h[hi]), (B, h[lo])] + [(on_arch(q), q) for q in np.linspace(h[lo], h[hi], 6)], 'paint', x, **WALL)
    side([(B, h[4]), (B, h[3]), (.520, h[3]), (.520, h[4])], 'paint', DOOR, **WALL)
    top = lambda a, b: [(f, HUB + np.sqrt(OUT ** 2 - f * f)) for f in np.linspace(a, b, 6)]
    low = on_arch(h[3])
    side([(.520, h[4]), (.520, h[3])] + top(low, RD) + [(RD, h[4])], 'paint', DOOR, **WALL)
    side([(RD, h[4])] + top(RD, -low) + [(-.330, h[3]), (-.330, h[4])], 'paint', DOOR, **WALL)
    # bevelled strip under the windows
    belt = [(.64, h[4] + GAP), (STRIP, h[4] + GAP), (STRIP, h[4] + .050), (.752, h[5]), (.64, h[5])]
    for a, b in ((B, FD), (RD, B), (-.330, RD)):
        rail(belt, a + .009, b - .009, 'paint', .007)
    # sills: a row of studs on a long black beam
    for a, b in ((on_arch(.2, IN), .62), (.62, 1.95), (1.95, BASE - on_arch(.2, IN))):
        side([(b, .250), (b, .157), (a, .157), (a, .250)], 'rubber', SILL)
    side([(BASE - OUT, .284), (BASE - OUT, .246), (OUT, .246), (OUT, .284)], 'gap', .765, edge=.001, gap=0)
    for f in np.linspace(.545, 1.905, 9):
        stud(.768, f, .249, .038, .034, 'rubber', n=14)
    # door pulls
    for a, b in ((1.075, 1.365), (.170, .400)):
        side([(b, .835), (b, .780), (a, .780), (a, .835)], 'paintLight', DOOR + .034, DOOR - .02, .010, 0)
        m = (a + b) / 2
        side([(m + .055, .849), (m + .055, .837), (m - .055, .837), (m - .055, .849)], 'paintDeep', DOOR + .010, DOOR - .02, .002, 0)


def arches():
    """Six curved pieces round each wheel: a sloped shoulder and a flat face."""
    cuts = (angle(.255), 24, 62, 98, 134, 180 - 14, 180 - angle(.255))
    for f0 in (0, BASE):
        for a0, a1 in zip(cuts, cuts[1:]):
            arch_piece(f0, HUB, a0, a1, [(.70, OUT), (ROOT, OUT), (ARCH_X, MID), (ARCH_X, IN), (.70, IN)], n=4 if a1 - a0 < 25 else 6)


LAMP, LAMP_AXIS = np.array([.560, .765, 2.948]), np.array([.12, .44, .89])


def lathe_lamp():
    c, axis = LAMP, LAMP_AXIS
    turned([(.134, -.16), (.134, .000), (.127, .008), (.119, .008)], c, axis, 'rubber', 36)
    turned([(.119, .002), (.119, .026), (.112, .034), (.090, .034), (.082, .027), (.082, .012)], c, axis, ['cream'] * 5, 36)
    turned([(.082, .014), (.060, .018), (.056, .014), (.034, .018), (.030, .023), (0, .025)], c, axis, ['lens', 'lensDark', 'lens', 'lensDark', 'lens'], 30)


def nose():
    # bonnet: one long curved panel between the lamps, with a bevelled edge, and two bricks over each wing
    curve = np.array([(2.235, .982), (2.36, .980), (2.48, .970), (2.60, .948), (2.70, .916), (2.79, .875), (2.87, .828), (2.925, .792)])
    f = np.linspace(2.235, 2.925, 12)
    at = np.interp(f, *curve.T)
    at[1:-1] = (at[:-2] + 2 * at[1:-1] + at[2:]) / 4
    half = np.interp(f, [2.235, 2.70, 2.925], [.470, .415, .372])
    put(sweep([[(-w, h - .10, u), (w, h - .10, u), (w, h - .030, u), (w - .030, h, u), (-w + .030, h, u), (-w, h - .030, u)] for u, h, w in zip(f, at, half)], 'paintLight', .006), False)
    wing = lambda u: float(np.interp(u, [FD, 2.35, 2.55, 2.70, 2.80, 2.90], [.945, .938, .922, .896, .866, .826]))
    for a, b in ((FD + .006, 2.560), (2.568, 2.80)):
        u = np.linspace(a, b, 7)
        inner = np.interp(u, [2.235, 2.70, 2.925], [.478, .423, .380])
        put(sweep([[(i, wing(v) - .10, v), (i, wing(v) + .012, v), (.665, wing(v) + .004, v), (.752, wing(v) - .044, v), (.768, wing(v) - .10, v)] for v, i in zip(u, inner)], tone('paint'), .007))
    u = np.linspace(FD + .006, 2.240, 3)
    put(sweep([[(.40, .86, v), (.40, .965, v), (.655, .965, v), (.655, .86, v)] for v in u], 'paintDeep', .004))
    # wing plates down to the arch
    top = lambda a, b: [(BASE + v, HUB + np.sqrt(OUT ** 2 - v * v)) for v in np.linspace(a, b, 7)]
    side([(2.335, .845)] + top(2.335 - BASE, FD - BASE + .0) + [(FD, .845)], 'paint', .776, **WALL)
    side([(2.620, .828), *top(.170, 2.335 - BASE), (2.335, .845)], 'paint', .770, **WALL)
    side([(2.800, .770), (2.832, .640), *[(BASE + on_arch(q), q) for q in (.575, .60, .63)], *top(.290, .170)[1:], (2.620, .828), (2.800, .770)][1:], 'paint', .762, **WALL)
    lathe_lamp()
    # the lamp sits on a slanted face of two bricks, a finger's breadth out of it; a shelf below
    face = lambda x, h: LAMP[2] - .046 - (LAMP_AXIS[0] * (x - LAMP[0]) + LAMP_AXIS[1] * (h - LAMP[1])) / LAMP_AXIS[2]
    end([(.376, .800), (.428, .868), (.560, .905), (.560, .636), (.376, .636)], 'paint', face, 2.60, .007)
    end([(.560, .905), (.665, .888), (.757, .838), (.757, .636), (.560, .636)], 'paint', lambda x, h: face(x, h) - max(x - .70, 0) * .6, 2.60, .007)
    bar([(3.030, .578), (3.030, .604), (2.985, .634), (2.70, .634), (2.70, .578)], .408, .700, 'paint', .006)
    side([(3.010, .634), (3.030, .578), (2.830, .578), (2.830, .634)], 'paint', FRONT, .705)
    # step under the bonnet, black grille in two rows with slanted ends
    for a, b in ((-.262, .262), (.262, .368)):
        bar([(3.000, .706), (2.955, .786), (2.70, .786), (2.70, .706)], a, b, 'paint', both=a > 0)
    slope = lambda x, h: 3.062 - (h - .640) * .75
    end([(.004, .702), (.262, .702), (.262, .644), (.004, .644)], 'rubber', slope, 2.80)
    end([(.262, .702), (.345, .702), (.400, .652), (.400, .644), (.262, .644)], 'rubber', slope, 2.80)
    for a, b in ((.002, .262), (.262, .402)):
        bar([(3.082, .580), (3.082, .640), (2.80, .640), (2.80, .580)], a, b, 'rubber')
    # yellow bumper: middle, corners round the black pads
    bar([(3.150, .434), (3.150, .545), (3.110, .575), (2.85, .575), (2.85, .434)], -.300, .300, 'paint', both=False)
    end([(.300, .575), (.445, .575), (.535, .530), (.535, .262), (.452, .262), (.452, .400), (.425, .434), (.300, .434)], 'paint', 3.150, 2.95, .007)
    round_corner = lambda x, h: 3.150 - max(x - .640, 0) * .85
    box(.44, .746, .50, .574, 2.86, 3.030, 'paintDeep', .002)
    end([(.445, .575), (.750, .575), (.750, .533), (.535, .533)], 'paint', lambda x, h: round_corner(x, h) - (h - .533) * .7, 2.95, .006)
    end([(.535, .530), (.652, .530), (.652, .262), (.535, .262)], 'paintDeep', 3.140, 2.95)
    end([(.652, .530), (.748, .530), (.738, .262), (.652, .262)], 'paint', round_corner, 2.92, .007)
    side([(3.052, .575), (3.052, .262), (BASE + on_arch(.262), .262), *[(BASE + on_arch(q), q) for q in (.35, .43, .50, .575)]], 'paint', FRONT, .66)
    pad([.594, .407, 3.142], (.046, .092), 1)
    grille(3.185, 3.03, .352, .447, 1)
    # black bumper in one course
    for a, b in ((-.352, .352), (.352, .560)):
        bar([(3.165, .157), (3.197, .185), (3.197, .255), (2.95, .255), (2.95, .157)], a, b, 'rubber', both=a > 0)
    end([(.560, .255), (.757, .255), (.757, .157), (.560, .157)], 'rubber', lambda x, h: 3.197 - max(x - .640, 0) * .85 - max(.185 - h, 0) * 1.1, 2.95)
    side([(3.093, .255), (3.093, .157), (BASE + on_arch(.2, IN), .157), (BASE + on_arch(.2, IN), .255)], 'rubber', .764, .56)


def pad(c, r, way, n=7, t=.026):
    """Black pad with round corners, standing on the bumper (the fog lamps' place)."""
    q = []
    for sx, sh, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in np.radians(np.linspace(a, a + 90, n)):
            q.append((sx * (r[0] - .034) + .034 * np.cos(k), sh * (r[1] - .034) + .034 * np.sin(k)))
    q = np.array(q)
    at = lambda s, o: [(c[0] + x, c[1] + h, c[2] + way * o) for x, h in shrink(q, s)]
    put(sweep([at(0, -.03), at(0, t * .6), at(.004, t * .85), at(.012, t)][:: 1], 'rubber', .003))


def grille(front, deep, inner, outer, way):
    """Black frame like a doorway round the lower opening, with rounded shoulders, and what is seen inside it."""
    turn = [(outer - .085 + .085 * np.cos(a), .345 + .085 * np.sin(a)) for a in np.radians(np.linspace(0, 90, 6))]
    legs = [(outer, .262)] + turn + [(.003, .430), (.003, .388), (inner, .388), (inner, .262)]
    end(legs, 'rubber', front, front - way * .20, .007)
    box(-inner, inner, .258, .392, *sorted((deep, deep - way * .02)), 'deep', .001, False)
    bar([(deep + way * .045, .262), (deep + way * .045, .300), (deep, .300), (deep, .262)][::way], -inner + .003, inner - .003, 'rubber', .004, both=False)


def tail():
    h = ROWS
    # corner: shelf under the windows, lamp of two by three red bricks, yellow below
    side([(-.245, 1.020), (-.245, .950), (-.518, .950), (-.518, .985), (-.440, 1.020)], 'paint', lambda f, q: .742 - (q - .95) * .5, .572, .008)
    for k, (lo, hi) in enumerate(((.692, .772), (.776, .866), (.870, .943))):
        for a, b in ((.568, .650), (.653, .7365)):
            for r, s in ((-.532, -.446), (-.443, -.352)):
                if b < .7 and r > -.5:
                    continue
                put(loft([(a, lo, s), (b, lo, s), (b, hi, s), (a, hi, s)], [(a, lo, r), (b, lo, r), (b, hi - (.012 if k == 2 else 0), r + (.010 if k == 2 else 0)), (a, hi - (.012 if k == 2 else 0), r + (.010 if k == 2 else 0))],
                         ('red', 'redLight')[(k + (a > .6) + (r > -.5)) % 2], .006, hidden=False))
    box(.575, .725, .70, .935, -.51, -.36, 'deep', .001)
    side([(-.352, .845), (-.352, .692), (-.330, .692), (-.330, .845)], 'paintDeep', DOOR - .012, .70, .003, .002)
    side([(-on_arch(.688), .688), (-on_arch(.640), .640), (-on_arch(.590), .590), (-on_arch(.579), .579), (-.548, .579), (-.548, .688)], 'paint', .770, .568, **WALL)
    # tailgate
    for a, b in ((0, .418), (.418, .565)):
        bar([(-.535, h[3]), (-.535, h[4] - .004), (-.30, h[4] - .004), (-.30, h[3])], a, b, 'paint', .008)
    bar([(-.535, h[4]), (-.535, .905), (-.505, h[5]), (-.24, h[5]), (-.24, h[4])], -.565, .565, 'paintLight', .008, both=False)
    bar([(-.542, .579), (-.542, h[3] - .004), (-.30, h[3] - .004), (-.30, .579)], -.565, .565, 'paint', .008, both=False)
    end([(-.130, .838), (.130, .838), (.130, .786), (-.130, .786)], 'paintLight', -.572, -.52, .010, 0, both=False)
    end([(-.050, .856), (.050, .856), (.050, .840), (-.050, .840)], 'paintDeep', -.550, -.52, .003, 0, both=False)
    # bumper
    bar([(-.590, .434), (-.590, .545), (-.555, .575), (-.35, .575), (-.35, .434)], -.386, .386, 'paint', .008, both=False)
    round_corner = lambda x, q: -.590 + max(x - .660, 0) * .75
    end([(.386, .575), (.752, .575), (.752, .462), (.386, .462)], 'paint', lambda x, q: round_corner(x, q) + max(q - .545, 0) * 1.1, -.40, .008)
    end([(.386, .458), (.545, .458), (.545, .262), (.505, .262), (.505, .360), (.475, .415), (.420, .434), (.386, .434)], 'paint', -.590, -.42, .005)
    end([(.545, .458), (.668, .458), (.668, .262), (.545, .262)], 'paintDeep', -.582, -.42)
    end([(.668, .458), (.752, .458), (.745, .262), (.668, .262)], 'paint', round_corner, -.42, .006)
    side([(-on_arch(.575), .575), (-on_arch(.50), .50), (-on_arch(.43), .43), (-on_arch(.35), .35), (-on_arch(.262), .262), (-.520, .262), (-.520, .575)], 'paint', REAR, .66)
    pad([.606, .366, -.583], (.052, .080), -1)
    grille(-.602, -.48, .414, .500, -1)
    for a, b in ((-.376, .376), (.376, .565)):
        bar([(-.604, .255), (-.604, .185), (-.575, .157), (-.40, .157), (-.40, .255)], a, b, 'rubber', both=a > 0)
    end([(.565, .255), (.762, .255), (.762, .157), (.565, .157)], 'rubber', lambda x, q: -.604 + max(x - .660, 0) * .75 + max(.185 - q, 0) * 1.0, -.40)
    side([(-on_arch(.2, IN), .255), (-on_arch(.2, IN), .157), (-.525, .157), (-.525, .255)], 'rubber', .768, .56)


def greenhouse():
    h0, h1 = .945, 1.375
    screen = lambda x, h: 2.215 - (h - .960) * .800
    end([(-.590, .955), (.590, .955), (.468, h1), (-.468, h1)], 'glass', screen, lambda x, h: screen(x, h) - .014, .004, both=False)
    bar([(2.232, .930), (2.232, .966), (2.03, .966), (2.03, .930)], -.655, .655, 'stud', .003, both=False)
    for x in (.072, .216, .360, .504):
        stud(x, 2.188, .966, .043, .036, 'stud', n=16)
    # pillars at the windscreen, in two pieces
    outer, inner = (lambda h: 2.245 - (h - .945) * .800), (lambda h: 2.085 - (h - .945) * .745)
    jamb = lambda f, h: .600 - (h - .955) * .290
    for a, b in ((.950, 1.150), (1.150, h1)):
        side([(outer(b), b), (outer(a), a), (inner(a), a), (inner(b), b)], 'roof', cabin, jamb, .009)
    # one dark piece behind each row of joints: there is air between the windows and the block inside
    behind = lambda f, h: cabin(f, h) - .012
    back = lambda poly, x: side(poly, 'gap', behind, x, .001, 0)
    back([(outer(1.40) + .004, 1.40), (outer(.95) - .012, .95), (inner(.95) + .012, .95), (inner(1.40) + .012, 1.40)], lambda f, h: jamb(f, h) + .004)
    back([(1.80, 1.40), (1.80, 1.350), (-.05, 1.350), (-.05, 1.40)], .455)
    back([(.980, 1.40), (.980, .94), (.827, .94), (.827, 1.40)], .485)
    back([(2.07, .972), (2.07, .92), (-.24, .92), (-.24, .972)], .53)
    # window ledges with their studs
    for a, b in ((B, 2.075), (.110, B)):
        side([(b, .980), (b, .930), (a, .930), (a, .980)], 'stud', lambda f, h: cabin(f, .98) - .004, .52, .003)
    side([(.040, .980), (.040, .930), (-.235, .930), (-.235, .980)], 'stud', lambda f, h: cabin(f, .98) - .004, .52, .003)
    for f in (1.86, 1.68, 1.50, 1.32, 1.14, .74, .57, .40, .23, -.03, -.17):
        stud(float(cabin(f, .98)) - .052, f, .980, .043, .034, 'stud', n=16)
    # middle pillar, header
    for a, b in ((.822, .895), (.900, .985)):
        side([(b, h1), (b, .950), (a, .950), (a, h1)], 'roof', cabin, .48, .008, .003)
    for a, b in ((.985, 1.765), (.275, .822), (-.060, .212)):
        side([(b, h1), (b, 1.345), (a, 1.345), (a, h1)], 'roof', lambda f, h: cabin(f, h) - .006, .45)
    pane = lambda f, h: cabin(f, h) - .022
    glass = dict(inner=lambda f, h: pane(f, h) - .012, edge=.003, gap=.002)
    side([(2.075, .955), (1.752, h1), (.985, h1), (.985, .955)], 'glass', pane, **glass)
    side([(.822, h1), (.822, .955), (.106, .955), (.275, h1)], 'glass', pane, **glass)
    side([(.212, h1), (.044, .955), (-.29, .955), (.055, h1)], 'glass', pane, **glass)
    # slanted pillars at the back
    side([(.282, h1), (.112, .950), (.034, .950), (.206, h1)], 'roof', lambda f, h: cabin(f, h) + .002, .48, .008)
    hatch = lambda h: -.055 - (h1 - h) * 1.030                                              # rear window's slope
    first = lambda h: .075 - (h1 - h) * .870
    jamb = lambda f, h: .470 + (h1 - h) * .285
    back([(first(1.40) - .012, 1.40), (first(.95) - .012, .95), (hatch(.95) + .012, .95), (hatch(1.40) + .012, 1.40)], lambda f, h: jamb(f, h) + .004)
    for a, b in ((.985, 1.150), (1.150, h1)):
        side([(first(b), b), (first(a), a), (hatch(a), a), (hatch(b), b)], 'roof', cabin, jamb, .009)
    side([(first(.985), .985), (first(.950), .950), (-.240, .950), (-.240, .985)], 'roof', cabin, .50, .003)
    glassy = lambda x, h: hatch(h) + .018
    end([(-.474, h1), (.474, h1), (.590, .960), (-.590, .960)], 'glass', glassy, lambda x, h: glassy(x, h) + .014, .004, both=False)
    bar([(-.455, .930), (-.455, .968), (-.23, .968), (-.23, .930)], -.565, .565, 'stud', .003, both=False)
    for x in (0, .157, .314, .471):
        stud(x, -.412, .968, .047, .038, 'stud', x > 0, 16)


def roof():
    h1, h2 = 1.375, 1.452
    lo, hi = (-.045, .110, .905, 1.660, 1.895), (.012, .110, .905, 1.660, 1.800)
    for i in range(4):
        g = GAP / 2
        r, s, R_, S_ = lo[i] + g, lo[i + 1] - g, hi[i] + g, hi[i + 1] - g
        for a, b in ((0, .285), (.285, .560)):
            A, C, D = a + g, b - (g if b < .5 else 0), b - (g if b < .5 else .070)
            mat = ('roof', 'roofTop')[(i + (a > 0)) % 2]
            m = h1 + .022                                                                # upright foot, then the slope
            put(loft([(A, h1 + .002, r), (C, h1 + .002, r), (C, h1 + .002, s), (A, h1 + .002, s)], [(A, m, r), (C, m, r), (C, m, s), (A, m, s)], mat, .003))
            put(loft([(A, m, r), (C, m, r), (C, m, s), (A, m, s)], [(A, h2, R_), (D, h2, R_), (D, h2, S_), (A, h2, S_)], mat, .005))
    box(-.50, .50, 1.36, 1.44, .02, 1.78, 'gap', .001, False)
    for f in np.linspace(.245, 1.735, 9):
        for x in (0, .134, .268, .402):
            stud(x, f, h2, .046, .046, 'roof', x > 0, 14)
    bar([(.150, h2 - .002), (.150, 1.464), (.010, 1.520), (-.0, 1.520), (.0, h2 - .002)], -.052, .052, 'roof', .006, both=False)


def mirrors():
    c = np.array([.845, 1.045, 1.900])
    r = np.array([.092, .074, .095])
    shape = lambda s, f: [(c[0] + x, c[1] + h, f) for x, h in shrink([(sx * (r[0] - .046) + .046 * np.cos(k), sh * (r[1] - .046) + .046 * np.sin(k)) for sx, sh, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for k in np.radians(np.linspace(a, a + 90, 5))], s)]
    put(sweep([shape(0, c[2] - .085), shape(0, c[2] - .03), shape(0, c[2] + .015), shape(.005, c[2] + .045), shape(.014, c[2] + .070), shape(.026, c[2] + .087), shape(.040, c[2] + .096)], 'roof', .004))
    q = [(p[0], p[1], c[2] - .0865) for p in shape(.014, 0)]
    put(sweep([[(x, h, f + .004) for x, h, f in q], q], 'mirror', .001))
    box(.700, .815, .880, .966, 1.880, 1.985, 'rubber', .008)


def main():
    for make in (cores, interior, flanks, arches, nose, tail, greenhouse, roof, mirrors):
        make()
    out = HERE / 'model/hatch-bricks.glb'
    out.parent.mkdir(exist_ok=True)
    count = export(BODY, out, WHEELS, COLOUR, ROUGH, 'hatch-bricks', ALPHA, SPEC)
    v = np.concatenate([p[0].reshape(-1, 3) for p in BODY])
    wide = v[v[:, 1] < .85]
    info = dict(size_m=dict(width=round(float(np.ptp(wide[:, 0])), 3), with_mirrors=round(float(np.ptp(v[:, 0])), 3), length=round(float(np.ptp(v[:, 2])), 3), height=round(float(v[:, 1].max()), 3), clearance=round(float(v[:, 1].min()), 3)),
                solids=len(BODY), triangles=sum(count.values()), by_material=count, bytes=out.stat().st_size)
    (HERE / 'model/hatch-bricks.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(info))


if __name__ == '__main__':
    main()
