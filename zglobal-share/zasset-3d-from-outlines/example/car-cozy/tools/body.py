"""Hatchback Cozy: the drawing of the car (outlines from parts.py, tables below) built with ../../kit.

  python body.py       (writes ../model/hatch-cozy.glb and ../model/hatch-cozy.json)

The shape follows the concept, the size the game's spec. The flanks and wings bulge more than drawn: the owner wants the Cozy cars
soft and stout. How the shell is cut and shaped: kit/shell.py, kit/skin.py; lamps, spoiler and fittings: kit/pieces.py.
Wheels and rig come from the car in the game.
"""
import json
import sys
from types import SimpleNamespace

import numpy as np
from normalize_views import HERE, SPEC
from parts import AERIAL, ARCH_OPEN, ARCH_TRIM, AXLES, FLAP, FRONT, HANDLES, LAMP, MIRROR, REAR, SEAM, SIDE, TAIL_LAMP, belt, black_top

sys.path.insert(0, str(HERE.parent))
from lines import rounded  # noqa: E402
from pieces import corner_lamp, fin, frame, headlamp, lattice, lip, mirror_pod, pair, pull, wells  # noqa: E402
from rig_glb import export  # noqa: E402
from shell import Shell  # noqa: E402
from skin import arch as opening, blob, bounded, distance, fh, groove, mirrored, panes, raised, ramp, sided, skin, xh  # noqa: E402
from thin import thin  # noqa: E402

TOP = 1.497
# Centre line from the front bumper over the bonnet and windscreen to the top of the roof, and from the rear bumper up (f, h).
FRONT_LINE = [(2.960, .166), (3.070, .194), (3.145, .238), (3.180, .295), (3.190, .355), (3.190, .43), (3.181, .52), (3.160, .61), (3.121, .690), (3.057, .755), (2.965, .815), (2.850, .868), (2.710, .920),
              (2.560, .964), (2.420, .998), (2.320, 1.020), (2.250, 1.045), (2.165, 1.098), (2.040, 1.180), (1.900, 1.266), (1.760, 1.344), (1.650, 1.394), (1.530, 1.430), (1.360, 1.460), (1.150, 1.480), (.920, 1.492), (.700, TOP)]
REAR_LINE = [(-.420, .166), (-.510, .198), (-.565, .245), (-.590, .31), (-.598, .39), (-.599, .47), (-.597, .55), (-.585, .625), (-.569, .70), (-.556, .78), (-.545, .86), (-.527, .93), (-.497, .998), (-.452, 1.065), (-.395, 1.150),
             (-.330, 1.245), (-.262, 1.330), (-.180, 1.395), (-.060, 1.440), (.100, 1.468), (.300, 1.485), (.500, 1.494), (.700, TOP)]
# Half width against height.
SECTION = [(.730, .157), (.775, .19), (.797, .25), (.806, .34), (.811, .46), (.813, .58), (.813, .68), (.809, .78), (.799, .87), (.779, .94), (.750, 1.00), (.724, 1.05),
           (.698, 1.11), (.662, 1.20), (.622, 1.29), (.582, 1.37), (.550, 1.415), (.500, 1.448), (.415, 1.468), (.290, 1.483), (.150, 1.493), (0, TOP)]
