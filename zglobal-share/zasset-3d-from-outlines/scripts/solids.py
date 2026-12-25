"""Bricks: solids with chamfered edges. Outlines are drawn on (f, h) for the sides and on (x, h) for the ends; `gap` is left
between neighbours and a dark core behind them closes the joints. Everything made is collected in BODY.
"""
import numpy as np

GAP, EDGE = .005, .0055
BODY = []
rng = np.random.default_rng(7)


def shrink(p, d):
    """Closed polygon with every edge moved inwards by d."""
    p = np.asarray(p, float)
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    e = np.roll(p, -1, 0) - p
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    n = np.stack([-e[:, 1], e[:, 0]], 1) * np.sign(area)
    m = np.roll(n, 1, 0)
    return p + d * (n + m) / (1 + (n * m).sum(1, keepdims=True))


def ears(p):
    """Triangles of a simple polygon given in order (2D)."""
    idx, out = list(range(len(p))), []
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0:
        idx.reverse()
    while len(idx) > 3:
        best = None
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cross(p[a], p[b], p[c]) <= 1e-12:
                continue
            if any(cross(p[a], p[b], p[q]) > 1e-12 and cross(p[b], p[c], p[q]) > 1e-12 and cross(p[c], p[a], p[q]) > 1e-12 for q in idx if q not in (a, b, c)):
                continue
            size = np.linalg.norm(p[a] - p[c])
            if best is None or size < best[0]:
                best = (size, k, (a, b, c))
        if best is None:
            break
        out.append(best[2])
        idx.pop(best[1])
    return out + [tuple(idx)]


def loft(back, front, mat, edge=EDGE, hidden=True):
    """Solid between two matching polygons (n x 3 points: x, h, f). Every edge is chamfered and shaded round; the `back`
    cap is left out when it is hidden inside the car."""
    A, B = np.asarray(back, float), np.asarray(front, float)
    n = len(A)
    V = np.concatenate([A, B])
    centre = V.mean(0)
    faces = [list(range(n)), [n + i for i in range(n)]] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    pts, nor = {}, []
    for k, face in enumerate(faces):
        q = V[face]
        N = np.sum(np.cross(q - q.mean(0), np.roll(q, -1, 0) - q.mean(0)), axis=0)
        N /= np.linalg.norm(N)
        out = (V[n:].mean(0) - V[:n].mean(0)) * (1 if k == 1 else -1) if k < 2 else None
        if k < 2:
            flip = N @ out < 0
        else:                                   # a side wall: away from the solid along the cap's own winding
            c = np.sum(np.cross(B - B.mean(0), np.roll(B, -1, 0) - B.mean(0)), axis=0)
            axis = B.mean(0) - A.mean(0)
            flip = c @ axis < 0
        if flip:
            face.reverse()
            q, N = q[::-1], -N
        nor.append(N)
        for i, v in enumerate(face):
            a, b = q[i - 1] - q[i], q[(i + 1) % len(face)] - q[i]
            e0, e1 = np.cross(N, -a / (np.linalg.norm(a) + 1e-12)), np.cross(N, b / (np.linalg.norm(b) + 1e-12))
            pts[k, v] = q[i] + edge * (e0 + e1) / max(1 + e0 @ e1, .25)
    T, R = [], []

    def tri(*c):
        T.append([pts[k, v] for k, v in c])
        R.append([nor[k] for k, v in c])
    for k, face in enumerate(faces):
        if k == 0 and hidden:
            continue
        N = nor[k]
        if len(face) == 4:
            tri((k, face[0]), (k, face[1]), (k, face[2])), tri((k, face[0]), (k, face[2]), (k, face[3]))
        else:
            u = np.eye(3)[np.argmin(np.abs(N))]
            u = np.cross(N, u)
            u /= np.linalg.norm(u)
            w = np.cross(N, u)
            P = np.array([[pts[k, v] @ u, pts[k, v] @ w] for v in face])
            for a, b, c in ears(P):
                tri((k, face[a]), (k, face[b]), (k, face[c]))
    owner = {}
    for k, face in enumerate(faces):
        for i, v in enumerate(face):
            owner[v, face[(i + 1) % len(face)]] = k
    for (i, j), k in owner.items():
        g = owner.get((j, i))
        if g is None or k > g or (hidden and 0 in (k, g)):
            continue
        tri((k, j), (k, i), (g, i)), tri((k, j), (g, i), (g, j))
    for v in range(n if hidden else 0, 2 * n):
        ks = [k for k, face in enumerate(faces) if v in face]
        c = np.array([pts[k, v] for k in ks])
        N = np.sum([nor[k] for k in ks], 0)
        if np.cross(c[1] - c[0], c[2] - c[0]) @ N < 0:
            ks = [ks[0], ks[2], ks[1]]
        tri(*((k, v) for k in ks))
    T, R = np.array(T), np.array(R)
    size = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    keep = size > 1e-9
    return T[keep], R[keep], np.full(int(keep.sum()), mat, object)


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def sweep(sections, mat, edge=EDGE):
    """Curved brick through matching polygon sections (sections, corners, xyz): smooth along its length, chamfered corners and ends."""
    S = np.asarray(sections, float)
    m = S.shape[1]
    nxt, before = (np.arange(m) + 1) % m, np.arange(m) - 1
    way = unit(np.gradient(S.mean(1), axis=0))[:, None]                      # along the brick, one per section
    size = np.linalg.norm(S[:, nxt] - S, axis=-1, keepdims=True)
    cut = np.minimum(edge, .4 * size)                                        # round corners are made of short walls
    e = unit(S[:, nxt] - S)
    N = unit(np.cross(e, np.broadcast_to(way, e.shape)))
    if (N * ((S + S[:, nxt]) / 2 - S.mean(1, keepdims=True))).sum() < 0:
        N = -N
    caps = S + np.minimum(cut, cut[:, before]) * (e - e[:, before]) / np.maximum(1 - (e * e[:, before]).sum(-1, keepdims=True), .25)       # the ends' corners, moved in
    walls = S.copy()
    walls[0] += way[0] * edge
    walls[-1] -= way[-1] * edge
    a, b = walls + cut * e, walls[:, nxt] - cut * e                         # each wall runs from a to b
    T, R = [], []

    def quad(p, q, r, s, *n):
        T.extend([np.stack([p, q, r], -2), np.stack([p, r, s], -2)])
        R.extend([np.stack([n[0], n[1], n[2]], -2), np.stack([n[0], n[2], n[3]], -2)])
    quad(a[:-1], b[:-1], b[1:], a[1:], N[:-1], N[:-1], N[1:], N[1:])
    quad(b[:-1], a[:-1, nxt], a[1:, nxt], b[1:], N[:-1], N[:-1, nxt], N[1:, nxt], N[1:])
    for k, out in ((0, -way[0]), (-1, way[-1])):
        C, n = caps[k], np.broadcast_to(out, (m, 3))
        quad(C, C[nxt], b[k], a[k], n, n, N[k], N[k])
        T.append(np.stack([C[nxt], b[k], a[k, nxt]], -2)), R.append(np.stack([n, N[k], N[k, nxt]], -2))
        u = unit(np.cross(out[0], np.eye(3)[np.argmin(np.abs(out[0]))]))
        f = np.array(ears(np.stack([C @ u, C @ np.cross(out[0], u)], 1)))
        T.append(C[f]), R.append(np.broadcast_to(out[0], (len(f), 3, 3)))
    T, R = np.concatenate([t.reshape(-1, 3, 3) for t in T]), np.concatenate([r.reshape(-1, 3, 3) for r in R]).copy()
    c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    flip = (c * R.mean(1)).sum(1) < 0
    T[flip], R[flip] = T[flip][:, ::-1], R[flip][:, ::-1]
    keep = np.linalg.norm(c, axis=1) > 1e-9
    return T[keep], R[keep], np.full(int(keep.sum()), mat, object)


