"""Cut the shell along traced outlines and raise or sink each part.

A part is a field d (metres to its outline, negative inside): triangles are split exactly where d crosses the part's profile, then
moved along the normal by that profile, so the shading stays smooth.
"""
import numpy as np


def simplify(p, tol=.003):
    """Douglas-Peucker: the same line within `tol`, with far fewer points."""
    if len(p) < 3:
        return p
    e = p[-1] - p[0]
    k = e @ e
    t = np.clip((p - p[0]) @ e / k, 0, 1) if k > 1e-12 else np.zeros(len(p))
    d = np.linalg.norm(p - p[0] - t[:, None] * e, axis=1)
    i = int(d.argmax())
    return np.stack([p[0], p[-1]]) if d[i] <= tol else np.concatenate([simplify(p[:i + 1], tol)[:-1], simplify(p[i:], tol)])


def measure(q, a, e, closed):
    out = np.empty(len(q))
    for s in range(0, len(q), 2000):                                       # small enough to stay in the processor's cache
        r = q[s:s + 2000, None] - a[None]
        t = np.clip((r * e).sum(-1) / (e ** 2).sum(-1), 0, 1)
        d = np.sqrt(((r - t[..., None] * e) ** 2).sum(-1).min(1))
        if closed:
            up = (r[..., 1] >= 0) != (r[..., 1] >= e[:, 1])
            with np.errstate(divide='ignore', invalid='ignore'):
                cross = r[..., 0] < r[..., 1] / e[:, 1] * e[:, 0]
            d = np.where((up & cross).sum(1) % 2 == 1, -d, d)
        out[s:s + 2000] = d
    return out


LINES = {}


def distance(points, poly, closed=True):
    """Distance to a line; negative inside when it is closed. Exact within 3 cm of it; farther off within 3 mm, and more than
    8 cm outside the box round it only the distance to that box."""
    q, a = np.asarray(points).reshape(-1, 2), np.asarray(poly, float)
    key = (a.tobytes(), closed)
    if key not in LINES:
        a = np.concatenate([a, a[:1]]) if closed else a
        half = len(a) // 2
        rough = np.concatenate([simplify(a[:half + 1])[:-1], simplify(a[half:])]) if len(a) > 8 else a
        LINES[key] = [(v[:-1][k], np.diff(v, axis=0)[k]) for v in (a, rough) for k in [np.linalg.norm(np.diff(v, axis=0), axis=1) > 1e-9]]
    fine, rough = LINES[key]
    out = np.hypot(*np.maximum(np.maximum(a.min(0) - q, q - a.max(0)), 0).T)
    by = out < .08
    out[by] = measure(q[by], *rough, closed)
    near = np.abs(out) < .03
    out[near] = measure(q[near], *fine, closed)
    return out.reshape(np.asarray(points).shape[:-1])


xh = lambda p: np.stack([np.abs(p[..., 0]), p[..., 1]], -1)
fh = lambda p: np.stack([p[..., 2], p[..., 1]], -1)


def mirrored(poly):
    """A part that crosses the centre line: extend its half outline past it, so x = 0 is not an edge."""
    p = np.asarray(poly, float).copy()
    p[np.abs(p[:, 0]) < 1e-6, 0] = -.2
    return p


def arch(p, size, axles, hub, shift=0.0):
    """Wheel opening: `size` half width and height above the hub; `axles` = f of the rear and the front one."""
    d = np.full(p.shape[:-1], 9.0)
    for f0 in axles:
        u, v = p[..., 2] - f0 - (shift if f0 else -shift), p[..., 1] - hub
        d = np.minimum(d, np.where(v > 0, (np.hypot(u / size[0], v / size[1]) - 1) * min(size), np.abs(u) - size[0]))
    return d


def superradius(u, v, r, n=2.5):
    """1 on the rounded-square outline of the tail lamp."""
    return (np.abs(u / r[0]) ** n + np.abs(v / r[1]) ** n) ** (1 / n)


def bounded(area, line, project):
    """Distance to an open line, signed by the closed area it bounds."""
    return lambda p: np.where(distance(project(p), area) < 0, -1, 1) * distance(project(p), line, False)