# How square the body's corners are from above, per height, nose and tail.
NOSE = np.array([(.16, 8), (.42, 9), (.60, 9), (.78, 8), (.92, 7), (1.02, 6), (1.15, 4.5), (1.5, 4)]).T
TAIL = np.array([(.16, 6.5), (.45, 7), (.75, 7), (.92, 6.5), (1.05, 5.5), (1.30, 5), (1.5, 4)]).T
# How far the face falls back towards the corners (share of `SWEEP`), and how the bonnet drops and the wings rise behind the lamps.
SWEEP = lambda x: .34 * x ** 2 + .16 * np.abs(x) ** 3.6
WINGS = lambda x: .030 * x ** 2 - .034 * np.exp(-((np.abs(x) - .68) / .15) ** 2)
SWEPT = np.array([(.16, .60), (.30, .60), (.45, .68), (.58, .80), (.70, .98), (.80, 1.12), (.92, 1.10), (1.02, .70), (1.12, .46), (1.25, .40), (1.5, .35)]).T
CROWN = np.array([(.66, 0), (.74, .25), (.82, .7), (.89, 1), (.95, .9), (1.01, .35), (1.05, 0)]).T
TAIL_SWEPT = np.array([(.16, .10), (.50, .13), (.90, .14), (1.05, .13), (1.30, .10), (1.5, .06)]).T
# Added to the half width between the wheels: tucked in at the sill, a soft belly on the doors, a slight hollow under the windows.
BELLY = np.array([(.16, -.046), (.24, -.038), (.32, -.014), (.41, .012), (.50, .024), (.59, .021), (.69, .002), (.78, -.016), (.86, -.014), (.94, 0), (1.05, 0)]).T
LAMP_AXIS = [.40, .47, .787]        # the headlamp is a flat round ring facing outwards and up (across, up, forward)

WELL = .46                 # inner wall of the wheel wells, clear of the inside front tyre at full lock
WHEELS = HERE / 'wheels.glb'                             # a GLB with Steer_FL.. and Wheel_FL.. nodes, tyre material named 'rubber'
ROUGH = dict(glass=.18, lens=.15, red=.3, wine=.3, glow=.3, mirror=.12, silver=.3, grille=.8, rubber=.65, roof=.36, gap=.7)
COLOUR = dict(paint='F5D47A', roof='43494F', glass='688196', rubber='2C3136', seam='C6A24E', silver='F1F1EA', red='DB3F40',
              wine='A3222B', grille='16191D', mesh='4A525B', lens='56616B', eye='A3AEB4', fog='343942', glow='E65A53', gap='1E2226', mirror='A9BBC8')

CAR = SimpleNamespace(
    bottom=.157, top=TOP, front_line=FRONT_LINE, rear_line=REAR_LINE, section=SECTION, nose=NOSE, tail=TAIL, sweep=SWEEP, wings=WINGS, swept=SWEPT, crown=CROWN,
    tail_swept=TAIL_SWEPT, belly=BELLY, doors=(.33, 2.12), lamp=dict(c=LAMP['c'], r=LAMP['r'], axis=LAMP_AXIS), lamp_from=2.3, reach=(-.85, 3.4), wide=.90, waist=1.20,
    cowl=(.80, 1.20), fine_nose=[1.9, 2.8], well=WELL)
HUB = SPEC['tyre_radius']
arch = lambda p, size, shift=0.0: opening(p, size, [f0 for f0, _ in AXLES], HUB, shift)

# ---------------------------------------------------------------- fields
grille, grille_in, surround, intake = ((lambda p, o=mirrored(FRONT[k]): distance(xh(p), o)) for k in ('grille', 'grille_in', 'surround', 'intake'))
slot_hole = lambda p: distance(xh(p), FRONT['slot']) + .005             # the frame covers the cut
flare = lambda p: arch(p, ARCH_TRIM)


def black(p):
    """Sills, bumpers and arch trims, with a small fillet where they meet, and the surround of the lower grille."""
    a, b, k = p[..., 1] - black_top(p[..., 2]), flare(p), .050
    t = np.maximum(k - np.abs(a - b), 0) / k
    d = np.minimum(a, b) - t * t * k * .25
    c = np.where(p[..., 2] > 2.7, surround(p), 9)
    t = np.maximum(k - np.abs(d - c), 0) / k
    return np.minimum(d, c) - t * t * k * .25