def arch_piece(f0, hub, a0, a1, section, mat='rubber', edge=.0045, n=5, gap=GAP):
    """Curved piece of a wheel arch from angle a0 to a1 (degrees, 0 = forward). section: (x, radius) corners."""
    slip = np.degrees(gap / 2 / np.mean([r for _, r in section]))
    t = np.radians(np.linspace(a0 + slip, a1 - slip, n))
    put(sweep([[(x, hub + r * np.sin(q), f0 + r * np.cos(q)) for x, r in section] for q in t], mat, edge))


def tone(mat):
    """Small, fixed differences between bricks of the car's colour, as moulded plastic has."""
    return ('paint', 'paint', 'paint', 'paintLight', 'paintDeep')[rng.integers(5)] if mat == 'paint' else mat


def put(p, both=True):
    BODY.append(p)
    if both:
        t, n, m = p
        s = np.array([-1, 1, 1])
        BODY.append(((t * s)[:, ::-1], (n * s)[:, ::-1], m))


value = lambda v, *a: v(*a) if callable(v) else v


def side(poly, mat, outer, inner=.70, edge=EDGE, gap=GAP, both=True):
    """Brick seen from the side: outline on (f, h); inner and outer x may depend on (f, h)."""
    q = shrink(poly, gap / 2)
    put(loft([(value(inner, f, h), h, f) for f, h in q], [(value(outer, f, h), h, f) for f, h in q], tone(mat), edge), both)


def end(poly, mat, front, back, edge=EDGE, gap=GAP, both=True):
    """Brick seen from the front or rear: outline on (x, h); f may depend on (x, h)."""
    q = shrink(poly, gap / 2)
    put(loft([(x, h, value(back, x, h)) for x, h in q], [(x, h, value(front, x, h)) for x, h in q], tone(mat), edge), both)


