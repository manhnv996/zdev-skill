"""Separate pieces of a Cozy car, all built on its shell: lamps, frames, spoiler, mirrors, door pulls, aerial, wheel wells.

Each returns a list of (triangles, normals, materials); pieces off the centre line come in pairs. `lift` tells a piece how far
`skin` raises the body under it (see `raised` there), so it stays on top where wings and trims swell.
"""
import numpy as np

from lines import curve
from skin import blob, mirror, sheet, split


def pair(pieces):
    return pieces + [mirror(p) for p in pieces]


def headlamp(shell, layers):
    """Turned like on a lathe round the lamp's own axis. layers: (material, profile[, centre, points round]); a profile is
    (radius in lamp radii, metres out of the lamp's plane)."""
    def turn(profile, at=(0, 0), n=48):
        b = np.linspace(0, 2 * np.pi, n, endpoint=False)
        ring = lambda r, o: shell.lamp + shell.axis * o + shell.r * (np.outer(r * np.cos(b) + at[0], shell.across) + np.outer(r * np.sin(b) + at[1], shell.up))
        return np.stack([ring(r, o) for r, o in profile])
    return pair([sheet(turn(g, *k), True, m, shell.axis) for m, g, *k in layers])


def on_front(shell, q, off, lift=None):
    """Points of the front view laid on the body, `off` metres out of it."""
    p = np.stack([q[:, 0], q[:, 1], shell.front(q[:, 0], q[:, 1])], 1)
    return p + shell.normal(p) * (off if lift is None else off + lift(p)[:, None])


RIM = ((-.12, -.004), (-.05, .004), (.06, .011), (.22, .016), (.42, .018), (.62, .015), (.82, .007), (.95, -.004), (1.0, -.016), (1.0, -.026))


def frame(shell, outer, line, rim='silver', lens='fog', section=RIM, sunk=.022, lift=None):
    """Frame on the car's face, swept round two traced outlines with a rounded section; a dark lens sunk inside it."""
    mid = line.mean(0)
    a, b = np.unwrap(np.arctan2(*(line - mid).T[::-1])), np.unwrap(np.arctan2(*(outer - mid).T[::-1]))
    r = np.hypot(*(line - mid).T)
    o = np.argsort(a)
    r = np.interp(b, a[o], r[o], period=2 * np.pi)              # the inner edge on the same rays as the outer one
    inner = mid + np.stack([np.cos(b), np.sin(b)], 1) * r[:, None]
    rows = np.stack([on_front(shell, outer + (inner - outer) * s, o, lift) for s, o in section])
    # the lens is flat across: take the shell's depth at the edge and at the middle only
    edge, heart = on_front(shell, inner, -sunk, lift), on_front(shell, mid[None], .002 - sunk, lift)[0]
    glass = np.stack([heart + (edge - heart) * s + np.array([0, 0, .004]) * (1 - s ** 2) for s in (1, .8, .5, .2, .001)])
    out = shell.normal(np.stack([mid[:1], mid[1:], shell.front(mid[:1], mid[1:])], 1))[0]
    return pair([sheet(rows, True, rim, out), sheet(glass, True, lens, out)])


def lattice(shell, opening, height, pitch=.052, rise=.62, mat='mesh'):
    """A grille's net: slanted wires both ways round the level `height`, laid just in front of the dark opening (a field)."""
    out, long = [], np.array([1, rise]) / np.hypot(1, rise)
    for way in (1, -1):
        e = long * [way, 1]
        side = np.array([-e[1], e[0]])
        for k in np.arange(-14, 15) * pitch:
            s = np.linspace(-.25, .25, 201)[:, None]
            q = np.array([k, height]) + e * s
            on = np.where(opening(np.stack([q[:, 0], q[:, 1], 0 * q[:, 0]], 1)) < -.001)[0]
            if len(on) < 8:
                continue
            q = np.linspace(q[on[0]], q[on[-1]], 5)
            out.append(sheet(np.stack([on_front(shell, q + side * w, o) for w, o in ((-.0040, -.040), (0, -.0335), (.0040, -.040))]), False, mat, np.array([0, .2, 1.])))
    return out