wing = lambda p: sided(fh(p), SIDE['wing_line'])
front_door_line = np.concatenate([SIDE['door_front'][::-1], SIDE['sail'][::-1], SIDE['door_top'][::-1], SIDE['door_b'][1:]])
door = bounded(front_door_line, front_door_line, fh)
rear_door = bounded(np.concatenate([SIDE['rear_door'], [(.052, .2), (.972, .2)], SIDE['door_b'][::-1]]), SIDE['rear_door'], fh)
seam = lambda p: p[..., 1] - np.interp(np.abs(p[..., 0]), *SEAM.T)
hatch = bounded(np.concatenate([[(-.2, .552)], REAR['hatch'], [(.575, .9), (-.2, .9)]]), np.concatenate([[(-.2, .552)], REAR['hatch']]), xh)
hatch_top = lambda p: sided(xh(p), REAR['hatch_top'])
screen, rear_glass = ((lambda p, o=o: distance(p[..., :2], o)) for o in (FRONT['windscreen'], REAR['glass']))
glazing = [(lambda p, o=SIDE[k]: distance(fh(p), o)) for k in ('window_front', 'window_rear', 'window_quarter')]
cup = [(lambda p, k=k: (np.hypot((p[..., 2] - k['cup'][0]) / k['r'][0], (p[..., 1] - k['cup'][1]) / k['r'][1]) - 1) * k['r'][1]) for k in HANDLES]
at_cup = lambda c, i: (np.abs(c[:, 2] - HANDLES[i]['cup'][0]) < .11) & (np.abs(c[:, 1] - HANDLES[i]['cup'][1]) < .08)
flap = lambda p: np.hypot(p[..., 2] - FLAP['c'][0], p[..., 1] - FLAP['c'][1]) - FLAP['r']
ditch = lambda p: np.abs(p[..., 0]) - np.interp(p[..., 2], [-.10, .3, 1.2, 1.55], [.430, .448, .452, .470])
nose = lambda c: c[:, 2] > 2.2
face = lambda c: c[:, 2] > 2.6
flank = lambda c: (np.abs(c[:, 0]) > .5) & (c[:, 1] < 1.0)
cabin = lambda c: (np.abs(c[:, 0]) > .36) & (c[:, 1] > .99) & (c[:, 1] < 1.43) & (c[:, 2] > -.32) & (c[:, 2] < 2.05)
behind = lambda c: c[:, 2] < -.10
GLASS = dict(glass=True, **ramp(0, -.012, -.008))
beside = lambda c: (c[:, 2] < 1.42) | (c[:, 1] < belt(c[:, 2], c[:, 0]))      # beside the windscreen the window's rubber edge is the door's line
PARTS = [
    dict(field=flare, near=lambda c: (np.abs(c[:, 0]) > .5) & (c[:, 1] < .95), **ramp(.110, .018, .019)),              # the wings swell round the wheels
    dict(field=black, near=lambda c: c[:, 1] < .82, **ramp(0, -.013, .011)),
    dict(field=intake, near=lambda c: face(c) & (np.abs(c[:, 0]) < .5) & (c[:, 1] < .48), **ramp(0, -.018, -.046)),
    dict(field=grille, near=lambda c: face(c) & (np.abs(c[:, 0]) < .56) & (np.abs(c[:, 1] - .635) < .13), **ramp(0, -.013, .013)),
    dict(field=grille_in, near=lambda c: face(c) & (np.abs(c[:, 0]) < .46) & (np.abs(c[:, 1] - .63) < .08), **ramp(0, -.010, -.022)),
    dict(field=screen, near=lambda c: (c[:, 2] > 1.3) & (c[:, 1] > .99), **GLASS),
    dict(field=glazing[0], near=lambda c: cabin(c) & (c[:, 2] > .94), **GLASS),
    dict(field=glazing[1], near=lambda c: cabin(c) & (c[:, 2] < .94) & (c[:, 2] > .13), **GLASS),
    dict(field=glazing[2], near=lambda c: cabin(c) & (c[:, 2] < .19) & (glazing[2](c) < .02), **GLASS),
    dict(field=rear_glass, near=lambda c: behind(c) & (c[:, 1] > .99) & (c[:, 1] < 1.36), **GLASS),
    dict(field=cup[0], near=lambda c: flank(c) & at_cup(c, 0), **ramp(0, -.026, -.016)),
    dict(field=cup[1], near=lambda c: flank(c) & at_cup(c, 1), **ramp(0, -.026, -.016)),
    dict(field=flap, near=lambda c: (c[:, 0] > .5) & (np.abs(flap(c)) < .05), line='seam', **groove(.0045, .006)),
    dict(field=ditch, near=lambda c: (c[:, 1] > 1.40) & (c[:, 2] > -.05) & (c[:, 2] < 1.52), line='gap', **groove(.006, .006)),
    dict(field=seam, near=lambda c: face(c) & (np.abs(c[:, 0]) > .44) & (np.abs(c[:, 1] - .612) < .05) & (grille(c) > .001) & (black(c) > .001), line='seam', **groove(.0045, .006)),
    dict(field=wing, near=lambda c: flank(c) & (c[:, 2] > 2.1) & (c[:, 2] < 2.45) & (c[:, 1] > .70) & (black(c) > .001), line='seam', **groove(.0045, .006)),
    dict(field=door, near=lambda c: (np.abs(c[:, 0]) > .36) & (c[:, 1] > .26) & (c[:, 1] < 1.42) & (c[:, 2] > .90) & (c[:, 2] < 2.15) & beside(c), line='seam', **groove(.0045, .006)),
    dict(field=rear_door, near=lambda c: (np.abs(c[:, 0]) > .36) & (c[:, 1] > .68) & (c[:, 1] < 1.42) & (c[:, 2] > -.01) & (c[:, 2] < .925), line='seam', **groove(.0045, .006)),
    dict(field=hatch, near=lambda c: (c[:, 2] < -.3) & (c[:, 1] < .72) & (c[:, 1] > .48) & (np.abs(c[:, 0]) < .66), line='seam', **groove(.0055, .008)),
    dict(field=hatch_top, near=lambda c: behind(c) & (np.abs(c[:, 0]) > .50) & (c[:, 1] > .86) & (c[:, 1] < 1.045), line='seam', **groove(.0045, .006)),
]