def split(tri, field, knots, near):
    """Cut the triangles picked by `near` exactly along field = knot, for each knot."""
    pick = near(tri.mean(1))
    rest, tri = tri[~pick], tri[pick]
    for k in knots:
        v = field(tri) - k
        v[np.abs(v) < 1e-7] = 1e-7
        s = v > 0
        n = s.sum(1)
        cut = (n == 1) | (n == 2)
        whole, t, s, v = tri[~cut], tri[cut], s[cut], v[cut]
        if not len(t):
            continue
        lone = np.where(s.sum(1) == 1, s.argmax(1), (~s).argmax(1))
        r = (lone[:, None] + np.arange(3)) % 3
        i = np.arange(len(t))[:, None]
        t, v = t[i, r], v[i, r]

        def root(a, b, va, vb):
            lo, hi, vl, vh = np.zeros(len(a)), np.ones(len(a)), va.copy(), vb.copy()
            for _ in range(7):
                m = np.clip(lo - vl * (hi - lo) / (vh - vl), lo, hi)
                m = np.where(_ % 3 == 2, (lo + hi) / 2, m)
                vm = field((a + (b - a) * m[:, None])[:, None])[:, 0] - k
                same = (vm > 0) == (vl > 0)
                lo, vl, hi, vh = np.where(same, m, lo), np.where(same, vm, vl), np.where(same, hi, m), np.where(same, vh, vm)
            m = np.where(np.abs(vl) < np.abs(vh), lo, hi)
            return a + (b - a) * m[:, None]
        A, B, C = t[:, 0], t[:, 1], t[:, 2]
        # same root whichever triangle asks: always solve from the positive end
        def edge(a, b, va, vb):
            f = va < 0
            return root(np.where(f[:, None], b, a), np.where(f[:, None], a, b), np.where(f, vb, va), np.where(f, va, vb))
        P, Q = edge(A, B, v[:, 0], v[:, 1]), edge(A, C, v[:, 0], v[:, 2])
        new = np.concatenate([np.stack([A, P, Q], 1), np.stack([P, B, C], 1), np.stack([P, C, Q], 1)])
        area = np.linalg.norm(np.cross((new[:, 1] - new[:, 0])[:, :3], (new[:, 2] - new[:, 0])[:, :3]), axis=1)
        tri = np.concatenate([whole, new[area > 1e-10]])
    return np.concatenate([rest, tri])


def finer(tri, near, sealed=False):
    """Four triangles for each one picked; the new corners stay on the old edges, so no gaps open. That holds until a part moves
    the skin: `sealed` also splits the neighbours along the shared edges, or hairline cracks show where the skin bulges."""
    k = near(tri.mean(1))
    if sealed:
        mid = np.round((tri + np.roll(tri, -1, 1)) / 2 * 1e6).astype(np.int64).reshape(-1, 3)      # of the edges ab, bc, ca
        _, name = np.unique(mid, axis=0, return_inverse=True)
        name = name.reshape(-1, 3)
        cut = np.isin(name, name[k])
        k = cut.all(1)
        some = cut.any(1) & ~k
        t, cut = tri[some], cut[some]
        one = cut.sum(1) == 1
        first = np.where(one, cut.argmax(1), ((~cut).argmax(1) + 1) % 3)                            # turned so the split edge(s) come first
        t = t[np.arange(len(t))[:, None], (first[:, None] + np.arange(3)) % 3]
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        ab, bc = (a + b) / 2, (b + c) / 2
        beside = [np.stack([a, ab, c], 1)[one], np.stack([ab, b, c], 1)[one]] + [np.stack(v, 1)[~one] for v in ((ab, b, bc), (a, ab, bc), (a, bc, c))]
        tri, k = np.concatenate([tri[~some]] + beside), np.concatenate([k[~some], np.zeros(sum(map(len, beside)), bool)])
    a, b, c = tri[k, 0], tri[k, 1], tri[k, 2]
    ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
    return np.concatenate([tri[~k]] + [np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])


def ramp(start, end, height, base=0.0):
    """Profile that eases from `base` at d = start to `height` at d = end (end < start) and stays there."""
    def g(d):
        t = np.clip((start - d) / (start - end), 0, 1)
        return base + (height - base) * t * t * (3 - 2 * t)

    def dg(d):
        t = (start - d) / (start - end)
        return np.where((t > 0) & (t < 1), -(height - base) * 6 * t * (1 - t) / (start - end), 0)
    return dict(knots=np.linspace(start, end, 3), g=g, dg=dg)


def groove(half, depth):
    return dict(knots=np.array([0, -half, half]), g=lambda d: -depth * np.clip(1 - np.abs(d) / half, 0, 1),
                dg=lambda d: np.where(np.abs(d) < half, np.sign(d) * depth / half, 0))


def sided(q, line):
    line = np.asarray(line, float)
    flat = q.reshape(-1, 2)
    if len(line) == 2:
        e = line[1] - line[0]
        s = (flat[:, 0] - line[0, 0]) * e[1] - (flat[:, 1] - line[0, 1]) * e[0]
    else:
        o = np.argsort(line[:, 1])
        s = flat[:, 0] - np.interp(flat[:, 1], line[o, 1], line[o, 0])
    return np.where(s < 0, -1, 1).reshape(q.shape[:-1]) * distance(q, line, False)


def mirror(p):
    t, n, m = p
    s = np.array([-1, 1, 1])
    return (t * s)[:, ::-1], (n * s)[:, ::-1], m