def corner_lamp(shell, c, outline, bands, to=.05, inwards=.20, lift=None, edge=.08):
    """Lamp that follows the bodywork round the rear corner.

    c        its centre (x, h) seen from behind
    outline  gets reach(f), the metres round the corner from c to the point where the side view shows f, and returns
             share of the size -> (metres round the corner, metres up) of the points round the lamp
    bands    (material, profile of (share, metres out of the skin))
    edge     how far outwards of c the back of the car is still followed by x; less when the flank begins right beside the lamp
    """
    cx, cy = c

    def walk(h, along):
        """The points `along` metres round the corner from the lamp's centre line, on the bodywork at heights h."""
        h = np.asarray(h, float)[:, None]
        x = np.concatenate([np.linspace(cx - inwards, cx + edge, 60), np.zeros(140)]) * np.ones_like(h)
        f = np.empty(x.shape)
        f[:, :60] = shell.back(x[:, :60], h)
        f[:, 60:] = f[:, 59:60] + (to - f[:, 59:60]) * np.linspace(0, 1, 141)[1:]
        x[:, 60:] = shell.side(f[:, 60:], h)
        d = np.concatenate([0 * h, np.cumsum(np.hypot(np.diff(x), np.diff(f)), 1)], 1)
        d -= np.array([np.interp(cx, x[i, :60], d[i, :60]) for i in range(len(h))])[:, None]
        return [np.array([np.interp(r, d[i], v[i]) for i, r in enumerate(along)]) for v in (x, f)], lambda at: float(np.interp(at, f[0, 60:], d[0, 60:]))
    at = outline(walk([cy], [0.])[1])

    def rows(profile):
        out = []
        for s, o in profile:
            d, up = at(s)
            h = cy + up
            x, f = walk(h, d)[0]
            p = np.stack([x, h, f], 1)
            out.append(p + shell.normal(p) * (o if lift is None else o + lift(p)[:, None]))
        return np.stack(out)
    return pair([sheet(rows(g), True, m, np.array([.3, 0, -1.])) for m, g in bands])


def lip(shell, half, tip, top, under, join, mat='roof', middle=(1.41, -.10), drop=.034):
    """Spoiler over the rear window: joins the roof, wraps down at both ends, open underneath. tip, top, join: value at a share
    of the half width (0 middle, 1 end); under: (x, h) of its lower edge."""
    u = np.concatenate([-1 + .10 * (1 - np.cos(np.linspace(0, np.pi / 2, 7)[:-1])), np.linspace(-.90, .90, 33)])
    u = np.concatenate([u, -u[:6][::-1]])
    rows = []
    for v in u:
        x, e = half * v, abs(v)
        t, up, low, j = tip(e), top(e), np.interp(e * half, *under), join(e)
        roof = float(shell.top(x, j))
        s = curve([(t + .150, low - .010), (t + .076, low - .002), (t + .030, max(low, up - drop)), (t + .002, up - .016), (t + .016, up),
                   (.5 * (t + j) - .02, .5 * (up + roof) + .011), (j + .015, roof + .002)], 26)
        end = np.sqrt(max(1 - max(e - .90, 0) ** 2 / .10 ** 2, 0))
        m = np.array([.5 * (t + j), .5 * (low + up)])
        s = m + (s - m) * max(end, .02)
        rows.append(np.stack([np.full(len(s), x), s[:, 1], s[:, 0]], 1))
    g = np.stack(rows)
    return [sheet(g, False, mat, g - np.array([0, *middle]) * [0, 1, 1] - g * [1, 0, 0] * .5)]


def pull(shell, f0, f1, height, mat='paint'):
    """Door pull: a rounded bar along the flank, over the cup pressed into the door."""
    t = .5 - .5 * np.cos(np.linspace(0, np.pi, 21))
    f = f0 + (f1 - f0) * t
    a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    p = np.stack([shell.side(f, np.full(21, height)), np.full(21, height), f], 1)
    n = shell.normal(p)
    lift, taper = np.full(21, .010), np.sqrt(np.maximum(1 - np.abs(2 * t - 1) ** 10, 1e-6))
    g = (p + n * lift[:, None])[:, None] + taper[:, None, None] * (n[:, None] * (.011 * np.cos(a))[None, :, None] + np.array([0, 1., 0]) * (.0195 * np.sin(a))[None, :, None])
    return sheet(g, True, mat, g - (p + n * lift[:, None])[:, None])