LIFT = raised(PARTS[:2])


def build_shell(shell):
    # Finer around small parts, so their round corners stay round.
    front_edges = lambda c: np.min([np.abs(f(c)) for f in (grille, grille_in, surround, intake)], 0)
    small = lambda c, r: (face(c) & (c[:, 1] < .76) & (np.abs(c[:, 0]) < .62) & (front_edges(c) < r)) | (
        (np.abs(c[:, 0]) > .5) & (np.min([np.abs(f(c)) for f in cup], 0) < r + .01)) | ((c[:, 0] > .5) & (c[:, 1] < 1) & (np.abs(flap(c)) < r))
    glassy = lambda c, r: (cabin(c) & (np.min([np.abs(f(c)) for f in glazing], 0) < r)) | (
        behind(c) & (c[:, 1] < 1.36) & (np.abs(rear_glass(c)) < r)) | ((c[:, 2] > 1.3) & (c[:, 1] > .99) & (np.abs(screen(c)) < r))
    corner = lambda c, r: (c[:, 1] < .46) & (np.maximum(np.abs(c[:, 1] - black_top(c[:, 2])), np.abs(flare(c))) < r)
    corners = np.array([(.532, 1.362), (.668, 1.032)])
    refine = [
        lambda c: corner(c, .075) | glassy(c, .018) | small(c, .030),
        lambda c: corner(c, .050) | small(c, .018),
        lambda c: ((c[:, 2] > 1.3) & (c[:, 1] > .99) & (np.linalg.norm(xh(c)[:, None] - corners, axis=2).min(1) < .05) & (np.abs(screen(c)) < .02)) | (
            (c[:, 2] < -.3) & (np.abs(c[:, 0]) < .60) & (c[:, 1] > .53) & (c[:, 1] < .72) & (np.abs(hatch(c)) < .014))]
    beltline = lambda p: p[..., 1] - belt(p[..., 2], p[..., 0])
    shade = lambda p: p[..., 1] - np.interp(np.abs(p[..., 0]), [0, .30, .45, .52], [1.286, 1.280, 1.276, 1.290])      # black under the spoiler
    cuts = [
        (lambda p: np.where(np.abs(p[..., 0]) > .45, arch(p, ARCH_OPEN), 9), flank),
        (shell.lamp_hole, lambda c: nose(c) & (np.abs(c[:, 0]) > .4) & (c[:, 1] > .55)),
        (slot_hole, lambda c: face(c) & (np.abs(c[:, 0]) > .58) & (c[:, 1] < .60)),
        (beltline, lambda c: (c[:, 1] > .92) & (c[:, 1] < 1.12)),
        (shade, lambda c: behind(c) & (np.abs(c[:, 0]) < .56) & (c[:, 1] > 1.2))]
    gone = lambda c: ((np.abs(c[:, 0]) > .45) & (c[:, 1] < .9) & (arch(c, ARCH_OPEN) < 0)) | (nose(c) & (np.abs(c[:, 0]) > .4) & (c[:, 1] > .55) & (shell.lamp_hole(c) < 0)) | (
        face(c) & (np.abs(c[:, 0]) > .58) & (c[:, 1] < .60) & (slot_hole(c) < 0))

    def base(c):
        mat = np.full(len(c), 'paint', object)
        up = beltline(c) > 0
        mat[up] = 'roof'
        mat[up & behind(c) & (np.abs(c[:, 0]) < .52) & (shade(c) > 0) & (c[:, 1] < 1.36)] = 'rubber'
        panes(mat, PARTS, c, behind(c) & (shade(c) > 0))
        return mat

    def finish(c, mat):
        mat[(black(c) < 0) & (c[:, 1] < .82)] = 'rubber'
        mat[face(c) & (grille(c) < 0)] = 'rubber'
        mat[face(c) & ((grille_in(c) < 0) | (intake(c) < 0))] = 'grille'
        mat[c[:, 1] < .164] = 'rubber'
    return skin(shell, PARTS, refine, cuts, gone, base, finish)