def rail(section, f0, f1, mat, edge=EDGE, gap=GAP, both=True):
    """Bar along the car: section on (x, h)."""
    q = np.asarray(section, float)
    put(loft([(x, h, f0 - gap / 2) for x, h in q], [(x, h, f1 + gap / 2) for x, h in q], tone(mat), edge, hidden=False), both)


def bar(section, x0, x1, mat, edge=EDGE, gap=GAP, both=True):
    """Bar across the car: section on (f, h)."""
    q = np.asarray(section, float)
    put(loft([(x0 + gap / 2, h, f) for f, h in q], [(x1 - gap / 2, h, f) for f, h in q], tone(mat), edge, hidden=False), both)


def box(x0, x1, h0, h1, f0, f1, mat, edge=EDGE, both=True):
    put(loft([(x0, h0, f0), (x1, h0, f0), (x1, h1, f0), (x0, h1, f0)], [(x0, h0, f1), (x1, h0, f1), (x1, h1, f1), (x0, h1, f1)], mat, edge, hidden=False), both)


def turned(profile, centre, axis, mats, n=28, both=True, squash=None):
    """Lathe: profile of (radius, along); one material per band. Flat bands stay flat, edges are shaded by their own band.
    axis: 'up', 'front', 'back' or any direction."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    if squash is None:
        ring = np.stack([np.cos(a), np.sin(a)], 1)
        at = lambda r: ring * r
    else:                                         # stadium: straight middle of half length `squash`
        ring = np.stack([np.cos(a), np.sin(a)], 1)
        at = lambda r: ring * r + np.stack([np.where(ring[:, 0] >= 0, squash, -squash), np.zeros(n)], 1)

    def place(q, o):
        z = np.full(n, o)
        if not isinstance(axis, str):
            w = unit(np.array(axis, float))
            u = unit(np.cross([0, 1., 0], w))
            return centre + q[:, :1] * u + q[:, 1:] * np.cross(w, u) + z[:, None] * w
        return np.stack({'up': (q[:, 0], z, q[:, 1]), 'front': (q[:, 0], q[:, 1], z), 'back': (q[:, 0], q[:, 1], -z)}[axis], 1) + centre
    j = np.arange(n)
    k = (j + 1) % n
    for (r0, o0), (r1, o1), mat in zip(profile[:-1], profile[1:], mats if isinstance(mats, (list, tuple)) else [mats] * (len(profile) - 1)):
        A, B = place(at(r0), o0), place(at(r1), o1)
        d = np.array([o1 - o0, r0 - r1], float)
        d /= np.linalg.norm(d)
        N = place(ring * d[0], d[1]) - centre
        T = np.concatenate([np.stack([A[j], A[k], B[k]], 1), np.stack([A[j], B[k], B[j]], 1)])
        R = np.concatenate([np.stack([N[j], N[k], N[k]], 1), np.stack([N[j], N[k], N[j]], 1)])
        wrong = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * R.mean(1)).sum(1) < 0
        T[wrong], R[wrong] = T[wrong][:, ::-1], R[wrong][:, ::-1]
        keep = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-9
        put((T[keep], R[keep], np.full(int(keep.sum()), mat, object)), both)


def oval(profile, centre, along, size, mats, n=40):
    """Upright oval disc: `along` is its level long direction (x, f), `size` its half length and half height.
    profile: (share of the size, metres out of its plane)."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    u = np.array([along[0], 0, along[1]]) / np.hypot(*along)
    up, out = np.array([0, 1., 0]), np.array([u[2], 0, -u[0]])
    out = out if out[0] > 0 else -out
    ring = lambda r, o: centre + np.outer(np.cos(a) * size[0] * r, u) + np.outer(np.sin(a) * size[1] * r, up) + out * o
    edge = np.outer(np.cos(a) / size[0], u) + np.outer(np.sin(a) / size[1], up)
    edge /= np.linalg.norm(edge, axis=1, keepdims=True)
    j = np.arange(n)
    k = (j + 1) % n
    for (r0, o0), (r1, o1), mat in zip(profile[:-1], profile[1:], mats):
        A, B = ring(r0, o0), ring(r1, o1)
        d = np.array([o1 - o0, (r0 - r1) * size[1]])
        d /= np.linalg.norm(d)
        N = edge * d[0] + out * d[1]
        T = np.concatenate([np.stack([A[j], A[k], B[k]], 1), np.stack([A[j], B[k], B[j]], 1)])
        R = np.concatenate([np.stack([N[j], N[k], N[k]], 1), np.stack([N[j], N[k], N[j]], 1)])
        wrong = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * R.mean(1)).sum(1) < 0
        T[wrong], R[wrong] = T[wrong][:, ::-1], R[wrong][:, ::-1]
        keep = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-9
        put((T[keep], R[keep], np.full(int(keep.sum()), mat, object)))


def stud(x, f, h, r, tall, mat, both=True, n=20):
    turned([(r, -.004), (r, tall - .006), (r - .006, tall), (0, tall)], np.array([x, h, f]), 'up', mat, n, both)