def mirror_pod(c, r, split_at, foot, square=.74, mats=('rubber', 'roof'), depth=.040):
    """Door mirror: rounded pod (lower part in the first material) with its glass, on a foot (centre, radius)."""
    t, n, m = blob(c, r, mats[1], square, 21, 32, depth)
    both = split(np.concatenate([t, n], 2), lambda q: q[..., 1] - split_at, [0], lambda q: q[:, 0] > 0)
    out = [(both[..., :3], both[..., 3:], np.where(both.mean(1)[:, 1] < split_at, *mats).astype(object))]
    a = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    p = lambda v: np.sign(v) * np.abs(v) ** square
    g = np.stack([np.stack([c[0] + s * .80 * r[0] * p(np.cos(a)), c[1] + s * .76 * r[1] * p(np.sin(a)), np.full(28, c[2] - depth - .0015)], 1) for s in (1, .5, .001)])
    return out + [sheet(g, True, 'mirror', np.array([0, 0, -1.])), blob(*foot, mats[0], .7, 11, 14)]


def fin(sections, tip, middle, mat='roof'):
    """Aerial on the centre line, stacked from (h, rear, front, half width)."""
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    q = lambda v: np.sign(v) * np.abs(v) ** .8
    g = np.stack([np.stack([w * q(np.sin(a)), np.full(24, h), (f0 + f1) / 2 + (f1 - f0) / 2 * q(np.cos(a))], 1) for h, f0, f1, w in sections] + [np.tile(tip, (24, 1))])
    return sheet(g, True, mat, g - np.array(middle))


def wells(shell, axles, hub, size, inner, lip_out=.019, flush=False, foot=.90, gap=.005):
    """Dark lining of the wheel openings, from the trim on the flank to an inner wall at half width `inner`. flush: its outer edge
    follows the trim where the opening cuts into the bumper's round corner (Mint was built without). It ends where the body's half
    width falls below `foot` of its full one: lower it when a gap shows under a strongly rounded sill. gap: how far it stops above the
    car's underside; light shows through it from low down."""
    out, low = [], shell.car.bottom
    rise = np.array([gap, .06, .12] if gap else [0, .006, .014, .025, .04, .06, .12])        # finer round the sill when it goes all the way down
    m = len(rise)
    for f0 in axles:
        a = np.linspace(0, np.pi, 40)
        u = np.concatenate([[size[0]] * m, size[0] * np.cos(a), [-size[0]] * m])
        v = np.concatenate([low + rise, hub + size[1] * np.sin(a), low + rise[::-1]])
        edge = np.linspace(low + gap, low + .16, 40)                   # stop where the bumper's underside starts to rise
        for k in range(m):
            for e in (k, -1 - k):
                full = shell.side(np.full(40, f0 + u[e]), edge)
                v[e] = max(v[e], edge[np.argmax(full > foot * full.max())])
        x = shell.side(f0 + u, v) + lip_out                              # flush with the flare and the trim on top of it
        g = np.stack([np.stack([x + (inner - x) * s, v, f0 + u], 1) for s in (0, .04, .5, 1)])
        if flush:
            p = np.stack([x - lip_out, v, f0 + u], 1)
            g[0] = p + shell.normal(p) * lip_out
            g[0, :, 1] = np.maximum(g[0, :, 1], low)                     # the sill's normal points down: stay above the car's underside
        mid = np.stack([np.zeros_like(u), hub - v, -u], 1)
        wall = np.stack([g[-1], np.tile([inner, low + 6 * gap, f0], (len(u), 1))])
        for p in (sheet(g, False, 'rubber', mid[None]), sheet(wall, False, 'grille', np.array([1., 0, 0]))):
            out += [p, mirror(p)]
    return out