# ---------------------------------------------------------------- separate pieces
def lamps(shell):
    """White ring in a dark rim, domed lens, and the round eye inside it."""
    dome = lambda r: -.002 + .020 * (1 - (r / .80) ** 2)
    front = headlamp(shell, (
        ('fog', ((1.0, -.058), (1.0, .007), (.985, .013), (.955, .014), (.93, .010))),
        ('silver', ((.93, .008), (.925, .016), (.895, .021), (.845, .022), (.80, .018), (.775, .007), (.77, -.010))),
        ('lens', [(r, dome(r)) for r in (.775, .66, .50, .34, .17, .001)]),
        ('eye', [(r, dome(r) + o) for r, o in ((.46, -.003), (.45, .003), (.415, .0055), (.38, .003), (.37, -.003))], (.04, .02), 36),
        ('fog', [(r, dome(r) + o) for r, o in ((.27, -.003), (.25, .003), (.17, .0055), (.001, .0065))], (.04, .02), 30),
        ('silver', [(r, dome(.25) + o) for r, o in ((.085, -.002), (.075, .005), (.04, .0075), (.001, .008))], (-.10, .22), 14)))
    slot = frame(shell, FRONT['slot'], FRONT['slot_in'], 'rubber', 'grille', lift=LIFT)
    cx, cy = TAIL_LAMP['c']

    def quad(points, r):
        """Outline in shares of the lamp's reach (back towards the middle -1, round the corner 1) and metres up."""
        def outline(reach):
            out = reach(TAIL_LAMP['side'])
            p = rounded([(u * (out if u > 0 else .115), v) for u, v in points], r, 9)
            mid = np.array([p[:, 0].mean(), p[:, 1].mean()])

            def at(s):
                q = mid + (p - mid) * s
                return q[:, 0], q[:, 1]
            return at
        return outline
    body = quad([(-.72, .122), (.25, .142), (.98, .118), (1.0, .040), (.42, -.128), (-.20, -.140), (-1.0, -.134), (-.98, -.04)], (.045, .14, .06, .12, .075, .12, .050, .3))
    rear = corner_lamp(shell, TAIL_LAMP['c'], body, (
        ('red', ((1.0, -.006), (.995, .007), (.955, .016), (.89, .021), (.82, .020), (.77, .014), (.745, .007))),
        ('wine', ((.745, .007), (.70, .010), (.55, .013), (.35, .015), (.15, .016), (.001, .0165)))))
    for up in (.052, -.058):                                              # two bright bars across the dark middle
        bar = quad([(-.62, up + .021), (.42 + up, up + .024), (.42 + up, up - .020), (-.66, up - .021)], .018)
        rear += corner_lamp(shell, TAIL_LAMP['c'], bar, (('glow', ((1.0, .012), (.97, .020), (.80, .0245), (.40, .026), (.001, .026))),))
    return front + slot + lattice(shell, intake, .335, .046) + rear


