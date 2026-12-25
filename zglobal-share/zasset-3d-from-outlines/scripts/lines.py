"""Smooth lines and closed outlines from a few traced points (metres, 2D)."""
import numpy as np


def arc(c, r, a0, a1, n=48):
    t = np.radians(np.linspace(a0, a1, n))
    return np.stack([c[0] + r[0] * np.cos(t), c[1] + r[1] * np.sin(t)], 1)


def curve(points, n=160):
    """Smooth open line through the points (centripetal Catmull-Rom)."""
    p = np.array(points, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for a, b, c, d in zip(p[:-3], p[1:-2], p[2:-1], p[3:]):
        k = np.cumsum([0] + [max(np.linalg.norm(v) ** .5, 1e-6) for v in (b - a, c - b, d - c)])
        t = np.linspace(k[1], k[2], max(4, n // (len(p) - 3)), endpoint=False)[:, None]
        A1, A2, A3 = ((k[1] - t) * a + (t - k[0]) * b) / (k[1] - k[0]), ((k[2] - t) * b + (t - k[1]) * c) / (k[2] - k[1]), ((k[3] - t) * c + (t - k[2]) * d) / (k[3] - k[2])
        B1, B2 = ((k[2] - t) * A1 + (t - k[0]) * A2) / (k[2] - k[0]), ((k[3] - t) * A2 + (t - k[1]) * A3) / (k[3] - k[1])
        out.append(((k[2] - t) * B1 + (t - k[1]) * B2) / (k[2] - k[1]))
    return np.concatenate(out + [p[-2:-1]])


def rounded(points, r, n=7):
    """Closed polygon with rounded corners; r is one radius or one per corner."""
    p = np.array(points, float)
    r = np.broadcast_to(r, len(p))
    out = []
    for i in range(len(p)):
        a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        half = np.arccos(np.clip(u @ v, -1, 1)) / 2
        t = min(r[i] / np.tan(half), .49 * np.linalg.norm(a - b), .49 * np.linalg.norm(c - b))
        s = np.linspace(0, 1, n)[:, None]
        out.append((1 - s) ** 2 * (b + u * t) + 2 * s * (1 - s) * b + s ** 2 * (b + v * t))
    return np.concatenate(out)


def loop(points, n=96):
    """Smooth closed line through the points, evenly spaced."""
    p = np.array(points, float)
    q = curve(np.concatenate([p[-2:], p, p[:2]]), 12 * (len(p) + 3))
    near = np.where(np.linalg.norm(q - p[0], axis=1) < 1e-9)[0]
    q = q[near[0]:near[-1] + 1]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.stack([np.interp(t, s, q[:, k]) for k in (0, 1)], 1)
