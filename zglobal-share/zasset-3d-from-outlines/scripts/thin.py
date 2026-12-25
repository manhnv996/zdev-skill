"""Fewer triangles for the same look: drop points where the surface is flat enough not to need them.

`thin(t, n, m)` takes triangles, a normal per corner and a material per triangle. A point is only ever merged into a
neighbour, so the points and normals that stay are the exact ones. Lines between two materials (or two shadings) and
open edges are thinned along themselves only, and never leave their place by more than LINE.
"""
import numpy as np

FLAT, LINE = .0007, .0005            # metres a surface, or a line drawn on it, may move
BEND = np.cos(np.radians(11))        # how much the shading may turn between a dropped point and the one it joins


def groups(*keys):
    _, i = np.unique(np.stack(keys, 1), axis=0, return_inverse=True)
    return i.ravel()


def thin(t, n, m, passes=16):
    p, tri = np.unique(np.round(t.reshape(-1, 3) * 2e4).astype(np.int64), axis=0, return_inverse=True)
    p, tri = p / 2e4, tri.reshape(-1, 3)
    n, mat = n.copy(), np.unique(m, return_inverse=True)[1]
    slack = np.zeros(len(p))                                    # movement already used up at each point
    keep = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 2] != tri[:, 0])
    tri, n, m, mat = tri[keep], n[keep], m[keep], mat[keep]
    big = len(p)
    face = lambda a, b, c: np.cross(b - a, c - a)
    for _ in range(passes):
        count = len(tri)
        q = np.round(n.reshape(-1, 3) * 40).astype(np.int64)
        side = groups(tri.ravel(), np.repeat(mat, 3), *q.T).reshape(-1, 3)      # one id per point, material and shading
        # every corner paired with its two neighbours: directed edges v -> u, once per triangle that holds them
        v = np.concatenate([tri.ravel(), tri.ravel()])
        u = np.concatenate([np.roll(tri, -1, 1).ravel(), np.roll(tri, 1, 1).ravel()])
        sv = np.concatenate([side.ravel(), side.ravel()])
        su = np.concatenate([np.roll(side, -1, 1).ravel(), np.roll(side, 1, 1).ravel()])
        nu = np.concatenate([np.roll(n, -1, 1).reshape(-1, 3), np.roll(n, 1, 1).reshape(-1, 3)])
        key = v * big + u
        o = np.argsort(key, kind='stable')
        key, v, u, sv, su, nu = key[o], v[o], u[o], sv[o], su[o], nu[o]
        first = np.concatenate([[True], key[1:] != key[:-1]])
        e = np.cumsum(first) - 1                                                # edge id
        ek, ev, eu = key[first], v[first], u[first]
        shared = np.bincount(e)
        one, last = np.where(first)[0], np.concatenate([np.where(first)[0][1:], [len(e)]]) - 1
        line = (shared == 1) | (sv[one] != sv[last]) | (su[one] != su[last])   # an edge on a border or a crease
        wide = int(side.max()) + 1
        sides = np.bincount(np.unique(tri.ravel() * wide + side.ravel()) // wide, minlength=big)      # shadings that meet at each point
        lines = np.bincount(ev[line], minlength=big)
        ok = (shared <= 2) & np.where(line, (lines[ev] == 2) & (sides[ev] == np.where(sv[one] != sv[last], 2, 1)), (lines[ev] == 0) & (sides[ev] == 1))
        # along a line: how far does it move when the point goes?
        a, b = np.zeros(big, int), np.zeros(big, int)
        a[ev[line]] = eu[line]
        b[ev[line][::-1]] = eu[line][::-1]
        d = p[b[ev]] - p[a[ev]]
        r = p[ev] - p[a[ev]]
        s = np.clip((r * d).sum(1) / np.maximum((d ** 2).sum(1), 1e-12), 0, 1)
        off = np.linalg.norm(r - s[:, None] * d, axis=1)
        ok &= ~line | (off + slack[ev] < LINE)
        cost = np.where(line, off, 0.) + slack[ev]
        # each triangle round v that does not hold u, once v has become u
        corner = np.argsort(tri.ravel(), kind='stable')
        start = np.searchsorted(tri.ravel()[corner], np.arange(big + 1))
        go = np.where(ok)[0]
        many = start[ev[go] + 1] - start[ev[go]]
        ee = np.repeat(go, many)
        at = corner[np.repeat(start[ev[go]], many) + np.arange(many.sum()) - np.repeat(np.cumsum(many) - many, many)]
        f, k = at // 3, at % 3
        x, y = tri[f, (k + 1) % 3], tri[f, (k + 2) % 3]
        rest = (x != eu[ee]) & (y != eu[ee])
        ee, f, k, x, y = ee[rest], f[rest], k[rest], x[rest], y[rest]
        # the shading u has on this triangle's side of the line
        mine = sv[one][ee] == side[f, k]
        nn = np.where(mine[:, None], nu[one][ee], nu[last][ee])
        old, new = face(p[ev[ee]], p[x], p[y]), face(p[eu[ee]], p[x], p[y])
        lo, ln = np.linalg.norm(old, axis=1), np.linalg.norm(new, axis=1)
        away = np.abs((new * (p[ev[ee]] - p[x])).sum(1)) / np.maximum(ln, 1e-15)
        longest = np.maximum(np.maximum(np.linalg.norm(p[x] - p[y], axis=1), np.linalg.norm(p[eu[ee]] - p[x], axis=1)), np.linalg.norm(p[eu[ee]] - p[y], axis=1))
        bad = (ln < 1e-8) | (ln / longest < .06 * longest) | ((old * new).sum(1) < .94 * lo * ln) | (away + slack[ev[ee]] > FLAT) | ((nn * n[f, k]).sum(1) < BEND) | (longest > .32)
        far = np.concatenate([e[np.argsort(o)][:3 * count] * big + np.roll(tri, 1, 1).ravel(), e[np.argsort(o)][3 * count:] * big + np.roll(tri, -1, 1).ravel()])
        for w in (x, y):                                                       # u must not already be tied to it by another triangle
            j = np.minimum(np.searchsorted(ek, eu[ee] * big + w), len(ek) - 1)
            tied = ek[j] == eu[ee] * big + w
            bad |= tied & ~np.isin(ee * big + w, far)                          # unless that one holds v as well
        worst = np.zeros(len(ek))
        np.maximum.at(worst, ee, np.where(bad, 9, away))
        cost += worst
        ok &= worst < 9
        if not ok.any():
            break
        # best neighbour per point, then only collapses that do not touch one another
        g = np.where(ok)[0]
        g = g[np.lexsort((np.linalg.norm(p[ev[g]] - p[eu[g]], axis=1), np.round(cost[g] * 1e4), ev[g]))]
        g = g[np.concatenate([[True], ev[g][1:] != ev[g][:-1]])]
        rank = np.full(big, 1 << 60)
        rank[ev[g]] = np.random.default_rng(1).permutation(len(g))
        low = rank[tri].min(1)
        fine = np.ones(big, bool)
        np.logical_and.at(fine, tri.ravel(), np.repeat(low, 3) == rank[tri].ravel())
        g = g[fine[ev[g]]]
        to, edge = np.arange(big), np.full(big, -1)
        to[ev[g]], edge[ev[g]] = eu[g], g
        slack[eu[g]] = np.maximum(slack[eu[g]], cost[g])
        c = edge[tri] >= 0
        row, col = np.where(c)
        w = edge[tri[row, col]]
        mine = sv[one][w] == side[row, col]
        n[row, col] = np.where(mine[:, None], nu[one][w], nu[last][w])
        tri = to[tri]
        keep = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 2] != tri[:, 0])
        tri, n, m, mat = tri[keep], n[keep], m[keep], mat[keep]
        if len(tri) > .975 * count:
            break
    return p[tri], n, m