def spoiler(shell):
    out = lip(shell, .540, lambda e: -.318 + .100 * e ** 4, lambda e: 1.424 - .034 * e ** 4, ([0, .34, .44, .52, .54], [1.336, 1.333, 1.318, 1.294, 1.290]),
              lambda e: .010 - .050 * e ** 4, middle=(1.37, -.17))                         # the ends hug the pillars
    return out + [blob((0, 1.366, -.268), (.155, .012, .014), 'red', .6, 13, 12)]         # brake light in the lip's lower edge


def fittings(shell):
    """Door pulls, mirrors, aerial and the rear reflectors."""
    out = [pull(shell, *k['bar'], k['h']) for k in HANDLES]
    out += mirror_pod(np.array(MIRROR['c']), MIRROR['r'], MIRROR['split'], MIRROR['foot'], .82)
    shape = rounded([(-.085, .026), (.082, .032), (.066, -.022), (-.048, -.026)], (.018, .018, .016, .020), 7)
    reflector = corner_lamp(shell, (.668, .326), lambda reach: lambda s: (shape * s).T, (('red', ((1.0, -.008), (.98, .005), (.90, .011), (.60, .014), (.30, .015), (.001, .015))),), lift=LIFT)
    return pair(out) + reflector + [fin(AERIAL, [0, SPEC['height'], -.070], [0, 1.47, -.03])]


def main():
    shell = Shell(CAR)
    reach = LAMP['r'] * np.hypot(*shell.axis[:2])
    check = dict(lamp=dict(model=[round(float(shell.lamp[2] + s * reach), 3) for s in (-1, 1)], side_view=[2.705, 2.935]))
    body = [build_shell(shell)] + lamps(shell) + spoiler(shell) + fittings(shell) + wells(shell, [f0 for f0, _ in AXLES], HUB, ARCH_OPEN, WELL, .030, flush=True)            # as far out as the flare and the trim together
    size = np.ptp(body[0][0].reshape(-1, 3), axis=0)
    full = sum(len(p[0]) for p in body)
    if 'draft' not in sys.argv:                                             # `body.py draft` skips the thinning: a quick look
        body = [thin(*(np.concatenate([p[i] for p in body]) for i in range(3)))]
    out = HERE / 'model/hatch-cozy.glb'
    out.parent.mkdir(exist_ok=True)
    count = export(body, out, WHEELS, COLOUR, ROUGH, 'hatch-cozy', spec=SPEC)
    top = max(float(p[0][..., 1].max()) for p in body)
    info = dict(cross_check=check, shell_size_m=dict(width=round(float(size[0]), 3), length=round(float(size[2]), 3)), height_m=round(top, 3), triangles=sum(count.values()), body_before_thinning=full, by_material=count, bytes=out.stat().st_size)
    (HERE / 'model/hatch-cozy.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(info))


if __name__ == '__main__':
    main()