def sheet(g, closed_u, mat, outward):
    """Triangles and smooth normals of a (rows, columns, 3) grid."""
    du = (np.roll(g, -1, 1) - np.roll(g, 1, 1)) if closed_u else np.gradient(g, axis=1)
    n = np.cross(np.gradient(g, axis=0), du)
    size = np.linalg.norm(n, axis=-1, keepdims=True)
    n /= size + 1e-12
    if (n * outward).sum() < 0:
        n = -n
    out = np.broadcast_to(outward, n.shape)
    n = np.where(size > 1e-9, n, out / (np.linalg.norm(out, axis=-1, keepdims=True) + 1e-12))      # poles
    i, j = np.meshgrid(np.arange(g.shape[0] - 1), np.arange(g.shape[1] - (0 if closed_u else 1)), indexing='ij')
    k = (j + 1) % g.shape[1]
    pick = lambda a: np.concatenate([np.stack([a[i, j], a[i, k], a[i + 1, j]], 2).reshape(-1, 3, 3), np.stack([a[i, k], a[i + 1, k], a[i + 1, j]], 2).reshape(-1, 3, 3)])
    t, m = pick(g), pick(n)
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    t, m = t[area > 1e-10], m[area > 1e-10]
    wrong = (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * m.mean(1)).sum(1) < 0
    t[wrong], m[wrong] = t[wrong][:, ::-1], m[wrong][:, ::-1]
    return t, m, np.full(len(t), mat, object)


def blob(centre, radius, mat, square=1.0, rows=11, around=20, back=None):
    """Closed rounded box: `square` below 1 is boxier; `back` gives the side facing the tail its own depth."""
    p = lambda v: np.sign(v) * np.abs(v) ** square
    a, b = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, rows), np.linspace(0, 2 * np.pi, around, endpoint=False), indexing='ij')
    f = p(np.cos(a) * np.cos(b))
    q = np.stack([radius[0] * p(np.sin(a)), radius[1] * p(np.cos(a) * np.sin(b)), np.where(f > 0, radius[2], back or radius[2]) * f], -1)
    return sheet(q + centre, True, mat, q / np.array(radius) ** 2)


def raised(parts):
    """How far these parts move the skin at a point."""
    return lambda p: sum(q['g'](q['field'](p)) for q in parts)


def panes(mat, parts, c, but=None):
    """Glass inside a dark rubber edge, on every part marked `glass`."""
    for q in parts:
        if q.get('glass'):
            d, near = q['field'](c), q['near'](c)
            mat[near & (d < 0)] = 'rubber'
            mat[near & (d < -.012) & (True if but is None else ~but)] = 'glass'


def skin(shell, parts, refine, cuts, gone, base, finish, sealed=False):
    """Triangles, normals and materials of the finished body.

    parts   dict(field, near, knots, g, dg), with `line` = its colour on paint for a seam and `glass` for a window
    refine  areas to split finer first, so small round corners stay round; cuts: (field, near) split at 0, for colours and holes
    gone    centres -> what to leave out; base: centres -> materials before the seams; finish(centres, materials) after them
    sealed  see `finer`; on for new cars, off for the ones already approved
    """
    tri = shell.triangles()
    for near in refine:
        tri = finer(tri, near, sealed)
    for p in parts:
        tri = split(tri, p['field'], p['knots'], p['near'])
    for field, near in cuts:
        tri = split(tri, field, [0], near)
    tri = tri[~gone(tri.mean(1))]
    tri = tri[np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) > 1e-10]
    c = tri.mean(1)
    n = shell.normal(tri)
    n[c[:, 1] < shell.h[0] + 1e-6] = [0, -1, 0]
    outward = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    flip = (outward * n.mean(1)).sum(1) < 0
    tri[flip], n[flip] = tri[flip][:, ::-1], n[flip][:, ::-1]

    mat = base(c)
    for q in parts:
        if 'line' in q:
            on = q['near'](c) & (np.abs(q['field'](c)) < q['knots'].max())
            mat[on & (mat == 'paint')] = q['line']
            mat[on & (mat == 'roof')] = 'gap'
    finish(c, mat)

    move, tilt = np.zeros(tri.shape[:2]), np.zeros_like(tri)
    for q in parts:
        k = np.where(q['near'](c))[0]
        t = tri[k]
        d = q['field'](t)
        inside = d + (q['field'](c[k])[:, None] - d) * .02      # which side of a knot this triangle is on
        move[k] += q['g'](d)
        slope = q['dg'](inside)
        on = np.abs(slope).max(1) > 0
        k, t, slope = k[on], t[on], slope[on]
        e = 1e-4
        grad = np.stack([(q['field'](t + np.eye(3)[i] * e) - q['field'](t - np.eye(3)[i] * e)) / (2 * e) for i in range(3)], -1)
        grad -= (grad * n[k]).sum(-1, keepdims=True) * n[k]
        tilt[k] += slope[..., None] * grad
    bent = n - tilt
    out = tri + n * move[..., None]
    out[..., 1] = np.maximum(out[..., 1], shell.h[0])                    # nothing hangs below the sills
    return out, bent / np.linalg.norm(bent, axis=-1, keepdims=True), mat
